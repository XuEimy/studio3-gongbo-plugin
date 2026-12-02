"""工博热芯 hero 主视觉 v2：白膜（white clay）+ 彩色点缀，分区块。

用法（命令行，无界面）：
  blender -b -P blender/hero.py -- --geojson public/data/campus.geojson \
          --out public/assets/hero.png [--draft] [--opaque] [--res 640]

设计：
  * 地面是一块薄底板，嘉定校区 OSM 轮廓只做“贴地平面线稿”，不凸起建筑。
  * 5 个功能区块各占一块独立底座，彼此留缝：
      1 电力接入  2 算力模块  3 液冷热交换  4 教学温室  5 热水预热
  * 除彩色点缀外一律白膜材质：橙=余热/液冷，青蓝=电力，绿=温室作物，淡蓝=冷水/水系。
  * 设备为放大示意，不是实际尺寸，也不代表已建成设施。
数据：校园轮廓 © OpenStreetMap contributors (ODbL)。
"""
import bpy, bmesh, json, math, sys, os
from mathutils import Vector

# ---------------- 参数 ----------------
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
GEOJSON = arg('--geojson', 'public/data/campus.geojson')
OUT = arg('--out', 'public/assets/hero.png')
DRAFT = '--draft' in argv
OPAQUE = '--opaque' in argv
RES = int(arg('--res', 0) or 0)
DBG = '--dbg' in argv
CROP = [float(v) for v in arg('--crop', '').split(',')] if arg('--crop') else None

SITE_A = (121.21385, 31.28978)         # A 点位：学生生活区（见 src/simulation.js）
HALF_M = 430.0                         # 底板水平半宽（米）
SLAB_W, SLAB_D, SLAB_T = 24.0, 11.4, 0.5
S = SLAB_W / (2 * HALF_M)              # 米 → 单位
Z0 = SLAB_T                            # 底板顶面
TH = 0.3                               # 区块底座厚度
PZ = Z0 + TH                           # 区块顶面

CLAY = (0.93, 0.92, 0.89, 1)
CLAY_MID = (0.86, 0.85, 0.82, 1)
CLAY_DARK = (0.74, 0.73, 0.70, 1)
ORANGE = (0.91, 0.40, 0.17, 1)         # 热
CYAN = (0.24, 0.56, 0.69, 1)           # 电
GREEN = (0.37, 0.61, 0.42, 1)          # 温室
WATER = (0.66, 0.80, 0.85, 1)
PITCH = (0.80, 0.87, 0.78, 1)

def project(lon, lat):
    x = (lon - SITE_A[0]) * 111320 * math.cos(math.radians(SITE_A[1]))
    y = (lat - SITE_A[1]) * 110574
    return x * S, y * S

# ---------------- 场景 / 材质 ----------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def setin(node, value, *names):
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return

def material(name, color, rough=0.85, emit=None, strength=0.0, glass=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    setin(b, color, 'Base Color')
    setin(b, rough, 'Roughness')
    setin(b, 0.2, 'Specular IOR Level', 'Specular')
    if emit:
        setin(b, emit, 'Emission Color', 'Emission')
        setin(b, strength, 'Emission Strength')
    if glass:
        setin(b, 0.92, 'Transmission Weight', 'Transmission')
        setin(b, 1.08, 'IOR')
        setin(b, 0.16, 'Roughness')
    return m

M = {
    'clay': material('clay', CLAY),

    'mid': material('mid', CLAY_MID),
    'dark': material('dark', CLAY_DARK),
    'road': material('road', (0.80, 0.79, 0.76, 1)),
    'water': material('water', WATER, 0.9),
    'pitch': material('pitch', PITCH),
    'heat': material('heat', ORANGE, 0.45, ORANGE, 1.1),
    'elec': material('elec', CYAN, 0.45, CYAN, 1.2),
    'green': material('green', GREEN, 0.85),
    'glass': material('glass', (0.95, 0.97, 0.96, 1), glass=True),
}

if DBG:
    for n_, c_ in (('mid', (1, 0, 0, 1)), ('dark', (0, 0, 1, 1)), ('water', (0, 1, 0, 1))):
        b_ = M[n_].node_tree.nodes['Principled BSDF']
        setin(b_, c_, 'Emission Color', 'Emission'); setin(b_, 1.0, 'Emission Strength')

def link(obj, mat=None):
    bpy.context.collection.objects.link(obj)
    if mat:
        obj.data.materials.append(M[mat])
    return obj

def box(name, size, loc, mat, bevel=0.03, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me), mat)
    o.location = loc
    o.rotation_euler = rot
    if bevel:
        md = o.modifiers.new('bevel', 'BEVEL'); md.width = bevel; md.segments = 3
    return o

