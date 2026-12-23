"""Things for the errands: switchboard, standing mirror, covered dishes, coal sack, shovel, menu cards, a returned book. Original designs.

    blender --background --factory-startup --threads 3 --python blender/errands.py [-- cordboard mirror ...]   (names: pictures of those only)

Same way of working as seek_hall.py: metres, Z up, front toward -Y (= +Z in the game), every piece at the origin, vertex colours, no textures.
Every part that the game moves, lights or writes on is a node of its own with no rotation; its place is its hinge or its middle.
Writes src/assets/rooms/errands.glb, pictures/errands-*.png and blender/scenes/errands.blend.
"""
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seek_hall import *

OUT = os.path.join(ROOMS, 'errands.glb')
PICTURES = os.path.normpath(os.path.join(HERE, '..', 'pictures'))
OAK, OAK_DARK, OAK_LIGHT, BLACK = rgb('#80552f'), rgb('#4c301b'), rgb('#a87a48'), rgb('#17130f')
SILVER, TARNISH, PORCELAIN, IVORY = rgb('#b9b6aa'), rgb('#6d6a5f'), rgb('#ddd3bd'), rgb('#d8c9a2')
SACK, COAL, IRON_, INK = rgb('#8a7350'), rgb('#141312'), rgb('#4b4744'), rgb('#2a1a0e')
CARD = rgb('#e9dcbd')


def ring_(r, n, x=0, y=0): return [(x + r * math.cos(a), y + r * math.sin(a)) for a in (k / n * math.tau for k in range(n))]


def node(obj, at, parent):
    obj.parent, obj.location = parent, at
    return obj


def quad(name, mat, w, h, tone):
    """A flat empty plate looking to the front, with a picture space of 0 to 1 for the canvas of the game. Origin in its middle."""
    p = Piece(name); p.mat = mat
    with p.wall(): p.face([(x, y, 0) for x, y in rect(w, h)], tone, False)
    obj = p.build(.1, .9)
    layer = obj.data.uv_layers.new(name='UVMap')
    for loop in obj.data.loops:
        co = obj.data.vertices[loop.vertex_index].co; layer.data[loop.index].uv = (.5 + co.x / w, .5 + co.z / h)
    return obj


# ---------------------------------------------------------------- the night switchboard
SOCKETS = [(-.545 + .30 * k, y) for y in (.905, .600) for k in range(4)]  # 0 to 3 above, 4 to 7 below, from the left
FACE = -.105  # the front of the panel (Blender y)


