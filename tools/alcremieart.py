# -*- coding: utf-8 -*-
"""Pull Alcremie's decoration motifs and cream colours out of the Cobblemon textures.

The wiki wants a picture of all 63 forms. There is no per-form sprite to use - Alcremie is a
3D bedrock model, and its cream textures are UV atlases that look like nothing at all when
shown flat. What IS usable: each decoration texture carries the motif itself (a row of stars,
hearts, clovers) as a small band at the bottom of the atlas, and each cream texture yields a
real palette. So the page shows the motif over the cream's own colours - 7 images and 9
gradients composing 63 cells, rather than 63 unavailable renders.

Run locally (needs Pillow); paste the printed literals into build3.py, which builds on the
server where Pillow is not installed.

    python tools/alcremieart.py <cobblemon jar>
"""
import base64, collections, io, sys, zipfile
from PIL import Image

JAR = sys.argv[1] if len(sys.argv) > 1 else "X:/claude-tmp/cm.jar"
BASE = "assets/cobblemon/textures/pokemon/0869_alcremie/"
DECOS = [("strawberry", "strawberry"), ("berry", "berry"), ("love", "heart"),
         ("star", "star"), ("clover", "clover"), ("flower", "flower"),
         ("ribbon", "ribbon")]
CREAMS = [("vanilla", "vanilla"), ("ruby", "ruby"), ("ruby_swirl", "rubyswirl"),
          ("caramel_swirl", "caramel"), ("matcha", "matcha"), ("mint", "mint"),
          ("lemon", "lemon"), ("salted", "salted"), ("rainbow_swirl", "rainbowswirl")]
z = zipfile.ZipFile(JAR)


def load(f):
    return Image.open(io.BytesIO(z.read(BASE + "alcremie_%s.png" % f))).convert("RGBA")


def motif(im):
    """The most substantial contiguous band of opaque rows in the atlas.

    The atlas holds body-part UVs plus one strip of the repeated ornament. Anchoring on the
    single widest ROW picked a 2px sliver for star; taking the bottom-most band picked a stray
    UV patch for strawberry. Scoring whole bands by total opaque pixels gets the ornament for
    all seven.
    """
    px = im.load()
    width = [sum(1 for x in range(im.width) if px[x, y][3] > 8) for y in range(im.height)]
    bands, cur = [], None
    for y, w in enumerate(width + [0]):
        if w:
            cur = (y, y) if cur is None else (cur[0], y)
        elif cur:
            bands.append(cur)
            cur = None
    best = max(bands, key=lambda b: sum(width[b[0]:b[1] + 1]))
    # Within that band the ornament strip sits at the BOTTOM and is wide; a body-part UV
    # often sits directly above it with no blank row between, so split on width.
    wmax = max(width[best[0]:best[1] + 1])
    top = best[1]
    while top - 1 >= best[0] and width[top - 1] >= wmax * 0.5:
        top -= 1
    # Strawberry's ornament is one large berry rather than a repeated row, so the width
    # split collapses it to a 6px sliver. If that happens, keep the whole band.
    if sum(width[top:best[1] + 1]) < 0.25 * sum(width[best[0]:best[1] + 1]):
        top = best[0]
    band = im.crop((0, top, im.width, best[1] + 1))
    bb = band.getbbox()
    return band.crop(bb) if bb else band


print("_ALC_MOTIF = {")
for name, f in DECOS:
    m = motif(load(f + "_decoration"))
    m = m.resize((m.width * 6, m.height * 6), Image.NEAREST)
    buf = io.BytesIO()
    m.save(buf, "PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode()
    print("    '%s': '%s'," % (name, b64))
    print("    # %dx%d, %d bytes" % (m.width, m.height, len(b64)), file=sys.stderr)
print("}")

print("_ALC_COLOR = {")
for name, f in CREAMS:
    im = load(f)
    px = im.load()
    c = collections.Counter()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a > 200:
                c[(r, g, b)] += 1
    # distinct stops, not just the top few near-identical shades: a swirl cream really is
    # two creams blended, and the gradient is the only thing conveying that.
    stops = []
    for (r, g, b), _ in c.most_common(40):
        if all(abs(r - pr) + abs(g - pg) + abs(b - pb) > 60 for pr, pg, pb in stops):
            stops.append((r, g, b))
        if len(stops) == 3:
            break
    print("    '%s': [%s]," % (name, ", ".join("'#%02x%02x%02x'" % s for s in stops)))
print("}")