def cyl(name, r, h, loc, mat, rot=(0, 0, 0), verts=40, r2=None):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=h)
    bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me), mat)
    o.location = loc
    o.rotation_euler = rot
    for p in o.data.polygons: p.use_smooth = True
    return o

def sphere(name, r, loc, mat, scale=(1, 1, 1)):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=r)
    bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me), mat)
    o.location = loc; o.scale = scale
    for p in o.data.polygons: p.use_smooth = True
    return o

def tube(name, pts, radius, mat, cyclic=False, joints=True):
    """折线管路：POLY 曲线加倒角，拐点处补一个小球使弯头圆润。"""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 5
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
    sp.use_cyclic_u = cyclic
    cu.materials.append(M[mat])
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    if joints:
        for i, p in enumerate(pts):
            if 0 < i < len(pts) - 1 or cyclic:
                sphere(f'{name}_j{i}', radius * 1.02, p, mat)
    return o

def ring(name, r, loc, mat, tube_r=0.02, rot=(0, 0, 0), n=24):
    pts = [(loc[0], loc[1] + 0, loc[2])]  # 占位，下面用局部坐标生成
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = tube_r
    sp = cu.splines.new('POLY'); sp.points.add(n - 1)
    for i in range(n):
        a = 2 * math.pi * i / n
        sp.points[i].co = (r * math.cos(a), r * math.sin(a), 0, 1)
    sp.use_cyclic_u = True
    cu.materials.append(M[mat])
    o = bpy.data.objects.new(name, cu); o.location = loc; o.rotation_euler = rot
    bpy.context.collection.objects.link(o)
    return o

# ---------------- 底板 ----------------
box('slab', (SLAB_W, SLAB_D, SLAB_T), (0, 0, SLAB_T / 2), 'mid', bevel=0.22)

def inside(x, y, m=0.0):
    return abs(x) <= SLAB_W / 2 - m and abs(y) <= SLAB_D / 2 - m

# ---------------- 校园平面线稿：贴地，不凸起 ----------------
data = json.load(open(GEOJSON, encoding='utf-8'))
feats = data['features']

def flat_polys(kind, mat, z, test=lambda p: True):
    bm = bmesh.new()
    for f in feats:
        p = f['properties']
        if p['kind'] != kind or not test(p):
            continue
        ring_ = f['geometry']['coordinates'][0][:-1]
        pts = [project(lon, lat) for lon, lat in ring_]
        if len(pts) < 3 or not all(inside(x, y, 0.15) for x, y in pts):
            continue
        area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
        if area < 0:
            pts = pts[::-1]
        try:
            bm.faces.new([bm.verts.new((x, y, z)) for x, y in pts])
        except ValueError:
            continue
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='EAR_CLIP')
    me = bpy.data.meshes.new(kind); bm.to_mesh(me); bm.free()
    link(bpy.data.objects.new(kind, me), mat)

flat_polys('building', 'dark', Z0 + 0.02)     # 建筑只是浅一档的平面印记
flat_polys('sport', 'pitch', Z0 + 0.03)
flat_polys('water', 'water', Z0 + 0.04)

cu = bpy.data.curves.new('roads', 'CURVE'); cu.dimensions = '3D'
cu.bevel_depth = 0.02; cu.bevel_resolution = 1
def add_run(run):
    if len(run) > 1:
        sp = cu.splines.new('POLY'); sp.points.add(len(run) - 1)
        for i, q in enumerate(run): sp.points[i].co = (*q, 1)
for f in feats:
    if f['properties']['kind'] != 'road':
        continue
    run = []
    for lon, lat in f['geometry']['coordinates']:
        x, y = project(lon, lat)
        if inside(x, y, 0.15):
            run.append((x, y, Z0 + 0.05))
        else:
            add_run(run); run = []
    add_run(run)
