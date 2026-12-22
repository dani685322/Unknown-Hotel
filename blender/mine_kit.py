"""Kit of parts for the Diggings: the old mine the hotel was built over, the deepest part of its cellars.

    blender --background --factory-startup --threads 4 --python blender/mine_kit.py

Writes src/assets/rooms/mine.glb, checks it, assembles two halls in scenes/mine-kit.blend and takes the pictures.
SHOTS=entrance,left picks pictures (names in SHOTS_, SHOTS=none for none). Original designs.

Same conventions as hall_kit.py, whose builder is used here: GAME axes, x right, y up, z out of the wall into the room, every
piece modelled where it belongs above the floor. Rock is made by `crag`: a wall of tilted facets with cracks between them.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hall_kit as hall
from hall_kit import *
import service_kit as serve
from service_kit import disc, bolt, sleeve, seam, UP, DOWN, SIDE, BACK
from mathutils import geometry
NAME = 'mine'
GLB = hall.GLB = os.path.join(ROOT, 'src', 'assets', 'rooms', 'mine.glb')

ROCK, UMBER, SLATE, NIGHTROCK, OCHRE = rgb('#86705f'), rgb('#5f4c40'), rgb('#4a5b70'), rgb('#2b3748'), rgb('#96643a')
TIMBER, OLD, CUT, PALE = rgb('#a27c50'), rgb('#74583c'), rgb('#cfa56d'), rgb('#b59b72')
STEEL, RUST, TIN, ROOT_, SOIL = rgb('#56524f'), rgb('#8a4526'), rgb('#8b8a84'), rgb('#8c7558'), rgb('#44372c')
MUSH, ROPE, WAX, CLAY = rgb('#a9dcff'), rgb('#a58c5e'), rgb('#cfc09a'), rgb('#7a3426')
COLD, FLAME = np.array([.40, 1.0, 1.9]), np.array([1.9, .95, .35])
H45 = .7071


# ---------------------------------------------------------------- the modelling helper
class Mine(Kit):
    """A Kit that remembers which corners belong to hewn facets: those are never smoothed over."""
    def __init__(self, name, seed=1, dull=False): self.dull = dull; super().__init__(name, seed); self.keen, self.crisp = [], 0

    @property
    def mat(self): return self.mat_
    @mat.setter
    def mat(self, name): self.mat_ = 'walnut' if self.dull and name == 'brass' else name   # one draw call less for a few studs

    def add(self, points, tones, ao=True):
        self.keen += [self.crisp] * len(points); return super().add(points, tones, ao)

    def done(self, reach=.40, floor=.26, lamps=(), dirt=.55):
        return weld(self.build(reach, floor, [(Vector((s[0], -s[2], s[1])), *rest) for s, *rest in lamps]), dirt, self.keen)


def weld(obj, dirt, keen):
    """hall_kit.weld, but the corners of hewn facets are only shared inside one plane."""
    old, n = obj.data, len(obj.data.vertices)
    co, no, col = np.empty(n * 3), np.empty(n * 3), np.empty(n * 4)
    old.vertices.foreach_get('co', co); old.vertices.foreach_get('normal', no); old.color_attributes['Col'].data.foreach_get('color', col)
    co, no, col = co.reshape(-1, 3), no.reshape(-1, 3), col.reshape(-1, 4); mat = np.zeros(n, int)
    for f in old.polygons:
        for v in f.vertices: mat[v] = f.material_index
    shiny = [m.name.startswith('glow') for m in old.materials]; spots, back, keep = {}, np.zeros(n, int), []
    for v in range(n):
        if dirt and not shiny[mat[v]]:
            stain = min(1, max(0, .5 + .9 * noise.fractal(Vector(co[v]) * 1.7 + Vector((3.1, 8.2, 1.7)), 1.0, 2.0, 4))) * dirt
            c = col[v, :3] * (1.12 - .42 * stain) * (1 - .30 * dirt * max(0, 1 - co[v, 2] / .4)); col[v, :3] = c * (1 - .12 * stain) + c.mean() * .10 * stain
        near = spots.setdefault((*np.round(co[v] * 2500).astype(int).tolist(), int(mat[v]), keen[v] > 0), [])
        for w in near:
            k = min(keen[v], keen[w]) if keen[v] else 0
            if no[v] @ no[w] > (.68, .966, .82)[k] and np.abs(col[v, :3] - col[w, :3]).max() < .010 + (.36, .32, .65)[k] * col[w, :3].max(): back[v] = back[w]; break
        else: near.append(v); back[v] = len(keep); keep.append(v)
    faces, mats = [], []
    for f in old.polygons:
        loop = [int(back[i]) for i in f.vertices]; loop = [v for i, v in enumerate(loop) if v != loop[i - 1]]
        if len(loop) > 2 and len(set(loop)) == len(loop): faces.append(loop); mats.append(f.material_index)
    mesh = bpy.data.meshes.new(old.name + '_w'); mesh.from_pydata(co[keep].tolist(), [], faces)
    for m in old.materials: mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index', mats); mesh.polygons.foreach_set('use_smooth', [True] * len(faces)); mesh.update()
    layer = mesh.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); layer.data.foreach_set('color', col[keep].ravel()); mesh.color_attributes.active_color = layer
    obj.data = mesh; bpy.data.meshes.remove(old); return obj


# ---------------------------------------------------------------- rock
def clip(poly, nx, ny, d):
    """What is left of a convex outline where nx x + ny y <= d."""
    out = []
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        a, b = nx * x0 + ny * y0 - d, nx * x1 + ny * y1 - d
        if a <= 0: out.append((x0, y0))
        if a * b < 0: t = a / (a - b); out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    return out


def tidy(poly, near=.02):
    out = []
    for q in poly:
        if not out or math.hypot(q[0] - out[-1][0], q[1] - out[-1][1]) > near: out.append(q)
    while len(out) > 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= near: out.pop()
    return out


def bedded(x, y, lean=.34, s=0.0, high=4.8):
    """The colour of the rock: tilted beds of brown and blue-black, darker toward the ceiling, with rusty seams."""
    v = y * math.cos(lean) - x * math.sin(lean) + .55 * fuzz(x * .55, y * .55, s)
    band = .5 + .5 * math.sin(v * 3.6 + s); blue = band * band * (.55 + .55 * y / high) + .22 * y / high
    tone = blend(blend(ROCK, UMBER, .5 + 1.2 * fuzz(x * 1.1, y * 1.1, s + 4)), blend(SLATE, NIGHTROCK, .35 + fuzz(x * .9, y * .9, s + 9)), blue)
    rust = max(0, fuzz(x * .8 + 3, v * 2.2, s + 2) - .22) * 2.4
    return blend(tone, OCHRE, min(.65, rust))


def crag(p, x0, x1, y0, y1, n, lim, tone=bedded, lean=18, long=1.6, gap=.007, tilt=.42, period=0, put_=None, ridge=.42, veins=()):
    """A hewn face over a rectangle. `lim(x, y)` gives the lowest and highest z allowed there; `put_` bends it into place.
    With `period` its left edge fits its right one. Returns the height of the rock at x, y."""
    c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean)); put_ = put_ or (lambda x, y, z: (x, y, z))
    to = lambda x, y: (c * x + s * y, (c * y - s * x) * long)
    sites = []
    for _ in range(n):
        best = None
        for _ in range(9):
            q = (rng.uniform(x0, x1), rng.uniform(y0, y1)); u, v = to(*q)
            far = min((math.hypot(u - a, v - b) for sx, sy, _ in sites for k in ((-1, 0, 1) if period else (0,)) for a, b in (to(sx + k * period, sy),)), default=9)
            if best is None or far > best[0]: best = (far, q)
        x, y = best[1]; sites.append((x, y, dict(gx=rng.uniform(-tilt, tilt), gy=rng.uniform(-tilt, tilt * .8), u=rng.random() ** .8, ridge=rng.random() < ridge, tone=rng.uniform(.80, 1.18))))
    every = [(x + k * period, y, q) for x, y, q in sites for k in ((-1, 0, 1) if period else (0,))]
    caps, verts, high, loops, owner = [], [], [], [], []
    for i, (cx, cy, q) in enumerate(every):
        a, b = to(cx, cy); wide = period or 0
        cell = [(x0 - wide, y0), (x1 + wide, y0), (x1 + wide, y1), (x0 - wide, y1)]
        for j, (ox, oy, _) in enumerate(every):
            if j == i or len(cell) < 3: continue
            u, v = to(ox, oy); du, dv = u - a, v - b
            nx, ny = du * c - dv * s * long, du * s + dv * c * long; d = (u * u + v * v - a * a - b * b) / 2
            cell = clip(cell, nx, ny, d - gap * math.hypot(nx, ny))
        cell = tidy(cell)
        if len(cell) < 3: continue
        for t in (1, .65, .4, .2, 0):
            zs = [t * (q['gx'] * (x - cx) + q['gy'] * (y - cy)) for x, y in cell]; box = [lim(x, y) for x, y in cell]
            lo, up = max(l - z for (l, _), z in zip(box, zs)), min(h - z for (_, h), z in zip(box, zs))
            if lo <= up: break
        flat_ = lo <= up; h = lo + (up - lo) * q['u'] if flat_ else sum(l + (m - l) * q['u'] for l, m in box) / len(box)
        plane = lambda x, y, t=t, h=h, q=q, cx=cx, cy=cy: h + t * (q['gx'] * (x - cx) + q['gy'] * (y - cy))
        inside = all(x0 <= x <= x1 for x, _ in cell)
        if not inside: cell = clip(clip(cell, 1, 0, x1), -1, 0, -x0)
        if len(cell) < 3: continue
        z = [plane(x, y) if flat_ else min(lim(x, y)[1], max(lim(x, y)[0], plane(x, y))) for x, y in cell]
        loops.append(list(range(len(verts), len(verts) + len(cell)))); verts += cell; high += z; shade = [tone(x if period else min(x1, max(x0, x)), y) * q['tone'] for x, y in cell]; owner += shade
        caps.append((cell, z, q, flat_, inside, plane, shade))
    if not caps: return lambda x, y: 0
    floor_, span = min(high), max(1e-3, max(high) - min(high)); lit = lambda t, z: t * (.80 + .38 * (z - floor_) / span)
    keen = p.crisp; p.crisp = 1
    for cell, z, q, flat_, inside, plane, shade in caps:
        spot = [put_(x, y, h) for (x, y), h in zip(cell, z)]
        mx, my = sum(x for x, _ in cell) / len(cell), sum(y for _, y in cell) / len(cell)
        seen = any(len(cut(cell, strip)) > 2 for strip in veins)
        if flat_ and (seen or not inside or not q['ridge'] or len(cell) < 5): p.face(spot, [lit(t, h) for t, h in zip(shade, z)])
        else:
            lift = min(lim(mx, my)[1], sum(z) / len(z) + (.055 if q['u'] < .75 else -.03)); mid = put_(mx, my, lift)
            for k in range(len(cell)): j = (k + 1) % len(cell); f = (.88, 1.0, 1.12)[k % 3]; p.face([spot[k], spot[j], mid], [lit(shade[k] * f, z[k]), lit(shade[j] * f, z[j]), lit(shade[k] * f, lift) * 1.1])
        if seen and flat_:  # the brass-coloured vein runs over this facet
            old = p.mat; p.mat = 'brass'
            for strip in veins:
                part = cut(cell, strip)
                if len(part) > 2: p.face([put_(x, y, plane(x, y) + .004) for x, y in part], GOLD * rng.uniform(.65, 1.7), False)
            p.mat = old
    p.crisp = 2
    got, _, tris, from_, _, whose = geometry.delaunay_2d_cdt([Vector(q) for q in verts], [], loops, 0, 1e-5)
    for f, w in zip(tris, whose):
        if w: continue
        i = [from_[v][0] if from_[v] else None for v in f]
        if None in i: continue
        (ax, ay), (bx, by), (dx, dy) = (verts[k] for k in i)
        turn = (bx - ax) * (dy - ay) - (by - ay) * (dx - ax)
        if abs(turn) < 1e-7: continue
        if turn < 0: i = i[::-1]
        q = [Vector(put_(*verts[k], high[k])) for k in i]; way = (q[1] - q[0]).cross(q[2] - q[0])
        if way.length < 1e-7: continue
        way.normalize(); step = min(1, (max(high[k] for k in i) - min(high[k] for k in i)) / .07); f = 1 + step * ((.35 if way.y > .30 else -.30 if way.y > -.3 else -.50)); p.face(q, [lit(owner[k], high[k]) * f for k in i])
    p.crisp = keen
    flats = [(to(cx, cy), pl) for (cx, cy, q), pl in ((e, c_[5]) for e in every for c_ in caps if c_[2] is e[2])]
    def top(x, y): u, v = to(x, y); return min(flats, key=lambda e: math.hypot(e[0][0] - u, e[0][1] - v))[1](x, y)
    return top


def cut(cell, strip):
    """The part of a convex outline inside a convex strip (both counter-clockwise)."""
    part = list(cell)
    for (a, b), (c, d) in zip(strip, strip[1:] + strip[:1]):
        if len(part) < 3: return []
        nx, ny = d - b, a - c; part = clip(part, nx, ny, nx * a + ny * b)
    return tidy(part, .004)


def vein(points, wide=.016, bits=4):
    """A crooked seam of ore through [(x, y)], cut into short strips that catch the light one by one."""
    line = []
    for (a, b), (c, d) in zip(points, points[1:]):
        for k in range(bits): t = k / bits; line.append((a + (c - a) * t + rng.uniform(-.028, .028), b + (d - b) * t + rng.uniform(-.028, .028)))
    line.append(points[-1]); out = []
    for k, ((a, b), (c, d)) in enumerate(zip(line, line[1:])):
        if rng.random() < .16: continue
        l = math.hypot(c - a, d - b) or 1; u, v = (d - b) / l, (a - c) / l; w0, w1 = (wide * rng.uniform(.25, 1.5) for _ in (0, 1))
        out.append([(a + u * w0, b + v * w0), (c + u * w1, d + v * w1), (c - u * w1, d - v * w1), (a - u * w0, b - v * w0)])
    return out


def stone(p, at, size, tone=None, n=7, under=True):
    """A broken block; the small ones are simpler."""
    n = min(n, 6) if max(size) < .125 else n
    bm = bmesh.new(); g = PI * (3 - math.sqrt(5)); spin = Matrix.Rotation(rng.uniform(0, 6.3), 3, 'Y') @ Matrix.Rotation(rng.uniform(-.5, .5), 3, 'X')
    for i in range(n):
        y = 1 - 2 * (i + .5) / n; r = math.sqrt(1 - y * y); q = Vector((r * math.cos(i * g), y, r * math.sin(i * g))) * rng.uniform(.86, 1.12)
        q = spin @ q; bm.verts.new((q.x * size[0], q.y * size[1], q.z * size[2]))
    bmesh.ops.convex_hull(bm, input=list(bm.verts)); bm.normal_update(); tone = bedded(at[0] * 3 + at[2], at[1] * 2 + 1.2, s=at[0] * 5) if tone is None else tone
    keen = p.crisp; p.crisp = 1
    for f in bm.faces:
        q = [v.co.copy() for v in f.verts]; way = (q[1] - q[0]).cross(q[2] - q[0])
        if way.dot(sum(q, Vector())) < 0: q = q[::-1]; way = -way
        way.normalize()
        if under and way.y < -.55: continue
        p.face([Vector(at) + v for v in q], tone * (.92 + .38 * way.y) * rng.uniform(.80, 1.15))
    p.crisp = keen; bm.free()


# ---------------------------------------------------------------- timber, iron and what grows
def along(p, a, b):
    """A frame at a whose third axis points to b."""
    a, b = Vector(a), Vector(b); return Within(p, Matrix.Translation(a) @ (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4())


def log(p, a, b, r, tone=TIMBER, sides=8, rows=3, r1=None, caps='ab', rough=.12, grain=.24, wob=.06):
    """A prop: hewn along its length, no two sides alike, pale where it was sawn."""
    a, b = Vector(a), Vector(b); way = b - a; u = way.normalized(); s = u.orthogonal().normalized(); t = u.cross(s); r1 = r1 or r
    f, g = [rng.uniform(1 - rough, 1 + rough * .3) for _ in range(sides)], [rng.uniform(1 - grain * 1.5, 1 + grain) for _ in range(sides)]; rings = []
    for i in range(rows + 1):
        q = i / rows; c = a + way * q + (s * rng.uniform(-1, 1) + t * rng.uniform(-1, 1)) * r * wob * (0 < i < rows)
        rings.append([c + (s * math.cos(k / sides * math.tau) + t * math.sin(k / sides * math.tau)) * (r + (r1 - r) * q) * f[k] * rng.uniform(.95, 1.03) for k in range(sides)])
    keen = p.crisp; p.crisp = 1
    for k in range(sides):
        j = (k + 1) % sides; first = p.add([ring[e] for ring in rings for e in (k, j)], [tone * g[k] * (1 + .12 * math.sin(i * 2.1 + k * 1.7)) * f_ for i in range(rows + 1) for f_ in (.90, 1.08)])
        for i in range(rows): q = first + 2 * i; p.tie((q, q + 1, q + 3, q + 2))
    for key, ring, flip in (('a', rings[0], True), ('b', rings[-1], False)):
        if key not in caps: continue
        ring = ring[::-1] if flip else ring; p.face(ring, [CUT * (.62 if k % 3 else .95) for k in range(sides)])
        if r < .10 or sides < 7: continue
        m = sum(ring, Vector()) / sides; out = (u if not flip else -u) * .003; e = ring[rng.randrange(sides)] - m; w = out.normalized().cross(e) * .11
        p.face([m - w + out, m + e * .94 + out, m + w + out], tone * .25, False)
    p.crisp = keen


def slat(p, long, wide, thick=.028, tone=TIMBER, ends=(1, 1), nails=1, back=False, grain=1):
    """A rough board lying on z = 0 of its frame, along x, its ends broken off."""
    a, b, h = -long / 2, long / 2, wide / 2; q = rng.uniform
    right = [(b + q(-.02, .01), -h)] + ([(b + q(.02, .06), -h * .4), (b - q(.01, .05), h * .15)][:2 if long > 1 else 1] if ends[1] else []) + [(b + q(-.01, .02), h)]
    left = [(a + q(-.02, .01), h)] + ([(a - q(.02, .06), h * .4), (a + q(.01, .05), -h * .1)][:1 if long > 1 else 2] if ends[0] else []) + [(a + q(-.01, .02), -h)]
    line = right + left; m = len(line); a0 = p.add([(x, y, z) for z in (0, thick) for x, y in line], [tone * f for f in (.50, .72) for _ in line])
    for k in range(m): j = (k + 1) % m; p.tie((a0 + k, a0 + j, a0 + m + j, a0 + m + k))
    p.face([(x, y, thick) for x, y in line], tone * 1.08)
    if back: p.face([(x, y, 0) for x, y in line[::-1]], tone * .8)
    for k in range(grain):
        y, x, l = q(-h * .7, h * .7), q(a + .05, 0), long * q(.25, .45); p.face([(x, y, thick + .0015), (x + l * .5, y - .004, thick + .0015), (x + l, y + q(-.01, .01), thick + .0015), (x + l * .5, y + .004, thick + .0015)], tone * .42, False)
    if nails:
        for x in (a + .06, b - .06):
            for k in range(nails): p.stud(x + q(-.012, .012), (k - (nails - 1) / 2) * wide * .5 + q(-.01, .01), thick, .012, STEEL * .8, 1.0)


def wedge(p, x, y, z, w, h, d, turn=0, tone=PALE):
    """Driven in with a hammer: thick at one end, nothing at the other."""
    with p.moved((x, y, z), (0, 0, turn)):
        a, b, f, k = -w / 2, w / 2, d / 2, h * .15
        p.face([(a, -h / 2, f), (b, -k / 2, f), (b, k / 2, f), (a, h / 2, f)], tone); p.face([(a, h / 2, f), (b, k / 2, f), (b, k / 2, -f), (a, h / 2, -f)], tone * 1.2); p.face([(a, -h / 2, -f), (b, -k / 2, -f), (b, -k / 2, f), (a, -h / 2, f)], tone * .6); p.face([(a, -h / 2, -f), (a, -h / 2, f), (a, h / 2, f), (a, h / 2, -f)], CUT)


LEG = [(.020, 0), (.030, .03, 1.4), (.017, .07, .8), (.036, .24, 1.3), (.022, .52, .9), (.036, .60, 1.4), (.018, .66, .8), (.030, .72, 1.3), (.026, 1.0)]
def leg(p, a, b, fat_=1.0, tone=WOOD * 1.35, sides=6):
    """A turned leg or banister out of the hotel, still varnished."""
    long = (Vector(b) - Vector(a)).length
    with along(p, a, b): p.turn([(r * fat_, z * long, *t) for r, z, *t in LEG], tone, sides); p.face([(.026 * fat_ * math.cos(k / sides * math.tau), .026 * fat_ * math.sin(k / sides * math.tau), long) for k in range(sides)], tone * 1.5)


def chain(p, points, size=.055, tone=STEEL * 1.3, thick=.0095):
    """Links along a line of points, every other one turned."""
    pts = [Vector(q) for q in points]; total = sum((b - a).length for a, b in zip(pts, pts[1:])); n = max(1, round(total / (size * 1.45)))
    def at(d):
        for a, b in zip(pts, pts[1:]):
            l = (b - a).length
            if d <= l + 1e-6: return a.lerp(b, min(1, d / l))
            d -= l
        return pts[-1]
    for k in range(n):
        a, b = at(total * k / n), at(total * (k + 1) / n); u = (b - a).normalized(); s = u.orthogonal().normalized(); s = s if k % 2 else u.cross(s); m, l = (a + b) / 2, (b - a).length * .66
        ring = [m - u * l, m - u * l * .3 + s * size * .42, m + u * l * .3 + s * size * .42, m + u * l, m + u * l * .3 - s * size * .42, m - u * l * .3 - s * size * .42]
        p.pipe(ring + ring[:1], thick, tone * (1 + .18 * (k % 2)), 3)


def hook(p, x, y, z, s=1.0, tone=STEEL * 1.4):
    p.pipe([(x, y + .10 * s, z), (x, y, z), (x + .035 * s, y - .045 * s, z), (x + .075 * s, y - .01 * s, z), (x + .072 * s, y + .03 * s, z)], lambda t: .011 * s * (1.1 - .5 * t), tone, 4)


def root(p, points, r=.03, tone=ROOT_, sides=4, tip=.18, hairs=0):
    """A root, thinner and thinner; a few hairs grow out of it."""
    pts = curve([Vector(q) for q in points], 2) if len(points) > 2 else [Vector(q) for q in points]
    p.pipe(pts, lambda t: r * (1 - (1 - tip) * t) * (1 + .12 * math.sin(t * 23)), tone, sides)
    for k in range(hairs):
        q = pts[1 + rng.randrange(max(1, len(pts) - 2))]; w = Vector((rng.uniform(-.16, .16), rng.uniform(-.34, -.10), rng.uniform(0, .05)))
        p.pipe([q, q + w * .5 + Vector((w.x * .3, 0, .01)), q + w], lambda t: r * .34 * (1 - .8 * t), tone * 1.15, 3)


def mushroom(p, x, y, z, h, r, lean=(0, 0), glow='glow-mushroom', sides=6):
    """A pale stalk and a cap that gives a light of its own."""
    old = p.mat; p.mat = 'walnut'; top = Vector((x + lean[0] * h, y + h, z + lean[1] * h))
    p.pipe([(x, y - .01, z)] + ([(x + lean[0] * h * .35, y + h * .55, z + lean[1] * h * .35)] if h > .15 else []) + [top], lambda t: r * (.30 - .12 * t), MUSH * .55, 3 if r < .05 else 4)
    p.mat = glow or 'walnut'; t = MUSH * (1 if glow else 1.5)
    with p.stand(*top, (math.degrees(lean[1]) * .5, 0, -math.degrees(lean[0]) * .5)): p.turn([(r * .22, .004, .5), (r, -r * .14, .6), (r * .72, r * .44, 1.0), (0, r * .70, 1.25)], t, sides)
    p.mat = old


KEY_ = [(-.010, -.10), (.042, -.10), (.042, -.070), (.012, -.066), (.034, -.050), (.034, -.030), (.012, -.028), (.012, .036), (.046, .066), (.040, .104), (0, .126), (-.040, .104), (-.046, .066), (-.012, .036)]
def key(p, x, y, z, turn, s=1.0, tone=GOLD, rot=(-90, 0), tag=None, hole=True):
    """A guest's key; by default it lies on something."""
    old = p.mat; p.mat = 'brass'
    with p.moved((x, y, z), (rot[0], turn, 0)), p.moved(rot=(0, rot[1], 0)):
        p.face([(a * s, b * s, .004) for a, b in KEY_], tone, False)
        if hole: p.face([(.016 * s * math.cos(a), (.08 + .018 * math.sin(a)) * s, .0052) for a in (k / 4 * math.tau for k in range(4))], BLACK, False)
        if tag is not None: p.mat = 'walnut'; p.face([(-.03, .13, .003), (.03, .13, .003), (.03, .21, .003), (0, .235, .003), (-.03, .21, .003)], tag, False)
    p.mat = old


