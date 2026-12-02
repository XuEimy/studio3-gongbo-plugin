B = '/tmp/claude-1000/-home-pac-computers-yimin-mac-mini----/e56cbcc0-d877-49ef-a4a0-1c571506cf7d/scratchpad/hb/blender/heatcore/'
p = B + 'site.py'; s = open(p, encoding='utf-8').read()
R = [
    # 风洞中心接入（大体量试验楼，冬季采暖）
    ("        elif '体育中心' in name:\n            kind = 'sports'\n",
     "        elif '体育中心' in name:\n            kind = 'sports'\n        elif '风洞' in name:\n            kind = 'teaching'\n"),
    # 光纤：沿工博环线同沟敷设，60 m 一个手孔
    ("        sup.wells_along(pts, every=36.0)\n    tap_xy = graph.pos[root_k]",
     "        sup.wells_along(pts, every=36.0)\n"
     "        sup.ribbon(network.offset(pts, -SEP * 1.4 - 1.3), 0.22, 'elec', z=0.127)          # 通信光缆（与热网同沟）\n"
     "        sup.handholes_along(network.offset(pts, -SEP * 1.4 - 1.3), every=60.0)\n"
     "    tap_xy = graph.pos[root_k]"),
    # 低温用户之后：配套设施（D/E 接入站、A2 配套区、中继泵站、跨季节储热）的地下连接
    ("    sup.finish()\n    end()\n\n    # 三座能源站",
     "    infra = place_infra(graph, comp, ring, sup)\n    sup.finish()\n    end()\n\n    # 三座能源站"),
    ("    for sid in ('A',) + tuple(PODS):\n        station_real.yard(sid)\n",
     "    for sid in station_real.STATIONS:                                # A / B / C 新建站 + A2 配套区 + D / E 既有算力接入站\n        station_real.yard(sid)\n"
     "    build_infra(infra)\n"),
    ("        foot = [r for sid in ('A',) + tuple(PODS) for r in station_rects(sid, margin=4.0)]   # 树、路灯避让设备",
     "        foot = [r for sid in station_real.STATIONS for r in station_rects(sid, margin=4.0)] + infra['rects']   # 树、路灯避让设备"),
    ("    _state.update(cons=cons, subs=subs,", "    _state.update(infra=infra, cons=cons, subs=subs,"),
    ("    stations = [dict(id='A', name=STATION_NAMES['A'], x=A_CENTER[0], y=A_CENTER[1], load='友园北区、秋谷苑、体育中心（宿舍热水 + 泳池）')] + \\\n"
     "               [dict(id=k, name=v['name'], x=v['center'][0], y=v['center'][1], load=v['load']) for k, v in PODS.items()]",
     "    stations = [dict(id='A', name=STATION_NAMES['A'], x=A_CENTER[0], y=A_CENTER[1], load='友园北区、秋谷苑、体育中心（宿舍热水 + 泳池）')] + \\\n"
     "               [dict(id=k, name=v['name'], x=v['center'][0], y=v['center'][1], load=v['load']) for k, v in PODS.items()] + \\\n"
     "               [dict(id=k, name=v['name'], x=r2(v['x']), y=r2(v['y']), load=v['load'], kind='access') for k, v in st['infra']['access'].items()]"),
    ("        bounds=BOUNDS, plant=plant,", "        infra=st['infra']['export'], bounds=BOUNDS, plant=plant,"),
]
for a, b in R:
    assert a in s, a[:60]
    s = s.replace(a, b, 1)

# Supports：方形手孔 + 小圆点（地埋管孔位示踪）
a = "    def wells_along(self, pts, every=42.0):"
b = '''    def handhole(self, x, y, a=0.45):
        """通信手孔：方形复合井盖。"""
        for rr, z0, h, mi in ((a + 0.1, 0.10, 0.035, 1), (a, 0.10, 0.05, 0)):
            q = [self.wells.verts.new((x + sx * rr, y + sy * rr, z0 + h)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            f = self.wells.faces.new(q); f.material_index = mi

    def handholes_along(self, pts, every=60.0):
        acc = every / 2
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            L = math.hypot(xb - xa, yb - ya); t = acc
            while t < L:
                self.handhole(xa + (xb - xa) * t / L, ya + (yb - ya) * t / L); t += every
            acc = t - L

    def dot(self, x, y, r, m, z=0.17, n=10):
        bm = self.bm.setdefault(m, bmesh.new())
        bm.faces.new([bm.verts.new((x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n), z)) for k in range(n)])

    def wells_along(self, pts, every=42.0):'''
assert a in s; s = s.replace(a, b, 1)

