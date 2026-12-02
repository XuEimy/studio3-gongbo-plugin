"""区块 06 · 公共区低温采暖（秋谷苑公共区，位于二食堂内；接校园管网回水管，属低温用户）。

剖切展示二食堂内一块 12 × 8 m 的公共就餐区：左半边是完成地面和桌椅，
右半边揭开面层，露出地暖盘管（橙）。墙边风机盘管、分集水器接余热回路。
低温采暖是可选热汇（沙盘中默认关闭）；末端形式、供水温度需工程核验。
"""
import math
import bpy, bmesh
from ..common import begin, end, box, cyl, tube, instance, _add, _n, mat

INFO = dict(id='space_heat', step='06', name='公共区低温采暖', where='秋谷苑公共区（二食堂内）',
            size='剖切示意 12 × 8 m', plan=(12.0, 8.0))

W, D, H = 12.0, 8.0, 4.5
SLAB = 0.3


def build():
    root = begin('space_heat')
    box('slab', (W, D, SLAB), (0, 0, SLAB / 2), 'mid', bevel=0.02)
    # 地暖盘管：右半边外露（蛇形）
    pts, x, k = [], 0.4, 0
    while x <= W / 2 - 0.4:
        ys = (-D / 2 + 0.6, D / 2 - 1.0) if k % 2 == 0 else (D / 2 - 1.0, -D / 2 + 0.6)
        pts += [(x, ys[0], SLAB + 0.03), (x, ys[1], SLAB + 0.03)]
        x += 0.3; k += 1
    tube('coil', pts, 0.025, 'heat', joints=False)
    box('insulation', (W / 2 - 0.2, D - 1.2, 0.02), (W / 4, -0.2, SLAB + 0.005), 'dark', bevel=0)
    # 左半边完成面层 + 剖切边
    box('finish', (W / 2, D, 0.07), (-W / 4, 0, SLAB + 0.035), 'clay', bevel=0)
    box('finish.cut', (0.02, D, 0.07), (0.0, 0, SLAB + 0.035), 'heat', bevel=0)
    # 墙体：后墙（+y）与左墙（-x），带窗带
    box('wall.back', (W, 0.3, H), (0, D / 2 + 0.15, H / 2), 'clay', bevel=0.02)
    box('wall.back.win', (W - 1.6, 0.32, 1.9), (0, D / 2 + 0.15, 2.35), 'window', bevel=0)
    for k in range(8):
        box(f'wall.back.mul{k}', (0.1, 0.34, 1.9), (-W / 2 + 0.8 + k * (W - 1.6) / 7, D / 2 + 0.15, 2.35), 'clay', bevel=0)
    box('wall.side', (0.3, D, H), (-W / 2 - 0.15, 0, H / 2), 'clay', bevel=0.02)
    box('wall.side.win', (0.32, D - 1.6, 1.9), (-W / 2 - 0.15, 0, 2.35), 'window', bevel=0)
    # 风机盘管（沿后墙）
    for k, x in enumerate((-4.0, -0.5, 3.0)):
        box(f'fcu{k}', (1.3, 0.28, 0.62), (x, D / 2 - 0.16, SLAB + 0.45), 'clay', bevel=0.02)
        box(f'fcu{k}.grille', (1.1, 0.2, 0.03), (x, D / 2 - 0.2, SLAB + 0.77), 'dark', bevel=0)
        cyl(f'fcu{k}.sup', 0.025, 0.3, (x + 0.55, D / 2 - 0.1, SLAB + 0.1), 'heat', verts=12)
        cyl(f'fcu{k}.ret', 0.025, 0.3, (x + 0.45, D / 2 - 0.1, SLAB + 0.1), 'ret', verts=12)
    # 分集水器
    mx = W / 2 - 1.2
    box('manifold.box', (1.0, 0.18, 0.7), (mx, D / 2 - 0.1, SLAB + 0.6), 'mid', bevel=0.01)
    tube('manifold.sup', [(mx - 0.4, D / 2 - 0.22, SLAB + 0.75), (mx + 0.4, D / 2 - 0.22, SLAB + 0.75)], 0.03, 'heat', joints=False)
    tube('manifold.ret', [(mx - 0.4, D / 2 - 0.22, SLAB + 0.45), (mx + 0.4, D / 2 - 0.22, SLAB + 0.45)], 0.028, 'ret', joints=False)
    # 余热回路从 +x 侧进入
    tube('feed.sup', [(W / 2 + 1.0, D / 2 - 0.3, SLAB + 0.75), (mx + 0.4, D / 2 - 0.3, SLAB + 0.75)], 0.04, 'heat', joints=False)
    tube('feed.ret', [(W / 2 + 1.0, D / 2 - 0.45, SLAB + 0.45), (mx + 0.4, D / 2 - 0.45, SLAB + 0.45)], 0.035, 'ret', joints=False)
    tube('feed.coil', [(mx - 0.3, D / 2 - 0.22, SLAB + 0.75), (mx - 0.3, D / 2 - 0.6, SLAB + 0.03), (0.4, D / 2 - 0.6, SLAB + 0.03), (0.4, D / 2 - 1.0, SLAB + 0.03)], 0.025, 'heat')
    # 桌椅（左半边完成地面上）
    seat_me = bpy.data.meshes.new(_n('seat'))
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.18, radius2=0.18, depth=0.45)
    bm.to_mesh(seat_me); bm.free(); seat_me.materials.append(mat('clay'))
    seat = bpy.data.objects.new(_n('seat.src'), seat_me)
    fz = SLAB + 0.07
    for r, y in enumerate((-2.2, 0.6)):
        for c, x in enumerate((-4.6, -2.6)):
            box(f't{r}{c}.top', (1.6, 0.8, 0.05), (x, y, fz + 0.75), 'clay', bevel=0.01)
            for sx in (-0.7, 0.7):
                for sy in (-0.32, 0.32):
                    box(f't{r}{c}.leg{sx}{sy}', (0.04, 0.04, 0.72), (x + sx, y + sy, fz + 0.36), 'dark', bevel=0)
            for s, (dx, dy) in enumerate(((-0.4, -0.75), (0.4, -0.75), (-0.4, 0.75), (0.4, 0.75))):
                instance(f't{r}{c}.seat{s}', seat, (x + dx, y + dy, fz + 0.225))
    # 剖切标识：完成面层与外露盘管之间的橙色边已在 finish.cut
    return end()
