"""各站全景 + 温室特写（每个站点面板用自己的配图）。

原：配套设施与楼栋端特写（与站场渲染同一套真实感灯光：地面 + 太阳 + 渐变天光 + AgX）。

用法（heatcore-v2/ 下，先跑过 build_blocks.py --site）：
  blender -b -P blender/closeups_stations.py -- [--only a2,emc] [--res 960] [--samples 32]
输出：blender/models/closeups/<镜头>.png（网页面板配图）
"""
import os, sys, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from heatcore import common, render

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
RES, SAMPLES = int(arg('--res', 960)), int(arg('--samples', 32))
ONLY = [s for s in (arg('--only') or '').split(',') if s]
OUT = os.path.join(common.ROOT, 'blender', 'models', 'closeups')

render.open_site()
lay = render.layout()
scene = bpy.context.scene
for o in list(scene.objects):                                     # 去掉旧的阴影接收面 / 灯 / 相机
    if o.type in {'LIGHT', 'CAMERA'} or o.name == 'shadow_catcher':
        bpy.data.objects.remove(o)
for name in ('heat', 'ret', 'trunk', 'elec'):                     # 埋地示踪带在渲染里不要发光太强
    m = bpy.data.materials.get(name)
    if m and m.use_nodes:
        common._setin(m.node_tree.nodes['Principled BSDF'], 0.15, 'Emission Strength')
for name, col in (('tree', '#F4F4F2'), ('clay', '#F7F6F3'), ('mid', '#EFEEEA'), ('dark', '#DEDDD8'), ('window', '#C9D1D8')):
    m = bpy.data.materials.get(name)
    if m and m.use_nodes:
        m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = common.hexc(col)
bpy.ops.mesh.primitive_plane_add(size=6000, location=(0, 0, -0.01))
gm = bpy.data.materials.new('ground_real'); gm.use_nodes = True
b = gm.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = common.hexc('#D3D5D8'); b.inputs['Roughness'].default_value = 0.95
bpy.context.object.data.materials.append(gm)
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 4.2; sun.angle = math.radians(1.5); sun.color = (1.0, 0.96, 0.9)
so = bpy.data.objects.new('sun', sun); so.rotation_euler = (math.radians(42), 0, math.radians(38)); scene.collection.objects.link(so)
world = bpy.data.worlds.new('sky'); scene.world = world; world.use_nodes = True
nt = world.node_tree; bg = nt.nodes['Background']
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeValToRGB')
nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[0].color = (0.78, 0.8, 0.82, 1)
ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (0.62, 0.74, 0.92, 1)
nt.links.new(ramp.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.1
scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.use_denoising = True; scene.cycles.max_bounces = 5
scene.render.film_transparent = False
scene.render.image_settings.color_mode = 'RGB'
scene.view_settings.view_transform = 'AgX'
try:
    scene.view_settings.look = 'AgX - Medium High Contrast'
except TypeError:
    pass
scene.view_settings.exposure = -0.45


from mathutils import Vector
EQUIP = ('power', 'datacenter', 'exchanger', 'buffer_tank', 'heatpump', 'cooler', 'bess', 'pv', 'greenhouse')
def objs_of(station, kinds=EQUIP):
    out = []
    for col in bpy.data.collections:
        if not col.name.startswith('block_'):
            continue
        raw = col.name[6:]
        kind = 'buffer_tank' if raw.startswith('buffer_tank') else raw.split('_')[0]
        tag = raw[len(kind) + 1:] if raw != kind else ''
        st = tag[0] if tag and tag[0] in 'ABCDE' else 'A'
        if kind in kinds and st == station:
            out += [o for o in col.objects if o.type == 'MESH']
    return out
def bbox(objs):
    lo = Vector((1e9,) * 3); hi = -lo
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    return lo, hi
SHOTS = {   # 名称: (站, 设备类, 观察方向, 距离倍数)
    'st_A': ('A', EQUIP, (0.75, 0.85, 0.8), 0.95),
    'st_B': ('B', EQUIP, (-0.35, -1.0, 0.72), 1.05),
    'st_C': ('C', EQUIP, (0.6, -1.0, 0.72), 1.05),
    'st_D': ('D', EQUIP, (1.0, -0.7, 0.6), 2.4),
    'greenhouse': ('A', ('greenhouse',), (0.8, -1.0, 0.55), 2.2),
}
for name, (sid, kinds, v, k) in SHOTS.items():
    if ONLY and name not in ONLY:
        continue
    objs = objs_of(sid, kinds)
    if not objs:
        print('[skip]', name); continue
    lo, hi = bbox(objs); c = (lo + hi) / 2; size = max(hi.x - lo.x, hi.y - lo.y)
    print(f'[shot] {name} center={tuple(round(x,1) for x in c)} size={size:.1f} n={len(objs)}', flush=True)
    render.camera((c.x, c.y, 1.5), v, max(18, size * k), 35, name='cam_' + name)
    render.render(os.path.join(OUT, name + '.png'), res=RES, samples=SAMPLES)