def cordboard():
    p = Piece('cordboard'); p.mat = 'wood'
    w = 1.42  # 1.50 with the cornice
    # Case: two posts, a panel between them, a cornice, and a desk part with a slanting key shelf.
    p.box((w - .10, .03, 1.12), (0, .165, .60), OAK_DARK, '')
    for s in (-1, 1):
        p.box((.075, .315, 1.12), (s * (w / 2 - .0375), .0225, .60), OAK, 'D')
        with p.wall((s * (w / 2 - .0375), -.135, 0)):
            p.sweep(rect(.044, .66, 0, .75), [(0, 0), (0, .006, 1.4), (-.010, .010, 1.6), (-.014, .003, .6)], OAK, cap=.8)
            p.sweep([(0, 1.085), (.022, 1.115), (0, 1.145), (-.022, 1.115)], [(0, 0), (0, .008, 1.2), (-.008, .014, 1.5)], GOLD * .9, cap=1.1)
        with p.moved((s * (w / 2 - .0375), 0, .60), (90, 0, 90 * s)): p.sweep(rect(.24, .92), [(0, .0375), (0, .045, 1.3), (-.02, .048, 1.5), (-.035, .039, .6)], OAK, cap=.95)
    p.box((w - .14, .02, 1.04), (0, FACE + .010, .62), OAK_LIGHT * .62, 'BTDLR')
    p.sweep([(-w / 2, .18), (-w / 2, -.135), (w / 2, -.135), (w / 2, .18)], [(0, 1.14), (.010, 1.15, 1.4), (.022, 1.175, 1.1), (.040, 1.19, 1.5), (.040, 1.21, 1.2), (.0, 1.22, .9)], OAK, False)
    p.face([(-w / 2 - .0, .18, 1.22), (-w / 2, -.135, 1.22), (w / 2, -.135, 1.22), (w / 2, .18, 1.22)], OAK * .8)
    with p.wall((0, -.120, 0)):  # a low gable with the crest of the house
        gable = [(-.46, 1.21), (.46, 1.21), (.40, 1.235), (.24, 1.245), (.14, 1.285), (0, 1.30), (-.14, 1.285), (-.24, 1.245), (-.40, 1.235)]
        p.plate(gable, .022, OAK * 1.05, True)
        with p.moved((0, 1.245, .022)): p.sweep(ring_(.026, 10), [(0, 0), (0, .006, 1.2), (-.008, .010, 1.5)], GOLD, cap=.7)
    # Lines that divide the panel into eight fields, and a beading round it.
    with p.wall((0, FACE, 0)):
        p.sweep(rect(1.25, .62, 0, .755), [(0, 0), (0, .012, 1.2), (-.012, .016, 1.5), (-.022, .002, .7)], OAK_DARK * 1.4)
        for x in (-.30, 0, .30): p.box((.010, .58, .006), (x, .755, .003), OAK_DARK * 1.3, 'BTD')
        p.box((1.22, .010, .006), (0, .755, .003), OAK_DARK * 1.3, 'BLR')
    # The shelf: rests on the desk, slants toward the operator, with eight ivory keys and the home of the cord above it.
    side = [(-.135, 0), (-.335, 0), (-.335, .060), (-.135, .150)]
    p.face([(-w / 2, -.335, .060), (w / 2, -.335, .060), (w / 2, -.135, .150), (-w / 2, -.135, .150)], OAK * 1.15)
    p.face([(-w / 2, -.335, 0), (w / 2, -.335, 0), (w / 2, -.335, .060), (-w / 2, -.335, .060)], OAK)
    for s in (-1, 1): p.face([(s * w / 2, y, z) for y, z in (side if s < 0 else side[::-1])], OAK * .9)
    p.box((w + .02, .022, .020), (0, -.338, .062), OAK_LIGHT, 'BD')
    p.box((w, .30, .04), (0, .03, .02), OAK_DARK, 'FT')
    tilt = math.degrees(math.atan2(.09, .20))
    with p.moved((0, -.235, .105), (tilt, 0, 0)):
        p.box((1.06, .085, .006), (0, 0, .003), GOLD * .7, 'D')
        for k in range(8):
            x = -.455 + .13 * k
            p.box((.018, .046, .006), (x, 0, .008), BLACK, 'D')
            with p.moved((x, -.004, .006), (-18 if k != 5 else 20, 0, 0)): p.turn([(.006, 0), (.006, .020), (.011, .030, 1.1), (.010, .042, 1.2), (0, .046, 1.3)], IVORY, 7)
    p.mat = 'brass'
    with p.wall((0, FACE, 0)):
        for x, y in SOCKETS:  # brass rims of the jacks and the bezels of the lamps
            with p.moved((x, y + .090, 0)): p.turn([(.027, 0), (.027, .010, .9), (.020, .014, 1.4), (.018, .006, .6)], GOLD * .9, 12)
            for sx in (-1, 1):  # screws that hold the name plate
                with p.moved((x + .130 + sx * .087, y, 0)): p.turn([(.005, 0), (0, .004, 1.5)], GOLD, 5)
        with p.moved((0, .345, 0)): p.sweep(ring_(.036, 12), [(0, 0), (0, .006, 1.0), (-.010, .010, 1.5), (-.018, .004, .6)], GOLD, cap=.35)  # where the cord rests
        # The bell and the arm of the speaking horn.
        for x in (.36, .47):
            with p.moved((x, .315, 0)): p.turn([(.010, 0), (.010, .018), (.046, .020, .8), (.044, .036, 1.2), (.026, .050, 1.4), (0, .054, 1.5)], GOLD * 1.05, 12)
        p.pipe([(.415, .245, .012), (.415, .285, .030), (.415, .312, .036)], .004, GOLD, 4)
        with p.moved((.415, .318, .036)): p.turn([(.008, -.008), (.011, 0, 1.3), (.008, .008)], GOLD, 6)
        p.sweep(ring_(.034, 10, -.27, .300), [(0, 0), (0, .008, 1.0), (-.010, .012, 1.4)], GOLD, cap=1.0)
        p.pipe(curve([(-.27, .300, .010), (-.27, .300, .075), (-.245, .325, .115), (-.225, .345, .125)], 3), .008, GOLD * 1.1, 6)
    with p.moved((-.225, FACE - .125, .345), (58, 0, 22)):  # speaking horn, small and black inside
        p.turn([(.012, -.012), (.016, .004, 1.3), (.018, .026), (.030, .048, 1.1), (.050, .060, 1.4), (.054, .064, 1.6), (.052, .068, 1.4), (.045, .064, 1.0), (.028, .048, .5)], GOLD, 14)
        p.mat = 'wood'; p.turn([(.029, .049), (.0, .034, .6)], BLACK, 14)
    # The fork the receiver hangs on.
    p.mat = 'brass'
    with p.wall((-.485, FACE, 0)):
        p.sweep(rect(.050, .070, 0, .372), [(0, 0), (0, .006, 1.0), (-.008, .010, 1.4)], GOLD, cap=1.0)
        p.pipe([(0, .372, .010), (0, .372, .040)], .008, GOLD, 5)
        for s in (-1, 1): p.pipe([(0, .372, .040), (s * .020, .372, .048), (s * .021, .374, .086), (s * .021, .384, .092)], .0055, GOLD, 5)
    case = p.build(.22, .30)
    for k, (x, y) in enumerate(SOCKETS):
        q = Piece(f'socket_{k}'); q.mat = 'brass'
        with q.wall():
            q.turn([(.034, 0), (.034, .006, .9), (.027, .012, 1.4), (.020, .012, 1.2), (.0155, .006, .5)], GOLD * 1.1, 14)
            q.face([(a, b, .0055) for a, b in ring_(.0165, 14)], BLACK * .5, False)
        node(q.build(.04, .7), (x, FACE, y), case)
        lamp = Piece(f'lamp_{k}'); lamp.mat = 'glow-lamp-off'
        with lamp.wall(): lamp.turn([(.0185, .004), (.0175, .011), (.010, .018), (0, .020)], MARBLE * 1.3, 12)
        node(lamp.build(.04, .9), (x, FACE, y + .090), case)
        node(quad(f'plate_{k}', 'nameplate', .16, .05, CARD), (x + .130, FACE - .003, y), case)
    # The receiver: a black bell-shaped listener with a brass ring at the top. Origin where it hangs in the fork.
    r = Piece('receiver'); r.mat = 'wood'
    with r.moved((0, 0, -.004)):
        r.turn([(0, -.128, .8), (.012, -.127, .7), (.036, -.124, 1.4), (.040, -.112, 1.8), (.034, -.098, 1.2), (.021, -.082, 1.5), (.0165, -.050, 2.4), (.015, -.010, 1.6), (.015, .010, 1.2)], BLACK * 1.6, 14)
        r.turn([(0, -.1285, .4), (.008, -.1285, .4)][::-1], BLACK * .3, 8)
        r.mat = 'brass'; r.turn([(.0175, -.006), (.026, -.002, 1.3), (.026, .006, 1.0), (.018, .012, 1.4), (.015, .030, 1.0), (.008, .040, 1.4), (0, .042, 1.4)], GOLD, 12)
        r.turn([(.0345, -.099), (.0415, -.106, 1.4), (.0415, -.113, 1.0), (.038, -.118, 1.3)][::-1], GOLD, 14)
        r.mat = 'wood'; r.pipe(curve([(0, 0, .040), (0, .010, .072), (.030, .030, .085), (.055, .062, .060)], 4), .0045, rgb('#3b4a34'), 5)
    node(r.build(.10, .45), (-.485, FACE - .066, .372), case)
    # The cord: a plug in its jack, a loop of green cloth, and the eyelet where the loop goes back into the board. It can be set on any socket.
    c = Piece('cord'); c.mat = 'brass'
    with c.wall():
        c.turn([(.0125, -.006), (.0125, .018), (.020, .020, 1.3), (.021, .030, 1.1), (.017, .034, 1.4)], GOLD * 1.15, 12)
        c.mat = 'wood'; c.turn([(.017, .034), (.019, .040, 1.5), (.0185, .078, 1.1), (.012, .092, 1.4), (.007, .100, 1.2)], rgb('#7c1f1a'), 12)
        path = curve([(0, 0, .096), (0, -.010, .130), (0, -.060, .150), (0, -.120, .120), (0, -.150, .060), (0, -.155, -.004)], 5)
        n = len(path); first = len(c.points); c.pipe(path, .0072, rgb('#3f6a45'), 6)
        for i in range(n):  # the weave
            for j in range(6): c.tones[first + i * 6 + j] = rgb('#3f6a45') * (1.35 if (i + j) % 3 == 0 else .75)
        c.mat = 'brass'
        with c.moved((0, -.155, 0)): c.turn([(.019, 0), (.018, .005, 1.3), (.011, .007, 1.4), (.008, .003, .6)], GOLD, 10)
    node(c.build(.05, .6), (0, FACE, .345), case)
    return case


