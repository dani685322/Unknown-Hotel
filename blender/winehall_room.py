"""The Great Cellar: three aisles of round vaults, the great tuns, and somebody who lives in the largest of them. Run with

    blender --background --factory-startup --threads 4 --python blender/winehall_room.py

Built on vault_kit.py (brick, limestone, casks, racks, lamps), so that the hall belongs to the corridors around it. Pieces are
modelled in GAME axes as there: x right, y up, front to +z. PLAN=1 checks the plan only, FAST=1 leaves the unseen faces in.

The vaults stand on a grid: pillars at x = 4 and -4 every 6.4 m, all fifteen bays are one piece. One pillar is missing. Where
it should stand lies the largest tun, and the ribs come down on that.
"""
import json
import os
import shutil
import sys
import tempfile
import time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as lib
import kitchen_room as kit
import vault_kit as vk
from vault_kit import *
from exit_room import spin
from library import clearance, flood

W, L, H = lib.W, lib.L, lib.H = 24.0, 32.0, 7.0
STEP = lib.STEP = .25
ROOMS = lib.ROOMS
DRAFT = os.path.join(tempfile.gettempdir(), 'winehall-room-draft')
BAD = []
def must(ok, what):
    if not ok: BAD.append(what)


AX, BZ = 4.0, 3.2                 # half a bay, across and along
S, RV, RI = 3.0, 3.50, 3.22       # springing; rise of the vault and of the underside of its ribs
Y0 = 4.25                         # below this the ribs belong to the pillar
AI = AX - .55                     # half width of the arch across an aisle
A0 = math.asin((Y0 - S) / RI)
OFF = AX - AI * math.cos(A0)      # how far a rib has come away from its pillar at Y0
BI = (BZ - OFF) / math.cos(A0)    # and of the arch between two pillars
HALF_, CH = .28, .05              # half a rib's width, its chamfer
EDGE_, FACE = .30, .28            # middle of the ribs along the walls, face of the walls: from the boundary
NEW = rgb('#b98f5c')              # fresh oak
ROSE, STRAWP, SAGE, QUILT = rgb('#794a42'), rgb('#a08a64'), rgb('#5c664c'), [rgb(c) for c in ('#8e3b34', '#c9ac74', '#4b6272', '#7f8a5c', '#b5773c', '#d6c6a4')]


def high(s): return S + RV * math.sqrt(max(0, 1 - s * s))
def soffit(y): return AX - AI * math.sqrt(max(0, 1 - ((y - S) / RI) ** 2))


def aim(p, pts, tone, to, ao=True):
    """A face that looks toward the point `to`, whatever the order of its corners."""
    pts = [Vector(q) for q in pts]; tones = tone if isinstance(tone, list) else [tone] * len(pts); keep = [i for i, q in enumerate(pts) if (q - pts[i - 1]).length > 1e-4]
    if len(keep) < 3: return
    pts, tones = [pts[i] for i in keep], [tones[i] for i in keep]; n, c = Vector(), sum(pts, Vector()) / len(pts)
    for a, b in zip(pts, pts[1:] + pts[:1]): n += (a - c).cross(b - c)
    if n.dot(Vector(to) - c) < 0: pts, tones = pts[::-1], tones[::-1]
    p.face(pts, tones, ao)


# ---------------------------------------------------------------- vaults and ribs
def vault():
    """One bay of cross vault in brick: four webs, each a piece of a round barrel, on two crossing ribs. Origin on the floor under its middle."""
    p = Kit('vault', 61); top = math.asin(math.sqrt(1 - ((Y0 - S) / RV) ** 2))
    def shade(x, z): return (.80 + .55 * fuzz(x * .4, z * .4, 3)) * (1 - .45 * math.exp(-(x * x + z * z) / .9))
    for across, along, n, w, turned in ((AX, BZ, 25, .66, False), (BZ, AX, 21, .66, True)):
        spot = (lambda s, r, o=0: (across * s, high(s) + o, along * r)) if not turned else (lambda s, r, o=0: (along * r, high(s) + o, across * s))
        for sign in (-1, 1):
            ts = [-top + 2 * top * k / n for k in range(n + 1)]; edge = 1 - .24 / along
            for k in range(0, n, 2):
                a, b = math.sin(ts[k]), math.sin(ts[min(n, k + 2)]); q = [spot(a, sign * abs(a), .05), spot(b, sign * abs(b), .05), spot(b, sign, .05), spot(a, sign, .05)]
                if a < 0 < b: q = q[:1] + [spot(0, 0, .05)] + q[1:]
                aim(p, q, MORTAR * .55, (0, 2, 0))
            for k in range(n):
                a, b = math.sin(ts[k]), math.sin(ts[k + 1]); m = (a + b) / 2; g = .016 / across / 2; r = edge + w / along * (.0 if k % 2 else .5)
                while r > min(abs(a), abs(b)):
                    r1, r0 = min(edge, r), r - w / along; r = r0; mid = max((r0 + r1) / 2, abs(m)); x, _, z = spot(m, sign * mid)
                    if r1 <= abs(m): continue
                    lime_ = fuzz(x * .42 + 5, z * .42, 2.5) + .18 * fuzz(x * 2, z * 2, 7) > .12; h = 0 if lime_ else g; e = 0 if lime_ else .010 / along
                    q = [(a + h, max(r0 + e, abs(a))), (b - h, max(r0 + e, abs(b))), (b - h, max(r1 - e, abs(b))), (a + h, max(r1 - e, abs(a)))]
                    pts = [spot(s, sign * c, .004 if lime_ else rng.uniform(-.004, .004)) for s, c in q]
                    t = [WASH * (.62 + .8 * fuzz(u * .8, v * .8, 8)) * shade(u, v) for u, _, v in pts] if lime_ else [clay(x, z, 4) * f * shade(x, z) for f in (.9, 1.12, 1.08, .86)]
                    aim(p, pts, t, (0, 2, 0))
    m = 11; far = math.asin(high_at(Y0)); side = Vector((BZ, 0, -AX)).normalized()
    for way in (-1, 1):  # the crossing ribs
        out = Vector((side.x, 0, side.z * way)); line = lambda a: Vector((AX * math.sin(a), high(math.sin(a)), BZ * way * math.sin(a)))
        def sec(a):
            c, d = line(a), (line(a + .01) - line(a - .01)).normalized(); d = out.cross(d).normalized(); d = d if d.y < 0 else -d
            return [c - out * .125 - d * .05, c - out * .105 + d * .075, c - out * .045 + d * .125, c + out * .045 + d * .125, c + out * .105 + d * .075, c + out * .125 - d * .05]
        for k in range(m):
            u, v = -far + 2 * far * (k + .015) / m, -far + 2 * far * (k + .985) / m; t = lime(k, way * 3, 2) * .92; A, B = sec(u), sec(v); mid = line((u + v) / 2)
            for i, f in enumerate((.8, 1.15, .85, 1.15, .8)): aim(p, [A[i], A[i + 1], B[i + 1], B[i]], t * f, mid + ((A[i] + A[i + 1]) / 2 - line(u)) * 30 + Vector((0, -.5, 0)))
    with p.moved((0, high(0) + .03, 0), DOWN): p.turn([(.40, 0, .6), (.42, .10, 1.0), (.36, .17, 1.4), (.26, .16, .7), (.20, .21, 1.3), (.07, .235, 1.1), (.03, .30, .9), (0, .31, .8)], LIME * .95, 10)
    return p.done(.45, .40, dirt=.5)


def high_at(y): return math.sqrt(1 - ((y - S) / RV) ** 2)


def arch_(name, a_in, a_out, n, seed):
    """A round arch of limestone, in its own plane: x along it, z through it. Origin on the floor under its crown."""
    p = Kit(name, seed); c = (0, S, 0)
    def q(a, o, z, r=0): return ((a_in + o) * math.cos(a), S + (RI + o) * math.sin(a), z) if not r else (a_out * math.cos(a), S + (RV + .03) * math.sin(a), z)
    for k in range(10):
        u, v = A0 + (PI - 2 * A0) * k / 10, A0 + (PI - 2 * A0) * (k + 1) / 10; z = HALF_ - .014
        aim(p, [q(u, .014, -z), q(v, .014, -z), q(v, .014, z), q(u, .014, z)], MORTAR * .55, c)
        for s in (-1, 1): aim(p, [q(u, .014, s * z), q(v, .014, s * z), q(v, 0, s * z, 1), q(u, 0, s * z, 1)], MORTAR * .55, q(u, 0, s * 9))
    for k in range(n):
        key = k == n // 2; g = .035 if k not in (0, n - 1) else 0; u, v = A0 + (PI - 2 * A0) * (k + (g if k else 0)) / n, A0 + (PI - 2 * A0) * (k + 1 - (g if k < n - 1 else 0)) / n
        t = lime(k * 1.7, seed, 3) * (1.10 if key else 1); w, o = (HALF_ + .012, -.06) if key else (HALF_, 0); i = w - CH
        aim(p, [q(u, o, -i), q(v, o, -i), q(v, o, i), q(u, o, i)], [t * f for f in (.82, .90, .90, .82)], c)
        for s in (-1, 1):
            aim(p, [q(u, o, s * i), q(v, o, s * i), q(v, o + CH, s * w), q(u, o + CH, s * w)], t * 1.45, (0, S, s * 4))
            aim(p, [q(u, o + CH, s * w), q(v, o + CH, s * w), q(v, 0, s * w, 1), q(u, 0, s * w, 1)], [t * f for f in (1.1, 1.05, .8, .8)], q(u, 0, s * 9))
    return p.done(.40, .38, dirt=.7)


def springer(p, arms, s=0):
    """The first three courses of the ribs where they still are one stone. arms: (direction, origin)."""
    ys = [S - .01, 3.42, 3.84, Y0 + .012]; w, i = HALF_, HALF_ - CH
    for (dx, dz), (ox, oz) in arms:
        at = lambda r, c, y: (ox + dx * r - dz * c, y, oz + dz * r + dx * c)
        for j, (a, b) in enumerate(zip(ys, ys[1:])):
            e, f = soffit(a), soffit(b); up = .19 * (j == 2); t = lime(ox + dx * 3 + j, oz + dz * 5, 4 + s); out = lambda c: at(9, c, a - 3)
            aim(p, [at(e, -i, a), at(e, i, a), at(f, i, b), at(f, -i, b)], [t * k for k in (.85, .85, 1.0, 1.0)], out(0))
            for q in (-1, 1):
                aim(p, [at(e, q * i, a), at(f, q * i, b), at(f + CH, q * w, b), at(e + CH, q * w, a)][:2] + [at(f - CH, q * w, b), at(e - CH, q * w, a)], t * 1.4, at(3, q * 3, a))
                aim(p, [at(.05, q * w, a), at(e - CH, q * w, a), at(f - CH, q * w, b), at(.05, q * w, b + up)], [t * k for k in (.7, .95, 1.05, .8)], at(.3, q * 9, a))


ALL = [((1, 0), (0, 0)), ((-1, 0), (0, 0)), ((0, 1), (0, 0)), ((0, -1), (0, 0))]


