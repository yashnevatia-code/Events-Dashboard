"""Storyboard sketches of the six candidate PHOTO concepts for the stakeholders blog header (no OpenArt credits used).
    python3 -I engine/photo_concepts.py -> dist/blog-header-stakeholders/concept-{1..6}.png + concepts-sheet.png + concepts.md"""
import pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import library as L, blog_header as B   # noqa: E402

OUT = B.OUT; G = "#049769"
SK = "#EAF6F0"; GR = "#C9D6D0"; DK = "#2b3a35"


def person(x, y, s, col, head="#F1D6BF"):
    """head + shoulders silhouette, x = centre, y = bottom of shoulders, s = shoulder width"""
    h = s * .34
    return (f'<path d="M{x - s / 2} {y} q0 {-s * .62} {s / 2} {-s * .62} q{s / 2} 0 {s / 2} {s * .62}z" fill="{col}"/>'
            f'<circle cx="{x}" cy="{y - s * .62 - h * .55}" r="{h}" fill="{head}"/>')


def hand(x, y, rot, col="#F1D6BF"):
    return (f'<g transform="translate({x} {y}) rotate({rot})"><rect x="-26" y="0" width="52" height="150" rx="26" fill="{col}"/>'
            f'<rect x="-34" y="-46" width="68" height="70" rx="30" fill="{col}"/></g>')


def tag(x, y, t, w=170):
    return (f'<rect x="{x - w / 2}" y="{y - 20}" width="{w}" height="40" rx="20" fill="#fff" stroke="#D5E5DD" stroke-width="2.5"/>'
            f'<text x="{x}" y="{y + 7}" text-anchor="middle" font-family="Poppins" font-weight="600" font-size="19" fill="#0d1613">{t}</text>')


def c1():  # one bottle, many hands
    o = [L.fit("bottle", 456 - 80, 170, 160, 470, "bottom").replace("bottom", "bottom")]
    o = [f'<ellipse cx="456" cy="700" rx="300" ry="34" fill="#d6e8df"/>', L.fit("bottle", 306, 150, 300, 540, "center")]
    cols = ["#1f2d29", "#049769", "#9bb0a8", "#6b8a7e", "#3b5a4e", "#c8b08f"]
    for i, (x, y, r) in enumerate([(160, 250, 70), (150, 470, 100), (260, 650, 125), (760, 250, -70), (770, 470, -100), (660, 650, -125)]):
        o.append(hand(x, y, r))
    for (x, y, t) in [(150, 150, "Government"), (160, 380, "Producers"), (190, 790, "Retailers"), (760, 150, "Operators"), (760, 380, "Consumers"), (730, 790, "Recyclers")]:
        o.append(tag(x, y, t, 150))
    return "".join(o)


def c2():  # team portrait at return point
    o = ['<rect x="0" y="0" width="913" height="854" fill="#EAF6F0"/><rect x="0" y="640" width="913" height="214" fill="#d6e8df"/>',
         L.fit("machine", 520, 150, 330, 500, "bottom"), L.fit("crate", 70, 460, 190, 190, "bottom")]
    cols = ["#1f2d29", "#049769", "#6b8a7e", "#3b5a4e", "#9bb0a8", "#049769"]
    xs = [170, 300, 430, 560, 690, 810]
    for i, x in enumerate(xs):
        o.append(person(x, 800 + (i % 2) * -30, 150 + (i % 2) * 14, cols[i]))
    o.append(tag(456, 90, "Team portrait at the return point", 520))
    return "".join(o)


def c3():  # front of store vs behind the scenes
    o = [f'<rect x="0" y="0" width="456" height="854" fill="#EAF6F0"/><rect x="456" y="0" width="457" height="854" fill="#dfe8e4"/>',
         f'<rect x="454" y="0" width="5" height="854" fill="#fff"/>',
         L.fit("kiosk", 40, 170, 380, 420, "bottom"), L.fit("machine", 250, 300, 190, 300, "bottom"), person(150, 780, 190, "#049769"),
         L.fit("crate", 500, 260, 170, 170, "bottom"), L.fit("bag", 700, 280, 150, 170, "bottom"),
         '<rect x="520" y="520" width="360" height="190" rx="18" fill="#fff" stroke="#c3d0ca" stroke-width="3"/><circle cx="600" cy="740" r="34" fill="#2b3a35"/><circle cx="800" cy="740" r="34" fill="#2b3a35"/>'
         + L.fit("crate", 560, 440, 130, 130, "bottom") + L.fit("crate", 700, 440, 130, 130, "bottom"),
         tag(228, 90, "Front of store", 200), tag(684, 90, "Behind the scenes", 240)]
    return "".join(o)


def c4():  # around the table, top-down
    o = ['<rect x="0" y="0" width="913" height="854" fill="#EAF6F0"/>',
         '<ellipse cx="456" cy="430" rx="300" ry="230" fill="#fff" stroke="#D5E5DD" stroke-width="4"/>',
         L.fit("bottle", 416, 330, 80, 190, "center"), L.fit("coin8", 395, 440, 70, 70, "center"), L.fit("can", 480, 400, 60, 100, "center")]
    import math
    cols = ["#1f2d29", "#049769", "#9bb0a8", "#6b8a7e", "#3b5a4e", "#c8b08f"]
    for i in range(6):
        a = math.radians(-90 + 60 * i); x = 456 + 405 * math.cos(a) * 1.0; y = 430 + 355 * math.sin(a)
        o.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="62" fill="{cols[i]}"/><circle cx="{x:.0f}" cy="{y:.0f}" r="36" fill="#F1D6BF"/>')
    o.append(tag(456, 822, "Six seats, one table", 300))
    return "".join(o)


