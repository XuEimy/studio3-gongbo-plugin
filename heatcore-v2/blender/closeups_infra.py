"""配套设施与楼栋端特写（与站场渲染同一套真实感灯光：地面 + 太阳 + 渐变天光 + AgX）。

用法（heatcore-v2/ 下，先跑过 build_blocks.py --site）：
  blender -b -P blender/closeups_infra.py -- [--only a2,emc] [--res 960] [--samples 32]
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

inf = lay['infra']
a2 = inf['a2']; P1 = inf['pumps'][0]; bt = inf['btes']
st = {s['id']: s for s in lay['stations']}
d11 = next(u for u in lay['users'] if '11号' in u['name'])
c2 = next(u for u in lay['users'] if '二食堂' in u['name'])
d1 = next(u for u in lay['users'] if u['name'] == '友园1号楼')
d20 = next(u for u in lay['users'] if u['name'] == '友园20号楼')
def away(u):                                                       # 从楼心指向换热小室的方向（相机在楼外侧，斜着往回看）
    dx, dy = u['x'] - u['cx'], u['y'] - u['cy']; L = math.hypot(dx, dy) or 1
    return (dx / L + 0.35 * dy / L, dy / L - 0.35 * dx / L, 0.75)
SHOTS = {   # 名称: (取景中心, 观察方向, 距离, 焦距)
    'a2': ((15.0, -70.0, 2.0), (-0.6, -1.0, 0.75), 44, 35),             # 开闭所 + 储能 + 定压补水
    'emc': ((a2['emc'][0], a2['emc'][1], 3.5), (1.0, -0.6, 0.45), 30, 35),  # 能源管理中心
    'btes': ((-214.0, -20.0, 0.0), (0.25, -1.0, 1.05), 88, 35),            # 草坪下钻孔群示踪 + 跑道外储热机房
    'pump': ((P1['x'], P1['y'], 1.5), (0.8, -1.0, 1.0), 38, 35),            # 中继泵站
    'access': ((st['E']['x'], st['E']['y'], 1.5), (1.0, -0.9, 0.6), 30, 35),   # 工博E 接入站
    'sub_dorm': ((d11['x'], d11['y'], 1.5), (*away(d11)[:2], 2.2), 26, 35),   # 楼栋换热小室（从楼外侧高处往下看）
    'canteen': ((c2['x'], c2['y'], 2.0), away(c2), 22, 35),
    'sub_d1': ((d1['x'], d1['y'], 1.5), away(d1), 22, 35),
    'sub_d20': ((d20['x'], d20['y'], 1.5), away(d20), 22, 35),
}
for name, (c, v, d, lens) in SHOTS.items():
    if ONLY and name not in ONLY:
        continue
    render.camera(c, v, d, lens, name='cam_' + name)
    render.render(os.path.join(OUT, name + '.png'), res=RES, samples=SAMPLES)