def number_plate(p, x, y, z, w=.24, h=.14, turn=0, tone=GOLD * .9):
    """What is left of a room: its plate, without the number."""
    old = p.mat; p.mat = 'brass'
    with p.moved((x, y, z), (0, 0, turn)):
        c = .025; line = [(-w / 2 + c, -h / 2), (w / 2 - c, -h / 2), (w / 2, -h / 2 + c), (w / 2, h / 2 - c), (w / 2 - c, h / 2), (-w / 2 + c, h / 2), (-w / 2, h / 2 - c), (-w / 2, -h / 2 + c)]
        p.sweep(line, [(0, 0), (0, .008, .9), (-.012, .014, 1.5), (-.018, .009, .7)], tone, cap=1.05)
        for s in (-1, 1): p.stud(s * (w / 2 - .032), 0, .010, .010, STEEL, 1.0)
    p.mat = old


def lamp(p, x, y, z, s=1.0, glow='glow-lamp'):
    """The diggers' oil lamp: tank, chimney, hood and a wire bail; y is where it hangs from."""
    old = p.mat; p.mat = 'walnut'; y0 = y - .42 * s
    with p.stand(x, y0, z):
        p.mat = 'brass'; p.turn([(0, 0, .5), (.076 * s, 0, .6), (.084 * s, .016 * s, 1.3), (.078 * s, .070 * s, 1.0), (.050 * s, .094 * s, 1.4), (.050 * s, .112 * s, .8)], GOLD * .75, 8)
        p.mat = glow; p.turn([(.044 * s, .110 * s), (.060 * s, .150 * s), (.058 * s, .215 * s), (.044 * s, .250 * s)], PAGE, 8)
        p.mat = 'walnut'; p.turn([(.046 * s, .246 * s, .6), (.096 * s, .252 * s, .7), (.092 * s, .264 * s, 1.4), (.040 * s, .300 * s, 1.1), (.036 * s, .330 * s, .9), (.050 * s, .334 * s, 1.4), (0, .350 * s, 1.2)], STEEL * 1.2, 8)
        for k in range(4): a = (k + .5) * PI / 2; c, d = math.cos(a), math.sin(a); p.pipe([(c * .066 * s, d * .066 * s, .09 * s), (c * .078 * s, d * .078 * s, .18 * s), (c * .066 * s, d * .066 * s, .258 * s)], .0045 * s, STEEL * 1.4, 3)
    p.pipe([(x - .088 * s, y0 + .25 * s, z), (x - .080 * s, y0 + .34 * s, z), (x, y0 + .42 * s, z), (x + .080 * s, y0 + .34 * s, z), (x + .088 * s, y0 + .25 * s, z)], .006 * s, STEEL * 1.5, 3); p.mat = old


# ---------------------------------------------------------------- walls and ceiling
def swell(low, high, y0=2.6, y1=3.5):
    """How far the rock may stand out: flat where people and furniture are, bulging above."""
    def lim(x, y):
        t = min(1, max(0, (y - y0) / (y1 - y0))); e = min(1, max(0, (1.5 - abs(x)) / .22)); return low[0] + (low[1] - low[0]) * t * e, (high[0] + (high[1] - high[0]) * t) * (.55 + .45 * e)
    return lim


def panel():
    p = Mine('panel', 3)
    veins = vein([(-1.42, 1.22), (-.70, 1.48), (-.10, 1.86), (.55, 2.02), (1.40, 2.52)], .017) + vein([(-1.0, 1.24), (-.45, 1.42), (.20, 1.66)], .010, 3) + vein([(.30, 2.10), (.78, 2.38), (1.05, 2.86), (1.38, 3.02)], .012, 3)
    top = crag(p, -1.5, 1.5, 0, 4.8, 44, swell((.012, .05), (.112, .335)), lean=26, veins=veins)
    p.mat = 'brass'
    for x, y, r in ((-1.10, 1.36, .018), (-.68, 1.54, .026), (-.62, 1.50, .015), (-.08, 1.90, .022), (.52, 2.06, .026), (.58, 2.01, .016), (1.08, 2.36, .020)): p.stud(x, y, min(.10, top(x, y)), r, GOLD * 1.6, .7)
    p.mat = 'walnut'; return p.done()


def panel_worn():
    p = Mine('panel_worn', 9, True)
    crag(p, -1.5, 1.5, 0, 4.8, 28, lambda x, y: (.010, .045) if y < 2.2 else swell((.012, .05), (.112, .335), 3.0, 3.6)(x, y), lambda x, y: bedded(x, y, -.30, 5.0), lean=-32, long=1.5)
    # what came down, held back by whatever boards there were
    for x, y, z, a, b, c in ((-.95, 2.36, .05, .24, .19, .060), (-.42, 2.48, .05, .30, .21, .065), (.22, 2.40, .05, .25, .18, .060), (.70, 2.30, .05, .21, .15, .06), (-.10, 2.83, .10, .24, .17, .12), (.55, 2.74, .09, .20, .14, .10), (-1.18, 1.55, .04, .12, .11, .06)): stone(p, (x, y, z), (a, b, c), None, 8)
    for y, x, long, wide, turn, tone in ((.20, -.06, 2.30, .25, 1.2, OLD), (.56, .06, 2.46, .22, -1.6, TIMBER), (.93, -.16, 2.10, .27, 2.2, PALE * .9), (1.32, .04, 2.36, .20, -.6, WOOD * 1.5), (1.68, -.02, 2.20, .24, -3.0, TIMBER * .9), (2.06, -.10, 2.00, .21, 3.2, OLD * 1.1)):
        with p.moved((x, y, .055), (0, 0, turn)):
            slat(p, long, wide, .024, tone, nails=1)
            if y == 1.32: p.mat = 'brass'; quad(p, -long * .46, long * .46, wide * .28, wide * .38, .026, GOLD * .8, False); p.mat = 'walnut'
    for x, turn, tone in ((-.80, 91.5, TIMBER), (.66, 88, PALE)):
        with p.moved((x, 1.16, .080), (0, 0, turn)): slat(p, 2.30, .15, .032, tone, nails=2)
    return p.done()


def post():
    p = Mine('post', 4); z = .165
    crag(p, -.28, .28, 0, 4.8, 11, lambda x, y: (.03, .10 if y < 2 else .17), lean=20, long=1.0, ridge=0)
    p.block(.40, .10, .22, .0, .05, .155, OLD * .9, 'BD')
    log(p, (0, .10, z), (.015, 3.86, z), .125, TIMBER, 8, 5, .115, caps='')
    # headboard and wedges, one of them a chair leg
    p.block(.52, .11, .36, 0, 3.935, .20, OLD * 1.25, 'B'); p.face([(-.265, 3.88, .3805), (-.05, 3.905, .3805), (.12, 3.90, .3805), (-.05, 3.915, .3805)], OLD * .4, False)
    wedge(p, .13, .135, .20, .22, .07, .12, 180); wedge(p, -.16, 3.845, .20, .20, .07, .14, 8); wedge(p, .16, 3.845, .20, .20, .07, .14, 172)
    leg(p, (-.225, .12, .20), (-.105, 1.12, .245), .95)
    for y, tone in ((.98, STEEL * 1.2), (3.12, RUST * .9)):
        with p.stand(.005, y, z): p.turn([(.126, -.026, .7), (.138, -.022, 1.0), (.138, .022, 1.4), (.126, .026, 1.5)], tone, 8)
        bolt(p, (0, y, z + .128), (0, 0, 0), .018, tone * 1.4)
    number_plate(p, .004, 2.10, z + .112, .20, .125, -5)
    # an old rope somebody hung their coat on
    for k in range(2): y = 2.42 + k * .034; p.pipe([(.137 * math.cos(a), y + .010 * math.sin(a * 2 + k), z + .137 * math.sin(a)) for a in (-.35 + q / 6 * 3.84 for q in range(7))], .015, ROPE, 3)
    p.pipe([(.12, 2.43, z + .06), (.155, 2.30, z + .07), (.15, 2.14, z + .06), (.165, 2.02, z + .07)], .013, ROPE * .9, 3)
    for x, h, r in ((.20, .07, .032), (.245, .045, .022), (.17, .04, .02)): mushroom(p, x, .0, .245, h, r, (.1, .1), None, 5)
    return p.done(.30, .28)


