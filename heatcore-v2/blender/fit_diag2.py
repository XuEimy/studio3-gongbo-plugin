import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from heatcore import station_real as SR
from heatcore.common import campus, local
items = []
for f in campus()['features']:
    p, g = f['properties'], f['geometry']
    if p['kind'] in ('building', 'water') and g['type'] == 'Polygon':
        items.append((p['kind'], p.get('name'), [local(*c) for c in g['coordinates'][0]]))
def inside(p, r):
    x, y = p; c = False
    for i in range(len(r)):
        (x1, y1), (x2, y2) = r[i], r[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c
st = SR.STATIONS['A']
for (name, t, *_), rect in zip(st['items'], SR.station_rects('A', margin=0.5)):
    if name not in ('power', 'greenhouse'): continue
    (ax, ay), (bx, by), _, (dx, dy) = rect
    print(name, 'rect', [(round(x, 1), round(y, 1)) for x, y in rect])
    for u in (0, .2, .4, .6, .8, 1):
        for v in (0, .25, .5, .75, 1):
            p = (ax + (bx - ax) * u + (dx - ax) * v, ay + (by - ay) * u + (dy - ay) * v)
            for k, n, r in items:
                if inside(p, r): print('   hit', k, n, [round(c, 1) for c in p])
