#!/usr/bin/env python3
"""Recykal LinkedIn carousel builder.

    python3 engine/build.py posts/<slug>/post.json     build one post  -> dist/<slug>/
    python3 engine/build.py --all                       build every post in posts/
    python3 engine/build.py --library                   render the icon/object/scene catalogue -> dist/_library.png

Outputs (dist/<slug>/):  <slug>-linkedin-carousel.pdf  slide-N.png (1080x1080)  caption.txt  qa.json  index.html
Needs: Chromium (PLAYWRIGHT_BROWSERS_PATH or CHROME env var) and poppler-utils (pdftoppm).
"""
import argparse, glob, html, json, os, pathlib, re, shutil, subprocess, sys
try:
    from PIL import Image
except ImportError:      # only needed to flatten photo slides for the PDF
    Image = None

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import library as L          # noqa: E402
import scenes as S           # noqa: E402
import route as R            # noqa: E402

REPO = ROOT.parent
ASSETS = ROOT / "assets"
ARROW = '<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'


def _template_chrome():
    """Logo block, www.recykal.com footer and bottom bar, taken verbatim from the Recykal social template (assets/template.svg)."""
    svg = (ASSETS / "template.svg").read_text()
    inner = svg.split('<rect class="cls-1" y="0" width="1080" height="1080"/>')[1].rsplit("</svg>", 1)[0]
    end_rect = inner.index("/>", inner.index('<rect x="158.62"')) + 2          # footer url paths + bar come first, the logo group last
    inner = inner[:end_rect] + inner[end_rect:].replace("<g>", '<g class="logo-g">', 1)
    return f'<svg class="chrome" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1080" aria-label="Recykal – Sustainable Circularity, www.recykal.com">{inner}</svg>'

TEMPLATE_CHROME = _template_chrome()


# ───────────────────────────── text helpers ─────────────────────────────
def esc(s): return html.escape(str(s), quote=False)

ARR_INLINE = '<svg class="arrw" viewBox="0 0 24 24" width="1em" height="1em" fill="none" stroke="#049769" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-label="to"><path d="M4 12h16M14 6l6 6-6 6"/></svg>'

def _arrows(t):
    t = re.sub(r"(\S+) \u2192", lambda m: f'<span style="white-space:nowrap">{m.group(1)}&nbsp;{ARR_INLINE}</span>', t)
    return t.replace("\u2192", ARR_INLINE)

def emph(s, cls):
    """escape, then turn **phrase** into a green highlight span; an arrow character becomes a drawn arrow (the font has no arrow glyph)."""
    return _arrows(re.sub(r"\*\*(.+?)\*\*", lambda m: f'<span class="{cls}">{m.group(1)}</span>', esc(s), flags=re.S).replace("\n", "<br>"))

def paras(body):
    if not body: return []
    return [body] if isinstance(body, str) else list(body)


# ───────────────────────────── slide rendering ─────────────────────────────
def callout_html(c):
    style = c.get("style", "line")
    ic = L.icon(c.get("icon", "arrow"), 32, 32, size=c.get("icon_size", 34), sw=c.get("icon_sw", 3.4), color=("#fff" if style == "line" else L.G))
    size = c.get("size")
    fs = size or 25      # the page script shrinks it (min 22) if it would run to 3 lines
    w = c.get("width")   # optional box width in px (default: full text width); box stays left-aligned
    wst = f' style="right:auto;width:{int(w)}px"' if w else ""
    return (f'<div class="box {style}"{wst}><div class="ico"><svg width="64" height="64" viewBox="0 0 64 64">{ic}</svg></div>'
            f'<p style="font-size:{fs}px">{emph(c["text"], "g")}</p></div>')

