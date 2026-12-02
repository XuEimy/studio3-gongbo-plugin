import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fit_scale.py')).read().split('best = {}')[0])
st = SR.STATIONS['A']; cx, cy = st['origin']
near_p = [(r) for r in polys if any(math.hypot(x - cx, y - cy) < 200 for x, y in r)]
near_r = [(w, l) for w, l in roads if any(math.hypot(x - cx, y - cy) < 200 for x, y in l)]
for k, pv in ((1.25, (0.0, 0.0)),):
    st['scale'], st['pivot'] = k, pv
    print('== k', k, pv)
    for (name, t, *_), rect in zip(st['items'], SR.station_rects('A', margin=0.5)):
        (ax, ay), (bx, by), _, (dx, dy) = rect
        pts = [(ax + (bx - ax) * u + (dx - ax) * v, ay + (by - ay) * u + (dy - ay) * v) for u in (0, .2, .4, .6, .8, 1) for v in (0, .25, .5, .75, 1)]
        bad = set()
        for p in pts:
            if any(inside(p, r) for r in near_p): bad.add('poly')
            for w, line in near_r:
                if any(segd(p, a, b) < w / 2 + 0.8 for a, b in zip(line, line[1:])): bad.add('road')
        if bad: print('  ', name, t, bad)