# ---------------------------------------------------------------- the standing mirror
def mirror():
    """0.9 x 2.1: a silvered stand, and between its posts a leaf with old glass in front and boards behind, turning on two pins."""
    p = Piece('mirror'); p.mat = 'silver'
    for s in (-1, 1):
        with p.moved((s * .425, 0, 0)):
            p.turn([(.022, .10), (.024, .14, 1.4), (.016, .17), (.016, .60, 1.1), (.023, .63, 1.5), (.016, .66), (.014, 1.30, 1.1), (.022, 1.33, 1.5), (.014, 1.36), (.013, 1.86, 1.0), (.022, 1.89, 1.5), (.012, 1.93), (.024, 1.965, 1.3), (.017, 2.00, 1.5), (0, 2.03, 1.6)], SILVER, 8)
            for f in (-1, 1): p.pipe(curve([(0, 0, .13), (0, f * .09, .15), (0, f * .19, .075), (0, f * .235, .022), (0, f * .255, .030)], 3), lambda t: .021 - .006 * t, SILVER * .95, 6)
            with p.moved((0, 0, 0)): p.turn([(.013, .035), (.020, .06, .8), (.020, .10)], TARNISH, 7)
    p.pipe([(-.425, 0, .125), (.425, 0, .125)], .015, SILVER, 6)
    p.pipe([(-.425, 0, 1.905), (-.22, 0, 1.915), (0, 0, 1.955), (.22, 0, 1.915), (.425, 0, 1.905)], .014, SILVER, 6)
    for z in (.125, 1.945):
        with p.moved((0, 0, z)): p.turn([(0, -.036, 1), (.022, -.030, 1.2), (.026, 0, 1.4), (.022, .030, 1.1), (0, .036, 1.4)], SILVER, 9)
    with p.wall((0, -.004, 0)):  # leaves on top, round a shield with the keyhole of the house
        for s in (-1, 1):
            for path, r in (([(.03, 2.005), (.10, 2.030), (.18, 2.000), (.25, 1.960), (.31, 1.965), (.32, 2.000), (.29, 2.012), (.275, 1.993)], .017), ([(.03, 2.035), (.085, 2.062), (.14, 2.045), (.145, 2.015), (.115, 2.012)], .013)): p.pipe(curve([(s * a, b, .0) for a, b in path], 4), lambda t, r=r: r * (1 - .55 * t), SILVER * 1.1, 6)  # scrolls
            p.plate(mir([(.05, 1.985), (.13, 1.990), (.20, 1.965), (.12, 1.968)], s), .010, SILVER, True)
        p.sweep([(x * .95, y + 2.035) for x, y in ((0, -.06), (.035, -.035), (.043, .02), (.028, .052), (0, .063), (-.028, .052), (-.043, .02), (-.035, -.035))], [(0, -.008), (0, .010, 1.0), (-.007, .016, 1.5), (-.012, .010, .8)], SILVER, cap=.9)
        p.face([(.011 * math.cos(q), 2.045 + .011 * math.sin(q), .0115) for q in (math.radians(k) for k in range(-60, 241, 50))] + [(-.010, 2.010, .0115), (.010, 2.010, .0115)], BLACK, False)
    stand_ = p.build(.25, .34)
    g = Piece('glass')
    w, h = .74, 1.70
    shape = lambda less: arch(w - 2 * less, h - 2 * less, 0, -h / 2 + less, 10, .20 - less * .4)
    outline = shape(0)
    g.mat = 'silver'
    with g.wall():
        g.sweep(outline, [(0, -.018, .8), (0, .014, 1.0), (-.010, .024, 1.5), (-.026, .026, 1.2), (-.036, .016, .8), (-.046, .020, 1.4), (-.055, .008, .6)], SILVER)
        run = shape(.026)
        for (a, b), (c, d) in zip(run, run[1:] + run[:1]):  # beads round the frame
            n = max(1, round(math.dist((a, b), (c, d)) / .085))
            for k in range(n):
                with g.moved((a + (c - a) * (k + .5) / n, b + (d - b) * (k + .5) / n, .025)): g.turn([(.010, 0, .8), (0, .008, 1.6)], SILVER, 5)
        g.mat = 'mirrorglass'
        inner = shape(.052); r = random.Random(4)
        rows, cols = 26, 10
        width_at = lambda y: (w / 2 - .052) if y < inner[2][1] - .0 else (w / 2 - .052) * math.sqrt(max(0, 1 - ((y - inner[2][1]) / (inner[2 + 5][1] - inner[2][1])) ** 2))
        lo, hi = inner[0][1], inner[7][1]
        def shine(x, y):  # painted reflection: a dim room, two slanting gleams, spots where the silver has gone
            v = .30 + .16 * (y - lo) / (hi - lo)
            for c, q in ((.10, .10), (-.32, .05)): v += .42 * math.exp(-((x + y * .42 - c) / q) ** 2)
            e = min((width_at(y) - abs(x)) / .10, (y - lo) / .12, (hi - y) / .12, 1)
            spot_ = .6 * noise.noise(Vector((x * 7, y * 7, 1.7))) + .5 * noise.noise(Vector((x * 23, y * 23, 4)))
            v *= .45 + .55 * max(0, e); v *= .72 if spot_ > .42 - .35 * (1 - max(0, e)) else 1
            return np.array([.86, .95, .88]) * v
        grid_ = []
        for j in range(rows + 1):
            y = lo + (hi - lo) * (1 - (1 - j / rows) ** 1.25 if j > rows * .7 else j / rows)
            half_ = max(.002, width_at(y)); grid_.append(g.add([(x * half_, y, .009) for x in (-1 + 2 * i / cols for i in range(cols + 1))], [shine(x * half_, y) for x in (-1 + 2 * i / cols for i in range(cols + 1))], False))
        for a, b in zip(grid_, grid_[1:]):
            for i in range(cols): g.tie((a + i, a + i + 1, b + i + 1, b + i))
    g.mat = 'wood'
    with g.wall(rot=180):  # the back: five boards, two battens, small nails
        g.face([(x, y, .018) for x, y in outline], OAK_DARK * .8)
        for k in range(5):
            x0, x1 = -w / 2 + .012 + k * (w - .024) / 5 + .002, -w / 2 + .012 + (k + 1) * (w - .024) / 5 - .002
            top = lambda x: -h / 2 + h - .2 + .2 * math.sqrt(max(0, 1 - (x / (w / 2)) ** 2)) - .012
            t = OAK * (.72, .9, .78, .95, .7)[k]
            g.face([(x0, -h / 2 + .012, .022), (x1, -h / 2 + .012, .022), (x1, top(x1), .022), ((x0 + x1) / 2, top((x0 + x1) / 2), .022), (x0, top(x0), .022)], [t * .8, t * .8, t, t * 1.05, t])
        for y in (-.52, .42):
            g.box((w - .07, .085, .018), (0, y, .031), OAK * .8, 'B')
            for k in range(5):
                with g.moved((-w / 2 + .085 + k * .1425, y, .040)): g.turn([(.006, 0), (0, .004, 1.4)], TARNISH, 5)
        g.pipe([(-.20, .30, .042), (-.07, .245, .050), (.07, .245, .050), (.20, .30, .042)], .003, TARNISH, 3)
    g.mat = 'silver'
    for z in (-h / 2 - .012, h / 2 + .012):
        with g.moved((0, 0, z)): g.turn([(0, -.016, .9), (.011, -.014, 1.0), (.011, .014, 1.2), (0, .016, 1.3)], SILVER, 7)
    node(g.build(.14, .40), (0, 0, 1.035), stand_)
    return stand_


