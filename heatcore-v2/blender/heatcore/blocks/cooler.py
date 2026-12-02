"""区块 07 · 余热散排（干冷器）。

接在回水管最后一级：热汇用不完的热量（尤其寒暑假用户少时）必须排掉，不能当成收益；
按满负荷选型，保证芯片任何时刻都有散热出路。
一台水平干冷器，三台顶置风机，两侧翅片盘管，进水橙、出水浅橙。
"""
import math
from ..common import begin, end, box, cyl, tube, ring

INFO = dict(id='cooler', step='07', name='余热散排', where='能源站南侧（建议，回水最后一级兜底）',
            size='4.0 × 1.4 × 1.9 m', plan=(4.6, 2.0))

L, W, LEG, BODY = 4.0, 1.4, 0.6, 1.0


def build(tag=None):
    root = begin('cooler', tag)
    box('pad', (L + 0.6, W + 0.6, 0.15), (0, 0, 0.075), 'mid', bevel=0.02)
    for k, (x, y) in enumerate(((-L / 2 + 0.1, -W / 2 + 0.1), (L / 2 - 0.1, -W / 2 + 0.1), (-L / 2 + 0.1, W / 2 - 0.1),
                                (L / 2 - 0.1, W / 2 - 0.1), (0, -W / 2 + 0.1), (0, W / 2 - 0.1))):
        box(f'leg{k}', (0.1, 0.1, LEG), (x, y, 0.15 + LEG / 2), 'dark', bevel=0)
    z0 = 0.15 + LEG
    box('frame', (L, W, BODY), (0, 0, z0 + BODY / 2), 'clay', bevel=0.03)
    for side in (-1, 1):                                       # 两侧翅片盘管
        y = side * (W / 2 + 0.01)
        box(f'coil{side}', (L - 0.3, 0.02, BODY - 0.2), (0, y, z0 + BODY / 2), 'mid', bevel=0)
        for k in range(38):
            box(f'fin{side}.{k}', (0.018, 0.03, BODY - 0.26), (-L / 2 + 0.25 + k * 0.095, y + side * 0.012, z0 + BODY / 2), 'dark', bevel=0)
    top = z0 + BODY
    for k, x in enumerate((-1.3, 0, 1.3)):                     # 三台风机
        cyl(f'fan{k}.shroud', 0.56, 0.22, (x, 0, top + 0.11), 'clay', verts=40)
        cyl(f'fan{k}.hole', 0.5, 0.05, (x, 0, top + 0.2), 'dark', verts=40)
        for r_ in (0.18, 0.34, 0.5):
            ring(f'fan{k}.guard{r_}', r_, (x, 0, top + 0.25), 'mid', tube_r=0.008, n=32)
        for b in range(4):
            box(f'fan{k}.bar{b}', (1.0, 0.016, 0.016), (x, 0, top + 0.25), 'mid', bevel=0, rot=(0, 0, b * math.pi / 4))
        cyl(f'fan{k}.hub', 0.1, 0.06, (x, 0, top + 0.26), 'mid', verts=20)
    for k, x in enumerate((-0.65, 0.65)):
        box(f'div{k}', (0.06, W, 0.1), (x, 0, top + 0.05), 'mid', bevel=0)
    # 进出水
    tube('in', [(-L / 2 - 0.9, -0.3, 0.5), (-L / 2 - 0.3, -0.3, 0.5), (-L / 2 - 0.3, -0.3, z0 + BODY - 0.2), (-L / 2, -0.3, z0 + BODY - 0.2)], 0.07, 'heat')
    tube('out', [(-L / 2, 0.3, z0 + 0.2), (-L / 2 - 0.3, 0.3, z0 + 0.2), (-L / 2 - 0.3, 0.3, 0.4), (-L / 2 - 0.9, 0.3, 0.4)], 0.065, 'ret')
    box('ctrl', (0.5, 0.25, 0.6), (L / 2 + 0.05, -W / 2 - 0.05, 0.15 + 0.6), 'clay', bevel=0.02)
    box('ctrl.led', (0.2, 0.02, 0.035), (L / 2 + 0.05, -W / 2 - 0.185, 0.15 + 0.85), 'elec', bevel=0)
    # —— 细化 ——
    box('nameplate', (0.4, 0.02, 0.2), (L / 2 - 0.5, -W / 2 - 0.03, 0.15 + LEG + 0.75), 'dark', bevel=0)
    for s in (-0.2, 0.2):                                         # 检修爬梯
        tube(f'ladder{s}', [(L / 2 + 0.08, s, 0.15), (L / 2 + 0.08, s, 0.15 + LEG + BODY + 0.3)], 0.015, 'mid', joints=False)
    for k in range(7):
        tube(f'rung{k}', [(L / 2 + 0.08, -0.2, 0.35 + k * 0.25), (L / 2 + 0.08, 0.2, 0.35 + k * 0.25)], 0.012, 'mid', joints=False)
    box('drain', (L - 0.4, 0.15, 0.06), (0, 0, 0.15 + LEG - 0.03), 'dark', bevel=0)
    return end()
