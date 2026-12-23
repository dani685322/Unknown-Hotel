"""The Time Office, where the race of the Back Stairs ends. Run with

    blender --background --factory-startup --threads 2 --python blender/timeoffice_room.py

Writes src/assets/rooms/timeoffice.glb, timeoffice-layout.json and scenes/timeoffice.blend. PLAN_ONLY=1 checks the plan alone.
Built from the functions of backhall_room.py, turned round: there the floor closes in, here it opens. Nothing is out of its place.

Forty-nine numbered tags hang on the green board, one hook is empty: number 7. The clock stopped at seven minutes past six.
"""
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backhall_room as hall_
from backhall_room import *

W, L, H = 10.0, 10.0, 4.0
SPRING, FLAT = 3.10, 1.95                  # where the ceiling leaves the walls; half width of its flat middle
BOOTH = (2.55, 2.75, 6.45)                 # front of the counter (x), and from where to where it goes
WINDOW = (-3.25, 2.12, 1.90, 1.42)         # middle, sill, width, height
TAGS = 4.55                                # the middle of the board with the tags
DAWN = np.array([.80, .95, 1.10])


def cove(x): return H - .004 if abs(x) <= FLAT else SPRING + (H - .004 - SPRING) * math.sqrt(max(0, 1 - ((abs(x) - FLAT) / (W / 2 - FLAT)) ** 2))


def ceiling():
    """Limewashed and round at the sides like the inside of a lid; a plain moulding, one rose."""
    p = Kit('ceiling', 21); side = [W / 2 - (W / 2 - FLAT) * (1 - math.cos(k / 7 * PI / 2)) if k < 7 else FLAT for k in range(8)]; side = [W / 2 - (W / 2 - FLAT) * math.sin(k / 7 * PI / 2) for k in range(8)]
    xs = [-x for x in side] + [0] + side[::-1]; rows = [L * k / 6 for k in range(7)]
    def tone(j, i): x, d = xs[i], rows[j]; return LIME * (.62 + .25 * (1 - abs(x) / 5)) * (1 + .14 * fuzz(x * .4, d * .4, 2)) * (.86 if d in (0, L) else 1)
    p.grid([[(x, cove(x), -d) for x in xs] for d in rows], tone, False, True)
    for s in (-1, 1):   # cornice where the lid begins
        with p.moved((s * W / 2, 0, -L / 2), (0, -s * 90, 0)): p.run([(0, SPRING - .16, .7), (.025, SPRING - .14, 1.1), (.030, SPRING - .06, .9), (.075, SPRING - .02, 1.4), (.085, SPRING + .02, 1.6), (.03, SPRING + .05, 1.2)], -L / 2, L / 2, OAK * 1.3)
    for s in (-1, 1): p.block(.07, .032, L - 1.6, s * 1.70, H - .020, -L / 2, LIME * .95, 'T'); p.block(3.33, .032, .07, 0, H - .020, -L / 2 + s * (L / 2 - .835), LIME * .95, 'TLR')
    with p.moved((0, H - .004, -L / 2), (90, 0, 0)):
        p.turn([(.62, 0, .8), (.64, .020, 1.2), (.58, .040, 1.3), (.50, .026, .9), (.46, .040, 1.2), (.20, .050, 1.0), (.15, .085, 1.3), (0, .10, 1.2)], LIME * .95, 24)
        for k in range(12): a = k * PI / 6; p.face([(math.cos(a + u) * r, math.sin(a + u) * r, z) for u, r, z in ((0, .20, .054), (.17, .33, .050), (0, .45, .048), (-.17, .33, .050))], LIME * 1.35, False)
    return p.done(.6, .4, dirt=.3)


def day():
    """The morning behind the last door."""
    p = Kit('day', 22); p.mat = 'glow-day'; quad(p, -1.5, 1.5, 0, 3.6, 0, PAGE, False); return p.done(.1, 1, dirt=0)


