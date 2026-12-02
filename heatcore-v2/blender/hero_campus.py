"""首页 hero（校园规模）：打开总装模型，以能源站为中心取景并用 Cycles 渲染。

白膜 + 彩色点缀；不做地面——阴影接收面（shadow catcher）上的阴影代表地面，输出透明 PNG。
被余热管网服务的宿舍 / 食堂，地面加一圈发光橙色轮廓，表示“串联到了这栋楼”。

用法（heatcore-v2/ 下，先跑过 build_blocks.py --site）：
  blender -b -P blender/hero_campus.py -- [--draft] [--res 1200] [--samples 64] [--out public/assets/hero-campus.png]
"""
import os, sys, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from heatcore import common

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
DRAFT = '--draft' in argv
OUT = os.path.abspath(arg('--out', os.path.join(common.ROOT, 'public', 'assets', 'hero-campus.png')))
RES = int(arg('--res', 0) or (1200 if DRAFT else 2400))
SAMPLES = int(arg('--samples', 0) or (24 if DRAFT else 96))
CENTER = Vector(tuple(float(v) for v in arg('--center', '-6,4,4').split(',')))   # 取景中心（能源站略偏西北）
VIEW = Vector(tuple(float(v) for v in arg('--view', '0.85,-1.0,0.55').split(','))).normalized()
DIST, LENS = float(arg('--dist', 240)), float(arg('--lens', 40))

bpy.ops.wm.open_mainfile(filepath=os.path.join(common.ROOT, 'blender', 'models', 'principle_site.blend'))
scene = bpy.context.scene

# —— 被服务建筑的地面光环（来自总装导出的布局） ——
lay = json.load(open(os.path.join(common.ROOT, 'public', 'assets', 'principle', 'site-layout.json'), encoding='utf-8'))
col = bpy.data.collections.new('hero_halos'); scene.collection.children.link(col)
halo = common.mat('heat')
for u in lay['users']:
    pts = u['poly']
    cu = bpy.data.curves.new('halo.' + u['name'], 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = 0.35; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
    for i, (x, y) in enumerate(pts):                       # 向外扩 1.2 m，避免贴墙
        dx, dy = x - cx, y - cy; L = math.hypot(dx, dy) or 1
        sp.points[i].co = (x + dx / L * 1.2, y + dy / L * 1.2, 0.1, 1)
    sp.use_cyclic_u = True
    cu.materials.append(halo)
    col.objects.link(bpy.data.objects.new('halo.' + u['name'], cu))

# —— 纯白膜版（--clay）：所有彩色点缀换成白膜、去掉光环，用于首页“擦除”交互的上层 ——
if '--clay' in argv:
    clay = common.mat('clay')
    for o in list(scene.objects):
        if o.name.startswith('halo.'):
            bpy.data.objects.remove(o)
            continue
        if hasattr(o.data, 'materials'):
            for i, m in enumerate(o.data.materials):
                if m and m.name in ('heat', 'ret', 'elec', 'green', 'water', 'window'):
                    o.data.materials[i] = clay if m.name != 'window' else common.mat('mid')

# —— 阴影接收面（代表地面，渲染为透明） ——
bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, 0))
catcher = bpy.context.object; catcher.name = 'shadow_catcher'; catcher.is_shadow_catcher = True

# —— 灯光：左上暖主光 + 右侧冷补光 + 浅环境 ——
for o in [o for o in scene.objects if o.type in {'LIGHT', 'CAMERA'}]:
    bpy.data.objects.remove(o)
sun = bpy.data.lights.new('key', 'SUN'); sun.energy = 1.15; sun.color = (1.0, 0.95, 0.88); sun.angle = math.radians(4)
so = bpy.data.objects.new('key', sun); so.rotation_euler = (math.radians(48), math.radians(6), math.radians(32)); scene.collection.objects.link(so)
fill = bpy.data.lights.new('fill', 'SUN'); fill.energy = 0.25; fill.color = (0.85, 0.92, 1.0); fill.angle = math.radians(20)
fo = bpy.data.objects.new('fill', fill); fo.rotation_euler = (math.radians(60), 0, math.radians(-120)); scene.collection.objects.link(fo)
world = scene.world or bpy.data.worlds.new('w'); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.9, 0.92, 0.95, 1); bg.inputs[1].default_value = 0.55

# —— 相机 ——
cam = bpy.data.cameras.new('hero_cam'); cam.lens = LENS; cam.clip_end = 5000
co = bpy.data.objects.new('hero_cam', cam); scene.collection.objects.link(co)
co.location = CENTER + VIEW * DIST
co.rotation_euler = (-VIEW).to_track_quat('-Z', 'Y').to_euler()
scene.camera = co

# —— 编号点：把关键设备投影到画面上（百分比坐标，原点左上），供首页 hotspots 使用 ——
from bpy_extras.object_utils import world_to_camera_view
scene.render.resolution_x, scene.render.resolution_y = RES, RES * 5 // 8
def anchor(name, z=None):
    o = bpy.data.objects.get(name)
    if not o:
        return None
    lo, hi = common.world_bbox([c for c in o.children_recursive if c.type in {'MESH', 'CURVE'}] or [o])
    return Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, hi.z if z is None else z))
dorm = next((u for u in lay['users'] if '11号' in u['name']), lay['users'][0])
canteen = next(u for u in lay['users'] if u['kind'] == 'canteen' and '二食堂' in u['name'])
points = {
    '01': anchor('power_a.root'), '02': anchor('datacenter.root'), '03': anchor('buffer_tank.root'),
    '04': Vector((dorm['cx'], dorm['cy'], 24.0)), '05': Vector((canteen['cx'], canteen['cy'], 16.0)),
    '06': anchor('greenhouse.root'), '07': anchor('cooler_b.root'),
}
spots = {}
for k, p in points.items():
    if p is None:
        continue
    v = world_to_camera_view(scene, co, p)
    if 0 <= v.x <= 1 and 0 <= v.y <= 1 and v.z > 0:
        spots[k] = dict(x=round(v.x * 100, 1), y=round((1 - v.y) * 100, 1))
json.dump(spots, open(os.path.splitext(OUT)[0] + '.json', 'w'), indent=1)
print('spots', spots)

# —— 渲染 ——
scene.render.engine = 'CYCLES'
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.transparent_max_bounces = 12
scene.cycles.max_bounces = 6
scene.render.film_transparent = True
scene.render.resolution_x, scene.render.resolution_y = RES, RES * 5 // 8
scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'; scene.view_settings.exposure = -0.35
os.makedirs(os.path.dirname(OUT), exist_ok=True)
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print('hero ->', OUT)
