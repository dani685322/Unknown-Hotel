"""Kit of parts for the Luggage Tunnels: the vaulted service tunnels under the hotel, through which the guests' trunks travel.

    blender --background --factory-startup --threads 2 --python blender/luggage_kit.py

Writes src/assets/rooms/luggage.glb with exactly the piece names of mine_kit.py, so that the game can take one for the other,
checks it, dresses two halls in scenes/luggage-kit.blend and takes the pictures. SHOTS=entrance,left picks pictures, SHOTS=none none.

Whitewashed brick, a painted dado, iron rails 1.0 m apart in flagstones, chalked room numbers. No rock, no timber props, no ore.
Same conventions as hall_kit.py: GAME axes, x right, y up, z out of the wall into the hall. The masonry comes from vault_kit.py,
painted white; the limits of every piece and the checks come from mine_kit.py.
What stands under the old names: ore_cart a luggage trolley, prop_stack a rack of trunks, tool_rack a rack of belts, powder_box
the luggage scales, rock_heap things nobody came for, mushrooms the porters' lamps, bucket_winch a hoist, root_curtain garment
bags on a rail, centre a loaded truck, hearth the left-luggage counter, screen a rack that is open on both sides.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mine_kit as mine
import vault_kit as v
from vault_kit import *

GLB = os.path.join(ROOT, 'src', 'assets', 'rooms', 'luggage.glb')
hall.GLB = v.GLB = mine.GLB = GLB
SPEC, NAMES = mine.SPEC, mine.NAMES
CHALK, WHITE_, GREY, BARE = rgb('#ebe6d6'), rgb('#cdc6b4'), rgb('#958e7f'), rgb('#96523a')
DADO, LINE_, WOOD_, IRON_, STEEL_ = rgb('#2f4a40'), rgb('#8a2f26'), rgb('#7d5836'), rgb('#3c3a3b'), rgb('#8d8a86')
STRAP_, PAPER_, FLAG = rgb('#4a2c1a'), rgb('#cdbd95'), rgb('#6b645a')
CASES = [rgb(c) for c in ('#7a4a26', '#5d2620', '#2e4434', '#26374f', '#8d6a3c', '#2b2523', '#6b5a40', '#74343a')]
BRASSY = GOLD * .85


# ---------------------------------------------------------------- the masonry of the vaults, whitewashed
def white_brick(x, y, s=0.0):
    foot = .74 + .26 * min(1, max(0, y) / .7)
    if rng.random() < .05: return blend(blend(BARE, rgb('#7a4433'), rng.random()), WHITE_, rng.uniform(.12, .55)) * rng.uniform(.80, 1.05) * foot
    return blend(WHITE_, GREY, .22 + .9 * fuzz(x * .8, y * 1.0, s + 3)) * rng.uniform(.84, 1.10) * foot


def white_stone(x, y, s=0.0): return blend(WHITE_ * 1.04, GREY, .25 + .9 * fuzz(x * .7, y * .9, s)) * rng.uniform(.86, 1.08)


v.clay, v.lime, v.wet = white_brick, white_stone, lambda t, y: t * (.70 + .30 * min(1, max(0, y) / .5))
v.MORTAR, v.LIME, v.SLIME, v.WASH = GREY * .80, WHITE_, rgb('#22261f'), WHITE_ * 1.05
v.BRICK, v.SALT = rgb('#8a7a68'), WHITE_
fine_bricks = v.bricks
def coarse_bricks(p, spans, y0, y1, z, w=.29, h=.105, **how): return fine_bricks(p, spans, y0, y1, z, *((.56, .20) if w == .42 else (w, h)), **how)   # for the two large walls
v.bricks = coarse_bricks
v.cross_plate = lambda *_: None   # two crosses over an arch look like a face


# ---------------------------------------------------------------- writing
STROKES = {'0': [[(0, .2), (0, .8), (.5, 1), (1, .8), (1, .2), (.5, 0), (0, .2)]], '1': [[(.2, .8), (.55, 1), (.55, 0)]], '2': [[(0, .8), (.4, 1), (.95, .8), (.8, .5), (0, 0), (1, 0)]], '3': [[(0, .9), (.6, 1), (.9, .75), (.45, .52), (.95, .3), (.6, 0), (0, .1)]],
           '4': [[(.7, 0), (.7, 1), (0, .35), (1, .35)]], '5': [[(.95, 1), (.1, 1), (.05, .55), (.7, .6), (.95, .3), (.6, 0), (0, .1)]], '6': [[(.8, 1), (.2, .6), (0, .25), (.5, 0), (.95, .25), (.6, .5), (.1, .35)]], '7': [[(0, 1), (1, 1), (.35, 0)]],
           '8': [[(.5, .52), (.1, .75), (.5, 1), (.9, .75), (.5, .52), (0, .25), (.5, 0), (1, .25), (.5, .52)]], '9': [[(.95, .65), (.5, .45), (.05, .75), (.5, 1), (.95, .75), (.7, 0)]], '>': [[(0, .5), (1.5, .5)], [(1.0, .85), (1.5, .5), (1.0, .15)]], '<': [[(1.5, .5), (0, .5)], [(.5, .85), (0, .5), (.5, .15)]],
           'L': [[(0, 1), (0, 0), (.9, 0)]], 'U': [[(0, 1), (0, .2), (.45, 0), (.9, .2), (.9, 1)]], 'G': [[(.9, .85), (.45, 1), (0, .7), (0, .25), (.45, 0), (.95, .2), (.95, .5), (.5, .5)]], 'A': [[(0, 0), (.5, 1), (1, 0)], [(.2, .4), (.8, .4)]], 'E': [[(.9, 1), (0, 1), (0, 0), (.9, 0)], [(0, .52), (.7, .52)]],
           'I': [[(0, .9), (0, 0)], [(.22, .9), (.22, 0)], [(.44, .9), (.44, 0)], [(.66, .9), (.66, 0)], [(-.15, .15), (.85, .8)]], ' ': []}


def chalk(p, text, x, y, z, s, tone=CHALK, wide=.085, lean=0.0, loose=.03):
    """Letters of single strokes, centred on x; loose: how unsteady the hand is."""
    at = x - (len(text) * 1.45 - .45) * s * .6 / 2
    for ch in text:
        for line in STROKES[ch]:
            pts = [(at + (a + lean * b + rng.uniform(-loose, loose)) * s * .6, y + (b - .5 + rng.uniform(-loose, loose)) * s) for a, b in line]
            for (a, b), (c, d) in zip(pts, pts[1:]):
                l = math.hypot(c - a, d - b) or 1; u, w = -(d - b) / l * s * wide / 2, (c - a) / l * s * wide / 2; t = tone * rng.uniform(.75, 1.05)
                p.face([(a - u, b - w, z), (c - u, d - w, z), (c + u, d + w, z), (a + u, b + w, z)], t, False)
        at += 1.45 * s * .6


# ---------------------------------------------------------------- luggage
def case_(p, x, y, z, w, h, d, turn=0, tone=None, straps=2, corners=True, number=None, grip='F', rot=(0, 0), slats=False, both=False):
    """A trunk or a suitcase standing at x, y, z (the middle of its underside). Its lock looks out of the wall;
    `both`: it is seen from behind as well."""
    tone = CASES[rng.randrange(len(CASES))] if tone is None else tone
    with p.moved((x, y, z), (rot[0], turn, rot[1])):
        f = d / 2; t = tone * rng.uniform(.9, 1.15)
        p.sweep(rect(w, h, 0, h / 2), [(0, -f, .8), (0, f - .008, 1.0), (-.008, f, 1.3)], t, cap=1.0)
        if both: p.face([(w / 2 - .006, .006, -f), (-w / 2 + .006, .006, -f), (-w / 2 + .006, h - .006, -f), (w / 2 - .006, h - .006, -f)], t * .8)
        quad(p, -w / 2 + .01, w / 2 - .01, h * .70, h * .70 + .007, f + .0012, BLACK * .4, False)
        if slats:
            for q in (.28, .86): p.block(w + .014, .042, d + .014, 0, h * q, 0, WOOD_ * 1.15, 'B')
        for k in range(straps):
            u = (k - (straps - 1) / 2) * w * .52; p.block(.036, h + .010, d + .012, u, h / 2 + .002, 0, STRAP_ * rng.uniform(.8, 1.2), 'D' if both else 'DB')
            quad(p, u - .026, u + .026, h * .50, h * .50 + .045, f + .0072, BRASSY, False)
        if corners:
            c = .052
            for a in (-1, 1):
                for b in ((0, 1) if w > .6 else (1,)):
                    m = BRASSY * rng.uniform(.6, 1.1); u0, u1 = sorted((a * (w / 2 + .004), a * (w / 2 - c))); v0, v1 = (0, c) if b == 0 else (h - c, h + .004)
                    quad(p, u0, u1, v0, v1, f + .004, m, False); q = a * (w / 2 + .004)
        if grip == 'F': p.pipe([(-.07, h * .84, f), (-.055, h * .80, f + .022), (.055, h * .80, f + .022), (.07, h * .84, f)], .009, STRAP_ * 1.3, 4)
        if grip == 'T': p.pipe([(-.08, h, 0), (-.06, h + .038, 0), (.06, h + .038, 0), (.08, h, 0)], .010, STRAP_ * 1.3, 4)
        if number: chalk(p, number, w * rng.uniform(-.06, .06), h * .33, f + .0085, min(.13, h * .36), CHALK, .10)
        elif rng.random() < .7:
            with p.moved((w * rng.uniform(-.12, .12), h * .33, f + .009), (0, 0, rng.uniform(-12, 12))): quad(p, -.045, .045, -.03, .03, 0, PAPER_, False); quad(p, -.030, .025, -.004, .004, .001, LINE_, False)


def hatbox(p, x, y, z, r, h, tone, band=None, sides=10):
    band = CHALK * .8 if band is None else band
    with p.stand(x, y, z): p.turn([(r, 0, .7), (r, h * .78, 1.0), (r * 1.05, h * .78, .6), (r * 1.05, h, 1.1), (r * .99, h + .006, 1.4), (0, h + .008, 1.2)], tone, sides); p.turn([(r * 1.003, h * .30, .9), (r * 1.003, h * .42, 1.0)], band, sides)


def wheel_(p, x, y, z, r, turn=0, tone=None, spokes=5):
    """A spoked iron wheel, its axle along x of its frame."""
    tone = IRON_ * 1.3 if tone is None else tone
    with p.moved((x, y, z), (0, 90 + turn, 0)):
        p.turn([(r * .80, -.022, .5), (r, -.022, .9), (r, .022, 1.5), (r * .80, .022, 1.0), (r * .80, -.022, .4)], tone, 14); p.turn([(0, -.035, .8), (.03, -.035, .8), (.03, .035, 1.2), (0, .040, 1.5)], tone * 1.1, 7)
        for k in range(spokes): a = k / spokes * math.tau; p.pipe([(.02 * math.cos(a), .02 * math.sin(a), 0), (r * .85 * math.cos(a), r * .85 * math.sin(a), 0)], .011, LINE_ * .9, 4)


def tag(p, x, y, z, turn=0, s=1.0):
    with p.moved((x, y, z), (0, 0, turn)): p.face([(-.022 * s, -.09 * s, 0), (.022 * s, -.09 * s, 0), (.022 * s, -.025 * s, 0), (0, -.008 * s, 0), (-.022 * s, -.025 * s, 0)], PAPER_ * rng.uniform(.8, 1.1), False)


# ---------------------------------------------------------------- walls
def panel_(name='panel', worn=False):
    """A painted dado with a rubbing strake for the trolleys, above it a blind arch of whitewashed brick."""
    p = Kit(name, 33 if worn else 13); SP, R, D, TOP = 2.16, 1.12, .23, 1.18
    def paint_(a, y): return DADO * (.72 + .28 * min(1, y / .4)) * (1 + .5 * fuzz(a * 1.6, y * 1.4, 5 + worn))
    n = 8
    for j, (a, b) in enumerate(((0, .28), (.28, .55), (.70, .94), (.94, TOP))):
        for k in range(n // 2 + j % 2):
            w = 3 / (n // 2); u, q = max(-1.5, -1.5 + (k - .5 * (j % 2)) * w), min(1.5, -1.5 + (k + 1 - .5 * (j % 2)) * w)
            quad(p, u + .004, q - .004, a + .004, b - .004, .062, [paint_(x, y) * f for (x, y), f in zip(((u, a), (q, a), (q, b), (u, b)), (.85, .9, 1.1, 1.05))])
    quad(p, -1.5, 1.5, 0, TOP, .054, DADO * .35, False)
    p.run([(.062, .545), (.108, .560, .6), (.114, .625, 1.1), (.106, .692, 1.5), (.062, .705, 1.3)], -1.5, 1.5, WOOD_)
    for x in (-1.05, -.35, .35, 1.05): p.stud(x, .625, .113, .016, STEEL_, .4)
    p.run([(.066, TOP, .8), (.074, TOP + .012, 1.0), (.074, TOP + .062, 1.1), (.03, TOP + .076, 1.4)], -1.5, 1.5, LINE_ * .9)
    holes = [(-.35, 1.85, .50, .30), (.75, 2.75, .34, .24), (-1.15, 3.05, .30, .30)] if worn else []
    def bare(x, y): return any(((x - a) / r) ** 2 + ((y - b) / s) ** 2 < 1 + .5 * fuzz(x * 5, y * 7, 3) for a, b, r, s in holes)
    was = v.clay
    if worn: v.clay = lambda x, y, s=0.0: blend(BARE, rgb('#6d3b2c'), rng.random()) * rng.uniform(.8, 1.2) if bare(x, y) else was(x, y, s)   # here the whitewash has come down
    inner, outer = around([], 1.20), around([(0, R, 0, SP, R)], 1.5)
    bricks(p, inner, TOP + .07, 3.34, .024, .42, .174, gone=lambda x, y: y > SP and math.hypot(x, y - SP) > R + .13, s=2.0 + worn)
    bricks(p, lambda y: outer(max(y, SP)), SP - .10, 3.90, .068, .42, .174, s=7.0 + worn, floor=False)
    for s in (-1, 1): p.face([(s * 1.5, 0, 0), (s * 1.5, 0, .054), (s * 1.5, 3.94, .054), (s * 1.5, 3.94, 0)][::s], v.MORTAR * .5)
    arc = [((R + .10) * math.cos(a), SP + (R + .10) * math.sin(a)) for a in (k / 8 * PI for k in range(9))]
    for (a, b), (c, d) in zip(arc, arc[1:]): p.face([(a, b, .054), (a, 3.94, .054), (c, 3.94, .054), (c, d, .054)], v.MORTAR * .9, False)
    for s in (-1, 1):
        a, b = sorted((s * (R + .10), s * 1.5)); quad(p, a, b, SP - .1, 3.94, .054, v.MORTAR * .9, False)
        for k in range(2): a, b = sorted((s * R, s * 1.5)); stone(p, a, b, TOP + .08 + k * .46, TOP + .08 + (k + 1) * .46 - .008, .012, .090, white_stone(s * 2 + k, k, 4))
    ring(p, 0, SP, R, R, D, .060, .094, 15, lambda x, y: v.clay(x, y) * 1.05, .016, edge=False)
    v.clay = was
    if worn: chalk(p, '118', -.55, .94, .0635, .20); chalk(p, 'I', .10, .92, .0635, .15); chalk(p, 'I', .32, .92, .0635, .15); chalk(p, '40', 1.0, .96, .0635, .15); chalk(p, '<', .98, .38, .0635, .15)
    else: chalk(p, '214', -.72, .95, .0635, .21, lean=.12); chalk(p, '>', -.10, .95, .0635, .17); chalk(p, '207', .80, .92, .0635, .16, lean=-.05); chalk(p, '9', .30, .30, .0635, .17)
    return p.done(.30, .36, dirt=.7)


def post():
    """A pier of brick with iron on its corners, where the trolleys come round."""
    p = Kit('post', 14); w, d = .44, .205
    p.wrap([(0, 0), (0, 3.72)], w - .02, d - .01, v.MORTAR)
    v.pier_block(p, .54, .265, 0, .20, DADO * .9)
    n = 17; h = (3.60 - .20) / n
    for k in range(n): y = .20 + k * h; v.pier_block(p, w if k % 2 else w - .012, d if k % 2 else d - .006, y, y + h, (DADO * rng.uniform(.8, 1.1) if y + h / 2 < 1.18 else white_brick(k * .7, y, 3)), .010)
    for s in (-1, 1):
        x = s * (w / 2 + .004); p.block(.055, 1.42, .010, s * (w / 2 - .022), .93, d + .008, IRON_ * 1.3, 'B'); p.block(.010, 1.42, .055, x + s * .002, .93, d - .018, IRON_ * 1.1, 'B')
        for y in (.30, .72, 1.14, 1.56): p.stud(s * (w / 2 - .022), y, d + .013, .011, STEEL_ * 1.3, .8)
    p.wrap([(0, 1.17, .8), (.006, 1.18, 1.0), (.006, 1.235, 1.1), (0, 1.24, 1.4)], w, d, LINE_ * .9)
    p.sweep(notched(.25, .17, 0, 2.02, .025), [(0, d), (0, d + .014, .9), (-.006, d + .020, 1.4)], CHALK * .95, cap=1.0); chalk(p, '28', 0, 2.02, d + .0215, .105, BLACK, .16, loose=0)   # an enamelled plate
    for s in (-1, 1): p.stud(s * .10, 2.02, d + .020, .008, BRASSY)
    p.wrap([(0, 3.56), (.025, 3.60, .7), (.025, 3.66, 1.1), (.050, 3.70, .8), (.060, 3.78, 1.1), (.055, 3.80, 1.5), (0, 3.81, 1.2)], w, d + .04, WHITE_); p.wrap([(0, 3.72), (0, 4.8)], .40, .22, WHITE_ * .7)
    return p.done(.30, .34, dirt=.7)


def ceiling_():
    """A shallow barrel of whitewashed brick, grey with the smoke of the lamps."""
    p = Kit('ceiling', 18); m, n, Z = 12, 17, 1.5
    def soot(x, z): return (1 - .50 * math.exp(-(x / 1.1) ** 2 - (z / .55) ** 2)) * (.86 + .5 * fuzz(x * .45, z * .9, 3))
    xs = [-XB, -4.75, -4.1, -3.2, -2.1, -.8, .8, 2.1, 3.2, 4.1, 4.75, XB]; zs = (-1.8, -1.25, -.7, 0, .7, 1.25, 1.8)
    p.grid([[(x, crown_(x, z) + (.030 if abs(z) < 1.75 else 0), z) for x in xs] for z in zs], lambda j, i: v.MORTAR * .9 * soot(xs[i], zs[j]), False)
    for j in range(m):
        a, b = -Z + 2 * Z * (j + .05) / m, -Z + 2 * Z * (j + .95) / m
        for i in range(-1, n):
            w = 2 * XB / n; x0, x1 = max(-XB, -XB + (i + .5 * (j % 2)) * w) + .018, min(XB, -XB + (i + 1 + .5 * (j % 2)) * w) - .018
            if x1 - x0 < .08: continue
            t = white_brick(x0, 3 + a * 2, 4); q = [(x0, a), (x1, a), (x1, b), (x0, b)]; p.face([(x, crown_(x, z), z) for x, z in q], [t * .95 * soot(x, z) * f for (x, z), f in zip(q, (.9, .95, 1.1, 1.05))])
    return p.done(.45, .46, dirt=.5)


# ---------------------------------------------------------------- underfoot
RAIL = .50
def track():
    """Two rails sunk into the flagstones like those of a tram, 1.0 m apart, a groove for the flanges inside each."""
    p = Kit('track', 61); L_ = 1.625
    def lay(x0, x1, z0, z1, y, tone, ao=False): p.face([(x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0)], tone, ao)
    lay(-1.36, 1.36, -L_, L_, .004, FLAG * .30)
    for s in (-1, 1):
        for a, b, y, t in ((.565, .540, .018, IRON_ * .9), (.540, .462, .030, STEEL_ * 1.35), (.462, .405, .005, BLACK * .6), (.405, .385, .022, IRON_ * 1.2)): u, w = sorted((s * a, s * b)); lay(u, w, -L_, L_, y, t)
        u, w = sorted((s * .522, s * .480)); lay(u, w, -L_, L_, .02995, STEEL_ * 2.0)   # polished by the wheels
    with p.stand():
        for i, (a, b, m, off) in enumerate(((-.38, -.005, 4, .0), (.005, .38, 4, .5), (.57, .96, 4, .35), (-.96, -.57, 4, .75), (.97, 1.38, 5, .0), (-1.38, -.97, 5, .5))):
            cuts = [-L_] + [-L_ + 2 * L_ * (k + off) / m for k in range(1 if off < .05 else 0, m)] + [L_]
            for u, w in zip(cuts, cuts[1:]):
                e = rng.uniform(-.09, .0) if i > 3 else 0; t = blend(FLAG, rgb('#4d483f'), .5 + fuzz(u * 2, a * 3, 2)) * rng.uniform(.82, 1.15); x0, x1 = (a, b + e) if a > 0 else (a - e, b); g = .007
                p.sweep([(x0 + g, u + g), (x1 - g, u + g), (x1 - g, w - g), (x0 + g, w - g)], [(0, .004, .5), (-.012, .017 + rng.uniform(-.002, .003), 1.4)], t, cap=1)
    return v.seam_z(p.done(.12, .8, dirt=.4), L_)


def debris():
    """Labels, a strap, a handle that gave way, a button and somebody's glove."""
    p = Kit('debris', 62)
    for k in range(9):
        x, z, a = rng.uniform(-.45, .45), rng.uniform(-.45, .45), rng.uniform(0, 360)
        with p.moved((x, .004 + .001 * k, z), (-90, 0, 0)), p.moved(rot=(0, 0, a)): tag(p, 0, .05, 0, 0, 1.5); quad(p, -.020, .020, -.02, -.012, .0012, LINE_, False)
    pts = [(-.42, .010, .30), (-.25, .012, .10), (-.02, .010, .16), (.16, .014, -.02), (.10, .010, -.24), (-.10, .012, -.28)]
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b); s = (b - a).cross(Vector((0, 1, 0))).normalized() * .020; p.face([a - s, a + s, b + s, b - s] if (s.cross(b - a)).y > 0 else [a + s, a - s, b - s, b + s], STRAP_ * rng.uniform(.9, 1.4), False)
    p.mat = 'brass'; p.pipe([(-.47, .012, .34), (-.40, .014, .36), (-.37, .012, .29), (-.44, .014, .26), (-.47, .012, .34)], .006, BRASSY, 4); p.mat = 'walnut'
    p.pipe([(.26, .010, .30), (.29, .030, .33), (.38, .032, .30), (.41, .010, .26)], .012, STRAP_ * 1.5, 5)
    with p.moved((.30, .006, -.34), (-90, 0, 0)), p.moved(rot=(0, 0, 25)):
        p.sweep([(-.045, -.07), (.045, -.07), (.05, .03), (-.05, .03)], [(0, 0), (-.012, .018, 1.2)], CHALK * .9, cap=1)
        for x, h, q in ((-.040, .075, 8), (-.013, .095, 2), (.014, .090, -3), (.040, .065, -10)): e = math.tan(math.radians(-q)) * h; p.face([(x - .011, .02, .012), (x + .011, .02, .012), (x + .009 + e, .02 + h, .010), (x - .009 + e, .02 + h, .010)], CHALK * .85, False)
    return p.done(.12, .6, dirt=.3)