def porch():
    """Closes the gap between the door and the morning, so that no edge of the plane can be seen. Same light, outside of the room."""
    p = Kit('porch', 29); p.mat = 'glow-day'; a, b, x = -.02, -.82, 1.5
    p.face([(-x, .002, a), (x, .002, a), (x, .002, b), (-x, .002, b)], PAGE, False); p.face([(-x, 3.59, b), (x, 3.59, b), (x, 3.59, a), (-x, 3.59, a)], PAGE, False)
    p.face([(-x, 0, a), (-x, 0, b), (-x, 3.6, b), (-x, 3.6, a)], PAGE, False); p.face([(x, 0, b), (x, 0, a), (x, 3.6, a), (x, 3.6, b)], PAGE, False)
    return p.done(.1, 1, dirt=0)


def entry_wall():
    p = Kit('entry_wall', 23); end_wall(p, W, H, 7, [(-5, -1.2), (1.2, 5)], True)
    return p.done(.30, .32, dirt=.3)


def window(p):
    """High up: the first grey light."""
    x, y, w, h = WINDOW; pane = arch(w, h, x, y, 10, .42); old = p.mat
    p.mat = 'glow-dawn'; p.face([(a, b, .020) for a, b in pane], PAGE, False); p.mat = old; t = OAK * 1.3; roof = rgb('#2b343c')   # the roofs over the way, nobody up yet
    for z, tone, line in ((.0215, roof * 1.7, ((-.95, .36), (-.82, .36), (-.66, .50), (-.50, .36), (-.42, .36), (-.42, .56), (-.33, .56), (-.33, .36), (-.12, .36), (.08, .55), (.28, .36), (.50, .36), (.50, .47), (.57, .47), (.57, .36), (.95, .36))), (.023, roof * .8, ((-.95, .22), (-.74, .22), (-.74, .40), (-.65, .40), (-.65, .22), (-.30, .22), (-.30, .13), (.22, .13), (.44, .31), (.62, .16), (.70, .16), (.70, .44), (.80, .44), (.80, .16), (.95, .16)))):
        for (a, b), (c, d) in zip(line, line[1:]):
            if c > a: p.face([(x + a, y, z), (x + c, y, z), (x + c, y + d, z), (x + a, y + b, z)], tone, False)
    p.sweep(pane, [(.15, .0, .6), (.15, .060, .9), (.12, .085, 1.5), (.05, .070, 1.1), (.03, .080, 1.5), (0, .070, 1.2), (0, .020, .8)], t)
    for u in (-w / 6, w / 6): p.block(.040, h - (.05 if abs(u) < .5 else .1), .035, x + u, y + h / 2 - .02, .040, t * .9, 'BTD')
    for v in (.46, .92): p.block(w, .034, .035, x, y + v, .042, t * .9, 'BLR')
    p.block(w + .44, .055, .24, x, y - .06, .12, t * 1.1, 'B'); p.block(w + .30, .07, .16, x, y - .12, .08, t * .8, 'B')
    p.mat = 'brass'; u = x + w / 6; p.pipe([(u, y + .44, .055), (u, y + .44, .095), (u + .012, y + .27, .105)], .012, GOLD, 5); p.mat = 'walnut'
    # one geranium, watered
    with p.stand(x - .62, y - .032, .135):
        p.turn([(.062, 0, .7), (.080, .10, 1.0), (.092, .105, 1.3), (.092, .14, 1.2), (.076, .142, .9), (0, .125, .4)], CLAY * .9, 10); leaf = rgb('#3f6a3c')
        for k in range(13):
            a, r, z = k * 2.4, .035 + .017 * (k % 5), .20 + .018 * k; q = (r * 1.4 * math.cos(a), r * .85 * math.sin(a), z); p.pipe([(0, 0, .12), (q[0] * .5, q[1] * .5, z - .03), q], .0045, leaf * .7, 3)
            with p.moved(q, (22 * math.sin(a), -22 * math.cos(a), 0)): p.face([(.052 * math.cos(b) * (1 + .12 * (j % 2)), .052 * math.sin(b) * (1 + .12 * (j % 2)), 0) for j, b in ((j, j / 8 * math.tau) for j in range(8))], leaf * rng.uniform(.8, 1.4), False)
        for q in ((.03, .02, .47), (-.05, -.03, .43)):
            p.pipe([(0, 0, .15), q], .004, leaf * .7, 3)
            for k in range(6): a = k * 1.05; p.stud(q[0] + .020 * math.cos(a), q[1] + .020 * math.sin(a), q[2] + .008 * (k % 2), .017, RED * 1.9, .8)