def visual_html(v):
    """-> (kind, inner html). v is {"scene": ...} or {"image": path, "kind": "card|tall"}."""
    if "image" in v:
        path = pathlib.Path(v["image"])
        if not path.is_absolute():
            path = (v.get("_base") or pathlib.Path.cwd()) / path
        if not path.exists():
            raise FileNotFoundError(f"image not found: {path}")
        if v.get("mirror_shift") or v.get("lift_y") or v.get("scale"):        # nudge the subject right without blur or bars (see photo_extend.mirror_shift)
            import photo_extend
            od = pathlib.Path(v["_out"]) / "_ext"; od.mkdir(parents=True, exist_ok=True)
            path = pathlib.Path(photo_extend.mirror_shift(path, od / (path.stem + "_m.jpg"), float(v.get("mirror_shift", 0)), float(v.get("lift_y", 0)), float(v.get("scale", 1))))
            return v.get("kind", "card"), f'<img src="{path.as_uri()}" alt="">'
        if v.get("extend"):          # photo placed by zoom/shift_y and extended to the slide edges (see photo_extend.py)
            import photo_extend
            od = pathlib.Path(v["_out"]) / "_ext"; od.mkdir(parents=True, exist_ok=True)
            path = pathlib.Path(photo_extend.extend(path, od / (path.stem + ".jpg"), float(v.get("zoom", 1)),
                                                    float(v.get("shift_y", 0)), float(v.get("fade_bottom", 0))))
            return v.get("kind", "card"), f'<img src="{path.as_uri()}" alt="">'
        st = []
        if v.get("position"): st.append(f'object-position:{v["position"]}')
        if v.get("zoom") or v.get("shift_x") or v.get("shift_y"):      # pan / zoom a full-bleed photo (kind "bg")
            st.append(f'transform:translate({v.get("shift_x", 0)}px,{v.get("shift_y", 0)}px) scale({v.get("zoom", 1)});transform-origin:{v.get("origin", "50% 50%")}')
        masks = []         # fade the photo's edges that end up inside the slide, instead of ending hard
        if v.get("shift_y"): masks.append("linear-gradient(180deg,#000 0,#000 calc(100% - 120px),transparent 100%)")      # bottom (panned up)
        if float(v.get("zoom", 1)) < 1:                                                                                      # shrunk: top and left edges can show
            _z = float(v.get("zoom", 1)); _y0 = 1080 * (1 - _z) + float(v.get("shift_y", 0)); _x0 = 1080 * (1 - _z)
            if _y0 > 10: masks.append("linear-gradient(180deg,transparent 0,#000 110px)")                                    # only when there is a gap above the photo
            if _x0 > 10 and not v.get("fade_left"): masks.append("linear-gradient(90deg,transparent 0,#000 110px)")
        if v.get("fade_left"):       # [start, end] in px of the photo: transparent up to start, opaque from end (hides props that reach into the copy)
            a, b = v["fade_left"]; masks.append(f"linear-gradient(90deg,transparent {a}px,#000 {b}px)")
        if masks:
            st.append(f"-webkit-mask-image:{','.join(masks)};mask-image:{','.join(masks)};-webkit-mask-composite:source-in;mask-composite:intersect")
        pos = f' style="{";".join(st)}"' if st else ""
        return v.get("kind", "card"), f'<img src="{path.as_uri()}" alt=""{pos}>'
    return S.render(v)

def card_html(c):
    ic = L.icon(c["icon"], 59, 59, size=58, sw=3.6, color="#fff")
    return (f'<div class="card"><div class="ci"><svg width="118" height="118" viewBox="0 0 118 118" aria-hidden="true">{ic}</svg></div>'
            f'<div class="ct"><div class="num tx">{esc(c["num"])}</div><div class="term tx">{esc(c["term"])}</div>'
            f'<p class="def tx">{emph(c["text"], "g")}</p></div></div>')

def closing_html(c):
    ic = L.icon(c.get("icon", "repeat3"), 44, 44, size=46, sw=3.6, color=L.G)
    return (f'<div class="cpanel"><div class="ci2"><svg width="88" height="88" viewBox="0 0 88 88" aria-hidden="true">{ic}</svg></div>'
            f'<p class="tx">{emph(c["text"], "g")}</p></div>')

def strip_html(items):
    out = []
    for it in items:
        ic = L.icon(it["icon"], 56, 56, size=56, sw=3.6, color="#fff")
        out.append(f'<div class="si"><div class="sc2"><svg width="112" height="112" viewBox="0 0 112 112" aria-hidden="true">{ic}</svg></div>'
                   f'<div class="sn2 tx">{esc(it["num"])}</div></div>')
    return '<div class="strip"><div class="sline"></div>' + "".join(out) + '</div>'

