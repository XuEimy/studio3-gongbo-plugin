"""区块 03 · 液冷换热站（CDU 撬块）。

把模块液冷回路的热量交给校园侧热水回路：板式换热器、两台循环泵（一用一备）、
膨胀罐、过滤器、控制柜。橙 = 供热侧热水，浅橙 = 回水。
回收效率按 IT 耗电的 90%（情景假设，见 src/SIMULATION.md）。
"""
import math
from ..common import begin, end, box, cyl, sphere, tube, ring

INFO = dict(id='exchanger', step='03', name='液冷换热', where='能源站内（建议，两台）',
            size='撬块 3.4 × 1.8 m', plan=(3.4, 1.8))

PZ = 0.15


def pump(k, x, y):
    box(f'p{k}.base', (1.1, 0.5, 0.1), (x, y, PZ + 0.05), 'dark', bevel=0.01)
    cyl(f'p{k}.motor', 0.2, 0.55, (x - 0.22, y, PZ + 0.36), 'clay', rot=(0, math.pi / 2, 0), verts=28)
    for r in range(5):
        cyl(f'p{k}.fin{r}', 0.212, 0.02, (x - 0.42 + r * 0.1, y, PZ + 0.36), 'mid', rot=(0, math.pi / 2, 0), verts=28)
    cyl(f'p{k}.cap', 0.14, 0.06, (x - 0.52, y, PZ + 0.36), 'mid', rot=(0, math.pi / 2, 0), verts=24)
    sphere(f'p{k}.volute', 0.24, (x + 0.25, y, PZ + 0.36), 'clay', scale=(0.8, 1, 1))
    cyl(f'p{k}.out', 0.07, 0.4, (x + 0.25, y, PZ + 0.72), 'heat', verts=20)
    cyl(f'p{k}.in', 0.07, 0.3, (x + 0.48, y, PZ + 0.36), 'ret', rot=(0, math.pi / 2, 0), verts=20)
    ring(f'p{k}.valve', 0.12, (x + 0.25, y, PZ + 0.98), 'heat', tube_r=0.015)
    cyl(f'p{k}.stem', 0.015, 0.16, (x + 0.25, y, PZ + 0.9), 'dark', verts=8)