def stopped_clock(p, x, y, r):
    """Seven minutes past six, for a long time now."""
    ring = disc_at(x, y, r * 1.34, 24); p.sweep(ring, [(0, 0, .6), (0, .075, .9), (-.03, .105, 1.5), (-.07, .100, 1.1), (-.10, .080, .8)], OAK * 1.4, cap=.8); dial(p, x, y, .092, r, 6, 7)
    p.sweep(rect(.16, .20, x, y - r * 1.34 - .06), [(0, 0), (0, .060), (-.012, .072, 1.5)], OAK * 1.3, cap=1.0); p.mat = 'brass'; p.stud(x, y - r * 1.34 - .07, .072, .022, GOLD, .6); p.mat = 'walnut'


def exit_wall():
    p = Kit('exit_wall', 24); end_wall(p, W, H, 7, [(-5, -1.2), (1.2, 5)], True); window(p); stopped_clock(p, 4.0, 2.42, .37)
    return p.done(.30, .32, [((WINDOW[0], WINDOW[1] + .5, .9), DAWN, .45, 1.9)], dirt=.3)


def tag(p, x, y, z, text, turn):
    """Brass, as large as a hand, with a number."""
    p.mat = 'brass'; p.pipe([(x, y + .014, z - .03), (x, y, z + .010), (x, y + .018, z + .026)], .0065, GOLD, 4)
    if text is None: return
    with p.moved((x, y, z), (0, 0, turn)):
        out = [(u * 1.3, v * 1.3) for u, v in ((-.062, -.205), (.062, -.205), (.074, -.190), (.074, -.075), (.026, -.018), (-.026, -.018), (-.074, -.075), (-.074, -.190))]
        p.sweep(out, [(0, 0, .6), (0, .006, .9), (-.006, .010, 1.9)], GOLD * rng.uniform(.80, 1.0), cap=1.0); p.face([(a, b - .040, .0108) for a, b in disc_at(0, 0, .010, 6)], BLACK, False); p.mat = 'walnut'
        number(p, text, 0, -.172, .0112, .092, BLACK * 1.2)


def tagboard():
    """Fifty hooks on green cloth. Forty-nine people have gone home; the tag that is not there has left its shape in the dust."""
    p = Kit('tagboard', 25); w, h, y = 4.06, 1.96, 1.93; dx, dy = .385, .345; t = OAK * 1.3
    p.sweep(rect(w, h, 0, y), [(0, 0), (0, .070, .9), (-.018, .092, 1.6), (-.070, .080, 1.1), (-.085, .088, 1.5), (-.095, .040, .7)], t)
    sheet(p, -w / 2 + .09, w / 2 - .09, y - h / 2 + .09, y + h / 2 - .09, .040, 12, 6, lambda u, v: BAIZE * (1.0 + .22 * v) * (1 + .10 * math.sin(u * 40)), True)
    p.wrap([(-.02, y + h / 2), (.03, y + h / 2 + .02, .9), (.05, y + h / 2 + .06, 1.5), (0, y + h / 2 + .075, 1.3)], w, .085, t, top=1.1)
    for j in range(5):
        for i in range(10):
            n = j * 10 + i + 1; a, b = (i - 4.5) * dx, y + (2 - j) * dy + .125
            if n == 7:
                p.mat = 'walnut'; p.face([(a + u * 1.3, b + v * 1.3 - .004, .043) for u, v in ((-.066, -.212), (.066, -.212), (.080, -.192), (.080, -.075), (.028, -.014), (-.028, -.014), (-.080, -.075), (-.080, -.192))], BAIZE * 2.5, False)
            tag(p, a, b, .052, None if n == 7 else f'{n:02d}', rng.uniform(-.8, .8))
    p.mat = 'walnut'
    # a long bench under it; nobody has left anything on it
    bw = 3.5; p.block(bw, .045, .40, 0, .445, .235, OAK * 1.5, ''); p.block(bw - .3, .09, .030, 0, .37, .40, OAK * 1.2, 'B')
    for x in (-1.55, 0, 1.55):
        p.sweep([(x - .15 + .15 - .035, .02), (x + .035, .02), (x + .035, .42), (x - .035, .42)], [(0, .06), (0, .39, 1.0), (-.006, .398, 1.4)], OAK * 1.2, cap=1.0); p.block(.10, .05, .40, x, .025, .235, OAK, 'D')
    p.block(bw - .2, .05, .030, 0, .16, .23, OAK * 1.1, '')
    return p.done(.24, .34, dirt=.3)


