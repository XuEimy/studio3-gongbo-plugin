"""云电脑 hb/blender 下运行：管网全部埋地（地面只留路面示踪带 + 检查井盖），校外建筑不建。"""
import re
B = '/tmp/claude-1000/-home-pac-computers-yimin-mac-mini----/e56cbcc0-d877-49ef-a4a0-1c571506cf7d/scratchpad/hb/blender/heatcore/'

# ---------- common.py：检查井盖材质 ----------
p = B + 'common.py'; s = open(p, encoding='utf-8').read()
if "'manhole'" not in s:
    s = s.replace("    'lamp':   (hexc('#FFF3D6'), 0.50, 0.6, False),",
                  "    'lamp':   (hexc('#FFF3D6'), 0.50, 0.6, False),\n    'manhole': (hexc('#8E9296'), 0.55, 0.0, False),", 1)
    open(p, 'w', encoding='utf-8').write(s)

# ---------- campus.py：只建校界内的建筑 ----------
p = B + 'campus.py'; s = open(p, encoding='utf-8').read()
a = """def build(skip=()):
    \"\"\"建全校白膜；skip 为要跳过的 osm_id（例如已经单独细化建模的二食堂）。\"\"\"
    col = bpy.data.collections.new('campus_buildings')
    bpy.context.scene.collection.children.link(col)
    n = 0
    for f in campus()['features']:
        p = f['properties']
        if p['kind'] != 'building' or f['geometry']['type'] != 'Polygon' or p.get('osm_id') in skip:
            continue
"""
b = """def build(skip=(), clip=None):
    \"\"\"建全校白膜；skip 为要跳过的 osm_id（例如已经单独细化建模的二食堂）；clip 为校界多边形，界外的楼不建。\"\"\"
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
"""
if 'clip=None' not in s:
    assert a in s
    s = s.replace(a, b, 1)
    s += '''

def _in_poly(p, r):
    x, y = p
    c = False
    for i in range(len(r)):
        (x1, y1), (x2, y2) = r[i], r[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c
'''
    if 'import' in s and ' local' not in s.split('\n\n')[0] and 'local' not in s[:2000]:
        pass
    open(p, 'w', encoding='utf-8').write(s)

# ---------- site.py：埋地管网 ----------
p = B + 'site.py'; s = open(p, encoding='utf-8').read()

# 1) 支墩类改成“埋地示踪”：路面上的薄带 + 检查井盖，全部合并成少数几个网格
old_cls = s[s.index('class Supports:'):s.index('def _pair(')]
new_cls = '''class Supports:
    """直埋管网在地面上的表达：沿路由的路面修补带（薄色带，网页“余热”打开时发光）+ 检查井盖。
    管子本身在地下，不建模；不再有任何地上管道和支墩。"""
    def __init__(self):
        self.bm = {}
        self.wells = bmesh.new()

    def along(self, *a, **k):                      # 旧接口：埋地后不需要支墩
        pass

    def ribbon(self, pts, w, m, z=0.125):
        bm = self.bm.setdefault(m, bmesh.new())
        half = w / 2
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            L = math.hypot(xb - xa, yb - ya)
            if L < 0.05:
                continue
            nx, ny = -(yb - ya) / L * half, (xb - xa) / L * half
            bm.faces.new([bm.verts.new((xa - nx, ya - ny, z)), bm.verts.new((xb - nx, yb - ny, z)),
                          bm.verts.new((xb + nx, yb + ny, z)), bm.verts.new((xa + nx, ya + ny, z))])
        for (x, y) in pts[1:-1]:
            bm.faces.new([bm.verts.new((x + half * math.cos(2 * math.pi * k / 10), y + half * math.sin(2 * math.pi * k / 10), z - 0.002)) for k in range(10)])

    def well(self, x, y, r=0.38):
        """检查井：铸铁井盖 + 混凝土井圈（略高出路面）。"""
        for rr, z0, h, mi in ((r + 0.12, 0.10, 0.04, 1), (r, 0.10, 0.055, 0)):
            ring_ = [self.wells.verts.new((x + rr * math.cos(2 * math.pi * k / 16), y + rr * math.sin(2 * math.pi * k / 16), z0 + h)) for k in range(16)]
            f = self.wells.faces.new(ring_); f.material_index = mi
            bot = [self.wells.verts.new((v.co.x, v.co.y, z0)) for v in ring_]
            for k in range(16):
                f = self.wells.faces.new([bot[k], bot[(k + 1) % 16], ring_[(k + 1) % 16], ring_[k]]); f.material_index = mi

    def wells_along(self, pts, every=42.0):
        acc = every / 2
        self.well(*pts[0])
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            L = math.hypot(xb - xa, yb - ya)
            t = acc
            while t < L:
                self.well(xa + (xb - xa) * t / L, ya + (yb - ya) * t / L)
                t += every
            acc = t - L
        self.well(*pts[-1])

    def finish(self):
        for m, bm in self.bm.items():
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            for f in bm.faces:
                if f.normal.z < 0:
                    f.normal_flip()
            me = bpy.data.meshes.new(_n('buried.' + m)); bm.to_mesh(me); bm.free()
            me.materials.append(mat(m))
            _add(bpy.data.objects.new(_n('buried.' + m), me))
        me = bpy.data.meshes.new(_n('wells')); self.wells.to_mesh(me); self.wells.free()
        me.materials.append(mat('manhole')); me.materials.append(mat('mid'))
        _add(bpy.data.objects.new(_n('wells'), me))


'''
s = s.replace(old_cls, new_cls, 1)