def pillar():
    """Thick as three men: brick between courses of stone, bound with iron. The floods have been up to its third course."""
    p = Kit('pillar', 62); c, b = .53, .16
    plan_ = lambda q, k=b: [(-q + k, -q), (q - k, -q), (q, k - q), (q, q - k), (q - k, q), (k - q, q), (-q, q - k), (-q, k - q)]
    with p.stand():
        for y0, y1, q in ((0, .30, .660), (.30, LINE, .615), (LINE, .92, .575)):
            t = lime(q * 20, y0); p.sweep(plan_(q, .18), [(0, y0 + .003, .55), (0, y1 - .018, 1.0), (-.020, y1 - .003, 1.45)], wet(t, (y0 + y1) / 2), cap=False); p.face([(x, y, y1 - .003) for x, y in plan_(q - .020, .18)], wet(t * 1.2, y1))
        p.sweep(plan_(c - .012), [(0, .90), (0, 2.48)], MORTAR * .7)
    n = 9; h = (2.46 - .93) / n; w = c - b
    for k in range(4):
        with p.moved(rot=(0, 90 * k, 0)):
            for j in range(n):
                y = .93 + j * h; cut = (-w, .02, w) if (j + k) % 2 else (-w, -.20, .18, w)
                for u, v in zip(cut, cut[1:]): t = clay(u + k, y, 2); p.face([(u + .007, y + .011, c), (v - .007, y + .011, c), (v - .007, y + h - .011, c), (u + .007, y + h - .011, c)], [t * f for f in (.8, .85, 1.15, 1.1)])
        with p.moved(rot=(0, 90 * k + 45, 0)):
            e, g = (2 * c - b) * math.sqrt(.5), b * math.sqrt(.5)
            for j in range(n): y = .93 + j * h; t = clay(j, k, 3) if j % 3 else lime(j, k, 3) * .9; quad(p, -g + .005, g - .005, y + .011, y + h - .011, e, [t * f for f in (.8, .8, 1.2, 1.2)])
    iron = blend(FE, RUST, .35)
    with p.stand():
        for y in (1.30, 2.18): p.sweep(plan_(c), [(.016, y), (.016, y + .080, 1.0), (.002, y + .086, 1.7)], iron)
        p.sweep(plan_(.545), [(-.03, 2.44, .6), (.018, 2.49, 1.3), (-.02, 2.55, .8), (.09, 2.84, 1.1)], LIME * .95); p.sweep(rect(1.32, 1.32), [(-.24, 2.825, .4), (-.02, 2.835, .5), (0, 2.85, .9), (0, 2.955, 1.1), (-.03, 2.985, 1.6), (-.12, S, 1.3)], LIME * 1.02, cap=1)
    for k in range(4):
        with p.moved(rot=(0, 90 * k, 0)):
            p.stud(0, 1.342, c + .015, .030, iron * 1.6, .9); p.stud(0, 2.222, c + .015, .030, iron * 1.6, .9)
            with p.moved((0, 2.58, .535), (17, 0, 0)): shell(p, 0, 0, 0, .25, LIME * 1.15, 4, 66, 1.4)
    springer(p, ALL)
    return p.done(.40, .30, dirt=.8)


def respond():
    """Half a pillar at the wall; a porter of stone sleeps under the ribs, as in the halls outside. Origin on the boundary."""
    p = Kit('respond', 63); p.wrap([(0, 0), (0, 2.3)], .84, .60, MORTAR * .5)
    pier_block(p, 1.10, .82, 0, .30, lime(0, 0)); pier_block(p, 1.02, .78, .30, LINE, lime(1, 0) * 1.05)
    for k, (a, b) in enumerate(zip((.60, .94, 1.34, 1.70), (.94, 1.34, 1.70, 2.06))): pier_block(p, .90 if k % 2 else .96, .68 if k % 2 else .72, a, b, lime(k * 3, a, 2))
    t = LIME * .98; p.wrap([(-.08, 2.045, .6), (.025, 2.07, .7), (.040, 2.11, 1.4), (.015, 2.15, .8), (0, 2.20, .9)], .92, .70, t); p.wrap([(0, 2.18), (0, 2.82)], .66, .52, t * .7)
    sleeper(p, 2.50, .52, 1.42, t * 1.1)
    for s in (-1, 1): p.sweep([(s * .37 - .09, 2.20), (s * .37 + .09, 2.20), (s * .37 + .14, 2.82), (s * .37 - .14, 2.82)], [(0, 0), (0, .60, 1.0), (-.03, .64, 1.4)], t * .9, cap=1.0)
    p.wrap([(-.27, 2.775, .4), (-.01, 2.79, .6), (0, 2.82, 1.2), (0, 2.94, 1.0), (-.02, 2.97, 1.5), (-.10, S, 1.2)], 1.16, .87, t, top=1)
    springer(p, [((0, 1), (0, 0)), ((1, 0), (0, EDGE_)), ((-1, 0), (0, EDGE_))])
    return p.done(.40, .30, dirt=.9)


def corner():
    """In the corners of the hall: a quarter of a pillar. Origin on the corner, the room toward +x and +z."""
    p = Kit('corner', 64); O = (9, 1, 9)
    for g in ([(.62, 0, 0), (.62, 0, .62), (.62, 2.84, .62), (.62, 2.84, 0)], [(0, 0, .62), (.62, 0, .62), (.62, 2.84, .62), (0, 2.84, .62)]): aim(p, g, MORTAR * .5, O, False)
    for k, (a, b) in enumerate(zip((0, .30, LINE, 1.0, 1.4, 1.8, 2.2, 2.6), (.30, LINE, 1.0, 1.4, 1.8, 2.2, 2.6, 2.84))):
        q = (.80, .75, .70, .66)[min(k, 2 + k % 2)]; t = lime(k * 3, a, 7); e = .016
        for f in ([(q, a + .004, 0), (q, a + .004, q), (q, b - e, q), (q, b - e, 0)], [(0, a + .004, q), (q, a + .004, q), (q, b - e, q), (0, b - e, q)]): aim(p, f, wet(t, a + .01), O)
        for f in ([(q, b - e, 0), (q, b - e, q), (q - e, b, q - e), (q - e, b, 0)], [(0, b - e, q), (q, b - e, q), (q - e, b, q - e), (0, b, q - e)], [(0, b, 0), (q - e, b, 0), (q - e, b, q - e), (0, b, q - e)]): aim(p, f, wet(t * 1.4, b - .02), (5, 9, 5))
    for y0, y1, a, b, f in ((2.80, 2.86, .70, .84, .7), (2.86, 2.96, .84, .84, 1.0), (2.96, S, .84, .78, 1.5)):
        for g in ([(a, y0, 0), (a, y0, a), (b, y1, b), (b, y1, 0)], [(0, y0, a), (a, y0, a), (b, y1, b), (0, y1, b)]): aim(p, g, LIME * f, O)
    aim(p, [(0, S, 0), (.78, S, 0), (.78, S, .78), (0, S, .78)], LIME * 1.2, (0, 9, 0))
    springer(p, [((1, 0), (0, EDGE_)), ((0, 1), (EDGE_, 0))], 2)
    return p.done(.35, .30, dirt=.9)


# ---------------------------------------------------------------- walls and floor
def reach_(y, a, x): return x if y < S else min(x, a * math.sqrt(max(0, 1 - ((y - S) / RI) ** 2)) + .10)


def masonry(p, X, a, wash, s, door=False):
    """Hewn stone below, a ledge, brick up to the arch. X: half its width between the piers, a: half the arch over it."""
    F = FACE; parts = [(-X, X)] if not door else [(-X, -1.2), (1.2, X)]
    for u, v in parts:
        quad(p, u, v, 1.20, 1.37, F - .022, MORTAR * .4, False); sheet(p, u, v, 0, 1.24, F - .03, 1, 2, lambda i, j: wet(MORTAR * .55, j * 1.24)); ashlar(p, u, v, ROWS, F - .03, F + .016, 1.15, s); n = max(1, round((v - u) / 1.3))
        for k in range(n): c, d = u + (v - u) * k / n + .004, u + (v - u) * (k + 1) / n - .004; p.run([(F + .01, 1.215, .5), (F + .046, 1.235, .7), (F + .048, 1.292, 1.1), (F + .035, 1.312, 1.7), (F - .02, 1.325, 1.3)], c, d, lime(c, 1.3))
    def spans(y):
        e = reach_(y, a, X)
        return [(-e, e)] if not door or y > 3.52 else [(-e, -1.2), (1.2, e)]
    bricks(p, spans, 1.32, 6.32, F, .50, .185, wash=wash, s=s)


def wall_a():
    p = Kit('wall_a', 65); masonry(p, 2.80, BI, lambda x, y: y > 1.6 and fuzz(x * .45, y * .5, 4.4) + .05 * (y - 3) > -.02, 2.0)
    cross_plate(p, 0, 4.55, FACE + .006, .26)
    return p.done(.40, .34, dirt=.8)


def wall_b():
    """A round arch that has been walled up, from the other side."""
    p = Kit('wall_b', 66); F, R, SP = FACE, 1.45, 2.40; masonry(p, 2.80, BI, lambda x, y: math.hypot(x, max(0, y - SP)) < R or (y > 2.4 and fuzz(x * .5, y * .5, 9.2) > .02), 6.0)
    ring(p, 0, SP, R, R, .30, F, F + .075, 15, lambda x, y: clay(x, y) * 1.1, F - .01, skip=(7,))
    for s in (-1, 1):
        for k in range(3): w = .30 if k % 2 else .42; a, b = sorted((s * R, s * (R + w))); stone(p, a, b, 1.33 + k * .357, 1.33 + (k + 1) * .357 - .008, F - .01, F + .075, lime(s * 2 + k, k, 4))
    p.sweep([(-.11, SP + R - .04), (.11, SP + R - .04), (.16, SP + R + .36), (-.16, SP + R + .36)], [(0, F), (0, F + .09, 1.0), (-.016, F + .105, 1.5)], LIME, cap=1.1)
    bricks(p, lambda y: [(-q, q)] if (q := R if y < SP else math.sqrt(max(0, R * R - (y - SP) ** 2)) - .02) > .1 else [], 1.33, SP + R, F + .012, .44, .170, wash=lambda x, y: False, s=9.0, floor=False)
    return p.done(.40, .34, dirt=.8)


def endwall():
    p = Kit('endwall', 67); masonry(p, 3.58, AI, lambda x, y: y > 1.5 and fuzz(x * .40, y * .5, 6.1) + .06 * (y - 3) > .0, 12.0)
    for x in (-1.9, 1.9): cross_plate(p, x, 4.0, FACE + .006, .24)
    return p.done(.40, .34, dirt=.8)


def gate():
    """The end walls round a door: a relieving arch over the game's own casing."""
    p = Kit('gate', 68); F = FACE; masonry(p, 3.58, AI, lambda x, y: y > 2.2 and abs(x) > 1.2 and fuzz(x * .5, y * .5, 1.7) + .06 * (y - 3) > .04, 15.0, True)
    ring(p, 0, 3.55, 1.92, 1.72, .34, F, F + .07, 19, lambda x, y: lime(x * 3, y, 4), F, skip=(9,)); p.sweep([(-.13, 5.22), (.13, 5.22), (.19, 5.68), (-.19, 5.68)], [(0, F), (0, F + .10, 1.0), (-.018, F + .12, 1.5)], LIME * 1.05, cap=1.1); keyhole(p, 0, 5.46, F + .12, .9, LIME * 1.25, BLACK)
    for s in (-1, 1):
        a, b = sorted((s * 1.92, s * 2.36)); stone(p, a, b, 3.27, 3.54, F - .01, F + .10, LIME * 1.05); aim(p, [(s * 1.2, 0, 0), (s * 1.2, 0, F), (s * 1.2, 3.5, F), (s * 1.2, 3.5, 0)], LIME * .5, (0, 1, 0))
    aim(p, [(-1.2, 3.5, 0), (1.2, 3.5, 0), (1.2, 3.5, F), (-1.2, 3.5, F)], LIME * .4, (0, 0, 0)); quad(p, -1.25, 1.25, 3.5, 3.60, F - .016, MORTAR * .5, False); p.face([(-1.25, .006, F + .02), (1.25, .006, F + .02), (1.25, .006, 0), (-1.25, .006, 0)], LIME * .35)
    return p.done(.40, .34, dirt=.8)


