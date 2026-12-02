"""能源站真实感模型：单独建一座站（工博A），出白模预览或 Cycles 渲染，用于确认建模深度。

用法（heatcore-v2/ 下）：
  blender -b -P blender/station_real.py -- [--preview] [--shots overview,dc,heat,cool] [--res 1280] [--samples 64]
输出：blender/models/station_real.blend、blender/models/station_real/<镜头>.png
"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from heatcore import common, station_real, render

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default

OUT = os.path.join(common.ROOT, 'blender', 'models', 'station_real')
os.makedirs(OUT, exist_ok=True)
RES, SAMPLES = int(arg('--res', 1280)), int(arg('--samples', 64))
SHOTS = [s for s in (arg('--shots') or 'overview,dc,heat,cool').split(',') if s]

common.reset()
station_real.yard('A')
scene = bpy.context.scene
n_obj = len(scene.objects)
dg = bpy.context.evaluated_depsgraph_get()
tris = sum(len(o.evaluated_get(dg).data.polygons) for o in scene.objects if o.type == 'MESH')
print(f'[station] objects {n_obj}, polygons {tris}', flush=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(common.ROOT, 'blender', 'models', 'station_real.blend'), compress=True)

CAMS = {   # 名称: (取景中心, 观察方向, 距离, 焦距) —— 工博A 新布置（夸张 1.25 倍）
    'overview': ((24.0, -8.0, 0.0), (-0.45, -1.0, 1.05), 120, 35),
    'dc': ((9.0, -27.0, 2.0), (1.0, -0.7, 0.55), 34, 35),
    'heat': ((9.0, 16.0, 2.5), (0.75, -1.0, 0.7), 34, 35),
    'cool': ((40.0, -31.0, 2.0), (-0.35, -1.0, 0.6), 36, 35),
}

if '--preview' in argv:
    for name in SHOTS:
        c, v, d, lens = CAMS[name]
        render.camera(c, v, d, lens, name='cam_' + name)
        scene.render.engine = 'BLENDER_WORKBENCH'
        sh = scene.display.shading
        sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = True
        scene.render.resolution_x, scene.render.resolution_y = 1200, 750
        scene.render.filepath = os.path.join(OUT, f'preview_{name}.png')
        bpy.ops.render.render(write_still=True)
        print('preview ->', scene.render.filepath, flush=True)
    sys.exit(0)

# —— Cycles：地面 + 太阳 + 天光 ——
bpy.ops.mesh.primitive_plane_add(size=600, location=(15, -15, 0))
gnd = bpy.context.object; gnd.name = 'ground'
gm = bpy.data.materials.new('ground_real'); gm.use_nodes = True
b = gm.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = common.hexc('#C9CBCE'); b.inputs['Roughness'].default_value = 0.95
gnd.data.materials.append(gm)
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 4.2; sun.angle = math.radians(1.5); sun.color = (1.0, 0.96, 0.9)
so = bpy.data.objects.new('sun', sun); so.rotation_euler = (math.radians(42), 0, math.radians(38)); scene.collection.objects.link(so)
world = bpy.data.worlds.new('sky'); scene.world = world; world.use_nodes = True
nt = world.node_tree; bg = nt.nodes['Background']
grad = nt.nodes.new('ShaderNodeTexGradient'); tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
ramp = nt.nodes.new('ShaderNodeValToRGB')
nt.links.new(tc.outputs['Generated'], sep.inputs[0])
nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[0].color = (0.78, 0.8, 0.82, 1)
ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (0.62, 0.74, 0.92, 1)
nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
bg.inputs['Strength'].default_value = 1.1
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 5
scene.render.film_transparent = False
scene.view_settings.view_transform = 'AgX'
try:
    scene.view_settings.look = 'AgX - Medium High Contrast'
except TypeError:
    pass
scene.view_settings.exposure = -0.45
for name in SHOTS:
    c, v, d, lens = CAMS[name]
    render.camera(c, v, d, lens, name='cam_' + name)
    render.render(os.path.join(OUT, name + '.png'), res=RES, samples=SAMPLES)