# ---------------------------------------------------------------- lamps
def lamp_hang():
    """A green enamelled shade on a rod, a wire basket round the light."""
    p = Kit('lamp_hang', 65); y = 3.58
    with p.stand(0, 4.72, 0): p.turn([(0, .07, .8), (.075, .07, .8), (.070, .03, 1.1), (.02, 0, 1.2)], IRON_ * 1.2, 9)
    p.pipe([(0, 4.75, 0), (0, y + .28, 0)], .013, IRON_ * 1.4, 6); sleeve(p, (0, 4.25, 0), UP, .014, .07, IRON_ * 1.4, 6)
    with p.stand(0, y, 0):
        p.turn([(.035, .30, 1.2), (.055, .28, 1.0), (.062, .20, .9), (.110, .165, 1.1), (.340, .060, 1.0), (.372, .020, 1.2), (.378, .008, 1.6)], DADO * 1.9, 18); p.turn([(.372, .006, 1.0), (.335, .048, .9), (.10, .150, .8), (.0, .155, .7)], CHALK * 1.1, 18)
        p.mat = 'glow-lamp'; p.turn([(0, -.115), (.040, -.10), (.062, -.055), (.058, -.005), (.034, .055), (.030, .13)], PAGE, 9); p.mat = 'walnut'
        for k in range(6): a = k / 6 * math.tau; c, s = math.cos(a), math.sin(a); p.pipe([(.075 * c, .075 * s, .13), (.098 * c, .098 * s, .0), (.090 * c, .090 * s, -.09), (.02 * c, .02 * s, -.150)], .0048, STEEL_, 3)
        for z, r in ((.0, .100), (-.085, .092)): q = [(r * math.cos(a), r * math.sin(a), z) for a in (k / 9 * math.tau for k in range(9))]; p.pipe(q + q[:1], .0045, STEEL_, 3)
    return p.done(.18, .42, [((0, y - .05, 0), v.WARM, 1.5, .5)], dirt=.4)