def floor_(name, seed, middle):
    """Worn flags, one bay of them. In the middle aisle a gutter of brick with a grating runs to the exit."""
    p = Kit(name, seed)
    def lay(x0, x1, z0, z1, y, tone, ao=False): p.face([(x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0)], tone, ao)
    lay(-AX, AX, -BZ, BZ, .004, MORTAR * .22)
    def flags(x0, x1):
        n = round((x1 - x0) / .92); w = (x1 - x0) / n
        for i in range(n):
            z = -BZ; a, b = x0 + i * w, x0 + (i + 1) * w
            while z < BZ - .01:
                l = rng.uniform(.75, 1.45); l = BZ - z if BZ - z - l < .6 else l; t = blend(rgb('#76685a'), rgb('#4a4038'), .5 + 1.1 * fuzz(a * .8, z * .8, 2)) * rng.uniform(.72, 1.15)
                if rng.random() < .10: t = blend(t, WINE, .25) * .8     # what has run out here in two hundred years
                y = .020 + rng.uniform(-.006, .006); g = .013; q = lambda: rng.uniform(0, .02)
                p.face([(a + g, y, z + l - g - q()), (b - g - q(), y, z + l - g), (b - g, y, z + g + q()), (a + g + q(), y, z + g)], [t * rng.uniform(.8, 1.2) for _ in range(4)]); z += l
    if not middle: flags(-AX, AX); return p.done(.10, .9, dirt=.6)
    flags(-AX, -.42); flags(.42, AX); iron = blend(FE, RUST, .30)
    lay(-.15, .15, -BZ, BZ, .009, rgb('#0b0f0d'))
    for s in (-1, 1):
        a, b = sorted((s * .150, s * .184)); lay(a, b, -BZ, BZ, .026, iron * 1.2)
        for k in range(36): z = -BZ + k * 2 * BZ / 36; t = clay(s, z, 1) * .62; a, b = sorted((s * .192, s * .410)); lay(a, b, z + .010, z + 2 * BZ / 36 - .010, .020 + rng.uniform(-.004, .003), [t * f for f in (.9, 1.1, 1.1, .9)])
    for k in range(32): z = -BZ + (k + .5) * 2 * BZ / 32; lay(-.152, .152, z - .030, z + .030, .023, iron * rng.uniform(.75, 1.25))
    return p.done(.10, .9, dirt=.5)


# ---------------------------------------------------------------- the great tuns
def tap(p, x, y, z, s=1.0):
    p.mat = 'brass'; p.pipe([(x, y, z - .02), (x, y, z + .12 * s)], .036 * s, GOLD, 8); sleeve(p, (x, y, z + .06 * s), (0, 0, 0), .036 * s, .035 * s, GOLD * 1.2, 8, 1.6)
    p.pipe([(x, y + .012 * s, z + .11 * s), (x, y - .035 * s, z + .135 * s), (x, y - .125 * s, z + .13 * s)], lambda t: (.030 - .007 * t) * s, GOLD * 1.1, 7); p.pipe([(x, y + .01 * s, z + .10 * s), (x, y + .10 * s, z + .10 * s)], .015 * s, GOLD, 5); p.pipe([(x - .08 * s, y + .105 * s, z + .10 * s), (x + .08 * s, y + .105 * s, z + .10 * s)], .018 * s, GOLD * 1.3, 5); p.mat = 'walnut'


def tun(name, face):
    """Twice as high as a man. Origin on the floor at its back."""
    p = Kit(name, 71 + face); CY, D = 1.92, 2.45; wood, iron = OAK * (1.02 if face else .90), blend(FE, RUST, .3); R = lambda z: 1.56 - .15 * (2 * z / D - 1) ** 2; Z = D - .09
    rows = [(R(0), 0, wood * .5)]
    for z in (.22, .70, 1.62, 2.12):
        rows += [(R(z), z, wood * .72), (R(z) + .020, z, iron * .8), (R(z + .1) + .020, z + .10, iron * 1.45), (R(z + .1), z + .10, wood * .72)]
        if z == .70: rows.append((R(1.22), 1.22, wood * 1.12))
    with p.moved((0, CY, 0)):
        drum(p, rows + [(1.41, D, wood * 1.6), (1.31, D, wood * 1.35), (1.30, Z, wood * .35)], 26, .15); planks(p, 1.30, Z, wood * .95, 9); p.face(disc(1.31, 16, 0, 0, Z - .012), OLD * .15, False)
        if not face:  # the hotel's monogram, a bar across, a hatch closed three times
            p.sweep(rect(2.44, .23, 0, -.02), [(0, Z), (0, Z + .058, 1.0), (-.018, Z + .075, 1.6)], wood * 1.15, cap=1.15)
            for x in (-1.08, -.54, .54, 1.08): p.stud(x, -.02, Z + .075, .040, iron * 1.4, .6)
            p.mat = 'brass'
            with p.moved((0, .60, 0)): p.turn([(.27, Z), (.265, Z + .032, 1.3), (.235, Z + .037, 1.6), (.225, Z + .022, .6), (0, Z + .022, .45)], GOLD * .75, 14)
            monogram(p, 0, .60, Z + .036, .30, GOLD * 1.2); p.mat = 'walnut'
            for s in (-1, 1): p.pipe(spiral(s * .52, .60, .11, s, 1, 1.15, 9, Z + .012, [(.20, -.04), (.42, -.22), (.52, -.40)]), fat(.034, .3), wood * 1.6, 4); p.pipe(spiral(s * .30, .98, .07, s, 1, 1.0, 7, Z + .012, [(.12, -.02), (.26, -.09), (.38, -.20)]), fat(.022, .3), wood * 1.5, 4)
            y = -.58; p.sweep(notched(.70, .62, 0, y, .12), [(0, Z), (-.034, Z + .032, 1.5)], wood * 1.2, cap=.4); p.sweep(notched(.58, .50, 0, y, .10), [(0, Z + .028), (-.014, Z + .046, 1.5)], wood * 1.25, cap=1.05)
            for q in (-.17, .17): p.block(.80, .055, .026, 0, y + q, Z + .058, iron, 'B'); p.stud(-.36, y + q, Z + .07, .022, iron * 1.7, .8); p.stud(.36, y + q, Z + .07, .022, iron * 1.7, .8)
        else:  # a face, carved out of one plank long ago, asleep; the wine comes out of its mouth
            t = wood * 1.35; p.sweep(oval(1.30, 1.62, 18, 0, .10), [(.03, Z, .5), (0, Z + .05, 1.0), (-.03, Z + .07, 1.6), (-.075, Z + .05, .7), (-.095, Z + .015, .5)], wood * 1.1, cap=.42)
            first = len(p.tones); t = wood * 1.55; sleeper(p, .10, Z - .02, 2.75, t); p.tones[first:] = [t * np.clip(q / t, .05, 2) ** 1.7 for q in p.tones[first:]]
            for s in (-1, 1):
                p.pipe(spiral(s * .84, .52, .12, s, 1, 1.15, 9, Z + .012, [(.10, -.20), (.12, -.50), (.02, -.80)]), fat(.050, .3), t, 4); p.pipe(spiral(s * .72, -.62, .09, s, -1, 1.0, 7, Z + .012, [(-.12, .02), (-.30, -.06)]), fat(.040, .3), t, 4)
                for a, b, q in ((.46, .92, -38), (.90, .10, -95), (.80, -.32, -140)): 
                    vine(p, s * a, b, Z + .004, .26, s * q, t)
                for i, j in ((0, 0), (1, 0), (2, 0), (.5, 1), (1.5, 1), (1, 2)): p.stud(s * .60 + (i - 1) * .085, -.86 - .072 * j + .06, Z + .012, .052, WINE * 1.1, .9)
    for z in (.55, 1.95):
        for s in (-1, 1): q = [(s * .45, 0), (s * 1.42, 0), (s * 1.42, 1.28), (s * 1.12, .86), (s * .78, .60), (s * .45, .45)]; q = q if s > 0 else q[::-1]; p.sweep(q, [(0, z - .13), (0, z + .13, .8), (-.016, z + .15, 1.5)], OLD * 1.2, cap=1.1)
        p.block(.9, .30, .20, 0, .15, z, OLD * 1.2, 'BDLR')
    y = CY - .58 if not face else CY + .10 - .56
    tap(p, 0, y, Z + (.05 if not face else .42), 1.5)
    if not face: bucket(p, 0, 0, Z + .20, .19, .30, OAK * .9, (0, 30, 0), False)
    else: cask_up(p, .0, Z + .22, .20, .34, OAK * .8)
    return p.done(.45, .28, dirt=.6)


def vine(p, x, y, z, s, turn, tone):
    """A carved vine leaf, folded up along its middle."""
    half = [(0, -.30), (.20, -.52), (.34, -.20), (.66, -.12), (.42, .14), (.48, .50), (.18, .42), (0, .92)]; line = half + [(-a, b) for a, b in half[-2:0:-1]]
    with p.moved((x, y, z), (0, 0, turn)):
        for i, (a, b) in enumerate(zip(line, line[1:] + line[:1])): aim(p, [(0, .02 * s, .16 * s), (a[0] * s, a[1] * s, .03 * s), (b[0] * s, b[1] * s, .03 * s)], [tone * 1.35, tone * (.65 if i % 2 else 1.05), tone * (1.05 if i % 2 else .65)], (0, 0, 9))


def cask_up(p, x, z, r, h, tone, sides=10, turn=0, lid=True):
    with p.stand(x, 0, z, (0, turn, 0)): cask(p, r, h, tone, sides, (.14, .80), 4, lid, .045)


# ---------------------------------------------------------------- somebody lives here
DOOR = 112
CY_, D_, RIN, FLOOR = 2.15, 4.50, 1.76, .92
LAMP_AT = (-.62, FLOOR + .80, -3.62)


