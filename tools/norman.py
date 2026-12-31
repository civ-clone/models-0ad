"""norman.py <art_dir> <out_dir> : makes what 0 A.D. hasn't got of 1066, for the units of civ.one's Norman Conquest.

0 A.D. is ancient, so nobody in it wears a nasal helm or carries a kite shield. This makes those (as COLLADA meshes and
PNG textures) and the actors that dress 0 A.D.'s bodies, heads, horses and poses in them, laid out in <out_dir> as
0 A.D. lays out its own art, for convert.py to build as it builds any actor:

- made/*.dae, made/*.png: helms with their coifs, crowns, kite and round shields, the Dane axe, the baton, lances,
  banners, and an open ship. The shapes and the pictures are this script's own, drawn after how things are known to
  have looked in 1066, and taken from no picture of them.
- made/body/*.png: 0 A.D.'s own tunics (`skeletal/germ/tunic_*`), dyed, or covered in a hauberk's mail. So these are
  adapted from 0 A.D.'s art, as the models are.
- actors/made/*.xml: the units.

The owner's colour goes where a texture's alpha is 0, as 0 A.D. has it. Reads 0 A.D.'s files as data only, and needs
only Python 3. The same art makes the same files.
"""
import math
import os
import random
import sys

if len(sys.argv) != 3:
    sys.exit(__doc__)
ART, OUT = sys.argv[1:]

# convert.py's own reader and writer of PNGs, without running it: its functions, and nothing after them.
HERE = os.path.dirname(os.path.abspath(__file__))


def converters():
    """convert.py's png and png_decode."""
    import ast
    import struct
    import zlib

    tree = ast.parse(open(os.path.join(HERE, 'convert.py')).read())
    wanted = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ('png', 'png_decode')]
    names = {'struct': struct, 'zlib': zlib, 'WIDEST': 8192}
    exec(compile(ast.Module(wanted, []), 'convert.py', 'exec'), names)
    return names['png'], names['png_decode']


png, png_decode = converters()


def write(rel, data):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data if isinstance(data, bytes) else data.encode())


# ---- pictures

OWNER = (225, 222, 214)  # what's painted under the owner's colour: near white, so the colour shows as it is


class Picture:
    """Rows of [r, g, b, a], from the top. A colour is (r, g, b), solid, or (r, g, b, 0), the owner's."""

    def __init__(self, width, height, colour=(0, 0, 0)):
        self.w, self.h = width, height
        self.rows = [[self.of(colour) for _ in range(width)] for _ in range(height)]

    @staticmethod
    def of(colour):
        return [*colour[:3], colour[3] if len(colour) > 3 else 255]

    def shape(self, inside, colour, box=None):
        """Fills where `inside(x, y)` is true of a texel's middle, in shares of the picture (0 to 1), its edges
        smoothed over four samples."""
        x0, y0, x1, y1 = box or (0, 0, 1, 1)
        colour = self.of(colour)
        for y in range(max(0, int(y0 * self.h)), min(self.h, math.ceil(y1 * self.h))):
            for x in range(max(0, int(x0 * self.w)), min(self.w, math.ceil(x1 * self.w))):
                hits = sum(
                    inside((x + dx) / self.w, (y + dy) / self.h) for dx in (0.25, 0.75) for dy in (0.25, 0.75)
                )
                if hits:
                    old = self.rows[y][x]
                    self.rows[y][x] = [o + (c - o) * hits / 4 for o, c in zip(old, colour)]
        return self

    def rect(self, x0, y0, x1, y1, colour):
        return self.shape(lambda x, y: x0 <= x < x1 and y0 <= y < y1, colour, (x0, y0, x1, y1))

    def disc(self, cx, cy, r, colour, inner=0):
        """A round of radius `r` (a share of the width), or a ring."""
        k = self.h / self.w
        return self.shape(lambda x, y: inner <= math.hypot(x - cx, (y - cy) * k) < r, colour)

    def polygon(self, points, colour):
        def inside(x, y):
            odd = False
            for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
                if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                    odd = not odd
            return odd

        xs, ys = [p[0] for p in points], [p[1] for p in points]
        return self.shape(inside, colour, (min(xs), min(ys), max(xs), max(ys)))

    def stroke(self, points, width, colour):
        """A line through `points`, `width` wide (one width, or one at each point)."""
        widths = [width] * len(points) if isinstance(width, (int, float)) else width
        for (a, wa), (b, wb) in zip(zip(points, widths), list(zip(points, widths))[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            length = dx * dx + dy * dy or 1e-9

            def inside(x, y):
                t = max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / length))
                return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy) < (wa + (wb - wa) * t) / 2

            m = max(wa, wb)
            self.shape(inside, colour, (min(a[0], b[0]) - m, min(a[1], b[1]) - m, max(a[0], b[0]) + m, max(a[1], b[1]) + m))
        return self

    def light(self, shade):
        """Multiplies each texel's colour by `shade(x, y)`."""
        for y, row in enumerate(self.rows):
            for x, texel in enumerate(row):
                k = shade((x + 0.5) / self.w, (y + 0.5) / self.h)
                row[x] = [*(c * k for c in texel[:3]), texel[3]]
        return self

    def save(self, rel):
        data = bytes(max(0, min(255, round(c))) for row in self.rows for texel in row for c in texel)
        write(f'textures/skins/{rel}', png(self.w, self.h, data))
        return rel


def grain(seed, across, along, rough):
    """Streaks along the picture, as of planks or brushed iron: `across` of them, each `along` long, `rough` strong."""
    dice = random.Random(seed)
    table = [[dice.uniform(-1, 1) for _ in range(along)] for _ in range(across)]

    def shade(x, y):
        u, v = x * across, y * along
        i, j = int(u) % across, int(v) % along
        t = v - int(v)
        return 1 + rough * (table[i][j] * (1 - t) + table[i][(j + 1) % along] * t)

    return shade


# What the small things are cut from, side by side: each a column of the picture, by its middle.
STUFF = ['steel', 'gold', 'wood', 'leather', 'iron', 'mail', 'tan', 'white']


def stuff():
    p = Picture(256, 64)
    colours = {
        'steel': (150, 156, 166), 'gold': (222, 172, 58), 'wood': (124, 86, 50), 'leather': (84, 54, 32),
        'iron': (74, 78, 86), 'mail': (128, 132, 140), 'tan': (176, 134, 88), 'white': (228, 222, 206),
    }
    for i, name in enumerate(STUFF):
        p.rect(i / 8, 0, (i + 1) / 8, 1, colours[name])
    streaks = grain(1, 64, 5, 0.10)
    p.light(lambda x, y: streaks(x, y) * (1.10 - 0.25 * y))
    mail = STUFF.index('mail') * 32
    for y in range(64):
        for x in range(32):
            k = rings(x, y, 6)
            p.rows[y][mail + x][:3] = [c * k for c in (132, 137, 146)]
    p.save('made/stuff.png')


