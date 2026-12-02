"""区块 04 · 教学温室（A 点位北侧建议位置，模块以北约 26.5 m）。

72 m² = 6 m 宽 × 12 m 长（沙盘默认值）。双坡玻璃温室：矮墙、拱架、檩条、天沟、
屋脊通风窗、推拉门；室内三排种植床，床下是余热热水管（橙）。冬季余热优先供给温室。
"""
import math
import bpy, bmesh
from ..common import begin, end, box, cyl, tube, instance, _add, _n, mat

INFO = dict(id='greenhouse', step='04', name='教学温室', where='能源站以北约 26.5 m（建议，接回水管）',
            size='6 × 12 m（72 m²）', plan=(12.8, 6.8))

GL, GW, EAVE, RIDGE, KNEE = 12.0, 6.0, 2.5, 3.6, 0.6
Z0 = 0.15


def profile(y):
    """屋面高度：y 为横向坐标（-3..3）。"""
    return Z0 + EAVE + (RIDGE - EAVE) * (1 - abs(y) / (GW / 2))


def build(tag=None):
    root = begin('greenhouse', tag)
    box('pad', (GL + 0.8, GW + 0.8, Z0), (0, 0, Z0 / 2), 'mid', bevel=0.03)
    # 矮墙
    for k, (sx, sy, x, y) in enumerate(((GL, 0.15, 0, -GW / 2), (GL, 0.15, 0, GW / 2), (0.15, GW, -GL / 2, 0), (0.15, GW, GL / 2, 0))):
        box(f'knee{k}', (sx + (0.15 if sx > 1 else 0), sy, KNEE), (x, y, Z0 + KNEE / 2), 'clay', bevel=0.02)
    # 玻璃外壳（双坡棱柱）
    bm = bmesh.new()
    prof = [(-GW / 2, Z0 + KNEE), (GW / 2, Z0 + KNEE), (GW / 2, Z0 + EAVE), (0, Z0 + RIDGE), (-GW / 2, Z0 + EAVE)]
    face = bm.faces.new([bm.verts.new((-GL / 2, y, z)) for y, z in prof])
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    for v in ext['geom']:
        if isinstance(v, bmesh.types.BMVert):
            v.co.x += GL
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(_n('glass')); bm.to_mesh(me); bm.free()
    _add(bpy.data.objects.new(_n('glass'), me), 'glass')
    # 拱架（每 2 m 一榀）与山墙竖梃
    for k in range(7):
        x = -GL / 2 + k * 2.0
        tube(f'arch{k}', [(x, -GW / 2, Z0 + KNEE), (x, -GW / 2, Z0 + EAVE), (x, 0, Z0 + RIDGE), (x, GW / 2, Z0 + EAVE), (x, GW / 2, Z0 + KNEE)], 0.045, 'clay', joints=False)
    for x in (-GL / 2, GL / 2):
        for y in (-1.5, 1.5):
            tube(f'mull{x}{y}', [(x, y, Z0 + KNEE), (x, y, profile(y))], 0.03, 'clay', joints=False)
    # 檩条、屋脊、天沟
    for k, (y, z) in enumerate(((-GW / 2, Z0 + EAVE), (GW / 2, Z0 + EAVE), (0, Z0 + RIDGE), (-1.5, profile(-1.5)), (1.5, profile(1.5)))):
        tube(f'purlin{k}', [(-GL / 2, y, z), (GL / 2, y, z)], 0.035, 'clay', joints=False)
    for k, y in enumerate((-GW / 2 - 0.08, GW / 2 + 0.08)):
        box(f'gutter{k}', (GL + 0.3, 0.2, 0.12), (0, y, Z0 + EAVE - 0.02), 'mid', bevel=0.01)
    # 屋脊通风窗（打开约 25°）
    for k, side in enumerate((-1, 1)):
        box(f'vent{k}', (3.6, 1.0, 0.04), (1.8, side * 0.55, profile(side * 0.55) + 0.18), 'mid', bevel=0.005,
            rot=(side * -0.62, 0, 0))
    # +x 山墙推拉门
    box('door.frame', (0.08, 2.0, 2.2), (GL / 2 + 0.03, 0, Z0 + 1.1), 'clay', bevel=0.01)
    for k, y in enumerate((-0.48, 0.48)):
        box(f'door{k}', (0.04, 0.9, 2.05), (GL / 2 + 0.08 + k * 0.04, y, Z0 + 1.08), 'mid', bevel=0.005)
    # 种植床、作物
    leaf_me = bpy.data.meshes.new(_n('leaf'))
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.16); bm.to_mesh(leaf_me); bm.free()
    leaf_me.materials.append(mat('green'))
    leaf = bpy.data.objects.new(_n('leaf.src'), leaf_me)
    for b, y in enumerate((-1.9, 0.0, 1.9)):
        box(f'bed{b}.top', (10.0, 1.2, 0.06), (-0.3, y, Z0 + 0.8), 'mid', bevel=0.01)
        box(f'bed{b}.soil', (9.8, 1.05, 0.12), (-0.3, y, Z0 + 0.88), 'dark', bevel=0.01)
        for k in range(6):
            for s in (-1, 1):
                box(f'bed{b}.leg{k}{s}', (0.05, 0.05, 0.75), (-5.1 + k * 1.95, y + s * 0.5, Z0 + 0.4), 'dark', bevel=0)
        for line in (-0.28, 0.28):
            for c in range(22):
                sc = 0.85 + 0.35 * ((c * 7 + b * 3 + int(line * 10)) % 5) / 4
                instance(f'bed{b}.pl{line}.{c}', leaf, (-5.0 + c * 0.45, y + line, Z0 + 0.98 + 0.12 * sc),
                         scale=(sc, sc, sc * 1.25))
        # 床下余热管：一来一回两根
        tube(f'bed{b}.pipe', [(-5.6, y - 0.25, Z0 + 0.25), (5.0, y - 0.25, Z0 + 0.25), (5.0, y + 0.25, Z0 + 0.25), (-5.6, y + 0.25, Z0 + 0.25)], 0.04, 'heat')
    tube('feed', [(-GL / 2 - 1.2, -2.7, Z0 + 0.25), (-5.6, -2.7, Z0 + 0.25), (-5.6, 1.65, Z0 + 0.25)], 0.05, 'heat')
    tube('return', [(-GL / 2 - 1.2, 2.7, Z0 + 0.35), (-5.8, 2.7, Z0 + 0.35), (-5.8, -1.65, Z0 + 0.35)], 0.045, 'ret')
    # 室外储水桶
    cyl('barrel', 0.35, 0.9, (GL / 2 + 0.9, GW / 2 - 0.2, Z0 + 0.45), 'mid', verts=28)
    cyl('barrel.lid', 0.37, 0.05, (GL / 2 + 0.9, GW / 2 - 0.2, Z0 + 0.92), 'clay', verts=28)
    # —— 细化 ——
    for k, y in enumerate((-1.3, 1.3)):                          # -x 山墙排风机
        x = -GL / 2 - 0.06
        box(f'fan{k}.frame', (0.12, 1.1, 1.1), (x, y, Z0 + 1.5), 'clay', bevel=0.02)
        cyl(f'fan{k}.ring', 0.45, 0.14, (x - 0.02, y, Z0 + 1.5), 'mid', rot=(0, math.pi / 2, 0), verts=28)
        for b in range(3):
            box(f'fan{k}.blade{b}', (0.03, 0.8, 0.12), (x - 0.06, y, Z0 + 1.5), 'dark', bevel=0, rot=(b * math.pi / 3, 0, 0))
    for b, y in enumerate((-1.9, 0.0, 1.9)):                     # 滴灌管
        for line in (-0.28, 0.28):
            tube(f'drip{b}{line}', [(-5.2, y + line + 0.12, Z0 + 0.96), (4.6, y + line + 0.12, Z0 + 0.96)], 0.012, 'dark', joints=False)
    for k, y in enumerate((-0.95, 0.95)):                        # 种植床间步道
        box(f'path{k}', (10.6, 0.6, 0.03), (-0.3, y, Z0 + 0.015), 'mid', bevel=0)
    for k, (x, y) in enumerate(((-GL / 2 - 0.1, -GW / 2 - 0.1), (GL / 2 + 0.1, -GW / 2 - 0.1), (-GL / 2 - 0.1, GW / 2 + 0.1), (GL / 2 + 0.1, GW / 2 + 0.1))):
        cyl(f'downpipe{k}', 0.05, EAVE, (x, y, Z0 + EAVE / 2), 'mid', verts=12)       # 天沟落水管
    box('sensor', (0.25, 0.15, 0.3), (0.0, 0.0, Z0 + 2.3), 'clay', bevel=0.02)        # 环境传感器
    box('sensor.led', (0.1, 0.02, 0.03), (0.0, -0.08, Z0 + 2.38), 'elec', bevel=0)
    tube('sensor.wire', [(0.0, 0.0, Z0 + 2.45), (0.0, 0.0, Z0 + RIDGE - 0.05)], 0.008, 'dark', joints=False)
    box('sign', (0.04, 0.9, 0.5), (GL / 2 + 0.06, -GW / 2 + 0.8, Z0 + 1.6), 'clay', bevel=0.01)   # 门边标识牌
    box('sign.bar', (0.045, 0.6, 0.05), (GL / 2 + 0.07, -GW / 2 + 0.8, Z0 + 1.72), 'green', bevel=0)
    return end()
