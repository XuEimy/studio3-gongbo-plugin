"""嘉定校区全部建筑的白膜：每栋 OSM 建筑一个独立对象（一个网格 + 多个材质槽）。

* 轮廓、类型、层数、高度都来自 public/data/campus.geojson（OSM）。
  150 栋里只有 5 栋有实测高度，其余按层数 × 3.3 m 或按类型估算——立面层数随之推算，仅为示意。
* 不做地面、不做校界：渲染时用阴影接收面（shadow catcher）代表地面。
* 立面按类型分五种：
    teaching 教学科研：4.2 m 层高，连续窗带 + 竖梃，楼层线脚，南向入口雨棚，屋面机组
    dorm     宿舍公寓：3.3 m 层高，点式窗，南向阳台板，屋面楼梯间 + 水箱
    hall     大跨场馆：高侧窗带，屋面采光带，货运大门
    small    小型建筑：体块 + 屋面挑檐 + 门
    tower    高层（≥ 45 m）：点式窗，顶部收头
* 每个对象带自定义属性：osm_id、name、building、height、height_source、style。
"""
import math
import bpy, bmesh
from mathutils import Vector
from .common import campus, local, ccw, edges, along, signed_area, centroid, mat

MATS = ('clay', 'window', 'mid', 'dark')
CLAY, WIN, MID, DARK = range(4)


# ---------------- 网格工具（全部写进同一个 bmesh） ----------------
def obox(bm, c, size, ang=0.0, mi=CLAY):
    """以 c 为中心、绕 z 旋转 ang 的长方体。size = (沿边长, 厚度, 高)。"""
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    ca, sa = math.cos(ang), math.sin(ang)
    vs = []
    for dz in (-sz, sz):
        for dx, dy in ((-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy)):
            vs.append(bm.verts.new((c[0] + dx * ca - dy * sa, c[1] + dx * sa + dy * ca, c[2] + dz)))
    for idx in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        f = bm.faces.new([vs[i] for i in idx])
        f.material_index = mi


def ocyl(bm, c, r, h, mi=CLAY, seg=16):
    ring_lo = [bm.verts.new((c[0] + r * math.cos(2 * math.pi * i / seg), c[1] + r * math.sin(2 * math.pi * i / seg), c[2])) for i in range(seg)]
    ring_hi = [bm.verts.new((v.co.x, v.co.y, c[2] + h)) for v in ring_lo]
    for f in (bm.faces.new(ring_lo[::-1]), bm.faces.new(ring_hi)):
        f.material_index = mi
    for i in range(seg):
        f = bm.faces.new((ring_lo[i], ring_lo[(i + 1) % seg], ring_hi[(i + 1) % seg], ring_hi[i]))
        f.material_index = mi


def shell(bm, pts, z0, h, mi=CLAY):
    face = bm.faces.new([bm.verts.new((x, y, z0)) for x, y in pts])
    face.material_index = mi
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    for e in ext['geom']:
        if isinstance(e, bmesh.types.BMVert):
            e.co.z += h
        elif isinstance(e, bmesh.types.BMFace):
            e.material_index = mi