# ---------------------------------------------------------------- the three dishes
def dish(kind):
    """A 40 cm plate; under the silver cover lies what was ordered, and the knob shows it. Origin under the plate."""
    p = Piece(f'dish_{kind}'); p.mat = 'silver'
    p.turn([(.115, 0, .7), (.120, .006, 1.0), (.150, .012, .9), (.192, .022, 1.2), (.200, .026, 1.5), (.197, .029, 1.4), (.160, .019, 1.1), (.150, .016, .8), (0, .016, 1.0)], SILVER, 26)
    for k in range(26):
        a = (k + .5) / 26 * math.tau
        with p.moved((.194 * math.cos(a), .194 * math.sin(a), .0265)): p.turn([(.009, 0, 1), (0, .006, 1.7)], SILVER, 5)
    p.mat = 'wood'
    if kind == 'fish':
        shape_fish(p, .125, .020, rgb('#a9895a'), rgb('#6e5230'))
        for k in range(3):
            with p.moved((-.07 + .055 * k, .078, .020)): p.turn([(.024, 0), (.025, .005, 1.2), (0, .006, 1.4)], rgb('#c9a93a'), 9)
    elif kind == 'roast':
        with p.moved((-.01, 0, .016), (0, 0, 14)):
            p.turn([(0, 0), (.080, .004, .7), (.092, .035, 1.0), (.076, .072, 1.3), (.040, .092, 1.5), (0, .097, 1.5)], rgb('#6b3417'), 12)
            for a, l in ((12, .16), (-14, .155)):
                with p.moved((.052, .02 * (1 if a > 0 else -1), .055), (0, 78, a)): p.turn([(.024, 0), (.012, .055, 1.2), (.0085, .085), (.013, .098, 1.5), (0, .104, 1.4)], rgb('#a77b4a'), 7)
        for k in range(6):
            a = 1.9 + k * .5
            with p.moved((.128 * math.cos(a), .128 * math.sin(a), .018)): p.turn([(.017, 0), (.021, .012, 1.2), (.010, .028, 1.4), (0, .030, 1.4)], rgb('#b08a3c'), 7)
    else:
        with p.moved((0, 0, .016)):
            p.turn([(.095, 0), (.098, .010, 1.1), (.080, .052, 1.2), (.060, .080, 1.0), (.034, .092, 1.4), (0, .096, 1.4)], rgb('#5c3118'), 16, flute=.05)
            p.turn([(.066, .076), (.052, .092, 1.2), (.022, .104, 1.3), (0, .106, 1.3)], rgb('#e2d2a6'), 12)
    plate_ = p.build(.10, .45)
    c = Piece(f'cover_{kind}'); c.mat = 'silver'  # origin on the plate, so it lifts straight up
    c.turn([(.166, .003, .8), (.170, .008, 1.4), (.166, .014, 1.1), (.158, .018, .8), (.156, .055, 1.05), (.143, .090, 1.0), (.118, .118, 1.1), (.082, .138, 1.2), (.040, .149, 1.3), (.018, .152, 1.0), (.015, .162, .8), (.022, .168, 1.4), (.020, .173, 1.2), (0, .175, 1.2)], SILVER, 24)
    c.turn([(.1595, .030, .7), (.1610, .034, 1.5), (.1590, .038, .9)], SILVER, 24)
    with c.moved((0, 0, .172)):
        if kind == 'fish':
            with c.moved((0, 0, .020), (-90, 0, 0)), c.moved((0, 0, -.007)): shape_fish(c, .045, 0, SILVER * 1.1, SILVER * .7, True)
        elif kind == 'roast':  # a plump roast bird
            with c.moved((0, 0, .004)):
                c.turn([(0, 0), (.020, .004, .8), (.026, .016, 1.1), (.019, .030, 1.4), (0, .036, 1.5)], SILVER, 10)
                for s in (-1, 1):
                    with c.moved((.012, s * .014, .018), (0, 62, s * 24)): c.turn([(.011, 0), (.007, .018, 1.2), (.004, .026), (.007, .032, 1.5), (0, .036, 1.5)], SILVER * 1.1, 6)
        else:  # a fluted pudding with a cherry
            c.turn([(.026, 0), (.027, .006, 1.2), (.020, .022, 1.3), (.012, .030, 1.4), (0, .031, 1.4)], SILVER, 12, flute=.10)
            with c.moved((0, 0, .036)): c.turn([(0, -.008), (.007, -.004), (.008, .001, 1.3), (0, .008, 1.6)], rgb('#a07a30'), 7)
            c.pipe([(0, 0, .043), (.003, 0, .050), (.009, 0, .055)], .0014, SILVER, 3)
    node(c.build(.10, .5), (0, 0, .016), plate_)
    return plate_