def rings(x, y, size):
    """Mail, at a texel: rows of rings `size` wide, each row half a ring along from the last."""
    row = int(y // (size * 0.6))
    u = ((x + (size / 2 if row % 2 else 0)) % size) / size - 0.5
    v = ((y % (size * 0.6)) / (size * 0.6)) - 0.5
    r = math.hypot(u, v * 0.9)
    return 1.24 if 0.24 < r < 0.5 else 0.60


def cell(name, u=0.5, v=0.5):
    """Where in `stuff.png` something is cut from: a column's `u` across it and `v` down, both 0 to 1."""
    i = STUFF.index(name)
    return ((i + 0.12 + 0.76 * u) / 8, 1 - (0.03 + 0.94 * v))


# ---- meshes: z up, a man's front to -y, as 0 A.D.'s props are.


class Mesh:
    def __init__(self):
        self.corners = []  # (position, normal, uv), three to a triangle
        self.points = {}  # a point for props: its name, where, its turn about up, and its scale

    def grid(self, points, uvs, both=False, flip=False, creased=False):
        """A sheet of rows of points, each with its place in the picture. Its face is where its rows run right and
        down as it's looked at. Its normals are smoothed over it, unless it's creased."""
        R, C = len(points), len(points[0])

        def sub(a, b):
            return [a[k] - b[k] for k in range(3)]

        def cross(a, b):
            return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]

        def unit(n):
            length = math.sqrt(sum(c * c for c in n)) or 1
            return [c / length for c in n]

        sums = [[[0, 0, 0] for _ in range(C)] for _ in range(R)]
        faces = []
        for r in range(R - 1):
            for c in range(C - 1):
                for tri in (((r, c), (r + 1, c), (r + 1, c + 1)), ((r, c), (r + 1, c + 1), (r, c + 1))):
                    a, b, d = (points[i][j] for i, j in tri)
                    n = cross(sub(b, a), sub(d, a))
                    if sum(x * x for x in n) < 1e-14:
                        continue
                    faces.append((tri, n))
                    for i, j in tri:
                        sums[i][j] = [s + x for s, x in zip(sums[i][j], n)]
        # What meets itself (a tube's seam, a cone's point) is smoothed across.
        met = {}
        for r in range(R):
            for c in range(C):
                key = tuple(round(x, 5) for x in points[r][c])
                met[key] = [a + b for a, b in zip(met.get(key, [0, 0, 0]), sums[r][c])]
        for side in ((not flip,) if not both else (True, False)):
            for tri, n in faces:
                out = []
                for i, j in tri:
                    m = unit(n if creased else met[tuple(round(x, 5) for x in points[i][j])])
                    out.append((points[i][j], m if side else [-x for x in m], uvs[i][j]))
                self.corners += out if side else [out[0], out[2], out[1]]
        return self

    def loft(self, rings_, name, both=False, flip=False):
        """Rings of points, the first above the next, run round to close, of one stuff."""
        n = len(rings_[0])
        points = [[*ring, ring[0]] for ring in rings_]
        uvs = [[cell(name, c / n, r / max(1, len(rings_) - 1)) for c in range(n + 1)] for r in range(len(rings_))]
        return self.grid(points, uvs, both, flip)

    def moved(self, turn=0.0, tilt=0.0, to=(0, 0, 0)):
        """Tilted about x, then turned about up, both in degrees, counter-clockwise, then set down at `to`."""
        ct, st, ca, sa = (f(math.radians(a)) for a in (tilt, turn) for f in (math.cos, math.sin))

        def spin(p):
            x, y, z = p[0], p[1] * ct - p[2] * st, p[1] * st + p[2] * ct
            return [x * ca - y * sa, x * sa + y * ca, z]

        self.corners = [([a + b for a, b in zip(spin(p), to)], spin(n), t) for p, n, t in self.corners]
        return self

    def tube(self, path, radius, name, sides=6, caps=True):
        """A round bar along `path`, `radius` thick (or one for each point)."""
        radii = [radius] * len(path) if isinstance(radius, (int, float)) else radius
        rings_ = []
        for i, p in enumerate(path):
            a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
            d = [b[k] - a[k] for k in range(3)]
            length = math.sqrt(sum(c * c for c in d))
            d = [c / length for c in d]
            ref = (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0)
            u = [d[1] * ref[2] - d[2] * ref[1], d[2] * ref[0] - d[0] * ref[2], d[0] * ref[1] - d[1] * ref[0]]
            lu = math.sqrt(sum(c * c for c in u))
            u = [c / lu for c in u]
            w = [d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0]]
            rings_.append([
                [p[k] + radii[i] * (math.cos(t) * u[k] + math.sin(t) * w[k]) for k in range(3)]
                for t in (2 * math.pi * s / sides for s in range(sides))
            ])
        self.loft(rings_, name, flip=True)
        return self.ends(rings_, name) if caps else self

    def ends(self, rings_, name):
        n = len(rings_[0])
        for ring, up in ((rings_[0], False), (rings_[-1], True)):
            mid = [sum(p[k] for p in ring) / n for k in range(3)]
            self.grid([[mid] * (n + 1), [*ring, ring[0]]], [[cell(name)] * (n + 1)] * 2, flip=not up, creased=True)
        return self

    def save(self, rel):
        """As COLLADA, Z up."""

        def source(id_, values, names):
            text = ' '.join(f'{x:.5f}' for v in values for x in v)
            return (
                f'<source id="{id_}"><float_array id="{id_}-a" count="{len(values) * len(names)}">{text}</float_array>'
                f'<technique_common><accessor source="#{id_}-a" count="{len(values)}" stride="{len(names)}">'
                + ''.join(f'<param name="{n}" type="float"/>' for n in names)
                + '</accessor></technique_common></source>'
            )

        n = len(self.corners)
        props = ''.join(
            f'<node id="prop-{name}" name="prop-{name}" type="NODE"><translate>{x} {y} {z}</translate>'
            f'<rotate>0 0 1 {turn}</rotate><scale>{k} {k} {k}</scale></node>'
            for name, (x, y, z, turn, k) in self.points.items()
        )
        write(f'meshes/{rel}', (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">'
            '<asset><up_axis>Z_UP</up_axis></asset><library_geometries><geometry id="g"><mesh>'
            + source('p', [c[0] for c in self.corners], 'XYZ')
            + source('n', [c[1] for c in self.corners], 'XYZ')
            + source('t', [c[2] for c in self.corners], 'ST')
            + '<vertices id="v"><input semantic="POSITION" source="#p"/></vertices>'
            f'<triangles count="{n // 3}"><input semantic="VERTEX" source="#v" offset="0"/>'
            '<input semantic="NORMAL" source="#n" offset="0"/><input semantic="TEXCOORD" source="#t" offset="0"/>'
            f'<p>{" ".join(map(str, range(n)))}</p></triangles></mesh></geometry></library_geometries>'
            '<library_visual_scenes><visual_scene id="s"><node id="m" name="m" type="NODE">'
            f'<instance_geometry url="#g"/>{props}</node></visual_scene></library_visual_scenes></COLLADA>\n'
        ))
        return rel


def ring(cx, cy, z, rx, ry, sides=16, start=0.0, end=1.0, closed=True):
    """Points round an ellipse, counter-clockwise from above, from -y (a man's front), by shares of the whole turn."""
    count = sides if closed else sides + 1
    return [
        [
            cx + rx * math.sin(2 * math.pi * (start + (end - start) * i / sides)),
            cy - ry * math.cos(2 * math.pi * (start + (end - start) * i / sides)),
            z,
        ]
        for i in range(count)
    ]


# A head's middle, and how far its brow reaches, as 0 A.D.'s heads are modelled.
HEAD = (0, -0.025)


