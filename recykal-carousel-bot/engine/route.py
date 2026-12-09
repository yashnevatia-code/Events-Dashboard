"""The 'route' layout: one green route that runs across every slide (same height at both edges), with an illustrated station for each term.
Slides: {"route": {"stations": [{"art": "deposit", "num": "01"}, ...], "mode": "cover" | "terms"}, "terms": [...], "closing": "..."}"""
import math
import library as L

G = L.G
T = 430            # y of the route on every slide
B = 388            # ground line the station art stands on
BAND = (150, 500)  # mint band, full bleed
COLS = (280, 800)  # station x on term slides (centres of the two text columns)
COVER_X = (106, 323, 540, 757, 974)


def _o(name, cx, base, h):
    ow, oh, _ = L.OBJECTS[name]
    w = ow * h / oh
    return L.fit(name, cx - w / 2, base - h, w, h, "bottom")


def _gauge(cx, base, k):
    R, sw = 82 * k, 20 * k
    cy = base - R - sw / 2 - 4 * k
    a0, a1 = math.radians(-225), math.radians(-225 + 270 * 0.72)      # a partial ring only: no figure is claimed
    pt = lambda a: (cx + R * math.cos(a), cy + R * math.sin(a))
    x0, y0 = pt(math.radians(-225)); xe, ye = pt(math.radians(45))
    x1, y1 = pt(a1)
    track = f'<path d="M{x0:.1f} {y0:.1f}A{R:.1f} {R:.1f} 0 1 1 {xe:.1f} {ye:.1f}" fill="none" stroke="#cfe6db" stroke-width="{sw:.1f}" stroke-linecap="round"/>'
    arc = f'<path d="M{x0:.1f} {y0:.1f}A{R:.1f} {R:.1f} 0 1 1 {x1:.1f} {y1:.1f}" fill="none" stroke="{G}" stroke-width="{sw:.1f}" stroke-linecap="round"/>'
    return track + arc + _o("bottle", cx, cy + 52 * k, 104 * k)


def art(kind, cx, k=1.0):
    H = 215 * k
    if kind == "deposit":
        return _o("bottle", cx - 50 * k, B, H) + _o("coin8", cx + 62 * k, B, 118 * k)
    if kind == "eligible":
        return _o("bottle", cx - 88 * k, B, H * .96) + _o("can", cx - 2 * k, B, H * .62) + _o("glass", cx + 78 * k, B, H * .80)
    if kind == "return":
        return _o("kiosk", cx - 70 * k, B, H * .86) + _o("machine", cx + 98 * k, B, H * .95)
    if kind == "refund":
        return (_o("bottle", cx - 98 * k, B, H * .80) + L.chevron(cx - 14 * k, B - 62 * k, 0, r=22 * k)
                + _o("coin8", cx + 82 * k, B, 128 * k) + _o("coin8", cx + 142 * k, B, 64 * k))
    if kind == "rate":
        return _gauge(cx, B, k)
    if kind == "loop":
        return (f'<circle cx="{cx}" cy="{B - 92}" r="104" fill="#cfe6db" opacity=".7"/><circle cx="{cx}" cy="{B - 92}" r="78" fill="#fff" stroke="{G}" stroke-width="7"/>'
                + L.icon("repeat3", cx, B - 92, size=112, sw=6, color=G))
    raise KeyError(kind)


def band_svg(r, cover=False):
    k = .68 if cover else 1.0
    xs = COVER_X if cover else COLS
    st = r["stations"]
    x_end = 1080 if (cover or not r.get("end")) else xs[len(st) - 1]
    parts = [f'<rect x="0" y="{BAND[0]}" width="1080" height="{BAND[1] - BAND[0]}" fill="#EAF6F0"/>']
    if r.get("end"):      # the route arrives in the closing loop symbol: run along, then up into it
        parts.append(f'<path d="M0 {T}H{x_end}V{B - 92 + 78}" fill="none" stroke="{G}" stroke-width="10" stroke-linejoin="round"/>')
    else:
        parts.append(f'<path d="M0 {T}H{x_end}" stroke="{G}" stroke-width="10" stroke-linecap="butt"/>')
    # chevron discs half-way between stations (and at the slide edge so the route reads as moving on)
    mids = [(xs[i] + xs[i + 1]) / 2 for i in range(len(st) - 1)]
    if not r.get("end") and not cover: mids.append(1010)
    for x in mids: parts.append(L.chevron(x, T, 0, r=17))
    for i, s in enumerate(st):
        x = xs[i]
        parts.append(art(s["art"], x, k))
        if s.get("num"):
            nr = 24 if cover else 32
            parts.append(f'<circle cx="{x}" cy="{T}" r="{nr + 8}" fill="#EAF6F0"/><circle cx="{x}" cy="{T}" r="{nr}" fill="{G}"/>'
                         f'<text x="{x}" y="{T + (9 if not cover else 8)}" text-anchor="middle" font-family="Poppins,sans-serif" font-weight="600" font-size="{26 if not cover else 21}" fill="#fff" letter-spacing=".5">{s["num"]}</text>')
    return f'<svg class="route" width="1080" height="1080" viewBox="0 0 1080 1080" aria-hidden="true">{"".join(parts)}</svg>'


# ───────── small illustrated tiles (minimal layout) ─────────

# ───────── stakeholder art (180x180 space, scaled with the tile) ─────────
_ST, _LN, _FL = "#b6c4be", "#c3d0ca", "#dfe8e4"