cu.materials.append(M['road'])
bpy.context.collection.objects.link(bpy.data.objects.new('roads', cu))

# ---------------- 区块底座 ----------------
def tile(name, cx, cy, w, d, accent):
    box(name, (w, d, TH), (cx, cy, Z0 + TH / 2), 'clay', bevel=0.09)
    box(name + '_edge', (w - 0.5, 0.07, 0.035), (cx, cy - d / 2 + 0.02, Z0 + TH + 0.012), accent, bevel=0)  # 前沿色条
    cyl(name + '_badge', 0.26, 0.07, (cx - w / 2 + 0.55, cy - d / 2 + 0.55, PZ + 0.035), accent)        # 编号圆盘位

T = {
    'elec':  (-9.0, 0.0, 4.6, 8.0),
    'comp':  (-3.3, 0.0, 6.0, 8.0),
    'heatx': (1.4, 0.0, 3.4, 8.0),
    'green': (7.7, 1.95, 6.8, 3.8),
    'water': (7.7, -2.55, 6.8, 3.2),
}
ACC = {'elec': 'elec', 'comp': 'heat', 'heatx': 'heat', 'green': 'green', 'water': 'water'}
for k, (cx, cy, w, d) in T.items():
    tile('tile_' + k, cx, cy, w, d, ACC[k])

# ---------------- 1 电力接入 ----------------
ex, ey = T['elec'][0], T['elec'][1]
for i, dy in enumerate((-1.7, 0.6)):                         # 两台变压器
    cx, cy = ex - 0.5, ey + dy
    box(f'trf{i}', (1.5, 1.2, 1.35), (cx, cy, PZ + 0.675), 'clay', bevel=0.05)
    box(f'trf{i}_base', (1.7, 1.4, 0.1), (cx, cy, PZ + 0.05), 'dark', bevel=0.02)
    for k in range(7):                                       # 散热片
        box(f'trf{i}_fin{k}', (0.05, 1.0, 1.0), (cx + 0.78, cy - 0.45 + k * 0.15, PZ + 0.68), 'mid', bevel=0.01)
    for k in range(3):                                       # 套管绝缘子
        x = cx - 0.45 + k * 0.45
        cyl(f'trf{i}_ins{k}', 0.07, 0.34, (x, cy, PZ + 1.35 + 0.17), 'mid', verts=16)
        for r_ in range(3):
            cyl(f'trf{i}_insr{k}{r_}', 0.115, 0.03, (x, cy, PZ + 1.43 + r_ * 0.09), 'clay', verts=16)
    box(f'trf{i}_led', (0.04, 0.5, 0.06), (cx - 0.76, cy, PZ + 1.0), 'elec', bevel=0)
box('swg', (1.0, 2.6, 1.9), (ex + 1.35, ey - 0.6, PZ + 0.95), 'clay', bevel=0.05)  # 开关柜
for k in range(3):
    box(f'swg_door{k}', (0.03, 0.7, 1.5), (ex + 1.35 - 0.51, ey - 1.5 + k * 0.9, PZ + 0.95), 'mid', bevel=0.01)
    box(f'swg_led{k}', (0.035, 0.16, 0.05), (ex + 1.35 - 0.52, ey - 1.5 + k * 0.9, PZ + 1.55), 'elec', bevel=0)
tube('cable_in', [(ex - 2.2, ey - 3.9, Z0 + 0.03), (ex - 2.2, ey - 1.7, PZ + 0.04), (ex - 1.3, ey - 1.7, PZ + 0.04)], 0.05, 'elec')
tube('cable_to_comp', [(ex + 1.85, ey - 0.6, PZ + 0.5), (ex + 2.7, ey - 0.6, PZ + 0.5), (ex + 2.7, ey - 0.6, Z0 + 0.06), (T['comp'][0] - 0.2, ey - 0.6, Z0 + 0.06)], 0.05, 'elec')

