"""区块 02 · 算力舱（校园规模：约 400 kW IT，情景假设）。

两个 40 尺预制液冷集装箱并排，每舱 5 个 40 kW 温水液冷机柜（冷板，出水约 45℃）。
舱顶走供回水母管与电缆桥架，端部检修门 + 登舱梯台，侧面百叶。
机型需支持冷板液冷——L40S/A100/H100 的 PCIe 卡是被动风冷，规模化温水回收要换液冷机型。
"""
import math
from ..common import begin, end, box, cyl, tube

INFO = dict(id='datacenter', step='02', name='算力舱', where='秋谷苑东侧（A 点位建议位置）',
            size='2 × 40 尺液冷舱 · 约 400 kW IT（情景）', plan=(16.0, 9.0))

CL, CW, CH = 12.2, 2.44, 2.9           # 40 尺箱体
GAP = 1.6
PL = 0.4                               # 基础高


def container(i, y):
    z0 = PL
    box(f'c{i}.body', (CL, CW, CH), (0, y, z0 + CH / 2), 'clay', bevel=0.05)
    for k in range(24):                                      # 瓦楞侧板
        for s in (-1, 1):
            box(f'c{i}.rib{s}.{k}', (0.08, 0.05, CH - 0.3), (-CL / 2 + 0.4 + k * 0.49, y + s * (CW / 2 + 0.02), z0 + CH / 2), 'mid', bevel=0)
    for s in (-1, 1):                                        # 侧面进出风百叶
        for k, x in enumerate((-3.6, 0.0, 3.6)):
            box(f'c{i}.louver{s}.{k}', (1.8, 0.08, 1.2), (x, y + s * (CW / 2 + 0.06), z0 + 1.6), 'dark', bevel=0.01)
    for k, x in enumerate((-CL / 2 - 0.02, CL / 2 + 0.02)):  # 端门
        box(f'c{i}.door{k}', (0.06, CW - 0.3, CH - 0.3), (x, y, z0 + CH / 2), 'mid', bevel=0.01)
        for b in (-0.5, 0.5):
            box(f'c{i}.bar{k}{b}', (0.08, 0.05, CH - 0.5), (x + (0.04 if k else -0.04), y + b, z0 + CH / 2), 'dark', bevel=0)
    box(f'c{i}.led', (0.05, 1.2, 0.08), (CL / 2 + 0.06, y, z0 + CH - 0.25), 'elec', bevel=0)
    box(f'c{i}.plate', (0.04, 0.8, 0.3), (CL / 2 + 0.06, y, z0 + 1.9), 'dark', bevel=0)
    for k, x in enumerate((-CL / 2 + 0.3, CL / 2 - 0.3)):    # 角件
        for s in (-1, 1):
            box(f'c{i}.corner{k}{s}', (0.2, 0.2, 0.2), (x, y + s * (CW / 2 - 0.1), z0 + CH - 0.1), 'dark', bevel=0)
    return z0 + CH


def build(tag=None):
    root = begin('datacenter', tag)
    ys = (-(CW + GAP) / 2, (CW + GAP) / 2)
    box('found', (CL + 2.4, 2 * CW + GAP + 2.4, PL), (0, 0, PL / 2), 'mid', bevel=0.05)
    top = 0
    for i, y in enumerate(ys):
        top = container(i, y)
    # 舱顶：供回水母管（每舱一组支管）+ 电缆桥架
    hz = top + 0.9
    for k in range(5):
        x = -CL / 2 + 1.2 + k * 2.45
        box(f'saddle{k}', (0.25, 2 * CW + GAP, 0.12), (x, 0, top + 0.06), 'mid', bevel=0)
        for i, y in enumerate(ys):
            tube(f'drop.s{i}{k}', [(x, y - 0.4, top), (x, y - 0.4, hz - 0.3), (x, -0.35, hz)], 0.07, 'heat')
            tube(f'drop.r{i}{k}', [(x + 0.3, y + 0.4, top), (x + 0.3, y + 0.4, hz - 0.6), (x + 0.3, 0.35, hz - 0.3)], 0.06, 'ret')
    tube('hdr.sup', [(-CL / 2, -0.35, hz), (CL / 2 + 2.5, -0.35, hz)], 0.16, 'heat', joints=False)
    tube('hdr.ret', [(-CL / 2, 0.35, hz - 0.3), (CL / 2 + 2.5, 0.35, hz - 0.3)], 0.15, 'ret', joints=False)
    box('tray', (CL - 0.6, 0.5, 0.12), (0, ys[0] - 0.4, top + 0.35), 'mid', bevel=0.01)
    tube('cable', [(-CL / 2 + 0.3, ys[0] - 0.4, top + 0.45), (CL / 2 - 0.3, ys[0] - 0.4, top + 0.45)], 0.07, 'elec', joints=False)
    # 端部梯台
    px = -CL / 2 - 1.2
    box('platform', (1.6, 2 * CW + GAP, 0.12), (px, 0, PL + 1.2), 'mid', bevel=0.01)
    for k in range(6):
        box(f'step{k}', (0.3, 1.0, 0.06), (px - 0.9 - k * 0.28, 0, PL + 0.2 * k + 0.1), 'mid', bevel=0)
    for s in (-1, 1):
        tube(f'rail{s}', [(px - 0.8, s * (CW + GAP / 2), PL + 2.2), (px + 0.8, s * (CW + GAP / 2), PL + 2.2)], 0.03, 'mid', joints=False)
        cyl(f'post{s}', 0.04, 1.0, (px - 0.8, s * (CW + GAP / 2), PL + 1.7), 'mid', verts=10)
    return end()