def helm(band='steel', ribs='steel', coif=True, crown=False):
    """The cone of iron every army of 1066 wore, its nasal, and the mail hood under it."""
    m = Mesh()
    cx, cy = HEAD
    profile = [(0.86, 0.004), (0.80, 0.06), (0.68, 0.135), (0.54, 0.196), (0.40, 0.232), (0.27, 0.248)]
    m.loft([ring(cx, cy + 0.015 * (1 - r / 0.248), z, r, r * 1.24) for z, r in profile], 'steel')
    # Its brow band, proud of it, and the four strips its plates are held by.
    m.loft([ring(cx, cy, z, r, r * 1.22) for z, r in ((0.35, 0.243), (0.345, 0.262), (0.245, 0.268), (0.24, 0.245))], band)
    for turn in (0, 0.25, 0.5, 0.75):
        strip = []
        for z, r in profile[1:]:
            a = 2 * math.pi * turn
            for_side = []
            for d in (-0.022, 0.022):
                s, c = math.sin(a), math.cos(a)
                for_side.append([cx + (r + 0.010) * s + d * c, cy - (r * 1.24 + 0.010) * c + d * s, z])
            strip.append(for_side)
        m.grid(strip, [[cell(ribs, 0, i / 4), cell(ribs, 1, i / 4)] for i in range(5)])
    # The nasal, down over the nose.
    face = cy - 0.248 * 1.24
    front = [[-0.030, face - 0.030, 0.33], [0.030, face - 0.030, 0.33]], [[-0.033, face - 0.055, 0.05], [0.033, face - 0.055, 0.05]]
    m.grid(front, [[cell(band, 0, 0), cell(band, 1, 0)], [cell(band, 0, 1), cell(band, 1, 1)]], both=True)
    if coif:
        # Mail from under the band, down the cheeks and the neck and out over the shoulders, open at the face.
        rows = [
            ring(cx, cy, 0.29, 0.236, 0.290, 14, 0.13, 0.87, False),
            ring(cx, cy + 0.01, 0.08, 0.226, 0.272, 14, 0.12, 0.88, False),
            ring(cx, cy + 0.01, -0.08, 0.212, 0.262, 14, 0.085, 0.915, False),
            ring(cx, cy + 0.03, -0.20, 0.250, 0.275, 14, 0.03, 0.97, False),
            ring(cx, cy + 0.05, -0.30, 0.350, 0.330, 14, 0.0, 1.0, False),
        ]
        m.grid(rows, [[cell('mail', c / 14, r / 4) for c in range(15)] for r in range(5)], both=True)
    if crown:
        points(m, cx, cy, 0.34, 0.262, 1.22, 8, 0.11)
    return m


def points(m, cx, cy, z, r, deep, count, tall):
    """A crown's points, of gold."""
    for i in range(count):
        a = [2 * math.pi * (i + d) / count for d in (-0.28, 0, 0.28)]
        at = [[cx + r * math.sin(t), cy - r * deep * math.cos(t)] for t in a]
        tip = [at[1][0] * 1.04, cy + (at[1][1] - cy) * 1.04, z + tall]
        m.grid([[tip, tip], [[*at[0], z], [*at[2], z]]], [[cell('gold', 0.5, 0)] * 2, [cell('gold', 0, 1), cell('gold', 1, 1)]], both=True)


def crown():
    """A band of gold with its points, worn over the hair."""
    m = Mesh()
    cx, cy = HEAD
    m.loft([ring(cx, cy, z, r, r * 1.27) for z, r in ((0.42, 0.236), (0.42, 0.250), (0.33, 0.254), (0.33, 0.240))], 'gold', both=True)
    points(m, cx, cy, 0.41, 0.246, 1.27, 8, 0.12)
    return m


def cap():
    """A cap of felt, for who has no helm."""
    m = Mesh()
    cx, cy = HEAD
    m.loft([ring(cx, cy + 0.02, z, r, r * 1.26) for z, r in ((0.565, 0.01), (0.55, 0.10), (0.49, 0.185), (0.40, 0.228), (0.31, 0.240))], 'leather')
    m.loft([ring(cx, cy + 0.02, z, r, r * 1.26) for z, r in ((0.35, 0.236), (0.34, 0.258), (0.285, 0.258), (0.28, 0.236))], 'tan')
    return m


# ---- shields

KITE = (1.42, 3.05)  # how wide and how long
# How wide a kite shield is, from its top (0) to its point (1), as a share of its widest.
KITE_AT = [(0, 0.0), (0.02, 0.38), (0.06, 0.66), (0.12, 0.88), (0.20, 0.99), (0.28, 1.0), (0.42, 0.90), (0.58, 0.70), (0.74, 0.46), (0.88, 0.22), (0.96, 0.08), (1, 0.0)]


def kite_half(v):
    for (a, wa), (b, wb) in zip(KITE_AT, KITE_AT[1:]):
        if a <= v <= b:
            return 0.5 * (wa + (wb - wa) * (v - a) / (b - a))
    return 0


def kite():
    """A kite shield, bowed round who holds it, its hand a third of the way down, with its boss."""
    m = Mesh()
    w, h = KITE
    top = h * 0.36
    across = [-1, -0.6, -0.2, 0.2, 0.6, 1]
    front, uvs, back = [], [], []
    for v, _ in KITE_AT:
        half = kite_half(v)
        xs = [2 * half * a for a in across]
        front.append([[x * w / 2, -0.10 + 0.24 * x * x, top - v * h] for x in xs])
        uvs.append([(0.25 + x / 4.05, 1 - (0.01 + 0.98 * v)) for x in xs])
        back.append([[x * w / 2, -0.06 + 0.24 * x * x, top - v * h] for x in xs])
    m.grid(front, uvs)
    m.grid(back, [[(u + 0.5, t) for u, t in row] for row in uvs], flip=True)
    # Its edge.
    outline = [r[0] for r in front] + [r[-1] for r in reversed(front)]
    behind = [r[0] for r in back] + [r[-1] for r in reversed(back)]
    m.grid([outline, behind], [[(0.02, 0.02)] * len(outline)] * 2, both=True)
    boss(m, 0, -0.10, top - 0.27 * h, 0.17, (0.75, 0.985), 0.012)
    return m


def boss(m, x, y, z, r, at, spread):
    """An iron boss, bulging to -y."""
    rows = []
    for d, k in ((0.13, 0.0), (0.12, 0.45), (0.075, 0.8), (0.0, 1.0)):
        rows.append([[x + r * k * math.cos(t), y - d, z + r * k * math.sin(t)] for t in (2 * math.pi * i / 10 for i in range(11))])
    m.grid(rows, [[(at[0] + spread * math.cos(i), at[1] + spread * 0.5 * math.sin(i)) for i in range(11)] for _ in rows])


def round_shield():
    m = Mesh()
    r = 0.95
    sides = 20
    turn = [2 * math.pi * i / sides for i in range(sides + 1)]
    rows, uvs, behind, uvb = [], [], [], []
    for k in (0, 0.5, 1):
        y = -0.12 + 0.07 * k * k
        rows.append([[r * k * math.cos(t), y, r * k * math.sin(t)] for t in turn])
        uvs.append([(0.25 + 0.245 * k * math.cos(t), 0.5 + 0.49 * k * math.sin(t)) for t in turn])
        behind.append([[r * k * math.cos(t), y + 0.05, r * k * math.sin(t)] for t in turn])
        uvb.append([(u + 0.5, v) for u, v in uvs[-1]])
    m.grid(rows, uvs)
    m.grid(behind, uvb, flip=True)
    m.grid([rows[-1], behind[-1]], [[(0.02, 0.02)] * (sides + 1)] * 2, both=True)
    boss(m, 0, -0.11, 0, 0.21, (0.985, 0.985), 0.008)
    return m


def board(wide, tall, seed):
    """A shield's picture, half its face and half its back: planks behind, and leather at the corners for its edge."""
    p = Picture(256, 256, (92, 62, 38))
    planks = grain(seed, 24, 4, 0.13)
    p.rect(0.5, 0, 1, 1, (138, 100, 62))
    for i in range(1, 6):
        p.rect(0.5 + i / 12 - 0.004, 0, 0.5 + i / 12 + 0.004, 1, (80, 54, 34))
    # Its straps, of leather.
    p.stroke([(0.62, 0.25), (0.88, 0.42)], 0.03, (62, 40, 26)).stroke([(0.62, 0.42), (0.88, 0.25)], 0.03, (62, 40, 26))
    return p, planks