# ---------------- 2 算力模块：2×2 GPU 液冷机柜 ----------------
cx0, cy0 = T['comp'][0], T['comp'][1]
mods = [(cx0 - 1.45, cy0 - 1.9), (cx0 + 1.45, cy0 - 1.9), (cx0 - 1.45, cy0 + 1.9), (cx0 + 1.45, cy0 + 1.9)]
MW, MD, MH = 1.7, 1.55, 2.0
port_tops = []
for i, (mx, my) in enumerate(mods):
    box(f'mod{i}_base', (MW + 0.1, MD + 0.1, 0.12), (mx, my, PZ + 0.06), 'dark', bevel=0.02)
    box(f'mod{i}', (MW, MD, MH), (mx, my, PZ + 0.12 + MH / 2), 'clay', bevel=0.06)
    fy = my - MD / 2 - 0.015                                 # 前面板（-y）
    box(f'mod{i}_door', (MW - 0.3, 0.03, MH - 0.55), (mx, fy, PZ + 0.12 + 0.2 + (MH - 0.55) / 2), 'mid', bevel=0.01)
    for k in range(9):                                       # 前面板散热槽
        box(f'mod{i}_vent{k}', (MW - 0.7, 0.03, 0.035), (mx, fy - 0.012, PZ + 0.62 + k * 0.12), 'dark', bevel=0)
    box(f'mod{i}_handle', (0.05, 0.05, 0.5), (mx + MW / 2 - 0.3, fy - 0.045, PZ + 1.2), 'dark', bevel=0.01)
    box(f'mod{i}_led', (MW - 0.5, 0.03, 0.06), (mx, fy - 0.01, PZ + 0.12 + MH - 0.2), 'elec', bevel=0)
    sx = mx + MW / 2 + 0.015                                 # 侧面板（+x）竖向格栅
    for k in range(8):
        box(f'mod{i}_grille{k}', (0.03, 0.06, MH - 0.8), (sx, my - 0.6 + k * 0.17, PZ + 0.12 + MH / 2), 'dark', bevel=0)
    box(f'mod{i}_cap', (MW - 0.2, MD - 0.2, 0.05), (mx, my, PZ + 0.12 + MH + 0.02), 'mid', bevel=0.01)
    for dx in (-0.4, 0.4):                                   # 顶部液冷出口
        cyl(f'mod{i}_port{dx}', 0.13, 0.16, (mx + dx, my, PZ + 0.12 + MH + 0.1), 'heat', verts=24)
    port_tops.append((mx, my, PZ + 0.12 + MH + 0.18))

HZ = PZ + MH + 0.95                                          # 汇流管高度
for row, ry in enumerate((cy0 - 1.9, cy0 + 1.9)):
    for j, mx in enumerate((cx0 - 1.45, cx0 + 1.45)):
        tube(f'riser{row}{j}', [(mx + 0.4, ry, port_tops[row * 2 + j][2]), (mx + 0.4, ry, HZ)], 0.06, 'heat', joints=False)
    tube(f'hdr{row}', [(cx0 - 1.05, ry, HZ), (cx0 + 2.6, ry, HZ)], 0.085, 'heat')
    for j, mx in enumerate((cx0 - 1.45, cx0 + 1.45)):
        tube(f'riser_b{row}{j}', [(mx - 0.4, ry, port_tops[row * 2 + j][2]), (mx - 0.4, ry, HZ - 0.35), (mx - 0.4 - 0.0, ry, HZ - 0.35)], 0.05, 'heat', joints=False)
tube('hdr_cross', [(cx0 + 2.6, cy0 - 1.9, HZ), (cx0 + 2.6, cy0 + 1.9, HZ)], 0.095, 'heat')
tube('trunk_to_hx', [(cx0 + 2.6, cy0, HZ), (T['heatx'][0] - 0.2, cy0, HZ)], 0.095, 'heat')
for sy in (cy0 - 1.9, cy0, cy0 + 1.9):                       # 管架立柱
    box(f'post{sy}', (0.08, 0.08, HZ - PZ), (cx0 + 2.6, sy, PZ + (HZ - PZ) / 2), 'mid', bevel=0.01)

# ---------------- 3 液冷热交换 ----------------
hx, hy = T['heatx'][0], T['heatx'][1]
box('hx_frame_a', (1.2, 0.18, 2.0), (hx - 0.2, hy - 0.8, PZ + 1.0), 'clay', bevel=0.03)
box('hx_frame_b', (1.2, 0.18, 2.0), (hx - 0.2, hy + 0.8, PZ + 1.0), 'clay', bevel=0.03)
for k in range(18):                                          # 板片组
    box(f'hx_plate{k}', (1.1, 0.025, 1.85), (hx - 0.2, hy - 0.66 + k * 0.078, PZ + 1.0), 'mid' if k % 2 else 'dark', bevel=0)
