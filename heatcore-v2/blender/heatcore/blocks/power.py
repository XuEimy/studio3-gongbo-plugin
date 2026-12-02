"""区块 01 · 配电接入（箱式变电站示意）。

校园电网 → 箱变 → 电缆沟 → 算力模块。接入点位置与 30 m 接入距离都是情景假设，
实际电源点、容量与路由需与学校后勤核实。
"""
import math
from ..common import begin, end, box, cyl, tube

INFO = dict(id='power', step='01', name='配电接入', where='位置示意（接入距离按 30 m 情景假设）',
            size='箱变 3.2 × 2.2 × 2.5 m', plan=(3.7, 2.7))

L, W, H = 3.2, 2.2, 2.5


def build(tag=None):
    root = begin('power', tag)
    box('plinth', (L + 0.5, W + 0.5, 0.35), (0, 0, 0.175), 'mid', bevel=0.03)
    z0 = 0.35
    box('body', (L, W, H), (0, 0, z0 + H / 2), 'clay', bevel=0.03)
    box('roof', (L + 0.3, W + 0.3, 0.12), (0, 0, z0 + H + 0.06), 'clay', bevel=0.03)
    box('roof.ridge', (L + 0.1, W - 0.4, 0.1), (0, 0, z0 + H + 0.17), 'mid', bevel=0.02)
    fy = -W / 2 - 0.012
    for k, x in enumerate((-1.05, 0.0, 1.05)):               # 高压 / 变压器 / 低压三个隔室
        box(f'door{k}', (0.95, 0.025, H - 0.4), (x, fy, z0 + H / 2), 'mid', bevel=0.008)
        for v in range(6):                                    # 上下百叶
            box(f'door{k}.lvT{v}', (0.7, 0.02, 0.03), (x, fy - 0.012, z0 + H - 0.55 + v * 0.06), 'dark', bevel=0)
            box(f'door{k}.lvB{v}', (0.7, 0.02, 0.03), (x, fy - 0.012, z0 + 0.3 + v * 0.06), 'dark', bevel=0)
        box(f'door{k}.handle', (0.03, 0.04, 0.25), (x + 0.38, fy - 0.03, z0 + 1.2), 'dark', bevel=0.004)
    box('sign', (0.3, 0.02, 0.22), (-1.05, fy - 0.02, z0 + 1.55), 'heat', bevel=0)   # 警示牌
    box('led', (0.4, 0.02, 0.04), (1.05, fy - 0.02, z0 + 1.6), 'elec', bevel=0)
    for side in (-1, 1):                                      # 侧面通风百叶
        for v in range(10):
            box(f'side{side}.lv{v}', (0.02, 1.4, 0.035), (side * (L / 2 + 0.012), 0, z0 + 0.6 + v * 0.12), 'dark', bevel=0)
    # 电缆沟盖板（沿 +x 方向引出，总装时再接续）
    for k in range(4):
        box(f'trench{k}', (0.95, 0.6, 0.06), (L / 2 + 0.85 + k * 1.0, -0.4, 0.03), 'mid', bevel=0.01)
    tube('cable', [(L / 2 - 0.2, -0.4, z0 + 0.25), (L / 2 + 0.3, -0.4, 0.15), (L / 2 + 4.3, -0.4, 0.15)], 0.06, 'elec')
    for k, y in enumerate((-0.7, 0.7)):                       # 接地桩
        cyl(f'ground{k}', 0.03, 0.4, (-L / 2 - 0.4, y, 0.2), 'dark', verts=8)
    # —— 细化：围栏（前侧留门） ——
    fx, fy, fh = L / 2 + 1.0, W / 2 + 1.0, 1.8
    posts = []
    for k in range(7):
        posts.append((-fx + k * fx / 3, fy)); posts.append((-fx + k * fx / 3, -fy))
    for k in range(1, 3):
        posts.append((-fx, -fy + k * fy * 2 / 3)); posts.append((fx, -fy + k * fy * 2 / 3))
    for k, (x, y) in enumerate(posts):
        if abs(x) < 0.9 and y < 0:                                # 前门洞
            continue
        cyl(f'fence.post{k}', 0.035, fh, (x, y, fh / 2), 'mid', verts=10)
    for z in (0.3, fh - 0.1):
        for k, (a, b) in enumerate((((-fx, fy), (fx, fy)), ((-fx, -fy), (-fx, fy)), ((fx, -fy), (fx, fy)), ((-fx, -fy), (-0.9, -fy)), ((0.9, -fy), (fx, -fy)))):
            tube(f'fence.rail{z}{k}', [(a[0], a[1], z), (b[0], b[1], z)], 0.02, 'mid', joints=False)
    for k, x in enumerate((-0.45, 0.45)):                         # 双开门
        box(f'gate{k}', (0.85, 0.04, fh - 0.2), (x, -fy, fh / 2), 'clay', bevel=0.01)
    box('fence.sign', (0.5, 0.02, 0.35), (-fx / 2, -fy - 0.03, 1.2), 'heat', bevel=0)
    return end()
