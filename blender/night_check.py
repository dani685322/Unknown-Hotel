"""Measures the finished files of the four night residents the way the game plays them, at 240 pictures a second:

    do the Auditor's feet stay where they are set down at 1.2 m a second, does the Runner's roll run on the floor without
    slipping, do the Clock's feet stand still between two hops, does the Drizzle ever come through the ceiling.

    blender --background --factory-startup --threads 2 --python blender/night_check.py
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from night_kit import *


def feet(name, clip, seconds, parts, speed, touching=0.0025):
    g = File(name)
    worst, spans = 0.0, 0
    for part in parts:
        i = g.index[f'{part}_mesh']
        p = g.points[i]
        sole = p[p[:, 1] < p[:, 1].min() + 0.0015]
        run, n = [], round(seconds * 240)
        for k in range(2 * n + 1):
            t = k / 240
            w = g.world(clip, t % seconds if k % n else (0.0 if k == 0 else seconds))[i]
            q = sole @ w[:3, :3].T + w[:3, 3]
            if q[:, 1].min() < touching:
                run.append(q.mean(0)[[0, 2]] + np.array([0, speed * t]))
            if (q[:, 1].min() >= touching or k == 2 * n) and run:
                if len(run) > 6:
                    a = np.array(run[2:-2])
                    worst, spans = max(worst, float(np.abs(a - a[0]).max())), spans + 1
                run = []
    print(f'FEET {name} {clip} at {speed:.3f} m/s: {spans} times on the floor, slides at most {worst * 1000:.1f} mm')


feet('auditor', 'walk', 1.0, [f'leg_{i}' for i in range(1, 9)], 1.2)
feet('auditor', 'bow', 1.0, ['leg_3', 'leg_4', 'leg_7', 'leg_8'], 0.0)
feet('auditor', 'count', 1.6, ['leg_2', 'leg_3', 'leg_6'], 0.0)

g = File('runner')
i = g.index['roll_mesh']
for clip, seconds, turns in (('creep', 1.6, 1), ('chase', 0.6, 2)):
    speed, worst = turns * TAU * 0.275 / seconds, 0.0
    for k in range(1, 200):
        t, d = k / 200 * seconds, 1 / 480
        if t + d > seconds:
            break
        a, b = g.world(clip, t)[i], g.world(clip, t + d)[i]
        turned_ = b[:3, :3] @ a[:3, :3].T                          # how it turned round x, and what that makes at its rim
        angle = math.atan2(turned_[2, 1], turned_[1, 1])
        worst = max(worst, abs(angle * 0.275 / d - speed) / speed)
    print(f'ROLL {clip}: {turns} turn(s), {turns * TAU * 0.275:.3f} m a loop, {speed:.2f} m/s, the rim differs from that by at most {worst * 100:.1f} %, turns {"forward" if angle > 0 else "BACKWARD"}')

g = File('wakeup')
rise = [min(float(p[:, 1].min()) for n, p in g.cloud('hop', k / 240).items() if n.startswith('foot')) for k in range(169)]
air = [k / 240 for k, z in enumerate(rise) if z > 0.003]
print(f'HOP: in the air from {air[0]:.3f} to {air[-1]:.3f} s, highest {max(rise):.3f} m')
g = File('drizzle')
for clip, seconds in (('hang', 4.0), ('open', 0.8), ('rain', 2.0), ('close', 0.9), ('scatter', 1.0)):
    n = round(seconds * 60)
    tops, wide = [], []
    for k in range(n + 1):
        c = np.concatenate(list(g.cloud(clip, k / 60).values()))
        tops.append(float(c[:, 1].max()))
        wide.append((float(np.ptp(c[:, 0])), float(np.ptp(c[:, 2]))))
    print(f'CEILING {clip}: highest {max(tops) * 1000:.1f} mm, widest {max(w for w, _ in wide):.2f} m across and {max(d for _, d in wide):.2f} m deep')
