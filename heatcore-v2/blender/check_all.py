"""逐站检查设备基础是否压到道路 / 水面 / 建筑（与 site.validate 同规则，外扩 0.5 m、道路再留 0.8 m）。"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from heatcore import station_real as SR
from heatcore.common import campus, local
polys, roads = [], []
for f in campus()['features']:
    p, g = f['properties'], f['geometry']
    if p['kind'] in ('building', 'water') and g['type'] == 'Polygon':
        polys.append((p.get('name') or p['kind'], [local(*c) for c in g['coordinates'][0]]))
    elif p['kind'] == 'road' and g['type'] == 'LineString':
        roads.append((float(p.get('width') or 4), [local(*c) for c in g['coordinates']]))
def inside(p, r):
    x, y = p; c = False
    for i in range(len(r)):
        (x1, y1), (x2, y2) = r[i], r[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c
def segd(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
for sid, st in SR.STATIONS.items():
    cx, cy = st['origin']
    near_p = [(n, r) for n, r in polys if any(math.hypot(x - cx, y - cy) < 220 for x, y in r)]
    near_r = [(w, l) for w, l in roads if any(math.hypot(x - cx, y - cy) < 220 for x, y in l)]
    for (name, t, *_), rect in zip(st['items'], SR.station_rects(sid, margin=0.5)):
        (ax, ay), (bx, by), _, (dx, dy) = rect
        bad = set()
        for u in (0, .2, .4, .6, .8, 1):
            for v in (0, .25, .5, .75, 1):
                p = (ax + (bx - ax) * u + (dx - ax) * v, ay + (by - ay) * u + (dy - ay) * v)
                bad |= {n for n, r in near_p if inside(p, r)}
                if any(segd(p, a, b) < w / 2 + 0.8 for w, l in near_r for a, b in zip(l, l[1:])): bad.add('road')
        if bad: print('[conflict]', sid, name, t, sorted(bad), [tuple(round(c, 1) for c in q) for q in rect], flush=True)
print('[check] done', flush=True)