def cornice():
    """Broken rock along the ceiling line with roots hanging out of it; repeats without a seam."""
    p = Mine('cornice', 5); X, T = 1.625, 1.32
    round_ = lambda x: x / (2 * X) * math.tau
    def tone(x, y): a = round_(x); return bedded(.52 * math.cos(a) + 7, 3.5 + y + .30 * math.sin(a), 0, 3.0) * .95
    def put_(x, y, z): a = round_(x); rag = (1 - y / T) * (.07 * math.sin(a * 2 + 1) + .05 * math.sin(a * 5)); return (x, 3.53 + y * .952 + rag - z * .25, .005 + y * .24 + z)
    crag(p, -X, X, 0, T, 13, lambda x, y: (0, .002) if y < .01 else (.0, .13) if y < T * .96 else (.03, .13), tone, 10, 1.3, period=2 * X, put_=put_)
    for pts, r in (([(-1.34, 4.62, .32), (-1.20, 4.15, .39), (-1.27, 3.82, .33), (-1.17, 3.45, .35)], .050), ([(-.62, 4.74, .42), (-.42, 4.36, .45), (-.02, 4.18, .40), (.16, 3.88, .36), (.12, 3.50, .37)], .064), ([(-.20, 4.30, .42), (-.30, 4.02, .40), (-.24, 3.70, .34)], .030), ([(.78, 4.66, .38), (.86, 4.24, .41), (.76, 3.92, .33)], .038), ([(1.12, 4.78, .43), (1.30, 4.32, .42), (1.21, 3.94, .34), (1.30, 3.60, .31)], .048)): root(p, pts, r, sides=5, tip=.10, hairs=1)
    return seam(p.done(.35, .28), X)


def beam():
    p = Mine('beam', 6); y = 4.18
    log(p, (-5.25, y + .015, 0), (0, y - .02, 0), .165, TIMBER, 9, 4, .172, caps='', wob=.10); log(p, (0, y - .02, 0), (5.25, y + .015, 0), .172, TIMBER * .97, 9, 4, .160, caps='', wob=.10)
    # the splice in the middle: iron straps and bolts
    for x in (-.42, 0, .42):
        with p.moved((x, y - .015, 0), SIDE): p.turn([(.170, -.05, .8), (.190, -.045, 1.2), (.190, .045, 1.2), (.170, .05, 1.0)], (RUST if x else STEEL * 1.2), 8)
        for s in (-1, 1): bolt(p, (x, y - .02, s * .186), (0, 0, 0) if s > 0 else BACK, .024, STEEL * 1.7)
    # packing up to the rock: split blocks, wedges, a banister
    for x, w, h, turn in ((-4.40, .60, .34, 3), (-2.95, .42, .30, -4), (-1.45, .60, .36, 2), (1.35, .48, .30, -3), (3.2, .62, .38, 4)):
        with p.moved((x, y + .16 + h / 2, 0), (0, 0, turn)): p.block(w, h * .5, .34, 0, -h * .22, 0, OLD * rng.uniform(.8, 1.2), 'D'); p.block(w * .7, h * .5, .26, .04, h * .24, 0, PALE * rng.uniform(.7, 1.0), 'DT')
        if abs(x) < 3.5: wedge(p, x + w * .7, y + .20, .02, .26, .09, .22, 180, PALE)
    leg(p, (-2.55, 4.36, .06), (-2.20, 4.76, .02), 1.5, sides=5)
    # a chain slung over it, and hooks for lamps
    ring = [(1.95 + .02 * math.sin(a * 2), y + .205 * math.sin(a), .205 * math.cos(a)) for a in (k / 7 * math.tau for k in range(8))]; p.pipe(ring, .013, STEEL, 3)
    chain(p, [(1.95, 3.985, .06), (1.95, 3.80, .06)], .07, STEEL * 1.4, .011); hook(p, 1.95, 3.765, .06, .75)
    for x in (-3.6, -1.0): p.pipe([(x, y - .13, .09), (x, y - .27, .10), (x + .045, y - .315, .10), (x + .09, y - .27, .10)], lambda t: .014 * (1.1 - .5 * t), STEEL * 1.4, 3)
    return p.done(.35, .28)


def ceiling():
    """Lagging boards from cap to cap; the rock and the roots have pressed through."""
    p = Mine('ceiling', 8)
    with p.moved((0, 4.80, 0), (90, 0, 0)):  # third axis points down
        def lim(x, y): e = min(1, (1.8 - abs(y)) / .5); return (.17 - .13 * e, .175 + (.12 + .22 * max(0, fuzz(x * .7, y * .8, 3))) * e)
        crag(p, -5.25, 5.25, -1.8, 1.8, 24, lim, lambda x, y: bedded(x * .8, 3.3 + y * .5, .2, 6.0) * .9, 20, 1.3, .02, .30, ridge=.45)
        x = -4.98
        while x < 5.1:
            w = rng.uniform(.26, .40); short = rng.random() < .28; long = 3.5 if not short else rng.uniform(1.5, 2.4); y = 0 if not short else rng.choice((-1, 1)) * (1.76 - long / 2)
            hang = rng.uniform(.27, .33) if not short else .30
            with p.moved((x, y, hang), (rng.uniform(-1.5, 1.5) if not short else -4 * np.sign(y), 0, 90 + rng.uniform(-4, 4))): slat(p, long, w, .03, rng.choice((TIMBER, OLD, OLD * .8, PALE * .8)), (1, 1) if short else (0, 0), nails=0, grain=1)
            x += w + (rng.uniform(.03, .10) if rng.random() < .55 else rng.uniform(.45, .85))
        for pts, r in (([(-3.4, -.7, .16), (-3.1, -.2, .44), (-2.6, .1, .56), (-2.42, .2, .86)], .066), ([(.4, .9, .16), (.7, .6, .42), (1.3, .5, .46), (1.7, .15, .58), (1.74, .05, .80)], .072), ([(3.6, -.9, .16), (3.8, -.6, .46), (4.2, -.2, .52), (4.25, -.1, .74)], .056)): root(p, pts, r, sides=5, tip=.10)
    return p.done(.45, .30)


def track():
    """Narrow rails on sleepers sunk into the gravel; every three and a quarter metres the same, end to end."""
    p = Mine('track', 41, True); Z, g = 1.625, .375
    def flat_(pts, y, tone, ao=False): p.face([(x, y, z) for x, z in pts] if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) < 0 else [(x, y, z) for x, z in pts[::-1]], tone, ao)
    zs = [-Z + 2 * Z * k / 12 for k in range(13)]; edge = lambda z, s: s * (1.02 + .09 * math.sin(z / Z * PI + s) + .05 * math.sin(z / Z * PI * 3 + 2 * s + .4))
    for a, b in zip(zs, zs[1:]):  # the trodden bed
        for s in (-1, 1):
            t0, t1 = (SOIL * (.92 + .14 * math.sin(z / Z * PI + s)) for z in (a, b)); e_ = rgb('#3a2f26') * .90
            q = [((0, a), t0), ((edge(a, s), a), e_), ((edge(b, s), b), e_), ((0, b), t1)]
            q = q if s < 0 else q[::-1]; q = q[::-1] if sum(u[0][0] * v[0][1] - v[0][0] * u[0][1] for u, v in zip(q, q[1:] + q[:1])) > 0 else q; p.face([(x, .005, z) for (x, z), _ in q], [t for _, t in q], False)
    for k in range(4):  # sleepers; one is a stair tread from the hotel
        z, turn = -Z + (k + .5) * Z / 2, (2, -3, 1, -2)[k]; tone = (OLD, TIMBER * .8, WOOD * 1.3, OLD * .85)[k]; w = (.68, .62, .70, .64)[k]
        with p.moved((.02 * (k - 1.5), 0, z), (0, turn, 0)):
            p.wrap([(.012, .004, .5), (0, .016, .9)], 2 * w, .19, tone, 0, -.095, top=1.05); p.face([(-w, .004, -.107), (-w, .016, -.095), (w, .016, -.095), (w, .004, -.107)][::-1], tone * .6, False)
            if k == 2:
                p.mat = 'brass'; flat_([(-w + .02, .070), (w - .02, .070), (w - .02, .084), (-w + .02, .084)], .0175, GOLD * .8); p.mat = 'walnut'
            for q in range(3): x = rng.uniform(-w, w * .3); flat_([(x, -.05 + q * .05), (x + .25, -.046 + q * .05), (x + .42, -.05 + q * .05), (x + .2, -.055 + q * .05)], .0170, tone * .45)
            for s in (-1, 1):
                for e in (-1, 1): p.stud  # spikes follow below, on the rails
    for s in (-1, 1):
        for x0, y0, x1, y1, t in ((-.052, .017, -.026, .019, .8), (-.026, .019, -.022, .030, .5), (-.022, .030, .022, .030, 1.9), (.022, .030, .026, .019, .5), (.026, .019, .052, .017, .8)): p.face([(s * g + x0, y0, Z), (s * g + x1, y1, Z), (s * g + x1, y1, -Z), (s * g + x0, y0, -Z)], (STEEL * 1.15 if t > 1 else RUST * .9) * t, False)
        for k in range(4):
            for e in (-1, 1):
                z = -Z + (k + .5) * Z / 2 + e * .05; x = s * g + e * .043; a = p.add([(x - .016, .018, z + .012), (x + .016, .018, z + .012), (x + .016, .018, z - .012), (x - .016, .018, z - .012), (x, .028, z)], [RUST * t for t in (.8, .9, 1.1, 1.0, 1.7)], False)
                for i in range(4): p.tie((a + i, a + (i + 1) % 4, a + 4))
    p.crisp = 1
    for k in range(62):  # gravel
        for _ in range(9):
            x, z, r = max(-1.3, min(1.3, rng.gauss(0, .62))), rng.uniform(-Z + .07, Z - .07), rng.uniform(.020, .064)
            if abs(abs(x) - g) > .06 + r and (abs((z + Z) % (Z / 2) - Z / 4) > .13 + r or abs(x) > .75): break
        m, turn, t = 5, rng.uniform(0, 6), blend(bedded(x * 4, z * 3 + 1, s=2.0), SOIL * 1.4, .55) * rng.uniform(.6, 1.05); h = min(.027, r * .55)
        ring = [(x + r * rng.uniform(.75, 1.2) * math.cos(turn - q / m * math.tau), .004, z + r * rng.uniform(.65, 1.1) * math.sin(turn - q / m * math.tau)) for q in range(m)]; mid = (x + r * .2, h, z - r * .1)
        a = p.add(ring + [mid], [t * f for f in (.55, .85, 1.15, 1.0, .65, 1.35)], False)
        for q in range(m): p.tie((a + q, a + (q + 1) % m, a + m))
    p.crisp = 0
    return p.done(.1, 1, dirt=.30)


# ---------------------------------------------------------------- dividing walls
def rockface(p, x0, x1, y0, y1, n, F, seed, back=True, deep=.165, lean=22):
    """The same stretch of wall from both sides, F deep at its thinnest."""
    for turn in (0, 180) if back else (0,):
        with p.moved(rot=(0, turn, 0)):
            a, b = (x0, x1) if not turn else (-x1, -x0); s = seed + (3 if turn else 0)
            crag(p, a, b, y0, y1, n, lambda x, y: (F, F + deep), lambda x, y: bedded(x, y, .3 if not turn else -.25, s), lean if not turn else -lean, 1.35, .010, .46, ridge=.5)


def divider():
    p = Mine('divider', 101, True); A, F = 2.40, .17
    for s in (-1, 1): a, b = sorted((s * (A + .06), s * 5.25)); rockface(p, a, b, 0, 4.8, 11, F, 1.0 + s)
    rockface(p, -A - .06, A + .06, 3.90, 4.8, 6, F, 4.0)
    for s in (-1, 1):  # what lies between the two frames: lagging along the jamb and over the head
        with p.moved((s * (A + .05), 0, 0), (0, -90 * s, 0)): quad(p, -.20, .20, 0, 3.9, 0, NIGHTROCK * .6)
        for y, t in ((.45, OLD), (1.25, TIMBER), (2.1, OLD * .8), (2.95, PALE * .8)):
            with p.moved((s * (A + .045), y, 0), (0, -90 * s, 0)), p.moved(rot=(0, 0, rng.uniform(-3, 3))): slat(p, .44, rng.uniform(.26, .5), .03, t, (0, 0), 0, grain=1)
        for z in (-.19, .19):
            log(p, (s * 2.50, 0, z), (s * 2.475, 3.70, z), .155, TIMBER * rng.uniform(.85, 1.1), 8, 3, .145, caps='')
            wedge(p, s * 2.42, 3.675, z, .20, .06, .16, 0 if s < 0 else 180, PALE)
    p.face([(-A, 3.90, -.2), (A, 3.90, -.2), (A, 3.90, .2), (-A, 3.90, .2)], NIGHTROCK * .5)
    for z, x0, x1 in ((.185, -2.92, 2.86), (-.185, -2.84, 2.94)): log(p, (x0, 3.86, z), (x1, 3.84, z), .155, TIMBER, 8, 3, .150, 'ab')
    for turn in (0, 180):
        with p.moved(rot=(0, turn, 0)):
            number_plate(p, 2.485, 1.98, .322, .22, .13, 4)
            for y in (.70, 3.35):
                with p.stand(-2.49, y, .19): p.turn([(.150, -.03, .8), (.158, -.026, 1.1), (.158, .026, 1.4), (.150, .03, 1.4)], RUST, 8)
            root(p, [(-3.35, 4.7, .26), (-3.42, 4.0, .30), (-3.25, 3.2, .305), (-3.40, 2.5, .315), (-3.33, 2.0, .30)], .048, hairs=1); root(p, [(-3.9, 4.6, .30), (-3.75, 3.9, .31), (-3.95, 3.35, .32)], .032, hairs=0); root(p, [(4.3, 4.75, .28), (4.15, 4.1, .305), (4.38, 3.4, .32), (4.28, 2.85, .30)], .042, hairs=1)
            with p.moved((3.85, 1.12, .285), (0, 0, 5)): slat(p, 1.6, .24, .03, OLD, nails=2)
            with p.moved((3.90, 1.52, .285), (0, 0, -7)): slat(p, 1.35, .20, .03, WOOD * 1.4, nails=2)
            with p.moved((3.42, 1.25, .312), (0, 0, 86)): slat(p, 1.15, .13, .03, PALE, nails=2)
            for x, h, r in ((-4.42, .10, .045), (-4.30, .06, .03), (-4.52, .05, .028)): mushroom(p, x, 0, .305, h, r, (0, .05), None, 5)
    return p.done(.40, .27)


def divider_b():
    p = Mine('divider_b', 102, True); M, F, G0, G1, GT = 1.72, .165, 2.62, 3.72, 2.62
    for s in (-1, 1):
        a, b = sorted((s * (M + .10), s * G0)); rockface(p, a, b, 0, 3.90, 5, F, 1.5 + s)
        a, b = sorted((s * G1, s * 5.25)); rockface(p, a, b, 0, 3.90, 6, F, 2.5 + s)
        a, b = sorted((s * G0, s * G1)); rockface(p, a, b, GT, 3.90, 2, F, 3.5 + s)
        p.face([(a, GT, -F), (b, GT, -F), (b, GT, F), (a, GT, F)], NIGHTROCK * .5)
        for x, way in ((G0, 1), (G1, -1), (M + .10, -1)):
            with p.moved((s * x, 0, 0), (0, 90 * way * s, 0)): quad(p, -.20, .20, 0, 3.9 if x < 2 else GT, 0, NIGHTROCK * .7)
        for x in (G0 + .02, G1 - .02): log(p, (s * x, 0, .02), (s * (x - .01), GT - .05, -.01), .095, OLD * 1.1, 7, 2, caps='')
        log(p, (s * (G0 - .22), GT, .02), (s * (G1 + .20), GT - .02, .0), .11, TIMBER, 7, 2)
        for z in (-.19, .19):
            log(p, (s * (M + .15), 0, z), (s * (M + .13), 3.70, z), .150, TIMBER * rng.uniform(.85, 1.1), 8, 3, .140, caps='')
        # loose boards over the side gap; one is the back of a hotel chair, one hangs by a single nail
        for y, x, long, wide, turn, z, tone in ((.34, 0, 1.36, .24, 3, .10, OLD), (.86, .02, 1.42, .21, -5, .115, WOOD * 1.4), (1.38, -.03, 1.34, .25, 4, .10, TIMBER), (1.98, .05, 1.40, .20, 17 * s, .12, PALE * .9)):
            with p.moved((s * ((G0 + G1) / 2 + x), y, z), (0, 0, turn)): slat(p, long, wide, .03, tone, back=True)
        with p.moved((s * (G0 + .42), 1.10, .145), (0, 0, 93)): slat(p, 1.75, .13, .03, PALE, back=True, nails=2)
    rockface(p, -5.25, 5.25, 3.90, 4.8, 9, F, 5.0)
    p.face([(-M - .1, 3.90, -.2), (M + .1, 3.90, -.2), (M + .1, 3.90, .2), (-M - .1, 3.90, .2)], NIGHTROCK * .5)
    for z, x0, x1 in ((.185, -2.30, 2.22), (-.185, -2.20, 2.32)): log(p, (x0, 3.86, z), (x1, 3.84, z), .155, TIMBER, 8, 3, .150)
    for turn in (0, 180):
        with p.moved(rot=(0, turn, 0)):
            number_plate(p, -1.855, 2.02, .315, .22, .13, -4)
            for x, y in ((-1.86, .85), (1.86, 3.2)):
                with p.stand(x, y, .19): p.turn([(.146, -.03, .8), (.156, -.026, 1.1), (.156, .026, 1.4), (.146, .03, 1.4)], RUST, 8)
            for s in (-1, 1): wedge(p, s * 1.66, 3.655, .19, .18, .06, .16, 0 if s < 0 else 180, PALE)
            root(p, [(-4.6, 4.7, .26), (-4.5, 4.0, .30), (-4.7, 3.2, .31), (-4.58, 2.4, .30)], .048, hairs=1); root(p, [(3.0, 4.7, .27), (3.12, 4.1, .305), (2.95, 3.4, .31), (3.05, 2.9, .25)], .042, hairs=1)
            leg(p, (4.05, .02, .30), (3.80, .98, .24), 1.2)
    return p.done(.40, .27)


