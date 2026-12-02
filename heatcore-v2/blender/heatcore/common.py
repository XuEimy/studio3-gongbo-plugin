"""工博热芯 Blender 共用工具：材质、基本体、嘉定校区坐标。

约定
  * 1 Blender 单位 = 1 米；x 向东，y 向北，z 向上。
  * 本地坐标原点 = A 点位算力模块建议位置（秋谷苑东侧，见 src/simulation.js）。
  * 每个区块用 begin(name) … end() 包起来：区块拥有自己的集合和一个根空物体，
    区块内所有物体都挂在根上，移动根就能把整个区块摆到校园里的真实位置。
  * 材质是白膜 + 彩色点缀：橙=余热供水，浅橙=回水，青蓝=电，绿=作物，淡蓝=冷水/水系。
"""
import bpy, bmesh, json, math, os
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))                 # heatcore-v2/
GEOJSON = os.path.join(ROOT, 'public', 'data', 'campus.geojson')
SITE_A = (121.21385, 31.28978)                                 # 本地原点（经纬度）

# ---------------- 颜色 ----------------
def hexc(h):
    """sRGB 十六进制 → Blender 线性色（RGBA）。"""
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return (*c, 1.0)

MATS = {
    #  名称      基色            粗糙度 自发光强度 玻璃
    'clay':   (hexc('#EEECE6'), 0.85, 0.0, False),
    'mid':    (hexc('#DCD9D1'), 0.85, 0.0, False),
    'dark':   (hexc('#B9B6AE'), 0.85, 0.0, False),
    'window': (hexc('#A9B1B6'), 0.35, 0.0, False),
    'ground': (hexc('#E4E1D9'), 0.90, 0.0, False),
    'road':   (hexc('#D2CFC7'), 0.90, 0.0, False),
    'glass':  (hexc('#F2F6F4'), 0.16, 0.0, True),
    'heat':   (hexc('#E8662B'), 0.45, 1.0, False),
    'trunk':  (hexc('#D9480F'), 0.40, 1.3, False),
    'ret':    (hexc('#F1B48F'), 0.60, 0.0, False),
    'elec':   (hexc('#3E8FB0'), 0.45, 1.0, False),
    'green':  (hexc('#5E9B6B'), 0.85, 0.0, False),
    'water':  (hexc('#A8CCD9'), 0.80, 0.0, False),
    # 环境
    'path':   (hexc('#EEEEEA'), 0.90, 0.0, False),
    'curb':   (hexc('#F4F4F1'), 0.85, 0.0, False),
    'mark':   (hexc('#FFFFFF'), 0.80, 0.0, False),
    'lamp':   (hexc('#FFF3D6'), 0.50, 0.6, False),
    'manhole': (hexc('#8E9296'), 0.55, 0.0, False),
    'tree':   (hexc('#BFD8B4'), 0.90, 0.0, False),
    'trunk':  (hexc('#CFC6BB'), 0.90, 0.0, False),
    'pitch':  (hexc('#CFE5C6'), 0.90, 0.0, False),
    'court':  (hexc('#C9DCE6'), 0.85, 0.0, False),
    'track':  (hexc('#E7B8A4'), 0.90, 0.0, False),
}

def _setin(node, value, *names):
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return