def booth():
    """The clerk's place: an oak counter, a brass grille and the one warm lamp behind it. Local: x along the wall, z out of it."""
    p = Kit('booth', 26); x0, d0, d1 = BOOTH; F, w = W / 2 - x0, d1 - d0; t = OAK * 1.35; a = w / 2; TOPY, HEAD = 1.10, 2.62; G = F - .16
    # counter front, three panels, foot, slab
    quad(p, -a, a, 0, TOPY, F - .06, t * .8); p.run([(F - .02, 0), (F - .02, .13, .9), (F - .035, .16, 1.5), (F - .06, .17, 1.2)], -a, a, DARK * 1.3)
    m = 4
    for k in range(m): x = -a + (k + .5) * w / m; p.sweep(rect(w / m - .12, .70, x, .60), [(0, F - .06), (-.012, F - .030, 1.6), (-.040, F - .036, 1.1), (-.055, F - .056, .6), (-.10, F - .040, 1.35)], t, cap=1.12)
    p.run([(F - .06, TOPY - .07, .7), (F - .02, TOPY - .05, 1.1), (F + .02, TOPY - .015, .9), (F + .035, TOPY, 1.4), (F + .035, TOPY + .030, 1.5), (F + .020, TOPY + .045, 1.7)], -a - .02, a + .02, t * 1.1, 'LR'); p.face([(-a, TOPY + .045, F + .020), (a, TOPY + .045, F + .020), (a, TOPY + .045, F - .74), (-a, TOPY + .045, F - .74)], [t * 1.0, t * 1.0, t * 1.5, t * 1.5]); y0 = TOPY + .045
    # side walls of the booth
    for s in (-1, 1):
        with p.moved((s * a, 0, F / 2 - .03), (0, s * 90, 0)):   # local: x along the side, z outward
            b = F / 2 - .03; quad(p, -b, b, 0, HEAD, 0, t * .75); p.run([(.04, 0), (.04, .13, .9), (.025, .16, 1.5), (0, .17, 1.2)], -b, b, DARK * 1.3)
            for y, h in ((.62, .74), (1.82, 1.36)):
                for k in range(3): c = -b + (k + .5) * 2 * b / 3; p.sweep(rect(2 * b / 3 - .12, h, c, y), [(0, 0), (-.012, .028, 1.6), (-.040, .020, 1.1), (-.055, .002, .6), (-.10, .016, 1.35)], t, cap=1.1)
        q = s * a; p.face([(q - s * .03, 0, 0), (q - s * .03, 0, F - .06), (q - s * .03, HEAD, F - .06), (q - s * .03, HEAD, 0)][::s], t * .8)
    # posts and head
    for x in (-a + .045, -.42, .42, a - .045):
        p.block(.09, HEAD - y0, .10, x, (HEAD + y0) / 2, G, t * 1.05, 'TD')
        for y in (y0 + .05, HEAD - .07): p.block(.115, .06, .125, x, y, G, t * 1.3, 'TD')
    p.wrap([(0, HEAD - .02, .6), (0, HEAD + .07, .9), (.03, HEAD + .09, 1.4), (.03, HEAD + .12, .9), (.075, HEAD + .17, 1.4), (.085, HEAD + .20, 1.6), (-.05, HEAD + .23, 1.2)], w + .04, F - .06, t * 1.05)
    p.face([(-a - .02, HEAD - .02, F - .06), (-a - .02, HEAD - .02, F - .30), (a + .02, HEAD - .02, F - .30), (a + .02, HEAD - .02, F - .06)], t * .5); p.face([(a, HEAD - .02, F - .30), (-a, HEAD - .02, F - .30), (-a, HEAD + .23, F - .30), (a, HEAD + .23, F - .30)], t * .6)
    p.face([(-a - .03, HEAD + .23, F - .01), (a + .03, HEAD + .23, F - .01), (a + .03, HEAD + .23, F - .30), (-a - .03, HEAD + .23, F - .30)], t)
    # the grille: bars, a rail of rings, an opening to put a hand through
    p.mat = 'brass'; bar = GOLD * .95
    for u, v, gap in ((-a + .09, -.465, False), (-.375, .375, True), (.465, a - .09, False)):
        n = round((v - u) / .105); low = 1.58 if gap else y0
        for k in range(1, n): x = u + (v - u) * k / n; p.pipe([(x, low + (.12 * (1 - ((x - (u + v) / 2) / .375) ** 2) if gap else 0), G), (x, HEAD - .02, G)], .0085, bar, 4)
        for y, r in ((y0 + .10, .011), (HEAD - .26, .011), (HEAD - .11, .011)):
            if not (gap and y < 1.5): p.pipe([(u, y, G + .004), (v, y, G + .004)], r, bar * 1.1, 4)
        for k in range(n):
            x = u + (v - u) * (k + .5) / n; ring = [(x + .040 * math.cos(q), HEAD - .185 + .062 * math.sin(q), G + .006) for q in (j / 8 * math.tau for j in range(9))]; p.pipe(ring, .0065, bar * 1.2, 3)
        if gap: p.pipe([(x, 1.58 + .12 * (1 - (x / .375) ** 2), G + .004) for x in np.linspace(u, v, 9)], .014, bar * 1.2, 5); p.sweep(rect(.60, .055, 0, 1.92), [(0, G + .008), (-.004, G + .018, 1.5)], GOLD * 1.1, cap=1.0)
    p.mat = 'walnut'
    # behind it: pigeonholes with paper rolled and squared, on the wall
    quad(p, -a + .03, a - .03, 0, HEAD, .056, OAK * .75); sx, sy, sw, sh = 8, 4, .40, .30; ox, oy = -sw * sx / 2, 1.18; rr = random.Random(9)
    for i in range(sx + 1): p.block(.022, sh * sy + .03, .24, ox + i * sw, oy + sh * sy / 2, .13, t * 1.05, 'BTD')
    for j in range(sy + 1): p.block(sw * sx + .06, .022, .25, 0, oy + j * sh, .13, t * 1.15, 'BLR')
    for i in range(sx):
        for j in range(sy):
            if (i * 5 + j * 3) % 7 == 0: continue
            x, y = ox + (i + .5) * sw, oy + j * sh + .012; h = rr.choice((.05, .09, .14, .20)); c = (ENAMEL_ * rr.uniform(.8, 1.1), ENAMEL_ * .75, GREEN * 1.2, rgb('#6a3a2a'))[(i + 2 * j) % 4]; p.block(.29, h, .20, x, y + h / 2, .13, c, 'BD')
            if h > .1: quad(p, x - .05, x + .05, y + h * .35, y + h * .65, .232, ENAMEL_ * 1.1, False)
    p.block(w - .1, .05, .55, 0, .92, .30, t, 'B')
    # on the counter: a shut ledger, a pen in its tray, tea that is still warm
    with p.stand(-.98, y0, G - .30, (0, 4, 0)): p.box((.40, .29, .055), (0, 0, .0275), GREEN * .9, 'D'); p.box((.385, .28, .030), (.006, -.007, .027), ENAMEL_, 'TD'); p.box((.06, .294, .058), (-.17, 0, .029), rgb('#5a2a20'), 'D')
    with p.stand(.92, y0, G + .04 + .02, (0, 0, 0)): p.box((.26, .09, .018), (0, 0, .009), OAK * 1.8, 'D'); p.pipe([(-.10, 0, .024), (.05, .004, .024), (.10, .006, .026)], lambda q: .0065 - .004 * q, BLACK * 3, 5)
    with p.stand(.98, y0, G - .28): p.turn([(.030, 0, .7), (.082, .010, 1.3), (.084, .014, 1.6), (.030, .010, .9), (.026, .014), (.046, .070, 1.3), (.048, .074, 1.6), (.042, .072, .9), (.036, .060, .7)], ENAMEL_ * 1.35, 12); p.face([(x, y, .061) for x, y in disc_at(0, 0, .038, 10)], rgb('#5a2e14') * 1.2, False)
    # the lamp, on an arm from the back wall, over the clerk's shoulder
    p.mat = 'brass'; p.pipe([(-.02, 2.58, .02), (-.02, 2.62, .5), (-.02, 2.62, G - .62), (-.02, 2.58, G - .54)], .016, IRON * 1.7, 5); p.mat = 'walnut'
    with p.moved((-.02, 2.58, G - .54)): pendant(p, .10, True)
    glow = [((-.02, 2.18, G - .54), WARM, 1.35, 2.3)]
    return p.done(.35, .30, glow, dirt=.3)