def screen():
    """Cribbing: timbers laid crosswise like a woodpile, full of rubble, stepped down toward the hall."""
    p = Mine('screen', 103, True); h = .30
    ends = [3.18, 3.22, 3.10, 3.20, 3.12, 3.16, 3.05, 2.50, 2.42, 1.95, 1.86, 1.40, 1.30, .86, .74, .40]
    for turn in (0, 180):  # rubble behind the timbers
        with p.moved(rot=(0, turn, 0)):
            for b, low, top_, n in ((3.02, 0, 2.06, 9), (2.40, 2.04, 2.66, 3), (1.84, 2.64, 3.25, 2), (1.27, 3.23, 3.84, 2), (.70, 3.82, 4.44, 1)):  # its joints lie behind the long timbers
                u, v = (.02, b) if not turn else (-b, -.02); crag(p, u, v, low, top_, n, lambda x, y: (.05, .15), lambda x, y: bedded(x, y, .2, 7.0 + turn / 90), 12, 1.1, .02, .5, ridge=.2)
    k = 0; y = 0
    while y < 4.7:
        r = .145; e = ends[k]; tone = rng.choice((TIMBER, OLD * 1.15, TIMBER * .85, PALE * .85))
        if k % 2 == 0:  # lengthwise, one on each face
            for z in (-.150, .150): log(p, (.0, y + r, z * .66), (e, y + r + rng.uniform(-.01, .01), z * .66), r * .98, tone * rng.uniform(.85, 1.1), 6, 1, caps='b')
        else:
            n = max(1, round(e / 1.10))
            for q in range(n):
                x = .16 + (e - .32) * (q / (n - 1) if n > 1 else 0)
                if e > .5 or q == 0: log(p, (x, y + r, -.245), (x + rng.uniform(-.02, .02), y + r, .245), r * .97, tone * rng.uniform(.85, 1.15), 6, 1)
        y += h - .002; k += 1
    # rubble on the steps, wedges, and a hotel bell's worth of mushrooms
    for x, y0, a in ((2.80, 2.09, .20), (2.18, 2.68, .19), (1.60, 3.28, .18), (1.05, 3.87, .17), (2.56, 2.09, .13), (.57, 4.47, .16)): stone(p, (x, y0 + a * .30, .02 * (k % 3)), (a, a * .72, min(.2, a)), None, 8)
    for s in (-1, 1): p.pipe([(3.02, .20, s * .235), (3.02, .30, s * .245), (3.02, 1.60, s * .245), (3.02, 1.70, s * .235)], .014, RUST, 4); p.pipe([(1.70, .20, s * .235), (1.62, 2.2, s * .245)], .013, RUST * .8, 4)
    leg(p, (2.42, 1.98, .20), (2.60, 2.60, .06), 1.3)
    with p.moved((3.115, 1.04, 0), (0, 90, 0)): number_plate(p, 0, 0, .06, .24, .14, 6)
    return p.done(.35, .27)


def column():
    """A pillar of rock the diggers did not dare to take, hooped with iron."""
    p = Mine('column', 104, True); R, U = .36, math.tau * .36
    def shape(y): return .372 + .040 * abs(y / 2.4 - 1) ** 2.2
    def put_(x, y, z): a = x / R + PI / 2; r = shape(y) + z; q = r / max(abs(math.cos(a)), abs(math.sin(a))) ** .35; return (min(.475, max(-.475, q * math.cos(-a))), y, min(.475, max(-.475, q * math.sin(a))))
    def tone(x, y): a = x / R; return bedded(math.cos(a) * .5, y + .25 * math.sin(a), .1, 8.0)
    crag(p, -U / 2, U / 2, 0, 4.8, 24, lambda x, y: (.01, .085), tone, 14, .55, .008, .22, period=U, put_=lambda x, y, z: (lambda q: (-q[0], q[1], q[2]))(put_(x, y, z)), ridge=.92)
    for k, (a, y0, y1, r) in enumerate(((45, 0, 4.1, .062), (135, 0, 3.6, .058), (225, 0, 4.3, .062), (315, 0, 3.8, .058))):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); log(p, (c * .455, y0, s * .455), (c * .435, y1, s * .435), r, (TIMBER, OLD * 1.2, PALE * .9, TIMBER * .85)[k], 6, 1, caps='b')
    for y, t in ((.62, RUST), (2.08, STEEL * 1.25), (3.42, RUST * .9)):  # hoops
        ring = [(q * math.cos(a), q * math.sin(a)) for a, q in ((k / 16 * math.tau, .468 if k % 4 else .462) for k in range(16))]; ring = [(x * (1.10 if k % 4 == 2 else 1), z * (1.10 if k % 4 == 2 else 1)) for k, (x, z) in enumerate(ring)]
        rows = [p.add([(max(-.470, min(.470, x * o)), y + h, max(-.470, min(.470, z * o))) for x, z in ring], [t * f] * 16) for o, h, f in ((.96, -.034, .6), (1.0, -.030, .9), (1.0, .030, 1.3), (.96, .034, 1.6))]
        for a, b in zip(rows, rows[1:]):
            for k in range(16): j = (k + 1) % 16; p.tie((a + j, a + k, b + k, b + j))
        for a in (0, 90, 180, 270):
            with p.moved(rot=(0, a, 0)): bolt(p, (.07, y, .466), (0, 0, 0), .017, t * 1.7)
    for x, y, z, turn in ((.20, 2.15, .430, 80), (-.24, 3.50, .430, 95), (.16, .70, .430, 85)): wedge(p, x, y, z, .16, .05, .06, turn)
    number_plate(p, -.10, 2.06, .462, .22, .13, 8)
    for x, z, h, r in ((-.22, .44, .10, .036), (-.14, .455, .06, .022), (.45, .12, .08, .028), (.455, .02, .05, .02)): mushroom(p, x, 0, z, h, r, (0, 0), None, 5)
    return p.done(.35, .28)


# ---------------------------------------------------------------- lamps
def lamp_hang():
    p = Mine('lamp_hang', 12, True); y = 4.02
    log(p, (-.30, 4.70, 0), (.30, 4.71, 0), .055, OLD, 6, 1)
    chain(p, [(0, 4.66, 0), (0, y + .10, 0)], .075, STEEL * 1.4, .012); hook(p, -.035, y + .035, 0, .9)
    with p.stand(0, y - .10, 0): p.turn([(.035, .06, 1.0), (.22, -.02, .9), (.345, -.075, 1.2), (.352, -.088, 1.6), (.335, -.082, .7), (.20, -.035, .9), (.03, .045, 1.0)], TIN * .85, 12)
    lamp(p, 0, y - .01, 0, 1.52)
    return p.done(.2, .4, [((0, y - .35, 0), FLAME, 1.5, .6)], dirt=.5)


def lamp_wall():
    """Origin on the wall at the middle of the lamp."""
    p = Mine('lamp_wall', 13, True)
    p.sweep(notched(.11, .19, 0, .105, .015), [(0, 0), (-.003, .012, 1.4)], RUST, cap=1)
    p.pipe([(0, .10, .01), (0, .155, .09), (0, .19, .15), (0, .185, .185), (0, .205, .20)], lambda t: .015 * (1.1 - .5 * t), STEEL * 1.4, 5)
    for y in (.045, .165): p.stud(0, y, .012, .014, STEEL * 1.5, .8)
    lamp(p, 0, .185, .165, 1.02)
    return p.done(.15, .4, [((0, -.02, .165), FLAME, 1.6, .35)], dirt=.5)


# ---------------------------------------------------------------- doors and openings
def doorway(p, back=True):
    """Two props and a cap; the opening is 1.12 x 2.48."""
    if back: quad(p, -.60, .60, 0, 2.52, .012, BLACK * .12, False)
    for s in (-1, 1): log(p, (s * .655, 0, .10), (s * .645, 2.55, .10), .092, TIMBER * rng.uniform(.85, 1.1), 8, 2, .086, caps='')
    log(p, (-.735, 2.635, .102), (.735, 2.625, .102), .094, TIMBER * 1.05, 8, 2)
    for x, w in ((-.48, .36), (-.02, .42), (.44, .34)): p.block(w, .15, .13, x, 2.80, .075, OLD * rng.uniform(.8, 1.25), 'BD')
    wedge(p, -.24, 2.752, .10, .20, .06, .12, 0); wedge(p, .22, 2.752, .10, .18, .06, .12, 180)
    p.block(1.14, .035, .16, 0, .0175, .09, OLD * .9, 'BDLR')


def hinge(p, x, y, z, long=.62, way=1):
    with p.moved((x, y, z), (0, 0 if way > 0 else 180, 0)) if way > 0 else p.moved((x, y, z)):
        q = [(0, -.032), (long * .8, -.018), (long * .92, -.034), (long, 0), (long * .92, .034), (long * .8, .018), (0, .032)]
        p.sweep(q if way > 0 else [(-a, b) for a, b in q][::-1], [(0, 0), (-.003, .010, 1.3)], RUST * .85, cap=1)
    for k in (.12, .45, .75): p.stud(x + way * long * k, y, z + .010, .013, STEEL * 1.6, .8)


def ventdoor(p, tone=TIMBER, slide=.05, knob=.76):
    """Five planks, two ledges and a slide to let the air through; hinge side at x = 0, 1.10 wide, its face at z = .035."""
    x = 0
    for k, w in enumerate((.23, .20, .24, .21, .22)):
        line, t = [(x + .005, .05 + .012 * (k % 3)), (x + w - .005, .05 + .012 * ((k + 1) % 3)), (x + w - .005, 2.46 - .015 * (k % 2)), (x + .005, 2.46 - .010 * (k % 3))], tone * (1.0, .82, 1.12, .9, 1.02)[k]
        a = p.add([(u, v, z) for z in (0, .035) for u, v in line], [t * f for f in (.35, .62) for _ in line]); p.face([(u, v, .035) for u, v in line], [t * f for f in (.80, .95, 1.10, 1.02)]); x += w
        for i in range(4): j = (i + 1) % 4; p.tie((a + i, a + j, a + 4 + j, a + 4 + i))
    for k, (a, b) in enumerate(((.12, 1.9), (.34, .5), (.56, 2.2), (.78, 1.2), (.99, .8))): p.face([(a, b, .0365), (a + .004, b - .26, .0365), (a + .008, b, .0365), (a + .004, b + .22, .0365)], tone * .35, False)
    for y in (.42, 2.06):
        with p.moved((.55, y, .035), (0, 0, rng.uniform(-1, 1))): slat(p, 1.04, .15, .026, OLD * 1.15, (0, 0), 1, grain=1)
    with p.moved((.55, 1.0, .035), (0, 0, 43)): slat(p, 1.28, .12, .022, OLD, (0, 0), 0, grain=1)
    # the air hole and its shutter
    p.face([(x_, y_, .037) for x_, y_ in rect(.34, .20, .55, 1.70)], BLACK * .3, False)
    for y in (1.585, 1.815): p.block(.52, .03, .028, .55, y, .049, STEEL * 1.1, 'B')
    p.block(.22, .21, .010, .55 + slide * 2.4, 1.70, .043, RUST, 'B'); p.stud(.55 + slide * 2.4, 1.70, .048, .018, GOLD, 1)
    for y in (.42, 2.06): hinge(p, .0, y, .061, .60)
    p.mat = 'brass'  # a door knob from upstairs
    with p.moved((1.02, 1.08, .035)): p.turn([(.042, 0, .8), (.040, .008, 1.3), (.014, .014, .8), (.014, .05 * knob), (.033, .063 * knob, 1.2), (.036, .082 * knob, 1.5), (0, .10 * knob, 1.5)], GOLD, 8)
    p.mat = 'walnut'


def door_a():
    p = Mine('door_a', 21, True); doorway(p)
    with p.moved((-.55, 0, .035)): ventdoor(p)
    for x, w in ((-.30, .55), (.26, .60)): p.face([(x - w / 2, .035, .10), (x + w / 2, .035, .11), (x + w / 2 - .02, .15, .075), (x - w / 2 + .02, .16, .075)], rgb('#7a6a50'), False)  # sacking against the draught
    return p.done(.25, .28)


def hoteldoor(p, w, h, tone, plate=True):
    """A leaf out of the hotel lying on z = 0 of its frame, its middle at the origin."""
    p.sweep(rect(w, h), [(0, 0, .6), (0, .034, .7), (-.004, .038, 1.4)], tone, cap=1.0); p.face([(x, y, 0) for x, y in rect(w, h)[::-1]], tone * .5)
    for y, k in ((-h * .27, .30), (h * .20, .42)): p.sweep(rect(w * .62, h * k, 0, y), [(0, .038), (-.008, .048, 1.7), (-.028, .040, .55), (-.050, .050, 1.4)], tone, cap=1.12)
    if plate: number_plate(p, 0, h * .455, .038, .16, .09)
    p.mat = 'brass'
    with p.moved((w * .41, -h * .04, .038)): p.turn([(.030, 0, .8), (.012, .010, .9), (.012, .026), (.028, .036, 1.3), (.026, .050, 1.5), (0, .056, 1.5)], GOLD, 7)
    p.mat = 'walnut'


def door_b():
    p = Mine('door_b', 22, True); doorway(p)
    for k in range(4): x = -.40 + k * .27; p.block(.25, 2.42, .02, x, 1.25, .035, OLD * (.55, .75, .6, .7)[k], 'BTD')
    with p.moved((-.20, 1.28, .048), (0, 0, 7)): hoteldoor(p, .60, 2.16, WOOD * 1.45)
    with p.moved((.06, .60, .090), (0, 0, 80)): hoteldoor(p, .44, 1.26, rgb('#3f6a55') * 1.1, False)
    with p.moved((.06, 1.72, .108), (0, 0, -13)): slat(p, 1.34, .20, .028, PALE, nails=3)
    with p.moved((-.02, 2.22, .108), (0, 0, 6)): slat(p, 1.28, .17, .028, TIMBER, nails=3)
    with p.moved((.42, 1.42, .100), (0, 0, 84)): slat(p, 1.0, .15, .026, WOOD * 1.1, nails=2)
    chain(p, [(-.58, 1.16, .145), (-.20, 1.06, .155), (.20, 1.09, .155), (.58, 1.20, .145)], .085, STEEL * 1.5, .0125)
    for k in range(5): x = .30 + k * .035; p.face([(x, 1.93, .1385), (x + .006, 1.93, .1385), (x + .012, 2.02, .1385), (x + .006, 2.02, .1385)] if False else [(x, 1.985 + k * .002, .1395), (x + .006, 1.985 + k * .002, .1395), (x + .010, 2.03, .1395), (x + .004, 2.03, .1395)], BLACK, False)
    return p.done(.25, .28)


def door_open():
    p = Mine('door_open', 23, True); doorway(p)
    quad(p, -.58, .58, .03, 2.50, .016, BLACK * .10, False)
    first = len(p.points)
    with p.moved((-.555, 0, .045)): ventdoor(p, OLD * 1.35, -.05); x = 1.10; p.face([(x, .05, .035), (x, .05, 0), (x, 2.45, 0), (x, 2.45, .035)], OLD * .5)
    for k in range(first, len(p.points)):  # it has swung inward: drawn narrower, lower and darker toward its free edge
        q = p.points[k]; u = (q.x + .555) / 1.10; q.x = -.555 + .84 * u * (1.30 - .30 * u); q.z += (1.30 - q.z) * .075 * u; q.y = q.y * (1 - .55 * u); p.tones[k] = p.tones[k] * (1.10 - .72 * u)
    return p.done(.25, .28)