def kite_picture(name, field, device):
    p, planks = board(*KITE, 7)
    edge = 0.055

    def within(inset):
        def inside(x, y):
            v = (y - 0.01) / 0.98
            half = kite_half(max(0, min(1, v))) * 0.494
            return 0 <= v <= 1 and abs(x - 0.25) < half - inset and v > inset * 0.7
        return inside

    p.shape(within(edge * 0.55), field, (0, 0, 0.5, 1))
    device(p, within(edge * 0.55))
    p.light(lambda x, y: planks(x, y) if x < 0.96 or y > 0.04 else 1)
    p.rect(0.72, 0.0, 0.78, 0.035, (118, 122, 130))
    return p.save(f'made/kite_{name}.png')


def round_picture(name, field, device):
    p, planks = board(1, 1, 11)

    def within(x, y):
        return math.hypot((x - 0.25) * 2, y - 0.5) < 0.455

    p.shape(within, field, (0, 0, 0.5, 1))
    device(p, within)
    p.light(planks)
    p.rect(0.96, 0, 1, 0.04, (118, 122, 130))
    return p.save(f'made/round_{name}.png')


OWNERS = (*OWNER, 0)
BONE = (226, 216, 190)
GOLD = (222, 170, 48)
RED = (166, 40, 32)
BLACK = (34, 30, 32)
BLUE = (44, 70, 138)


def cross(colour, width):
    def paint(p, within):
        p.shape(lambda x, y: within(x, y) and (abs(x - 0.25) < width / 2 or abs(y - 0.27) < width), colour, (0, 0, 0.5, 1))
    return paint


def quarters(colour):
    def paint(p, within):
        p.shape(lambda x, y: within(x, y) and (x < 0.25) == (y < 0.5), colour, (0, 0, 0.5, 1))
    return paint


def swirl(colour):
    """Arms that curl out from the boss, as on the shields of the North."""
    def paint(p, within):
        def inside(x, y):
            dx, dy = (x - 0.25) * 2, y - 0.5
            r = math.hypot(dx, dy)
            return within(x, y) and ((math.atan2(dy, dx) + r * 5) / (2 * math.pi) * 4) % 1 < 0.45
        p.shape(inside, colour, (0, 0, 0.5, 1))
    return paint


def rim(colour):
    def paint(p, within):
        p.shape(lambda x, y: within(x, y) and math.hypot((x - 0.25) * 2, y - 0.5) > 0.36, colour, (0, 0, 0.5, 1))
    return paint


def wave(colour):
    """A beast's long back, winding down the shield."""
    def paint(p, within):
        def inside(x, y):
            mid = 0.25 + 0.075 * math.sin(y * 13 + 0.5) * (1 - y * 0.5)
            return within(x, y) and 0.10 < y < 0.80 and abs(x - mid) < 0.030 * (1.15 - y)
        p.shape(inside, colour, (0, 0, 0.5, 1))
    return paint


# ---- what's held: in the hand at 0, its length up z, its edge to -y


def dane_axe(long=1.0):
    m = Mesh()
    low, high = -1.15 * long, 1.75 * long
    m.tube([[0, 0, low], [0, 0, 0.3], [0, 0, high]], [0.042, 0.036, 0.036], 'wood', 7)
    z = high - 0.20
    # The blade: thin, broad and flaring, its edge a long curve.
    edge = [[-0.004, -0.62, z + 0.40], [0, -0.70, z + 0.18], [0, -0.72, z - 0.05], [0, -0.68, z - 0.26], [0.004, -0.56, z - 0.46]]
    neck = [[0, -0.05, z + 0.11 - 0.055 * i] for i in range(5)]
    for side in (1, -1):
        mid = [[0.028 * side, a[1] * 0.45 + b[1] * 0.55, a[2] * 0.62 + b[2] * 0.38] for a, b in zip(neck, edge)]
        near = [[0.045 * side, p[1], p[2]] for p in neck]
        rows = [[a, b, c] for a, b, c in zip(near, mid, edge)]
        m.grid(rows, [[cell('steel', i / 4, 1), cell('steel', i / 4, 0.75), cell('steel', i / 4, 0)] for i in range(5)], flip=side < 0)
    m.tube([[0, 0, z + 0.13], [0, 0, z - 0.13]], 0.062, 'iron', 8)
    m.tube([[0, 0.03, z], [0, 0.13, z]], [0.05, 0.035], 'iron', 6)
    # Its edge to -x, so that over a shoulder its blade is seen by its flat from ahead.
    return m.moved(turn=-90)


def baton():
    """The club William is shown with, which was to be known by as much as to hit with."""
    m = Mesh()
    m.tube([[0, 0, -0.35], [0, 0, 0.5], [0, 0, 1.15], [0, 0, 1.42]], [0.035, 0.045, 0.062, 0.05], 'wood', 7)
    for z in (0.95, 1.12, 1.29):
        m.tube([[0, 0, z - 0.035], [0, 0, z], [0, 0, z + 0.035]], [0.066, 0.105, 0.066], 'gold', 8)
    return m


def flag(m, z0, z1, long, v0=0.0, v1=1.0, sag=0.05, y=1):
    """A banner's cloth, flying to +y from the pole, rippled, from z1 down to z0."""
    cols = 7
    rows, uvs = [], []
    for r in range(4):
        t = r / 3
        rows.append([
            [0.07 * math.sin(c * 1.35 + t * 0.7) * c / (cols - 1) * 1.6, y * (0.03 + long * c / (cols - 1)), z1 + (z0 - z1) * t - sag * (c / (cols - 1)) ** 2]
            for c in range(cols)
        ])
        uvs.append([(c / (cols - 1), 1 - (v0 + (v1 - v0) * t)) for c in range(cols)])
    m.grid(rows, uvs, both=True)


def pole(high, low=-1.9):
    m = Mesh()
    m.tube([[0, 0, low], [0, 0, 1], [0, 0, high]], [0.044, 0.040, 0.034], 'wood', 6)
    m.tube([[0, 0, high], [0, 0, high + 0.09], [0, 0, high + 0.32]], [0.045, 0.075, 0.004], 'gold', 6, caps=False)
    return m


def cloth(wide=1.55, tall=1.15, high=3.3):
    m = Mesh()
    flag(m, high - tall, high - 0.02, wide)
    return m


def lance():
    m = Mesh()
    m.tube([[0, 0, -1.5], [0, 0, 1], [0, 0, 4.0]], [0.045, 0.045, 0.032], 'wood', 6)
    m.tube([[0, 0, 4.0], [0, 0, 4.06], [0, 0, 4.22], [0, 0, 4.62]], [0.035, 0.045, 0.085, 0.004], 'steel', 4, caps=False)
    return m


# The banners, each a picture its own: the cloth's hoist on the left.


def banner(name, field, paint, tails=0):
    """Its picture, its fly cut into `tails` (what's cut is see-through)."""
    p = Picture(256, 192, field)
    paint(p)
    weave = grain(name, 96, 40, 0.05)
    p.light(lambda x, y: weave(x, y) * (1.02 + 0.10 * math.sin(x * 9 + y * 2)))
    if tails:
        for row in p.rows:
            for texel in row:
                texel[3] = 255
        for y, row in enumerate(p.rows):
            t = ((y + 0.5) / p.h * tails) % 1
            deep = 0.66 + 0.34 * (1 - abs(2 * t - 1))
            for x in range(p.w):
                if (x + 0.5) / p.w > deep:
                    row[x][3] = 0
    return p.save(f'made/banner_{name}.png')


