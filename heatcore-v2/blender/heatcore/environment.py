"""嘉定校区环境：道路（带路缘、中心线）、路灯、树、运动场、湖面。

* 全部来自 OSM（campus.geojson）；不做整块地面，道路 / 运动场 / 湖面是贴地薄片，阴影代表地面。
* 路灯与树用“共用网格的实例”（同一份 mesh 多个对象），渲染和导出 glTF（GPU instancing）都轻。
* 摆放时用 50 m 网格的空间索引，避开建筑、水面、运动场和道路。
* 树的位置是按规则生成的示意，不是真实树木普查。
"""
import math, random
import bpy, bmesh
from .common import campus, local, mat
from . import campus as campus_mod

CELL = 50.0
VEHICLE = {'trunk', 'primary', 'secondary', 'tertiary', 'residential', 'unclassified', 'service'}
WALK = {'footway', 'pedestrian', 'path', 'steps'}
CENTERLINE = {'trunk', 'primary', 'secondary', 'tertiary'}
RNG = random.Random(20261128)


# ---------------- 空间索引 ----------------
class Index:
    def __init__(self):
        self.polys, self.segs = {}, {}

    def _cells(self, xs, ys, pad=0.0):
        for i in range(int((min(xs) - pad) // CELL), int((max(xs) + pad) // CELL) + 1):
            for j in range(int((min(ys) - pad) // CELL), int((max(ys) + pad) // CELL) + 1):
                yield i, j

    def add_poly(self, pts):
        for c in self._cells([p[0] for p in pts], [p[1] for p in pts]):
            self.polys.setdefault(c, []).append(pts)

    def add_seg(self, a, b, half):
        for c in self._cells([a[0], b[0]], [a[1], b[1]], half):
            self.segs.setdefault(c, []).append((a, b, half))

    def blocked(self, p, margin):
        c = (int(p[0] // CELL), int(p[1] // CELL))
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                k = (c[0] + di, c[1] + dj)
                for r in self.polys.get(k, ()):
                    if _inside(p, r) or _edge_dist(p, r) < margin:
                        return True
                for a, b, half in self.segs.get(k, ()):
                    if _seg_dist(p, a, b) < half + margin:
                        return True
        return False


def _inside(p, r):
    x, y = p
    c = False
    for i in range(len(r)):
        (x1, y1), (x2, y2) = r[i], r[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def _seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def _edge_dist(p, r):
    return min(_seg_dist(p, r[i - 1], r[i]) for i in range(len(r)))


def _link(name, me, col):
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def _finish(bm, name, mats, col):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(mat(m))
    return _link(name, me, col)


# ---------------- 道路 ----------------
def _ribbon(bm, pts, half, z, mi):
    """道路面：每段一个四边形 + 每个折点一个圆盘，拐角不留缝。"""
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        L = math.hypot(xb - xa, yb - ya)
        if L < 0.05:
            continue
        nx, ny = -(yb - ya) / L * half, (xb - xa) / L * half
        f = bm.faces.new([bm.verts.new((xa + nx, ya + ny, z)), bm.verts.new((xa - nx, ya - ny, z)),
                          bm.verts.new((xb - nx, yb - ny, z)), bm.verts.new((xb + nx, yb + ny, z))])
        f.material_index = mi
    for (x, y) in pts:
        n = 12
        f = bm.faces.new([bm.verts.new((x + half * math.cos(2 * math.pi * k / n), y + half * math.sin(2 * math.pi * k / n), z - 0.002)) for k in range(n)])
        f.material_index = mi


def roads(col, index):
    feats = [f for f in campus()['features'] if f['properties']['kind'] == 'road' and f['geometry']['type'] == 'LineString']
    bm = bmesh.new()             # 0 road · 1 path · 2 curb · 3 mark
    lights = []
    for fi, f in enumerate(feats):
        p = f['properties']
        hw = p.get('highway') or 'service'
        w = float(p.get('width') or (2.5 if hw in WALK else 6))
        half = w / 2
        pts = [local(*c) for c in f['geometry']['coordinates']]
        walk = hw in WALK
        # 每条路高度错开几毫米：路口处多条路面重叠时不共面（共面会互相投影发黑、网页里也会 z-fighting 闪）
        _ribbon(bm, pts, half, (0.06 if walk else 0.1) + 0.0025 * (fi % 6), 1 if walk else 0)
        for a, b in zip(pts, pts[1:]):
            index.add_seg(a, b, half)
        if walk:
            continue
        for a, b in zip(pts, pts[1:]):                      # 路缘石
            L = math.dist(a, b)
            if L < 1.0:
                continue
            ang = math.atan2(b[1] - a[1], b[0] - a[0])
            nx, ny = -math.sin(ang), math.cos(ang)
            for s in (-1, 1):
                c = ((a[0] + b[0]) / 2 + nx * s * (half + 0.12), (a[1] + b[1]) / 2 + ny * s * (half + 0.12), 0.1)
                campus_mod.obox(bm, c, (L, 0.25, 0.2), ang, 2)
            if hw in CENTERLINE:                              # 中心虚线
                k = int(L // 9)
                for i in range(k):
                    t = (i + 0.5) * 9 / L
                    campus_mod.obox(bm, (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 0.11), (3.0, 0.15, 0.02), ang, 3)
        # 路灯候选点：沿路每 30 m，左右交替
        acc, side = 15.0, 1
        for a, b in zip(pts, pts[1:]):
            L = math.dist(a, b)
            ang = math.atan2(b[1] - a[1], b[0] - a[0])
            nx, ny = -math.sin(ang), math.cos(ang)
            d = acc
            while d < L:
                t = d / L
                lights.append(((a[0] + (b[0] - a[0]) * t + nx * side * (half + 1.2),
                                a[1] + (b[1] - a[1]) * t + ny * side * (half + 1.2)), ang + (math.pi if side > 0 else 0)))
                side = -side
                d += 30.0
            acc = d - L
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _finish(bm, 'env.roads', ('road', 'path', 'curb', 'mark'), col)
    return lights


# ---------------- 运动场、湖面 ----------------
def grounds(col, index):
    bm = bmesh.new()             # 0 pitch · 1 court · 2 track · 3 water
    for f in campus()['features']:
        p, g = f['properties'], f['geometry']
        if p['kind'] not in ('sport', 'water') or g['type'] != 'Polygon':
            continue
        pts = [local(*c) for c in g['coordinates'][0][:-1]]
        if len(pts) < 3:
            continue
        index.add_poly(pts)
        if p['kind'] == 'water':
            mi, z = 3, 0.04
        else:
            name, sp = p.get('name') or '', p.get('sport') or ''
            # 名字叫“运动场”但 sport=soccer 的是中间的足球草坪，不是跑道
            mi = 2 if ('运动场' in name and sp not in ('soccer', 'football')) else (1 if any(k in name + sp for k in ('篮球', '网球', 'tennis', 'basketball', 'gymnastics')) else 0)
            z = 0.14 + 0.012 * (1 if campus_mod.signed_area(pts) and abs(campus_mod.signed_area(pts)) < 10000 else 0)   # 嵌套场地（球场在跑道里）抬高一点，避免共面
        if campus_mod.signed_area(pts) < 0:
            pts = pts[::-1]
        try:
            face = bm.faces.new([bm.verts.new((x, y, 0.0)) for x, y in pts])
        except ValueError:
            continue
        face.material_index = mi
        ext = bmesh.ops.extrude_face_region(bm, geom=[face])
        for e in ext['geom']:
            if isinstance(e, bmesh.types.BMVert):
                e.co.z += z
            elif isinstance(e, bmesh.types.BMFace):
                e.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _finish(bm, 'env.grounds', ('pitch', 'court', 'track', 'water'), col)


# ---------------- 路灯、树（共用网格的实例） ----------------
def _lamp_mesh():
    bm = bmesh.new()
    campus_mod.ocyl(bm, (0, 0, 0), 0.2, 0.4, 2, seg=10)                       # 灯座（curb 色）
    campus_mod.ocyl(bm, (0, 0, 0.4), 0.07, 6.2, 2, seg=8)                     # 灯杆
    campus_mod.obox(bm, (0.7, 0, 6.55), (1.5, 0.08, 0.08), 0.0, 2)            # 灯臂
    campus_mod.obox(bm, (1.35, 0, 6.45), (0.6, 0.28, 0.12), 0.0, 4)           # 灯头（暖白）
    me = bpy.data.meshes.new('lamp'); bm.to_mesh(me); bm.free()
    for m in ('road', 'path', 'curb', 'mark', 'lamp'):
        me.materials.append(mat(m))
    return me


def _tree_mesh(kind):
    bm = bmesh.new()
    campus_mod.ocyl(bm, (0, 0, 0), 0.16, 2.4, 0, seg=8)                       # 树干
    if kind == 'round':
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=2.3)
        for v in ret['verts']:
            v.co.z = v.co.z * 1.05 + 3.9
    else:                                                                    # 锥形（常绿）
        ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=1.9, radius2=0.0, depth=5.2)
        for v in ret['verts']:
            v.co.z += 2.0 + 2.6
    crown = set(ret['verts'])
    for f in bm.faces:
        if all(v in crown for v in f.verts):
            f.material_index = 1
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new('tree_' + kind); bm.to_mesh(me); bm.free()
    me.materials.append(mat('trunk')); me.materials.append(mat('tree'))
    return me


def lights_and_trees(col, index, light_spots, camp):
    lamp = _lamp_mesh()
    n_l = 0
    for (x, y), ang in light_spots:
        if not _inside((x, y), camp) or index.blocked((x, y), 0.6):
            continue
        o = _link(f'env.lamp.{n_l}', lamp, col)
        o.location = (x, y, 0); o.rotation_euler = (0, 0, ang)
        n_l += 1
    meshes = {'round': _tree_mesh('round'), 'cone': _tree_mesh('cone')}
    spots = []
    # 行道树：沿车行道两侧每 12 m
    for f in campus()['features']:
        p = f['properties']
        if p['kind'] != 'road' or f['geometry']['type'] != 'LineString' or (p.get('highway') or '') not in VEHICLE:
            continue
        half = float(p.get('width') or 6) / 2
        pts = [local(*c) for c in f['geometry']['coordinates']]
        for a, b in zip(pts, pts[1:]):
            L = math.dist(a, b)
            ang = math.atan2(b[1] - a[1], b[0] - a[0])
            nx, ny = -math.sin(ang), math.cos(ang)
            d = 6.0
            while d < L:
                t = d / L
                for s in (-1, 1):
                    spots.append((a[0] + (b[0] - a[0]) * t + nx * s * (half + 3.2), a[1] + (b[1] - a[1]) * t + ny * s * (half + 3.2), 'round'))
                d += 12.0
    # 校园空地：18 m 网格 + 抖动
    xs = [p[0] for p in camp]; ys = [p[1] for p in camp]
    y = min(ys)
    while y < max(ys):
        x = min(xs)
        while x < max(xs):
            spots.append((x + RNG.uniform(-6, 6), y + RNG.uniform(-6, 6), 'cone' if RNG.random() < 0.3 else 'round'))
            x += 18.0
        y += 18.0
    n_t = 0
    placed = Index()
    for x, y, kind in spots:
        if not _inside((x, y), camp) or index.blocked((x, y), 2.6) or placed.blocked((x, y), 4.0):
            continue
        o = _link(f'env.tree.{n_t}', meshes[kind], col)
        s = RNG.uniform(0.8, 1.25)
        o.location = (x, y, 0); o.scale = (s, s, s * RNG.uniform(0.9, 1.15)); o.rotation_euler = (0, 0, RNG.uniform(0, 6.28))
        placed.add_seg((x, y), (x, y), 0.0)
        n_t += 1
    return n_l, n_t


def build(skip_polys=()):
    """建环境；skip_polys 为额外需要避让的多边形（例如能源站占地）。"""
    col = bpy.data.collections.new('environment')
    bpy.context.scene.collection.children.link(col)
    index = Index()
    for f in campus()['features']:
        p, g = f['properties'], f['geometry']
        if p['kind'] == 'building' and g['type'] == 'Polygon':
            index.add_poly([local(*c) for c in g['coordinates'][0][:-1]])
    for pts in skip_polys:
        index.add_poly(pts)
    camp = next([local(*c) for c in f['geometry']['coordinates'][0]] for f in campus()['features'] if f['properties']['kind'] == 'campus')
    grounds(col, index)
    spots = roads(col, index)
    n_l, n_t = lights_and_trees(col, index, spots, camp)
    print(f'[env] 路灯 {n_l} 盏，树 {n_t} 棵', flush=True)
    return col