def opening():
    """A side drift. All its depth is drawn into twenty centimetres: every frame is smaller, darker and further off."""
    p = Mine('opening', 24); vx, vy = .10, 1.80
    y0, y1, X = .62, 3.18, .79
    crag(p, -X, -.60, y0, y1, 5, lambda x, y: (.02, .12), lean=10, long=.9, ridge=0); crag(p, .60, X, y0, y1, 5, lambda x, y: (.02, .12), lean=-10, long=.9, ridge=0)
    size = [(1.0, .150), (.70, .120), (.50, .092), (.36, .066), (.26, .042), (.19, .020)]; half, low, up = .52, vy - .92, 2.80 - vy + .02
    at = lambda s, x, y, z: (vx * (1 - s) + x * s, vy + (y - vy) * s, z)
    ring = lambda s, z: [at(s, -half, low, z), at(s, half, low, z), at(s, half, 2.78, z), at(s, -half, 2.78, z)]
    for k, ((s0, z0), (s1, z1)) in enumerate(zip(size, size[1:])):
        a, b, fade = ring(s0, z0), ring(s1, z1), .62 ** k
        for i, t in enumerate((SOIL * 1.5, ROCK * .75, UMBER * .5, SLATE * .85)):
            j = (i + 1) % 4; m = 3
            for q in range(m):  # rough walls: each side in three crooked strips
                u, v = q / m, (q + 1) / m; pick_ = lambda e, w: tuple(e[i][n] + (e[j][n] - e[i][n]) * w for n in range(3))
                p.face([pick_(a, u), pick_(a, v), pick_(b, v), pick_(b, u)], [t * fade * f for f in (1.15, 1.0, .75, .85)] if q % 2 else [t * fade * f * .72 for f in (1.0, 1.15, .85, .75)], False)
        w, d = .085 * s0, .012  # the timber frame at the mouth of this stretch
        if k:
            for s in (-1, 1): x = s * (half - .02); q = [at(s0, x - .06, low, z0 + .010), at(s0, x + .06, low, z0 + .010), at(s0, x + .05, 2.74, z0 + .010), at(s0, x - .05, 2.74, z0 + .010)]; p.face(q, [TIMBER * fade * f for f in (.8, 1.1, 1.3, .9)], False)
            p.face([at(s0, -half - .04, 2.62, z0 + .014), at(s0, half + .04, 2.60, z0 + .014), at(s0, half + .04, 2.75, z0 + .014), at(s0, -half - .04, 2.77, z0 + .014)], [TIMBER * fade * f for f in (.8, .9, 1.3, 1.2)], False)
        for s in (-1, 1): x = s * .24; p.face([at(s0, x - .022, low + .012, z0 + .003), at(s0, x + .022, low + .012, z0 + .003), at(s1, x + .022, low + .012, z1 + .003), at(s1, x - .022, low + .012, z1 + .003)], STEEL * 2.2 * fade, False)
        for q in (.25, .62): e0, e1 = s0 + (s1 - s0) * q, s0 + (s1 - s0) * (q + .16); g0, g1 = z0 + (z1 - z0) * q, z0 + (z1 - z0) * (q + .16); p.face([at(e0, -.36, low + .006, g0 + .002), at(e0, .36, low + .006, g0 + .002), at(e1, .36, low + .006, g1 + .002), at(e1, -.36, low + .006, g1 + .002)], OLD * fade * .8, False)
    s, z = size[-1]; e = ring(s, z); mid = p.add([at(s, .10, 1.72, z)], [rgb('#d08a3c') * .55], False); rim = p.add(e, [rgb('#3a2413') * .5] * 4, False)
    for k in range(4): p.tie((mid, rim + k, rim + (k + 1) % 4))
    # somebody stands beside the light
    fig = [(-.24, 1.02), (-.02, 1.02), (.0, 1.55), (-.04, 1.80), (-.07, 1.84), (-.06, 1.96), (-.13, 2.03), (-.20, 1.96), (-.19, 1.84), (-.25, 1.78), (-.27, 1.50)]; p.face([at(s, x, y, z + .002) for x, y in fig], BLACK * .3, False)
    p.mat = 'glow-lamp'; x, y, _ = at(s, .12, 1.52, 0); p.stud(x, y, z + .004, .017, PAGE, .5, .024); p.mat = 'walnut'
    # the mouth itself: real timber, a sill and a broken board
    for q in (-1, 1): log(p, (q * .60, .66, .118), (q * .595, 2.80, .118), .078, TIMBER * (1.05 if q > 0 else .9), 8, 3, caps='')
    log(p, (-.77, 2.90, .112), (.78, 2.88, .112), .086, TIMBER, 8, 2); log(p, (-.74, .70, .115), (.76, .69, .115), .078, OLD * 1.1, 8, 2)
    for x, w in ((-.45, .40), (.05, .44), (.52, .36)): stone(p, (x, 3.05, .085), (w * .55, .11, .085), None, 8, False)
    with p.moved((-.02, .98, .162), (0, 0, -9)): slat(p, 1.30, .15, .024, PALE, nails=2)
    root(p, [(.44, 3.1, .15), (.36, 2.72, .170), (.42, 2.35, .16), (.34, 2.05, .155)], .020, hairs=1)
    return p.done(.25, .30, dirt=.4)


# ---------------------------------------------------------------- the big pieces
def cart(p, L_=1.66, W_=.96, wheels=True, inside=NIGHTROCK, spill=0):
    """An ore cart on its own wheels, its length along x, its middle over the origin. Rim at 0.86."""
    lb, wb, y0, y1 = L_ * .76, W_ * .66, .34, .84; out = (L_ - lb) / 2; ow = (W_ - wb) / 2; iron = STEEL * 1.05
    def ring(t, o=0): a, b, y = lb / 2 + out * t + o, wb / 2 + ow * t + o, y0 + (y1 - y0) * t; return [(-a, y, b), (a, y, b), (a, y, -b), (-a, y, -b)]
    m = 3
    for k in range(m):  # riveted sheets, rusty below
        a, b = ring(k / m), ring((k + 1) / m); c, d = ring(k / m, -.022), ring((k + 1) / m, -.022)
        for i in range(4):
            j = (i + 1) % 4; t0, t1 = blend(iron, RUST, .75 - .3 * k), blend(iron, RUST, .55 - .3 * k); p.face([a[i], a[j], b[j], b[i]], [t0 * .8, t0 * .95, t1 * 1.15, t1 * 1.0]); p.face([c[j], c[i], d[i], d[j]], blend(iron, RUST, .35 + .25 * (i % 2)) * (.55 + .25 * k))
    p.face(ring(0)[::-1], iron * .4); p.face(ring(.12, -.022), inside)
    with p.stand(0, 0, 0): p.sweep(rect(L_ + .0, W_ + .0), [(-.022, y1 - .01, .8), (.026, y1 - .012, .8), (.030, y1 + .020, 1.2), (-.020, y1 + .026, 1.7), (-.026, y1 - .01, .7)], iron * 1.15)
    for s in (-1, 1):
        for x in (-.52, 0, .52):  # ribs
            a, b = Vector((x * .94, y0 - .02, s * (wb / 2 + .012))), Vector((x, y1, s * (W_ / 2 + .012))); q = Vector((.03, 0, 0)); o = Vector((0, 0, s * .016))
            f = [a - q + o, a + q + o, b + q + o, b - q + o]; p.face(f if s > 0 else f[::-1], RUST * 1.1); f = [a + q, a + q - o, b + q - o, b + q + o]
            for t in (.22, .55, .86): c = a.lerp(b, t) + o; bolt(p, c, (-16 if s > 0 else 16, 0 if s > 0 else 180, 0), .017, iron * 1.8)
        with p.moved((s * (lb / 2 + out * .5 + .004), (y0 + y1) / 2, 0), (0, 90 * s, 0)):
            for u in (-.24, .24): bolt(p, (u, .12, .05), (0, 0, 0), .018, iron * 1.8); bolt(p, (u * .8, -.14, -.02), (0, 0, 0), .018, iron * 1.8)
        p.block(1.52, .09, .085, 0, .295, s * .25, OLD * 1.1, 'T')  # frame
        p.pipe([(s * .76, .295, 0), (s * .84, .295, .0), (s * .90, .30, .035), (s * .945, .295, 0), (s * .90, .29, -.035), (s * .84, .295, 0)], .013, iron * 1.3, 4)
        p.block(.07, .10, .60, s * .775, .295, 0, OLD * 1.2, 'B' if False else '')
    if wheels:
        for x in (-.46, .46):
            p.pipe([(x, .165, -.40), (x, .165, .40)], .024, iron, 5)
            for s in (-1, 1):
                p.block(.10, .12, .06, x, .215, s * .25, iron * 1.2, 'T')
                with p.moved((x, .165, s * .375), (0, 0 if s > 0 else 180, 0)): p.turn([(.10, -.042, .4), (.168, -.036, .9), (.140, -.020, 1.3), (.136, .026, 1.6), (.106, .010, .6), (.044, .014, .9), (0, .050, 1.5)], blend(iron, RUST, .3), 10)


def centre():
    """An ore cart on a scrap of rail, full to the rim with the keys of rooms. Nobody has ever checked out of here."""
    p = Mine('centre', 31)
    with p.moved((0, .010, .10), (0, 90, 0)):
        cart(p, 1.70, 1.02, inside=GOLD * .25)
        n, m = 8, 5; heap = lambda x, z: .795 + .120 * max(0, 1 - (abs(x) / .80) ** 2.2) * max(0, 1 - (abs(z) / .47) ** 2.2) + .022 * fuzz(x * 5, z * 5, 2)
        p.mat = 'brass'; p.grid([[(-.80 + 1.60 * i / n, heap(-.80 + 1.60 * i / n, .47 - .94 * j / m), .47 - .94 * j / m) for i in range(n + 1)] for j in range(m + 1)], lambda j, i: GOLD * (.07 + .55 * rng.random() ** 2.2))
        for k in range(34):
            x, z = -.68 + 1.36 * ((k * .618) % 1) + rng.uniform(-.05, .05), rng.uniform(-.37, .37); y = min(.935, heap(x, z) + rng.uniform(.004, .022)); key(p, x, y, z, rng.uniform(0, 360), rng.uniform(1.25, 1.65), GOLD * rng.uniform(.45, 1.5), (-90 + rng.uniform(-17, 17), rng.uniform(-20, 20)), rng.choice((None, None, None, CLAY * 1.6, CREAM)), k % 2 == 0)
        for k in range(7):  # and over the rim
            s = rng.choice((-1, 1)); x = rng.uniform(-.65, .65); key(p, x, .76 - rng.uniform(0, .10), s * .52, 0 if s > 0 else 180, 1.15, GOLD * rng.uniform(.8, 1.4), (0, 0))
    p.mat = 'walnut'
    for x in (-.375, .375): p.block(.05, .034, 3.0, x, .017, 0, RUST * 1.2, 'BDF' if False else 'D')
    for z in (-1.2, -.4, .4, 1.2): p.block(1.30, .012, .17, 0, .006, z + .03, OLD, 'D')
    for x, z, k in ((.62, .95, 20), (.74, .55, 100), (-.66, 1.02, 200), (.12, 1.38, 60), (-.20, 1.26, 310), (.42, 1.22, 150), (-.80, .30, 10), (.82, -.50, 70), (-.72, -.86, 240), (.30, -1.30, 30), (-.30, -1.22, 170)): key(p, x, .040 if abs(abs(x) - .375) < .06 else .014, z, k, 1.2, GOLD * rng.uniform(.8, 1.4))
    leg(p, (-.60, .045, -.60), (-.12, .055, -.56), 1.35)   # a chair leg under the wheel
    stone(p, (.42, .10, .88), (.13, .09, .10)); stone(p, (-.46, .08, .86), (.10, .07, .09)); stone(p, (.62, .08, -.95), (.12, .07, .10)); stone(p, (-.62, .09, -1.15), (.14, .08, .11))
    return p.done(.35, .30, dirt=.4)


def hearth():
    """The diggers built themselves a place to pray: a mantelpiece out of the hotel, set into the rock. The candles burnt down
    long ago; what gives the light now has grown out of them."""
    p = Mine('hearth', 32); MAR, GILT = rgb('#c4b697'), GOLD * .8
    def lim(x, y): hollow = min(1, math.hypot(x / .84, (y - 2.55) / 1.16) ** 4); over = min(1, max(0, (y - 1.5) / 1.6)); return .05 + .10 * over * hollow, (.24 + .34 * over) * hollow + .10
    face_ = crag(p, -1.5, 1.5, 1.42, 4.8, 23, lim, lambda x, y: bedded(x, y, .2, 10.0), 24, 1.4, .014, .45, ridge=.3)
    for s in (-1, 1): a, b = sorted((s * 1.06, s * 1.5)); crag(p, a, b, 0, 1.42, 4, lambda x, y: (.10, .34), lambda x, y: bedded(x, y, .2, 10.0), 20, 1.0, .014, .4)
    # fireplace: hearthstone, dark mouth, two pilasters, frieze and shelf of cream marble
    p.block(2.30, .07, .77, 0, .035, .385, MAR * .55, 'BD'); quad(p, -.80, .80, .07, 1.12, .07, NIGHTROCK * .35)
    for s in (-1, 1):
        with p.moved((s * .74, 0, 0), (0, -90 * s, 0)): quad(p, .07, .46, .07, 1.12, 0, NIGHTROCK * .7) if s > 0 else quad(p, -.46, -.07, .07, 1.12, 0, NIGHTROCK * .7)
        x = s * .93; p.wrap([(.03, .07), (.03, .17), (.012, .20, 1.4), (0, .21), (0, 1.02), (.02, 1.05, 1.4), (.02, 1.09, 1.2), (0, 1.12, 1.4)], .34, .46, MAR, x)
        for k in range(3): p.sweep(rect(.055, .66, x + (k - 1) * .09, .61), [(0, .46), (-.010, .448, .45)], MAR, cap=.6)
        p.sweep(oval(.20, .20, 8, x, 1.24), [(0, .47), (-.012, .492, 1.5), (-.04, .474, .6)], MAR, cap=1.1)
    p.block(2.22, .26, .47, 0, 1.25, .235, MAR * .92, 'BT'); p.face([(-.76, 1.12, .07), (.76, 1.12, .07), (.76, 1.12, .47), (-.76, 1.12, .47)], NIGHTROCK * .5)
    p.wrap([(0, 1.36), (.035, 1.385, .8), (.050, 1.40, 1.4), (.085, 1.43, 1.1), (.085, 1.47, 1.5)], 2.22, .52, MAR, top=1.15)
    p.mat = 'brass'; keyhole(p, 0, 1.24, .472, .66, GILT * 1.2)
    for s in (-1, 1): p.pipe(spiral(s * .17, 1.25, .045, s, 1, 1.0, 6, .474, [(.16, -.02), (.40, .02)]), fat(.017), GILT, 3)
    p.mat = 'walnut'
    for a, b in (((.30, 1.37), (.42, 1.13)), ((.42, 1.24), (.52, 1.30))): p.face([(a[0], a[1], .4715), (b[0], b[1], .4715), (b[0] + .012, b[1], .4715), (a[0] + .008, a[1], .4715)][::-1], BLACK, False)
    # over it the frame of a mirror; the glass is gone and the rock looks out
    p.mat = 'brass'; w = p.moved((0, 2.55, .235), (-4, 0, 3))
    with w:
        p.sweep(oval(1.10, 1.62, 16), [(0, -.03, .5), (0, .035, .8), (-.02, .062, 1.5), (-.055, .040, .8), (-.085, .055, 1.5), (-.10, .0, .5)], GILT); shell(p, 0, .80, .13, .20, GILT * 1.2, 5)
    for k, (x, y) in enumerate(((-.26, 2.30), (-.06, 2.18), (.13, 2.26), (.28, 2.44), (-.36, 2.60))):  # room keys hung up like offerings
        z = .215; p.pipe([(x, y + .42 + .05 * (k % 3), z - .02), (x + .004, y + .11, z)], .004, ROPE, 3); key(p, x, y, z, 0, 1.15, GOLD * (1.3 - .15 * (k % 3)), (0, 0), CREAM if k == 1 else None)
    p.mat = 'walnut'
    glows, spots = [], []
    def candle(x, y, z, h, r=.026, cap_=.045):
        with p.stand(x, y, z): p.turn([(r * 2.0, 0, .8), (r * 1.1, .018, 1.1), (r * .95, h, 1.2), (0, h - .004, .8)], WAX, 6)
        mushroom(p, x, y + h, z, .035 + cap_ * .5, cap_, (rng.uniform(-.2, .2), rng.uniform(-.1, .2)), sides=6 if cap_ > .045 else 5); spots.append((x, y + h + .10, z + .06))
    for x, z, h, c in ((-1.02, .46, .20, .050), (-.86, .52, .11, .036), (-.72, .44, .26, .058), (-.55, .50, .08, .030), (.58, .48, .14, .042), (.74, .44, .24, .055), (.90, .52, .09, .034), (1.03, .43, .17, .046)): candle(x, 1.47, z, h, .024, c)
    for x, z, h, c in ((-.40, .40, .16, .052), (-.22, .56, .08, .036), (.02, .48, .22, .064), (.25, .58, .10, .040), (.42, .38, .15, .050)): candle(x, .07, z, h, .028, c)
    for x, z, h, c in ((-.56, .22, .30, .085), (-.40, .18, .20, .060), (.54, .20, .34, .095), (.36, .17, .22, .060)): mushroom(p, x, .07, z, h, c, (rng.uniform(-.15, .15), .12), sides=7); spots.append((x, .07 + h, z + .08))
    for x, z, a in ((-.62, .30, .10), (.62, .32, .11), (0, .20, .13), (.18, .22, .09), (-.2, .2, .08)): stone(p, (x, .07 + a * .5, z), (a, a * .8, a * .7))
    for pts, r in (([(-1.22, 4.75, .46), (-1.12, 4.0, .60), (-1.26, 3.2, .52), (-1.12, 2.4, .38), (-1.26, 1.7, .36), (-1.20, 1.0, .40), (-1.32, .3, .38)], .052), ([(-.85, 4.7, .5), (-.70, 4.2, .62), (-.82, 3.6, .56), (-.72, 3.1, .42)], .034), ([(1.15, 4.75, .48), (1.02, 4.1, .62), (1.20, 3.3, .54), (1.08, 2.6, .40), (1.22, 1.9, .34)], .046), ([(.5, 4.75, .5), (.62, 4.2, .62), (.42, 3.75, .60), (.50, 3.45, .50)], .030)): root(p, [(x, y, min(.77 - r, max(z if y < 1.6 else 0, (face_(x, y) if y > 1.45 else 0) + r * .6))) for x, y, z in pts], r, sides=4, hairs=1)
    with p.stand(.33, 1.47, .40): p.turn([(.09, 0, .8), (.085, .012, 1.3), (.02, .02)], WOOD, 8); p.mat = 'brass'; p.turn([(.066, .025, 1.6), (.052, .06, 1.0), (.034, .085, 1.4), (.010, .092, 1.2), (.014, .11, 1.5), (0, .116, 1.5)], GOLD, 9); p.mat = 'walnut'  # the desk bell
    lights = [((-.8, 1.72, .60), COLD, .9, .85), ((.8, 1.72, .60), COLD, .9, .85), ((0, .35, .60), COLD, 1.1, .85), ((-.5, .5, .35), COLD, .9, .5), ((.5, .5, .35), COLD, .9, .5)]
    return p.done(.40, .27, lights, dirt=.45)