def render_slide(i, n, s, footer, logo_uri, progress=False, flat=None):
    v = s.get("visual")
    kind, inner = (None, "")
    if v:
        kind, inner = visual_html(v)
    layout = {"tall": "cover", "card": "split", "col": "split", "wide": "statement", "band": "journey", "top": "etop", "bottom": "ebottom", "bg": "bgphoto", None: "text"}[kind]
    if s.get("entries") or s.get("tiles") or s.get("nums") is not None: layout = "entries"      # minimal typographic slides: outline numerals + term + definition
    if s.get("route"): layout = "route"      # one route across all slides + illustrated station per term
    if s.get("cards") or s.get("strip"): layout = "cards"      # typographic slides: numbered term cards (+ closing panel) or a headline with an icon strip
    hsize = s.get("heading_size")
    hcls = "h2" if layout == "split" else "h1"
    hs = []
    if hsize: hs.append(f'font-size:{hsize}px')
    if s.get("heading_width"): hs.append(f'width:{s["heading_width"]}px;max-width:none')    # let a short headline run wider than the body column
    hstyle = f' style="{";".join(hs)}"' if hs else ""
    bs = []
    if s.get("body_size"): bs.append(f'font-size:{s["body_size"]}px')
    if s.get("text_width"): bs.append(f'max-width:{s["text_width"]}px')       # bg-photo layout: keep copy clear of the photo subject
    bstyle = f' style="{";".join(bs)}"' if bs else ""
    ss = []
    if s.get("text_width"): ss.append(f'width:{s["text_width"]}px')
    if s.get("text_top"): ss.append(f'top:{s["text_top"]}px')        # cover / closing slides: block placed lower or centred instead of top-anchored
    sstyle = f' style="{";".join(ss)}"' if ss else ""
    ground = f'<div class="ground" style="opacity:{s["ground"]}"></div>' if s.get("ground") else ""     # soft floor shadow where the photo is blown out
    vstyle = ""
    lowveil = ""
    if s.get("veil_low") is not None:    # ease the white fade off below the copy so more of the photo shows in the lower-left
        m = f"linear-gradient(180deg,#000 0,#000 {s.get('veil_low_from', 62)}%,rgba(0,0,0,{s['veil_low']}) {s.get('veil_low_to', 82)}%)"
        vstyle = f' style="-webkit-mask-image:{m};mask-image:{m}"'
    if s.get("veil_soft"):       # {"a": .8, "hold": 520, "end": 800}: translucent wash held behind the copy, then eased out; small plate behind the logo
        vs = s["veil_soft"]; a = float(vs.get("a", .8)); h = float(vs.get("hold", 520)); e = float(vs.get("end", 800))
        import math
        stops = []
        for k in range(0, 9):
            x = h + (e - h) * k / 8; t = k / 8; al = a * (1 - (t * t * (3 - 2 * t)))
            stops.append(f"rgba(255,255,255,{al:.3f}) {x:.0f}px")
        g = f"rgba(255,255,255,{a}) 0,rgba(255,255,255,{a}) {h:.0f}px," + ",".join(stops)
        logo = "radial-gradient(ellipse 330px 150px at 165px 92px,rgba(255,255,255,.92),rgba(255,255,255,0))"
        head = ""
        if vs.get("head"):       # soft cloud behind the headline only (does not touch the photo below it)
            hd = vs["head"]; ha = float(hd.get("a", .8))
            head = (f"radial-gradient(ellipse {hd['rx']}px {hd['ry']}px at {hd['cx']}px {hd['cy']}px,"
                    f"rgba(255,255,255,{ha}) 0%,rgba(255,255,255,{ha*.8:.2f}) 30%,rgba(255,255,255,{ha*.35:.2f}) 65%,rgba(255,255,255,0) 100%),")
        vstyle = f' style="background:{head}{logo},linear-gradient(90deg,{g})"'
        if vs.get("lower"):      # below y0 (where there is no text) use a shorter fade so the photo shows closer to the copy
            lo = vs["lower"]; y0, f_, h2, e2 = [float(lo[k]) for k in ("y0", "fade", "hold", "end")]
            stops2 = ",".join(f"rgba(255,255,255,{1 - (t*t*(3-2*t)):.3f}) {h2 + (e2-h2)*t:.0f}px" for t in [k/8 for k in range(9)])
            gm = f"linear-gradient(180deg,#000 0,#000 {y0:.0f}px,transparent {y0 + f_:.0f}px)"
            vstyle = vstyle[:-1] + f';-webkit-mask-image:{gm};mask-image:{gm}"'
            gl = f"linear-gradient(180deg,transparent {y0 - 2:.0f}px,#000 {y0:.0f}px)"      # opaque from y0: the main veil fades out underneath it, so the pure-white margin never dips
            lowveil = f'<div class="veil" style="background:linear-gradient(90deg,#fff 0,#fff {h2:.0f}px,{stops2});-webkit-mask-image:{gl};mask-image:{gl}"></div>'
    elif s.get("veil_solid"):      # solid white up to the end of the text column, then a short eased fade: text never sits on the photo
        a = float(s["veil_solid"]); f = float(s.get("veil_fade", 150))
        g = f"#fff 0,#fff {a:.0f}px,rgba(255,255,255,.85) {a+.3*f:.0f}px,rgba(255,255,255,.45) {a+.62*f:.0f}px,rgba(255,255,255,.14) {a+.85*f:.0f}px,rgba(255,255,255,0) {a+f:.0f}px"
        vstyle = (vstyle[:-1] + ";" if vstyle else ' style="') + f'background:linear-gradient(90deg,{g})"'
    elif s.get("veil_end"):        # where the white fade behind the copy ends (% of width); narrower = more of the photo stays clear
        e = float(s["veil_end"]); stops = [(0, 1), (.2 * e, .99), (.4 * e, .95), (.55 * e, .82), (.7 * e, .55), (.85 * e, .24), (e, 0)]
        g = ",".join(f"rgba(255,255,255,{a}) {x:.0f}%" for x, a in stops)
        extra = vstyle[8:-1] + ";" if vstyle else ""
        vstyle = f' style="{extra}background:linear-gradient(90deg,{g})"'
    heading = f'<h1 class="{hcls}"{hstyle}>{emph(s["heading"], "g")}</h1>' if s.get("heading") else ""
    if s.get("eyebrow"): heading = f'<div class="eyebrow">{esc(s["eyebrow"])}</div>' + heading
    body = ""
    if s.get("body"):
        body += f'<div class="body"{bstyle}>' + "".join(f"<p>{emph(t, 'g sb')}</p>" for t in paras(s["body"])) + "</div>"
    if s.get("bullets") and s.get("bullet_gap"):     # more air between the bullets (the first item keeps no top margin)
        bstyle = (bstyle[:-1] if bstyle else ' style="') + f'{";" if bstyle else ""}--bgap:{s["bullet_gap"]}px"'
    if s.get("bullets"):
        body += '<ul class="bul"' + bstyle + '>' + "".join(f"<li>{emph(t, 'g sb')}</li>" for t in s["bullets"]) + "</ul>"
    if s.get("facts"):       # country blocks with one or more headline figures: {"label", "items": [{"figure", "caption"}]}
        body += '<div class="stats facts">' + "".join(
            f'<div class="stat"><div class="sl">{esc(f["label"])}</div>' + "".join(
                f'<div class="fi"><div class="sn"><span class="g">{esc(it["figure"])}</span></div><p class="sc">{emph(it["caption"], "g")}</p></div>'
                for it in f["items"]) + '</div>' for f in s["facts"]) + "</div>"
    if s.get("stats"):       # before -> after figures, one block per country/case
        body += '<div class="stats">' + "".join(
            f'<div class="stat"><div class="sl">{esc(st["label"])}</div>'
            f'<div class="sn">{esc(st["from"])}<span class="sa">{ARR_INLINE}</span><span class="g">{esc(st["to"])}</span></div>'
            f'<p class="sc">{emph(st["caption"], "g")}</p></div>' for st in s["stats"]) + "</div>"
    if s.get("lead"):        # larger green hook line (e.g. the question that makes people swipe)
        ls = f' style="font-size:{s["lead_size"]}px"' if s.get("lead_size") else ""
        body += f'<p class="lead"{ls}>{emph(s["lead"], "g")}</p>'
    if s.get("after"):       # paragraph(s) that follow the bullet list
        body += f'<div class="body after"{bstyle}>' + "".join(f"<p>{emph(t, 'g sb')}</p>" for t in paras(s["after"])) + "</div>"
    rule = '<div class="rule"></div>' if heading and (body or layout == "statement") else ""
    callout = callout_html(s["callout"]) if s.get("callout") and layout != "cover" else ""
    if layout == "cover" and s.get("callout"):
        print(f"  note: slide {i}: cover-style slides (tall scene) have no callout box; callout skipped", file=sys.stderr)
    if kind == "col" and callout:
        print(f"  note: slide {i}: tall-card scenes ('{(v or {}).get('scene')}') have no callout box; callout skipped", file=sys.stderr)
        callout = ""
    nobox = " nobox" if layout in ("split", "bgphoto") and not callout else ""
    nobox += " span" if s.get("heading_span") and layout == "split" else ""
    if layout in ("cover", "split"):
        top = " top" if s.get("align") == "top" and layout == "split" else ""
        if s.get("heading_span") and layout == "split":     # headline across the full width, text + visual below it
            inner = inner.replace('viewBox="0 0 390 536"', 'viewBox="0 84 390 368"')   # crop empty margins so the visual fills the shorter panel
            main = f'<div class="hd">{heading}<div class="rule"></div></div><div class="col">{body}</div><div class="illus">{inner}</div>'
        else:
            main = f'<div class="col{top}">{heading}{rule}{body}</div><div class="illus">{inner}</div>'
    elif layout in ("etop", "ebottom"):       # photo-led editorial layouts: full-bleed photo, copy on white above/below it
        ph = int((v or {}).get("height", 520)) if layout == "etop" else None   # optional shorter photo on "top" slides
        sty_i = f' style="height:{ph}px"' if ph else ""
        sty_s = f' style="top:{ph + 40}px"' if ph else ""
        main = f'<div class="illus"{sty_i}>{inner}</div><div class="stack"{sty_s}>{heading}{rule}{body}</div>'
    elif layout == "bgphoto":       # realistic full-bleed photo as the base layer, copy on a white veil, DRS green callout
        pn = (v or {}).get("panel")
        if flat: backdrop = f'<img class="flat" src="{flat}" alt="">'
        elif pn:       # crisp-edged photo block on the right, copy on solid white: no fade, no overlap
            backdrop = (f'<div class="pimg" style="left:{pn["x"]}px;top:{pn["y"]}px;width:{pn["w"]}px;height:{pn["h"]}px">{inner}</div>')
        else:
            vb = s.get("veil_band")
            band = ""
            if vb:    # extra white held further across, but only between y0 and y1 (soft edges): hides a hard photo edge behind the text without washing the subject below
                y0, y1, f_, h, e = [float(vb[k]) for k in ("y0", "y1", "fade", "hold", "end")]
                gx = f"linear-gradient(90deg,#fff 0,#fff {h:.0f}px,rgba(255,255,255,.55) {h + .4*(e-h):.0f}px,rgba(255,255,255,.18) {h + .75*(e-h):.0f}px,rgba(255,255,255,0) {e:.0f}px)"
                gy = f"linear-gradient(180deg,transparent {y0 - f_:.0f}px,#000 {y0:.0f}px,#000 {y1:.0f}px,transparent {y1 + f_:.0f}px)"
                band = f'<div class="veilb" style="background:{gx};-webkit-mask-image:{gy};mask-image:{gy}"></div>'
            backdrop = f'<div class="bgimg">{inner}</div><div class="veil"{vstyle}></div>{lowveil}{band}<div class="veil2"></div>{ground}'
        main = f'{backdrop}<div class="stack"{sstyle}>{heading}{rule}{body}</div>'
    elif layout == "entries":
        if s.get("entries"):
            ents = "".join(f'<div class="ent"><div class="en">{R.tile(e["art"]) if e.get("art") else esc(e.get("num", ""))}</div><div class="eb">{('<div class="enum tx">' + esc(e["num"]) + '</div>') if e.get("num") and e.get("art") else ""}<h2 class="et tx">{esc(e["term"])}</h2><p class="ed tx">{emph(e["text"], "g")}</p></div></div>' for e in s["entries"])
            if s.get("closing"):
                ents += f'<div class="ent ecl"><div class="en">{R.tile("loop", green=True)}</div><div class="eb"><p class="tx">{emph(s["closing"], "g")}</p></div></div>'
            main = f'<div class="ents">{ents}</div>'
        elif s.get("closing"):      # closing slide: big loop tile + the note
            main = (f'<div class="endcard">{R.tile("loop", 250)}<p class="tx">{emph(s["closing"], "g")}</p></div>')
        elif s.get("tiles"):
            main = (f'<div class="stack"{sstyle}>{heading}{rule}{body}</div>'
                    '<div class="tiles">' + "".join(R.tile(k, s.get("tile_size", 172)) for k in s["tiles"]) + '</div>')
        else:
            main = (f'<div class="stack"{sstyle}>{heading}{rule}{body}</div>'
                    + ('<div class="nums"><i></i>' + "".join(f'<span class="tx">{esc(n)}</span>' for n in s["nums"]) + '</div>' if s["nums"] else ""))
    elif layout == "route":
        r = s["route"]; cover = r.get("mode") == "cover"
        band = R.band_svg(r, cover)
        if cover:
            main = band + f'<div class="stack"{sstyle}>{heading}{rule}{body}</div>'
        else:
            cols = "".join(f'<div class="rcol"><h2 class="rterm tx">{esc(c["term"])}</h2><p class="rdef tx">{emph(c["text"], "g")}</p></div>' for c in s["terms"])
            if s.get("closing"):
                cols += f'<div class="rcol rclose"><p class="tx">{emph(s["closing"], "g")}</p></div>'
            main = band + f'<div class="rcols">{cols}</div>'
    elif layout == "cards":
        if s.get("cards"):
            main = ('<div class="cards">' + "".join(card_html(c) for c in s["cards"])
                    + (closing_html(s["closing"]) if s.get("closing") else "") + '</div>')
        else:
            main = f'<div class="stack"{sstyle}>{heading}{rule}{body}</div>' + strip_html(s["strip"])
    elif layout == "journey":
        rule_j = '<div class="rule"></div>' if heading else ""
        main = f'<div class="stack">{heading}{rule_j}</div><div class="illus">{inner}</div>' + (f'<div class="jbody">{body}</div>' if body else "")
    elif layout == "statement":
        main = f'<div class="stack">{heading}{rule}<div class="illus">{inner}</div></div>'
        if body:  # statement slides carry heading + visual (+ callout); body text would not fit
            print(f"  note: slide {i}: body text ignored on wide-scene slides (use the callout)", file=sys.stderr)
    else:
        main = f'<div class="stack">{heading}{rule}{body}</div>'
    last = i == n
    dots = ""
    if progress:
        dots = '<div class="dots' + (" last" if last else "") + '">' + "".join(f'<span class="{"on" if k + 1 == i else ""}"></span>' for k in range(n)) + "</div>"
    return (f'<section class="slide layout-{layout}{nobox}{" flatbg" if flat else ""}{" panel" if (v or {}).get("panel") else ""}{" inl" if s.get("inline_labels") else ""}" data-layout="{layout}">'
            f'{main}{callout}{dots}'
            f'{"" if last else f"<div class=next>{ARROW}</div>"}{TEMPLATE_CHROME}</section>')


