"""把总装模型导出给网页实时 3D 用：public/models/campus.glb + public/models/instances.json

* 合并：每个能源站按设备类型合并成一个对象（可点击）；接入余热管网的楼各自保留（可点击、可高亮）；
  其余建筑合并成一块；管线按 供水 / 回水 / 生活热水 / 电缆 / 支墩 分组；道路与场地各一块。
* 树和路灯不进 glb，只把位置写进 instances.json，网页用 InstancedMesh 画。
* 每个对象写 extras：hc_kind / hc_step / hc_station / hc_name / hc_id，网页点击时读取。
* Draco 压缩；坐标按 glTF 约定转成 Y 轴向上。

用法（heatcore-v2/ 下，先跑过 build_blocks.py --site）：
  blender -b -P blender/export_web.py
"""
import os, sys, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Matrix
from heatcore import common

ROOT = common.ROOT
OUT_DIR = os.path.join(ROOT, 'public', 'models')
os.makedirs(OUT_DIR, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'blender', 'models', 'principle_site.blend'))
lay = json.load(open(os.path.join(ROOT, 'public', 'assets', 'principle', 'site-layout.json'), encoding='utf-8'))
dg = bpy.context.evaluated_depsgraph_get()
scene = bpy.context.scene

STEP = {'power': '01', 'datacenter': '02', 'exchanger': '03', 'buffer_tank': '03', 'heatpump': '03',
        'greenhouse': '06', 'cooler': '07', 'substation': '04', 'canteen': '05',
        'btes': '08', 'bess': '09', 'switchgear': '09', 'pv': '09', 'pumpstation': '10', 'makeup': '10', 'emc': '11'}


def merge(objs, name, props):
    """把若干对象（含曲线、修改器）按世界坐标合并成一个网格对象，材质按名字合并。"""
    bm = bmesh.new()
    mats, slot = [], {}
    for o in objs:
        if o.type not in {'MESH', 'CURVE'}:
            continue
        ev = o.evaluated_get(dg)
        try:
            me = ev.to_mesh()
        except RuntimeError:
            continue
        if me is None or not len(me.polygons):
            ev.to_mesh_clear(); continue
        remap = []
        for m in me.materials:
            key = m.name if m else 'clay'
            if key not in slot:
                slot[key] = len(mats); mats.append(bpy.data.materials.get(key) or common.mat('clay'))
            remap.append(slot[key])
        tmp = bmesh.new(); tmp.from_mesh(me)
        bmesh.ops.transform(tmp, matrix=o.matrix_world, verts=tmp.verts)
        for f in tmp.faces:
            f.material_index = remap[f.material_index] if remap else 0
        me2 = bpy.data.meshes.new('tmp'); tmp.to_mesh(me2); tmp.free()
        bm.from_mesh(me2); bpy.data.meshes.remove(me2)
        ev.to_mesh_clear()
    out = bpy.data.meshes.new(name); bm.to_mesh(out); bm.free()
    for m in mats:
        out.materials.append(m)
    ob = bpy.data.objects.new(name, out)
    for k, v in props.items():
        ob[k] = v
    return ob


export = bpy.data.collections.new('web_export'); scene.collection.children.link(export)
groups = {}

def add(key, o):
    groups.setdefault(key, []).append(o)