def debris():
    p = Mine('debris', 42, True); p.crisp = 1
    for k in range(23):
        a, q = rng.uniform(0, math.tau), .58 * math.sqrt(rng.random()); r = rng.uniform(.025, .10) * (1.1 - q * .8); x, z = q * math.cos(a), q * math.sin(a); m = 5 + k % 2; h = min(.047, r * .6); t = bedded(x * 5, z * 4 + 2.4, s=3.0) * rng.uniform(.8, 1.2); turn = rng.uniform(0, 6)
        rim = [(max(-.6, min(.6, x + r * rng.uniform(.8, 1.15) * math.cos(turn - i / m * math.tau))), .0, max(-.6, min(.6, z + r * rng.uniform(.7, 1.1) * math.sin(turn - i / m * math.tau)))) for i in range(m)]; top = [(x + (u - x) * .55 + r * .1, h, z + (w - z) * .55) for u, _, w in rim]
        a = p.add(rim + top, [t * (.6, .85, 1.1, .9, .7, .8)[i % 6] for i in range(m)] * 2)
        for i in range(m): j = (i + 1) % m; p.tie((a + i, a + j, a + m + j, a + m + i))
        p.face(top, t * 1.25)
    p.crisp = 0
    with p.moved((-.10, .0, .12), (0, 28, 0)), p.moved(rot=(-90, 0, 0)): slat(p, .95, .11, .024, PALE, nails=1)
    with p.moved((.20, .008, -.26), (0, -40, 0)), p.moved(rot=(-90, 0, 0)): slat(p, .60, .09, .020, WOOD * 1.4, (1, 0), 1)
    key(p, .34, .012, .30, 40, 1.2, GOLD * 1.2, tag=CLAY * 1.5)
    return p.done(.12, .5, dirt=.35)


# ---------------------------------------------------------------- eight things
def ore_cart():
    """Tipped over against the wall, and nobody picked up what fell out."""
    p = Mine('ore_cart', 51)
    with Within(p, Matrix.Translation((-.06, .392, .118)) @ Matrix.Rotation(math.radians(4), 4, 'Z') @ Matrix.Rotation(math.radians(68), 4, 'X') @ Matrix.Scale(.80, 4)): cart(p, 1.66, .92, inside=RUST * .45)
    ore = lambda x, y: blend(SLATE, ROCK, .5 + .5 * math.sin(x * 7 + y * 5)) * 1.1
    for x, y, z, a in ((-.42, .24, .56, .19), (-.10, .20, .60, .21), (.26, .23, .56, .19), (.46, .20, .60, .14), (-.24, .42, .44, .16), (.10, .43, .42, .17), (-.56, .22, .54, .13), (-.30, .10, .78, .12), (.02, .09, .79, .11), (.34, .09, .78, .12), (-.66, .07, .76, .10), (.66, .07, .74, .11), (-.90, .06, .60, .09), (.90, .05, .56, .08)): stone(p, (x, y, z), (a, a * .78, a * .8), ore(x, y))
    p.mat = 'brass'
    for x, y, z, r in ((-.40, .37, .64, .040), (-.08, .34, .70, .050), (.27, .36, .64, .036), (.10, .56, .47, .040), (-.27, .54, .48, .030), (-.30, .18, .84, .030), (.36, .17, .84, .036), (.68, .14, .80, .026)):
        with p.moved((x, y, z), (-42, rng.uniform(-30, 30), rng.uniform(0, 90))): p.stud(0, 0, 0, r * .9, GOLD * 1.5, .5, r * .6); p.stud(r * 1.5, r * .2, -.006, r * .45, GOLD * 1.2, .7)
    p.mat = 'walnut'
    return p.done(.40, .28)


def prop_stack():
    """Spare timbers: some leaning, some lying, and two that were legs of a grand table."""
    p = Mine('prop_stack', 52)
    for k, (x, z) in enumerate(((-.0, .34), (-.0, .56), (.0, .78))): log(p, (-1.02 + .05 * k, .105, z), (1.06 - .06 * k, .105, z), .102, (TIMBER, OLD * 1.2, PALE * .9)[k], 8, 1)
    log(p, (-.96, .280, .44), (1.10, .285, .45), .098, OLD * 1.1, 8, 1); log(p, (-1.08, .280, .67), (.92, .280, .66), .095, TIMBER, 8, 1); log(p, (-.90, .450, .55), (.98, .455, .56), .092, PALE * .85, 8, 1)
    for x, x1, y, r, t in ((-.92, -.84, 2.62, .085, OLD), (-.70, -.62, 2.36, .080, TIMBER), (-.46, -.44, 2.80, .078, PALE * .9), (.72, .80, 2.44, .085, TIMBER * .9), (.95, .98, 2.70, .078, OLD * 1.2)): log(p, (x, .0, .235), (x1, y, r + .012), r, t, 7, 2, r * .9, caps='b')
    leg(p, (.36, .0, .24), (.42, 1.10, .055), 2.0, sides=8); leg(p, (.14, .0, .23), (.10, 1.10, .055), 2.0, sides=8)
    for s in (-.62, .60): p.pipe([(s, .02, .895), (s, .24, .885), (s + .01, .42, .77), (s, .555, .60), (s, .54, .48), (s, .37, .335), (s, .05, .225)], .012, ROPE, 4)
    for x in (-1.10, 1.14): wedge(p, x, .035, .80, .18, .07, .14, 0 if x > 0 else 180)
    return p.done(.35, .28)


def tool_rack():
    p = Mine('tool_rack', 53); Z = .10
    for s in (-1, 1): log(p, (s * .92, 0, Z), (s * .90, 1.98, Z), .055, OLD * 1.15, 7, 2, caps='b')
    for y in (1.62, .62):
        with p.moved((0, y, Z + .045), (0, 0, .8)): slat(p, 1.98, .13, .035, TIMBER, nails=2)
    def handle(x, y0, y1, lean=0, z=Z + .125, t=PALE): p.pipe([(x, y0, z), (x + lean * .5, (y0 + y1) / 2, z), (x + lean, y1, z)], lambda q: .016 + .004 * math.sin(q * PI), t, 6)
    for x in (-.70, -.32, .06, .42, .72): p.pipe([(x - .045, 1.63, Z + .07), (x - .05, 1.625, Z + .20)], .012, STEEL * 1.2, 4); p.pipe([(x + .045, 1.63, Z + .07), (x + .05, 1.625, Z + .20)], .012, STEEL * 1.2, 4)
    for x, y, t in ((-.70, 1.71, STEEL * 1.5), (-.32, 1.69, RUST)):  # two picks
        handle(x, .74, y + .03, .01); p.pipe([(x - .31, y - .11, Z + .13), (x - .16, y - .015, Z + .13), (x, y + .015, Z + .13), (x + .16, y - .015, Z + .13), (x + .31, y - .11, Z + .13)], lambda q: .006 + .024 * math.sin(PI * q), t, 5)
    for x, t in ((.06, STEEL * 1.4), (.42, blend(STEEL, RUST, .6) * 1.3)):  # two shovels, blade up
        handle(x, .56, 1.70); p.pipe([(x - .055, .56, Z + .125), (x + .055, .56, Z + .125)], .015, PALE, 5)
        p.grid([[(x - .07, 1.66, Z + .14), (x, 1.66, Z + .16), (x + .07, 1.66, Z + .14)], [(x - .115, 1.72, Z + .14), (x, 1.74, Z + .125), (x + .115, 1.72, Z + .14)], [(x - .11, 1.92, Z + .15), (x, 1.93, Z + .125), (x + .11, 1.92, Z + .15)], [(x - .03, 2.03, Z + .15), (x, 2.045, Z + .14), (x + .03, 2.03, Z + .15)]], lambda j, i: t * (.7 + .22 * j) * (1.2 if i == 1 else .9), back=True)
    handle(.72, .70, 1.70)  # the sledge
    with p.moved((.72, 1.72, Z + .125), SIDE): p.turn([(0, -.13, 1.0), (.050, -.13, 1.4), (.058, -.11, 1.0), (.050, -.03, .8), (.050, .03, .8), (.058, .11, 1.2), (.050, .13, 1.5), (0, .13, 1.1)], STEEL * 1.4, 8)
    # an umbrella between them; a lamp without its flame, a coil of rope and a cap on a nail
    with p.stand(-.13, .62, Z + .13, (0, 0, 3)): p.turn([(.010, 0), (.040, .22, .9), (.046, .60, 1.1), (.018, .74, .8)], WINE * 1.5, 8, flute=.22); p.pipe([(0, 0, .72), (0, 0, .92), (.03, 0, .96), (.07, 0, .93)], .011, EDGE, 5)
    for k in range(3): p.pipe([(.90 + (.13 + .008 * k) * math.sin(a), 1.30 + .20 * math.cos(a), Z + .075 + .022 * k) for a in (q / 10 * math.tau for q in range(11))], .014, ROPE * (1 - .1 * k), 4)
    with p.moved((-.92, 1.86, Z + .06), (62, 0, 0)): p.turn([(.155, 0, .8), (.160, .012, 1.5), (.112, .020, .8), (.105, .070, 1.1), (.060, .112, 1.3), (0, .122, 1.3)], rgb('#8a7f5e'), 10)
    # below: a bucket of drills and two stones for the edges
    with p.stand(.50, 0, .27): p.turn([(.115, 0, .7), (.150, .25, 1.1), (.158, .26, 1.6), (.142, .255, 1.0), (.125, .13, .35), (0, .13, .3)], TIN * .7, 10)
    for x, z, a in ((.46, .24, -5), (.54, .28, 6), (.51, .33, 2)):
        with p.stand(x, .12, z, (-4, 0, a)): p.turn([(.016, 0), (.016, .50), (.020, .52, 1.3), (0, .53, 1.5)], STEEL * 1.5, 6)
    stone(p, (-.45, .07, .25), (.16, .10, .13)); stone(p, (-.12, .05, .30), (.11, .07, .09)); return p.done(.30, .28)


def powder_box():
    """Blasting sticks in straw, a coil of fuse on the lid of the next box, and one length of it already laid."""
    p = Mine('powder_box', 54); STICK, SEAL = rgb('#b04a30'), rgb('#d8b98a')
    with p.stand(-.18, 0, .40):  # the chest: open, front boards with iron corners
        w, d, h = .96, .48, .44
        p.sweep(rect(w, d), [(0, 0, .5), (0, .02, .9), (0, h, 1.0), (-.030, h + .002, 1.5), (-.030, h - .16, .35)], TIMBER * 1.05); p.face([(-w / 2 + .03, -d / 2 + .03, h - .13), (w / 2 - .03, -d / 2 + .03, h - .13), (w / 2 - .03, d / 2 - .03, h - .13), (-w / 2 + .03, d / 2 - .03, h - .13)], rgb('#8f7a44') * .6)
        for z in (.15, .30): p.box((w + .004, d + .004, .010), (0, 0, z), OLD * .35, 'TD', False)
        for sx in (-1, 1): p.box((.05, .014, h), (sx * (w / 2 - .022), -d / 2 - .005, h / 2), RUST, 'B'); p.box((.014, .06, h), (sx * (w / 2 + .005), -d / 2 + .024, h / 2), RUST * .85, '')
        for row in range(2):
            for k in range(9):
                x, y, z = -.40 + k * .10 + rng.uniform(-.012, .012), -.115 + row * .22, h - .115 + rng.uniform(0, .02)
                with p.moved((x, y, z), (rng.uniform(-7, 7), 0, rng.uniform(-5, 5))), p.moved(rot=(90, 0, 0)):
                    p.turn([(0, -.10, 1.3), (.032, -.098, .9), (.032, .098, 1.1), (0, .10, 1.3)], STICK * rng.uniform(.8, 1.2), 6)
        for k in range(10): a, x, y = rng.uniform(0, 6.28), rng.uniform(-.42, .42), rng.uniform(-.19, .19); p.face([(x, y, h - .10), (x + .012, y + .004, h - .10), (x + .10 * math.cos(a), y + .06 * math.sin(a), h + rng.uniform(-.02, .05))], rgb('#c9a85c') * rng.uniform(.6, 1.1), False)
    with p.moved((-.18, .43, .165), (-14, 0, 0)):  # its lid leans open against the wall; a red band is all the warning there is
        with p.moved((0, .24, 0)): p.sweep(rect(1.0, .50), [(0, -.024, .6), (0, 0, .9), (-.006, .004, 1.4)], TIMBER * .9, cap=.95); p.face([(-.5, .25, -.024), (.5, .25, -.024), (.5, -.25, -.024), (-.5, -.25, -.024)], OLD)
        quad(p, -.5, .5, .20, .29, .0055, STICK * .8, False)
        for x in (-.36, .36): p.box((.05, .008, .001), (0, 0, 0), OLD, 'FBLRTD'); quad(p, x - .03, x + .03, .02, .47, .0065, OLD * 1.2, False)
    with p.stand(.66, 0, .36, (0, 14, 0)):  # the next box, still shut; the fuse lies on it
        p.sweep(rect(.52, .42), [(0, 0, .5), (0, .02, .9), (0, .30, 1.0), (.012, .302, .6), (.012, .330, 1.2), (0, .336, 1.5)], OLD * 1.3, cap=1.1)
        for sx in (-1, 1): p.box((.045, .012, .30), (sx * .238, -.215, .15), RUST, 'B')
        p.box((.42, .006, .06), (0, -.212, .16), STICK * .8, 'B', False)
        for k in range(5): q = .155 - .012 * (k % 2); p.pipe([(q * math.cos(a), q * math.sin(a), .350 + k * .020) for a in (i / 12 * math.tau for i in range(13))], .0125, ROPE * (1.15 if k % 2 else .85), 4)
    p.pipe([(.80, .44, .40), (.88, .36, .50), (.93, .15, .56), (.90, .014, .62), (.66, .012, .72), (.40, .012, .69), (.18, .012, .76), (-.10, .012, .73), (-.32, .012, .79)], .010, ROPE * 1.1, 4)
    with p.moved((-.42, .032, .80), (0, 12, 0)):
        for k, (y, z) in enumerate(((0, 0), (0, .064), (.054, .032))):
            with p.moved((0, y, z - .03), SIDE): p.turn([(0, -.10, 1.3), (.032, -.098, .9), (.032, .098, 1.1), (0, .10, 1.3)], STICK * (1.1 - .12 * k), 6)
        p.pipe([(-.03, .025, .055), (-.03, .09, .03), (-.03, .09, -.02), (-.03, .025, -.055)], .008, SEAL, 3)
    return p.done(.28, .28)