cyl('hx_rod_t', 0.03, 1.8, (hx - 0.2, hy, PZ + 1.9), 'dark', rot=(math.pi / 2, 0, 0), verts=12)
cyl('hx_rod_b', 0.03, 1.8, (hx - 0.2, hy, PZ + 0.15), 'dark', rot=(math.pi / 2, 0, 0), verts=12)
for k, (zz, m_) in enumerate(((PZ + 1.75, 'heat'), (PZ + 0.35, 'heat'))):   # 端板接口
    cyl(f'hx_port{k}', 0.13, 0.4, (hx + 0.55, hy - 0.8, zz), m_, rot=(0, math.pi / 2, 0), verts=24)
# 两台循环泵
for k, py in enumerate((hy - 2.2, hy + 2.2)):
    cyl(f'pump{k}_motor', 0.3, 0.9, (hx - 0.9, py, PZ + 0.42), 'clay', rot=(0, math.pi / 2, 0), verts=32)
    for r_ in range(4):
        cyl(f'pump{k}_fin{r_}', 0.315, 0.03, (hx - 1.15 + r_ * 0.14, py, PZ + 0.42), 'mid', rot=(0, math.pi / 2, 0), verts=32)
    sphere(f'pump{k}_volute', 0.36, (hx - 0.2, py, PZ + 0.42), 'clay')
    box(f'pump{k}_pad', (1.6, 0.8, 0.07), (hx - 0.6, py, PZ + 0.035), 'dark', bevel=0.01)
    cyl(f'pump{k}_out', 0.1, 0.6, (hx - 0.2, py, PZ + 0.85), 'heat', verts=20)
    ring(f'valve{k}_wheel', 0.2, (hx - 0.2, py, PZ + 1.2), 'heat', tube_r=0.025)
    cyl(f'valve{k}_stem', 0.025, 0.4, (hx - 0.2, py, PZ + 1.05), 'dark', verts=10)
# 回路连接：回流管（压力表小圆盘）+ 去往温室 / 热水的出水管
for k, py in enumerate((hy - 2.2, hy + 2.2)):
    tube(f'ret{k}', [(hx - 0.2, py, PZ + 1.2), (hx - 0.2, py, PZ + 2.35), (hx - 0.2, hy + (-0.8 if k == 0 else 0.8), PZ + 2.35), (hx - 0.2, hy + (-0.8 if k == 0 else 0.8), PZ + 1.95)], 0.055, 'heat', joints=False)
cyl('gauge', 0.14, 0.05, (hx - 0.6, hy - 0.9, PZ + 2.5), 'clay', rot=(math.pi / 2, 0, 0), verts=24)
OUTZ = PZ + 0.35
tube('out_to_green', [(hx + 0.55, hy - 0.8, OUTZ), (hx + 1.55, hy - 0.8, OUTZ), (hx + 1.55, T['green'][1], OUTZ), (T['green'][0] - T['green'][2] / 2 + 0.6, T['green'][1], OUTZ)], 0.075, 'heat')
tube('out_to_water', [(hx + 1.55, hy - 0.8, OUTZ), (hx + 1.55, T['water'][1], OUTZ), (T['water'][0] - T['water'][2] / 2 + 0.6, T['water'][1], OUTZ)], 0.075, 'heat')

