"""Girandole: Rosace's cruel sibling, a verdigris lacquer mask wearing a wall candelabra. Original design for this game."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rosace import *


def spike(mat, base, aim, length, thick, bow=0.0):
    """A candle pricket: collar, long thin shaft, needle tip."""
    base, aim = Vector(base), Vector(aim).normalized()
    side = aim.cross(Vector((0, -1, 0))).normalized()
    path = [base + aim * length * t + side * bow * math.sin(t * 2.6) for t in (-0.02, 0.05, 0.10, 0.45, 0.8, 1.0)]
    sizes = [1.5, 1.7, 1.0, 0.82, 0.45, 0.04]
    return tube('spike', mat, path, lambda t: thick * sizes[round(t * 5)], 6, cap=False)


def teardrop(mat, loc, height, lean):
    """A gas flame, pulled back by the rush of air."""
    path = [Vector(loc) + Vector((lean * t * t, 0.35 * height * t * t, height * t)) for t in (0, 0.15, 0.36, 0.62, 0.84, 1)]
    sizes = [0.35, 0.85, 1.0, 0.62, 0.26, 0.02]
    return tube('flame', mat, path, lambda t: height * 0.21 * sizes[round(t * 5)], 7)


def build():
    start(23)
    lacquer = material('lacquer', '#f3ece0', 0.5)
    brass = material('brass', '#e6b75e', 0.4, 0.7)
    void = material('void', '#050405', 1.0)
    gas = material('glow-gas', '#14e862', 0.5, emit='#14e862')
    blood, worn, gesso, soot, wax = (rgb(c) / rgb('#f3ece0') for c in ('#174a3a', '#4f9474', '#ead9bd', '#1f1013', '#e9dcc0'))

    fault = jag([(0.10, 1.25), (0.03, 0.80), (0.07, 0.42), (-0.03, 0.05), (0.03, -0.30), (-0.04, -0.75), (0.03, -1.10), (-0.02, -1.5)], 0.05)
    fz, fx = np.array([p[1] for p in reversed(fault)]), np.array([p[0] for p in reversed(fault)])
    middle = lambda z: np.interp(z, fz, fx)
    twigs = [jag(p, 0.03) for p in ([(0.10, 0.62), (0.24, 0.72), (0.34, 0.92)], [(-0.09, 0.0), (-0.22, -0.06), (-0.38, 0.03)])]

    def slip(x, z):
        """The left half has dropped and twisted out of line with the right."""
        off = np.where(x < middle(z), 1.0, 0.0)
        return x - 0.0 * off, z + 0.085 * off

    def rho(x, z):
        x, z = slip(x, z)
        wide = 0.66 - 0.07 * ramp(0.4, 1.1, z) - 0.05 * bump(z + 0.25, 0.22)
        return ((np.abs(x) / wide) ** 2.0 + (np.abs(z) / np.where(z > 0, 1.12, 1.42)) ** 2.2) ** 0.5

    def arch(x):
        return -0.44 - 1.15 * x ** 2 + 0.04 * x

    def mouth(x, z):
        x, z = slip(x, z)
        return (np.sqrt((x / 0.50) ** 2 + ((z - arch(x)) / (0.27 - 0.05 * x)) ** 2) - 1) * 0.21 + 0.010 * lumps(x, z, 11, 3)

    def left(x, z):
        x, z = slip(x, z)
        return ellipse(x, z, -0.285, 0.34, 0.235, 0.098, -27) + 0.05 * (x + 0.285) ** 2 / 0.05 * 0.2

    def right(x, z):
        x, z = slip(x, z)
        return ellipse(x, z, 0.29, 0.33, 0.20, 0.066, 33) + 0.05 * (x - 0.29) ** 2 / 0.05 * 0.2

    def height(x, z, grooves=True):
        r = rho(x, z)
        u, w = slip(x, z)
        m, a, b = mouth(x, z), left(x, z), right(x, z)
        face = 0.06 + 0.47 * np.sqrt(np.clip(1 - r ** 2, 0, 1)) ** 1.15
        # Furious brows crashing into a blade of a nose; high cheekbones over starved cheeks.
        brow_l, brow_r = 0.34 - 0.55 * (u + 0.285) + 0.135, 0.33 + 0.66 * (u - 0.29) + 0.115
        face = face + 0.15 * bump(w - brow_l, 0.055) * ramp(0.02, -0.08, u) * ramp(-0.62, -0.42, u)
        face = face + 0.15 * bump(w - brow_r, 0.055) * ramp(-0.02, 0.08, u) * ramp(0.62, 0.42, u)
        face = face + 0.21 * bump(u, 0.038 + 0.055 * ramp(0.3, -0.05, w)) * ramp(0.60, -0.02, w) * ramp(-0.13, -0.04, w)
        face = face + 0.12 * bump(np.hypot(u + 0.43, (w - 0.08 + 0.35 * (u + 0.43)) * 2.0), 0.15) + 0.12 * bump(np.hypot(u - 0.43, (w - 0.08 - 0.35 * (u - 0.43)) * 2.0), 0.15)
        face = face - 0.10 * bump(np.hypot(np.abs(u) - 0.44, (w + 0.24) * 0.8), 0.12)
        face = face + 0.065 * bump(m - 0.028, 0.032) - 0.045 * bump(m - 0.10, 0.032) + 0.030 * bump(m - 0.165, 0.032)
        for k in range(3):
            line = 0.66 + 0.10 * k + (0.55 - 0.1 * k) * np.abs(u) ** 1.4
            face = face - 0.028 * bump(w - line, 0.018) * ramp(0.42, 0.25, np.abs(u))
        face = face + 0.07 * bump(np.hypot(u, w + 1.08), 0.14)
        out = face - 0.10 * ramp(0.90, 1.02, r) + 0.045 * np.where(x < middle(z), 1.0, -0.4)
        if grooves:
            gap = np.abs(x - middle(z))
            out = out - 0.16 * np.clip(1.25 - gap / (0.026 + 0.022 * bump(z - 0.7, 0.3)), 0, 1) ** 0.5
            for path in twigs:
                d, t = path_distance(x, z, path)
                out = out - 0.06 * np.clip(1 - d / (0.028 * (1.1 - 0.7 * t)), 0, 1) ** 0.6
        return out

    def cavities(x, y, z):
        deep = np.maximum(0, y + 0.42)
        throat = smax(mouth(x, z) + 0.10 * deep, y - 0.10, 0.10)
        eyes = np.minimum(left(x, z), right(x, z)) + 0.12 * deep
        return np.minimum(throat, smax(eyes, y + 0.05, 0.05))

    def split(x, z):
        u, w = slip(x, z)
        return w - (arch(np.clip(u, -0.44, 0.44)) + 0.32 * ramp(0.42, 0.62, np.abs(u)) + 0.025 * lumps(x, z, 11, 12))

    def body(x, y, z):
        d = smax((-y - height(x, z)) * 0.62, (rho(x, z) - 1 + 0.014 * lumps(x, z, 12, 9)) * 0.62 + 0.45 * np.maximum(0, y + 0.05), 0.02)
        return smax(d, y - 0.12 - 0.04 * lumps(x, z, 5, 10), 0.03)

    def bowl(x, y, z):
        return (np.sqrt((x / 0.50) ** 2 + (y / 0.30) ** 2 + ((z + 0.52) / 0.52) ** 2) - 1) * 0.3 + 0.04 * lumps(x + y, z, 6, 40)

    def skull_field(x, y, z):
        top = np.maximum(body(x, y, z), -split(x, z) * 0.8)
        return np.maximum(np.minimum(top, np.maximum(bowl(x, y, z), -y + 0.02)), -cavities(x, y, z))

    def jaw_field(x, y, z):
        d = np.maximum(body(x, y, z), split(x, z) * 0.8 + 0.014)
        return np.maximum(np.maximum(d, -cavities(x, y, z)), -bowl(x, y, z) + 0.02)

    def dark(x, y, z):
        lip = np.minimum(np.minimum(mouth(x, z), left(x, z)), right(x, z))
        return ((cavities(x, y, z) < 0.012) & (y > -height(x, z, False) + 0.04) & (lip < 0.03)) | ((split(x, z) < 0.02) & (y > -0.14) & (y < 0.08) & (bowl(x, y, z) > -0.03) & (np.abs(x) < 0.46))

    low, high = (-0.80, -0.86, -1.56), (0.80, 0.40, 1.26)
    def dark_jaw(x, y, z):
        return dark(x, y, z) | (bowl(x, y, z) < 0.06) | ((mouth(x, z) < 0.05) & (y > -height(x, z, False) + 0.10))

    skull, socket = sculpt('skull_skin', lacquer, void, skull_field, dark, low, high, 5000, 600)
    jaw, gum = sculpt('jaw_skin', lacquer, void, jaw_field, dark_jaw, low, (0.80, 0.40, -0.1), 1900, 240)

    def skin(points, normals):
        x, y, z = points.T
        near = np.minimum(np.minimum(mouth(x, z), left(x, z)), right(x, z))
        proud = height(x, z, False)
        colour = mix(np.broadcast_to(blood, points.shape), worn, 0.55 * ramp(0.42, 0.62, proud))
        # Lacquer flaked to the pale gesso along lips, brow bones and cheeks.
        flake = lumps(x, z, 7, 21) * 0.5 + lumps(x, z, 15, 22) * 0.35
        colour = mix(colour, gesso, 0.95 * ramp(-0.10, 0.10, flake + 1.1 * bump(near - 0.035, 0.05) + 0.8 * ramp(0.58, 0.72, proud) - 0.62))
        colour = mix(colour, soot, 0.75 * ramp(0.02, 0.13, y))
        gap = np.minimum(np.abs(x - middle(z)), np.minimum(*(path_distance(x, z, p)[0] for p in twigs)))
        return mix(colour, soot, 0.75 * np.exp(-gap / 0.028))

    for part in (skull, jaw):
        tint(part, skin)

    # Candle-spike teeth: long, thin, crossing, a few bent.
    def teeth(places, way, group):
        for x, length, thick in places:
            z = arch(x)
            while float(mouth(np.array(x), np.array(z))) < 0.012 and abs(z) < 2:
                z -= way * 0.005
            y = -float(height(np.array(x), np.array(z), False)) + (0.05 if way < 0 else 0.085)
            tooth = spike(brass, (x, y, z), (random.uniform(-0.10, 0.10) - 0.25 * x, random.uniform(-0.14, -0.02), way), length, thick, random.uniform(-0.025, 0.025))
            root = z
            tint(tooth, lambda p, n: np.broadcast_to(np.array([1.0, 1.0, 1.0]), p.shape) * (0.45 + 0.55 * ramp(0.0, 0.10, np.abs(p[:, 2] - root)))[:, None])
            group.append(tooth)

    upper, lower = [], []
    teeth([(-0.42, .20, .018), (-0.33, .36, .023), (-0.235, .27, .020), (-0.135, .58, .029), (-0.045, .34, .021), (0.055, .47, .026), (0.145, .28, .020), (0.235, .52, .027), (0.33, .27, .021), (0.415, .21, .017)], -1, upper)
    teeth([(-0.375, .24, .019), (-0.285, .40, .024), (-0.185, .24, .019), (-0.085, .37, .023), (0.01, .22, .018), (0.10, .42, .025), (0.19, .25, .019), (0.285, .36, .023), (0.375, .22, .018)], 1, lower)

    # The crown: bent candelabra arms, heavy at the root, scrolling out like antlers.
    crown, fire = [], []

    def arm(points, thick, sides=7, steps=6, tip=0.42):
        crown.append(tube('arm', brass, curve(points, steps), lambda t: thick * (1 - (1 - tip) * t) * (1 + 0.35 * math.exp(-((t - 0.04) / 0.05) ** 2)), sides))

    def candle(at, stub, flame_height, tilt=0.0, lit=True):
        x, y, z = at
        crown.append(lathe('pan', brass, [(0.012, -0.05), (0.035, -0.02), (0.095, 0.012), (0.100, 0.026), (0.040, 0.016), (0.034, 0.05), (0.001, 0.05)], 10, at, (0, tilt, 0)))
        way = Vector((math.sin(math.radians(tilt)), 0, math.cos(math.radians(tilt))))
        wick = Vector(at) + way * (0.04 + stub)
        c = cone('wax', lacquer, 0.034, 0.026, stub, Vector(at) + way * (0.04 + stub / 2), (0, tilt, 0), 7)
        crown.append(tint(c, lambda p, n: np.broadcast_to(wax, p.shape)))
        if lit:
            fire.append(teardrop(gas, wick + way * 0.004, flame_height, random.uniform(-0.05, 0.05)))

    arm([(0.20, -0.06, 0.92), (0.48, -0.10, 1.06), (0.86, 0.02, 0.92), (1.20, 0.08, 1.02), (1.40, 0.10, 1.32)], 0.052)
    arm([(0.72, -0.03, 0.965), (0.80, -0.02, 1.16), (0.95, 0.02, 1.34), (0.93, 0.05, 1.50)], 0.034)
    arm([(0.36, -0.10, 1.03), (0.42, -0.04, 1.24), (0.52, 0.02, 1.42)], 0.030)
    arm([(1.13, 0.07, 0.98), (1.34, 0.06, 0.84), (1.52, 0.10, 0.92), (1.50, 0.12, 1.04), (1.42, 0.12, 1.00)], 0.026, 6)
    arm([(-0.18, -0.06, 0.90), (-0.44, -0.12, 1.10), (-0.80, -0.04, 1.12), (-1.06, 0.06, 0.86), (-1.36, 0.10, 0.80), (-1.50, 0.12, 1.02)], 0.052)
    arm([(-0.62, -0.08, 1.14), (-0.66, -0.04, 1.34), (-0.82, 0.02, 1.52)], 0.034)
    arm([(-1.12, 0.07, 0.83), (-1.10, 0.09, 0.64), (-1.24, 0.12, 0.50), (-1.36, 0.12, 0.58), (-1.28, 0.12, 0.66)], 0.026, 6)
    arm([(-0.96, 0.02, 0.98), (-1.08, 0.04, 1.16), (-1.12, 0.06, 1.30)], 0.028)
    candle((1.40, 0.10, 1.34), 0.10, 0.17, 4)
    candle((0.93, 0.05, 1.51), 0.15, 0.20, -5)
    candle((0.52, 0.02, 1.43), 0.06, 0.15, 12)
    candle((-1.50, 0.12, 1.04), 0.13, 0.18, -8)
    candle((-0.82, 0.02, 1.53), 0.09, 0.21, -14)
    candle((-1.12, 0.06, 1.31), 0.05, 0.0, -20, lit=False)

    # A broken brass gallery round the edge of the mask.
    def rim(start_angle, end_angle, n):
        path = []
        for k in range(n):
            a = math.radians(start_angle + (end_angle - start_angle) * k / (n - 1))
            t = 1 / float(rho(np.array(math.sin(a)), np.array(math.cos(a))))
            px, pz = math.sin(a) * t * 0.965, math.cos(a) * t * 0.965
            path.append((px, -float(height(np.array(px), np.array(pz), False)) + 0.006, pz))
        return tube('rim', brass, path, lambda t: 0.026 * min(1, 0.35 + 6 * t, 0.35 + 6 * (1 - t)), 6)
    crown += [rim(12, 122, 20), rim(-10, -116, 19)]
    jaw_brass = [rim(141, 176, 9), rim(-139, -174, 9)]

    # Green fire in the split and its branches.
    def seam(z0, z1, n):
        path = [(float(middle(np.array(z))), z) for z in np.linspace(z0, z1, n)]
        return ribbon(gas, path, lambda x, z: np.minimum(height(np.asarray(x) + 0.05, z, False), height(np.asarray(x) - 0.05, z, False)) - 0.045, 0.017)
    fire += [seam(0.40, 1.06, 18), seam(0.44, -0.12, 14)]
    fire += [ribbon(gas, p, lambda x, z: height(x, z) + 0.02, 0.009) for p in twigs]
    jaw_fire = [seam(-0.80, -1.30, 11)]
    for x, tall, lean in ((-0.20, 0.17, -0.03), (-0.06, 0.27, 0.04), (0.09, 0.22, -0.02), (0.23, 0.15, 0.03)):
        foot = arch(x) - 0.20
        fire.append(flame(gas, [(x + lean * t + 0.02 * math.sin(6 * t + x * 9), foot + tall * t) for t in (k / 7 for k in range(8))], 0.0, 0.030))

    shards = []
    for i in range(30):
        t = i / 29
        a = i * 2.39996 + random.uniform(-0.25, 0.25)
        r = (0.98 - 0.52 * t ** 1.2) * random.uniform(0.9, 1.1)
        loc = Vector((math.sin(a) * r, 0.20 + 0.46 * t, math.cos(a) * r))
        size = (0.135 - 0.08 * t) * random.uniform(0.7, 1.25)
        if i % 3 == 1:
            piece = shard(lacquer, loc, (math.sin(a) * 0.5, 0.9, math.cos(a) * 0.5), size * 3.4, 0.035, 0.03, facing=(math.cos(a), 0, -math.sin(a)))
            tone = rgb('#a87a34') / rgb('#f3ece0')
        else:
            piece = slab(lacquer, loc, size, random.uniform(0.25, 0.45))
            tone = blood if i % 3 else gesso * 0.8
        tint(piece, lambda p, n: mix(np.broadcast_to(tone, p.shape), tone * 0.5, ramp(0.1, 0.8, lumps(p[:, 0] + p[:, 1], p[:, 2], 7, 30))))
        shards.append(piece)

    crown = [paint(o) for o in crown]
    head_parts, jaw_parts = [skull, socket, *crown, *upper], [jaw, gum, *jaw_brass, *lower]
    bake_keeping(head_parts + jaw_parts, upper + lower, rays=24, reach=0.3, floor=0.32, power=1.0)
    bake_ao(shards, reach=0.2, floor=0.3)
    fit(head_parts + jaw_parts + fire + jaw_fire + shards, 0.92, (0, 0, -0.03))
    head = pivot('head', (0, 0, 0), head_parts + fire)
    pivot('jaw', (0, 0.27, -0.58), jaw_parts + jaw_fire, head)
    pivot('shards', (0, 0, 0), shards)
    finish('girandole')


if __name__ == '__main__':
    build()