def rock_heap():
    """A small fall. Under it a chair, and the sleeve of whoever sat on it? No: only the chair."""
    p = Mine('rock_heap', 55, True)
    big = ((-.62, .16, .30, .34), (-.10, .20, .32, .40), (.48, .17, .30, .36), (.98, .10, .26, .24), (-1.02, .09, .24, .21), (-.34, .14, .62, .24), (.22, .13, .64, .25), (.70, .10, .60, .20), (-.36, .52, .24, .30), (.20, .56, .24, .32), (-.06, .84, .20, .25), (.58, .42, .22, .22), (-.76, .42, .20, .20), (.10, .96, .17, .20))
    for x, y, z, a in big: stone(p, (x, y, max(z, a * .75 + .01)), (a, a * .78, a * .74), bedded(x * 1.4, y * 2.2 + .8, .3, 12.0) * rng.uniform(.9, 1.15), 9)
    for x, y, z, a in ((-.78, .05, .66, .11), (-.52, .04, .80, .08), (-.08, .06, .80, .11), (.44, .05, .82, .08), (.92, .05, .62, .09), (1.16, .04, .40, .08), (-1.17, .04, .44, .08), (.0, .36, .56, .12), (.42, .34, .50, .11), (-.58, .36, .46, .10)): stone(p, (x, y, min(z, .89 - a)), (a, a * .75, a * .9), None, 7)
    leg(p, (.38, .28, .52), (.66, .86, .66), 1.7, sides=7); leg(p, (.05, .30, .60), (-.16, .80, .76), 1.7, sides=7); p.pipe([(.60, .72, .645), (.28, .67, .71), (-.12, .70, .74)], .018, WOOD * 1.4, 5)
    with p.moved((-.86, .42, .36), (0, 14, 58)): slat(p, .95, .15, .03, PALE, nails=2, back=True)
    p.mat = 'brass'
    for x, y, z in ((-.12, .47, .46), (.24, .33, .80), (-.62, .40, .48)): p.stud(x, y, z, .030, GOLD * 1.4, .8); p.stud(x + .05, y + .02, z, .018, GOLD * 1.2, .8)
    p.mat = 'walnut'
    return p.done(.35, .28)


def mushrooms():
    p = Mine('mushrooms', 56, True)
    # ledges of rock, one over the other
    for x, y, z, a, b, c in ((-.42, .10, .24, .42, .20, .24), (.24, .08, .28, .46, .17, .28), (.72, .07, .20, .26, .13, .20), (-.86, .06, .18, .22, .12, .17), (-.18, .46, .15, .44, .20, .15), (.42, .40, .13, .28, .18, .13), (.08, .90, .11, .36, .18, .11), (-.40, .84, .09, .20, .14, .09), (.14, 1.30, .08, .24, .15, .08), (-.10, .62, .03, .62, .52, .09), (.16, 1.12, .02, .40, .42, .08), (.62, .30, .04, .34, .32, .10)): stone(p, (x, y, z), (a, b, c), bedded(x, y * 2 + 2.6, .2, 14.0), 9)
    grow = [(-.52, .27, .36, .26, .115), (-.34, .28, .40, .17, .080), (-.66, .23, .30, .13, .062), (-.42, .27, .47, .09, .045), (.16, .22, .46, .22, .100), (.34, .21, .42, .14, .070), (.02, .22, .42, .11, .052), (.46, .18, .38, .08, .040), (.74, .17, .28, .13, .062), (.62, .15, .30, .07, .036), (-.86, .15, .26, .10, .048),
            (-.26, .62, .20, .20, .092), (-.06, .63, .22, .12, .060), (-.40, .60, .18, .09, .044), (.44, .54, .18, .15, .070), (.30, .53, .18, .08, .040), (.06, 1.04, .14, .17, .080), (.22, 1.03, .15, .10, .050), (-.10, 1.03, .13, .08, .040), (-.40, .94, .12, .10, .048), (.14, 1.42, .10, .12, .058), (.24, 1.40, .10, .06, .034)]
    for x, y, z, h, r in grow: mushroom(p, x, y - .02, z, h, r, (rng.uniform(-.18, .18), rng.uniform(.02, .16)), sides=8 if r > .075 else 6)
    lights = [((x, y + h * .9, z + .05), COLD, .75, .16 + r * 4) for x, y, z, h, r in grow if r > .055]
    p.mat = 'walnut'; key(p, .40, .245, .50, 70, 1.1, GOLD)
    return p.done(.35, .28, lights, dirt=.4)


def bucket_winch():
    """A hand winch over nothing in particular. The rope runs up, over the drum, and down into the bucket."""
    p = Mine('bucket_winch', 57, True); y, z = 1.02, .46
    for s in (-1, 1):
        x = s * .60
        log(p, (x, 0, .12), (x - s * .02, 1.22, z + .03), .050, TIMBER, 7, 2, caps='b'); log(p, (x + s * .012, 0, .80), (x - s * .012, 1.22, z - .03), .050, OLD * 1.2, 7, 2, caps='b')
        p.block(.07, .09, .66, x, .30, z, OLD, ''); p.block(.11, .14, .16, x - s * .01, y, z, STEEL * 1.2, ''); bolt(p, (x, y + .045, z + .082), (0, 0, 0), .016, STEEL * 1.8)
    p.block(1.16, .07, .10, 0, .055, .80, OLD * 1.1, 'D'); p.block(1.16, .07, .10, 0, .055, .13, OLD * .9, 'BD')
    log(p, (-.54, y, z), (.54, y, z), .085, PALE, 9, 1, rough=.04)
    p.pipe([(-.70, y, z), (.72, y, z)], .020, STEEL * 1.4, 5)
    for x in (-.50, .50):  # cheeks of the drum
        with p.moved((x, y, z), SIDE): p.turn([(0, -.014, 1), (.150, -.014, 1.0), (.156, 0, 1.4), (.150, .014, 1.0), (0, .014, 1)], OLD * 1.25, 10)
    for k in range(9): x = -.22 + k * .052; p.pipe([(x + .026 * a / math.tau, y + .102 * math.cos(a), z + .102 * math.sin(a)) for a in (q / 8 * math.tau for q in range(9))], .025, ROPE * (.85 + .25 * (k % 2)), 3)
    p.pipe([(.72, y, z), (.735, y + .02, z + .01), (.74, y - .16, z + .24), (.745, y - .17, z + .25)], .017, STEEL * 1.5, 5); p.pipe([(.74, y - .165, z + .245), (.92, y - .165, z + .245)], .024, WOOD * 1.5, 6)   # the crank, with a banister's end for a grip
    with p.moved((.56, y, z), SIDE):  # ratchet
        n = 10; q = [((.115 if k % 2 else .090) * math.cos(-k / n * math.tau), (.115 if k % 2 else .090) * math.sin(-k / n * math.tau)) for k in range(n)][::-1]; p.sweep(q, [(0, 0), (0, .02, .8)], RUST, cap=1.2)
    x = .03; p.pipe([(x, y - .02, z + .125), (x, .72, z + .10), (x, .52, z + .09)], .016, ROPE, 5); hook(p, x - .02, .50, z + .09, .8)
    with p.stand(x, .12, z + .09, (3, 0, 4)):
        p.turn([(0, 0, .5), (.125, 0, .7), (.130, .02, 1.2), (.158, .24, 1.0), (.168, .25, 1.6), (.150, .245, 1.0), (.130, .10, .35), (0, .10, .25)], OLD * 1.3, 11)
        for h, r in ((.06, .139), (.19, .155)): p.turn([(r, h - .014, .9), (r + .006, h, 1.3), (r, h + .014, 1.5)], STEEL * 1.3, 11)
        p.pipe([(-.160, 0, .22), (-.14, 0, .30), (0, 0, .375), (.14, 0, .30), (.160, 0, .22)], .009, STEEL * 1.5, 4)
        p.mat = 'brass'
        for k in range(4):
            with p.moved((rng.uniform(-.02, .02), rng.uniform(-.02, .02), .125 + .012 * k), (rng.uniform(-8, 8), rng.uniform(-8, 8), rng.uniform(0, 360))): p.face([(a * .85, b * .85, 0) for a, b in KEY_], GOLD * rng.uniform(.9, 1.4), False)
        p.mat = 'walnut'
    stone(p, (-.36, .10, .62), (.13, .09, .11)); stone(p, (.34, .08, .28), (.11, .07, .10)); return p.done(.30, .28)


def root_curtain():
    """They found their way down through eleven floors. They were looking for water, or for company."""
    p = Mine('root_curtain', 58, True); n = 13
    for k in range(n):
        x = -1.05 + 2.1 * k / (n - 1) + rng.uniform(-.06, .06); end = 1.98 + .9 * abs(fuzz(k * .9, 2.0)) + .55 * abs(k / (n - 1) - .42) * 2; r = rng.uniform(.018, .050); z = rng.uniform(.10, .24); drift = rng.uniform(-.22, .22)
        pts = [(x, 4.79, z * .5)] + [(x + drift * t + .07 * math.sin(k * 2.3 + t * 6), 4.79 + (end - 4.79) * t, z + .05 * math.sin(k + t * 5)) for t in (.18, .42, .68, 1.0)]
        root(p, pts, r, ROOT_ * rng.uniform(.65, 1.15), 4 if r > .036 else 3, .16, 2 if k % 3 == 0 else 1)
    for a, b, h in (((-.9, 4.1), (.1, 3.7), .16), ((-.1, 3.5), (.85, 3.95), .22), ((-.55, 3.1), (.35, 2.95), .15)): root(p, [(a[0], a[1], h), ((a[0] + b[0]) / 2, min(a[1], b[1]) - .14, h + .10), (b[0], b[1], h)], .022, ROOT_ * .9, 4, .7)
    for x, y, z, a in ((-.72, 4.62, .10, .20), (-.1, 4.66, .11, .24), (.55, 4.63, .10, .22), (1.02, 4.68, .08, .15)): stone(p, (x, y, z), (a, .14, min(a, .10)), SOIL * 1.3, 8, False)
    # what they have wound themselves around on the way down
    with p.moved((.16, 2.62, .215), (0, 0, 12)): p.pipe([(-.02, .30, 0), (0, .12, .02)], .006, ROOT_, 3); key(p, 0, 0, 0, 0, 1.25, GOLD * 1.3, (0, 0), CREAM)
    leg(p, (-.52, 2.50, .20), (-.40, 3.28, .19), 1.4)
    return p.done(.30, .30)


# ---------------------------------------------------------------- export and checks
SPEC = {  # what was agreed: x0, x1, y0, y1, z0, z1, most triangles
    'panel': (-1.5, 1.5, 0, 4.8, 0, .35, 700), 'panel_worn': (-1.5, 1.5, 0, 4.8, 0, .35, 700), 'post': (-.28, .28, 0, 4.8, 0, .45, 700), 'cornice': (-1.625, 1.625, 3.4, 4.8, 0, .5, 700), 'beam': (-5.25, 5.25, 3.7, 4.8, -.25, .25, 700), 'ceiling': (-5.25, 5.25, 3.9, 4.8, -1.8, 1.8, 700),
    'divider': (-5.25, 5.25, 0, 4.8, -.35, .35, 3000), 'divider_b': (-5.25, 5.25, 0, 4.8, -.35, .35, 3000), 'screen': (0, 3.3, 0, 4.8, -.25, .25, 3000), 'column': (-.48, .48, 0, 4.8, -.48, .48, 3000), 'track': (-1.4, 1.4, 0, .03, -1.625, 1.625, 1800), 'lamp_hang': (-.4, .4, 3.3, 4.8, -.4, .4, 1800), 'lamp_wall': (-.25, .25, -.25, .25, 0, .3, 1800),
    'door_a': (-.75, .75, 0, 2.9, 0, .2, 1800), 'door_b': (-.75, .75, 0, 2.9, 0, .2, 1800), 'door_open': (-.75, .75, 0, 2.9, 0, .2, 1800), 'opening': (-.8, .8, .6, 3.2, 0, .2, 1800), 'centre': (-.95, .95, 0, 1.0, -1.6, 1.6, 3000), 'hearth': (-1.5, 1.5, 0, 4.8, 0, .8, 3000), 'debris': (-.62, .62, 0, .05, -.62, .62, 1800),
    'ore_cart': (-1.3, 1.3, 0, 4.8, 0, .9, 1800), 'prop_stack': (-1.3, 1.3, 0, 4.8, 0, .9, 1800), 'tool_rack': (-1.3, 1.3, 0, 4.8, 0, .5, 1800), 'powder_box': (-1.3, 1.3, 0, 4.8, 0, .9, 1800), 'rock_heap': (-1.3, 1.3, 0, 4.8, 0, .9, 1800), 'mushrooms': (-1.3, 1.3, 0, 4.8, 0, .6, 1800), 'bucket_winch': (-1.3, 1.3, 0, 4.8, 0, .9, 1800), 'root_curtain': (-1.3, 1.3, 1.9, 4.8, 0, .9, 1800)}
NAMES = list(SPEC)
MAKERS = [panel, panel_worn, post, cornice, beam, ceiling, divider, divider_b, screen, column, track, lamp_hang, lamp_wall, door_a, door_b, door_open, opening, centre, hearth, debris, ore_cart, prop_stack, tool_rack, powder_box, rock_heap, mushrooms, bucket_winch, root_curtain]
STANDS = ('divider', 'divider_b', 'screen', 'column', 'centre', 'hearth', 'ore_cart', 'prop_stack', 'tool_rack', 'powder_box', 'rock_heap', 'mushrooms', 'bucket_winch', 'post', 'door_a', 'door_b', 'door_open')


def snap(obj):
    """Keeps a part inside its agreed box; tells when more than a hair had to be pushed in."""
    x0, x1, y0, y1, z0, z1, _ = SPEC[obj.name]; far, where = 0, None
    for v in obj.data.vertices:
        x, y, z = v.co.x, v.co.z, -v.co.y; deep = z1
        if obj.name.startswith('panel') and y <= 2.78: deep = .118
        if obj.name == 'post' and y <= 2.0: deep = .30
        a, b, c = min(x1, max(x0, x)), min(y1, max(y0, y)), min(deep, max(z0, z)); off = max(abs(a - x), abs(b - y), abs(c - z))
        if off > far: far, where = off, (round(x, 2), round(y, 2), round(z, 2))
        v.co = (a, -c, b)
    obj.data.update()
    if far > .004: print(f'CHECK {obj.name}: pushed in by {far:.3f} m at {where}')