# ---------------- 4 教学温室 ----------------
gx, gy, gw_t, gd_t = T['green']
GW, GL, GH, GR = 2.9, 5.4, 1.05, 1.75                       # 宽（y）、长（x）、檐高、脊高
bm = bmesh.new()
pts_ = [(0, -GW / 2, 0), (0, GW / 2, 0), (0, GW / 2, GH), (0, 0, GR), (0, -GW / 2, GH)]
face = bm.faces.new([bm.verts.new(p) for p in pts_])
res = bmesh.ops.extrude_face_region(bm, geom=[face])
for e in res['geom']:
    if isinstance(e, bmesh.types.BMVert): e.co.x += GL
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('greenhouse'); bm.to_mesh(me); bm.free()
g = link(bpy.data.objects.new('greenhouse', me), 'glass'); g.location = (gx - GL / 2 + 0.25, gy, PZ + 0.1)
gx0 = gx - GL / 2 + 0.25
box('gh_sill_f', (GL, 0.1, 0.12), (gx0 + GL / 2, gy - GW / 2, PZ + 0.1 + 0.06), 'clay', bevel=0.02)
box('gh_sill_b', (GL, 0.1, 0.12), (gx0 + GL / 2, gy + GW / 2, PZ + 0.1 + 0.06), 'clay', bevel=0.02)
for k in range(7):                                           # 拱肋
    x = gx0 + k * GL / 6
    tube(f'rib{k}', [(x, gy - GW / 2, PZ + 0.1), (x, gy - GW / 2, PZ + 0.1 + GH), (x, gy, PZ + 0.1 + GR), (x, gy + GW / 2, PZ + 0.1 + GH), (x, gy + GW / 2, PZ + 0.1)], 0.028, 'clay', joints=False)
tube('ridge', [(gx0, gy, PZ + 0.1 + GR), (gx0 + GL, gy, PZ + 0.1 + GR)], 0.035, 'clay', joints=False)
for side in (-1, 1):                                         # 屋面通风窗
    box(f'vent{side}', (1.1, 0.5, 0.03), (gx0 + 3.6, gy + side * 0.4, PZ + 0.1 + (GR + GH) / 2 + 0.2), 'mid', bevel=0.01, rot=(side * -0.55, 0, 0))
box('gh_door', (0.04, 0.8, 1.2), (gx0 + GL + 0.005, gy, PZ + 0.1 + 0.6), 'mid', bevel=0.01)
# 种植床 + 作物（共用一份网格）
plant_me = bpy.data.meshes.new('plant'); bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.13); bm.to_mesh(plant_me); bm.free()
plant_me.materials.append(M['green'])
for r_ in range(3):
    by = gy - 0.85 + r_ * 0.85
    box(f'bed{r_}', (4.4, 0.45, 0.22), (gx0 + 2.4, by, PZ + 0.1 + 0.11), 'mid', bevel=0.03)
    for c in range(12):
        o = bpy.data.objects.new(f'pl{r_}_{c}', plant_me)
        o.location = (gx0 + 0.45 + c * 0.37, by, PZ + 0.1 + 0.34)
        o.scale = (1, 1, 1.25 + 0.15 * ((c + r_) % 3))
        bpy.context.collection.objects.link(o)
tube('gh_heat_loop', [(gx0 + 0.3, gy - 1.25, PZ + 0.18), (gx0 + GL - 0.3, gy - 1.25, PZ + 0.18), (gx0 + GL - 0.3, gy + 1.25, PZ + 0.18), (gx0 + 0.3, gy + 1.25, PZ + 0.18)], 0.045, 'heat')
tube('gh_feed', [(gx - gw_t / 2 + 0.6, gy, OUTZ), (gx0 + 0.3, gy, OUTZ), (gx0 + 0.3, gy - 1.25, PZ + 0.18)], 0.06, 'heat')
cyl('rain_barrel', 0.3, 0.7, (gx + gw_t / 2 - 0.5, gy + gd_t / 2 - 0.5, PZ + 0.35), 'mid', verts=28)

# ---------------- 5 热水预热 ----------------
wx, wy, ww_t, wd_t = T['water']
for k, dx in enumerate((-0.2, 1.35)):                        # 两个预热罐
    cx, cy = wx + dx - 0.6, wy + 0.1
    cyl(f'tank{k}', 0.62, 1.7, (cx, cy, PZ + 0.85 + 0.1), 'clay', verts=48)
    sphere(f'tank{k}_cap', 0.62, (cx, cy, PZ + 1.7 + 0.1), 'clay', scale=(1, 1, 0.42))
    for z_ in (0.55, 1.2):
        cyl(f'tank{k}_band{z_}', 0.635, 0.05, (cx, cy, PZ + z_ + 0.1), 'mid', verts=48)
    for a in (0.8, 2.4, 4.0, 5.6):                           # 支腿
        cyl(f'tank{k}_leg{a:.1f}', 0.04, 0.2, (cx + 0.5 * math.cos(a), cy + 0.5 * math.sin(a), PZ + 0.1), 'dark', verts=10)
    cyl(f'tank{k}_hotout', 0.07, 0.35, (cx, cy, PZ + 2.2), 'heat', verts=20)
    cyl(f'tank{k}_cold', 0.07, 0.5, (cx + 0.62, cy, PZ + 0.35), 'water', rot=(0, math.pi / 2, 0), verts=20)