def inside(p, pts):
    x, y = p
    c = False
    for i in range(len(pts)):
        (x1, y1), (x2, y2) = pts[i], pts[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def edge_dist(p, pts):
    best = 1e9
    for i in range(len(pts)):
        (x1, y1), (x2, y2) = pts[i - 1], pts[i]
        dx, dy = x2 - x1, y2 - y1
        t = max(0, min(1, ((p[0] - x1) * dx + (p[1] - y1) * dy) / (dx * dx + dy * dy or 1)))
        best = min(best, math.hypot(p[0] - x1 - t * dx, p[1] - y1 - t * dy))
    return best


def roof_spots(pts, step, margin):
    """屋面上可放设备的点：网格采样，留出女儿墙边距。"""
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    out = []
    y = min(ys) + margin
    while y < max(ys) - margin:
        x = min(xs) + margin
        while x < max(xs) - margin:
            if inside((x, y), pts) and edge_dist((x, y), pts) > margin:
                out.append((x, y))
            x += step
        y += step
    return out


# ---------------- 分类 ----------------
NAME_RULES = (   # 名称优先于 OSM building 标签（标签多为 yes）
    (('体育', '风洞', '地震工程馆', '防控工程馆', '试验中心', '磁悬浮', '实验中心'), 'hall'),
    (('公寓', '友园', '朋园', '宿舍', '别墅'), 'dorm'),
    (('图书馆', '楼', '学院', '研究中心', '食堂', '餐厅', '馆'), 'teaching'),
)


def classify(p, area, h):
    b = p.get('building', 'yes')
    name = p.get('name') or ''
    if h >= 45:
        return 'tower'
    if area < 150 or h <= 6.6:
        return 'small'
    for keys, style in NAME_RULES:
        if any(k in name for k in keys):
            return style
    if b in ('dormitory', 'apartments', 'residential', 'house'):
        return 'dorm'
    if b in ('university', 'college', 'school'):
        return 'teaching'
    return 'hall' if area > 2500 and h <= 20 else 'teaching'


STYLE = {'teaching': 4.2, 'dorm': 3.3, 'hall': 15.0, 'small': 3.3, 'tower': 3.3}


# ---------------- 立面 ----------------
def plinth(bm, es):
    """底部勒脚：比墙面外凸 0.15 m、高 0.6 m 的一圈。"""
    for e in es:
        if e['L'] >= 1.0:
            obox(bm, (*along(e, e['L'] / 2, 0.1), 0.3), (e['L'] + 0.2, 0.3, 0.6), e['ang'], MID)


def facade_teaching(bm, es, H, n, fh):
    for e in es:
        L = e['L']
        if L < 3.0:
            continue
        for f in range(n):
            wh = min(fh - 1.3, 2.4) if f else min(fh - 0.6, 3.0)
            zc = f * fh + (0.5 if f == 0 else 1.0) + wh / 2
            obox(bm, (*along(e, L / 2, 0.04), zc), (L - 1.0, 0.1, wh), e['ang'], WIN)
            obox(bm, (*along(e, L / 2, 0.14), zc - wh / 2 - 0.05), (L - 0.8, 0.28, 0.1), e['ang'], CLAY)   # 窗台
            k = max(1, int((L - 1.0) / 1.8))
            for i in range(k + 1):
                obox(bm, (*along(e, 0.5 + i * (L - 1.0) / k, 0.09), zc), (0.12, 0.1, wh), e['ang'], CLAY)
        for f in range(1, n):
            obox(bm, (*along(e, L / 2, 0.12), f * fh), (L + 0.15, 0.3, 0.32), e['ang'], CLAY)


def facade_dorm(bm, es, H, n, fh):
    for e in es:
        L = e['L']
        if L < 3.0:
            continue
        k = int((L - 1.0) / 3.3)
        south = e['n'][1] < -0.55 and L > 10
        for f in range(n):
            z = f * fh
            for i in range(k):
                t = (L - k * 3.3) / 2 + 1.65 + i * 3.3
                obox(bm, (*along(e, t, 0.04), z + 1.7), (1.5, 0.1, 1.5), e['ang'], WIN)
                obox(bm, (*along(e, t, 0.12), z + 0.9), (1.8, 0.24, 0.08), e['ang'], CLAY)                    # 窗台
                if not south and (i + f) % 3 == 0:                                                         # 空调外机
                    obox(bm, (*along(e, t + 1.1, 0.35), z + 0.55), (0.8, 0.55, 0.55), e['ang'], MID)
                if south and f > 0:                                   # 南向阳台板 + 栏板
                    obox(bm, (*along(e, t, 0.6), z + 0.08), (2.9, 1.2, 0.16), e['ang'], CLAY)
                    obox(bm, (*along(e, t, 1.15), z + 0.6), (2.9, 0.1, 1.0), e['ang'], MID)
        for f in range(1, n):
            obox(bm, (*along(e, L / 2, 0.08), f * fh), (L + 0.1, 0.2, 0.18), e['ang'], MID)


def facade_hall(bm, es, H, n, fh):
    for e in es:
        L = e['L']
        if L < 4.0:
            continue
        obox(bm, (*along(e, L / 2, 0.04), H - 2.2), (L - 1.6, 0.1, 2.0), e['ang'], WIN)       # 高侧窗带
        k = max(1, int((L - 1.6) / 6.0))
        for i in range(k + 1):                                                                # 壁柱
            obox(bm, (*along(e, 0.8 + i * (L - 1.6) / k, 0.2), H / 2), (0.5, 0.4, H), e['ang'], CLAY)
        obox(bm, (*along(e, L / 2, 0.06), 0.4), (L - 0.4, 0.12, 0.8), e['ang'], MID)           # 勒脚
    big = max(es, key=lambda e: e['L'])
    if big['L'] > 12:
        obox(bm, (*along(big, big['L'] * 0.3, 0.06), 2.5), (4.5, 0.14, 5.0), big['ang'], DARK)  # 货运门


def facade_small(bm, es, H, n, fh):
    for e in es:
        L = e['L']
        if L >= 3.0 and H > 3:
            for f in range(max(1, n)):
                obox(bm, (*along(e, L / 2, 0.04), f * fh + 1.8), (min(1.4, L - 1.2), 0.1, 1.2), e['ang'], WIN)
    big = max(es, key=lambda e: e['L'])
    obox(bm, (*along(big, big['L'] * 0.25, 0.06), 1.1), (1.0, 0.12, 2.2), big['ang'], MID)


def facade_tower(bm, es, H, n, fh):
    facade_dorm(bm, es, H, n, fh)
    for e in es:                                                                              # 顶部收头
        obox(bm, (*along(e, e['L'] / 2, 0.2), H - 0.4), (e['L'] + 0.4, 0.5, 0.8), e['ang'], CLAY)


FACADE = {'teaching': facade_teaching, 'dorm': facade_dorm, 'hall': facade_hall, 'small': facade_small, 'tower': facade_tower}


# ---------------- 屋面 ----------------
def roof(bm, pts, es, H, style, area):
    if style == 'small':
        for e in es:                                                                          # 挑檐
            obox(bm, (*along(e, e['L'] / 2, 0.25), H + 0.1), (e['L'] + 0.5, 0.5, 0.2), e['ang'], CLAY)
        return
    for e in es:                                                                              # 女儿墙
        obox(bm, (*along(e, e['L'] / 2, -0.1), H + 0.5), (e['L'] + 0.2, 0.2, 1.0), e['ang'], CLAY)
    spots = roof_spots(pts, 9.0, 4.0)
    if not spots:
        return
    spots.sort(key=lambda p: (round(p[1] / 9), p[0]))
    if style in ('dorm', 'tower'):
        cx, cy = spots[len(spots) // 2]
        obox(bm, (cx, cy, H + 1.6), (4.5, 3.5, 3.2), 0.0, CLAY)                               # 楼梯间
        obox(bm, (cx, cy, H + 3.3), (5.0, 4.0, 0.2), 0.0, MID)
        if len(spots) > 3:
            tx, ty = spots[min(len(spots) - 1, len(spots) // 2 + 2)]
            ocyl(bm, (tx, ty, H), 1.4, 2.4, MID)                                              # 水箱
    elif style == 'hall':
        for i, (x, y) in enumerate(spots[::3][:12]):                                          # 采光带
            obox(bm, (x, y, H + 0.35), (7.0, 2.2, 0.7), 0.0, WIN)
    else:
        n = 1 if area < 1500 else (2 if area < 4000 else 3)
        for i, (x, y) in enumerate(spots[:: max(1, len(spots) // n)][:n]):                    # 空调机组
            obox(bm, (x, y, H + 0.9), (5.0, 2.2, 1.8), 0.0, CLAY)
            for k in range(6):
                obox(bm, (x - 2.0 + k * 0.8, y - 1.12, H + 0.95), (0.06, 0.04, 1.2), 0.0, DARK)


def entrance(bm, es, style):
    if style not in ('teaching', 'hall', 'dorm'):
        return
    cand = [e for e in es if e['L'] > 8]
    if not cand:
        return
    e = max(cand, key=lambda e: -e['n'][1] * min(e['L'], 40))                                # 朝南为主
    w = min(8.0, e['L'] - 3)
    obox(bm, (*along(e, e['L'] / 2, 1.5), 3.9), (w, 3.0, 0.28), e['ang'], CLAY)
    for s in (-1, 1):
        obox(bm, (*along(e, e['L'] / 2 + s * (w / 2 - 0.5), 2.7), 1.9), (0.3, 0.3, 3.8), e['ang'], CLAY)
    obox(bm, (*along(e, e['L'] / 2, 0.05), 1.4), (min(4.0, w - 1), 0.12, 2.8), e['ang'], WIN)


# ---------------- 单栋 / 全校 ----------------
def building(f, col):
    p = f['properties']
    ring_ = f['geometry']['coordinates'][0]
    pts = [local(lon, lat) for lon, lat in ring_]
    if math.dist(pts[0], pts[-1]) < 1e-6:
        pts = pts[:-1]
    pts = ccw(pts)
    # 去掉过密的点（< 0.3 m），避免碎面
    clean = [pts[0]]
    for q in pts[1:]:
        if math.dist(q, clean[-1]) > 0.3:
            clean.append(q)
    pts = clean
    if len(pts) < 3:
        return None
    area = abs(signed_area(pts))
    H = float(p.get('height') or 10)
    style = classify(p, area, H)
    fh = STYLE[style]
    n = int(p['levels']) if p.get('levels') else max(1, round(H / fh))
    fh = H / n if style != 'hall' else H
    bm = bmesh.new()
    shell(bm, pts, 0.0, H)
    es = edges(pts)
    FACADE[style](bm, es, H, n, fh)
    if style != 'small':
        plinth(bm, es)
    roof(bm, pts, es, H, style, area)
    entrance(bm, es, style)
    name = p.get('name') or p['osm_id']
    me = bpy.data.meshes.new('bldg.' + name)
    bm.to_mesh(me); bm.free()
    for m in MATS:
        me.materials.append(mat(m))
    o = bpy.data.objects.new('bldg.' + name, me)
    col.objects.link(o)
    for k in ('osm_id', 'name', 'building', 'height', 'height_source', 'levels'):
        if p.get(k) is not None:
            o[k] = p[k]
    o['style'] = style
    o['estimated'] = bool(p.get('estimated', True))
    return o


def build(skip=(), clip=None):
    """建全校白膜；skip 为要跳过的 osm_id（例如已经单独细化建模的二食堂）；clip 为校界多边形，界外的楼不建。"""
    col = bpy.data.collections.new('campus_buildings')
    bpy.context.scene.collection.children.link(col)
    n = 0
    for f in campus()['features']:
        p = f['properties']
        if p['kind'] != 'building' or f['geometry']['type'] != 'Polygon' or p.get('osm_id') in skip:
            continue
        if clip:
            pts = [local(*c) for c in f['geometry']['coordinates'][0]]
            cx, cy = sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts)
            if not _in_poly((cx, cy), clip):
                continue
        if building(f, col):
            n += 1
    return col, n


def _in_poly(p, r):
    x, y = p
    c = False
    for i in range(len(r)):
        (x1, y1), (x2, y2) = r[i], r[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c