def lamp_wall():
    """A ship's lamp on the pier: iron rim, ribbed glass, two bars across. Origin on the wall at its middle."""
    p = Kit('lamp_wall', 66)
    p.sweep(oval(.27, .40, 16), [(0, 0, .7), (0, .035, .9), (-.012, .050, 1.4), (-.040, .052, 1.0), (-.042, .040, .5)], IRON_ * 1.4, cap=False); p.sweep(oval(.19, .32, 16), [(0, .03), (0, .040)], CHALK, cap=1)
    p.mat = 'glow-lamp'; p.sweep(oval(.170, .295, 14), [(0, .040), (-.005, .078), (-.020, .106), (-.036, .116)], PAGE, cap=1); p.mat = 'walnut'
    for x in (-.045, .045): p.pipe([(x, -.17, .045), (x, -.13, .115), (x, 0, .142), (x, .13, .115), (x, .17, .045)], .007, IRON_ * 1.7, 4)
    p.pipe([(-.115, 0, .045), (-.08, 0, .115), (0, 0, .146), (.08, 0, .115), (.115, 0, .045)], .007, IRON_ * 1.7, 4)
    for a, b in ((-.095, .135), (.095, .135), (-.095, -.135), (.095, -.135)): p.stud(a * 1.05, b * 1.05, .050, .011, BRASSY, .9)
    p.pipe([(0, .19, .02), (0, .245, .02)], .012, IRON_ * 1.3, 5)
    return p.done(.12, .5, [((0, 0, .12), v.WARM, 1.3, .3)], dirt=.4)


# ---------------------------------------------------------------- doors
def kick(p, x0, x1, z, y0=.04, y1=.34):
    p.sweep(rect(x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2), [(0, z), (-.004, z + .008, 1.4)], STEEL_ * .75, cap=1)
    for x in (x0 + .03, (x0 + x1) / 2, x1 - .03):
        for y in (y0 + .03, y1 - .03): p.stud(x, y, z + .008, .009, STEEL_ * 1.5, .6)


def door_a():
    """A service door: green boards, a plate against the trolleys, a small window of wired glass."""
    p = Kit('door_a', 71); top = v.frame(p); Z = .060; v.leaf_(p, -.52, .52, 6, Z, top, DADO * 1.5); kick(p, -.49, .49, Z)
    for y in (.52, 1.98): v.strap(p, -.515, y, Z + .002, .62)
    x, y = 0, 1.62; p.sweep(rect(.40, .34, x, y), [(.030, Z), (.026, Z + .018, 1.4), (0, Z + .020, 1.1), (0, Z + .004, .4)], WOOD_ * 1.1, cap=False)
    quad(p, x - .20, x + .20, y - .17, y + .17, Z + .0045, [rgb('#20262a') * f for f in (.7, .9, 2.0, 1.3)], False)
    for k in range(1, 6): quad(p, x - .20 + k * .0667 - .001, x - .20 + k * .0667 + .001, y - .17, y + .17, Z + .0052, STEEL_ * .8, False)
    for k in range(1, 5): quad(p, x - .20, x + .20, y - .17 + k * .068 - .001, y - .17 + k * .068 + .001, Z + .0055, STEEL_ * .8, False)
    v.pull(p, .40, 1.10, Z); chalk(p, '21', -.02, 1.02, Z + .006, .20)
    p.sweep(rect(.80, .15, 0, 2.20), [(0, Z), (0, Z + .012, .9), (-.006, Z + .017, 1.4)], CHALK, cap=.95); chalk(p, 'LUGGAGE', 0, 2.20, Z + .0185, .085, BLACK, .17, loose=0)
    return p.done(.28, .32, dirt=.6)


