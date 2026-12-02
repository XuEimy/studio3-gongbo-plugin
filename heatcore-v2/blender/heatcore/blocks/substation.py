"""区块 05 · 楼栋换热机组（宿舍 / 食堂热水预热，即热式）。

贴楼外墙放置：箱体内是板式换热器 + 循环泵，接校园管网供回水（橙 / 浅橙）。
自来水（淡蓝）进机组，被即时预热后（淡蓝 + 橙箍）进楼，交给楼内既有热水系统升温到终温。
即热式不在饮用水侧储存温水，避免 25~45℃ 储水的军团菌风险。
本地坐标：+y 朝向建筑外墙（进楼方向），-y 朝向道路（接管网方向）。
"""
import math
from ..common import begin, end, box, cyl, tube, ring

INFO = dict(id='substation', step='05', name='楼栋换热机组', where='宿舍 / 食堂外墙（每栋一台）',
            size='2.4 × 1.3 × 2.2 m', plan=(3.0, 2.0))

L, W, H, PZ = 2.4, 1.3, 2.2, 0.2


def build(tag=None):
    root = begin('substation', tag)
    box('pad', (L + 0.6, W + 0.7, PZ), (0, 0, PZ / 2), 'mid', bevel=0.02)
    box('body', (L, W, H), (0, 0, PZ + H / 2), 'clay', bevel=0.04)
    box('roof', (L + 0.2, W + 0.2, 0.08), (0, 0, PZ + H + 0.04), 'mid', bevel=0.02)
    fy = -W / 2 - 0.012
    for k, x in enumerate((-0.6, 0.6)):
        box(f'door{k}', (1.1, 0.025, H - 0.3), (x, fy, PZ + H / 2), 'mid', bevel=0.008)
        for v in range(6):
            box(f'door{k}.lv{v}', (0.8, 0.02, 0.03), (x, fy - 0.012, PZ + 0.3 + v * 0.07), 'dark', bevel=0)
    box('led', (0.5, 0.02, 0.05), (0, fy - 0.015, PZ + H - 0.2), 'elec', bevel=0)
    box('plate', (0.4, 0.02, 0.22), (-0.6, fy - 0.015, PZ + H - 0.45), 'dark', bevel=0)
    # 管网侧（-y，向下埋地）：供水橙、回水浅橙
    tube('net.sup', [(-0.5, -W / 2, PZ + 0.5), (-0.5, -W / 2 - 0.5, PZ + 0.5), (-0.5, -W / 2 - 0.5, 0.0)], 0.1, 'heat')
    tube('net.ret', [(0.5, -W / 2, PZ + 0.5), (0.5, -W / 2 - 0.5, PZ + 0.5), (0.5, -W / 2 - 0.5, 0.0)], 0.09, 'ret')
    for x, m in ((-0.5, 'heat'), (0.5, 'ret')):
        ring(f'valve{x}', 0.16, (x, -W / 2 - 0.5, PZ + 0.75), m, tube_r=0.02)
        cyl(f'stem{x}', 0.02, 0.2, (x, -W / 2 - 0.5, PZ + 0.62), 'dark', verts=8)
    # 楼侧（+y）：自来水进、预热水出（进楼）
    tube('cold.in', [(-0.7, W / 2 + 1.6, 0.0), (-0.7, W / 2 + 0.6, PZ + 0.4), (-0.7, W / 2, PZ + 0.4)], 0.07, 'water')
    tube('warm.out', [(0.7, W / 2, PZ + 1.4), (0.7, W / 2 + 1.6, PZ + 1.4)], 0.07, 'water', joints=False)
    for k in range(3):
        ring(f'warm.band{k}', 0.08, (0.7, W / 2 + 0.4 + k * 0.45, PZ + 1.4), 'heat', tube_r=0.016, rot=(math.pi / 2, 0, 0), n=16)
    for k in range(4):                                       # 侧面通风
        box(f'side.lv{k}', (0.02, 0.9, 0.04), (L / 2 + 0.012, 0, PZ + 1.2 + k * 0.1), 'dark', bevel=0)
    return end()