def shape_fish(p, long, z, tone, dark, slim=False):
    """A fish on its side, head to the left; `long` is half its length."""
    n = 10
    body = [(-1.0, .02), (-.86, .20), (-.62, .33), (-.30, .38), (.05, .32), (.38, .20), (.62, .09), (.70, .07)]
    rows = []
    for x, h in body:
        rows.append(p.add([(x * long, h * long * math.cos(a), z + max(0, .30 * h * long * (1 + math.sin(a) * 1.15) if not slim else h * long * .42 * math.sin(a) + .007)) for a in (k / n * math.tau for k in range(n))], [(tone if math.sin(a) > -.2 else dark) * (1.15 if int(x * 9) % 2 else .92) for a in (k / n * math.tau for k in range(n))]))
    for a, b in zip(rows, rows[1:]):
        for i in range(n): p.tie((a + i, a + (i + 1) % n, b + (i + 1) % n, b + i))
    p.tie([rows[0] + i for i in reversed(range(n))]); p.tie([rows[-1] + i for i in range(n)])
    up = z + (.010 if not slim else .009)
    for pts in ([(.66, 0), (1.05, .30), (.94, 0)], [(.66, 0), (.94, 0), (1.05, -.30)], [(-.42, .33), (-.10, .58), (.22, .24)]):
        q = [(x * long, y * long, up) for x, y in pts]
        p.face(q, dark * 1.3) if (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0]) > 0 else p.face(q[::-1], dark * 1.3)
        q = [(x, y, z_ - .003) for x, y, z_ in q]
        p.face(q, dark) if (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0]) < 0 else p.face(q[::-1], dark)


# ---------------------------------------------------------------- sack, shovel, cards, book
def sack():
    """An open coal sack 0.45 m high, its rim rolled down. Origin under it."""
    p = Piece('sack'); p.mat = 'cloth'
    n = 16; r = random.Random(5)
    def bulge(a, z): return 1 + .10 * math.sin(2 * a + 1) + .05 * math.sin(3 * a + z * 9) + .035 * math.sin(7 * a + z * 14)
    rows = []
    for R, z, t in ((.125, .0, .5), (.165, .012, .7), (.180, .08, 1.0), (.176, .17, 1.05), (.158, .27, 1.0), (.136, .345, .95), (.140, .385, 1.1), (.158, .405, 1.25), (.166, .425, 1.35), (.158, .443, 1.4), (.142, .446, 1.2), (.132, .425, .7), (.130, .380, .4)):
        rows.append(p.add([(R * bulge(a, z) * math.cos(a), R * .86 * bulge(a, z) * math.sin(a), z) for a in (k / n * math.tau for k in range(n))], [SACK * t * (1 + .16 * math.sin(7 * a + z * 14)) * (.55 if noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, z * 7))) > .22 else 1) for a in (k / n * math.tau for k in range(n))]))
    for a, b in zip(rows, rows[1:]):
        for i in range(n): p.tie((a + i, a + (i + 1) % n, b + (i + 1) % n, b + i))
    for s in (-1, 1): p.pipe(curve([(s * .135, -.03, .43), (s * .195, -.045, .455), (s * .225, 0, .43), (s * .195, .045, .455), (s * .135, .03, .43)], 3), .009, SACK * .75, 5)  # rope ears
    p.box((.11, .012, .10), (.02, -.158, .17), SACK * .8, 'B'); p.mat = 'coal'
    base = [(.135 * bulge(a, .38) * math.cos(a), .116 * bulge(a, .38) * math.sin(a), .395) for a in (k / n * math.tau for k in range(n))]
    p.face(base, COAL * .5)
    for k in range(20):
        a, q, s = r.uniform(0, 6.3), .108 * r.random() ** .5, r.uniform(.026, .044)
        with p.moved((q * math.cos(a), q * .85 * math.sin(a), .400 + .030 * (1 - q / .11)), (r.uniform(0, 90), r.uniform(0, 90), r.uniform(0, 90))): p.turn([(0, -s * .8, .8), (s, -s * .25, 1.4), (s * .75, s * .5, 2.4), (0, s * .75, 3.4)], COAL, 5)
    return p.build(.12, .40)