# 2) 供回水对：两条埋地示踪带 + 检查井
old_pair = s[s.index('def _pair('):s.index('_state = {}')]
new_pair = '''def _pair(name, pts, z, r_sup, r_ret, sep, low=False, sup=None):
    """直埋供（左）回（右）管：地面只画两条示踪带，沿线放检查井。low=True 为低温用户（两根都接回水）。"""
    if sup is None:
        return
    left, right = network.offset(pts, sep / 2), network.offset(pts, -sep / 2)
    sup.ribbon(left, max(0.35, r_sup * 1.3), 'ret' if low else 'heat')
    sup.ribbon(right, max(0.3, r_ret * 1.3), 'ret')
    sup.wells_along(pts)


'''
s = s.replace(old_pair, new_pair, 1)

# 3) 环线：更宽的示踪带
a = """        tube(f'ring{i}.s', [(x, y, MAIN_Z + 0.3) for x, y in left], MAIN_R * 1.6, 'trunk')
        tube(f'ring{i}.r', [(x, y, MAIN_Z + 0.25) for x, y in right], RET_R * 1.5, 'ret')
        sup.along(pts, MAIN_Z + 0.3, width=SEP * 2.8 + 1.2)"""
b = """        sup.ribbon(left, 1.0, 'trunk', z=0.13)
        sup.ribbon(right, 0.7, 'ret', z=0.128)
        sup.wells_along(pts, every=36.0)"""
assert a in s; s = s.replace(a, b, 1)

# 4) 站内管线：同样埋地（管沟），只画示踪带；旧的高位管桥、门架、屋面支墩全部去掉
i0 = s.index("    # —— 能源站内部管线")
i1 = s.index("    # —— 工博B / 工博C")
blk = s[i0:i1]
blk = blk.replace("    tube('plant.", "    _bt('plant.").replace("        tube(f'plant.", "        _bt(f'plant.").replace("        tube(f'plant", "        _bt(f'plant")
blk = re.sub(r"    def portal\(.*?\n(?=    portal\()", "    def portal(*a, **k):\n        pass\n", blk, count=1, flags=re.S)
blk = re.sub(r"    for k, y in enumerate\(\(-7\.0, -2\.0\)\):.*?\n(?=    # ②)", "", blk, count=1, flags=re.S)
blk = blk.replace("    # —— 能源站内部管线（坐标按各区块放大后的接口位置） ——\n",
                  "    # —— 能源站内部管线：站内走地下管沟，地面只画示踪带（B、C 平移复用） ——\n"
                  "    plant_traces = []\n"
                  "    def _bt(name, pts, r, m, *a, **k):\n"
                  "        plant_traces.append(([(p[0], p[1]) for p in pts], max(0.3, r * 1.4), m))\n", 1)
blk += "    for pts, w, m in plant_traces:\n        sup.ribbon(pts, w, m, z=0.26)\n"
s = s[:i0] + blk + s[i1:]
# B、C：示踪带平移复用（不再复制地上管道对象）
a = """        for o in a_objs:
            c = o.copy()"""
b = """        for pts, w, m in plant_traces:
            sup.ribbon([(x + ox, y + oy) for x, y in pts], w, m, z=0.26)
        for o in a_objs:
            c = o.copy()"""
assert a in s; s = s.replace(a, b, 1)

# 5) 校外建筑不建
a = "        campus_mod.build(skip={canteen_block.OSM_ID})"
b = "        campus_mod.build(skip={canteen_block.OSM_ID}, clip=_campus_poly())"
assert a in s; s = s.replace(a, b, 1)
open(p, 'w', encoding='utf-8').write(s)
print('patched')