def door_b():
    """A sliding door on an iron rail, chained, with a cross of boards; somebody has chalked a zero on it."""
    p = Kit('door_b', 72); top = v.frame(p); Z = .080
    quad(p, -.52, .52, .01, 2.4, .014, BLACK * .3, False)
    for k in range(6): a = -.60 + k * .2; q = WOOD_ * rng.uniform(.75, 1.1); p.block(.194, 2.40, .024, a + .10, 1.23, Z, q, 'B')
    for y in (.16, 1.23, 2.30): p.block(1.20, .15, .022, 0, y, Z + .022, WOOD_ * 1.2, 'B'); [p.stud(x, y, Z + .033, .013, STEEL_ * 1.2, .7) for x in (-.5, -.17, .17, .5)]
    for y in (.695, 1.765):
        with p.moved((0, y, Z + .022), (0, 0, 40 if y < 1 else -40)): p.block(1.42, .12, .020, 0, 0, 0, WOOD_ * 1.05, 'B')
    p.block(1.46, .06, .016, 0, 2.60, .165, IRON_ * 1.5, 'B')
    for x in (-.40, .40): p.block(.055, .46, .012, x, 2.44, Z + .042, IRON_ * 1.3, 'B'); wheel_small(p, x, 2.640, .150); [p.stud(x, y, Z + .048, .012, STEEL_ * 1.4) for y in (2.26, 2.36)]
    mine.chain(p, [(.42, 1.30, .125), (.50, 1.16, .145), (.60, 1.18, .165), (.68, 1.28, .165)], .060, STEEL_ * .9, .0085)
    p.mat = 'brass'; p.sweep(rect(.085, .095, .50, 1.075), [(0, .130), (0, .165), (-.008, .172, 1.5)], BRASSY, cap=1); p.mat = 'walnut'; keyhole(p, .50, 1.07, .166, .17, IRON_, BLACK)
    chalk(p, '0', -.12, 1.50, Z + .013, .26, wide=.06)
    return p.done(.28, .32, dirt=.7)


def wheel_small(p, x, y, z):
    with p.moved((x, y, z)): p.turn([(.052, -.014, .7), (.052, .014, 1.3), (.030, .018, 1.0), (0, .020, 1.5)], IRON_ * 1.6, 10)


def door_open():
    """Ajar, held by a small suitcase that somebody meant to fetch at once."""
    p = Kit('door_open', 73); top = v.frame(p); hinge = -.515
    p.face([(-.52, .012, .014), (.52, .012, .014), (.52, 2.16, .014), (.30, 2.44, .014), (0, 2.49, .014), (-.30, 2.44, .014), (-.52, 2.16, .014)], BLACK * .14, False)
    for k, (w, y) in enumerate(((.30, .10), (.26, .17), (.22, .23))): p.face([(.52 - w, y - .05, .015 + k * .001), (.52, y - .05, .015 + k * .001), (.52, y, .015 + k * .001), (.52 - w, y, .015 + k * .001)], WHITE_ * (.12 - .03 * k), False)
    with p.moved((hinge, 0, .058), (0, -6.8, 0)), p.moved((-hinge, 0, 0)):
        low = lambda x: top(x) - .035; v.leaf_(p, -.515, .245, 4, .004, low, DADO * 1.5); kick(p, -.49, .225, .005)
        p.face([(.245, .015, .004), (.245, .015, -.05), (.245, low(.245) + .02, -.05), (.245, low(.245) + .02, .004)], DADO * .8)
        for y in (.52, 1.98): v.strap(p, -.510, y, .006, .52)
        v.pull(p, .15, 1.10, .004, .9); chalk(p, '26', -.12, 1.55, .012, .20)
    case_(p, .345, .012, .118, .30, .22, .12, -8, CASES[0], 1, True, grip='T')
    return p.done(.28, .30, dirt=.6)


def opening():
    """The luggage chute. Rollers go up into the dark; a suitcase has stopped half-way."""
    p = Kit('opening', 74); half, sill, sp, r = .52, .98, 2.10, .52; Z = .012
    size = [(1.0, .14), (.80, .115), (.64, .09), (.50, .065), (.38, .040), (.28, .020)]; vx, vy = .03, 2.02
    at = lambda s, x, y, z: (vx * (1 - s) + x * s, vy + (y - vy) * s, z); up = sp + r * .72
    for k, ((s0, z0), (s1, z1)) in enumerate(zip(size, size[1:])):
        a, b = ([at(s, x, y, z) for x, y in ((-half, sill), (half, sill), (half, up), (-half, up))] for s, z in ((s0, z0), (s1, z1))); f = .58 ** k
        for i, t in enumerate((IRON_ * .9, WHITE_ * .42, WHITE_ * .25, WHITE_ * .36)): j = (i + 1) % 4; p.face([a[i], a[j], b[j], b[i]], [t * f, t * f, t * f * .62, t * f * .62], False)
        for q in (.15, .60): e, z = s0 + (s1 - s0) * q, z0 + (z1 - z0) * q; m = [at(e, x, sill + .035, z + .004) for x in (-half * .9, half * .9)]; p.pipe(m, .022 * e, STEEL_ * f * 1.2, 5)
    s, z = size[-1]; p.face([at(s, x, y, z) for x, y in ((-half, sill), (half, sill), (half, up), (-half, up))], BLACK * .2, False)
    quad(p, -.60, .60, 2.44, 2.75, .010, BLACK * .3, False)
    with p.moved((.02, 1.36, .088), (0, 0, -7)): p.sweep(rect(.40, .28, 0, .14), [(0, 0), (0, .035, .8), (-.008, .042, 1.2)], CASES[1] * .65, cap=.9); quad(p, -.12, -.09, 0, .28, .0435, STRAP_ * .7, False); quad(p, .09, .12, 0, .28, .0435, STRAP_ * .7, False); quad(p, -.05, .05, .10, .16, .0435, PAPER_ * .7, False)
    m = 4
    for s in (-1, 1):
        for k in range(m): a, b = sorted((s * half, s * (.745 if k % 2 else .675))); stone(p, a, b, sill + k * (sp - sill) / m + .004, sill + (k + 1) * (sp - sill) / m - .004, 0, .150, white_stone(s * 2 + k, k, 9), .014)
    ring(p, 0, sp, half, r, .20, 0, .150, 11, lambda x, y: white_brick(x, y) * 1.05, .10)
    p.run([(.06, sill - .12, .5), (.150, sill - .10, .9), (.186, sill - .055, 1.1), (.186, sill - .012, 1.4), (.150, sill, 1.7), (.012, sill + .004, 1.2)], -.76, .76, IRON_ * 1.7, 'LR')
    for k in range(5): p.stud(-.60 + k * .30, sill - .035, .186, .013, STEEL_ * 1.6, .6)
    p.sweep(rect(.84, .15, 0, .755), [(0, 0), (0, .020, .9), (-.006, .026, 1.4)], CHALK, cap=.95); chalk(p, 'LUGGAGE', 0, .755, .0275, .085, BLACK, .17, loose=0)
    p.pipe([(.62, 2.30, .155), (.66, 2.10, .165), (.62, 1.70, .160), (.65, 1.30, .165)], .008, STRAP_ * 1.6, 4)   # the cord of a bell
    return p.done(.24, .34, dirt=.6)


# ---------------------------------------------------------------- the big pieces
def truck(p, half_l, half_w, y, gauge=.40, wheels=.13):
    """A flat iron truck, its length along z, its deck at the height y."""
    for s in (-1, 1): p.block(.05, .07, 2 * half_l, s * (half_w - .025), y - .035, 0, IRON_ * 1.3, ''); p.block(2 * half_w, .07, .05, 0, y - .035, s * (half_l - .025), IRON_ * 1.3, '')
    n = max(3, round(2 * half_l / .19))
    for k in range(n): z = -half_l + .05 + (k + .5) * (2 * half_l - .10) / n; p.block(2 * half_w - .06, .024, (2 * half_l - .10) / n - .010, 0, y + .004, z, WOOD_ * rng.uniform(.75, 1.15), 'D')
    for z in (-half_l * .62, half_l * .62):
        p.pipe([(-gauge, wheels, z), (gauge, wheels, z)], .017, STEEL_, 5)
        for s in (-1, 1): wheel_(p, s * gauge, wheels, z, wheels, 0 if s > 0 else 180); p.block(.06, y - .07 - wheels, .10, s * (gauge - .08), (y - .07 + wheels) / 2, z, IRON_ * 1.2, '')