def shovel():
    """A stoker's shovel, 1.0 m, standing on its blade, grip on top, the hollow of the blade to the front. Origin under the blade."""
    p = Piece('shovel'); p.mat = 'iron'
    rows = []
    for z, w, y in ((0, .112, -.012), (.03, .124, -.004), (.16, .124, .010), (.27, .108, .014), (.305, .060, .010), (.325, .024, 0)):
        for side, off in ((0, 0), (1, .006)): rows.append((z, w, y, side, off))
    for side, off in ((0, 0), (1, .006)):
        grid_ = [p.add([(w * u, y + off - .055 * u * u * (z > .02) * (1 if z < .30 else .2), z) for u in (-1, -.72, -.3, .3, .72, 1)], [IRON_ * (1.5 if z < .03 else 1.0) * (1.25 if abs(u) > .9 else .85 if side == 0 else .7) for u in (-1, -.72, -.3, .3, .72, 1)]) for z, w, y, s_, _ in rows if s_ == side]
        for a, b in zip(grid_, grid_[1:]):
            for i in range(5): p.tie((a + i, a + i + 1, b + i + 1, b + i) if side == 0 else (b + i, b + i + 1, a + i + 1, a + i))
    p.pipe([(0, .004, .20), (0, .006, .32), (0, .010, .47)], lambda t: .015 + .006 * math.sin(t * PI), IRON_ * 1.1, 8)
    for z in (.36, .44):
        with p.moved((0, -.010, z), (90, 0, 0)): p.turn([(.005, 0), (0, .004, 1.4)], IRON_ * 2, 5)
    p.mat = 'wood'; p.pipe([(0, .010, .455), (0, .014, .62), (0, .012, .80), (0, .008, .89)], .0145, OAK * 1.05, 8)
    p.mat = 'iron'
    for s in (-1, 1): p.pipe(curve([(0, .008, .870), (s * .030, .008, .895), (s * .052, .008, .935), (s * .054, .008, .982)], 3), .0085, IRON_ * 1.1, 5)
    p.mat = 'wood'
    with p.moved((-.060, .008, .984), (0, 90, 0)): p.turn([(0, 0), (.012, .001), (.0155, .030, 1.2), (.0155, .090, 1.2), (.012, .119), (0, .120)], OAK * .9, 8)
    return p.build(.15, .42)


def drawing(p, kind, z):
    """Ink on a card: x -.05 to .05, y -.05 to .05."""
    def line(pts, w=.0022):
        for (a, b), (c, d) in zip(pts, pts[1:]):
            v = Vector((c - a, d - b)); v = v / max(1e-6, v.length); m = Vector((-v.y, v.x)) * w; a, b, c, d = a - v.x * w * .5, b - v.y * w * .5, c + v.x * w * .5, d + v.y * w * .5
            p.face([(a + m.x, b + m.y, z), (a - m.x, b - m.y, z), (c - m.x, d - m.y, z), (c + m.x, d + m.y, z)], INK, False)
    if kind == 'fish':
        up = [(-.050, 0), (-.036, .015), (-.012, .022), (.012, .015), (.030, .003), (.048, .019)]
        line(up); line([(x, -y) for x, y in up]); line([(.048, .019), (.041, 0), (.048, -.019)]); line([(-.030, .013), (-.025, 0), (-.030, -.013)], .0014)
        for x in (-.010, .002, .014): line([(x, .010), (x + .005, 0), (x, -.010)], .0012)
    elif kind == 'roast':
        line([(.012, .014), (-.006, .027), (-.030, .022), (-.044, .004), (-.040, -.014), (-.018, -.021), (.012, -.018), (.022, -.004), (.012, .014)])
        for s in (0, .013): line([(.010 - s * .3, .012 - s), (.034, .024 - s * 1.3), (.044, .031 - s * 1.3)], .0018); line([(.041, .035 - s * 1.3), (.048, .029 - s * 1.3)], .0022)
        line([(-.050, -.027), (.050, -.027)], .0018)
        for x in (-.028, -.014, 0): line([(x, .012), (x + .008, .002)], .0012)
    elif kind == 'pudding':
        line([(-.040, -.018), (-.028, .012), (-.014, .024), (.014, .024), (.028, .012), (.040, -.018), (-.040, -.018)]); line([(-.030, .006), (-.018, -.004), (-.008, .006), (.004, -.004), (.014, .006), (.024, -.003), (.030, .006)], .0016)
        line([(.005 * math.cos(a), .030 + .005 * math.sin(a)) for a in (k / 8 * math.tau for k in range(9))], .0014); line([(.002, .035), (.010, .043)], .0012); line([(-.050, -.025), (.050, -.025)], .0018)
    else:  # a covered dish
        line([(.040 * math.cos(a), -.014 + .036 * math.sin(a)) for a in (k / 10 * PI for k in range(11))]); line([(-.050, -.016), (.050, -.016)], .0024); line([(-.036, -.022), (.036, -.022)], .0014)
        line([(.0045 * math.cos(a), .0265 + .0045 * math.sin(a)) for a in (k / 8 * math.tau for k in range(9))], .0014)


def card(kind=None):
    """A folded menu card, 13 x 18 cm, standing like a tent. Origin under it. Front to the guest."""
    p = Piece('card' if kind is None else f'card_{kind}'); p.mat = 'paper'
    w, h, lean = .130, .180, 17
    for back in (0, 1):
        with p.moved(rot=(0, 0, 180 * back)), p.moved((0, -h * math.sin(math.radians(lean)), 0), (90 - lean, 0, 0)):
            p.face([(x, y + h / 2, .0008) for x, y in rect(w, h)], [CARD * t for t in (.88, .92, 1.05, 1.0)], False)
            p.face([(x, y + h / 2, 0) for x, y in rect(w, h)][::-1], CARD * .55, False)
            for less, t in ((.007, .0011), (.0105, .0007)):  # two green lines round the edge
                a, b = rect(w - 2 * less, h - 2 * less, 0, h / 2), rect(w - 2 * less - 2 * t, h - 2 * less - 2 * t, 0, h / 2)
                for i in range(4): p.face([(*a[i], .0014), (*a[(i + 1) % 4], .0014), (*b[(i + 1) % 4], .0014), (*b[i], .0014)], rgb('#2f5a3c'), False)
            if not back:
                with p.moved((0, h * .54, 0)): drawing(p, kind, .0018)
                for y, q in ((.030, .030), (.022, .020)): p.face([(-q, y, .0016), (q, y, .0016), (q, y + .0014, .0016), (-q, y + .0014, .0016)], INK * 1.6, False)
    return p.build(.05, .7)


