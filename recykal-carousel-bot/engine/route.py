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


# ───────── illustrated tiles (minimal layout): solid DRS-green tile, the original illustrations with their colours inverted ─────────
_BODY = ("url(#glass)", "url(#metal)", "url(#gglass)", "#fff", "#eef3f1", "#f4faf7", "#e3eae7", "#e8eeeb")
_LINE = ("#a9bab4", "#c3d0ca", "#1a6e50")
_DARK = ("#0d1613", "#12302a", "#1d2b27")


def _inv(name, cx, base, h):
    """The illustration with green and white swapped: accents (labels, coin, cap) turn white, bodies take the tile's green, outlines go light mint."""
    ow, oh, inner = L.OBJECTS[name]
    inner = inner.replace(f'"{G}"', '"@A"')
    for c in _BODY: inner = inner.replace(f'"{c}"', f'"{G}"')
    for c in _LINE: inner = inner.replace(f'"{c}"', '"#cfeadd"')
    for c in _DARK: inner = inner.replace(f'"{c}"', '"#035f43"')
    inner = inner.replace('"@A"', '"#fff"')
    w = ow * h / oh
    return f'<svg x="{cx - w / 2:.1f}" y="{base - h:.1f}" width="{w:.1f}" height="{h:.1f}" viewBox="0 0 {ow} {oh}">{inner}</svg>'


def _inv_gauge(cx, base, k):
    R, sw = 82 * k, 20 * k
    cy = base - R - sw / 2 - 4 * k
    pt = lambda a: (cx + R * math.cos(a), cy + R * math.sin(a))
    x0, y0 = pt(math.radians(-225)); xe, ye = pt(math.radians(45)); x1, y1 = pt(math.radians(-225 + 270 * 0.72))
    return (f'<path d="M{x0:.1f} {y0:.1f}A{R:.1f} {R:.1f} 0 1 1 {xe:.1f} {ye:.1f}" fill="none" stroke="#fff" stroke-opacity=".32" stroke-width="{sw:.1f}" stroke-linecap="round"/>'
            f'<path d="M{x0:.1f} {y0:.1f}A{R:.1f} {R:.1f} 0 1 1 {x1:.1f} {y1:.1f}" fill="none" stroke="#fff" stroke-width="{sw:.1f}" stroke-linecap="round"/>'
            + _inv("bottle", cx, cy + 52 * k, 104 * k))


def tile(kind, size=210, green=True):
    s = size; u = s / 180.0; base = 150 * u
    out = [f'<rect width="{s}" height="{s}" rx="{36 * u:.0f}" fill="{G}"/>']
    if kind == "deposit":
        out += [_inv("bottle", 66 * u, base, 134 * u), _inv("coin8", 126 * u, base, 74 * u)]
    elif kind == "eligible":
        out += [_inv("bottle", 50 * u, base, 118 * u), _inv("can", 95 * u, base, 74 * u), _inv("glass", 136 * u, base, 98 * u)]
    elif kind == "return":
        out += [_inv("machine", 90 * u, base + 4 * u, 128 * u)]
    elif kind == "refund":
        out += [_inv("coin8", 90 * u, 124 * u, 66 * u), L.icon("repeat", 90 * u, 90 * u, size=146 * u, sw=5 * u, color="#fff")]
    elif kind == "rate":
        out += [_inv_gauge(90 * u, 164 * u, .74 * u)]
    elif kind == "loop":
        out += [L.icon("repeat3", 90 * u, 92 * u, size=130 * u, sw=5.5 * u, color="#fff")]
    else:
        raise KeyError(kind)
    return f'<svg class="tile" width="{s}" height="{s}" viewBox="0 0 {s} {s}" aria-hidden="true">{"".join(out)}</svg>'