def dragon(p):
    """The golden dragon of Wessex: two-legged, winged, its tail in a loop."""
    g = GOLD
    p.stroke([(0.20, 0.34), (0.27, 0.27), (0.35, 0.33), (0.37, 0.47), (0.46, 0.58), (0.58, 0.57), (0.67, 0.64), (0.78, 0.62), (0.83, 0.48), (0.77, 0.39), (0.70, 0.46), (0.75, 0.54), (0.90, 0.56)],
             [0.05, 0.075, 0.08, 0.11, 0.15, 0.12, 0.09, 0.07, 0.055, 0.045, 0.035, 0.025, 0.012], g)
    p.polygon([(0.24, 0.23), (0.10, 0.31), (0.19, 0.35), (0.11, 0.41), (0.26, 0.40)], g)
    p.polygon([(0.24, 0.24), (0.30, 0.12), (0.32, 0.26)], g)
    p.polygon([(0.40, 0.47), (0.44, 0.10), (0.51, 0.24), (0.58, 0.12), (0.60, 0.28), (0.68, 0.20), (0.60, 0.52)], g)
    p.stroke([(0.43, 0.60), (0.40, 0.76), (0.44, 0.88)], [0.07, 0.045, 0.03], g).polygon([(0.34, 0.92), (0.44, 0.82), (0.52, 0.92)], g)
    p.stroke([(0.57, 0.60), (0.58, 0.76), (0.63, 0.88)], [0.07, 0.045, 0.03], g).polygon([(0.55, 0.92), (0.63, 0.82), (0.72, 0.92)], g)
    p.disc(0.235, 0.285, 0.014, RED)
    for a, b in (((0.44, 0.14), (0.47, 0.46)), ((0.57, 0.16), (0.53, 0.46))):
        p.stroke([a, b], 0.012, (150, 96, 20))


def papal(p):
    """The banner the Pope is said to have sent: a cross of gold on white, in a border."""
    p.rect(0, 0, 1, 0.09, BLUE).rect(0, 0.91, 1, 1, BLUE).rect(0, 0, 0.05, 1, BLUE)
    p.rect(0.40, 0.09, 0.50, 0.91, GOLD).rect(0.05, 0.43, 0.88, 0.57, GOLD)
    for x, y in ((0.25, 0.27), (0.65, 0.27), (0.25, 0.73), (0.65, 0.73)):
        p.disc(x, y, 0.035, GOLD)


def raven(p):
    """Landwaster, Hardrada's: a raven, its wings up."""
    b = BLACK
    p.rect(0, 0, 1, 0.07, RED).rect(0, 0.93, 1, 1, RED)
    p.stroke([(0.30, 0.42), (0.42, 0.52), (0.58, 0.60), (0.74, 0.70)], [0.10, 0.20, 0.18, 0.06], b)
    p.disc(0.285, 0.37, 0.06, b).polygon([(0.26, 0.32), (0.12, 0.40), (0.25, 0.43)], b)
    p.polygon([(0.36, 0.50), (0.34, 0.14), (0.44, 0.26), (0.48, 0.12), (0.54, 0.27), (0.62, 0.15), (0.63, 0.32), (0.73, 0.26), (0.62, 0.58)], b)
    p.polygon([(0.66, 0.62), (0.90, 0.68), (0.80, 0.74), (0.88, 0.82), (0.70, 0.76)], b)
    p.stroke([(0.46, 0.62), (0.44, 0.82)], 0.03, b).stroke([(0.55, 0.66), (0.56, 0.84)], 0.03, b)
    p.disc(0.275, 0.355, 0.014, BONE)


def saltire(p):
    p.stroke([(0.02, 0.03), (0.86, 0.97)], 0.14, GOLD).stroke([(0.02, 0.97), (0.86, 0.03)], 0.14, GOLD)


def pales(p):
    for i in range(1, 8, 2):
        p.rect(i / 8, 0, (i + 1) / 8, 1, GOLD)


def bordered(p):
    p.rect(0, 0, 1, 0.12, RED).rect(0, 0.88, 1, 1, RED).disc(0.36, 0.5, 0.17, BLACK).disc(0.36, 0.5, 0.17, GOLD, 0.11)


# ---- what's worn: 0 A.D.'s tunics, dyed, or under mail


def tunic(rel):
    data = open(os.path.join(ART, 'textures', 'skins', rel), 'rb').read()
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        sys.exit(f'textures/skins/{rel}: not a PNG (a Git LFS pointer? fetch the LFS files)')
    w, h, rgba = png_decode(data)
    p = Picture(w, h)
    p.rows = [[list(rgba[(y * w + x) * 4:(y * w + x) * 4 + 4]) for x in range(w)] for y in range(h)]
    return p


# Where each thing is on 0 A.D.'s tunic texture, in shares of its width: the strip along its top (a quarter of its
#  height), and the tunic itself, its hem at the foot.
LEGS, WRAPS, SLEEVE = (0, 0.158), (0.158, 0.318), (0.50, 0.885)


def grey(texel):
    r, g, b = texel[:3]
    return max(r, g, b) - min(r, g, b) < 26


def dressed(name, base='skeletal/germ/tunic_legwraps_01_01.png', cloth_=(150, 110, 76), legs=(110, 84, 60), wraps=None,
            mail=None, trim=None, sleeve=None, bare=False):
    """One body's texture. `mail` is how far down the tunic the hauberk comes, as a share of the picture's height, and
    `cloth_` what shows of the tunic under it. A colour with a 0 after it is the owner's."""
    p = tunic(base)
    w, h = p.w, p.h
    mean = 158.0

    def dye(texel, colour):
        k = sum(texel[:3]) / 3 / mean
        return [*(c * k for c in colour[:3]), colour[3] if len(colour) > 3 else 255]

    for y in range(h):
        v = (y + 0.5) / h
        for x in range(w):
            u = (x + 0.5) / w
            texel = p.rows[y][x]
            texel[3] = 255
            if v < 0.25:
                if LEGS[0] <= u < LEGS[1]:
                    p.rows[y][x] = dye(texel, legs)
                elif WRAPS[0] <= u < WRAPS[1] and wraps:
                    p.rows[y][x] = dye(texel, wraps)
                elif SLEEVE[0] <= u < SLEEVE[1]:
                    if bare and u > 0.62:
                        # An arm, from the hand's own skin.
                        p.rows[y][x] = [214, 158, 116, 255]
                    elif mail and u < 0.76:
                        k = rings(x, y, 9 * w / 512) * sum(texel[:3]) / 3 / mean
                        p.rows[y][x] = [*(c * k for c in (128, 133, 142)), 255]
                    else:
                        p.rows[y][x] = dye(texel, sleeve or cloth_)
                        if trim and (u > 0.845 or 0.62 < u < 0.65):
                            p.rows[y][x] = dye(texel, trim)
                continue
            if mail and v < mail:
                skin = v < 0.36 and texel[0] > 150 and texel[0] - texel[2] > 40
                if not skin:
                    light = sum(texel[:3]) / 3 / mean if grey(texel) else 0.9
                    k = rings(x, y, 9 * w / 512) * (0.55 + 0.45 * light)
                    p.rows[y][x] = [*(c * k for c in (128, 133, 142)), 255]
                    if 0.655 < v < 0.695:
                        p.rows[y][x] = [*(c * (0.8 + 0.4 * (v - 0.655) / 0.04) for c in (74, 46, 28)), 255]
                    elif v > mail - 0.008:
                        p.rows[y][x] = [58, 60, 66, 255]
                continue
            if grey(texel):
                p.rows[y][x] = dye(texel, trim if trim and (v > 0.955 or 0.90 < v < 0.915) else cloth_)
    return p.save(f'made/body/{name}.png')


# ---- a ship of 1066: clinker-built, open, high at both ends, with one square sail