def giant():
    """The largest tun. Its front has swung open; inside is a room with a bed, a lamp, a chair and flowered paper. Origin on the floor under its front."""
    p = Kit('giant', 77); wood, iron = OAK * .92, blend(FE, RUST, .3); R = lambda z: 2.05 - .17 * (2 * (z + D_) / D_ - 1) ** 2; B = -D_ + .40
    rows = [(1.77, -D_ + .10, wood * .3), (1.77, -D_, wood * 1.2), (R(-D_), -D_, wood * 1.4)]
    for z in (-4.28, -3.45, -2.40, -1.16, -.34): rows += [(R(z), z, wood * .72), (R(z) + .024, z, iron * .8), (R(z + .12) + .024, z + .12, iron * 1.45), (R(z + .12), z + .12, wood * .72)] + ([(R(-1.8), -1.8, wood * 1.1)] if z == -2.40 else [])
    with p.moved((0, CY_, 0)):
        drum(p, rows + [(1.88, 0, wood * 1.7), (RIN, 0, wood * 1.5), (RIN, -.10, wood * .8)], 32, .15)
        with p.moved((0, 0, -D_), BACK): planks(p, 1.77, -.10, wood * .8, 9); p.sweep(rect(3.3, .26), [(0, -.10), (0, -.03), (-.018, -.012, 1.6)], wood, cap=1.1)   # the lamp shines through its cracks
    # ---- the room
    ang = lambda y: math.acos((CY_ - y) / RIN); low, rail = ang(FLOOR), ang(FLOOR + .82); at = lambda a, z, o=0: (s * (RIN - o) * math.sin(a), CY_ - (RIN - o) * math.cos(a), z)
    stops = [low, (low + rail) / 2, rail, math.radians(100), math.radians(121), math.radians(142), math.radians(161), PI]; n = 13; zs = [-.10 + (B + .10) * k / n for k in range(n + 1)]
    for s in (-1, 1):
        for i, (a, b) in enumerate(zip(stops, stops[1:])):
            for j, (u, v) in enumerate(zip(zs, zs[1:])):
                t = SAGE * (.95 if j % 2 else .82) if i < 2 else (ROSE if j % 2 else STRAWP) * (.92 + .5 * fuzz(a * 2, u, s)) if i < 5 else STRAWP * (.62 + .08 * (j % 2))
                aim(p, [at(a, u), at(b, u), at(b, v), at(a, v)], t, (0, CY_, (u + v) / 2))
        for a, r_, t in ((rail, .030, WOOD * 1.5), (stops[5], .022, GOLD * .7)): p.pipe([at(a, -.08, .012), at(a, B, .012)], r_, t, 4)
        for j in range(0, n, 2):  # sprigs on the light stripes
            for k in (0, 1, 2):
                a = math.radians(88 + 19 * k); z = (zs[j] + zs[j + 1]) / 2; e = math.radians(3.0)
                aim(p, [at(a - e, z, .036), at(a, z - .035, .036), at(a + e * 1.3, z, .036), at(a, z + .035, .036)], ROSE * 1.1, (0, CY_, z), False)
                for q in (-1, 1): aim(p, [at(a - e * 1.6, z, .036), at(a - e * .6, z + q * .070, .036), at(a - e * .1, z + q * .028, .036)], SAGE * 1.1, (0, CY_, z), False)
    m = 12
    for k in range(m):  # the wall at the back
        a, b = -RIN + 2 * RIN * k / m, -RIN + 2 * RIN * (k + 1) / m; f = lambda x: math.sqrt(max(0, RIN * RIN - x * x)); g = lambda x: max(FLOOR, CY_ - f(x)); y = FLOOR + .82
        if min(g(a), g(b)) < y - .01: p.face([(a, min(y, g(a)), B), (b, min(y, g(b)), B), (b, y, B), (a, y, B)], SAGE * (.95 if k % 2 else .82))
        p.face([(a, max(y, g(a)), B), (b, max(y, g(b)), B), (b, CY_ + f(b), B), (a, CY_ + f(a), B)] if f(a) > .01 and f(b) > .01 else [(a, max(y, g(a)), B), (b, max(y, g(b)), B), (b, CY_ + f(b), B)] if f(a) < .01 else [(a, max(y, g(a)), B), (b, CY_, B), (a, CY_ + f(a), B)], (ROSE if k % 2 else STRAWP) * (1.0 + .4 * fuzz(a, 3)))
    p.block(3.3, .05, .03, 0, FLOOR + .83, B + .015, WOOD * 1.5, 'BLR'); half = RIN * math.sin(low)
    for k in range(8):  # boards
        a, b = -half + 2 * half * k / 8 + .004, -half + 2 * half * (k + 1) / 8 - .004; t = WOOD * rng.uniform(1.0, 1.7); p.face([(a, FLOOR, -.04), (b, FLOOR, -.04), (b, FLOOR, B), (a, FLOOR, B)], t)
    arc = [(RIN * math.sin(a), CY_ - RIN * math.cos(a)) for a in (-low + 2 * low * k / 8 for k in range(9))]; p.face([(x, y, -.04) for x, y in arc], wood * .9); p.block(2 * half, .055, .05, 0, FLOOR - .02, -.03, WOOD * 1.9, 'BLR')
    window(p, -.06, 2.52, B + .004); bed(p, .72, B + .06); chair(p, -.66, FLOOR, -1.62, 38)
    with p.stand(-.55, FLOOR + .006, -2.62): p.sweep(oval(1.10, 1.75, 16), [(0, 0), (-.03, .008, 1.0), (-.12, .010, 1.0)], QUILT[0] * .8); p.sweep(oval(.86, 1.51, 16), [(0, .010), (-.16, .012)], QUILT[5] * .8); p.sweep(oval(.54, 1.19, 16), [(0, .012), (-.1, .013)], QUILT[2], cap=.9)
    x, y, z = LAMP_AT; y0 = FLOOR + .50   # a keg does for a night table; on it the lamp, a cup, an alarm clock
    with p.stand(x, FLOOR, z): cask(p, .23, .48, OAK * 1.2, 12, (.14, .80), 4, False, .045); p.turn([(.24, .478, .6), (.262, .482, .9), (.262, .505, 1.5), (0, .506, 1.2)], WOOD * 1.8, 12)
    p.mat = 'brass'; spindle(p, x, y0, z, [(.085, .005, .9), (.080, .025, 1.4), (.025, .045, .9), (.020, .10, 1.2), (.062, .14, .9), (.070, .175, 1.3), (.040, .205, 1.4), (.046, .235, 1.6), (0, .235)], GOLD, 10); p.mat = 'glow-lamp'; spindle(p, x, y0, z, [(.040, .232), (.095, .285), (.105, .345), (.070, .42), (.034, .47), (.030, .53), (0, .53)], PAGE, 10)
    p.mat = 'walnut'; spindle(p, x + .16, y0 + .006, z + .10, [(.028, 0, .8), (.036, .07, 1.3), (.030, .07, .8), (0, .055, .3)], CREAM * 1.3, 7)
    for s, q in ((0, 12), (.13, -6)): shoe(p, .12 + s, FLOOR + .008, -2.02 + .05 * s, 180 + q, ROSE * .9, .95)   # slippers, side by side, as in every bedroom upstairs
    # ---- its front, swung open
    with p.moved((1.90, CY_, .06), (0, DOOR, 0)), p.moved((-1.80, 0, 0)):
        T = .065; r = 1.75
        drum(p, [(r - .02, -T, wood * 1.3), (r, -T + .01, wood * 1.5), (r, T - .01, wood * 1.4), (r - .02, T, wood * 1.6)], 32, .08); planks(p, r - .02, T, wood, 9); p.face(disc(r - .01, 20, 0, 0, T - .012), OLD * .15, False)
        p.sweep(rect(3.10, .26, 0, 0), [(0, T), (0, T + .05), (-.018, T + .066, 1.6)], wood * 1.15, cap=1.15); p.mat = 'brass'; p.sweep(notched(.52, .30, 0, .62, .05), [(0, T), (-.006, T + .020, 1.4)], GOLD * .8, cap=.9); p.mat = 'walnut'; tap(p, 0, -.72, T, 1.5)
        with p.moved(rot=BACK):  # inside it is papered like the room
            for k in range(m):
                a, b = -r + .02 + 2 * (r - .02) * k / m, -r + .02 + 2 * (r - .02) * (k + 1) / m; f = lambda x: math.sqrt(max(0, (r - .02) ** 2 - x * x)); lo, hi = -.41, -.36
                t = (ROSE if k % 2 else STRAWP) * (1.0 + .4 * fuzz(a, 5)); u = [(a, max(hi, -f(a))), (b, max(hi, -f(b))), (b, f(b)), (a, f(a))]; aim(p, [(x, y, T) for x, y in u], t, (0, 0, 9))
                if f(a) > .41 and f(b) > .41: aim(p, [(a, -f(a), T), (b, -f(b), T), (b, lo, T), (a, lo, T)], SAGE * (.95 if k % 2 else .82), (0, 0, 9))
            p.block(3.3, .055, .03, 0, -.385, T + .015, WOOD * 1.5, 'BLR'); p.sweep(oval(2 * r - .04, 2 * r - .04, 32), [(0, T), (-.02, T + .03, 1.4), (-.09, T + .03, 1.1), (-.10, T, .8)], WOOD * 1.3)
            p.block(1.0, .10, .025, .10, .72, T + .012, WOOD * 1.6, 'B'); p.mat = 'brass'
            for x in (-.28, .10, .48): p.pipe([(x, .72, T + .02), (x, .70, T + .09), (x, .745, T + .115)], .011, GOLD, 4)
            p.mat = 'walnut'; coat(p, .10, .70, T + .075); hat(p, -.28, .78, T + .10)
    for y in (CY_ + .95, CY_ - .95): p.pipe([(1.86, y - .11, .10), (1.86, y + .11, .10)], .045, iron * 1.4, 6)
    # ---- what carries it, and what it carries
    for z in (-3.85, -.75):
        for s in (-1, 1): q = [(s * .45, 0), (s * 1.95, 0), (s * 1.95, 1.62), (s * 1.62, .98), (s * 1.1, .48), (s * .45, .20)]; q = q if s > 0 else q[::-1]; p.sweep(q, [(0, z - .17), (0, z + .17, .8), (-.018, z + .19, 1.5)], OLD * 1.25, cap=1.1)
        with p.moved((0, 0, 2 * z), BACK):
            for s in (-1, 1): q = [(s * .45, 0), (s * 1.95, 0), (s * 1.95, 1.62), (s * 1.62, .98), (s * 1.1, .48), (s * .45, .20)]; q = q if s > 0 else q[::-1]; p.face([(a, b, z + .17) for a, b in q], OLD)
    for z, h in ((.62, .30), (.27, .60)): p.block(1.15, .05, .36, -.05, h - .025, z, NEW * .62, 'B'); p.block(1.05, h - .05, .30, -.05, (h - .05) / 2, z, OLD * 1.3, 'BTD')   # steps, sawn from staves
    p.face([(-.62, .027, 1.42), (.52, .027, 1.42), (.52, .027, .86), (-.62, .027, .86)], QUILT[3] * .55); p.face([(-.54, .029, 1.36), (.44, .029, 1.36), (.44, .029, .92), (-.54, .029, .92)], QUILT[1] * .5)   # a doormat
    for s, q in ((0, 8), (.17, -5)): shoe(p, .74 + s, .024, .52 - .04 * s, 180 + q, rgb('#3a2a20') * 1.3, 1.12)   # boots, wet to the ankle, and the milk
    bottle(p, 1.00, .024, .24, .27, CREAM * 1.35, sides=8)
    p.mat = 'brass'; x_, y_ = 1.42, 3.62; p.pipe([(x_, y_, .0), (x_, y_ + .02, .10), (x_, y_ - .05, .12)], .010, GOLD, 4)   # a bell from the rooms upstairs hangs at the door
    with p.moved((x_, y_ - .18, .12), UP): p.turn([(.085, 0, 1.7), (.060, .034, .95), (.050, .080, 1.1), (.030, .112, 1.4), (0, .122, 1.3)], GOLD * 1.1, 10); p.turn([(0, .07, .2), (.082, 0, .35)], GOLD, 10)
    p.mat = 'walnut'; p.pipe([(x_, y_ - .13, .12), (x_ + .004, y_ - .55, .125), (x_, y_ - .95, .12)], .008, ROSE * 1.4, 4)
    with p.stand(-.25, 0, -1.30):  # the head of a pillar that is no longer there
        p.sweep(rect(1.24, 1.24), [(0, 3.95, .5), (0, 4.06, .9), (.10, 4.10, 1.3), (.24, 4.20, 1.1), (.24, Y0 + .02, 1.4)], LIME, cap=1)
        for s in (-1, 1): p.sweep(rect(.16, 1.9, s * .74, 0), [(0, 3.90, .7), (0, 4.03, 1.0), (-.02, 4.05, 1.5)], OLD * 1.5, cap=1.3)   # and the beams that spread its load over the staves
    return p.done(.45, .30, [((x, y0 + .42, z + .12), WARM, 1.3, 2.9)], dirt=.35)


def window(p, x, y, z):
    """There is no window down here. So one has been painted, and curtains put to it."""
    w, h = .50, .62; night, dawn = rgb('#2b4a6a'), rgb('#c98a4e')
    for k in range(4): p.face([(x - w / 2, y - h / 2 + h * k / 4, z), (x + w / 2, y - h / 2 + h * k / 4, z), (x + w / 2, y - h / 2 + h * (k + 1) / 4, z), (x - w / 2, y - h / 2 + h * (k + 1) / 4, z)], blend(dawn, night, k / 3) * 1.2, False)
    p.face([(x - w / 2, y - h / 2, z + .002), (x + w / 2, y - h / 2, z + .002), (x + w / 2, y - h * .20, z + .002), (x + .08, y - h * .10, z + .002), (x - .10, y - h * .24, z + .002), (x - w / 2, y - h * .16, z + .002)], SAGE * .6, False); p.face([(x - .12 + .045 * math.cos(a), y - .01 + .045 * math.sin(a), z + .001) for a in (k / 8 * math.tau for k in range(8))], PAGE * 1.4, False)
    p.sweep(rect(w, h, x, y), [(.05, z), (.05, z + .03, 1.1), (0, z + .035, 1.4), (0, z, .6)], CREAM * .9); p.block(.022, h, .016, x, y, z + .012, CREAM, 'BTD'); p.block(w, .022, .016, x, y, z + .012, CREAM, 'BLR')
    p.pipe([(x - .52, y + h / 2 + .10, z + .06), (x + .52, y + h / 2 + .10, z + .06)], .012, GOLD, 5)
    for s in (-1, 1): p.grid([[(x + s * (.47 - .24 * q * (1 - .55 * math.sin(PI * min(1, v * 1.5)))), y + h / 2 + .09 - v * .86, z + .05 + .022 * (-1) ** j) for j, q in enumerate((0, .2, .4, .6, .8, 1))][::-s] for v in (1, .66, .33, 0)], lambda i, j: QUILT[0] * (1.4 if j % 2 else .8))