def centre():
    """A loaded truck that has stopped on the rails. The guests on its labels left long ago."""
    p = Kit('centre', 81)
    with p.moved((0, .030, 0)):
        truck(p, 1.36, .50, .30, .50, .125)
        p.pipe([(-.46, .27, 1.34), (-.46, .60, 1.42), (-.40, .68, 1.44), (.40, .68, 1.44), (.46, .60, 1.42), (.46, .27, 1.34)], .016, IRON_ * 1.6, 5); p.pipe([(-.44, .46, 1.40), (.44, .46, 1.40)], .012, IRON_ * 1.5, 4)
        case_(p, -.02, .318, .84, .88, .36, .52, 3, CASES[2], 2, number='214', slats=True); case_(p, .02, .318, .20, .92, .42, .60, -4, CASES[0], 2, slats=True); case_(p, -.03, .318, -.48, .84, .30, .54, 5, CASES[3], 2, number='88'); case_(p, .04, .318, -1.05, .80, .38, .46, -3, CASES[1], 2)
        case_(p, .05, .684, .86, .60, .17, .38, -12, CASES[4], 2); case_(p, -.12, .744, .18, .54, .15, .36, 14, CASES[7], 1); hatbox(p, .30, .624, -.44, .15, .19, CASES[5] * 1.6); case_(p, -.18, .624, -.50, .44, .16, .34, 24, CASES[6], 1, number='7'); case_(p, .02, .704, -1.05, .56, .14, .34, 8, CASES[2], 1)
        for z in (.22, -1.02): p.pipe([(-.51, .29, z), (-.50, .72, z), (-.30, .84 if z < 0 else .895, z), (.30, .84 if z < 0 else .895, z), (.50, .72, z), (.51, .29, z)], .010, rgb('#8a7750'), 4)   # ropes over the load
        p.pipe([(-.12, .24, 1.36), (-.12, .20, 1.50), (0, .14, 1.56), (.12, .20, 1.50), (.12, .24, 1.36)], .015, IRON_ * 1.5, 5)
    return p.done(.32, .32, dirt=.5)


def hearth():
    """The counter for left luggage: the shutter half down, a lamp behind it, a bell nobody answers."""
    p = Kit('hearth', 82); X, TOP, F = 1.5, 3.34, .60
    quad(p, -1.12, 1.12, 1.06, 2.66, .06, rgb('#3a2c1e') * .7)
    for i in range(5):  # pigeonholes with things and tags in them
        for j in range(3):
            x, y = -.86 + i * .43, 1.27 + j * .33; p.sweep(rect(.41, .31, x, y), [(0, .150, .7), (-.018, .155, 1.4), (-.022, .064, .5)], WOOD_ * .8, cap=.35)
            if rng.random() < .62: w, h = rng.uniform(.18, .27), rng.uniform(.10, .22); p.block(w, h, .07, x + rng.uniform(-.02, .02), y - .137 + h / 2, .105, CASES[rng.randrange(8)] * .9, 'BD'); tag(p, x + .05, y - .02, .1435, rng.uniform(-9, 9), .9)
    for s in (-1, 1):  # piers and cheeks
        a, b = sorted((s * 1.12, s * X)); m = (a + b) / 2
        for k in range(12): y = k * .22; v.pier_block(p, .375 if k % 2 else .365, F if k % 2 else F - .005, y, y + .218, DADO * rng.uniform(.8, 1.1) if y < 1.1 else white_brick(s * k, y, 2), .010, m, 0)
        p.block(.02, 1.62, .54, s * 1.115, 1.87, .33, WHITE_ * .5, 'BTD')
    p.block(2.24, 1.02, .50, 0, .51, .27, DADO * .8, 'BTD')
    for k in range(4): x = -.84 + k * .56; p.sweep(rect(.48, .74, x, .54), [(0, .52), (-.02, .535, 1.4), (-.05, .528, .7), (-.06, .536, 1.2)], DADO * 1.4, cap=1.0)
    p.sweep(rect(2.42, .055, 0, 1.055), [(0, .02), (0, .725, .9), (-.010, .740, 1.5)], WOOD_ * 1.3, cap=1.2)
    n = 21; R = 1.12; SP = 2.64; ring(p, 0, SP, R, .52, .30, .02, F + .01, n, lambda x, y: white_brick(x * 3, y), .05, edge=True)
    for k in range(12):  # the wall over the arch
        a, b = -X + k * .25, -X + (k + 1) * .25; low = lambda x: SP + (.52 + .28) * math.sqrt(max(0, 1 - (x / (R + .30)) ** 2)) if abs(x) < R + .29 else SP
        p.face([(a, low(a), F - .03), (b, low(b), F - .03), (b, 3.72, F - .03), (a, 3.72, F - .03)], white_brick(a, 3, 1))
    p.run([(F - .03, 3.70, .6), (F + .05, 3.74, .9), (F + .07, 3.82, 1.2), (F + .02, 3.86, 1.5), (.05, 4.06, 1.0), (.03, 4.8, .8)], -X, X, WHITE_, 'LR')
    for k in range(8): y = 2.30 + k * .096; w = min(1.10, R * math.sqrt(max(.02, 1 - (max(0, y + .08 - SP) / .52) ** 2))); p.run([(.40, y, .5), (.425, y + .020, 1.3), (.425, y + .070, 1.0), (.40, y + .094, .6)], -w, w, STEEL_ * .55)   # the shutter
    p.block(2.18, .05, .05, 0, 2.285, .41, WOOD_, ''); p.pipe([(-.10, 2.265, .44), (-.08, 2.235, .45), (.08, 2.235, .45), (.10, 2.265, .44)], .010, BRASSY, 4)
    p.sweep(rect(1.30, .22, 0, 3.52), [(0, F - .03), (0, F + .015, .9), (-.010, F + .022, 1.5)], CHALK, cap=.95); chalk(p, 'LUGGAGE', 0, 3.52, F + .0235, .130, BLACK, .16, loose=0)
    p.mat = 'brass'
    with p.stand(.52, 1.083, .56): p.turn([(.072, 0, .8), (.070, .010, 1.3), (.056, .034, 1.0), (.034, .054, 1.4), (.010, .060, 1.2), (.012, .074, 1.5), (0, .078, 1.5)], GOLD, 10)
    p.mat = 'walnut'
    with p.stand(-.66, 1.083, .42):  # a lamp with a green glass
        p.turn([(.085, 0, .7), (.080, .015, 1.2), (.016, .030, .9), (.013, .26, 1.1)], BRASSY, 9); p.mat = 'glow-lamp'; p.turn([(.0, .25), (.040, .27), (.045, .31), (.020, .36)], PAGE, 7); p.mat = 'walnut'; p.turn([(.135, .275, 1.4), (.120, .30, 1.0), (.050, .385, 1.2), (.0, .395, 1.4)], rgb('#2f7a55'), 12)
    with p.moved((.02, 1.084, .52), (-90, 0, 0)), p.moved(rot=(0, 0, 6)): p.sweep(rect(.42, .28), [(0, 0), (0, .022, .9), (-.004, .028, 1.3)], CASES[1], cap=.4); quad(p, -.200, -.006, -.128, .128, .0285, PAPER_ * 1.05, False); quad(p, .006, .200, -.128, .128, .0285, PAPER_, False); [quad(p, .02, .18, -.10 + k * .035, -.096 + k * .035, .0291, BLACK * 2, False) for k in range(6)]
    return p.done(.40, .30, [((-.66, 1.36, .44), v.WARM, 1.5, .75)], dirt=.5)


def rack(p, x0, x1, shelves, z0, z1, posts, iron=None, top=None):
    """Iron posts and shelves of slats."""
    iron = IRON_ * 1.4 if iron is None else iron
    for x in posts:
        for z in (z0 + .02, z1 - .02): h = top or shelves[-1][0] + .55; p.block(.040, h, .040, x, h / 2, z, iron * rng.uniform(.9, 1.1), 'D')
        for y, *_ in shelves: p.block(.030, .035, z1 - z0 - .06, x, y - .025, (z0 + z1) / 2, iron * .9, '')
    for y, a, b in shelves:
        for z in (z0 + .06, z1 - .06): p.block(b - a, .024, .11, (a + b) / 2, y, z, WOOD_ * rng.uniform(.8, 1.15), 'BLR')


def screen():
    """A rack for trunks standing out from the wall, open on both sides, lower and lower toward the hall."""
    p = Kit('screen', 83); D = .235
    levels = [(.14, .03, 3.24), (1.00, .03, 3.24), (1.86, .03, 2.40), (2.72, .03, 1.45)]
    for x, h in ((.05, 4.0), (1.42, 3.30), (2.37, 2.62), (3.22, 1.86)):
        for z in (-D + .02, D - .02): p.block(.042, h, .042, x, h / 2, z, IRON_ * 1.4, 'D')
        for y, a, b in levels:
            if a - .05 <= x <= b + .05: p.block(.032, .036, 2 * D - .06, x, y - .028, 0, IRON_ * 1.2, '')
    for y, a, b in levels:
        for z in (-.14, .14): p.block(b - a, .024, .17, (a + b) / 2, y, z, WOOD_ * rng.uniform(.8, 1.15), 'LR')
    k = 0
    for (y, a, b), row in zip(levels, (((.44, .76, .62, .40), (1.20, .56, .44, .38), (1.92, .74, .56, .42), (2.76, .70, .48, .40)), ((.40, .58, .40, .38), (1.02, .54, .60, .40), (1.86, .80, .34, .38), (2.78, .62, .50, .40)), ((.48, .72, .50, .40), (1.22, .50, .36, .36), (1.90, .64, .28, .36)), ((.42, .60, .34, .38), (1.02, .44, .24, .34)))):
        for x, w, h, d in row:
            turned_ = k % 2 == 1; case_(p, x, y + .012, 0, w, h, d, 180 * turned_ + rng.uniform(-3, 3), CASES[(k * 3) % 8], 1 + (w > .6), number=('31', None, '204', None, '17', None)[k % 6], both=True); k += 1
    case_(p, 1.20, .596, 0, .46, .16, .32, 8, CASES[5], 1); hatbox(p, 1.92, 1.352, 0, .16, .20, CASES[7] * 1.4); hatbox(p, 1.24, 2.232, .02, .14, .20, CASES[3] * 1.6); case_(p, .42, 3.072, 0, .46, .18, .32, -10, CASES[4], 1)
    for z in (-D + .02, D - .02): p.pipe([(.05, 3.98, z), (.0, 4.0, z)], .012, IRON_ * 1.5, 4)
    p.pipe([(2.30, 1.86, D - .02), (2.30, 1.60, D - .03), (2.34, 1.45, D - .02)], .010, STRAP_ * 1.5, 4)
    return p.done(.34, .30, dirt=.5)