def ship():
    """Along y, its prow to -y, its waterline at 0."""
    m = Mesh()
    L, B, stations = 30.0, 6.4, 17
    strakes = 6

    def section(s):
        """A rib's points from the gunwale to the keel, at s from -1 (the prow) to 1."""
        half = (B / 2) * max(0.0, 1 - abs(s) ** 2.6) ** 0.8
        sheer = 2.05 + 3.6 * abs(s) ** 4
        keel = -1.0 + 3.2 * abs(s) ** 7
        out = []
        for i in range(strakes + 1):
            t = i / strakes
            out.append((half * math.cos(t * math.pi / 2) ** 0.72 if t < 1 else 0.0, sheer + (keel - sheer) * (t ** 1.15)))
        return out

    span = [-1 + 2 * i / (stations - 1) for i in range(stations)]
    # Each strake laps the one below it.
    for side in (1, -1):
        for k in range(strakes):
            upper, lower, uvs = [], [], []
            for i, s in enumerate(span):
                sec = section(s)
                x0, z0 = sec[k]
                x1, z1 = sec[k + 1]
                upper.append([side * (x0 + 0.02), s * L / 2, z0])
                lower.append([side * (x1 + (0.13 * min(1, x1) if k < strakes - 1 else 0.0)), s * L / 2, z1 - 0.03])
                uvs.append(i / (stations - 1))
            band = k / 8
            m.grid([upper, lower], [[(u * 0.98 + 0.01, 1 - (band + 0.008)) for u in uvs], [(u * 0.98 + 0.01, 1 - (band + 0.117)) for u in uvs]], flip=side > 0, both=True)
    # The deck boards inside.
    left, right = [], []
    for s in span[2:-2]:
        half = section(s)[2][0]
        left.append([-half, s * L / 2, 0.55 + 1.8 * abs(s) ** 6])
        right.append([half, s * L / 2, 0.55 + 1.8 * abs(s) ** 6])
    n = len(left)
    m.grid([left, right], [[(0.01 + 0.98 * i / (n - 1), 1 - 0.76) for i in range(n)], [(0.01 + 0.98 * i / (n - 1), 1 - 0.86) for i in range(n)]], flip=True, both=True)

    def bar(path, radius, sides=6, row=0.80):
        """A timber, in the ship's own picture."""
        t = Mesh()
        t.tube(path, radius, 'wood', sides)
        m.corners += [(p, nn, (0.05 + 0.9 * (uv[1]), 1 - row)) for p, nn, uv in t.corners]

    # The gunwales, stem and stern.
    for side in (1, -1):
        bar([[side * (section(s)[0][0] + 0.03), s * L / 2, section(s)[0][1] + 0.04] for s in span], 0.13, 5)
    for end in (-1, 1):
        base = section(1)
        y, z = end * L / 2, base[0][1]
        bar([[0, end * L * 0.44, 0.2], [0, y * 0.985, z - 1.6], [0, y * 1.0, z], [0, y * 1.015, z + 1.4], [0, y * 1.0 - end * 0.25, z + 2.5]], [0.20, 0.26, 0.28, 0.24, 0.17], 6)
        if end < 0:
            # The beast's head on the prow, looking ahead.
            head = Mesh()
            top = z + 2.5
            y0 = y + 0.25
            head.tube([[0, y0 + 0.35, top - 0.15], [0, y0 - 0.15, top + 0.28], [0, y0 - 0.75, top + 0.20], [0, y0 - 1.35, top + 0.02]], [0.18, 0.34, 0.27, 0.12], 'gold', 7)
            head.tube([[0, y0 - 0.35, top - 0.02], [0, y0 - 1.15, top - 0.28]], [0.17, 0.07], 'gold', 6)
            for sx in (-1, 1):
                head.tube([[sx * 0.18, y0 - 0.02, top + 0.45], [sx * 0.26, y0 + 0.25, top + 0.95]], [0.10, 0.015], 'gold', 5)
            m.corners += [(p, nn, (0.05 + 0.9 * uv[1], 1 - 0.965)) for p, nn, uv in head.corners]
        else:
            # The tail, curled in.
            tail = [[0, y * 1.0 - 0.25 - 0.85 * (1 - math.cos(a)), z + 2.5 + 0.8 * math.sin(a)] for a in (0, 0.8, 1.6, 2.4, 3.2, 4.0)]
            bar(tail, [0.17, 0.16, 0.14, 0.12, 0.09, 0.05], 6, 0.965)
    # Mast, yard and sail, the wind behind it.
    bar([[0, 0.4, 0.3], [0, 0.4, 13.6]], [0.24, 0.15], 7)
    bar([[-4.9, 0.05, 12.3], [0, 0.05, 12.55], [4.9, 0.05, 12.3]], [0.09, 0.15, 0.09], 6)
    rows, uvs = [], []
    for r in range(7):
        t = r / 6
        half = 4.7 - 0.35 * math.sin(t * math.pi)
        rows.append([[half * (c / 4 - 1), -0.12 - 1.9 * math.sin(t * math.pi * 0.86 + 0.12) * math.cos((c / 4 - 1) * 1.15), 12.25 - 7.9 * t] for c in range(9)])
        uvs.append([(0.01 + 0.98 * c / 8, 0.5 - 0.0 - 0.49 * t) for c in range(9)])
    s = Mesh()
    s.grid(rows, uvs, both=True)
    # Ropes: from the masthead to the ends and the sides, and from the sail's feet.
    for a, b in (([0, 0.4, 13.2], [0, -L / 2 * 0.93, 4.6]), ([0, 0.4, 13.2], [0, L / 2 * 0.93, 4.6]),
                 ([0, 0.4, 12.6], [2.95, 3.6, 2.2]), ([0, 0.4, 12.6], [-2.95, 3.6, 2.2]),
                 ([4.5, -0.6, 4.4], [2.9, 5.2, 2.2]), ([-4.5, -0.6, 4.4], [-2.9, 5.2, 2.2])):
        bar([a, b], 0.035, 3, 0.79)
    # Shields along the rails, and who's aboard: two horses amidships, one man at the prow and one at the steering oar.
    for side in (1, -1):
        for i in range(7):
            y = -6.6 + i * 2.2
            s_ = y / (L / 2)
            x = side * (section(s_)[0][0] + 0.17)
            z = section(s_)[0][1] - 0.12
            turn = [2 * math.pi * k / 10 for k in range(11)]
            at = [[x, y + 0.78 * math.cos(t), z + 0.78 * math.sin(t)] for t in turn]
            u = 0.05 + 0.1 * (i % 2)
            m.grid([[[x + side * 0.16, y, z]] * 11, at], [[(u + 0.0305, 1 - 0.9)] * 11, [(u + 0.03 * math.cos(t), 1 - 0.9 - 0.022 * math.sin(t)) for t in turn]], both=True)
    m.points = {
        'horse1': (0.85, -4.0, 0.62, 12, 0.80), 'horse2': (-0.8, 4.0, 0.62, -10, 0.80),
        'man1': (0.4, -8.9, 0.95, 0, 0.80), 'man2': (-1.1, 9.7, 1.15, -30, 0.80),
    }
    # The steering oar, over the right side aft, as it's looked at from the stern.
    bar([[-2.3, 10.4, 3.4], [-2.55, 10.8, 0.6], [-2.6, 10.95, -0.9]], [0.09, 0.10, 0.30], 5)
    return m, s