def _stake(kind):
    if kind == "gov":
        cols = "".join(f'<rect x="{x}" y="82" width="14" height="44" rx="2" fill="#fff" stroke="{_LN}" stroke-width="2.5"/>' for x in (38, 68, 98, 128))
        return (f'<path d="M28 72L90 36l62 36z" fill="{_FL}" stroke="{_ST}" stroke-width="3" stroke-linejoin="round"/><circle cx="90" cy="60" r="7" fill="{G}"/>'
                f'<rect x="30" y="74" width="120" height="8" rx="2" fill="#fff" stroke="{_LN}" stroke-width="2.5"/>{cols}'
                f'<rect x="26" y="126" width="128" height="9" rx="2" fill="{_FL}" stroke="{_ST}" stroke-width="2.5"/>'
                f'<rect x="20" y="135" width="140" height="12" rx="2" fill="{G}"/>')
    if kind == "operator":
        return (f'<rect x="32" y="32" width="116" height="104" rx="12" fill="#fff" stroke="{_LN}" stroke-width="3"/>'
                f'<path d="M32 58V44a12 12 0 0 1 12-12h92a12 12 0 0 1 12 12v14z" fill="{G}"/><circle cx="48" cy="45" r="3.5" fill="#fff"/><circle cx="60" cy="45" r="3.5" fill="#fff" opacity=".6"/>'
                f'<rect x="48" y="98" width="17" height="26" rx="3" fill="#cfe6db"/><rect x="74" y="84" width="17" height="40" rx="3" fill="#cfe6db"/><rect x="100" y="70" width="17" height="54" rx="3" fill="{G}"/>'
                f'<circle cx="140" cy="132" r="19" fill="{G}" stroke="#fff" stroke-width="4"/><path d="M131 132l6 6 12-13" fill="none" stroke="#fff" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>')
    if kind == "producers":
        return (f'<rect x="92" y="38" width="14" height="50" rx="2" fill="{_FL}" stroke="{_ST}" stroke-width="2.5"/>'
                f'<rect x="26" y="84" width="88" height="64" fill="#fff" stroke="{_LN}" stroke-width="3"/>'
                f'<path d="M26 84V58l29 18V58l29 18V58l30 18v8z" fill="{G}"/>'
                f'<rect x="36" y="100" width="16" height="14" rx="2" fill="#cfe6db"/><rect x="60" y="100" width="16" height="14" rx="2" fill="#cfe6db"/><rect x="86" y="114" width="18" height="34" rx="2" fill="{G}"/>'
                + L.fit("bottle", 120, 50, 44, 98, "bottom"))
    if kind == "retailers":
        return L.fit("kiosk", 12, 38, 104, 110, "bottom") + L.fit("machine", 110, 56, 60, 92, "bottom")
    if kind == "consumers":
        return (f'<path d="M26 150C26 108 44 94 68 94s42 14 42 56z" fill="{G}"/><path d="M52 94c4 10 28 10 32 0" fill="none" stroke="#fff" stroke-width="3" opacity=".7"/>'
                f'<circle cx="68" cy="60" r="21" fill="#f1f5f3" stroke="{_ST}" stroke-width="3"/>'
                + L.fit("bottle", 116, 46, 46, 104, "bottom"))
    if kind == "collection":
        return (f'<ellipse cx="90" cy="150" rx="74" ry="5" fill="#0b3d2e" opacity=".10"/>'
                f'<rect x="16" y="58" width="94" height="66" rx="7" fill="{G}"/>' + L.icon("repeat3", 63, 91, size=54, sw=4.2, color="#fff") +
                f'<path d="M114 76h24l20 22v26h-44z" fill="#fff" stroke="{_LN}" stroke-width="3" stroke-linejoin="round"/><path d="M122 84h13l12 14h-25z" fill="#cfe6db"/>'
                f'<rect x="14" y="122" width="148" height="9" rx="3" fill="{_ST}"/>'
                f'<circle cx="44" cy="134" r="14" fill="#1d2b27"/><circle cx="44" cy="134" r="6" fill="{_FL}"/><circle cx="134" cy="134" r="14" fill="#1d2b27"/><circle cx="134" cy="134" r="6" fill="{_FL}"/>')
    return None


def tile(kind, size=210, green=False):
    s = size; u = s / 180.0
    bg = G if green else "#EAF6F0"
    out = [f'<rect width="{s}" height="{s}" rx="{36 * u:.0f}" fill="{bg}"/>']
    base = 150 * u
    if kind == "deposit":
        out += [_o("bottle", 66 * u, base, 134 * u), _o("coin8", 126 * u, base, 74 * u)]
    elif kind == "eligible":
        out += [_o("bottle", 50 * u, base, 118 * u), _o("can", 95 * u, base, 74 * u), _o("glass", 136 * u, base, 98 * u)]
    elif kind == "return":
        out += [_o("machine", 90 * u, base + 4 * u, 128 * u)]
    elif kind == "refund":
        out += [_o("coin8", 90 * u, 124 * u, 66 * u), L.icon("repeat", 90 * u, 90 * u, size=146 * u, sw=5 * u, color=G)]
    elif kind == "rate":
        out += [_gauge(90 * u, 164 * u, .74 * u)]
    elif _stake(kind) is not None:
        out.append(f'<g transform="scale({u:.4f})">{_stake(kind)}</g>')
    elif kind == "loop":
        out += [L.icon("repeat3", 90 * u, 92 * u, size=130 * u, sw=5.5 * u, color="#fff")]
    else:
        raise KeyError(kind)
    return f'<svg class="tile" width="{s}" height="{s}" viewBox="0 0 {s} {s}" aria-hidden="true">{"".join(out)}</svg>'