# ---------------------------------------------------------------- eight things
def ore_cart():
    """A luggage trolley parked along the wall: high back, two trunks still on it, a belt hanging down."""
    p = Kit('ore_cart', 91)
    with p.moved((0, 0, .47), (0, 90, 0)):
        truck(p, .98, .34, .36, .30, .15)
        for s in (-1, 1): p.pipe([(s * .31, .33, -.96), (s * .31, 1.30, -1.02), (s * .26, 1.52, -1.04), (0, 1.62, -1.05)], .018, IRON_ * 1.6, 6)
        for y in (.70, 1.02, 1.32): p.pipe([(-.31, y, -.985 - .03 * (y - .7)), (.31, y, -.985 - .03 * (y - .7))], .012, IRON_ * 1.5, 5)
        p.pipe([(-.12, .30, .96), (-.12, .34, 1.10), (-.10, .62, 1.22), (.10, .62, 1.22), (.12, .34, 1.10), (.12, .30, .96)], .015, IRON_ * 1.6, 5)
    case_(p, -.42, .378, .47, .86, .46, .54, 2, CASES[2], 2, number='305', slats=True); case_(p, .46, .378, .47, .70, .34, .50, -4, CASES[1], 2)
    case_(p, -.50, .842, .46, .64, .20, .42, -7, CASES[4], 2); case_(p, .40, .722, .47, .52, .17, .38, 10, CASES[3], 1); hatbox(p, -.44, 1.046, .46, .17, .22, CASES[7] * 1.5); hatbox(p, .42, .896, .48, .13, .16, CHALK * .7, LINE_)
    p.pipe([(.92, 1.30, .22), (.95, 1.05, .20), (.93, .75, .21)], .012, STRAP_ * 1.5, 4)
    return p.done(.34, .30, dirt=.5)


def prop_stack():
    """A rack of trunks: every one with a number in chalk, and none of them fetched."""
    p = Kit('prop_stack', 92); rack(p, -1.24, 1.24, [(.16, -1.22, 1.22), (.92, -1.22, 1.22), (1.62, -1.22, 1.22)], .10, .74, (-1.20, 0, 1.20), top=2.12)
    for x, y, w, h, d, t, n in ((-.80, .172, .72, .56, .54, 0, '116'), (-.02 + .30, .172, .50, .40, .50, 3, None), (.84, .172, .62, .60, .54, 1, '9'), (-.86, .932, .60, .42, .48, 4, None), (-.26, .932, .46, .50, .46, 5, '230'), (.62, .932, .90, .38, .52, 2, '45'), (-.66, 1.632, .84, .32, .46, 7, '71'), (.36, 1.632, .56, .26, .42, 0, None), (.92, 1.632, .44, .38, .40, 6, None)): case_(p, x, y, .42 + rng.uniform(-.02, .04), w, h, d, rng.uniform(-3, 3), CASES[t], 1 + (w > .58), number=n, slats=w > .7)
    hatbox(p, .36, 1.896, .42, .15, .18, CASES[7] * 1.5); case_(p, .29, .576, .43, .42, .16, .36, -6, CASES[4], 1); case_(p, -.62, 1.956, .42, .48, .15, .34, 9, CASES[1], 1)
    return p.done(.34, .30, dirt=.5)


def tool_rack():
    """A board with brass pegs: belts by length, a coil of cord, a bunch of tags, two hooks for lifting trunks."""
    p = Kit('tool_rack', 93); Z = .075
    p.sweep(rect(2.30, .22, 0, 1.86), [(0, .01), (0, Z - .008, .9), (-.010, Z, 1.4)], WOOD_ * 1.1, cap=1.0); p.sweep(rect(2.30, .10, 0, .52), [(0, .01), (0, .045, .9), (-.008, .052, 1.4)], WOOD_, cap=1.0)
    for s in (-1, 1): p.block(.07, 1.62, .035, s * 1.05, 1.20, .035, WOOD_ * .9, 'B')
    for k in range(8):
        x = -.98 + k * .235; p.mat = 'brass'; p.pipe([(x, 1.86, Z), (x, 1.875, Z + .085)], .012, BRASSY, 5); p.stud(x, 1.878, Z + .085, .020, BRASSY * 1.3, .5); p.mat = 'walnut'
        long, tone, w = (1.22, .92, 1.34, 1.05, .78, 1.28, .98, 1.16)[k], STRAP_ * rng.uniform(.9, 2.2), .052
        for e, q in ((-1, long), (1, long * .82)):   # it hangs over the peg, one end longer than the other
            pts = [(x, 1.886, Z + .055), (x + e * .022, 1.80, Z + .052), (x + e * .030 + .012 * math.sin(k), 1.80 - q * .5, Z + .045), (x + e * .026 + .02 * math.sin(k * 2), 1.86 - q, Z + .042)]
            for (a, b, c), (d_, e_, f_) in zip(pts, pts[1:]):
                p.face([(d_ - w / 2, e_, f_), (d_ + w / 2, e_, f_), (a + w / 2, b, c), (a - w / 2, b, c)], [tone * f for f in (.85, .95, 1.2, 1.1)])
            a, b, c = pts[-1]
            if e < 0: p.mat = 'brass'; ring_ = [(a - .032, b - .055, c), (a + .032, b - .055, c), (a + .032, b, c), (a - .032, b, c)]; p.pipe(ring_ + ring_[:2], .0065, BRASSY * 1.2, 4); p.pipe([(a, b, c + .004), (a, b - .058, c + .006)], .004, BRASSY, 3); p.mat = 'walnut'
            else: [quad(p, a - .004, a + .004, b + .05 + i * .05, b + .058 + i * .05, c + .006, BLACK * .4, False) for i in range(4)]
    for k in range(3): p.pipe([(.98 + (.12 + .008 * k) * math.sin(a), 1.62 + .19 * math.cos(a), Z + .05 + .022 * k) for a in (q / 10 * math.tau for q in range(11))], .013, rgb('#9a8458') * (1 - .1 * k), 4)
    p.pipe([(.98, 1.86, Z), (.98, 1.84, Z + .12)], .012, BRASSY, 5)
    for k in range(7): tag(p, -1.17 + .012 * k, 1.72, Z + .012 + .004 * k, -24 + 8 * k, 1.3)
    for x in (-.30, .30): p.pipe([(x, .54, .055), (x, .50, .11), (x, .40, .12), (x + .02, .30, .12), (x + .075, .28, .12), (x + .095, .34, .12)], lambda t: .013 * (1.1 - .5 * t), STEEL_ * 1.2, 5); p.pipe([(x - .07, .545, .075), (x + .07, .545, .075)], .015, WOOD_ * 1.4, 5)
    for x, n in ((-.72, '40'), (-.02, '60'), (.60, '90')): chalk(p, n, x, 1.925, Z + .001, .060, CHALK, .13)
    return p.done(.26, .32, dirt=.5)


def powder_box():
    """The scales. Whoever was weighed last weighed too much; the pointer has stayed there."""
    p = Kit('powder_box', 94)
    p.sweep(rect(1.02, .20, -.10, .10), [(-.01, .16), (0, .17, .9), (0, .85, 1.0), (-.01, .86, 1.3)], IRON_ * 1.3, cap=1.0)
    with p.stand(-.10, 0, .51): p.sweep(rect(.98, .66), [(0, .19, .8), (0, .225, 1.0), (-.012, .235, 1.5)], WOOD_ * 1.1, cap=1.1)
    for k in range(5): quad_top(p, -.57 + k * .195, -.565 + k * .195, .19, .83, .2362, BLACK * .5)
    p.block(.12, 1.52, .12, .62, .76, .34, IRON_ * 1.4, 'D'); p.block(.26, .06, .30, .62, .03, .34, IRON_ * 1.2, 'D')
    with p.moved((.62, 1.66, .34)):
        p.turn([(0, -.07, .8), (.235, -.07, .7), (.250, -.05, 1.1), (.250, .05, .9), (.235, .068, 1.5), (.215, .066, 1.0), (.212, .052, .5), (0, .052, 1.0)], IRON_ * 1.6, 22); p.face([(.210 * math.cos(a), .210 * math.sin(a), .0535) for a in (k / 22 * math.tau for k in range(22))], CHALK * 1.05, False)
        for k in range(25): a = math.radians(225 - k * 11.25); l = .165 if k % 4 else .145; c, s = math.cos(a), math.sin(a); p.face([(l * c + .0025 * s, l * s - .0025 * c, .0545), (.198 * c + .0025 * s, .198 * s - .0025 * c, .0545), (.198 * c - .0025 * s, .198 * s + .0025 * c, .0545), (l * c - .0025 * s, l * s + .0025 * c, .0545)], BLACK, False)
        a = math.radians(-34); c, s = math.cos(a), math.sin(a); p.face([(-.04 * c + .008 * s, -.04 * s - .008 * c, .058), (.175 * c, .175 * s, .058), (-.04 * c - .008 * s, -.04 * s + .008 * c, .058)], LINE_ * 1.2, False); p.stud(0, 0, .057, .016, BRASSY, .8)
    case_(p, -.14, .237, .50, .78, .50, .48, 4, CASES[3], 2, number='160', slats=True); case_(p, -.20, .741, .50, .50, .17, .36, -9, CASES[0], 1); hatbox(p, -.86, 0, .36, .17, .24, CASES[7] * 1.4); case_(p, 1.02, 0, .30, .34, .46, .18, -14, CASES[4], 1, grip='T')
    return p.done(.30, .32, dirt=.5)