# —— 区块集合：block_<区块>[_<标签>] ——
users_by_name = {u['name']: u for u in lay['users']}
plant_station = {p['id']: p['station'] for p in lay['plant']}
for col in bpy.data.collections:
    if not col.name.startswith('block_'):
        continue
    raw = col.name[len('block_'):]
    objs = [o for o in col.objects if o.type in {'MESH', 'CURVE'}]
    if raw == 'site':
        for o in objs:                                     # 管线按材质分组，支墩单独
            m = (o.data.materials[0].name if hasattr(o.data, 'materials') and o.data.materials and o.data.materials[0] else 'clay')
            key = 'supports' if o.name.endswith('supports') else {'heat': 'pipes_supply', 'ret': 'pipes_return', 'water': 'pipes_water', 'elec': 'pipes_elec'}.get(m, 'pipes_misc')
            add(('pipes', key), o)
        continue
    if raw.startswith('substation'):
        add(('substation', 'all'), *[]) if False else [add(('substation', 'all'), o) for o in objs]
        continue
    kind = raw.split('_')[0] if not raw.startswith('buffer_tank') else 'buffer_tank'
    tag = raw[len(kind) + 1:] if raw != kind else ''
    # 站号写在标签首字母里（A 站的标签是 a / b 或无；B/C/D/E 是 'B'、'Ca'……；A2 配套区算 A）；泵站、储热不属于某一站
    station = '' if kind in ('pumpstation', 'btes') else (tag[0] if tag and tag[0] in 'ABCDE' else 'A')
    [add((kind, station), o) for o in objs]

# —— 校园建筑：接入的楼单独，其余合并 ——
served_ids = {u['id'] for u in lay['users']}
for o in bpy.data.collections['campus_buildings'].objects:
    if o.get('osm_id') in served_ids:
        add(('user', o['osm_id']), o)
    else:
        add(('campus', 'other'), o)
env = bpy.data.collections['environment']
for o in env.objects:
    if o.name in ('env.roads', 'env.grounds'):
        add(('env', o.name[4:]), o)

made = []
for (kind, key), objs in groups.items():
    if kind == 'user':
        u = next(u for u in lay['users'] if u['id'] == key)
        props = dict(hc_kind='user', hc_user=u['kind'], hc_step='05' if u['kind'] == 'canteen' else '04', hc_station=u['station'],
                     hc_name=u['name'], hc_id=key, hc_gfa=u.get('gfa', 0), hc_road=u.get('roadDistance', 0))
        name = f'user.{key}'
    elif kind in STEP:
        props = dict(hc_kind=kind, hc_step=STEP[kind], hc_station=key if kind != 'substation' else '', hc_name=kind)
        name = f'{kind}.{key}'
    else:
        props = dict(hc_kind=kind, hc_group=key)
        name = f'{kind}.{key}'
    ob = merge(objs, name, props)
    export.objects.link(ob)
    made.append(ob)
    print(f'[merge] {name:28} {len(objs):5} 个 → {len(ob.data.vertices):7} 顶点', flush=True)

# —— 只导出合并后的对象 ——
for o in scene.objects:
    o.select_set(False)
for o in made:
    o.select_set(True)
glb = os.path.join(OUT_DIR, 'campus.glb')
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_extras=True, export_yup=True,
                          export_apply=True, export_materials='EXPORT', export_draco_mesh_compression_enable=True,
                          export_draco_mesh_compression_level=6, export_normals=True, export_texcoords=False)
print('[glb]', glb, round(os.path.getsize(glb) / 1e6, 2), 'MB', flush=True)

# —— 树、路灯：只导出位置 ——
inst = {'trees': [], 'lamps': []}
for o in env.objects:
    if o.name.startswith('env.tree'):
        inst['trees'].append([round(o.location.x, 2), round(o.location.y, 2), round(o.rotation_euler.z, 2), round(o.scale.x, 2),
                              round(o.scale.z, 2), 1 if o.data.name.startswith('tree_cone') else 0])
    elif o.name.startswith('env.lamp'):
        inst['lamps'].append([round(o.location.x, 2), round(o.location.y, 2), round(o.rotation_euler.z, 2)])
inst['note'] = 'x 向东、y 向北（米），网页里转成 three.js 的 (x, 0, -y)；树：[x, y, 旋转, 横向缩放, 纵向缩放, 0 圆冠 / 1 锥形]'
with open(os.path.join(OUT_DIR, 'instances.json'), 'w', encoding='utf-8') as f:
    json.dump(inst, f, separators=(',', ':'), ensure_ascii=False)
print('[instances] 树', len(inst['trees']), '路灯', len(inst['lamps']), flush=True)