def bed(p, x, z):
    """Made of an old rack. Somebody has just got up: the pillow still knows it."""
    w, l, f = .88, 1.95, FLOOR; q = x - w / 2; r = x + w / 2; e = z + l; m = f + .50
    for a, h in ((z, 1.0), (e, .66)):
        p.sweep(rect(w, h - .12, x, f + .08 + h / 2), [(0, a - .02), (0, a + .02), (-.01, a + .028, 1.4)], WOOD * 1.7, cap=1.0)
        for s in (q, r): spindle(p, s, f, a, [(.032, 0, .8), (.036, h, 1.1), (.026, h + .02, .8), (.046, h + .055, 1.4), (0, h + .10, 1.6)], WOOD * 1.9, 6)
    p.block(.04, .16, l, q, f + .30, z + l / 2, WOOD * 1.6, 'BFD')
    p.grid([[(q - .015, f + .34, a), (q - .01, m - .01, a), (q + .08, m + .045, a), (r, m + .045, a)] for a in (e - .03, z + .05)], lambda i, j: LINEN_ * (.8 if j < 1 else 1.35))
    top, n = z + .72, 7   # patchwork
    for i in range(n):
        a, b = top + (e - .05 - top) * i / n, top + (e - .05 - top) * (i + 1) / n; line = [(q - .055, f + .20), (q - .045, m - .02), (q + .05, m + .075), (x - .10, m + .10), (x + .20, m + .09), (r, m + .07)]
        for j, (u, v) in enumerate(zip(line, line[1:])): t = QUILT[(i * 2 + j * 3 + (i * j) % 4) % 6] * .95; aim(p, [(*u, a), (*v, a), (*v, b), (*u, b)], [t * k for k in (.9, 1.1, 1.0, .8)], (q - 3, 9, a))
    p.grid([[(u, v + .012 + .03 * k, top + .02 - .17 * k) for u, v in ((q - .06, m - .10), (q + .04, m + .085), (x, m + .105), (r, m + .08))] for k in (0, 1)], lambda i, j: LINEN_ * 1.6)
    p.grid([[(x + (.36 + .02 * (j % 2)) * u, m + .05 + (.13 - .075 * math.exp(-((u + .15) / .42) ** 2 - ((v - .1) / .5) ** 2)) * (1 - abs(u) ** 4) * (1 - abs(v) ** 4), z + .27 - v * .19) for j, u in enumerate((-1, -.75, -.35, 0, .35, .75, 1))] for v in (-1, -.7, 0, .7, 1)], lambda i, j: LINEN_ * (1.75 if 0 < i < 4 and 0 < j < 6 else 1.1))


def chair(p, x, y, z, turn):
    with p.moved((x, y, z), (0, turn, 0)):
        t = WOOD * 1.9
        for a in (-1, 1): p.pipe([(a * .20, 0, .20), (a * .19, .44, .18)], .019, t, 5); p.pipe([(a * .20, 0, -.21), (a * .185, .44, -.18), (a * .19, .98, -.25)], .019, t, 5); p.pipe([(a * .195, .20, .19), (a * .195, .20, -.20)], .012, t, 4)
        p.pipe([(-.19, .24, .19), (.19, .24, .19)], .012, t, 4)
        with p.stand(0, .44, 0): p.sweep(notched(.46, .43, 0, 0, .05), [(-.02, -.005, .6), (0, .008, 1.0), (0, .028, 1.3), (-.015, .036, 1.6)], t, cap=1.1)
        for h in (.62, .76, .91): p.block(.36, .065, .016, 0, h, -.205 - .06 * (h - .6), t * 1.1, 'LR')
        with p.moved((.02, .482, .01), (0, 14, 0)): p.block(.20, .035, .15, 0, .018, 0, QUILT[2] * .9, 'BD'); p.block(.185, .022, .012, 0, .018, .074, PAGE, 'BD')   # what is being read


def coat(p, x, y, z):
    """The coat of a porter of this hotel."""
    t = WINE * .85; rows = []
    for v, w, d in ((1.18, .30, .10), (.80, .27, .09), (.45, .22, .10), (.14, .235, .09), (.03, .13, .06), (-.03, .06, .05)): rows.append([(x + w * u, y - v, z + d * math.sqrt(max(0, 1 - u * u)) * (1.0 if k % 2 else .72) - .05) for k, u in enumerate((-1, -.7, -.35, 0, .35, .7, 1))])
    p.grid(rows, lambda i, j: t * (1.35 if j % 2 else .75))
    for s in (-1, 1): p.pipe([(x + s * .20, y - .14, z), (x + s * .30, y - .45, z + .02), (x + s * .29, y - .74, z + .03)], .062, t * 1.1, 6)
    p.mat = 'brass'
    for k in range(4): p.stud(x + .035, y - .26 - .15 * k, z + .066, .016, GOLD * 1.3, .8)
    p.mat = 'walnut'


def hat(p, x, y, z):
    with p.moved((x, y, z), (12, 0, 0)): p.turn([(.10, -.03, .5), (.105, .03, 1.1), (.10, .06, 1.4), (0, .068, 1.1)], WINE * .85, 10); p.sweep(oval(.214, .214, 10), [(0, -.012), (.004, .012, 1.3)], GOLD * .8)


# ---------------------------------------------------------------- the tasting
TOP = .80


def goblet(p, x, y, z, s=1.0, rot=(0, 0, 0), full=True):
    p.mat = 'brass'; glass = blend(SILVER, GLASS[4], .25)
    with p.stand(x, y, z, rot):
        p.turn([(.036 * s, 0, 1.3), (.030 * s, .006 * s, 1.2), (.006 * s, .012 * s, 1.0), (.006 * s, .085 * s, 1.3)], glass, 7); p.turn([(.006 * s, .085 * s, .6), (.032 * s, .110 * s, .9), (.040 * s, .150 * s, 1.5)], WINE * .9 if full else glass * .7, 7); p.turn([(.040 * s, .150 * s, 1.0), (.035 * s, .195 * s, 1.9)], glass, 7)
        p.turn([(.035 * s, .195 * s, .8), (.039 * s, .165 * s, .8), (0, .165 * s, 1.0)] if full else [(.035 * s, .195 * s, .5), (.036 * s, .15 * s, .3), (0, .10 * s, .2)], WINE * 1.1 if full else glass * .5, 7)
    p.mat = 'walnut'


def tasting():
    """Laid for eight. Seven glasses are full. Origin on the floor under the middle of the table; the way passes at -x."""
    p = Kit('tasting', 91); X, D, T = 1.70, .47, TOP
    for k in range(4): a, b = -D + 2 * D * k / 4 + .004, -D + 2 * D * (k + 1) / 4 - .004; t = OAK * rng.uniform(1.0, 1.35); p.block(2 * X, .055, b - a, 0, T - .0275, (a + b) / 2, t, 'BD' if k < 3 else 'BD')
    p.block(2 * X, .055, .01, 0, T - .0275, -D + .005, OAK, 'FD'); p.block(2 * X - .3, .10, .05, 0, T - .105, D - .09, OAK * .8, 'BT'); p.block(2 * X - .3, .10, .05, 0, T - .105, -D + .09, OAK * .8, 'FT')
    for x in (-1.25, 1.25):  # trestles
        for s in (-1, 1): p.pipe([(x, .02, s * .40), (x, T - .06, s * .10)], .042, OAK * .9, 4)
        p.block(.09, .09, .84, x, .05, 0, OLD * 1.4, 'D'); p.block(.09, .07, .80, x, T - .09, 0, OAK * .9, 'T')
    p.pipe([(-1.25, .30, 0), (1.25, .30, 0)], .032, OAK * .8, 4)
    for s in (-1, 1):
        p.block(2.9, .05, .26, 0, .43, s * .78, OAK * rng.uniform(.95, 1.2), 'D' if s < 0 else 'BD')
        for x in (-1.15, 1.15): p.block(.06, .41, .22, x, .205, s * .78, OLD * 1.5, 'TD')
    y = T + .002; quad_ = lambda pts, t, h=.001: aim(p, [(a, y + h, b) for a, b in pts], t, (pts[0][0], 9, pts[0][1]), False)
    quad_([(-1.05, .17), (1.48, .17), (1.48, -.17), (-1.05, -.17)], LINEN_ * .85); quad_([(-1.02, .14), (1.45, .14), (1.45, -.14), (-1.02, -.14)], WINE * .6, .002)   # a runner with a border
    for k, x in enumerate((-.93, -.18, .57, 1.28)):
        for s in (-1, 1):
            if (k, s) == (0, 1): continue
            goblet(p, x + rng.uniform(-.02, .02), y, s * .31, 1.12)
            with p.moved((x + .20, y + .003, s * .33), (0, 0 if s > 0 else 180, 0)): p.face([(-.06, 0, .06), (.06, 0, .06), (.06, .001, -.06), (-.06, .001, -.06)], PAGE * 1.1, False); p.face([(.075, .002, .06), (.083, .002, .06), (.083, .002, -.05), (.075, .002, -.05)], WOOD * .5, False)   # a card to judge the wine, a pencil
    for k, x in enumerate((-.62, -.28, .10, .46, .84)): bottle(p, x, y, -.02 + .03 * (k % 2), .33 + .02 * (k % 3), blend(GLASS[k], DUST, .12 * k) * 1.15, sides=7); p.sweep(rect(.075, .07, 0, 0), [(0, 0)], PAGE) if False else None
    for k, x in enumerate((-.62, -.28, .10, .46, .84)): a = .046 + .003 * (k % 3); p.face([(x - .030, y + .08, -.02 + .03 * (k % 2) + a), (x + .030, y + .08, -.02 + .03 * (k % 2) + a), (x + .030, y + .15, -.02 + .03 * (k % 2) + a), (x - .030, y + .15, -.02 + .03 * (k % 2) + a)], PAGE * 1.1, False)
    candle(p, 1.12, y, .02, .034, .13, 1.2, 7, 3); candle(p, 1.21, y, -.04, .026, .07, sides=6)
    for x, z, r in ((-.45, .30, 20), (.30, -.36, 70), (1.0, .36, 130)):
        with p.stand(x, y + .011, z, (90, r, 0)): p.turn([(.011, -.02), (.012, .02, 1.2), (0, .021, 1.4)], rgb('#a8855a'), 5)
    # The eighth: it has fallen over toward whoever comes in, and has not stopped running yet.
    goblet(p, -1.31, y + .038, .30, 1.12, (90, -68, 0), False)
    wine = WINE * .55; quad_([(-1.45, .30), (-1.40, .39), (-1.50, .47), (-1.60, .43), (-1.70, .46), (-1.70, .31), (-1.62, .27), (-1.55, .23)][::1], wine, .003)
    p.mat = 'brass'; quad_([(-1.50, .36), (-1.56, .41), (-1.66, .40), (-1.68, .35), (-1.58, .31)], WINE * 1.1, .005)
    p.pipe([(-1.68, y + .004, .385), (-1.703, y - .001, .385), (-1.708, y - .035, .385), (-1.706, y - .085, .385)], lambda t: .016 - .004 * t, WINE * .9, 5); p.pipe([(-1.69, y + .004, .43), (-1.703, y - .001, .43), (-1.705, y - .05, .43)], .009, WINE * .8, 4)
    for h, r in ((.655, .014), (.47, .011), (.25, .011), (.06, .009)): p.globe(-1.708, h, .385, r, WINE * 1.3, 5, 3, 1.5)
    for r, h, t in ((1.0, .0285, .22), (.72, .0295, .45)): p.face([(-1.74 + r * (.20 + .05 * math.sin(3 * a)) * math.cos(a), h, .40 - r * (.24 + .05 * math.cos(2 * a)) * math.sin(a)) for a in (k / 11 * math.tau for k in range(11))], WINE * t, False)
    p.mat = 'walnut'
    lamp_body(p, 0, 2.08, 0, 6.30)
    return p.done(.40, .30, [((0, 2.30, 0), WARM, .9, 2.0)], dirt=.4)


