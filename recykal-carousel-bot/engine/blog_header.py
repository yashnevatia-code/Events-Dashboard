"""Blog header with an ILLUSTRATION on the right (white page, title left, rounded mint panel right).
    python3 -I engine/blog_header.py            -> dist/blog-header-stakeholders/illustration-{A,B,C}.png + sheet
The stakeholder art comes from route._stake() (same drawings as the carousel tiles)."""
import math, pathlib, subprocess, sys, glob
ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import library as L, route as R   # noqa: E402

G = L.G; A = ROOT / "assets"; OUT = ROOT.parent / "dist" / "blog-header-stakeholders"
LABEL = {"gov": "GOVERNMENT AND<br>REGULATORS", "operator": "SCHEME<br>OPERATORS", "producers": "PRODUCERS AND<br>BRAND OWNERS",
         "retailers": "RETAILERS AND<br>RETURN POINTS", "consumers": "CONSUMERS", "collection": "COLLECTION AND<br>RECYCLING PARTNERS"}
SHORT = {"gov": "GOVERNMENT", "operator": "OPERATORS", "producers": "PRODUCERS", "retailers": "RETAILERS", "consumers": "CONSUMERS", "collection": "RECYCLERS"}


def art(kind, x, y, size):
    return f'<g transform="translate({x - size / 2:.1f} {y - size / 2:.1f}) scale({size / 180:.4f})">{R._stake(kind)}</g>'


def sq(x, y, size, fill, r=.2, stroke=None):
    s = f' stroke="{stroke}" stroke-width="3"' if stroke else ""
    return f'<rect x="{x - size / 2:.1f}" y="{y - size / 2:.1f}" width="{size}" height="{size}" rx="{size * r:.0f}" fill="{fill}"{s}/>'


def label(x, y, text, size=21, w=600):
    return f'<foreignObject x="{x - 150}" y="{y}" width="300" height="70"><div xmlns="http://www.w3.org/1999/xhtml" class="lb" style="font-size:{size}px">{text}</div></foreignObject>'


def ring():
    cx, cy, rx, ry = 456, 410, 322, 292
    kinds = ["gov", "operator", "producers", "retailers", "consumers", "collection"]
    pos = lambda a: (cx + rx * math.cos(a), cy + ry * math.sin(a))
    o = [f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="{G}" stroke-width="4" stroke-dasharray="2 12" stroke-linecap="round" opacity=".7"/>']
    for i in range(6):                         # chevrons half-way between nodes, pointing clockwise
        a = math.radians(-90 + 60 * i + 30); x, y = pos(a)
        tx, ty = -rx * math.sin(a), ry * math.cos(a); o.append(L.chevron(x, y, math.degrees(math.atan2(ty, tx)), r=17))
    for i, k in enumerate(kinds):
        x, y = pos(math.radians(-90 + 60 * i))
        o.append(sq(x, y, 150, "#fff", .22, "#D5E5DD") + art(k, x, y, 134) + label(x, y + 88, SHORT[k], 20))
    o.append(f'<circle cx="{cx}" cy="{cy}" r="108" fill="#fff" stroke="#D5E5DD" stroke-width="3"/><circle cx="{cx}" cy="{cy}" r="88" fill="#EAF6F0"/>'
             + L.fit("bottle", cx - 64, cy - 78, 64, 150, "bottom") + L.fit("coin8", cx + 4, cy - 6, 66, 66, "bottom")
             + f'<path d="M{cx - 26} {cy + 92}" />')
    return "".join(o)


def framework():
    o = ['<g transform="translate(0 112)">',
         f'<rect x="44" y="0" width="825" height="318" rx="30" fill="#fff" stroke="#D5E5DD" stroke-width="3"/>']
    for k, x in (("gov", 250), ("operator", 663)):
        o.append(sq(x, 120, 176, "#EAF6F0", .2) + art(k, x, 120, 176) + label(x, 226, LABEL[k], 20))
    o.append(L.chevron(456, 352, 90, r=24))
    o.append(f'<rect x="44" y="396" width="825" height="270" rx="30" fill="#fff" stroke="#D5E5DD" stroke-width="3"/>')
    xs = [44 + 825 / 4 * (i + .5) for i in range(4)]
    for (k), x in zip(("producers", "retailers", "consumers", "collection"), xs):
        o.append(sq(x, 488, 142, "#EAF6F0", .2) + art(k, x, 488, 142) + label(x, 578, LABEL[k], 17))
    for i in range(3): o.append(L.chevron((xs[i] + xs[i + 1]) / 2, 488, 0, r=17))
    o.append("</g>")
    return "".join(o)


def grid():
    o = ['<g transform="translate(0 78)">']
    ks = ["gov", "operator", "producers", "retailers", "consumers", "collection"]
    for i, k in enumerate(ks):
        c, r = i % 3, i // 3; x = 34 + c * 292; y = r * 352
        o.append(f'<rect x="{x}" y="{y}" width="256" height="318" rx="28" fill="#fff" stroke="#D5E5DD" stroke-width="3"/>')
        o.append(sq(x + 128, y + 112, 168, "#EAF6F0", .2) + art(k, x + 128, y + 112, 168) + label(x + 128, y + 220, LABEL[k], 22))
    o.append("</g>")
    return "".join(o)


def page(inner):
    fonts = (A / "fonts.css").read_text().replace("url('fonts/", f"url('{(A / 'fonts').as_uri()}/")
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>{fonts}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1669px;height:942px;overflow:hidden;background:#fff;font-family:Poppins,sans-serif}}
.h{{position:relative;width:1669px;height:942px;background:#fff}}
.logo{{position:absolute;left:84px;top:62px;width:220px}}
.ph{{position:absolute;left:712px;top:44px;width:913px;height:854px;border-radius:34px;overflow:hidden;background:#EAF6F0}}
.t{{position:absolute;left:84px;top:50%;transform:translateY(-44%);width:590px;color:#000}}
.t h1{{font-weight:800;font-size:86px;line-height:1.05;letter-spacing:-1px;text-transform:uppercase}}
.t .r{{width:84px;height:6px;background:#049769;margin:36px 0 32px}}
.t p{{font-weight:800;font-size:38px;line-height:1.24;letter-spacing:-.2px;text-transform:uppercase}} .t p .g{{color:#049769}}
.lb{{text-align:center;font-weight:600;letter-spacing:.4px;line-height:1.2;color:#0d1613}}
</style></head><body>{L.DEFS}<div class="h"><img class="logo" src="{(A / 'logo.svg').as_uri()}" alt="">
<div class="ph"><svg width="913" height="854" viewBox="0 0 913 854">{inner}</svg></div>
<div class="t"><h1>Beyond the<br>Refund:</h1><div class="r"></div><p>Understanding the Stakeholders Behind a <span class="g">Deposit Refund Scheme</span></p></div></div></body></html>'''


def chrome():
    return sorted(glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome"))[-1]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in (("A", ring), ("B", framework), ("C", grid)):
        f = OUT / f"illustration-{name}.html"; f.write_text(page(fn()))
        subprocess.run([chrome(), "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                        "--virtual-time-budget=8000", "--window-size=1669,942", "--force-device-scale-factor=1",
                        f"--screenshot={OUT / ('illustration-' + name + '.png')}", f.as_uri()], capture_output=True)
        print("wrote", OUT / f"illustration-{name}.png")


if __name__ == "__main__":
    main()