def c5():  # flat-lay objects
    o = ['<rect x="0" y="0" width="913" height="854" fill="#dfeee7"/>',
         '<rect x="90" y="120" width="300" height="400" rx="14" fill="#fff" stroke="#cfdcd5" stroke-width="3" transform="rotate(-6 240 320)"/>',
         '<g transform="rotate(-6 240 320)"><rect x="130" y="170" width="220" height="14" rx="7" fill="#C9D6D0"/><rect x="130" y="210" width="170" height="14" rx="7" fill="#C9D6D0"/><rect x="130" y="250" width="200" height="14" rx="7" fill="#C9D6D0"/><rect x="130" y="440" width="120" height="30" rx="8" fill="#049769"/></g>',
         L.fit("bottle", 470, 90, 130, 330, "center"), L.fit("can", 640, 140, 110, 190, "center"), L.fit("glass", 770, 150, 100, 170, "center"),
         L.fit("coin8", 470, 500, 160, 160, "center"), L.fit("bag", 660, 460, 190, 230, "center"), L.fit("crate", 280, 560, 210, 200, "center"),
         '<circle cx="760" cy="720" r="70" fill="#049769" opacity=".9"/><path d="M730 720 l22 22 l44 -48" stroke="#fff" stroke-width="12" fill="none" stroke-linecap="round" stroke-linejoin="round"/>',
         tag(456, 810, "Flat-lay of the scheme", 320)]
    return "".join(o)


def c6():  # route in three frames
    o = ['<rect x="0" y="0" width="913" height="854" fill="#EAF6F0"/>']
    fr = [(44, "Buy & drink"), (330, "Return & refund"), (616, "Collect & recycle")]
    for i, (x, t) in enumerate(fr):
        o.append(f'<rect x="{x}" y="170" width="253" height="520" rx="24" fill="#fff" stroke="#D5E5DD" stroke-width="3"/>')
        o.append(tag(x + 126, 740, t, 230))
    o += [person(170, 560, 150, "#049769"), L.fit("bottle", 130, 260, 80, 190, "center"),
          L.fit("machine", 360, 250, 195, 330, "bottom"), person(500, 670, 100, "#1f2d29"),
          L.fit("crate", 690, 250, 110, 120, "center"), L.fit("kiosk", 640, 410, 150, 150, "bottom"), L.fit("bag", 770, 450, 90, 120, "bottom")]
    o += [L.chevron(298, 430, 0, r=20), L.chevron(584, 430, 0, r=20)]
    return "".join(o)


CONC = [(c1, "1 · One bottle, many hands", "Close-up of a single clear PET bottle on a soft green backdrop, six different hands (a civil servant in a blazer, a factory worker in gloves, a shop assistant in an apron, a consumer, a truck driver, a recycler) reaching in from the edges toward the bottle, shallow depth of field, bright natural light, clean editorial photography."),
        (c2, "2 · Team portrait at the return point", "Group portrait of six people from different roles smiling in front of a modern supermarket reverse vending machine, empty bottles in crates beside them, bright retail interior, shallow depth of field, editorial photography, space on the left of the frame."),
        (c3, "3 · Front of store vs behind the scenes", "Split-scene photo: left, a shopper returning bottles at a reverse vending machine in a bright supermarket; right, a warehouse worker loading crates of collected bottles onto a truck, clean modern editorial look, matching light on both sides."),
        (c4, "4 · Around the table", "Top-down photo of six diverse professionals around a round table in a meeting, a single clear bottle in the middle, laptops and notes, bright office, soft natural light, editorial photography."),
        (c5, "5 · Stakeholder flat-lay", "Top-down flat-lay on a soft mint surface: clear PET bottle, aluminium can, glass bottle, a coin, a reusable bag, a small crate, a printed receipt and a clipboard, neat spacing, soft shadows, clean editorial still life."),
        (c6, "6 · The bottle's route in three frames", "Triptych of three matching photos: a hand placing a bottle on a shelf; a shopper feeding the same bottle into a reverse vending machine; crates of bottles loaded for recycling. Consistent light and colour grade.")]


def main():
    import glob
    OUT.mkdir(parents=True, exist_ok=True)
    md = ["# Photo concepts (sketches, no OpenArt credits used)\n"]
    for i, (fn, name, prompt) in enumerate(CONC, 1):
        f = OUT / f"concept-{i}.html"; f.write_text(B.page(fn()))
        subprocess.run([B.chrome(), "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                        "--virtual-time-budget=8000", "--window-size=1669,942", "--force-device-scale-factor=1",
                        f"--screenshot={OUT / f'concept-{i}.png'}", f.as_uri()], capture_output=True)
        md.append(f"## {name}\n{prompt}\n")
    (OUT / "concepts.md").write_text("\n".join(md))


if __name__ == "__main__":
    main()