def mat(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    color, rough, emit, glass = MATS[name]
    m = bpy.data.materials.new(name)
    m.diffuse_color = color                      # Workbench 预览用
    m.roughness = rough
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    _setin(b, color, 'Base Color')
    _setin(b, rough, 'Roughness')
    _setin(b, 0.2, 'Specular IOR Level', 'Specular')
    if emit:
        _setin(b, color, 'Emission Color', 'Emission')
        _setin(b, emit, 'Emission Strength')
    if glass:
        _setin(b, 0.92, 'Transmission Weight', 'Transmission')
        _setin(b, 1.08, 'IOR')
        m.diffuse_color = (*color[:3], 0.35)
    return m

# ---------------- 区块上下文 ----------------
_ctx = {'col': None, 'root': None, 'prefix': ''}

def begin(name, tag=None):
    """开始一个区块：新建集合 block_<name>[_<tag>] 和根空物体；tag 用于同一区块摆多份。"""
    if tag:
        name = f'{name}_{tag}'
    col = bpy.data.collections.new('block_' + name)
    bpy.context.scene.collection.children.link(col)
    root = bpy.data.objects.new(name + '.root', None)
    root.empty_display_type = 'PLAIN_AXES'
    col.objects.link(root)
    _ctx.update(col=col, root=root, prefix=name + '.')
    return root

def end():
    root = _ctx['root']
    _ctx.update(col=None, root=None, prefix='')
    return root

def _add(o, material=None):
    col = _ctx['col'] or bpy.context.scene.collection
    col.objects.link(o)
    if _ctx['root'] is not None:
        o.parent = _ctx['root']
    if material and hasattr(o.data, 'materials'):
        o.data.materials.append(mat(material))
    return o

def _n(name):
    return _ctx['prefix'] + name

# ---------------- 基本体 ----------------
def box(name, size, loc, material='clay', bevel=0.02, rot=(0, 0, 0)):
    """真实尺寸的盒子（尺寸写进网格，倒角不受缩放影响）。loc 为中心点。"""
    me = bpy.data.meshes.new(_n(name))
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bm.to_mesh(me); bm.free()
    o = _add(bpy.data.objects.new(_n(name), me), material)
    o.location = loc
    o.rotation_euler = rot
    if bevel and min(size) > bevel * 2.5:
        md = o.modifiers.new('bevel', 'BEVEL'); md.width = bevel; md.segments = 2
    return o

def cyl(name, r, h, loc, material='clay', rot=(0, 0, 0), verts=32, r2=None):
    me = bpy.data.meshes.new(_n(name))
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r,
                          radius2=r if r2 is None else r2, depth=h)
    bm.to_mesh(me); bm.free()
    o = _add(bpy.data.objects.new(_n(name), me), material)
    o.location = loc
    o.rotation_euler = rot
    for p in o.data.polygons:
        p.use_smooth = True
    return o

def sphere(name, r, loc, material='clay', scale=(1, 1, 1), seg=24):
    me = bpy.data.meshes.new(_n(name))
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(8, seg // 2), radius=r)
    bm.to_mesh(me); bm.free()
    o = _add(bpy.data.objects.new(_n(name), me), material)
    o.location = loc
    o.scale = scale
    for p in o.data.polygons:
        p.use_smooth = True
    return o

def tube(name, pts, r, material='heat', joints=True, cyclic=False, res=4):
    """折线管路（曲线 + 倒角），拐点补球形弯头。"""
    cu = bpy.data.curves.new(_n(name), 'CURVE')
    cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = res
    cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
    sp.use_cyclic_u = cyclic
    o = _add(bpy.data.objects.new(_n(name), cu), material)
    if joints:
        for i, p in enumerate(pts):
            if 0 < i < len(pts) - 1 or (cyclic and i == 0):
                sphere(f'{name}.j{i}', r * 1.03, p, material, seg=12)
    return o

def ring(name, r, loc, material='clay', tube_r=0.02, rot=(0, 0, 0), n=24):
    cu = bpy.data.curves.new(_n(name), 'CURVE')
    cu.dimensions = '3D'; cu.bevel_depth = tube_r; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); sp.points.add(n - 1)
    for i in range(n):
        a = 2 * math.pi * i / n
        sp.points[i].co = (r * math.cos(a), r * math.sin(a), 0, 1)
    sp.use_cyclic_u = True
    o = _add(bpy.data.objects.new(_n(name), cu), material)
    o.location = loc
    o.rotation_euler = rot
    return o

def instance(name, mesh_obj, loc, scale=(1, 1, 1), rot=(0, 0, 0)):
    """共用网格的轻量副本（植物、座椅等重复件）。"""
    o = bpy.data.objects.new(_n(name), mesh_obj.data)
    _add(o)
    o.location = loc; o.scale = scale; o.rotation_euler = rot
    return o

def signed_area(pts):
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
               for i in range(len(pts))) / 2

def ccw(pts):
    return pts if signed_area(pts) > 0 else pts[::-1]

def prism(name, pts, z0, h, material='clay'):
    """把平面多边形（逆时针）拉伸成实体。"""
    pts = ccw(list(pts))
    me = bpy.data.meshes.new(_n(name))
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new((x, y, z0)) for x, y in pts])
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    for v in ext['geom']:
        if isinstance(v, bmesh.types.BMVert):
            v.co.z += h
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    return _add(bpy.data.objects.new(_n(name), me), material)