def returned_book():
    """Stands upright with its spine to the front, 0.24 deep, 0.32 high, 0.095 thick. The sign goes on the flat patch of the spine. Origin under its middle."""
    p = Piece('returned_book'); p.mat = 'leather'
    t, deep, h, tone = .095, .24, .32, rgb('#6a4a24')
    p.box((t - .016, deep - .022, h - .020), (0, .004, h / 2), PAGE * .9, 'FD')
    for s in (-1, 1): p.box((.008, deep - .012, h), (s * (t / 2 - .004), .006, h / 2), tone, '')
    n = 8  # round spine with four bands and a flat middle
    spine = [(-t / 2, -deep / 2 + .020), (-t / 2 + .003, -deep / 2 + .008), (-t / 2 + .012, -deep / 2 + .002), (-.034, -deep / 2), (.034, -deep / 2), (t / 2 - .012, -deep / 2 + .002), (t / 2 - .003, -deep / 2 + .008), (t / 2, -deep / 2 + .020)]
    p.sweep(spine, [(0, 0, .8), (0, h, 1.05)], tone, False)
    for z in (0, h): p.face([(x, y, z) for x, y in (spine if z else spine[::-1])], tone * .8)
    for z in (.035, .085, .205, .285): p.sweep(spine, [(0, z - .006), (.0035, z - .004, 1.2), (.0035, z + .004, 1.4), (0, z + .006, .8)], tone * 1.15, False)
    p.mat = 'brass'
    for z in (.022, .098, .192, .298): p.sweep(spine, [(.0006, z - .0011), (.0006, z + .0011, 1.2)], GOLD, False)
    for s in (-1, 1):  # brass corners
        for z in (0, h):
            q = [(s * (t / 2 + .0006), deep / 2 - .006 + .0006, z), (s * (t / 2 + .0006), deep / 2 - .036, z), (s * (t / 2 + .0006), deep / 2 - .0054, z + (.034 if not z else -.034))]
            toward(p, q, GOLD * .9, (s, 0, h / 2), False)
    p.mat = 'cloth'  # green ribbon, out at the bottom and over the edge
    for w in (0,): p.pipe([(.012, deep / 2 - .030, h - .004), (.012, deep / 2 - .004, h - .002), (.014, deep / 2 + .006, h - .03), (.010, deep / 2 + .003, h - .10), (.016, deep / 2 + .007, h - .17)], .0045, rgb('#2f6a44'), 4)
    book = p.build(.10, .5)
    node(quad('sign', 'nameplate', .062, .062, CARD), (0, -deep / 2 - .0012, .145), book)
    return book


# ---------------------------------------------------------------- build, check, look
BUILD = {'cordboard': cordboard, 'mirror': mirror, 'dish_fish': lambda: dish('fish'), 'dish_roast': lambda: dish('roast'), 'dish_pudding': lambda: dish('pudding'), 'sack': sack, 'shovel': shovel,
         'card': card, 'card_fish': lambda: card('fish'), 'card_roast': lambda: card('roast'), 'card_pudding': lambda: card('pudding'), 'returned_book': returned_book}
NEED = {'cordboard': [f'{k}_{i}' for k in ('socket', 'lamp', 'plate') for i in range(8)] + ['receiver', 'cord'], 'mirror': ['glass'], 'dish_fish': ['cover_fish'], 'dish_roast': ['cover_roast'], 'dish_pudding': ['cover_pudding'], 'returned_book': ['sign']}
WANT = {'cordboard': (1.5, 1.3), 'mirror': (.9, 2.1), 'dish_fish': (.4, .23), 'dish_roast': (.4, .23), 'dish_pudding': (.4, .23), 'sack': (.46, .45), 'shovel': (.25, 1.0), 'returned_book': (.10, .32)}


