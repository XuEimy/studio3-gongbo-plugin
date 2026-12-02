"""嘉定校区总装（校园规模）：全校白膜 + 能源站 + 沿道路的余热管网 + 各楼换热机组。

系统思路（情景假设，待校准）
  * 规模：约 400 kW IT（两个 40 尺温水液冷舱），按“夏季宿舍热水预热基荷”定规模，
    让热量全年都有去处；冬季不够的部分由既有热源补足。
  * 串联方式：区域供热的常规做法——高温用户接供水管，低温用户接回水管。
      供水 ~45℃ → 宿舍 / 食堂热水预热（楼栋换热机组）→ 回水 ~33℃
      回水 ~33℃ → 食堂公共区地暖、教学温室 → ~25℃ → 干冷器兜底 → 回换热站冷却芯片
  * 闭式蓄热罐放在能源站，错开算力（24 h 平稳）与用热（早中晚、夜间）的时间差。
建模约定
  * 不做地面、不做校界：渲染时用阴影接收面代表地面。
  * 能源站设备按 PLANT 里的系数放大（夸张示意，多为 2 倍），换热机组按 EXAG_SUB；建筑保持 OSM 真实尺度；管径加粗示意。
  * 管网沿 OSM 道路用最短路径树自动布线（network.py），是示意路由。
  * BOUNDS 只用于网页平面图取景，不裁切模型。
"""
import math
import bpy, bmesh
from .common import campus, footprint, centroid, signed_area, tube, begin, end, box, cyl, _add, _n, mat
from .blocks import BLOCKS
from .blocks import canteen as canteen_block
from . import campus as campus_mod
from . import network
from . import environment

BOUNDS = (-230.0, 150.0, -280.0, 300.0)      # 网页平面图取景：xmin, xmax, ymin, ymax（米）
EXAG_SUB = 2.4                                # （旧）楼栋换热机组夸张系数
KIOSK_K = 1.6                                 # 楼栋换热小室夸张系数
MAIN_Z, MAIN_R, RET_R, SEP = 1.0, 0.42, 0.38, 0.75
SPUR_R = 0.24

# ---------------- 能源站（A 点位东侧：西为道路、东为湖面，已用 validate() 校验不压建筑/水面/道路） ----------------
PLANT = [   # (区块, 标签, x, y, 绕 z 旋转, 夸张系数)
    ('datacenter', None, 8.0, -26.0, math.pi / 2, 2.0),   # 两个 40 尺液冷舱，南北向
    ('heatpump', None, 3.0, -4.5, 0.0, 1.0),               # 热泵提温机房（建筑，按真实尺度）；北侧让出管廊
    ('exchanger', 'a', 0.0, 7.0, 0.0, 2.0),
    ('exchanger', 'b', 0.0, 12.5, 0.0, 2.0),
    ('buffer_tank', None, 12.0, 8.0, 0.0, 2.0),
    ('cooler', 'a', 24.0, -40.0, math.pi / 2, 2.0),           # 三台间距 11.5 m，留出进出水接管
    ('cooler', 'b', 24.0, -28.5, math.pi / 2, 2.0),
    ('cooler', 'c', 24.0, -17.0, math.pi / 2, 2.0),
    ('power', 'a', 33.0, -35.0, 0.0, 2.0),
    ('power', 'b', 33.0, -26.0, 0.0, 2.0),
    ('greenhouse', None, 8.0, 27.0, 0.0, 1.3),             # 比 simulation.js 坐标东移 8 m，避开西侧服务道路
]
PLANT_TAP = (-2.5, 12.5)                       # 能源站接入道路管网的位置

# ---------------- 用户（全校） ----------------
DORM_KEYS = ('友园', '朋园', '公寓', '宿舍')
CANTEEN_KEYS = ('食堂', '餐厅')
TEACH_KEYS = ('图书馆', '楼', '馆', '学院', '研究中心', '实验中心', '活动中心')
MIN_DORM_AREA = 500.0                         # 只接主楼，不接附属小楼
MIN_TEACH_AREA = 1500.0


def _campus_poly():
    f = next(f for f in campus()['features'] if f['properties']['kind'] == 'campus')
    from .common import local
    return [local(*c) for c in f['geometry']['coordinates'][0]]