tube('cold_in', [(wx + 2.9, wy - 0.7, Z0 + 0.04), (wx + 0.3, wy - 0.7, PZ + 0.4), (wx + 0.2, wy + 0.1, PZ + 0.4)], 0.07, 'water')
tube('hot_out', [(wx - 0.8, wy + 0.1, PZ + 2.35), (wx - 0.8, wy + 0.1, PZ + 2.55), (wx + 0.75, wy + 0.1, PZ + 2.55), (wx + 0.75, wy + 0.1, PZ + 2.35)], 0.06, 'heat')
tube('hx_to_tank', [(wx - ww_t / 2 + 0.6, wy, OUTZ), (wx - 1.8, wy, OUTZ), (wx - 1.2, wy + 0.1, PZ + 0.8)], 0.065, 'heat')
box('meter', (0.5, 0.3, 0.7), (wx + 2.6, wy + 0.9, PZ + 0.35), 'clay', bevel=0.03)
box('meter_led', (0.2, 0.03, 0.05), (wx + 2.6, wy + 0.9 - 0.16, PZ + 0.55), 'elec', bevel=0)

# ---------------- 阴影接收面 + 灯光 + 相机 ----------------
bpy.ops.mesh.primitive_plane_add(size=160, location=(0, 0, 0))
catcher = bpy.context.object; catcher.name = 'catcher'
catcher.is_shadow_catcher = True

def sun(name, energy, color, rot, angle=0.12):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = energy; d.color = color; d.angle = angle
    o = bpy.data.objects.new(name, d); o.rotation_euler = [math.radians(a) for a in rot]
    bpy.context.collection.objects.link(o)
sun('key', 1.35, (1.0, 0.95, 0.88), (52, 8, 38), angle=math.radians(6))
ar = bpy.data.lights.new('fill', 'AREA'); ar.energy = 160; ar.size = 22; ar.color = (0.85, 0.92, 1.0)
o = bpy.data.objects.new('fill', ar); o.location = (22, -16, 14)
o.rotation_euler = (math.radians(60), 0, math.radians(55)); bpy.context.collection.objects.link(o)

world = bpy.data.worlds.new('w'); world.use_nodes = True
bg = world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.9, 0.92, 0.95, 1); bg.inputs[1].default_value = 0.25
scene.world = world

cam = bpy.data.cameras.new('cam'); cam.lens = 45
cam_o = bpy.data.objects.new('cam', cam); cam_o.location = (21, -27, 19)
bpy.context.collection.objects.link(cam_o)
tgt = bpy.data.objects.new('tgt', None); tgt.location = (0.8, 0.2, 1.0)
bpy.context.collection.objects.link(tgt)
con = cam_o.constraints.new('TRACK_TO'); con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
scene.camera = cam_o

# ---------------- 渲染设置 ----------------
scene.render.engine = 'CYCLES'
scene.cycles.samples = 32 if DRAFT else 160
scene.cycles.use_denoising = True
scene.cycles.transparent_max_bounces = 12
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'; prefs.get_devices()
    for d in prefs.devices: d.use = True
    scene.cycles.device = 'GPU'
except Exception as e:
    print('GPU 不可用，使用 CPU：', e)
scene.render.film_transparent = not OPAQUE
if OPAQUE:
    bg.inputs[0].default_value = (0.82, 0.84, 0.87, 1); bg.inputs[1].default_value = 1.0
scene.render.resolution_x, scene.render.resolution_y = (1200, 750) if DRAFT else (2400, 1500)
if RES:
    scene.render.resolution_x, scene.render.resolution_y = RES, RES * 5 // 8
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
scene.view_settings.exposure = -0.3
if CROP:
    scene.render.use_border = True; scene.render.use_crop_to_border = True
    scene.render.border_min_x, scene.render.border_min_y, scene.render.border_max_x, scene.render.border_max_y = CROP
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
scene.render.filepath = os.path.abspath(OUT)
bpy.ops.render.render(write_still=True)
print('已输出：', scene.render.filepath)