def chair():
    """A plain chair; on it the uniform, folded, the cap on top, and beside it the bell with its clapper wrapped in cloth."""
    p = Kit('chair', 27); t = OAK * 1.45; s = .225
    with p.stand(0, 0, 0):   # x right, y to the back, z up
        for x in (-s, s):
            p.pipe([(x * .96, -s, 0), (x, -s, .22), (x, -s, .435)], .019, t, 6); p.pipe([(x * .98, s + .05, 0), (x, s, .42), (x * .98, s + .03, .72), (x * .94, s + .09, 1.02)], .019, t * 1.05, 6)
            p.pipe([(x, -s, .20), (x, s + .02, .20)], .011, t, 5)
        for y in (-s, s): p.pipe([(-s, y, .27), (s, y, .27)], .011, t, 5)
        p.sweep([(-.25, -.26), (.25, -.26), (.235, .235), (-.235, .235)], [(0, .420, .7), (.006, .435, 1.1), (0, .455, 1.6), (-.03, .458, 1.2)], t, cap=1.15)
        for z, h in ((.95, .10), (.70, .055)): p.sweep([(-.215, s + .045 + (z - .7) * .20), (0, s + .085 + (z - .7) * .20), (.215, s + .045 + (z - .7) * .20), (.215, s + .068 + (z - .7) * .20), (0, s + .108 + (z - .7) * .20), (-.215, s + .068 + (z - .7) * .20)], [(0, z - h / 2, .7), (0, z + h / 2 - .008, 1.0), (-.004, z + h / 2, 1.6)], t * 1.1, cap=1.4)
        for x in (-.09, 0, .09): p.pipe([(x, s + .065, .72), (x, s + .115, .91)], .011, t, 5)
        z = folded(p, -.045, -.02, .458, .36, .30, 1, 5, ENAMEL_ * .95); z = folded(p, -.045, -.02, z, .35, .30, 2, 6, rgb('#24573f') * 1.1)
        p.mat = 'brass'
        for k in range(3):
            with p.moved((-.045 + .06, -.02 - .10 + k * .055, z)): p.turn([(.012, 0), (.010, .006, 1.4), (0, .008, 1.7)], GOLD * 1.1, 7)
        p.mat = 'walnut'
        with p.moved((-.125, .05, z), (0, 0, 20)):   # page's cap: a pillbox with a cord
            p.turn([(.088, 0, .7), (.092, .062, 1.1), (.086, .070, 1.5), (0, .072, 1.2)], RED * .95, 14); p.mat = 'brass'; p.turn([(.0905, .010, 1.0), (.0945, .016, 1.6), (.0925, .022, 1.2)], GOLD, 14); p.turn([(.012, .070), (.010, .080, 1.5), (0, .084, 1.6)], GOLD, 6)
        with p.moved((.180, -.17, .458 + .080), (0, 0, 20)), p.moved(rot=(-100, 0, 0)):   # the bell lies on its side
            p.mat = 'brass'; p.turn([(.074, 0, 1.8), (.054, .027, .95), (.044, .067, 1.1), (.027, .091, 1.5), (0, .099, 1.4)], GOLD * 1.05, 12); p.turn([(0, .062, .2), (.071, 0, .45)], GOLD, 12); p.mat = 'walnut'; p.turn([(0, -.020, 1.2), (.030, -.004, 1.1), (.026, .025, .8)], ENAMEL_, 7)
        p.mat = 'walnut'
    p.points = [Vector((q.x, q.y, max(0, q.z))) for q in p.points]
    return p.done(.22, .34, dirt=.3)