def _inside(p, r):
    x, y = p
    c = False
    for i in range(len(r)):
        (x1, y1), (x2, y2) = r[i], r[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def consumers():
    """全校用户：宿舍（热水）、食堂（热水 + 公共区地暖）、体育中心（泳池 + 淋浴）、图书馆与教学楼（冬季采暖）。"""
    camp = _campus_poly()
    out = []
    for f in campus()['features']:
        p = f['properties']
        if p['kind'] != 'building' or f['geometry']['type'] != 'Polygon':
            continue
        name, b = p.get('name') or '', p.get('building', '')
        pts = footprint(p['osm_id'])
        cx, cy = centroid(pts)
        if not _inside((cx, cy), camp):
            continue
        area = abs(signed_area(pts))
        levels = float(p.get('levels') or max(1, round(float(p.get('height') or 10) / 3.3)))
        if any(k in name for k in CANTEEN_KEYS):
            kind = 'canteen'
        elif '体育中心' in name:
            kind = 'sports'
        elif '风洞' in name:
            kind = 'teaching'
        elif (any(k in name for k in DORM_KEYS) or b in ('dormitory', 'apartments')) and area >= MIN_DORM_AREA:
            kind = 'dorm'
        elif (b in ('university', 'college', 'school') or any(k in name for k in TEACH_KEYS)) and area >= MIN_TEACH_AREA \
                and not any(k in name for k in DORM_KEYS):
            kind = 'teaching'
        else:
            continue
        out.append(dict(id=p['osm_id'], name=name, kind=kind, pts=pts, cx=cx, cy=cy, gfa=round(area * levels)))
    return out


# ---------------- 工博 A / B / C：按全校用热负荷中心定义 ----------------
# 年用热按楼加权聚类得到三个负荷中心（生活区、南区教学生活混合区、学院区），
# 站房放在各中心附近最近的空地；B、C 与 A 同一套完整配置（不含温室），工博环线 A → B → C → A 把三站串起来。
A_CENTER = (20.0, -8.0)                      # 工博A 站房几何中心（PLANT 的包围盒中心）
PODS = {'B': dict(center=(-48.0, -509.0), name='工博B · 南区站', load='友园南区、朋园、济人楼一带（宿舍 + 教学）'),
        'C': dict(center=(-704.0, -99.0), name='工博C · 学院区站', load='通达馆、智信馆、开物馆等学院楼群（冬季采暖为主）')}
STATION_NAMES = {'A': '工博A · 生活区站'}
STATION_NAMES.update({k: v['name'] for k, v in PODS.items()})
RING_ORDER = ('A', 'B', 'C')                 # 工博环线：A → B → C → A


def all_plant():
    """三座站房的全部设备，统一成 (区块, 标签, x, y, rz, k, 站)。B、C 复用 A 的设备布置（不含温室）。"""
    items = [(n, t, x, y, rz, k, 'A') for n, t, x, y, rz, k in PLANT]
    for sid, pod in PODS.items():
        ox, oy = pod['center'][0] - A_CENTER[0], pod['center'][1] - A_CENTER[1]
        for n, t, x, y, rz, k in PLANT:
            if n != 'greenhouse':
                items.append((n, f'{sid}{t or ""}', x + ox, y + oy, rz, k, sid))
    return items


def _closest_on_poly(p, pts):
    best = None
    for i in range(len(pts)):
        (x1, y1), (x2, y2) = pts[i - 1], pts[i]
        dx, dy = x2 - x1, y2 - y1
        L2 = dx * dx + dy * dy or 1e-9
        t = max(0.1, min(0.9, ((p[0] - x1) * dx + (p[1] - y1) * dy) / L2))
        q = (x1 + t * dx, y1 + t * dy)
        d = math.dist(p, q)
        if best is None or d < best[0]:
            L = math.sqrt(L2)
            best = (d, q, (dy / L, -dx / L))           # 逆时针多边形的外法线
    return best[1], best[2]


class Supports:
    """直埋管网在地面上的表达：沿路由的路面修补带（薄色带，网页“余热”打开时发光）+ 检查井盖。
    管子本身在地下，不建模；不再有任何地上管道和支墩。"""
    def __init__(self):
        self.bm = {}
        self.wells = bmesh.new()

    def along(self, *a, **k):                      # 旧接口：埋地后不需要支墩
        pass

    def ribbon(self, pts, w, m, z=0.125):
        bm = self.bm.setdefault(m, bmesh.new())
        half = w / 2
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            L = math.hypot(xb - xa, yb - ya)
            if L < 0.05:
                continue
            nx, ny = -(yb - ya) / L * half, (xb - xa) / L * half
            bm.faces.new([bm.verts.new((xa - nx, ya - ny, z)), bm.verts.new((xb - nx, yb - ny, z)),
                          bm.verts.new((xb + nx, yb + ny, z)), bm.verts.new((xa + nx, ya + ny, z))])
        for (x, y) in pts[1:-1]:
            bm.faces.new([bm.verts.new((x + half * math.cos(2 * math.pi * k / 10), y + half * math.sin(2 * math.pi * k / 10), z - 0.002)) for k in range(10)])

    def well(self, x, y, r=0.38):
        """检查井：铸铁井盖 + 混凝土井圈（略高出路面）。"""
        for rr, z0, h, mi in ((r + 0.12, 0.10, 0.04, 1), (r, 0.10, 0.055, 0)):
            ring_ = [self.wells.verts.new((x + rr * math.cos(2 * math.pi * k / 16), y + rr * math.sin(2 * math.pi * k / 16), z0 + h)) for k in range(16)]
            f = self.wells.faces.new(ring_); f.material_index = mi
            bot = [self.wells.verts.new((v.co.x, v.co.y, z0)) for v in ring_]
            for k in range(16):
                f = self.wells.faces.new([bot[k], bot[(k + 1) % 16], ring_[(k + 1) % 16], ring_[k]]); f.material_index = mi

    def handhole(self, x, y, a=0.45):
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

    def wells_along(self, pts, every=42.0):
        acc = every / 2
        self.well(*pts[0])
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            L = math.hypot(xb - xa, yb - ya)
            t = acc
            while t < L:
                self.well(xa + (xb - xa) * t / L, ya + (yb - ya) * t / L)
                t += every
            acc = t - L
        self.well(*pts[-1])

    def finish(self):
        for m, bm in self.bm.items():
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            for f in bm.faces:
                if f.normal.z < 0:
                    f.normal_flip()
            me = bpy.data.meshes.new(_n('buried.' + m)); bm.to_mesh(me); bm.free()
            me.materials.append(mat(m))
            _add(bpy.data.objects.new(_n('buried.' + m), me))
        me = bpy.data.meshes.new(_n('wells')); self.wells.to_mesh(me); self.wells.free()
        me.materials.append(mat('manhole')); me.materials.append(mat('mid'))
        _add(bpy.data.objects.new(_n('wells'), me))


def _pair(name, pts, z, r_sup, r_ret, sep, low=False, sup=None):
    """直埋供（左）回（右）管：地面只画两条示踪带，沿线放检查井。low=True 为低温用户（两根都接回水）。"""
    if sup is None:
        return
    left, right = network.offset(pts, sep / 2), network.offset(pts, -sep / 2)
    sup.ribbon(left, max(0.35, r_sup * 1.3), 'ret' if low else 'heat')
    sup.ribbon(right, max(0.3, r_ret * 1.3), 'ret')
    sup.wells_along(pts)


_state = {}


def _inside(p, r):
    x, y = p
    c = False
    for i in range(len(r)):
        (x1, y1), (x2, y2) = r[i], r[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def _segd(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def validate():
    """检查能源站每个区块（按夸张后的占地）是否压到 OSM 建筑、水面或道路；有冲突就打印。"""
    from .common import local
    polys, roads = [], []
    for f in campus()['features']:
        p, g = f['properties'], f['geometry']
        if p['kind'] in ('building', 'water') and g['type'] == 'Polygon':
            polys.append((p['kind'], p.get('name') or p['osm_id'], [local(*c) for c in g['coordinates'][0]]))
        elif p['kind'] == 'road' and g['type'] == 'LineString':
            roads.append((float(p.get('width') or 4), [local(*c) for c in g['coordinates']]))
    ok = True
    from .station_real import STATIONS, station_rects
    for sid in STATIONS:
        for (name, tag, *_), rect in zip(STATIONS[sid]['items'], station_rects(sid)):
            (ax, ay), (bx, by), (cx_, cy_), (dx, dy) = rect
            pts = [(ax + (bx - ax) * u + (dx - ax) * v, ay + (by - ay) * u + (dy - ay) * v) for u in (0, 0.25, 0.5, 0.75, 1) for v in (0, 0.25, 0.5, 0.75, 1)]
            bad = {f'{kd}:{n}' for p in pts for kd, n, r in polys if _inside(p, r)}
            bad |= {'road' for p in pts for wd, line in roads for a, b in zip(line, line[1:]) if _segd(p, a, b) < wd / 2 + 0.5}
            if bad:
                ok = False
                print(f'[validate] {sid} {name}{"_" + tag if tag else ""} 冲突：{", ".join(sorted(bad))}')
    print('[validate] 能源站布局', '无冲突' if ok else '有冲突')


def build(with_campus=True):
    cons = consumers()
    graph = network.RoadGraph()
    gh = next(p for p in PLANT if p[0] == 'greenhouse')
    low_targets = {'greenhouse': (3.0, 31.0)}                     # 温室西山墙进水口（工博A 站场内，埋地）
    targets = {c['id']: (c['cx'], c['cy']) for c in cons}
    targets.update(low_targets)
    # 工博环线：三站沿道路串成一条环形主干（A → C → B → A）；各楼支线从环线上最近处接出
    root_k = graph.nearest(PLANT_TAP)
    comp = graph.component(root_k)
    roots = {'A': root_k}
    roots.update({sid: graph.nearest(p['center'], comp) for sid, p in PODS.items()})
    sp = {sid: graph.dijkstra(r) for sid, r in roots.items()}
    ring, trunk = [], set()
    for s1, s2 in zip(RING_ORDER, RING_ORDER[1:] + RING_ORDER[:1]):
        prev = sp[s1][1]
        path, k = [roots[s2]], roots[s2]
        while k != roots[s1]:
            k = prev[k]; path.append(k)
        ring.append([graph.pos[n] for n in path]); trunk.update(path)
    d0, prev0 = network.dijkstra_multi(graph, trunk)
    taps, owner, children = {}, {}, {}
    for name, xy in targets.items():
        t = graph.nearest(xy, comp)
        taps[name] = t
        owner[name] = 'A' if name in low_targets else min(roots, key=lambda k: sp[k][0].get(t, 1e18))
        k = t
        while k not in trunk:
            p = prev0[k]
            children.setdefault(p, set()).add(k)
            k = p
    dist = {name: sp[owner[name]][0][taps[name]] for name in targets}
    chains = []
    for tn in trunk:
        if tn in children:
            chains.extend(network.chains(graph, tn, {tn: children[tn], **{k: v for k, v in children.items() if k not in trunk}}))

    begin('site')
    sup = Supports()
    for i, ch in enumerate(chains):                                # 主干：沿道路
        _pair(f'main{i}', ch['pts'], MAIN_Z, MAIN_R, RET_R, SEP * 2, sup=sup)
    for i, pts in enumerate(ring):                                 # 工博环线主干：更粗、更深的橙色
        pts = network._simplify(pts)
        left, right = network.offset(pts, SEP * 1.4), network.offset(pts, -SEP * 1.4)
        sup.ribbon(left, 1.0, 'trunk', z=0.13)
        sup.ribbon(right, 0.7, 'ret', z=0.128)
        sup.wells_along(pts, every=36.0)
        sup.ribbon(network.offset(pts, -SEP * 1.4 - 1.3), 0.22, 'elec', z=0.127)          # 通信光缆（与热网同沟）
        sup.handholes_along(network.offset(pts, -SEP * 1.4 - 1.3), every=60.0)
    tap_xy = graph.pos[root_k]                                     # 能源站 → 道路接入点（供水在南 y≈0.85，回水在北 y≈2.35）
    from .station_real import tap_world
    _pair('plant.link', [tap_world('A'), tap_xy], MAIN_Z, MAIN_R, RET_R, SEP * 2, sup=sup)

    # —— 能源站内部管线：站内走地下管沟，地面只画示踪带（B、C 平移复用） ——
    plant_traces = []
    def _bt(name, pts, r, m, *a, **k):
        plant_traces.append(([(p[0], p[1]) for p in pts], max(0.3, r * 1.4), m))
    # ① 算力舱舱顶母管 → 高位管桥（跨过热泵机房）→ 换热站 a
    _bt('plant.dc2hx', [(8.7, -8.8, 8.4), (8.7, 4.2, 8.4), (0.0, 4.2, 8.4), (0.0, 4.2, 3.0), (0.0, 5.0, 3.0)], 0.3, 'heat')
    def portal(*a, **k):
        pass
    portal(8.7, -9.6, 8.4, False, tag='a')                         # 算力舱北端
    portal(8.7, 1.4, 8.4, False, tag='b')                          # 热泵机房北侧
    portal(8.7, 4.2, 8.4, False, tag='c')
    portal(4.5, 4.2, 8.4, True, tag='d')
    # ② 换热站 b → 蓄热罐北侧
    _bt('plant.hx2tank', [(0.0, 14.4, 3.0), (0.0, 16.5, 3.0), (12.0, 16.5, 3.0), (12.0, 12.4, 3.0)], 0.28, 'heat')
    portal(6.0, 16.5, 3.0, True, tag='e')
    # ③ 蓄热罐热水口（罐南侧法兰，约 (12, 0.6, 2.0)）→ 外网供水
    _bt('plant.tank2net', [(12.0, 0.6, 2.0), (12.0, 0.85, 1.5), (12.0, 0.85, MAIN_Z)], 0.3, 'heat')
    # ④ 热泵：从外网供水取 45℃（西侧进），提温后从东侧送回供水
    _bt('plant.hp.in', [(-6.6, 0.85, MAIN_Z), (-6.6, -3.0, 1.2), (-6.0, -3.0, 1.2)], 0.22, 'heat')
    _bt('plant.hp.inret', [(-6.0, -1.9, 1.0), (-5.4, -1.9, 1.0), (-5.4, -1.9, 2.2), (-5.4, 2.35, 2.2), (-5.4, 2.35, MAIN_Z)], 0.2, 'ret')
    _bt('plant.hp.out', [(12.0, -3.0, 1.2), (12.6, -3.0, 1.2), (12.6, 0.85, MAIN_Z), (12.0, 0.85, MAIN_Z)], 0.24, 'heat')
    # ⑤ 外网回水 A（x=19）→ 三台干冷器进水；干冷后回水 B（x=20.4）→ 换热站 b
    _bt('plant.retA', [(12.0, 2.35, MAIN_Z), (19.0, 2.35, MAIN_Z), (19.0, -46.4, MAIN_Z)], 0.28, 'ret')
    sup.along([(12.0, 2.35), (19.0, 2.35), (19.0, -46.4)], MAIN_Z, width=0.9)
    _bt('plant.retB', [(20.4, -47.2, 0.8), (20.4, 18.5, 0.8), (2.0, 18.5, 0.8), (2.0, 14.4, 0.8)], 0.26, 'ret')
    sup.along([(20.4, -47.2), (20.4, 18.5), (2.0, 18.5)], 0.8, width=0.9)
    for name, tag, x, y, rz, k in PLANT:
        if name != 'cooler':
            continue
        yi = y - 5.8                                               # 干冷器进出水接口（放大后在南端）
        _bt(f'plant.cool{tag}.in', [(19.0, yi - 0.6, MAIN_Z), (19.0, yi - 0.6, 1.5), (24.6, yi - 0.6, 1.5), (24.6, yi, 1.0)], 0.2, 'ret')
        _bt(f'plant.cool{tag}.out', [(23.4, yi, 0.8), (23.4, yi - 1.4, 0.8), (20.4, yi - 1.4, 0.8)], 0.2, 'ret')
    # ⑥ 蓄热罐冷水口（约 (13.2, 0.6, 2.6)）→ 回水 B
    _bt('plant.tankcool', [(13.2, 0.6, 2.6), (13.2, -0.6, 2.6), (20.4, -0.6, 2.6), (20.4, -0.6, 0.8)], 0.22, 'ret')
    for y in (-35.0, -26.0):                                       # 箱变 → 算力舱（青蓝，贴地）
        _bt(f'plant.power{y:.0f}', [(29.0, y, 0.2), (27.5, y, 0.2), (27.5, y - 3.0, 0.2), (17.5, y - 3.0, 0.2), (17.5, y - 3.0, 1.0)], 0.16, 'elec')

    # —— 工博B / 工博C：站内管线复制 A 的布置（同一套已校验的接口位置）后平移，再各自接到环线 ——
    site_col = bpy.data.collections['block_site']
    a_objs = [o for o in site_col.objects if o.name.startswith('site.plant.') and not o.name.startswith('site.plant.link')]
    for sid, pod in PODS.items():
        ox, oy = pod['center'][0] - A_CENTER[0], pod['center'][1] - A_CENTER[1]
        for o in a_objs:
            c = o.copy()
            c.name = o.name.replace('site.plant.', f'site.plant{sid}.')
            c.location = (o.location.x + ox, o.location.y + oy, o.location.z)
            site_col.objects.link(c); c.parent = o.parent
        sup.along([(12.0 + ox, 2.35 + oy), (19.0 + ox, 2.35 + oy), (19.0 + ox, -46.4 + oy)], MAIN_Z, width=0.9)
        sup.along([(20.4 + ox, -47.2 + oy), (20.4 + ox, 18.5 + oy), (2.0 + ox, 18.5 + oy)], 0.8, width=0.9)
        rx, ry = graph.pos[roots[sid]]
        _pair(f'plant{sid}.link', [tap_world(sid), (rx, ry)], MAIN_Z, MAIN_R, RET_R, SEP * 2, sup=sup)

    subs = []                                                      # 支线 + 楼栋换热机组
    for c in cons:
        tp = graph.pos[taps[c['id']]]
        q, n = _closest_on_poly(tp, c['pts'])
        off = 0.8 * KIOSK_K + 3.2                                   # 换热小室离墙 3.2 m 以上，避开宿舍阳台（挑出约 1.3 m）
        sx, sy = q[0] + n[0] * off, q[1] + n[1] * off
        rz = math.atan2(-n[1], -n[0]) - math.pi / 2                # 本地 +y 朝向建筑
        net_side = (sx + n[0] * 1.2 * KIOSK_K, sy + n[1] * 1.2 * KIOSK_K)
        _pair(f'spur.{c["id"]}', [tp, net_side], MAIN_Z * 0.7, SPUR_R, SPUR_R * 0.9, SEP * 1.4, sup=sup)
        subs.append(dict(c, sx=sx, sy=sy, rz=rz, tap=tp, road_m=round(dist[c['id']], 1), station=owner[c['id']]))
    for name, xy in low_targets.items():                           # 低温用户接回水管
        tp = graph.pos[taps[name]]
        _pair(f'spur.{name}', [tp, xy], MAIN_Z * 0.7, SPUR_R, SPUR_R * 0.9, SEP * 1.4, low=True, sup=sup)
    infra = place_infra(graph, comp, ring, sup)
    sup.finish()
    end()

    # 三座能源站：按各自场地与负荷单独布置（station_real.STATIONS），真实尺度、真实构造，不设围墙
    from . import station_real
    for sid in station_real.STATIONS:                                # A / B / C 新建站 + A2 配套区 + D / E 既有算力接入站
        station_real.yard(sid)
    build_infra(infra)
    validate()
    for s in subs:                                                 # 楼栋换热机组：预制小室，管道地下进出
        r = station_real.kiosk(s['name'] or s['id'])
        r.location = (s['sx'], s['sy'], 0); r.rotation_euler = (0, 0, s['rz']); r.scale = (KIOSK_K,) * 3
    r = canteen_block.build()
    _, (cx, cy) = canteen_block.outline()
    r.location = (cx, cy, 0)
    if with_campus:
        campus_mod.build(skip={canteen_block.OSM_ID}, clip=_campus_poly())
        from .station_real import station_rects
        foot = [r for sid in station_real.STATIONS for r in station_rects(sid, margin=4.0)] + infra['rects']   # 树、路灯避让设备
        environment.build(skip_polys=foot)
    _state.update(infra=infra, cons=cons, subs=subs, chains=chains, ring=ring, low=low_targets, graph=graph, root=root_k, roots=roots, dist=dist)
    import collections
    cnt = collections.Counter((s['station'], s['kind']) for s in subs)
    print('[users]', dict(sorted(cnt.items())), '共', len(subs), '栋；环网联络段', len(ring))
    far = [s for s in subs if math.dist(s['tap'], (s['sx'], s['sy'])) > 40]
    for s in far:
        print(f"[user] 支线偏长 {s['name'] or s['id']} {math.dist(s['tap'], (s['sx'], s['sy'])):.0f} m")
    return subs


def export_layout(path):
    """把能源站、用户、管网写成 JSON，供网页平面图与文案使用。"""
    import json
    from .common import SITE_A
    st = _state
    r2 = lambda v: round(v, 1)
    plant = []
    for name, tag, x, y, rz, k, sid in all_plant():
        w, d = BLOCKS[name].INFO['plan']
        if abs(math.sin(rz)) > 0.7:
            w, d = d, w
        plant.append(dict(id=name + (f'_{tag}' if tag else ''), kind=name, step=BLOCKS[name].INFO['step'], station=sid,
                          name=BLOCKS[name].INFO['name'], x=r2(x), y=r2(y), w=r2(w * k), d=r2(d * k), exaggeration=k))
    users = [dict(id=s['id'], name=s['name'] or s['id'], kind=s['kind'], x=r2(s['sx']), y=r2(s['sy']),
                  cx=r2(s['cx']), cy=r2(s['cy']), roadDistance=s['road_m'], station=s['station'], gfa=s['gfa'],
                  poly=[(r2(x), r2(y)) for x, y in s['pts']]) for s in st['subs']]
    mains = [[(r2(x), r2(y)) for x, y in ch['pts']] for ch in st['chains']]
    ring = [[(r2(x), r2(y)) for x, y in pts] for pts in st['ring']]
    stations = [dict(id='A', name=STATION_NAMES['A'], x=A_CENTER[0], y=A_CENTER[1], load='友园北区、秋谷苑、体育中心（宿舍热水 + 泳池）')] + \
               [dict(id=k, name=v['name'], x=v['center'][0], y=v['center'][1], load=v['load']) for k, v in PODS.items()] + \
               [dict(id=k, name=v['name'], x=r2(v['x']), y=r2(v['y']), load=v['load'], kind='access') for k, v in st['infra']['access'].items()]
    spurs = [[(r2(s['tap'][0]), r2(s['tap'][1])), (r2(s['sx']), r2(s['sy']))] for s in st['subs']]
    low = [dict(id=k, x=r2(v[0]), y=r2(v[1])) for k, v in st['low'].items()]
    main_len = sum(math.dist(a, b) for ch in st['chains'] for a, b in zip(ch['pts'], ch['pts'][1:]))
    tap = st['graph'].pos[st['root']]
    data = dict(
        origin=dict(lon=SITE_A[0], lat=SITE_A[1], note='本地坐标原点 = A 点位；x 向东、y 向北，单位米'),
        infra=st['infra']['export'], bounds=BOUNDS, plant=plant, users=users, mains=mains, ring=ring, ringOrder=list(RING_ORDER), stations=stations, spurs=spurs, lowTemp=low,
        plantTap=(r2(tap[0]), r2(tap[1])),
        stats=dict(dorms=sum(1 for u in users if u['kind'] == 'dorm'), canteens=sum(1 for u in users if u['kind'] == 'canteen'),
                   sports=sum(1 for u in users if u['kind'] == 'sports'), teaching=sum(1 for u in users if u['kind'] == 'teaching'),
                   mainLength=round(main_len + sum(math.dist(a, b) for pts in st['ring'] for a, b in zip(pts, pts[1:]))),
                   note='主干长度为沿道路的示意路由长度（单根），不是设计管长'),
        source='OpenStreetMap contributors (ODbL) · Geofabrik 2026-11-17；能源站摆位与管网为示意，待现场核实',
    )
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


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
                sup.dot(x, y, 0.38, 'ret'); row.append((x, y)); holes += 1
            x += 5.5
        if len(row) > 1:
            sup.ribbon(row, 0.22, 'ret', z=0.168); rows.append(row)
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