QA_JS = r"""
(function(){
  const rect=(el,s)=>{const a=el.getBoundingClientRect(),b=s.getBoundingClientRect();return{l:a.left-b.left,t:a.top-b.top,r:a.right-b.left,b:a.bottom-b.top,h:a.height}};
  const fs=el=>parseFloat(getComputedStyle(el).fontSize);
  function viol(s){
    const v=[], col=s.querySelector('.col,.stack'), box=s.querySelector('.box'), hd=s.querySelector('.hd');
    if(hd){ const b=rect(hd,s).b; if(b>318) v.push({k:'text-bottom',px:Math.round(b-318)}); }
    if(s.dataset.layout==='journey'){
      const st=s.querySelector('.stack'), jb=s.querySelector('.jbody');
      if(st){ const b=rect(st,s).b; if(b>372) v.push({k:'text-bottom',px:Math.round(b-372)}); }
      if(jb){ const lim=box?rect(box,s).t-16:930, b=rect(jb,s).b; if(b>lim) v.push({k:'text-bottom',px:Math.round(b-lim)}); }
      if(box){ const p=box.querySelector('p'), ph=p.getBoundingClientRect().height, lh=parseFloat(getComputedStyle(p).lineHeight);
        if(ph>box.clientHeight-24) v.push({k:'box-text',px:1}); else if(ph/lh>2.5 && fs(p)>22) v.push({k:'box-lines',px:0}); }
      const hj=s.querySelector('.h1'); if(hj && hj.scrollWidth>hj.clientWidth+1) v.push({k:'text-wide',px:1});
      return v;
    }
    const limit = s.dataset.layout==='ebottom' ? 548 : (box ? rect(box,s).t-22 : 930);
    const fixed = col && getComputedStyle(col).display==='flex';
    if(fixed){ const ch=[...col.children]; if(ch.length){ const H=ch[ch.length-1].getBoundingClientRect().bottom-ch[0].getBoundingClientRect().top; if(H>col.clientHeight+1) v.push({k:'text-bottom',px:Math.round(H-col.clientHeight)}); } }
    else if(col){ const c=rect(col,s);
      if(c.b>limit) v.push({k:'text-bottom',px:Math.round(c.b-limit)});
      if(c.t<150) v.push({k:'text-top',px:Math.round(150-c.t)}); }
    const hh=s.querySelector('.h1,.h2'); if(hh && hh.scrollWidth>hh.clientWidth+1) v.push({k:'text-wide',px:hh.scrollWidth-hh.clientWidth});
    if(box){ const p=box.querySelector('p'), ph=p.getBoundingClientRect().height, lh=parseFloat(getComputedStyle(p).lineHeight);
      if(ph>box.clientHeight-24) v.push({k:'box-text',px:Math.round(ph-box.clientHeight+24)});
      else if(ph/lh>2.5 && fs(p)>22) v.push({k:'box-lines',px:0}); }
    return v;
  }
  function shrink(el,min,step){ if(!el) return false; const f=fs(el); if(f<=min) return false; el.style.fontSize=(f-step)+'px'; return true; }
  document.fonts.ready.then(()=>{
    const report=[];
    document.querySelectorAll('.slide').forEach((s,i)=>{
      let g=0;
      while(g++<60){
        const v=viol(s); if(!v.length) break; let ch=false;
        for(const x of v){
          if(x.k==='box-text'||x.k==='box-lines') ch=shrink(s.querySelector('.box p'),20,.5)||ch;
          else { const h=s.querySelector('.h1,.h2'); ch=(h&&shrink(h,h.classList.contains('h1')?40:28,1))||shrink(s.querySelector('.body,.bul'),19,.5)||ch; }
        }
        if(!ch) break;
      }
      const h=s.querySelector('.h1,.h2'), b=s.querySelector('.body,.bul'), p=s.querySelector('.box p');
      report.push({slide:i+1,layout:s.dataset.layout,heading_px:h?+fs(h).toFixed(1):null,body_px:b?+fs(b).toFixed(1):null,
        heading_lines:h?Math.round(h.getBoundingClientRect().height/parseFloat(getComputedStyle(h).lineHeight)):0,
        callout_px:p?+fs(p).toFixed(1):null,callout_lines:p?Math.round(p.getBoundingClientRect().height/parseFloat(getComputedStyle(p).lineHeight)):0,
        problems:viol(s)});
    });
    const pre=document.createElement('pre'); pre.id='qa-out'; pre.textContent=JSON.stringify(report); document.body.appendChild(pre);
  });
})();
"""