def build(tag=None):
    root = begin('exchanger', tag)
    box('skid', (3.4, 1.8, PZ), (0, 0, PZ / 2), 'mid', bevel=0.02)
    for k, y in enumerate((-0.86, 0.86)):                      # 撬座槽钢
        box(f'rail{k}', (3.4, 0.08, 0.1), (0, y, PZ + 0.05), 'dark', bevel=0)
    # 板式换热器：两端压板 + 板片组 + 拉杆
    hx, hy = -0.7, 0.15
    box('hx.plateA', (0.08, 0.6, 1.5), (hx - 0.42, hy, PZ + 0.85), 'clay', bevel=0.015)
    box('hx.plateB', (0.08, 0.6, 1.5), (hx + 0.42, hy, PZ + 0.85), 'clay', bevel=0.015)
    for k in range(20):
        box(f'hx.p{k}', (0.022, 0.54, 1.4), (hx - 0.36 + k * 0.038, hy, PZ + 0.85), 'mid' if k % 2 else 'dark', bevel=0)
    for k, (dy, dz) in enumerate(((-0.26, 1.58), (0.26, 1.58), (-0.26, 0.12), (0.26, 0.12))):
        cyl(f'hx.rod{k}', 0.018, 1.0, (hx, hy + dy, PZ + dz), 'dark', rot=(0, math.pi / 2, 0), verts=10)
    box('hx.foot', (1.0, 0.5, 0.06), (hx, hy, PZ + 0.03), 'dark', bevel=0)
    for k, (dy, dz, m) in enumerate(((-0.18, 1.35, 'heat'), (0.18, 1.35, 'ret'), (-0.18, 0.35, 'ret'), (0.18, 0.35, 'heat'))):
        cyl(f'hx.port{k}', 0.07, 0.24, (hx - 0.56, hy + dy, PZ + dz), m, rot=(0, math.pi / 2, 0), verts=20)
    # 两台循环泵
    pump(0, 0.75, -0.45)
    pump(1, 0.75, 0.45)
    # 膨胀罐
    ex, ey = 1.45, 0.5
    cyl('exp.body', 0.24, 0.7, (ex, ey, PZ + 0.55), 'clay', verts=28)
    sphere('exp.top', 0.24, (ex, ey, PZ + 0.9), 'clay', scale=(1, 1, 0.45))
    for k in range(3):
        a = k * 2 * math.pi / 3
        cyl(f'exp.leg{k}', 0.02, 0.2, (ex + 0.18 * math.cos(a), ey + 0.18 * math.sin(a), PZ + 0.1), 'dark', verts=8)
    # Y 型过滤器
    cyl('strainer', 0.08, 0.35, (0.1, -0.45, PZ + 0.36), 'mid', rot=(0, math.pi / 2, 0), verts=20)
    cyl('strainer.leg', 0.06, 0.2, (0.1, -0.45, PZ + 0.22), 'mid', rot=(0.6, 0, 0), verts=16)
    # 供回水母管
    tube('sup', [(hx - 0.68, hy - 0.18, PZ + 1.35), (hx - 0.95, hy - 0.18, PZ + 1.35), (hx - 0.95, -0.45, PZ + 1.9),
                 (0.75 + 0.25, -0.45, PZ + 1.9), (0.75 + 0.25, -0.45, PZ + 0.92)], 0.065, 'heat')
    tube('sup.b', [(0.75 + 0.25, -0.45, PZ + 1.9), (0.75 + 0.25, 0.45, PZ + 1.9), (0.75 + 0.25, 0.45, PZ + 0.92)], 0.065, 'heat')
    tube('sup.out', [(0.75 + 0.25, 0.45, PZ + 1.9), (1.7, 0.45, PZ + 1.9), (1.7, 0.45, PZ + 0.55), (1.75, 0.45, PZ + 0.55)], 0.065, 'heat')
    tube('ret.in', [(1.75, -0.6, PZ + 0.36), (1.25, -0.6, PZ + 0.36), (1.23, -0.45, PZ + 0.36)], 0.06, 'ret')
    tube('ret.hx', [(hx - 0.68, hy + 0.18, PZ + 0.35), (hx - 0.95, hy + 0.18, PZ + 0.35), (hx - 0.95, -0.75, PZ + 0.35),
                    (0.1, -0.75, PZ + 0.35), (0.1, -0.45, PZ + 0.36)], 0.06, 'ret')
    cyl('gauge', 0.07, 0.03, (-0.2, -0.47, PZ + 1.9 + 0.12), 'clay', rot=(math.pi / 2, 0, 0), verts=20)
    # 控制柜
    box('ctrl', (0.7, 0.35, 1.6), (-1.35, -0.6, PZ + 0.8), 'clay', bevel=0.02)
    box('ctrl.door', (0.6, 0.02, 1.45), (-1.35, -0.785, PZ + 0.8), 'mid', bevel=0.005)
    box('ctrl.led', (0.3, 0.02, 0.04), (-1.35, -0.8, PZ + 1.35), 'elec', bevel=0)
    box('ctrl.hmi', (0.22, 0.02, 0.16), (-1.35, -0.8, PZ + 1.12), 'dark', bevel=0)
    # —— 细化 ——
    cyl('flowmeter', 0.1, 0.3, (1.45, -0.6, PZ + 0.36), 'clay', rot=(0, math.pi / 2, 0), verts=20)   # 流量计
    box('flowmeter.head', (0.16, 0.12, 0.14), (1.45, -0.6, PZ + 0.52), 'clay', bevel=0.01)
    box('flowmeter.lcd', (0.1, 0.02, 0.06), (1.45, -0.665, PZ + 0.53), 'elec', bevel=0)
    for k, (x, y, z) in enumerate(((0.2, -0.45, PZ + 1.9), (1.7, 0.45, PZ + 1.2), (1.25, -0.6, PZ + 0.36))):
        cyl(f'thermo{k}', 0.02, 0.16, (x, y, z + 0.14), 'dark', verts=8)                # 温度计
        cyl(f'thermo{k}.dial', 0.05, 0.02, (x, y - 0.03, z + 0.24), 'clay', rot=(math.pi / 2, 0, 0), verts=16)
    box('hx.nameplate', (0.02, 0.24, 0.14), (hx + 0.47, hy, PZ + 1.2), 'dark', bevel=0)
    for k, y in enumerate((-0.45, 0.45)):
        box(f'drip{k}', (1.2, 0.6, 0.03), (0.75, y, PZ + 0.015), 'dark', bevel=0)     # 泵底接水盘
    box('ctrl.cable', (0.06, 0.06, PZ + 0.2), (-1.35, -0.4, PZ / 2 + 0.1), 'elec', bevel=0)
    return end()