def ship_pictures():
    p = Picture(512, 256, (120, 82, 48))
    tones = [(136, 94, 56), (118, 80, 46), (130, 90, 52), (112, 76, 44), (124, 86, 50), (104, 70, 42), (158, 122, 78), (122, 84, 48)]
    for k, tone in enumerate(tones):
        p.rect(0, k / 8, 1, (k + 1) / 8, tone)
    dice = random.Random(3)
    for k in range(6):
        p.rect(0, k / 8 + 0.108, 1, (k + 1) / 8, (58, 38, 24))
        # Clench nails, and where planks meet.
        for i in range(48):
            p.disc((i + 0.5) / 48, k / 8 + 0.020, 0.0026, (54, 50, 50))
        for _ in range(3):
            x = dice.uniform(0.1, 0.9)
            p.rect(x, k / 8, x + 0.003, k / 8 + 0.108, (62, 42, 26))
    # The top strake in the owner's colour, as the fleets' were painted.
    p.rect(0, 0.03, 1, 0.092, OWNERS)
    for i in range(1, 16):
        p.rect(i / 16 - 0.0015, 0.75, i / 16 + 0.0015, 0.875, (92, 66, 40))
    p.rect(0, 0.875, 1, 0.925, (206, 154, 46)).rect(0.0, 0.875, 0.1, 0.925, OWNERS).rect(0.1, 0.875, 0.2, 0.925, (222, 206, 166))
    p.rect(0, 0.93, 1, 1, (206, 154, 46))
    long = [[dice.uniform(-1, 1) for _ in range(40)] for _ in range(96)]
    p.light(lambda x, y: 1 + 0.12 * long[int(y * 96) % 96][int(x * 40) % 40])
    p.save('made/ship.png')
    q = Picture(256, 256, (232, 222, 200))
    for i in range(0, 8, 2):
        q.rect(i / 8, 0, (i + 1) / 8, 1, OWNERS)
    for i in range(1, 8):
        q.rect(i / 8 - 0.004, 0, i / 8 + 0.004, 1, (170, 156, 130))
    for i in range(1, 6):
        q.rect(0, i / 6 - 0.003, 1, i / 6 + 0.003, (176, 164, 140))
    weave = grain(9, 128, 60, 0.06)
    q.light(lambda x, y: weave(x, y) * (0.96 + 0.08 * math.sin(y * math.pi)))
    q.save('made/sail.png')


# ---- actors


def actor(rel, mesh, texture=None, props=(), material='no_trans', colour=None, anim=None, extra=''):
    write(f'actors/made/{rel}.xml', (
        '<?xml version="1.0" encoding="utf-8"?>\n<actor version="1">\n  <group>\n    '
        + (f'<variant name="base" file="{anim}">' if anim else '<variant name="base">')
        + f'\n      <mesh>{mesh}</mesh>\n'
        + (f'      <textures><texture file="{texture}" name="baseTex"/></textures>\n' if texture else '')
        + (f'      <color>{colour}</color>\n' if colour else '')
        + ('      <props>\n' + ''.join(f'        <prop actor="{a}" attachpoint="{at}"/>\n' for at, a in props) + '      </props>\n' if props else '')
        + f'    </variant>\n  </group>\n  <material>{material}.xml</material>\n</actor>\n'
    ))
    return f'made/{rel}.xml'


# A material whose alpha is the owner's colour, one that's cut out where its alpha is 0, and one that's neither, as
#  convert.py goes by their names.
OWNED, CUT, PLAIN, HAIR = 'player_trans', 'basic_trans', 'no_trans', 'objectcolor'
BLOND, FAIR, BROWN, DARK, RUDDY = '232 196 112', '186 154 92', '110 84 50', '66 52 34', '140 70 26'


def thing(name, mesh, texture='made/stuff.png', material=PLAIN, props=()):
    return actor(name, mesh.save(f'made/{name}.dae'), texture, props, material)