def page_html(spec, only=None, flats=None, prep=False):
    """only: render a single slide; flats: {slide index: flattened background uri}; prep: backgrounds only (text hidden), used to make the flats."""
    fonts_css = (ASSETS / "fonts.css").read_text().replace("url('fonts/", f"url('{(ASSETS / 'fonts').as_uri()}/")
    css = (ROOT / "theme.css").read_text()
    logo = (ASSETS / "logo.svg").as_uri()
    footer = spec.get("footer", "www.recykal.com")
    slides = spec["slides"]
    base = spec.get("_base")
    for sl in slides:
        if sl.get("visual") and "image" in sl["visual"]:
            sl["visual"]["_base"] = base
            sl["visual"]["_out"] = spec.get("_out")
    flats = flats or {}
    body = "\n".join(render_slide(i + 1, len(slides), s, footer, logo, bool(spec.get("progress")), flats.get(i))
                     for i, s in enumerate(slides) if only is None or i == only)
    extra = "<style>.stack,.next,.dots,.chrome,.box *,.tx{visibility:hidden!important}</style>" if prep else ""
    script = "" if prep else f"<script>{QA_JS}</script>"
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{esc(spec.get("title", spec["slug"]))}</title>'
            f'<style>{fonts_css}\n{css}</style>{extra}</head><body>{L.DEFS}\n{body}\n{script}</body></html>')


