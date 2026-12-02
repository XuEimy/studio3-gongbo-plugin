"""为每座站找最大的夸张系数 + 放大支点，保证设备基础不压道路、水面、建筑。"""
import os, sys, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from heatcore import station_real as SR
from heatcore.common import campus, local
polys, roads = [], []
for f in campus()['features']:
    p, g = f['properties'], f['geometry']
    if p['kind'] in ('building', 'water') and g['type'] == 'Polygon':
        polys.append([local(*c) for c in g['coordinates'][0]])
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
def conflicts(sid):
    n = 0
    for rect in SR.station_rects(sid, margin=0.5):
        (ax, ay), (bx, by), _, (dx, dy) = rect
        pts = [(ax + (bx - ax) * u + (dx - ax) * v, ay + (by - ay) * u + (dy - ay) * v) for u in (0, .2, .4, .6, .8, 1) for v in (0, .25, .5, .75, 1)]
        for p in pts:
            if any(inside(p, r) for r in near_p) or any(segd(p, a, b) < w / 2 + 0.8 for w, line in near_r for a, b in zip(line, line[1:])):
                n += 1
    return n
best = {}
for sid, st in SR.STATIONS.items():
    cx, cy = st['origin']
    near_p = [r for r in polys if any(math.hypot(x - cx, y - cy) < 260 for x, y in r)]
    near_r = [(w, l) for w, l in roads if any(math.hypot(x - cx, y - cy) < 260 for x, y in l)]
    xs = [it[2] for it in st['items']]; ys = [it[3] for it in st['items']]
    cands = [(px, py) for px in (min(xs), (min(xs) + max(xs)) / 2, max(xs)) for py in (min(ys), (min(ys) + max(ys)) / 2, max(ys))]
    found = None
    for k in (2.0, 1.8, 1.6, 1.5, 1.4, 1.3, 1.2, 1.1, 1.0):
        for pv in cands:
            st['scale'], st['pivot'] = k, pv
            if conflicts(sid) == 0:
                found = (k, pv); break
        if found: break
    st['scale'], st['pivot'] = found or (1.0, (0.0, 0.0))
    best[sid] = found
    print('[fit]', sid, found, flush=True)
json.dump({k: v for k, v in best.items()}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fit_scale.json'), 'w'))