def quad_top(p, x0, x1, z0, z1, y, tone): p.face([(x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0)], tone, False)


def rock_heap():
    """What nobody came for: thrown together against the wall, an umbrella and a stick in between."""
    p = Kit('rock_heap', 95)
    for x, y, z, w, h, d, t, a, r in ((-.70, 0, .34, .80, .44, .50, 2, 5, (0, 0)), (.12, 0, .32, .74, .50, .48, 0, -7, (0, 0)), (.88, 0, .34, .62, .36, .46, 1, 12, (0, 0)), (-.40, 0, .74, .56, .20, .24, 4, -16, (0, 0)), (.50, 0, .74, .50, .17, .26, 5, 10, (0, 0)), (-.84, .446, .34, .56, .30, .42, 3, -12, (0, 0)), (-.22, .50, .32, .60, .24, .42, 6, 9, (0, -8)), (.40, .508, .32, .58, .34, .40, 7, -5, (0, 0)), (.98, .366, .34, .46, .24, .36, 3, -18, (0, 0)), (-.56, .76, .32, .52, .20, .36, 1, 14, (0, 6)), (.18, .86, .30, .62, .22, .38, 4, -13, (0, 0)), (.24, 1.086, .30, .40, .15, .30, 0, 20, (0, 0))): case_(p, x, y, z, w, h, d, a, CASES[t], 1 + (w > .6), number=('12', None, None, '340', None, None)[int(abs(x) * 10) % 6], rot=r)
    hatbox(p, -.76, .97, .32, .14, .18, CASES[7] * 1.5); hatbox(p, 1.06, .61, .33, .13, .17, CHALK * .75, DADO)
    with p.stand(.72, .02, .66, (-24, 0, 14)): p.turn([(.008, 0), (.036, .20, .9), (.044, .55, 1.1), (.016, .70, .8)], BLACK * 3, 8); p.pipe([(0, 0, .68), (0, 0, .86), (.03, 0, .90), (.07, 0, .87)], .011, WOOD_ * 1.4, 5)
    p.pipe([(-1.10, .02, .62), (-1.02, .55, .40), (-.96, .98, .22)], .012, WOOD_ * 1.2, 5)
    p.pipe([(-.40, .20, .87), (-.30, .06, .885), (-.10, .012, .88), (.10, .012, .84)], .010, STRAP_ * 1.6, 4)
    return p.done(.34, .30, dirt=.5)


def mushrooms():
    """The porters' lamps on their shelf, wicks turned down. One is still burning; somebody is still on duty."""
    p = Kit('mushrooms', 96)
    for y, w in ((.62, 2.10), (1.28, 1.80)):
        p.sweep(rect(w, .035, 0, y), [(0, .02), (0, .36, .9), (-.006, .368, 1.4)], WOOD_ * 1.1, cap=1.1)
        for x in (-w * .38, w * .38): p.pipe([(x, y - .26, .03), (x, y - .04, .30)], .013, IRON_ * 1.4, 5); p.block(.04, .30, .012, x, y - .14, .012, IRON_ * 1.3, 'B')
    def hand_lamp(x, y, z, lit, tone, turn=0, n=7):
        with p.stand(x, y, z, (0, turn, 0)):
            p.turn([(.085, 0, .7), (.090, .020, 1.2), (.086, .075, 1.0), (.050, .100, 1.3)], tone, n)
            if lit: p.mat = 'glow-lamp'
            p.turn([(.046, .098), (.064, .150), (.062, .215), (.044, .255)], PAGE if lit else rgb('#7e8a88') * .55, n); p.mat = 'walnut'
            p.turn([(.080, .250, .8), (.072, .275, 1.4), (.040, .300, 1.0), (.044, .325, 1.3), (0, .335, 1.4)], tone * .9, n)
            for a in (-1.2, .4, 2.4): p.pipe([(.075 * math.cos(a), .075 * math.sin(a), .09), (.078 * math.cos(a), .078 * math.sin(a), .258)], .0045, STEEL_, 3)
            p.pipe([(-.078, 0, .255), (-.095, 0, .36), (-.05, 0, .425), (.05, 0, .425), (.095, 0, .36), (.078, 0, .255)], .006, STEEL_ * 1.1, 3)
    k = 0
    for y, xs in ((.639, (-.80, -.20, .86)), (1.299, (-.60, -.10, .30, .66))):
        for x in xs: hand_lamp(x, y, .20 + .015 * (k % 2), (y > 1 and x == .30), (LINE_ * 1.1, DADO * 1.6, BRASSY * .8)[k % 3], rng.uniform(-30, 30)); k += 1
    for k, x in enumerate((-.60, -.10, .30, .66)): p.sweep(rect(.11, .06, x, 1.28), [(0, .366), (-.003, .371, 1.3)], CHALK, cap=1); chalk(p, str(k + 1), x, 1.28, .3722, .042, BLACK, .16, loose=0)
    with p.stand(.55, .639, .20): p.turn([(.075, 0, .7), (.080, .12, 1.0), (.050, .15, 1.2), (.020, .17, 1.0), (.018, .20, 1.3), (0, .205, 1.4)], STEEL_ * .9, 9)   # the oil
    p.pipe([(.61, .72, .20), (.68, .80, .20), (.72, .84, .20)], .008, STEEL_, 4)
    case_(p, -.55, 0, .30, .74, .34, .42, 3, CASES[2], 2, number='11'); case_(p, .50, 0, .28, .50, .28, .36, -6, CASES[6], 1)
    return p.done(.28, .34, [((.30, 1.48, .24), v.WARM, 1.7, .75)], dirt=.45)


def bucket_winch():
    """A hoist: an iron crane on the wall, a chain, and a trunk that has been hanging in its sling since the bell rang."""
    p = Kit('bucket_winch', 97); I = IRON_ * 1.4; x = -.42
    p.block(.16, 2.75, .05, x, 1.52, .030, I * .9, 'B')
    for y in (.30, 1.0, 1.9, 2.72): p.stud(x - .05, y, .055, .016, STEEL_ * 1.5); p.stud(x + .05, y, .055, .016, STEEL_ * 1.5)
    p.pipe([(x, .34, .10), (x, 2.70, .10)], .030, I, 7); [p.block(.12, .09, .12, x, y, .09, I * 1.1, 'B') for y in (.42, 2.62)]
    p.pipe([(x, 2.55, .10), (.10, 2.62, .44), (.46, 2.66, .52)], .028, I * 1.1, 6); p.pipe([(x, 1.62, .10), (-.12, 2.15, .32), (.16, 2.60, .45)], .020, I, 5)
    with p.moved((.46, 2.62, .52), (0, 0, 0)): p.turn([(.085, -.022, .7), (.092, -.018, 1.2), (.072, 0, .8), (.092, .018, 1.2), (.085, .022, 1.4), (0, .026, 1.1)], STEEL_ * .9, 12)
    mine.chain(p, [(.55, 2.60, .52), (.55, 1.86, .52)], .072, STEEL_ * .85, .0095); p.pipe([(.55, 1.88, .52), (.55, 1.80, .52), (.585, 1.755, .52), (.625, 1.78, .52), (.622, 1.83, .52)], lambda t: .015 * (1.1 - .5 * t), STEEL_, 5)
    for s in (-1, 1):
        for z in (.33, .71): p.pipe([(.565, 1.77, .52), (.565 + s * .30, 1.40, z), (.565 + s * .335, 1.02, z)], .010, STRAP_ * 1.5, 4)
    case_(p, .565, .98, .52, .70, .40, .38, -3, CASES[1], 2, number='77', slats=True)
    with p.moved((x, 1.18, .19), (0, 0, 0)): p.turn([(0, -.05, 1), (.15, -.05, .9), (.156, -.035, 1.3), (.085, -.03, .9), (.085, .03, .9), (.156, .035, 1.2), (.15, .05, 1.5), (0, .05, 1.1)], I * 1.1, 14)
    for k in range(3): p.pipe([(x + .095 * math.cos(a), 1.18 + .095 * math.sin(a), .170 + k * .018) for a in (q / 9 * math.tau for q in range(10))], .010, STEEL_ * .8, 3)
    p.pipe([(x, 1.18, .24), (x, 1.18, .30), (x + .16, 1.05, .32), (x + .16, 1.05, .43)], .015, STEEL_ * 1.1, 5); p.pipe([(x + .16, 1.05, .33), (x + .16, 1.05, .45)], .024, WOOD_ * 1.4, 6)
    p.pipe([(x + .09, 1.20, .18), (x + .16, 1.9, .20), (.10, 2.66, .46), (.40, 2.70, .52)], .006, STEEL_ * .8, 3)
    case_(p, .62, 0, .48, .80, .30, .50, 4, CASES[2], 2); case_(p, -.98, 0, .34, .40, .52, .22, 12, CASES[4], 1, grip='T', number='3')
    return p.done(.30, .32, dirt=.5)