def inspect():
    """Reads the file back: names, boxes, triangles, joints, free openings, footprints."""
    raw, head, data = hall.read(GLB); bad, count = [], {}; tops = [head['nodes'][i]['name'] for i in head['scenes'][0]['nodes']]
    if sorted(tops) != sorted(NAMES) or len(head['nodes']) != len(NAMES): bad.append(f'names {set(tops) ^ set(NAMES)}')
    print(f"CHECK file {len(raw) / 1e6:.3f} MB, {len(tops)} nodes, materials {[m['name'] for m in head['materials']]}, textures {len(head.get('textures', []))}, animations {len(head.get('animations', []))}")
    if len(raw) > 1.1e6: bad.append(f'file {len(raw) / 1e6:.3f} MB')
    if len(head['materials']) > 4: bad.append('too many materials')
    for node in head['nodes']:
        name = node['name']; x0, x1, y0, y1, z0, z1, most = SPEC[name]; prims = head['meshes'][node['mesh']]['primitives']; mats = [head['materials'][q['material']]['name'] for q in prims]
        if any(k in node for k in ('rotation', 'scale', 'translation', 'matrix', 'children')): bad.append('transform on ' + name)
        tri = np.concatenate([data(q['attributes']['POSITION'])[data(q['indices']).ravel().astype(int)].reshape(-1, 3, 3).astype(float) for q in prims]); nor = np.concatenate([data(q['attributes']['NORMAL'])[data(q['indices']).ravel().astype(int)].reshape(-1, 3, 3).astype(float) for q in prims])
        lo, hi, n = tri.min((0, 1)), tri.max((0, 1)), len(tri); count[name] = (n, len(mats), mats)
        if any(lo[k] < (x0, y0, z0)[k] - 1e-4 or hi[k] > (x1, y1, z1)[k] + 1e-4 for k in range(3)): bad.append(name + ' leaves its box')
        if n > most: bad.append(f'{name} has {n} triangles')
        if not all('COLOR_0' in q['attributes'] for q in prims): bad.append(name + ' without colours')
        cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); flip = int((((cross * nor.mean(1)).sum(1) < -.3 * np.linalg.norm(cross, axis=1) * np.linalg.norm(nor.mean(1), axis=1)) & (np.linalg.norm(cross, axis=1) > 2e-6)).sum())
        if flip: w_ = (cross * nor.mean(1)).sum(1) < -.3 * np.linalg.norm(cross, axis=1) * np.linalg.norm(nor.mean(1), axis=1); bad.append(f'{name}: {flip} faces against their normals {np.round(tri[w_].mean(1)[:4], 2).tolist()} {np.round(np.linalg.norm(cross[w_], axis=1)[:4] * 5e3, 2).tolist()} cm2')
        print('  %-12s x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f  %4d tris %4d corners  %s' % (name, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], n, sum(head['accessors'][q['attributes']['POSITION']]['count'] for q in prims), '+'.join(mats)))
        pts = np.concatenate([tri[:, 0] * a + tri[:, 1] * b + tri[:, 2] * (1 - a - b) for a in np.linspace(0, 1, 9) for b in np.linspace(0, 1 - a, 9)]); box = lambda q: [round(float(v), 2) for v in (q[:, 0].min(), q[:, 0].max(), q[:, 2].min(), q[:, 2].max())]
        if name in STANDS:
            body = pts[(pts[:, 1] > .2) & (pts[:, 1] < 1.9)]; print('     FOOT x, z', box(pts[pts[:, 1] < 1.9]), 'solid between 0.2 and 1.9', box(body))
            if name.startswith('divider'): print('     left', box(body[body[:, 0] < 0]), 'right', box(body[body[:, 0] > 0]))
        for part, line, most_ in (('panel', 2.6, .12), ('post', 2.0, .30)):  # what stands in front of the wall needs the room
            if not name.startswith(part): continue
            far = max(float((a[2] + (b[2] - a[2]) * (line - a[1]) / (b[1] - a[1]))) for t in tri for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])) if (a[1] - line) * (b[1] - line) < 0)
            far = max(far, float(tri.reshape(-1, 3)[tri.reshape(-1, 3)[:, 1] <= line][:, 2].max())); print(f'     deepest below {line} m: {far:.3f}')
            if far > most_ + 5e-4: bad.append(f'{name} is {far:.3f} deep below {line} m')
        if name in ('divider', 'divider_b'):
            half = 2.3 if name == 'divider' else 1.7; way = pts[pts[:, 1] < 3.6]; free = float(np.abs(way[:, 0]).min()); over = float(pts[np.abs(pts[:, 0]) < half - .02][:, 1].min()); print(f'     opening: free to |x| = {free:.3f} below 3.6 m, lowest thing over it {over:.3f}')
            if free < half - .002 or over < 3.55: bad.append(f'{name}: opening {free:.3f} x {over:.3f}')
        if name in ('cornice', 'track'):
            axis, at = (0, 1.625) if name == 'cornice' else (2, 1.625); pos, col = [np.concatenate([data(q['attributes'][k]).astype(float)[:, :3] for q in prims]) for k in ('POSITION', 'COLOR_0')]; col /= 65535 if col.max() > 300 else 255 if col.max() > 1 else 1
            ends = [np.hstack([np.delete(pos, axis, 1)[k], col[k]]) for k in (np.abs(pos[:, axis] - s * at) < 1e-4 for s in (-1, 1))]
            place_ = max(min(np.linalg.norm(a[:2] - b[:2]) for b in v) for u, v in (ends, ends[::-1]) for a in u); shade = max(min(np.abs(a[2:] - b[2:]).max() + 100 * np.linalg.norm(a[:2] - b[:2]) for b in v) for u, v in (ends, ends[::-1]) for a in u)
            print(f'     joint: {[len(e) for e in ends]} points, ends match within {place_ * 1000:.2f} mm, colour within {shade:.3f}')
            if place_ > .002 or shade > .05: bad.append(f'{name} has a seam: {place_ * 1000:.1f} mm, colour {shade:.3f}')
        if name == 'ceiling':
            q = pts[np.abs(np.abs(pts[:, 2]) - 1.8) < .02]; print(f'     edges toward the beams between y {q[:, 1].min():.3f} and {q[:, 1].max():.3f}')
        if name == 'beam': q = pts[np.abs(pts[:, 0]) < 2]; print(f'     lowest over the middle {q[:, 1].min():.3f}')
    print('CHECK triangles in the file', sum(c[0] for c in count.values()), 'vertices', sum(head['accessors'][q['attributes']['POSITION']]['count'] for m in head['meshes'] for q in m['primitives'])); print('CHECK problems:', bad or 'none'); return count


# ---------------------------------------------------------------- two halls, laid out by the same rules as in src/world/hallway.js
FLAT = ('panel', 'panel_worn', 'post', 'cornice', 'beam', 'ceiling', 'track')
def hallplan(W, L, left, right, crossings=(), columns=(), extra=(), worn_=()):
    out, n = [], round(L / 3.25); pitch = L / n; lines, mids = [-pitch * (i + 1) for i in range(n - 1)], [-pitch * (i + .5) for i in range(n)]
    for side, turn, extras in ((-1, 90, left), (1, -90, right)):
        x = side * W / 2
        for k, z in enumerate(mids):
            out += [('panel_worn' if (side, k) in worn_ else 'panel', x, z, turn, (pitch - .24) / 3, 1, 0), ('cornice', x, z, turn, (pitch + .02) / 3.25, 1, 0)]
            for name in extras.get(k, ()): out.append((name, x - side * (.10 if name in STANDS and not name.startswith('door') else .07 if name.startswith('door') else .08), z, turn, 1, 1, 0))
        for i, z in enumerate(lines):
            out.append(('post', x, z, turn, 1, 1, 0))
            if i % 2 == (side > 0): out.append(('lamp_wall', x - side * .285, z, turn, 1, 1, 2.75))
    for z in lines: out.append(('beam', 0, z, 0, W / 10.5, 1, 0))
    for z in mids: out += [('ceiling', 0, z, 0, W / 10.5, (pitch - .36) / 3.2, 0), ('track', 0, z, 0, 1, pitch / 3.25, 0)]
    for z, turn in ((-L, 0), (0, 180)):
        for s in (-1, 1): out.append(('panel', s * (W / 4 + .76), z, turn, (W / 2 - 1.52) / 3, 1, 0))
        m = round(W / 3.25)
        for k in range(m): out.append(('cornice', -W / 2 + W / m * (k + .5), z, turn, (W / m + .02) / 3.25, 1, 0))
    for name, i in crossings: out.append((name, 0, lines[i], 0, W / 10.5, 1, 0))
    for i in columns: out += [('column', s * 3.5, lines[i], 0, 1, 1, 0) for s in (-1, 1)]
    return out + list(extra)


HALLS = {
    'hall': (0, 10.5, 22.75, dict(left={0: ['mushrooms'], 1: ['ore_cart'], 2: ['door_a'], 3: ['tool_rack'], 4: ['root_curtain', 'powder_box'], 5: ['door_open'], 6: ['prop_stack']}, right={0: ['door_b'], 1: ['opening'], 2: ['bucket_winch'], 3: ['rock_heap'], 4: ['door_a'], 5: ['mushrooms'], 6: ['tool_rack']},
             worn_=((-1, 1), (1, 2), (-1, 4), (1, 5), (1, 0)), extra=[('lamp_hang', 0, -22.75 / 3, 0, 1, 1, 0), ('lamp_hang', 0, -22.75 * 2 / 3, 0, 1, 1, 0), ('debris', 2.6, -5.2, 30, 1, 1, 0), ('debris', -2.9, -12.4, 200, 1, 1, 0)])),
    'wide': (40, 13.0, 22.75, dict(left={0: ['prop_stack'], 1: ['root_curtain', 'powder_box'], 3: ['hearth'], 5: ['ore_cart'], 6: ['mushrooms']}, right={0: ['mushrooms'], 1: ['tool_rack'], 3: ['opening'], 4: ['bucket_winch'], 5: ['door_open'], 6: ['door_b']},
             worn_=((-1, 0), (1, 1), (1, 4), (-1, 5)), crossings=(('divider', 1), ('divider_b', 5)), columns=(3,), extra=[('centre', 0, -9.75, 0, 1, 1, 0), ('screen', 6.5, -13.0 + .0, 180, 1, 1, 0), ('lamp_hang', 0, -4.6, 0, 1, 1, 0), ('lamp_hang', 0, -11.4, 0, 1, 1, 0), ('lamp_hang', 0, -20.4, 0, 1, 1, 0), ('debris', 2.4, -8.4, 80, 1, 1, 0)]))}


def scenes(count):
    scene = bpy.context.scene
    for mat in list(bpy.data.materials):
        if not mat.node_tree or 'Principled BSDF' not in mat.node_tree.nodes: continue
        nodes, links = mat.node_tree.nodes, mat.node_tree.links; shader = nodes['Principled BSDF']
        if mat.name.startswith('glow'): shader.inputs['Emission Strength'].default_value = 5 if mat.name == 'glow-lamp' else 1.7; continue
        col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'; links.new(col.outputs['Color'], shader.inputs['Base Color'])
    wall, ground, top = plain('rock', '#3d3229', .9), plain('earth', '#3a2f26', .95), plain('dark', '#1c1a19', .95); groups = {}
    for key_, (ox, W, L, how) in HALLS.items():
        g = groups[key_] = group(key_); before = set(g.objects); shell_of_room(g, W, L, wall, ground, top)
        for o in set(g.objects) - before: o.location.x = ox
        used = hallplan(W, L, **how)
        for name, x, z, turn, sx, sz, y in used: put(name, ox + x, z, turn, sx, y, g).scale.y = sz
        kinds = {n for n, *_ in used}; print(f'CHECK {key_}: {W} x {L} m, {len(used)} placements, {sum(count[n][0] for n, *_ in used if n in FLAT)} triangles of walls, ceiling and rails, {sum(count[n][0] for n, *_ in used)} in all, {sum(count[k][1] for k in kinds)} draw calls with every part instanced')
        for name, x, z, turn, sx, sz, y in used:
            a = math.radians(turn); u, v = math.sin(a), math.cos(a)
            if name == 'lamp_wall': light(g, ox + x + u * .32, 2.66, z + v * .32, 70, '#ff9a45', .08)
            if name == 'lamp_hang': light(g, ox + x, 3.30, z, 330, '#ff9a45', .14)
            if name == 'mushrooms': light(g, ox + x + u * .75, .75, z + v * .75, 26, '#6fc8ff', .3, False)
            if name == 'hearth': light(g, ox + x + u * 1.05, 1.5, z + v * 1.05, 60, '#6fc8ff', .4, False)
        for z in (-1.6, -L / 2, -L + 1.6): light(g, ox, 2.9, z, 40, '#ffab66', .4, False)
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'src', 'assets', 'rooms', 'furniture-wood.glb')); fresh = [o for o in bpy.data.objects if o not in before]; keep = []
    for o in fresh:
        top_ = o
        while top_.parent: top_ = top_.parent
        if o.type == 'MESH' and top_.name.split('.')[0] in ('doorframe', 'doorleaf'):
            for m in o.data.materials:
                if not any(n.type in ('VERTEX_COLOR', 'ATTRIBUTE') for n in m.node_tree.nodes): a = m.node_tree.nodes.new('ShaderNodeVertexColor'); a.layer_name = o.data.color_attributes[0].name; m.node_tree.links.new(a.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
            keep.append((o.data, o.matrix_world.copy()))
    for o in fresh: bpy.data.objects.remove(o)
    for key_, (ox, W, L, _) in HALLS.items():
        for z, turn in ((-L + .14, 0), (-.14, 180)):
            for d, m in keep: o = bpy.data.objects.new('game_door', d); o.matrix_world = Matrix.Translation((ox, -z, 0)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ m; groups[key_].objects.link(o)
    show, studio = groups.setdefault('pieces', group('pieces')), groups.setdefault('studio', group('studio lamps'))
    rows = [([('ore_cart', 2.4), ('prop_stack', 2.7), ('tool_rack', 2.4), ('powder_box', 2.2), ('rock_heap', 2.7), ('mushrooms', 2.2), ('bucket_winch', 2.1), ('centre', 2.4)], 0), ([('door_a', 1.8), ('door_b', 1.8), ('door_open', 1.8), ('opening', 1.8), ('panel', 3.3), ('panel_worn', 3.3), ('post', .9), ('root_curtain', 2.8)], 4.2), ([('hearth', 3.4), ('column', 1.4), ('screen', 3.8), ('lamp_hang', 1.1), ('lamp_wall', .8), ('cornice', 3.6)], 9.6), ([('divider', 11.2)], 15), ([('divider_b', 11.2)], 20.2), ([('beam', 11)], 21.6), ([('ceiling', 11)], 22.6)]
    for row, y in rows:
        x = 90 - sum(w for _, w in row) / 2
        for name, w in row:
            o = put(name, x + (w / 2 if name != 'screen' else .1), 0, 0, 1, y + {'lamp_hang': -1.6, 'lamp_wall': 2.2, 'cornice': -2.4}.get(name, 0), show); x += w
            if name == 'centre': o.rotation_euler = (0, 0, math.radians(58))
    for z in (0, -3.25): put('track', 90, z + 8, 0, 1, -40, show)
    put('debris', 92.6, 7, 0, 1, -40, show)
    for x, y, z, watts in ((82, 5, 9, 1100), (90, 8, 10, 1100), (98, 5, 9, 1100), (90, 14, 10, 1300), (84, 20, 11, 1300), (96, 20, 11, 1300), (90, 1, 9, 500), (92, -35, 10, 900)): light(studio, x, y, z, watts, '#ffe2c0', .4, False)
    for name in NAMES: bpy.data.objects.remove(bpy.data.objects[name])
    world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
    world.node_tree.nodes['Background'].inputs[0].default_value = (.20, .23, .32, 1); world.node_tree.nodes['Background'].inputs[1].default_value = .42
    cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
    scene.render.engine = 'BLENDER_EEVEE'; scene.eevee.taa_render_samples = 8; scene.view_settings.view_transform = 'AgX'; scene.render.image_settings.file_format = 'PNG'
    return scene, cam, groups


SHOTS_ = {
    'entrance': (('hall',), (.3, 1.7, -.9), (0, 1.95, -12), 68, 1280, 720), 'left': (('hall',), (1.7, 1.7, -7.4), (-5.2, 1.7, -10.6), 68, 1280, 720), 'right': (('hall',), (-1.9, 1.7, -7.2), (5.2, 1.6, -5.4), 68, 1280, 720), 'up': (('hall',), (-.8, 1.7, -8.2), (1.6, 4.1, -13.0), 64, 1280, 720), 'back': (('hall',), (-.5, 1.7, -21.4), (.3, 1.9, -9), 68, 1280, 720),
    'dividers': (('wide',), (40.4, 1.7, -.9), (40, 2.0, -12), 68, 1280, 720), 'middle': (('wide',), (42.4, 1.7, -7.3), (38.8, 1.35, -12.6), 70, 1280, 720), 'hearth': (('wide',), (37.4, 1.7, -10.2), (33.6, 1.95, -11.5), 74, 1280, 720), 'columns': (('wide',), (39.0, 1.7, -11.0), (41.6, 2.0, -19), 70, 1280, 720),
    'cart': (('hall',), (-2.6, 1.7, -3.2), (-5.0, .8, -4.9), 60, 1000, 720), 'winch': (('hall',), (2.2, 1.7, -9.6), (5.0, 1.2, -7.9), 62, 1000, 720), 'glow': (('hall',), (-2.7, 1.6, -3.0), (-5.0, .8, -1.5), 56, 1000, 720), 'screen': (('wide',), (43.2, 1.7, -16.4), (44.6, 1.9, -12.0), 74, 1000, 760), 'things': (('pieces', 'studio'), (90, 1.6, 19), (90, 1.25, 0), 9.6, 2600, 460), 'walls': (('pieces', 'studio'), (90, 6.4, 20), (90, 6.6, 0), 14.4, 2600, 760), 'large': (('pieces', 'studio'), (90, 12.6, 22), (90, 12.0, 0), 14.0, 2200, 860), 'dividing': (('pieces', 'studio'), (90, 19, 30), (90, 20.2, 0), 21.0, 1500, 1300), 'floor': (('pieces', 'studio'), (91.0, -35, 13.5), (91.0, -40, 6.4), 36, 1200, 760)}


def pictures(scene, cam, groups):
    def aim_at(at, aim): cam.location = (at[0], -at[2], at[1]); cam.rotation_euler = (Vector((aim[0], -aim[2], aim[1])) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.sensor_fit = 'VERTICAL'
    for name in os.environ.get('SHOTS', ','.join(SHOTS_)).split(','):
        if name not in SHOTS_: continue
        rooms, at, aim, angle, wide, high = SHOTS_[name]
        for key_, g in groups.items(): g.hide_render = key_ not in rooms
        aim_at(at, aim); cam.data.angle = math.radians(angle); scene.render.resolution_x, scene.render.resolution_y = wide, high
        scene.render.filepath = os.path.join(ROOT, 'pictures', f'mine-{name}.png'); bpy.ops.render.render(write_still=True)
    for g in groups.values(): g.hide_render = False
    aim_at(*SHOTS_['entrance'][1:3]); cam.data.angle = math.radians(68)


def main():
    start(7); white = '#ffffff'
    library.MATS = {'walnut': material('walnut', white, .78), 'brass': material('brass', white, .36, .45), 'glow-lamp': material('glow-lamp', '#ffb060', .5, emit='#ff9a45'), 'glow-mushroom': material('glow-mushroom', '#6fc8ff', .5, emit='#6fc8ff')}
    for make in MAKERS: snap(make())
    bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False,
                              export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    count = inspect()
    if os.environ.get('SHOTS') == 'none': return
    got = scenes(count); os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True); bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'mine-kit.blend'), compress=True); pictures(*got)


if __name__ == '__main__':
    main()