def check_errands():
    raw = open(OUT, 'rb').read(); size = struct.unpack('<I', raw[12:16])[0]; head = json.loads(raw[20:20 + size]); nodes, blob = head['nodes'], raw[28 + size:]
    def spots(n):
        out = []
        for q in head['meshes'][n['mesh']]['primitives']:
            a = head['accessors'][q['attributes']['POSITION']]; v = head['bufferViews'][a['bufferView']]
            out.append(np.frombuffer(blob, '<f4', a['count'] * 3, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, 3))
        return np.concatenate(out)
    tris = lambda n: sum(head['accessors'][q['indices']]['count'] // 3 for q in head['meshes'][n['mesh']]['primitives'])
    mats = lambda n: [head['materials'][q['material']]['name'] for q in head['meshes'][n['mesh']]['primitives']]
    top = [nodes[i] for i in head['scenes'][0]['nodes']]; total = 0
    names = [n['name'] for n in nodes]; must(len(names) == len(set(names)), 'a name twice: three.js would rename the second one')
    must({n['name'] for n in top} == set(BUILD), 'pieces: ' + str({n['name'] for n in top} ^ set(BUILD)))
    for n in nodes: must(not any(k in n for k in ('rotation', 'scale', 'matrix')), n['name'] + ' is turned or scaled')
    for n in top:
        must('translation' not in n, n['name'] + ' is moved')
        kids = [nodes[i] for i in n.get('children', [])]; pts = np.concatenate([spots(n)] + [spots(c) + np.array(c.get('translation', (0, 0, 0))) for c in kids]); lo, hi = pts.min(0), pts.max(0); t = tris(n) + sum(tris(c) for c in kids); total += t
        print(f"  {n['name']}: x {lo[0]:.3f}..{hi[0]:.3f}  y {lo[1]:.3f}..{hi[1]:.3f}  z {lo[2]:.3f}..{hi[2]:.3f}, {t} triangles, {'+'.join(mats(n))}")
        for c in kids:
            if not c['name'].startswith(('socket', 'lamp', 'plate')) or c['name'][-1] in '07': print(f"      {c['name']} at {[round(v, 4) for v in c.get('translation', (0, 0, 0))]}, {tris(c)} triangles, {'+'.join(mats(c))}")
        have = [c['name'] for c in kids]; must(sorted(have) == sorted(NEED.get(n['name'], [])), f"{n['name']} has {have}")
        must(lo[1] > -.002, n['name'] + ' goes below the floor')
        if n['name'] in WANT: w, h = WANT[n['name']]; must(abs(hi[0] - lo[0] - w) < .03 and abs(hi[1] - lo[1] - h) < .03, f"{n['name']} is {hi[0] - lo[0]:.3f} x {hi[1] - lo[1]:.3f}")
    kb = len(raw) / 1000; must(kb < 500, f'{kb:.0f} KB'); must(b'Users' not in raw, 'a folder name in the file')
    must(not head.get('images') and not head.get('animations'), 'images or animations')
    print(f'TOTAL {len(top)} pieces, {total} triangles, {kb:.0f} KB, materials', [m['name'] for m in head['materials']])


def pictures(only):
    scene = bpy.context.scene
    for mat in bpy.data.materials:
        nodes, links = mat.node_tree.nodes, mat.node_tree.links; shader = nodes['Principled BSDF']; tint_ = nodes.new('ShaderNodeVertexColor'); tint_.layer_name = 'Col'
        if mat.name.startswith('glow'): continue
        links.new(tint_.outputs['Color'], shader.inputs['Base Color'])
    world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world; world.node_tree.nodes['Background'].inputs[0].default_value = (.30, .27, .22, 1); world.node_tree.nodes['Background'].inputs[1].default_value = .35
    mesh = bpy.data.meshes.new('floor'); mesh.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)]); floor = bpy.data.objects.new('floor', mesh); scene.collection.objects.link(floor)
    grey = bpy.data.materials.new('floor'); grey.use_nodes = True; grey.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.06, .045, .032, 1); mesh.materials.append(grey)
    lamps = [bpy.data.objects.new('lamp', bpy.data.lights.new('lamp', 'POINT')) for _ in range(3)]
    for l in lamps: scene.collection.objects.link(l)
    cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
    scene.render.engine = 'BLENDER_EEVEE'; scene.eevee.taa_render_samples = 16; scene.view_settings.view_transform = 'AgX'; scene.render.resolution_x, scene.render.resolution_y = 900, 700
    tops = [o for o in bpy.data.objects if not o.parent and o.name in BUILD]
    def shoot(name, show, at, aim, angle=50, reach=None):
        for o in tops:
            for q in [o, *o.children]: q.hide_render = o.name not in show
        d = reach or (Vector(at) - Vector(aim)).length
        for l, (x, y, z), e, c in zip(lamps, ((-.7, -.8, 1.0), (.9, -.7, .5), (.4, .8, .9)), (22, 9, 10), ((1, .78, .5), (1, .84, .62), (.75, .95, .8))): l.location = Vector(aim) + Vector((x, y, z)) * d; l.data.energy = e * d * d; l.data.color = c; l.data.shadow_soft_size = .1 * d
        cam.location, cam.data.angle = at, math.radians(angle); cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); scene.render.filepath = os.path.join(PICTURES, f'errands-{name}.png'); bpy.ops.render.render(write_still=True)
    get = lambda piece, part: next(c for c in bpy.data.objects[piece].children if c.name == part)
    if 'cordboard' in only:
        shoot('cordboard', ['cordboard'], (.35, -2.0, 1.05), (0, 0, .62), 54)
        cord = get('cordboard', 'cord'); rest = cord.location.copy(); cord.location = get('cordboard', 'socket_2').location
        shoot('cordboard-near', ['cordboard'], (-.05, -.95, .82), (.02, 0, .62), 62); cord.location = rest
    if 'mirror' in only:
        shoot('mirror', ['mirror'], (.7, -2.9, 1.6), (0, 0, 1.05), 58); get('mirror', 'glass').rotation_euler.z = math.radians(155); shoot('mirror-turned', ['mirror'], (.7, -2.9, 1.6), (0, 0, 1.05), 58); get('mirror', 'glass').rotation_euler.z = 0
    if 'dishes' in only:
        names = ('dish_fish', 'dish_roast', 'dish_pudding')
        for k, n in enumerate(names): bpy.data.objects[n].location.x = (k - 1) * .46
        shoot('dishes', names, (.1, -1.05, .75), (0, 0, .08), 62)
        for n in names: get(n, n.replace('dish', 'cover')).location = (0, .10, .236)
        shoot('dishes-open', names, (.1, -1.05, .75), (0, 0, .14), 62)
        for n in names: get(n, n.replace('dish', 'cover')).location = (0, 0, .016); bpy.data.objects[n].location.x = 0
    if 'small' in only:
        put_ = {'sack': (-.75, .1), 'shovel': (-.32, .1), 'returned_book': (.06, -.15), 'card': (.42, -.05), 'card_fish': (.62, -.2), 'card_roast': (.80, -.05), 'card_pudding': (.98, -.2)}
        for n, (x, y) in put_.items(): bpy.data.objects[n].location = (x, y, 0)
        shoot('small', list(put_), (.1, -1.75, .95), (.1, 0, .32), 66)
        shoot('small-near', list(put_), (.55, -.85, .38), (.55, 0, .14), 66)
        for n in put_: bpy.data.objects[n].location = (0, 0, 0)
    for o in tops:
        for q in [o, *o.children]: q.hide_render = False
    x = -2.4
    for o in tops: o.location.x = x; x += .75
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'errands.blend'), compress=True)


def build_all():
    start(84); BAD.clear(); white = '#ffffff'
    lib.MATS = {k: material(k, white, r, m) for k, r, m in (('wood', .58, 0), ('walnut', .6, 0), ('brass', .34, .45), ('silver', .26, .5), ('mirrorglass', .08, .35), ('cloth', .95, 0), ('coal', .35, .1), ('iron', .5, .4), ('paper', .85, 0), ('leather', .5, 0), ('nameplate', .8, 0))}
    lib.MATS['glow-lamp-off'] = material('glow-lamp-off', '#6b5232', .25, emit='#1d1206')
    made = {name: make() for name, make in BUILD.items()}
    keep = {o.name for o in made.values()} | {c.name for o in made.values() for c in o.children}
    for obj in list(bpy.data.objects):
        if obj.name not in keep: bpy.data.objects.remove(obj)
    for o in list(bpy.data.objects):
        if not o.data.uv_layers: weld(o, .30, floor=False)
    bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=True,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    pack(OUT); check_errands()
    print('RESULT', 'PROBLEMS: ' + '; '.join(BAD) if BAD else 'all checks passed')


if __name__ == '__main__':
    words = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['cordboard', 'mirror', 'dishes', 'small']
    build_all()
    if words != ['none']: pictures(words)