def rail():
    """Six hooks, for whoever comes in the morning. Origin at the wall, on the floor."""
    p = Kit('rail', 31); p.sweep(rect(2.0, .20, 0, 1.99), [(0, 0), (0, .030, .9), (-.012, .042, 1.5)], OAK * 1.4, cap=1.0); p.mat = 'brass'
    for k in range(4): u = -.75 + .5 * k; p.stud(u, 2.02, .042, .022, GOLD * .8, .5); p.pipe([(u, 2.02, .045), (u, 1.995, .105), (u, 2.02, .140), (u, 2.055, .142)], .0095, GOLD, 4)
    return p.done(.2, .4, dirt=.3)


def things():
    """The chair with the uniform; the same boots and aprons as in the Back Hall, but here they stand and hang straight."""
    return lay('things', [(chair(), -3.25, -9.10, 24), (boot_shelf((0, 0, 0, 0, 0), (4, 4, 4)).done(.25, .32, dirt=.3), -4.95, -1.45, 90), (rail(), 4.99, -8.15, -90)])


def moonlight(x, d):
    """The window's light on the floor: a long pale field that ends before the way."""
    d_, u = L - d, x - WINDOW[0] - (L - d) * .10
    fall = lambda q, a, b, s: 1 / (1 + math.exp(-(q - a) / s)) * 1 / (1 + math.exp((q - b) / s))
    return DAWN * 1.25 * fall(u, -.85, .95, .12) * fall(d_, 1.1, 3.3, .16)