# ---------------------------------------------------------------- lamps
def lamp_body(p, x, y, z, top):
    """The candle lantern of the vaults, on a long rod."""
    r, h, iron = .235, .44, FE * 1.0
    p.pipe([(x, y + h + .24, z), (x, top, z)], .011, iron, 4)
    for q in (y + h + .30, (y + h + top) / 2 + .2): sleeve(p, (x, q, z), UP, .012, .07, iron * 1.3, 5, 2.0)
    with p.stand(x, y, z):
        p.turn([(0, -.05, 1.0), (.045, -.045, 1.2), (.06, -.01, .8), (r * .9, 0, .7), (r * 1.13, .010, 1.2), (r * 1.13, .040, 1.5), (r * .98, .046, .9), (0, .046, .6)], iron, 6)
        p.turn([(0, h + .10, .9), (r * 1.25, h - .012, .9)], RUST, 6); p.turn([(r * 1.25, h - .012, 1.0), (r * 1.28, h + .008, 1.6), (r * .52, h + .135, 1.0), (r * .42, h + .14, .6), (r * .42, h + .195, .9), (r * .55, h + .20, 1.5), (0, h + .26, 1.2)], iron, 6)
        for k in range(6): a = k / 6 * math.tau; c, s = math.cos(a), math.sin(a); p.pipe([(r * 1.02 * c, r * 1.02 * s, .04), (r * 1.02 * c, r * 1.02 * s, h)], .011, iron * 1.2, 3)
        hoop = [(r * 1.03 * math.cos(a), r * 1.03 * math.sin(a), h * .30) for a in (k / 6 * math.tau for k in range(6))]; p.pipe(hoop + hoop[:2], .007, iron, 3)
    for u, v, rc, hc, lit in ((-.055, .045, .044, .20, 1.5), (.075, .03, .036, .11, 1.3), (.0, -.075, .038, .155, 1.35)): candle(p, x + u, y + .046, z + v, rc, hc, lit, 6, 1)
    for a, l in ((.4, .10), (2.6, .13), (5.2, .09)): u, v = r * 1.10 * math.cos(a), r * 1.10 * math.sin(a); p.pipe([(x + u * .8, y + .050, z + v * .8), (x + u * 1.05, y + .030, z + v * 1.05), (x + u * 1.03, y - l, z + v * 1.03)], lambda t: .015 * (1.05 - t), WAX, 3)


def lantern():
    p = Kit('lantern', 45); lamp_body(p, 0, 3.62, 0, 6.32)
    return p.done(.15, .42, [((0, 3.92, 0), WARM, 1.6, .55)], dirt=.4)


# ---------------------------------------------------------------- the cooper's corner
def staves(p, n, rows, tone, some=None, wide=.94, thick=.022):
    """Staves standing in a ring: rows of (radius, height)."""
    for k in range(n):
        if some and k not in some: continue
        a, w, t = k / n * math.tau, math.pi / n * wide, tone * rng.uniform(.78, 1.18); j = rng.uniform(-.02, .02)
        q = lambda r, h, s, i: ((r - i) * math.cos(a + s * w * rows[0][0] / r), (r - i) * math.sin(a + s * w * rows[0][0] / r), h + (j if h > .4 else 0))
        for (r, h), (r1, h1) in zip(rows, rows[1:]):
            for i, o in ((0, 99), (thick, -99)): aim(p, [q(r, h, -1, i), q(r, h, 1, i), q(r1, h1, 1, i), q(r1, h1, -1, i)], t * (1 if not i else .55), (o * math.cos(a), o * math.sin(a), h))
            for s in (-1, 1): aim(p, [q(r, h, s, 0), q(r, h, s, thick), q(r1, h1, s, thick), q(r1, h1, s, 0)], t * .8, (3 * math.cos(a + s * 1.6), 3 * math.sin(a + s * 1.6), h))
        aim(p, [q(*rows[-1], -1, 0), q(*rows[-1], 1, 0), q(*rows[-1], 1, thick), q(*rows[-1], -1, thick)], t * 1.5, (0, 0, 99))


def hoop(p, r, h, w=.05, n=16, tone=None, o=.008):
    tone = blend(FE, RUST, .35) if tone is None else tone; drum(p, [(r, h, tone * .8), (r + o, h + .004, tone), (r + o, h + w, tone * 1.5), (r, h + w, tone * 1.7), (r - .004, h, tone * .5)], n, .0)


