"""Cycles 渲染共用设置：白膜 + 彩色点缀，阴影接收面代表地面，被服务楼地面橙色光环。

hero_campus.py（首页主视觉）与 closeups.py（细节特写）共用，保证风格一致。
"""
import os, math, json
import bpy
from mathutils import Vector
from . import common


def open_site():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(common.ROOT, 'blender', 'models', 'principle_site.blend'))
    return bpy.context.scene


def layout():
    with open(os.path.join(common.ROOT, 'public', 'assets', 'principle', 'site-layout.json'), encoding='utf-8') as f:
        return json.load(f)


def halos(lay, radius=0.35, grow=1.2):
    """被余热管网服务的楼：地面一圈发光橙色轮廓（向外扩 grow 米，避免贴墙）。"""
    scene = bpy.context.scene
    col = bpy.data.collections.new('halos'); scene.collection.children.link(col)
    for u in lay['users']:
        pts = u['poly']
        cu = bpy.data.curves.new('halo.' + u['name'], 'CURVE'); cu.dimensions = '3D'
        cu.bevel_depth = radius; cu.bevel_resolution = 2
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
        for i, (x, y) in enumerate(pts):
            dx, dy = x - cx, y - cy; L = math.hypot(dx, dy) or 1
            sp.points[i].co = (x + dx / L * grow, y + dy / L * grow, 0.1, 1)
        sp.use_cyclic_u = True
        cu.materials.append(common.mat('heat'))
        col.objects.link(bpy.data.objects.new('halo.' + u['name'], cu))


def stage(exposure=-0.35):
    """阴影接收面 + 灯光 + 环境 + 色彩管理。"""
    scene = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, 0))
    c = bpy.context.object; c.name = 'shadow_catcher'; c.is_shadow_catcher = True
    for o in [o for o in scene.objects if o.type in {'LIGHT', 'CAMERA'}]:
        bpy.data.objects.remove(o)
    sun = bpy.data.lights.new('key', 'SUN'); sun.energy = 1.15; sun.color = (1.0, 0.95, 0.88); sun.angle = math.radians(4)
    so = bpy.data.objects.new('key', sun); so.rotation_euler = (math.radians(48), math.radians(6), math.radians(32))
    scene.collection.objects.link(so)
    fill = bpy.data.lights.new('fill', 'SUN'); fill.energy = 0.25; fill.color = (0.85, 0.92, 1.0); fill.angle = math.radians(20)
    fo = bpy.data.objects.new('fill', fill); fo.rotation_euler = (math.radians(60), 0, math.radians(-120))
    scene.collection.objects.link(fo)
    world = scene.world or bpy.data.worlds.new('w'); scene.world = world; world.use_nodes = True
    bg = world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.9, 0.92, 0.95, 1); bg.inputs[1].default_value = 0.55
    scene.render.engine = 'CYCLES'
    scene.cycles.use_denoising = True
    scene.cycles.transparent_max_bounces = 12
    scene.cycles.max_bounces = 6
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
    scene.view_settings.view_transform = 'Standard'; scene.view_settings.exposure = exposure


def camera(center, view, dist, lens, name='cam'):
    scene = bpy.context.scene
    view = Vector(view).normalized()
    cam = bpy.data.cameras.new(name); cam.lens = lens; cam.clip_start = 0.05; cam.clip_end = 5000
    co = bpy.data.objects.new(name, cam); scene.collection.objects.link(co)
    co.location = Vector(center) + view * dist
    co.rotation_euler = (-view).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = co
    return co


def render(path, res=1200, aspect=(8, 5), samples=48):
    scene = bpy.context.scene
    scene.cycles.samples = samples
    scene.render.resolution_x, scene.render.resolution_y = res, res * aspect[1] // aspect[0]
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    scene.render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)
    print('render ->', scene.render.filepath, flush=True)


# ---------------- 精细白膜外观（渲染时统一调整，不改模型文件） ----------------
LOOKS = {
    # 材质名: sRGB 颜色
    'A': dict(clay='#F8F8F6', mid='#EDEDEA', dark='#D6D6D2', window='#C9D2DA', road='#E4E4E0', ground='#F0F0EE',
              view='Standard', exposure=0.15, sun=2.2, fill=0.45, world=0.9),
    'B': dict(clay='#FBFBF9', mid='#EFEFEC', dark='#D9D9D5', window='#CCD5DD', road='#E6E6E2', ground='#F2F2F0',
              view='AgX', exposure=0.55, sun=2.6, fill=0.5, world=1.0),
}


def look(name='A', bevel=0.05):
    """把白膜材质调成接近纯白，并给所有不透明材质加倒角着色器，边缘出现细腻高光。"""
    cfg = LOOKS[name]
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        nt = m.node_tree
        b = nt.nodes.get('Principled BSDF')
        if b is None:
            continue
        if m.name in cfg:
            col = common.hexc(cfg[m.name])
            b.inputs['Base Color'].default_value = col
            m.diffuse_color = col
            b.inputs['Roughness'].default_value = 0.7
        if m.name != 'glass' and not any(n.type == 'BEVEL' for n in nt.nodes):
            bv = nt.nodes.new('ShaderNodeBevel'); bv.inputs['Radius'].default_value = bevel; bv.samples = 6
            nt.links.new(bv.outputs['Normal'], b.inputs['Normal'])
    scene = bpy.context.scene
    scene.view_settings.view_transform = cfg['view']
    scene.view_settings.exposure = cfg['exposure']
    if cfg['view'] == 'AgX':
        try:
            scene.view_settings.look = 'AgX - Medium High Contrast'
        except TypeError:
            pass
    for o in scene.objects:
        if o.type == 'LIGHT' and o.name == 'key':
            o.data.energy = cfg['sun']; o.data.angle = math.radians(9)       # 更柔和的阴影边缘
        elif o.type == 'LIGHT' and o.name == 'fill':
            o.data.energy = cfg['fill']
    bg = scene.world.node_tree.nodes['Background']
    bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = cfg['world']
    scene.cycles.max_bounces = 4