def root_curtain():
    """Garment bags on a rail under the vault. They were to be brought up at once. All of them hang still but one."""
    p = Kit('root_curtain', 98); y = 3.92
    p.pipe([(-1.24, y, .34), (1.24, y, .34)], .018, STEEL_ * 1.1, 6)
    for x in (-1.05, 0, 1.05): p.pipe([(x, 4.70, .06), (x, 4.30, .16), (x, y + .02, .34)], .014, IRON_ * 1.4, 5); p.block(.09, .16, .03, x, 4.70, .02, IRON_ * 1.3, 'B')
    for k, (x, long, w, tone, turn) in enumerate(((-1.02, 1.42, .30, rgb('#5b5140'), 20), (-.70, 1.66, .34, rgb('#2c3a33'), -12), (-.33, 1.30, .28, CHALK * .75, 16), (.02, 1.72, .34, rgb('#4a2320'), 6), (.40, 1.50, .32, rgb('#27324a'), -22), (.76, 1.24, .26, rgb('#6e6045'), 14), (1.06, 1.60, .28, rgb('#33302c'), -8))):
        with p.moved((x, y, .34), (0, 55 + turn, 5 if k == 3 else 0)):
            p.pipe([(0, .018, 0), (.022, .036, 0), (.030, .010, 0), (0, -.025, 0), (0, -.07, 0)], .006, BRASSY, 4); rows, m = [], 10
            for t, a, b in ((0, .16, .02), (.045, .75, .05), (.10, 1.0, .068), (.40, .98, .075), (.72, 1.03, .080), (.97, 1.10, .085), (1.0, 1.04, .070)):
                rows.append([(w * a / 2 * math.cos(q) * (1 + .05 * math.sin(3 * q + k)), -.07 - long * t, b * math.sin(q) * (1 + .22 * math.sin(5 * q + t * 3 + k))) for q in (j / m * math.tau for j in range(m + 1))])
            rows = rows[::-1]; p.grid(rows, lambda i, j: tone * (.70 + .42 * abs(math.sin(j * 1.9 + k)) + .05 * i), flip=True)
            p.face([rows[0][j] for j in range(m)], tone * .3); quad(p, -.004, .004, -.07 - long * .95, -.16, .0885, BLACK * .4, False); tag(p, .05, -.34, .092, 7, 1.4)
    return p.done(.30, .34, dirt=.45)


# ---------------------------------------------------------------- export, checks, two halls
MAKERS = [panel_, lambda: panel_('panel_worn', True), post, v.cornice_, v.beam_, ceiling_, v.divider, v.divider_b, screen, v.column_, track, lamp_hang, lamp_wall, door_a, door_b, door_open, opening, centre, hearth, debris, ore_cart, prop_stack, tool_rack, powder_box, rock_heap, mushrooms, bucket_winch, root_curtain]
SHOTS_ = {'entrance': ('hall', (.3, 1.7, -.9), (0, 1.95, -12), 68), 'left': ('hall', (1.7, 1.7, -7.4), (-5.2, 1.6, -10.6), 68), 'right': ('hall', (-1.9, 1.7, -7.2), (5.2, 1.6, -5.4), 68), 'back': ('hall', (-.5, 1.7, -21.4), (.3, 1.9, -9), 68),
          'dividers': ('wide', (40.4, 1.7, -.9), (40, 2.0, -12), 68), 'middle': ('wide', (42.4, 1.7, -7.3), (38.8, 1.35, -12.6), 70), 'counter': ('wide', (37.4, 1.7, -10.2), (33.6, 1.85, -11.5), 74), 'columns': ('wide', (39.0, 1.7, -11.0), (41.6, 2.0, -19), 70), 'things': ('pieces', (90, 1.6, 17), (90, 1.75, 0), 13)}


def scenes(count):
    scene = bpy.context.scene
    for mat in list(bpy.data.materials):
        nodes, links = mat.node_tree.nodes, mat.node_tree.links; shader = nodes['Principled BSDF']
        if mat.name.startswith('glow'): shader.inputs['Emission Strength'].default_value = 6; continue
        col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'; links.new(col.outputs['Color'], shader.inputs['Base Color'])
    wall, ground, roof = plain('white wall', '#8d8676', .9), plain('flags', '#57514a', .9), plain('dark', '#3a362f', .9); groups = {}
    for key_, (ox, W_, L_, how) in mine.HALLS.items():
        g = groups[key_] = group(key_); before = set(g.objects); shell_of_room(g, W_, L_, wall, ground, roof)
        for o in set(g.objects) - before: o.location.x = ox
        used = mine.hallplan(W_, L_, **how)
        for name, x, z, turn, sx, sz, y in used: put(name, ox + x, z, turn, sx, y, g).scale.y = sz
        kinds = {n for n, *_ in used}; print(f'CHECK {key_}: {len(used)} placements, {sum(count[n][0] for n, *_ in used)} triangles, {sum(count[k][1] for k in kinds)} draw calls with every part instanced')
        for name, x, z, turn, sx, sz, y in used:
            a = math.radians(turn); u, w = math.sin(a), math.cos(a)
            if name == 'lamp_wall': light(g, ox + x + u * .36, 2.75, z + w * .36, 55, '#ffc486', .08)
            if name == 'lamp_hang': light(g, ox + x, 3.32, z, 300, '#ffd09a', .12)
            if name == 'mushrooms': light(g, ox + x + u * .55, 1.55, z + w * .55, 22, '#ffb866', .1, False)
            if name == 'hearth': light(g, ox + x + u * .85, 1.75, z + w * .85, 30, '#ffb866', .2, False)
        for z in (-1.6, -L_ / 2, -L_ + 1.6): light(g, ox, 2.9, z, 40, '#ffd2a0', .4, False)
    show = groups['pieces'] = group('pieces'); x = 90 - 11.2
    for name in ('ore_cart', 'prop_stack', 'tool_rack', 'powder_box', 'rock_heap', 'mushrooms', 'bucket_winch', 'root_curtain'): x += 1.4; put(name, x, 0, 0, 1, 0, show); x += 1.4
    flat('flags', [(76, 0, 4), (104, 0, 4), (104, 0, -.02), (76, 0, -.02)], ground, show); flat('back', [(76, 0, -.02), (104, 0, -.02), (104, 5, -.02), (76, 5, -.02)], wall, show)
    for q in (82, 90, 98): light(show, q, 4.6, 5, 420, '#ffe6c4', .5, False)
    for name in NAMES: bpy.data.objects.remove(bpy.data.objects[name])
    world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
    world.node_tree.nodes['Background'].inputs[0].default_value = (.30, .26, .22, 1); world.node_tree.nodes['Background'].inputs[1].default_value = .30
    cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = 10; scene.cycles.use_denoising = True; scene.cycles.max_bounces = 3
    scene.view_settings.view_transform = 'AgX'; scene.render.image_settings.file_format = 'PNG'; cam.data.sensor_fit = 'VERTICAL'
    return scene, cam, groups


def pictures(scene, cam, groups):
    for name in os.environ.get('SHOTS', ','.join(SHOTS_)).split(','):
        if name not in SHOTS_: continue
        room, at, aim_, angle = SHOTS_[name]
        for key_, g in groups.items(): g.hide_render = key_ != room
        cam.location = (at[0], -at[2], at[1]); cam.rotation_euler = (Vector((aim_[0], -aim_[2], aim_[1])) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.angle = math.radians(angle)
        scene.render.resolution_x, scene.render.resolution_y = (1500, 330) if name == 'things' else (720, 405)
        scene.render.filepath = os.path.join(ROOT, 'pictures', f'luggage-{name}.png'); bpy.ops.render.render(write_still=True); print('PICTURE', name)
    for g in groups.values(): g.hide_render = False


def arches():
    """The dividing walls are the arches of the vaults: narrower toward the top than the square openings of the mine."""
    raw, head, data = hall.read(GLB)
    for node in head['nodes']:
        if not node['name'].startswith('divider'): continue
        q = head['meshes'][node['mesh']]['primitives'][0]; t = data(q['attributes']['POSITION'])[data(q['indices']).ravel().astype(int)].reshape(-1, 3, 3).astype(float)
        pts = np.concatenate([t[:, 0] * a + t[:, 1] * b + t[:, 2] * (1 - a - b) for a in np.linspace(0, 1, 9) for b in np.linspace(0, 1 - a, 9)])
        print(f"CHECK {node['name']}: free to |x| = {np.abs(pts[(pts[:, 1] > .2) & (pts[:, 1] < 1.9)][:, 0]).min():.2f} below 1.9 m, {np.abs(pts[(pts[:, 1] > .2) & (pts[:, 1] < 2.6)][:, 0]).min():.2f} below 2.6 m, {pts[np.abs(pts[:, 0]) < .3][:, 1].min():.2f} m high in the middle (as in vault.glb)")


def main():
    start(7); white = '#ffffff'
    library.MATS = {'walnut': material('walnut', white, .78), 'brass': material('brass', white, .36, .45), 'glow-lamp': material('glow-lamp', '#ffcf88', .5, emit='#ffc070')}
    for name, make in zip(NAMES, MAKERS):
        obj = make()
        if obj.name != name: raise SystemExit(f'{obj.name} should be {name}')
        mine.snap(obj)
    bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False,
                              export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    v.pack(GLB); count = mine.inspect(); arches()
    if os.environ.get('SHOTS') == 'none': return
    got = scenes(count); os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True); bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'luggage-kit.blend'), compress=True); pictures(*got)


if __name__ == '__main__':
    main()