# ───────────────────────────── chrome / pdf / png ─────────────────────────────
def chrome_bin():
    if os.environ.get("CHROME"): return os.environ["CHROME"]
    for pat in (os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "/opt/pw-browsers") + "/chromium-*/chrome-linux*/chrome",):
        hits = sorted(glob.glob(pat))
        if hits: return hits[-1]
    for name in ("chromium", "chromium-browser", "google-chrome", "chrome"):
        if shutil.which(name): return shutil.which(name)
    sys.exit("Chromium not found: set CHROME=/path/to/chrome")

def chrome(*args):
    return subprocess.run([chrome_bin(), "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                           "--virtual-time-budget=12000", "--allow-file-access-from-files", *args],
                          capture_output=True, text=True)


def validate(spec):
    errs = []
    if not spec.get("slug"): errs.append("missing 'slug'")
    sl = spec.get("slides") or []
    if not ((1 if spec.get("draft") else 2) <= len(sl) <= 12): errs.append(f"need 2-12 slides, got {len(sl)}")
    for i, s in enumerate(sl, 1):
        if not (s.get("heading") or s.get("body") or s.get("bullets") or s.get("cards") or s.get("terms") or s.get("entries") or s.get("closing")): errs.append(f"slide {i}: no text")
        if s.get("callout") and not s["callout"].get("text"): errs.append(f"slide {i}: callout needs text")
        v = s.get("visual")
        if v and "scene" in v and v["scene"] not in S.SCENES: errs.append(f"slide {i}: unknown scene '{v['scene']}'")
    cap = spec.get("caption", "")
    if len(cap) > 2900: errs.append("caption over LinkedIn's 3000-character limit")
    return errs


def build(spec_path):
    spec_path = pathlib.Path(spec_path).resolve()
    spec = json.loads(spec_path.read_text())
    spec["_base"] = spec_path.parent
    errs = validate(spec)
    if errs: sys.exit("spec errors:\n  " + "\n  ".join(errs))
    slug = spec["slug"]
    out = REPO / "dist" / slug
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True)
    spec["_out"] = str(out)

    page = out / "index.html"
    page.write_text(page_html(spec))
    uri = page.as_uri()

    dom = chrome("--dump-dom", uri).stdout
    m = re.search(r'<pre id="qa-out">(.*?)</pre>', dom, re.S)
    qa = json.loads(html.unescape(m.group(1))) if m else []
    (out / "qa.json").write_text(json.dumps(qa, indent=1))

    # Photo slides: bake photo + white fade + shadows into ONE flat 2x image per slide, keep text/logo as vector on top.
    # CSS masks, filters and blurred shadows otherwise become stacks of transparency groups in the PDF, which browser viewers
    # render slowly and at low resolution (soft/pixelated pages, pages that do not load).
    flats = {}
    bg_idx = [i for i, sl in enumerate(spec["slides"]) if (sl.get("visual") or {}).get("kind") == "bg"]
    flat_dir = out / "_flat"
    if bg_idx:
        if Image is None: sys.exit("Pillow is needed to flatten photo slides: pip install pillow")
        flat_dir.mkdir()
        for i in bg_idx:
            hp = flat_dir / f"s{i + 1}.html"; hp.write_text(page_html(spec, only=i, prep=True))
            png = flat_dir / f"s{i + 1}.png"
            chrome("--force-device-scale-factor=2", "--window-size=1080,1400", f"--screenshot={png}", hp.as_uri())   # taller window: headless viewport is shorter than --window-size
            if not png.exists(): sys.exit(f"could not flatten slide {i + 1}")
            jpg = flat_dir / f"s{i + 1}.jpg"
            Image.open(png).convert("RGB").crop((0, 0, 2160, 2160)).save(jpg, "JPEG", quality=93, optimize=True, subsampling=0)
            flats[i] = jpg.as_uri()
    pdf_page = out / "_pdf.html"; pdf_page.write_text(page_html(spec, flats=flats))

    pdf = out / f"{slug}-linkedin-carousel.pdf"
    chrome("--no-pdf-header-footer", f"--print-to-pdf={pdf}", pdf_page.as_uri())
    if not pdf.exists(): sys.exit("PDF export failed")
    pdf_page.unlink(missing_ok=True); shutil.rmtree(flat_dir, ignore_errors=True)
    subprocess.run(["pdftoppm", "-r", "96", "-png", str(pdf), str(out / "slide")], check=True)
    for p in out.glob("slide-*.png"):                       # slide-1.png (not slide-01.png)
        n = int(p.stem.split("-")[1]); p.rename(out / f"slide-{n}.png")

    alts = [f"Slide {i + 1}: {sl['alt']}" for i, sl in enumerate(spec["slides"]) if sl.get("alt")]
    if alts: (out / "alt-text.txt").write_text("\n".join(alts) + "\n")          # alt text for LinkedIn's image/document upload
    shutil.rmtree(out / "_ext", ignore_errors=True)          # extended photos were only needed for the render
    cap = (spec.get("caption", "").strip() + "\n\n" + " ".join(spec.get("hashtags", []))).strip()
    (out / "caption.txt").write_text(cap + "\n")

    bad = [r for r in qa if [x for x in r["problems"] if x["k"] != "box-lines"] or r["heading_lines"] > 6 or r["callout_lines"] > 3]
    print(f"built {out.relative_to(REPO)}  ({len(spec['slides'])} slides)")
    for r in qa:
        flag = "  <-- CHECK" if r in bad else ""
        print(f"  slide {r['slide']}: {r['layout']:<9} heading {r['heading_px']}px/{r['heading_lines']}L  body {r['body_px']}px  callout {r['callout_px']}px/{r['callout_lines']}L{flag}")
        for pr in [x for x in r["problems"] if x["k"] != "box-lines"]: print(f"      ! {pr['k']} still over by {pr['px']}px after auto-shrink: shorten the copy")
    if len(spec.get("hashtags", [])) > 8: print("  note: more than 8 hashtags; LinkedIn favours 3-5")
    rat = spec_path.parent / "rationale.json"
    if rat.exists():       # keep the design-rationale PDF in step with the slides
        subprocess.run([sys.executable, "-I", str(ROOT / "rationale.py"), str(rat)], check=True, capture_output=True)
        print(f"  + design rationale PDF")
    return out


