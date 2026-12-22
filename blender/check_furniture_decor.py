"""Reads furniture-decor.glb directly (game axes) and prints names, bounds, triangles, materials and colours."""
import json
import os
import struct
import sys

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'assets', 'rooms', 'furniture-decor.glb')
raw = open(path, 'rb').read()
size = struct.unpack('<I', raw[12:16])[0]
g = json.loads(raw[20:20 + size])
nodes, acc = g['nodes'], g['accessors']


def walk(i, off, out):
    n = nodes[i]
    if 'rotation' in n or 'scale' in n:
        print('  ! turned or scaled node', n['name'])
    off = [a + b for a, b in zip(off, n.get('translation', (0, 0, 0)))]
    if 'mesh' in n:
        for p in g['meshes'][n['mesh']]['primitives']:
            a = acc[p['attributes']['POSITION']]
            out.append(([v + o for v, o in zip(a['min'], off)], [v + o for v, o in zip(a['max'], off)], acc[p['indices']]['count'] // 3,
                        g['materials'][p['material']]['name'], 'COLOR_0' in p['attributes'], n['name']))
    for c in n.get('children', ()):
        walk(c, off, out)


print('KB %.0f' % (len(raw) / 1024), 'animations', len(g.get('animations', ())), 'images', len(g.get('images', ())), 'extensions', g.get('extensionsUsed'))
total = 0
for i in g['scenes'][0]['nodes']:
    out = []
    walk(i, [0, 0, 0], out)
    low = [min(o[0][k] for o in out) for k in range(3)]
    high = [max(o[1][k] for o in out) for k in range(3)]
    tris = sum(o[2] for o in out)
    total += tris
    print(f"{nodes[i]['name']:11} empty={'mesh' not in nodes[i]} at={nodes[i].get('translation', 0)} tris={tris:5} " + ' '.join(f'{a}[{l:.3f} {h:.3f}]' for a, l, h in zip('xyz', low, high)) + f" colours={all(o[4] for o in out)}")
    for o in out:
        glow = o[3].startswith('glow')
        print('     ', o[5], o[3], o[2], ('centre ' + str([round((a + b) / 2, 3) for a, b in zip(o[0], o[1])])) if glow else '')
    for c in nodes[i].get('children', ()):
        if 'mesh' not in nodes[c]:
            print('      child', nodes[c]['name'], nodes[c].get('translation'))
print('total', total)