# 配套设施布置
s += '''

# ---------------- 全系统配套设施：中继泵站、跨季节储热、既有算力接入站、A2 配套区 ----------------
PUMP_K, BTES_K = 1.4, 1.25
BTES_FIELD = 'way/135406217/0'          # 主运动场足球场（钻孔群在草坪下）
BTES_TRACK = 'relation/1822753/0'       # 外圈跑道（储热机房放在跑道外）
_obs = {}


def _obstacles():
    if not _obs:
        from .common import local
        polys, roads = [], []
        for f in campus()['features']:
            p, g = f['properties'], f['geometry']
            if p['kind'] in ('building', 'water', 'sport') and g['type'] == 'Polygon':
                polys.append([local(*c) for c in g['coordinates'][0]])
            elif p['kind'] == 'road' and g['type'] == 'LineString':
                roads.append((float(p.get('width') or 4), [local(*c) for c in g['coordinates']]))
        _obs.update(polys=polys, roads=roads)
    return _obs['polys'], _obs['roads']


def _rect(c, ang, hx, hy):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(c[0] + ca * u - sa * v, c[1] + sa * u + ca * v) for u, v in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]


def _clear(rect, taken=()):
    polys, roads = _obstacles()
    (ax, ay), (bx, by), _, (dx, dy) = rect
    for u in (0, .25, .5, .75, 1):
        for v in (0, .33, .66, 1):
            p = (ax + (bx - ax) * u + (dx - ax) * v, ay + (by - ay) * u + (dy - ay) * v)
            if any(_inside(p, r) for r in polys) or any(_inside(p, r) for r in taken):
                return False
            if any(_segd(p, a, b) < w / 2 + 1.0 for w, line in roads for a, b in zip(line, line[1:])
                   if abs(a[0] - p[0]) < 80 and abs(a[1] - p[1]) < 80):
                return False
    return True


def _poly_by(key):
    from .common import local
    for f in campus()['features']:
        p = f['properties']
        if f['geometry']['type'] == 'Polygon' and (p.get('osm_id') == key or key in (p.get('name') or '')):
            return [local(*c) for c in f['geometry']['coordinates'][0]]
    raise KeyError(key)


def place_infra(graph, comp, ring, sup):
    """决定配套设施的位置并画出它们的地下连接（示踪带）。返回 build_infra 要建的东西。"""
    from .station_real import STATIONS, tap_world, station_rects
    taken = [r for sid in STATIONS for r in station_rects(sid, margin=2.0)]
    out = dict(pumps=[], btes=None, rects=[], access={}, export={})
    # —— 中继泵站：每段环线中点附近、道路两侧找空地（门朝路） ——
    for i, pts in enumerate(ring):
        L = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
        best = None
        for frac in (0.5, 0.45, 0.55, 0.4, 0.6, 0.35, 0.65):
            acc, target = 0.0, L * frac
            for a, b in zip(pts, pts[1:]):
                d = math.dist(a, b)
                if acc + d >= target:
                    t = (target - acc) / d
                    mid = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                    ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
                    break
                acc += d
            for off in (9.0, -9.0, 11.0, -11.0, 13.0, -13.0, 16.0, -16.0):
                nx, ny = -uy * math.copysign(1, off), ux * math.copysign(1, off)
                c = (mid[0] + nx * abs(off), mid[1] + ny * abs(off))
                rz = math.atan2(ny, nx) - math.pi / 2                     # 局部 +y 背向道路，门（-y）朝路
                rect = _rect(c, rz, 3.6 * PUMP_K, 2.6 * PUMP_K)
                if _clear(rect, taken):
                    best = (c, rz, mid, rect); break
            if best:
                break
        if best:
            c, rz, mid, rect = best
            out['pumps'].append(dict(id=f'P{i + 1}', x=c[0], y=c[1], rz=rz))
            out['rects'].append(_rect(c, rz, 3.6 * PUMP_K + 3, 2.6 * PUMP_K + 3)); taken.append(rect)
            _pair(f'pump{i}.link', [mid, c], MAIN_Z, MAIN_R * 0.8, RET_R * 0.8, SEP * 1.6, sup=sup)
            print(f'[infra] 中继泵站 P{i + 1} @ ({c[0]:.0f}, {c[1]:.0f})')
        else:
            print(f'[infra] 环线第 {i + 1} 段找不到泵站空地')
    # —— 跨季节储热：足球场草坪下的钻孔群（示踪）+ 跑道外的储热机房 ——
    field, track = _poly_by(BTES_FIELD), _poly_by(BTES_TRACK)
    xs, ys = [p[0] for p in field], [p[1] for p in field]
    holes, rows = 0, []
    y = min(ys) + 3.0
    while y < max(ys) - 3.0:
        row = []
        x = min(xs) + 3.0
        while x < max(xs) - 3.0:
            if _inside((x, y), field) and min(_segd((x, y), field[k - 1], field[k]) for k in range(len(field))) > 3.0:
                sup.dot(x, y, 0.22, 'ret'); row.append((x, y)); holes += 1
            x += 5.5
        if len(row) > 1:
            sup.ribbon(row, 0.14, 'ret', z=0.165); rows.append(row)
        y += 5.5
    fx, fy = sum(xs) / len(xs), sum(ys) / len(ys)
    ring_pts = [p for pts in ring for p in pts]
    best = None
    for k in range(len(track)):
        (x1, y1), (x2, y2) = track[k - 1], track[k]
        for t in (0.25, 0.5, 0.75):
            q = (x1 + (x2 - x1) * t, y1 + (y2 - y1) * t)
            vx, vy = q[0] - fx, q[1] - fy; L = math.hypot(vx, vy) or 1
            for off in (10.0, 14.0, 18.0):
                c = (q[0] + vx / L * off, q[1] + vy / L * off)
                rz = math.atan2(vy, vx) + math.pi / 2
                rect = _rect(c, rz, 6.8 * BTES_K, 4.2 * BTES_K)
                if _clear(rect, taken):
                    d = min(math.dist(c, r) for r in ring_pts)
                    if best is None or d < best[0]:
                        best = (d, c, rz, rect, q)
                    break
    if best:
        d, c, rz, rect, q = best
        out['btes'] = dict(x=c[0], y=c[1], rz=rz, holes=holes)
        out['rects'].append(_rect(c, rz, 6.8 * BTES_K + 3, 4.2 * BTES_K + 3)); taken.append(rect)
        node = graph.pos[graph.nearest(c, comp)]
        _pair('btes.link', [c, node], MAIN_Z, MAIN_R, RET_R, SEP * 2, sup=sup)
        near = min((p for row in rows for p in row), key=lambda p: math.dist(p, c))
        _pair('btes.field', [c, near], MAIN_Z, MAIN_R, RET_R, SEP * 1.6, low=True, sup=sup)
        print(f'[infra] 跨季节储热 {holes} 孔，机房 @ ({c[0]:.0f}, {c[1]:.0f})，距环线 {d:.0f} m')
    # —— 既有算力接入站 D / E：一路接热源楼（机房余热，低温），一路接环网 ——
    names = {'D': '工博D · 济事楼接入站（候选）', 'E': '工博E · 智信馆接入站（候选）'}
    loads = {'D': '济事楼（软件学院）机房 / GPU 实验室余热，约 150 kW（假设，待核实）',
             'E': '智信馆（电子与信息工程学院）机房 / GPU 实验室余热，约 150 kW（假设，待核实）'}
    for sid in ('D', 'E'):
        st = STATIONS[sid]
        tp = tap_world(sid)
        node = graph.pos[graph.nearest(tp, comp)]
        _pair(f'access{sid}.link', [tp, node], MAIN_Z, MAIN_R * 0.8, RET_R * 0.8, SEP * 1.6, sup=sup)
        bpoly = _poly_by(st['src'])
        q, n = _closest_on_poly(tp, ccw_pts(bpoly))
        _pair(f'access{sid}.src', [tp, (q[0] + n[0] * 1.0, q[1] + n[1] * 1.0)], MAIN_Z, SPUR_R, SPUR_R, SEP * 1.4, low=True, sup=sup)
        cx, cy = st['origin']
        out['access'][sid] = dict(name=names[sid], x=cx, y=cy, load=loads[sid])
    # —— A2 配套区：定压补水接环网；开闭所电缆（直埋）接工博A ——
    tp = tap_world('A2')
    _pair('a2.link', [tp, graph.pos[graph.nearest(tp, comp)]], MAIN_Z, MAIN_R * 0.6, RET_R * 0.6, SEP * 1.4, sup=sup)
    sup.ribbon([(22.0, -58.0), (22.0, -44.0), (17.0, -44.0), (17.0, -41.0)], 0.35, 'elec', z=0.127)
    sup.handholes_along([(22.0, -58.0), (22.0, -44.0), (17.0, -44.0)], every=12.0)
    from .station_real import to_world
    out['export'] = dict(
        pumps=[dict(id=p['id'], x=round(p['x'], 1), y=round(p['y'], 1)) for p in out['pumps']],
        btes=dict(x=round(out['btes']['x'], 1), y=round(out['btes']['y'], 1), holes=holes, field=[(round(x, 1), round(y, 1)) for x, y in field]) if out['btes'] else None,
        a2={k: [round(v, 1) for v in to_world('A2', *xy)] for k, xy in (('emc', (-6.0, 5.2)), ('switchgear', (6.6, 6.0)), ('bess', (-6.0, -6.0)), ('makeup', (6.0, -6.0)))},
    )
    return out


def ccw_pts(pts):
    from .common import ccw
    return ccw([p for p in pts[:-1]] if math.dist(pts[0], pts[-1]) < 1e-6 else pts)


def build_infra(infra):
    from . import infra as I
    for p in infra['pumps']:
        r = I.pumpstation(p['id'])
        r.location = (p['x'], p['y'], 0); r.rotation_euler = (0, 0, p['rz']); r.scale = (PUMP_K,) * 3
    if infra['btes']:
        b = infra['btes']
        r = I.btes_plant()
        r.location = (b['x'], b['y'], 0); r.rotation_euler = (0, 0, b['rz']); r.scale = (BTES_K,) * 3
'''
open(p, 'w', encoding='utf-8').write(s)
print('site ok')