def library_sheet():
    """Catalogue of every object, icon and scene (for choosing what to draw)."""
    cells = ['<div class="cat">']
    cells.append("<h2>Objects</h2><div class='row'>" + "".join(
        f'<figure><svg viewBox="0 0 120 220" width="120" height="220">{L.fit(n, 5, 10, 110, 200)}</svg><figcaption>{n}</figcaption></figure>' for n in L.OBJECTS) + "</div>")
    cells.append("<h2>Icons</h2><div class='row'>" + "".join(
        f'<figure><svg viewBox="0 0 90 90" width="90" height="90"><circle cx="45" cy="45" r="40" fill="#EAF6F0"/>{L.icon(n, 45, 45, size=46, sw=3.2)}</svg><figcaption>{n}</figcaption></figure>' for n in L.ICONS) + "</div>")
    demo = {"gap": {"scene": "gap"}, "hero": {"scene": "hero", "object": "can", "badges": ["leaf", "rupee", "people"]},
            "fork": {"scene": "fork", "options": [{"icon": "home"}, {"icon": "machine", "state": "go"}, {"icon": "bin"}, {"icon": "landfill", "state": "lost"}]},
            "loop": {"scene": "loop", "nodes": ["bottle", "machine", "coin"]},
            "steps": {"scene": "steps", "steps": ["bottle", "truck", "factory", "recycle"]},
            "stat": {"scene": "stat", "value": 72, "caption": "of packaging is never recovered", "icon": "recycle"},
            "ring": {"scene": "ring", "nodes": ["factory", "people", "truck", "recycle"]},
            "ring_card (consumer missing)": {"scene": "ring_card", "nodes": ["factory", {"icon": "people", "state": "lost"}, "truck", "recycle"]},
            "track": {"scene": "track", "nodes": ["factory", {"icon": "people", "state": "go"}, "truck", "recycle"]},
            "bridge": {"scene": "bridge"}, "flow": {"scene": "flow", "steps": ["bottle", "machine", "coin", "recycle"]}}
    cells.append("<h2>Scenes</h2><div class='row'>" + "".join(
        f'<figure class="sc"><div class="illus-demo">{S.render(v)[1]}</div><figcaption>{k}</figcaption></figure>' for k, v in demo.items()) + "</div></div>")
    css = ("body{font-family:Poppins,sans-serif;margin:24px;width:1500px}h2{margin:18px 0 8px}.row{display:flex;flex-wrap:wrap;gap:18px;align-items:flex-end}"
           "figure{text-align:center;font-size:13px}.sc svg{background:#EAF6F0;border-radius:18px}")
    fonts_css = (ASSETS / "fonts.css").read_text().replace("url('fonts/", f"url('{(ASSETS / 'fonts').as_uri()}/")
    out = REPO / "dist"; out.mkdir(exist_ok=True)
    page = out / "_library.html"
    page.write_text(f"<!doctype html><html><head><meta charset='utf-8'><style>{fonts_css}{css}</style></head><body>{L.DEFS}{''.join(cells)}</body></html>")
    chrome("--window-size=1560,3500", f"--screenshot={out / '_library.png'}", page.as_uri())
    print("wrote dist/_library.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("spec", nargs="?")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--library", action="store_true")
    a = ap.parse_args()
    if a.library: library_sheet()
    elif a.all:
        for f in sorted(glob.glob(str(REPO / "posts" / "*" / "post.json"))): build(f)
    elif a.spec: build(a.spec)
    else: ap.print_help()