def main():
    stuff()
    helm_plain = thing('helm', helm())
    helm_bare = thing('helm_bare', helm(band='iron', ribs='iron', coif=False))
    helm_gilt = thing('helm_gilt', helm(band='gold', ribs='gold'))
    helm_crowned = thing('helm_crowned', helm(band='gold', ribs='gold', crown=True))
    crown_ = thing('crown', crown())
    cap_ = thing('cap', cap())
    axe = thing('dane_axe', dane_axe())
    great_axe = thing('great_axe', dane_axe(1.12))
    baton_ = thing('baton', baton())

    kite_mesh, round_mesh = kite().save('made/kite.dae'), round_shield().save('made/round.dae')

    def kite_shield(name, field, device):
        return actor(f'kite_{name}', kite_mesh, kite_picture(name, field, device), (), OWNED)

    def target(name, field, device):
        return actor(f'round_{name}', round_mesh, round_picture(name, field, device), (), OWNED)

    kite_cross = kite_shield('cross', OWNERS, cross(BONE, 0.075))
    kite_beast = kite_shield('beast', BONE, wave(OWNERS))
    kite_shield('gold', OWNERS, wave(GOLD))
    kite_shield('duke', OWNERS, cross(GOLD, 0.085))
    # Slung on a back, its face outwards.
    kite().moved(turn=180, tilt=-5, to=(0, 0.42, -0.25)).save('made/kite_slung.dae')
    kite_slung = actor('kite_gold_slung', 'made/kite_slung.dae', 'made/kite_gold.png', (), OWNED)

    # On a horse it hangs down the rider's left side, over his leg, and not as his arm would tip it.
    kite().moved(turn=62, tilt=-8, to=(0.66, -0.42, 0.52)).save('made/kite_ridden.dae')

    def ridden(name):
        return actor(f'kite_{name}_ridden', 'made/kite_ridden.dae', f'made/kite_{name}.png', (), OWNED)

    round_plain = target('plain', (150, 108, 64), rim(OWNERS))
    round_quarters = target('quarters', BONE, quarters(OWNERS))
    round_swirl = target('swirl', BONE, swirl(OWNERS))

    cloth().save('made/cloth.dae')
    # A standard stood on the ground at its bearer's left hand, or held in his right as a spear is.
    stood = (0.60, -0.14, 1.95)
    cloth().moved(to=stood).save('made/cloth_stood.dae')
    pole(3.3).moved(to=stood).save('made/staff_stood.dae')
    pole(3.3).save('made/staff.dae')
    flags = {
        'dragon': banner('dragon', RED, dragon),
        'papal': banner('papal', BONE, papal, 3),
        'raven': banner('raven', BONE, raven),
        'orange': banner('orange', (206, 120, 32), bordered),
        'saltire': banner('saltire', BLUE, saltire),
        'pales': banner('pales', RED, pales),
    }
    def standard(name, how=''):
        cloth_ = actor(f'cloth_{name}{how}', f'made/cloth{how}.dae', flags[name], (), CUT if name == 'papal' else PLAIN)
        return actor(f'standard_{name}{how}', f'made/staff{how}.dae', 'made/stuff.png', [('root', cloth_)])

    # A lance's pennon, in the owner's colour, in two tails.
    pennon = Mesh()
    flag(pennon, 3.05, 3.75, 1.05, sag=0.02)
    pen = Picture(64, 48, OWNERS)
    pen.save('made/pennon.png')
    tails = Mesh()
    for z0, z1, z2 in ((3.75, 3.42, 3.62), (3.42, 3.08, 3.20)):
        mid, end = [0.03, 0.55, 0], [0.09, 1.15, z2 - 0.05]
        tails.grid([[[0, 0.03, z0], [0.05, 0.55, (z0 + z2) / 2 - 0.02], end], [[0, 0.03, z1], [0.05, 0.55, (z1 + z2) / 2 - 0.02], end]],
                   [[(0.1, 0.9), (0.5, 0.9), (0.9, 0.9)], [(0.1, 0.1), (0.5, 0.1), (0.9, 0.1)]], both=True)
    lance_ = thing('lance', lance(), props=[('root', actor('pennon', tails.save('made/pennon.dae'), 'made/pennon.png', (), OWNED))])

    # Faces: 0 A.D.'s, with hair of their own. The English wore moustaches, and the Normans shaved.
    def head(name, mesh, texture, hair):
        return actor(f'head_{name}', f'props/new/{mesh}.dae', f'props/head/{texture}.dds', (), HAIR, hair)

    english = head('english', 'head_longhair', 'celt_a', FAIR)
    english_dark = head('english_dark', 'head_longhair', 'celt_a', BROWN)
    english_young = head('english_young', 'head_longhair', 'celt_a', BLOND)
    norman = head('norman', 'dude_head', 'hele_b', DARK)
    norman_archer = head('norman_archer', 'dude_head', 'hele_h', BROWN)
    norman_duke = head('duke', 'dude_head', 'rome_veteran', RUDDY)
    norse = head('norse', 'head_beard', 'celt_j', FAIR)
    norse_king = head('hardrada', 'head_beard_longhair', 'celt_j', BLOND)
    norse_giant = head('giant', 'head_beard_large', 'celt_j', '214 120 48')
    tostig = head('tostig', 'head_beard_small', 'hele_g', BROWN)

    LONG, SHORT = 'skeletal/new/m_armor_tunic_long_sleeves.dae', 'skeletal/new/m_tunic_long.dae'
    TWO = 'biped/base_swordsman_2hand_relax.xml'
    SPEAR = 'biped/base_spearman_shield_relax_celt.xml'
    SWORD = 'biped/base_swordsman_shield_relax_celt.xml'
    BOW = 'biped/base_archer_ready.xml'
    spear, sword = 'props/units/weapons/spear.xml', 'props/units/weapons/csword.xml'
    scabbard = 'props/units/weapons/sheath_celt_iron_e.xml'

    def cloak(name, anim, colour=None):
        """0 A.D.'s long cape, hanging as `anim` has its wearer stand, in the owner's colour."""
        return actor(f'cloak_{name}', 'props/new/capes/cape_hd_hoplite.dae', 'props/cape_hd.dds', (), OWNED, None, anim)

    def man(name, mesh, texture, anim, props):
        actor(name, mesh, texture, props, OWNED, None, anim)

    man('huscarl', LONG, dressed('huscarl', mail=0.90, cloth_=OWNERS, legs=(96, 74, 54)), TWO, [
        ('head', english), ('helmet', helm_plain), ('weapon_R', axe), ('back', kite_slung), ('sheath_L', scabbard)])
    man('fyrdman', SHORT, dressed('fyrdman', cloth_=(142, 104, 70), legs=(92, 84, 72), trim=OWNERS), SPEAR, [
        ('head', english_dark), ('helmet', cap_), ('weapon_R', spear), ('shield', round_plain)])
    man('norman_foot', LONG, dressed('norman_foot', mail=0.90, cloth_=OWNERS, legs=(78, 70, 74)), SWORD, [
        ('head', norman), ('helmet', helm_plain), ('weapon_R', sword), ('sheath_L', scabbard), ('shield', kite_cross)])
    man('norman_archer', SHORT, dressed('norman_archer', cloth_=OWNERS, legs=(120, 96, 66), trim=(120, 88, 52)), BOW, [
        ('head', norman_archer), ('helmet', cap_), ('weapon_bow', 'props/units/weapons/bow_short.xml'),
        ('quiver_back', 'props/units/quiver_greek_back.xml')])
    man('norse_warrior', LONG, dressed('norse_warrior', cloth_=OWNERS, legs=(88, 78, 66), trim=(120, 86, 48)), SPEAR, [
        ('head', norse), ('helmet', helm_bare), ('weapon_R', spear), ('shield', round_swirl)])
    man('bridge_axeman', SHORT, dressed('bridge_axeman', cloth_=(150, 40, 32), legs=(90, 70, 52), trim=OWNERS, bare=True), TWO, [
        ('head', norse_giant), ('weapon_R', great_axe)])
    man('king_harold', LONG, dressed('king_harold', mail=0.88, cloth_=OWNERS, legs=(110, 60, 44), trim=GOLD), TWO, [
        ('head', english), ('helmet', helm_crowned), ('weapon_R', axe), ('root', standard('dragon', '_stood')),
        ('sheath_L', scabbard), ('root', cloak('harold', TWO))])
    man('king_hardrada', LONG, dressed('king_hardrada', cloth_=(48, 78, 150), legs=(120, 104, 84), trim=GOLD), TWO, [
        ('head', norse_king), ('helmet', crown_), ('weapon_R', sword), ('root', standard('raven', '_stood')),
        ('sheath_L', scabbard), ('root', cloak('hardrada', TWO))])
    man('earl_tostig', LONG, dressed('earl_tostig', mail=0.88, cloth_=(200, 116, 34), legs=(90, 74, 62)), SPEAR, [
        ('head', tostig), ('helmet', helm_gilt), ('weapon_R', standard('orange')), ('shield', kite_beast),
        ('sheath_L', scabbard), ('root', cloak('tostig', SPEAR))])
    man('earl_edwin', SHORT, dressed('earl_edwin', cloth_=(196, 138, 52), legs=(72, 78, 104), trim=BLUE), TWO, [
        ('head', english_dark), ('weapon_R', sword), ('root', standard('saltire', '_stood')),
        ('sheath_L', scabbard), ('root', cloak('edwin', TWO))])
    man('earl_morcar', SHORT, dressed('earl_morcar', cloth_=(62, 104, 58), legs=(128, 104, 76), trim=GOLD), SPEAR, [
        ('head', english_young), ('weapon_R', standard('pales')), ('shield', round_quarters),
        ('sheath_L', scabbard), ('root', cloak('morcar', SPEAR))])

    # The horsemen: the horse, with 0 A.D.'s own harness, and who rides it.
    def horseman(name, coat, hair, rider, anim, props):
        man(f'{name}_rider', LONG, rider, anim, props)
        actor(name, 'skeletal/horse_lusitano.dae', f'skeletal/{coat}.png', [
            ('rider', f'made/{name}_rider.xml'), ('root', 'props/horse/chest_colorband_01.xml'),
            ('root', 'props/horse/cav_blanket_iber.xml'),
            ('hair', f'props/horse/horse_hair_mane_{hair}.xml'), ('hair', f'props/horse/horse_hair_tail_{hair}.xml'),
        ], PLAIN, None, 'quadraped/base_horse_trot.xml')

    horseman('norman_knight', 'horse_brown', 'black_brown',
             dressed('norman_knight', mail=0.90, cloth_=OWNERS, legs=(84, 72, 66)),
             'biped/rider/cavalry/base_spearman_relax_shield_02.xml', [
                 ('head', norman), ('helmet', helm_plain), ('weapon_R', lance_), ('root', ridden('beast'))])
    horseman('duke_william', 'horse_black', 'black',
             dressed('duke_william', mail=0.90, cloth_=OWNERS, legs=(120, 40, 36), trim=GOLD),
             'biped/rider/cavalry/base_spearman_relax_shield_02.xml', [
                 ('head', norman_duke), ('helmet', helm_gilt), ('weapon_R', baton_), ('root', ridden('duke')),
                 ('back', standard('papal'))])

    man('ship_steersman', SHORT, 'made/body/norman_archer.png', SPEAR, [('head', norman)])
    for name, coat, hair in (('ship_horse_a', 'horse_brown', 'black_brown'), ('ship_horse_b', 'horse_gray', 'gray_black')):
        actor(name, 'skeletal/horse_lusitano.dae', f'skeletal/{coat}.png', [
            ('hair', f'props/horse/horse_hair_mane_{hair}.xml'), ('hair', f'props/horse/horse_hair_tail_{hair}.xml'),
        ], PLAIN, None, 'quadraped/base_horse_trot.xml')
    # A ship has no bones to move: it's still in its Idle, so who's aboard stands in theirs.
    write('animation/made/still.dae', '<?xml version="1.0" encoding="utf-8"?>\n<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1"><asset><up_axis>Z_UP</up_axis></asset></COLLADA>\n')
    write('variants/made/still.xml', '<?xml version="1.0" encoding="utf-8"?>\n<variant name="Base"><animations><animation file="made/still.dae" name="Idle"/></animations></variant>\n')
    hull, sail = ship()
    ship_pictures()
    actor('norman_ship', hull.save('made/ship.dae'), 'made/ship.png',
          [('horse1', 'made/ship_horse_a.xml'), ('horse2', 'made/ship_horse_b.xml'), ('man1', 'made/norman_archer.xml'),
           ('man2', 'made/ship_steersman.xml'),
           ('root', actor('sail', sail.save('made/sail.dae'), 'made/sail.png', (), OWNED))], OWNED, None, 'made/still.xml')


main()