def plan():
    placed, moving, solid = [], [], []
    def put(piece, x, d, turn=0, y=0.0): placed.append({'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(math.radians(turn), 5)})
    def block(x0, x1, d0, d1): solid.append({'minX': round(x0, 3), 'maxX': round(x1, 3), 'minZ': round(-d1, 3), 'maxZ': round(-d0, 3)})
    put('floor', 0, 0); put('ceiling', 0, 0); put('entry_wall', 0, 0, 180); put('exit_wall', 0, L); put('day', 0, 10.8); put('porch', 0, L); put('booth', 5, (BOOTH[1] + BOOTH[2]) / 2, -90); put('tagboard', -4.972, TAGS, 90); put('things', 0, 0)
    for k in (0, 1, 3): put('apron', 4.985, 8.15 + .75 - .5 * k, -90)
    for k in range(3):
        put('bay', -5, (k + .5) * L / 3, 90); put('bay', 5, (k + .5) * L / 3, -90)
    T = .06; q = 5 - T
    block(-5, -q, 0, L); block(q, 5, 0, L); block(-q, -1.5, 0, T); block(1.5, q, 0, T); block(-q, -1.5, L - T, L); block(1.5, q, L - T, L)
    block(BOOTH[0] - .05, q, BOOTH[1] - .06, BOOTH[2] + .06); block(-q, -4.55, TAGS - 1.77, TAGS + 1.77); block(-q, -4.52, .70, 2.20); block(-3.56, -2.93, 8.80, 9.45); block(2.24, 2.96, L - .40, L - T)
    lights = [{'x': x, 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': r} for x, d, y, c, i, r in (
        (3.15, 4.6, 2.05, '#ffbe70', 1.7, 9), (-.2, 4.9, 2.3, '#ffd09a', .62, 10), (WINDOW[0], 8.9, 2.75, '#b4c4d6', 1.15, 7), (-3.3, TAGS, 2.3, '#ffc98a', .55, 5.5), (2.9, 8.7, 2.5, '#ffd0a0', .70, 5.5), (0, 1.5, 2.9, '#c9b48c', .40, 6))]
    return {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'moving': moving, 'colliders': solid, 'wardrobes': [], 'dressers': [], 'lights': lights, 'timeclock': {'x': 2.6, 'z': -9.97, 'rotY': 0.0}}


def build():
    n = 20; lines = [L * k / n for k in range(n + 1)]
    return [tile_floor('floor', W, L, (1.30, 2.45), lines, 28, moonlight), ceiling(), wall_bay('bay', L / 3, H, 7, True), entry_wall(), exit_wall(), day(), porch(), booth(), tagboard(), things(), apron('apron', rgb('#b9b4a2'), rgb('#8f886f'), 19, .0)], {}


def main():
    start(4); make_room('timeoffice', plan(), build, [(0, 1), (0, 3), (0, 5), (0, 7), (0, 9), (-4, 1), (4, 1), (4.2, 8), (-4.2, 8), (-2, 9), (2.4, 9), (1.9, 4.6)])


if __name__ == '__main__':
    main()