def edges(pts):
    """逆时针多边形的每条边：起点、终点、长度、方位角、外法线。"""
    out = []
    for i in range(len(pts)):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % len(pts)]
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy)
        if L < 1e-6:
            continue
        ux, uy = dx / L, dy / L
        out.append(dict(a=(x1, y1), b=(x2, y2), L=L, ang=math.atan2(dy, dx),
                        u=(ux, uy), n=(uy, -ux), mid=((x1 + x2) / 2, (y1 + y2) / 2)))
    return out

def along(e, t, off=0.0):
    """沿边 e 的第 t 米处、向外偏 off 米的位置。"""
    return (e['a'][0] + e['u'][0] * t + e['n'][0] * off,
            e['a'][1] + e['u'][1] * t + e['n'][1] * off)

# ---------------- 嘉定校区坐标 ----------------
_campus = {}

def campus():
    if 'd' not in _campus:
        with open(GEOJSON, encoding='utf-8') as f:
            _campus['d'] = json.load(f)
    return _campus['d']

def local(lon, lat):
    """经纬度 → 以 A 点位为原点的本地米制坐标（小范围等距近似）。"""
    x = (lon - SITE_A[0]) * 111320 * math.cos(math.radians(SITE_A[1]))
    y = (lat - SITE_A[1]) * 110574
    return x, y

def feature(osm_id):
    for f in campus()['features']:
        if f['properties'].get('osm_id') == osm_id:
            return f
    raise KeyError(osm_id)

def footprint(osm_id):
    """OSM 建筑轮廓 → 本地坐标多边形（去掉闭合重复点，逆时针）。"""
    ring_ = feature(osm_id)['geometry']['coordinates'][0]
    pts = [local(lon, lat) for lon, lat in ring_]
    if pts and math.dist(pts[0], pts[-1]) < 1e-6:
        pts = pts[:-1]
    return ccw(pts)

def centroid(pts):
    a = signed_area(pts)
    cx = sum((pts[i][0] + pts[(i + 1) % len(pts)][0]) *
             (pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1])
             for i in range(len(pts))) / (6 * a)
    cy = sum((pts[i][1] + pts[(i + 1) % len(pts)][1]) *
             (pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1])
             for i in range(len(pts))) / (6 * a)
    return cx, cy

# ---------------- 场景工具 ----------------
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def world_bbox(objs):
    lo = Vector((1e9, 1e9, 1e9)); hi = Vector((-1e9, -1e9, -1e9))
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if o.type not in {'MESH', 'CURVE'}:
            continue
        ev = o.evaluated_get(dg)
        for c in ev.bound_box:
            w = ev.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    return lo, hi

def preview(path, objs=None, res=(1200, 900), direction=(1.0, -1.25, 0.95), pad=1.18):
    """Workbench 白模预览：用于检查建模，不是正式渲染。"""
    scene = bpy.context.scene
    objs = objs or list(scene.objects)
    lo, hi = world_bbox(objs)
    center = (lo + hi) / 2
    size = max((hi - lo).x, (hi - lo).y, (hi - lo).z)
    d = Vector(direction).normalized()
    cam = bpy.data.cameras.new('preview_cam'); cam.type = 'ORTHO'
    # 正交尺寸按包围盒在视平面上的投影估算
    corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    if abs(d.z) > 0.999:                                   # 正俯视：东向右、北向上
        right, up = Vector((1, 0, 0)), Vector((0, 1, 0))
    else:
        right = d.cross(Vector((0, 0, 1))).normalized(); up = right.cross(d).normalized()
    w = max(abs((c - center).dot(right)) for c in corners) * 2
    h = max(abs((c - center).dot(up)) for c in corners) * 2
    cam.ortho_scale = max(w, h * res[0] / res[1]) * pad
    cam.clip_end = size * 20
    co = bpy.data.objects.new('preview_cam', cam)
    scene.collection.objects.link(co)
    co.location = center + d * size * 4
    # 正俯视时直接朝下、北向朝上；其余按观察方向对准
    co.rotation_euler = (0, 0, 0) if abs(d.z) > 0.999 else (-d).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = co
    scene.render.engine = 'BLENDER_WORKBENCH'
    sh = scene.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
    sh.show_cavity = True; sh.cavity_type = 'BOTH'
    sh.show_shadows = True; sh.show_object_outline = False
    scene.display.shadow_shift = 0.1
    if scene.world is None:
        scene.world = bpy.data.worlds.new('w')
    scene.world.color = hexc('#F4F1EA')[:3]
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = path
    scene.view_settings.view_transform = 'Standard'
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(co)