def cooper():
    """He was called away in the middle of it. The fire inside the barrel, which bends the staves, has not gone out. Origin on the boundary, wall face at .28."""
    p = Kit('cooper', 95); F = FACE + .02
    for x, y, r in ((-2.35, 2.35, .44), (-1.50, 2.72, .33), (-.70, 2.30, .40), (1.62, 2.45, .46), (2.55, 2.30, .34)):  # hoops on nails
        with p.moved((x, y, F + .01)): hoop(p, r, 0, .045, 18, FE * 1.5, .026)
        p.pipe([(x, y + r - .02, F), (x, y + r - .012, F + .10)], .010, FE * 1.4, 4)
    with p.moved((-2.30, 2.28, F + .065), (6, 0, 0)): hoop(p, .30, 0, .04, 14, blend(FE, RUST, .5) * 1.4, .024)
    # bench
    for k in range(3): p.block(2.5, .085, .215, .35, .86, .47 + .222 * k, OAK * rng.uniform(1.0, 1.3), 'D' if k == 2 else 'BD')
    for x in (-.75, 1.45):
        for z in (.45, .92): p.block(.11, .82, .11, x, .41, z, OAK * .85, 'TD')
        p.block(.07, .09, .40, x, .22, .68, OAK * .8, '')
    p.block(2.1, .035, .48, .35, .28, .68, OAK * .7, 'D')
    for k in range(7): p.block(.9 + .1 * (k % 2), .028, .085, -.05 + .02 * k, .315 + .03 * (k // 4), .50 + .10 * (k % 4), NEW * rng.uniform(.65, .95), 'D')
    T = .905
    with p.moved((-.45, T + .045, .72), (0, 25, 90)): p.pipe([(0, .10, 0), (0, -.20, 0)], .014, NEW * .8, 5); p.pipe([(-.0, .10, -.08), (0, .10, .08)], .042, OAK * 1.4, 7)   # mallet
    p.mat = 'brass'; p.pipe([(.12, T + .02, .62), (.12, T + .02, .74), (.45, T + .02, .78), (.45, T + .02, .66)], .010, SILVER * .8, 4); p.face([(.14, T + .012, .74), (.43, T + .012, .78), (.43, T + .014, .83), (.14, T + .014, .79)], SILVER * 1.2, False); p.mat = 'walnut'   # drawknife
    for x, z in ((.12, .60), (.45, .64)): sleeve(p, (x, T + .024, z), (0, 0, 0), .014, .11, OAK * 1.6, 6, 1.4)
    with p.moved((1.12, T + .175, .60), (0, 62, 0)): cask(p, .17, .40, NEW * .72, 10, (.16, .80), 4)
    candle(p, .72, T, .78, .036, .07, 1.1, 7, 2)
    p.pipe([(.35, 1.98, F), (.35, 1.98, F + .09)], .012, FE, 4)   # his apron
    p.grid([[(.35 + w * u, 1.98 - v, F + .03 + .030 * (k % 2) + .02 * v) for k, u in enumerate((-1, -.6, -.2, .2, .6, 1))] for v, w in ((.70, .27), (.40, .25), (.22, .22), (.10, .10), (0, .025))], lambda i, j: rgb('#7a5436') * (1.25 if j % 2 else .7))
    for k in range(6):  # staves, waiting
        with p.moved((2.28 + .135 * k, .01, .56 + .02 * (k % 2)), (-11 + k % 3, 0, (-2, 1, 3, -1, 2, -3)[k])): p.sweep([(-.045, 0), (.045, 0), (.060, .55), (.045, 1.12), (-.045, 1.12), (-.060, .55)], [(0, -.012), (0, .012), (-.004, .015, 1.3)], NEW * rng.uniform(.65, .95), cap=1.0)
    # the raised barrel, still open at its foot
    x, z = 1.95, 2.05
    with p.stand(x, 0, z): staves(p, 16, [(.44, .02), (.425, .35), (.375, .66), (.30, .95)], NEW * .82, thick=.026); hoop(p, .308, .84, .055, 16); hoop(p, .366, .66, .055, 16)
    p.mat = 'glow-lamp'
    for k in range(7): a = k * .9; r = .10 + .035 * (k % 3); p.stud(x + r * math.cos(a), .20 + .02 * (k % 2), z + r * math.sin(a), .045, PAGE, 1)
    spindle(p, x, .17, z, [(.0, .0), (.14, .015), (.12, .055), (.05, .15), (0, .27)], PAGE, 7); p.mat = 'walnut'
    with p.stand(x, .0, z): p.turn([(.06, .01, .6), (.10, .10, .8), (.19, .15, 1.2), (.20, .19, 1.4), (.17, .17, .4)], FE * .9, 8)
    # one that has only eight of its staves, one that is done and white
    with p.stand(-1.75, 0, 1.95, (0, 20, 0)): staves(p, 14, [(.33, .02), (.375, .30), (.385, .48), (.33, .90)], NEW * .74, (0, 1, 2, 3, 4, 5, 9, 10), .92, .026); hoop(p, .340, .06, .05, 16); hoop(p, .384, .30, .05, 16)
    with p.moved((-2.05, .345, 2.62), (0, 98, 0)): cask(p, .33, .80, NEW * .78, 12, (.10, .80), 5)
    for k in range(18): j = k // 3; i = k % 3; w = (.16, .82) if j % 2 else (.82, .16); p.block(w[0] - .03, .036, w[1] - .03, -2.62 + ((i - 1) * .25 if j % 2 else 0), .02 + .040 * j, 1.22 + (0 if j % 2 else (i - 1) * .25), NEW * rng.uniform(.5, .85), 'D')
    # block and axe
    with p.stand(.25, 0, 1.72): p.turn([(.25, 0, .6), (.23, .06, .9), (.22, .46, 1.0), (.21, .475, 1.6), (0, .478, 1.5)], OLD * 1.6, 11)
    p.pipe([(.24, .56, 1.70), (.44, .82, 1.62), (.62, 1.0, 1.56)], .016, NEW * .7, 5); p.mat = 'brass'; aim(p, [(.16, .47, 1.74), (.30, .47, 1.68), (.32, .60, 1.67), (.20, .62, 1.72)], SILVER * .9, (0, 0, 9)); aim(p, [(.16, .47, 1.735), (.30, .47, 1.675), (.32, .60, 1.665), (.20, .62, 1.715)], SILVER * .7, (0, 0, -9)); p.mat = 'walnut'
    for cx, cz, rx, rz, n in ((.2, 1.9, .8, .7, 46), (1.6, 1.6, .7, .7, 16)): strands(p, cx, .026, cz, rx, rz, n, NEW * 1.05, .05)
    return p.done(.35, .30, [((x, .55, z), WARM, 1.1, 1.3), ((.72, T + .16, .80), WARM, .8, .7)], dirt=.5)


# ---------------------------------------------------------------- racks and barrels
def rack_slim():
    """Stands between a tun and a pillar."""
    p = Kit('rack_slim', 81); W_, D, H_ = .82, .42, 2.40; cells(p, -W_ / 2, W_ / 2, .14, 2.33, 1, 3, D, .080, .95, .20)
    for s in (-1, 1): x = s * (W_ / 2 + .025); p.face([(x, 0, D + .01), (x, 0, .01), (x, H_, .01), (x, H_, D + .01)][::s], OAK * .8)
    p.run([(D, 0), (D + .015, .005, .6), (D + .015, .11, .9), (D - .01, .125, 1.4)], -W_ / 2, W_ / 2, OLD * 1.2); p.wrap([(-.01, H_ - .03, .5), (.022, H_ - .02, .8), (.028, H_ + .015, 1.3), (.010, H_ + .035, 1.7)], W_ + .04, D + .01, OAK * 1.1, top=1.1)
    for x, h, k in ((-.22, .31, 0), (.12, .29, 2)): bottle(p, x, H_ + .034, .20, h, glassy(k))
    return p.done(.28, .28, dirt=.7)


def casks():
    """Two at the foot of a pillar: one stands, one lies on wedges."""
    p = Kit('casks', 82); cask_up(p, -.42, 0, .36, .92, OAK * .95, 12, 20)
    with p.moved((.34, .385, -.42), (0, 0, 15)): cask(p, .36, .86, OAK * .80, 12, (.12, .82), 5)
    for z in (-.24, .24): p.sweep([(.08, 0), (.60, 0), (.60, .14), (.50, .10), (.34, .035), (.18, .10), (.08, .14)], [(0, z - .05), (0, z + .05, .9)], OLD * 1.4, cap=1.2)
    p.mat = 'walnut'; tap(p, .34, .17, .40, .7); p.mats = ['walnut' if m == 'brass' else m for m in p.mats]
    candle(p, -.36, .915, .10, .034, .07)
    return p.done(.30, .28, dirt=.7)


# ---------------------------------------------------------------- the plan
IN = FACE + .01                      # where furniture stands with its back to the wall
FOOT = {'pillar': [(-.67, .67, -.67, .67)], 'respond': [(-.56, .56, .286, .87)], 'corner': [(.286, .84, .286, .84)], 'tun_a': [(-1.62, 1.62, 0, 2.76)], 'tun_b': [(-1.62, 1.62, 0, 3.10)], 'rack_slim': [(-.47, .47, 0, .46)], 'wine_rack': [(-1.2, 1.2, 0, .48)],
        'barrel_stack': [(-1.25, 1.25, 0, .9)], 'crate_stack': [(-1.1, 1.1, 0, .9)], 'casks': [(-.82, .74, -.46, .52)], 'tasting': [(-1.74, 1.74, -.93, .93)], 'giant': [(-2.08, 2.08, -4.5, .06), (-.64, 1.12, .06, .82)],
        'cooper': [(-.95, 1.65, .286, 1.06), (1.50, 2.42, 1.58, 2.52), (-2.45, -1.32, 1.68, 3.0), (-3.08, -2.18, .9, 1.68), (0, .52, 1.46, 1.98), (2.15, 3.10, .286, .64)]}
GIANT = (4.25, 17.90)
TABLE = (7.70, 27.20)


def plan():
    placed, solid = [], []
    def block(x0, x1, d0, d1): solid.append({'minX': round(x0, 3), 'maxX': round(x1, 3), 'minZ': round(-d1, 3), 'maxZ': round(-d0, 3)})
    def put(piece, x, d, turn=0, y=0.0):
        a = math.radians(turn); placed.append({'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(a, 5)})
        for x0, x1, z0, z1 in FOOT.get(piece, []):
            xs, zs = zip(*[(x + u * math.cos(a) + v * math.sin(a), -d - u * math.sin(a) + v * math.cos(a)) for u in (x0, x1) for v in (z0, z1)]); block(min(xs), max(xs), -max(zs), -min(zs))
    left, right, near, far = (lambda k, d, i=IN: put(k, i - W / 2, d, 90)), (lambda k, d, i=IN: put(k, W / 2 - i, d, -90)), (lambda k, x, i=IN: put(k, x, i, 180)), (lambda k, x, i=IN: put(k, x, L - i, 0))
    mids, lines = [BZ * (2 * k + 1) for k in range(5)], [2 * BZ * k for k in range(1, 5)]
    for k, d in enumerate(mids):  # shell
        for i in (-1, 0, 1): put('vault', 2 * AX * i, d, 180 * ((i + k) % 2)); put('floor_mid' if not i else 'floor_side', 2 * AX * i, d, 180 * ((k + (i > 0)) % 2))
        for x in (EDGE_ - W / 2, -AX, AX, W / 2 - EDGE_): put('arch_l', x, d, 90 if (k + (x > 0)) % 2 else -90)
        left('wall_b' if k in (3,) else 'wall_a', d, 0); right('wall_b' if k in (2, 0) else 'wall_a', d, 0)
    for k, d in enumerate([EDGE_, *lines, L - EDGE_]):
        for i in (-1, 0, 1): put('arch_t', 2 * AX * i, d, 180 * ((i + k) % 2))
    near('gate', 0, 0); far('gate', 0, 0)
    for s in (-1, 1): near('endwall', 2 * AX * s, 0); far('endwall', 2 * AX * s, 0); near('respond', AX * s, 0); far('respond', AX * s, 0)
    for d in lines: left('respond', d, 0); right('respond', d, 0)
    for x, d, turn in ((-W / 2, 0, 90), (W / 2, 0, 180), (W / 2, L, -90), (-W / 2, L, 0)): put('corner', x, d, turn)
    w = .285
    block(-W / 2, w - W / 2, 0, L); block(W / 2 - w, W / 2, 0, L)
    for a, b in ((0, w), (L - w, L)):
        for s in (-1, 1): block(*sorted((s * 1.5, s * (W / 2 - w))), a, b)
    for d in lines:
        for s in (-1, 1):
            if (s, d) != (1, lines[2]): put('pillar', AX * s, d, 90 * (round(d) % 4))
    # The great tuns, racks between them.
    left('tun_b', 9.6); left('tun_a', 16.0); right('tun_a', 9.6); right('tun_b', 22.4); put('giant', *GIANT)
    for d in (7.44, 11.76, 13.84, 18.16): left('rack_slim', d)
    for d in (7.44, 11.76, 20.24, 24.56): right('rack_slim', d)
    left('wine_rack', 4.4); left('wine_rack', 23.8); right('wine_rack', 14.62)
    near('barrel_stack', 6.6); near('crate_stack', 9.5); put('tasting', *TABLE); far('cooper', -2 * AX, 0)
    put('casks', -4.9, 8.0, -90); put('casks', 3.0 + 1.75, 11.3, 90); put('casks', -4.0, 17.65, 0); put('casks', -4.55, 24.12, 160)
    for x, d in ((0, 9.6), (0, 22.4), (-8, 16.0), (8, 9.6), (-8, 28.8)): put('lantern', x, d)
    for s in (-1, 1): put('lamp_wall', 2.72 * s, L - FACE, 0, 2.55); put('lamp_wall', 2.72 * s, FACE, 180, 2.55)
    put('debris', -2.6, 13.4, 40, .012); put('debris', 9.2, 19.4, 200, .012)
    wardrobes = [{'x': W / 2 - IN - .67, 'z': -3.9, 'rotY': -1.5708}, {'x': IN + .67 - W / 2, 'z': -21.0, 'rotY': 1.5708}, {'x': 8.3, 'z': -(L - IN - .67), 'rotY': 0.0}]
    dressers = [{'x': -7.2, 'z': -(IN + .56), 'rotY': 3.14159}, {'x': W / 2 - IN - .56, 'z': -17.25, 'rotY': -1.5708}]
    amber = '#ffb45a'; gx, gd = GIANT
    lights = [{'x': round(x, 2), 'y': y, 'z': round(-d, 2), 'color': amber, 'intensity': i, 'distance': r} for x, y, d, i, r in (
        (0, 3.75, 9.6, 1.25, 14), (0, 3.75, 22.4, 1.15, 13), (gx + LAMP_AT[0] + .1, 2.15, gd + 2.7, .95, 8), (TABLE[0], 2.45, TABLE[1], 1.35, 9.5), (-6.05, 1.35, 29.95, 1.0, 9), (-8, 3.75, 16, 1.1, 12), (8, 3.75, 9.6, 1.1, 12), (0, 3.2, 30.2, 1.05, 9))]
    boxes = solid + [lib.box_of(s, 1.0, .66) for s in wardrobes] + [lib.box_of(s, 1.12, .54) for s in dressers]
    a = math.radians(DOOR); hx, hd = gx + 1.90, gd - .06; ends = [(hx - 3.58 * math.cos(a) * q, hd - 3.58 * math.sin(a) * q) for q in (0, 1)]   # the open front: a row of boxes along it
    for k in range(4):
        (x0, d0), (x1, d1) = ((ends[0][0] + (ends[1][0] - ends[0][0]) * t, ends[0][1] + (ends[1][1] - ends[0][1]) * t) for t in (k / 4, (k + 1) / 4)); m = (x0 + x1) / 2; block(m - .30, m + .32, min(d0, d1) + .001, max(d0, d1) - .001); boxes.append(solid[-1])
    return {'size': {'width': 24, 'length': 32, 'height': 7}, 'placements': placed, 'colliders': solid, 'wardrobes': wardrobes, 'dressers': dressers, 'eyes': {'x': 0, 'y': 2.05, 'z': -13.6}, 'lights': lights}, boxes


# ---------------------------------------------------------------- checks
def check_plan(layout, boxes):
    room = lib.grid(boxes); seen = flood(room >= .4, lib.cell(0, -1)); r = {}
    def reached(x, z): i, j = lib.cell(x, z); return bool(seen[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any())
    fronts = [(s['x'] + math.sin(s['rotY']) * k, s['z'] + math.cos(s['rotY']) * k) for g, k in (('wardrobes', 1.25), ('dressers', 1.1)) for s in layout[g]]
    r['exit reached'] = reached(0, -L + 1); r['fronts reached'] = [reached(*f) for f in fronts]; r['walkable m2'] = round(float(seen.sum()) * STEP ** 2); r['free but unreached cells'] = int(((room >= .4) & ~seen).sum()); free = []
    for g, wide, back, deep in (('wardrobes', 1.0, .66, 1.4), ('dressers', 1.1, .54, 1.3)):
        for s in layout[g]:
            c, n = math.cos(s['rotY']), math.sin(s['rotY']); pts = [(s['x'] + n * (back + v) + c * u, s['z'] + c * (back + v) - n * u) for u in np.linspace(-wide, wide, 9) for v in np.linspace(.05, deep, 9)]; free.append(round(float(clearance(*zip(*pts), boxes).min()), 2))
    r['smallest clearance in front of wardrobes and dressers'] = free; wide = flood(room >= .99, lib.cell(0, -2)); r['exit on the 2.2 m network'] = bool(wide[lib.cell(0, -L + 2)]); spots = np.argwhere(wide)
    r['farthest open spot from a 2.2 m way (m)'] = round(max(np.hypot(*(spots - c).T).min() * STEP for c in np.argwhere(seen & ~wide)), 2); lost, where = 0, None; ij = np.indices(room.shape).reshape(2, -1).T
    for c in spots[::19]:
        close = (np.hypot(*(ij - c).T) * STEP < 1.15).reshape(room.shape); open_ = seen & ~close; far = np.argwhere(open_ & wide); begin = far[np.argmin(np.abs(np.hypot(*(far - c).T) * STEP - 12))].tolist(); cut = np.argwhere(open_ & ~flood(open_, tuple(begin)))
        if len(cut) and (q := float(np.hypot(*(cut - c).T).max()) * STEP - 1.15) > lost: lost, where = q, lib.spot_of(c)
    r['deepest dead end (m)'] = (round(lost, 2), where); xs = np.arange(-W / 2, W / 2 + .01, STEP); g = room >= .4; g[np.abs(xs) < 2.4, lib.cell(0, -11)[1]:lib.cell(0, -23)[1]] = False; ways = {}
    for side in (-1, 1): h = g.copy(); h[xs * side < 0, lib.cell(0, -13)[1]:lib.cell(0, -21)[1]] = False; ways['left' if side < 0 else 'right'] = bool(flood(h, lib.cell(0, -1))[lib.cell(0, -L + 1)])
    r['exit reached through a side aisle alone, middle shut'] = ways; over = lambda b, z: min(b['maxX'], z[1]) - max(b['minX'], z[0]) > .001 and min(b['maxZ'], z[3]) - max(b['minZ'], z[2]) > .001
    r['colliders in the door zones'] = sum(over(b, z) for b in boxes for z in ((-1.8, 1.8, -4, -.34), (-1.8, 1.8, -L + .34, -L + 4))); r['colliders on the line of Clatter'] = sum(over(b, (-1.5, 1.5, -L + .34, -.34)) for b in boxes)
    clash = [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if min(a['maxX'], b['maxX']) - max(a['minX'], b['minX']) > .003 and min(a['maxZ'], b['maxZ']) - max(a['minZ'], b['minZ']) > .003]; r['colliders'] = len(layout['colliders']); r['overlapping'] = len(clash)
    print('CHECK plan', json.dumps(r, indent=1)); [print('CLASH', c) for c in clash[:8]]; e = layout['eyes']
    must(r['exit reached'] and all(r['fronts reached']), 'reach'); must(lost <= 5 and all(ways.values()) and r['exit on the 2.2 m network'], 'ways'); must(not r['colliders in the door zones'] and not r['colliders on the line of Clatter'] and not clash, 'colliders'); must(min(free) >= 0, 'free zones'); must(.3 * L <= -e['z'] <= .55 * L and float(clearance(e['x'], e['z'], boxes)) > 1, 'eyes'); must(len(layout['lights']) <= 8, 'lights')
    if os.environ.get('PLAN'):
        for j in range(0, room.shape[1]): print(''.join('#' if v < .02 else '.' if v < .4 else 'o' if v < .99 else ' ' for v in room[:, j]))


def check_world(layout, by_name):
    names, pts, tris, count, outside = [], [], [], 0, []
    for s in layout['placements']:
        mesh, m = by_name[s['piece']].data, np.array(spin(s)); co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co); q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; g = np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1); low, top = g.min(0), g.max(0)
        if low[0] < -W / 2 - .003 or top[0] > W / 2 + .003 or low[2] < -L - .003 or top[2] > .003 or low[1] < -.002 or top[1] > H + .001: outside.append((s['piece'], s['x'], s['z'], low.round(3).tolist(), top.round(3).tolist()))
        for x0, x1, z0, z1 in FOOT.get(s['piece'], [])[:1]:  # does it stand inside its colliders?
            v = co.reshape(-1, 3); v = v[(v[:, 2] > .05) & (v[:, 2] < 1.9)]; f = FOOT[s['piece']]; e = np.array([v[:, 0].min() - min(q[0] for q in f), max(q[1] for q in f) - v[:, 0].max(), (-v[:, 1]).min() - min(q[2] for q in f), max(q[3] for q in f) - (-v[:, 1]).max()])
            if s['piece'] not in ('giant', 'respond', 'corner') and e.min() < -.03: outside.append((s['piece'], 'stands out of its collider by', e.round(3).tolist())); by_name[s['piece']]['told'] = 1
        mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t); pts.append(q); tris.append(t.reshape(-1, 3) + count); names += [s['piece']] * (len(t) // 3); count += len(q)
    must(not outside, 'out of bounds'); print('CHECK outside the room or its collider:', outside or 'none'); pts, tris = np.concatenate(pts), np.concatenate(tris); corner_ = np.stack([pts[:, 0], pts[:, 2], -pts[:, 1]], 1)[tris]; lo, hi = corner_.min(1), corner_.max(1); owner = np.array(names)
    def within(x0, x1, y0, y1, z0, z1): return sorted(set(owner[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > y0) & (lo[:, 1] < y1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)].tolist()))
    zones = {'entrance zone': within(-1.8, 1.8, .035, 4.1, -4, -.41), 'exit zone': within(-1.8, 1.8, .035, 4.1, -L + .41, -L + 4), 'casings': within(-1.6, 1.6, .035, 4.1, -.75, -FACE - .06) + within(-1.6, 1.6, .035, 4.1, -L + FACE + .06, -L + .75), 'openings': within(-1.19, 1.19, .035, 3.49, -.5, 1) + within(-1.19, 1.19, .035, 3.49, -L - 1, -L + .5), 'line of Clatter, |x| < 1.5, 0.05 to 3.45': within(-1.5, 1.5, .05, 3.45, -L + .34, -.34)}
    print('CHECK pieces inside', {k: v or 'nothing' for k, v in zones.items()}); must(not any(zones.values()), 'door zones or the line of Clatter')
    tops = {n: round(max(v.co.z for v in by_name[n].data.vertices), 3) for n in ('floor_mid', 'floor_side')}; print('CHECK floor pieces reach', tops); must(max(tops.values()) <= .0301, 'floor')
    tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist()); k, golden, leaks, wrong = 3000, PI * (3 - math.sqrt(5)), [], {}
    stand = [(0, 1.5), (0, 8), (0, 16), (0, 24), (0, 30.5), (-6.3, 2.5), (7, 3), (-7.6, 6.4), (7.6, 6.4), (-7.6, 12.8), (7.6, 12.8), (3.6, 15.5), (8.6, 17), (-6.5, 20), (-8, 25.4), (7.5, 20.5), (2.4, 24), (10.3, 25.6), (8, 29.4), (-5.4, 27), (-10.6, 26.2), (4.7, 30.4)]
    for x, y in stand:
        for i in range(k):
            z = 1 - 2 * (i + .5) / k; a = i * golden; r = math.sqrt(1 - z * z); d = Vector((r * math.cos(a), r * math.sin(a), z)); hit, normal, index, _ = tree.ray_cast(Vector((x, y, 1.7)), d)
            if hit is None:
                t = -y / d.y if d.y < 0 else (L - y) / max(d.y, 1e-6)
                if not (abs(x + d.x * t) < 1.25 and 1.7 + d.z * t < 3.55): leaks.append([round(v, 2) for v in (x, y, *d)])
            elif normal.dot(d) > 0: wrong.setdefault(str(owner[index]), []).append([round(v, 2) for v in (hit.x, hit.z, -hit.y)])
    print('CHECK holes in the shell:', len(leaks), 'of', k * len(stand), 'rays', leaks[:6], '| backs of faces met:', {q: (len(v), v[0], v[-1]) for q, v in wrong.items()} or 'none'); must(not leaks, 'holes'); must(sum(len(v) for v in wrong.values()) < .002 * k * len(stand), 'faces turned away')
    e = layout['eyes']; there = within(e['x'] - .95, e['x'] + .95, e['y'] - .95, e['y'] + .95, e['z'] - .95, e['z'] + .95); print('CHECK room for the eyes, 1.9 m cube:', there or 'free'); must(not there, 'eyes')


SHELL = ('vault', 'arch_t', 'arch_l', 'pillar', 'respond', 'corner', 'wall_a', 'wall_b', 'endwall', 'gate', 'floor_mid', 'floor_side', 'lantern', 'lamp_wall', 'debris', 'rack_slim', 'wine_rack')


def main():
    clock = time.time(); start(7); layout, boxes = plan(); check_plan(layout, boxes)
    if os.environ.get('PLAN'): return
    os.makedirs(ROOMS, exist_ok=True); os.makedirs(DRAFT, exist_ok=True); white = '#ffffff'
    lib.MATS = {'walnut': material('matte', white, .80), 'brass': material('sheen', white, .34, .40), 'glow-lamp': material('glow-lamp', '#ffcf88', .5, emit='#ffc070')}
    def kit_piece(f, dull=False):
        o = f(); hall.snap(o) if o.name in vk.THINGS else None
        if dull and len(o.data.materials) > 1:
            o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons))
            while len(o.data.materials) > 1: o.data.materials.pop(index=len(o.data.materials) - 1)
        return o
    make = [vault, lambda: arch_('arch_t', AI, AX + .02, 17, 5), lambda: arch_('arch_l', BI, BZ + .02, 15, 6), pillar, respond, corner, wall_a, wall_b, endwall, gate, lambda: floor_('floor_mid', 11, True), lambda: floor_('floor_side', 12, False), lambda: tun('tun_a', 0), lambda: tun('tun_b', 1), giant, tasting, cooper,
            rack_slim, casks, lantern, lambda: kit_piece(vk.wine_rack), lambda: kit_piece(vk.barrel_stack, True), lambda: kit_piece(vk.crate_stack, True), lambda: kit_piece(vk.debris, True), lambda: kit_piece(vk.lamp_wall)]
    pieces = [f() for f in make]; print(f'TIME modelled {time.time() - clock:.0f} s'); bpy.context.view_layer.update(); by_name = {o.name: o for o in pieces}; layout['moving'] = []
    if not os.environ.get('FAST'): kit.drop_unseen(layout, by_name, boxes, SHELL)
    del layout['moving']; print(f'TIME trimmed {time.time() - clock:.0f} s'); out = os.path.join(DRAFT, 'winehall.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    vk.pack(out); used = [s['piece'] for s in layout['placements']]; total = calls = 0
    for obj in pieces:
        n, t, mats = used.count(obj.name), sum(len(f.vertices) - 2 for f in obj.data.polygons), [m.name for m in obj.data.materials]; total += n * t; calls += len(mats); print(f'PIECE {obj.name}: {t} triangles x {n} = {t * n}, {len(obj.data.vertices)} corners, {"+".join(mats)}')
    mb = os.path.getsize(out) / 1e6; print(f'TOTAL {total} triangles, {calls} draw calls, {mb:.3f} MB, {len(pieces)} pieces, {len(used)} placements'); must(total <= 100000, f'{total} triangles'); must(calls <= 40, f'{calls} draw calls'); must(mb < 1.2, f'{mb:.2f} MB')
    before = len(kit.BAD); kit.check_file(out, {**layout, 'moving': []}); must(len(kit.BAD) == before, 'file nodes'); check_world(layout, by_name)
    print('RESULT', 'NOT INSTALLED: ' + ', '.join(BAD) if BAD else 'valid: both files installed', f'| {time.time() - clock:.0f} s')
    if not BAD:
        with open(os.path.join(DRAFT, 'winehall-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
        for name in ('winehall.glb', 'winehall-layout.json'): shutil.copyfile(os.path.join(DRAFT, name), os.path.join(ROOMS, name))
    for i, s in enumerate(layout['placements']):  # the whole room, placed, to open in Blender
        obj = bpy.data.objects.new(f"{s['piece']}.{i:03d}", by_name[s['piece']].data); obj.matrix_world = spin(s); bpy.context.scene.collection.objects.link(obj)
    for obj in pieces: bpy.data.objects.remove(obj)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True); bpy.context.preferences.filepaths.save_version = 0; bpy.context.scene['layout'] = json.dumps({k: layout[k] for k in ('lights', 'wardrobes', 'dressers', 'eyes')})
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'winehall.blend'), compress=True)


if __name__ == '__main__':
    main()
