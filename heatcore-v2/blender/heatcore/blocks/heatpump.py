"""区块 03c · 热泵提温机房（情景假设）。

把 ~45℃ 的余热水再提温到 60~65℃，可直接满足生活热水终温（≥60℃ 防军团菌）、
冬季补足宿舍热水与公共区采暖缺口。机房内为水源热泵机组，本模型只做外壳：
大面积进排风百叶、卷帘设备门、屋面排风机与冷凝器、侧面进出水管（橙 = 提温后热水）。
"""
import math
from ..common import begin, end, box, cyl, tube, ring

INFO = dict(id='heatpump', step='03', name='热泵提温机房', where='能源站内（建议）',
            size='14 × 9 × 5.5 m', plan=(15.0, 10.0))

L, W, H, PZ = 14.0, 9.0, 5.5, 0.4


def build(tag=None):
    root = begin('heatpump', tag)
    box('plinth', (L + 0.8, W + 0.8, PZ), (0, 0, PZ / 2), 'mid', bevel=0.05)
    box('body', (L, W, H), (0, 0, PZ + H / 2), 'clay', bevel=0.06)
    box('parapet', (L + 0.3, W + 0.3, 0.5), (0, 0, PZ + H + 0.25), 'clay', bevel=0.04)
    box('roof', (L - 0.3, W - 0.3, 0.1), (0, 0, PZ + H + 0.3), 'mid', bevel=0)
    fy = -W / 2 - 0.02
    # 正面：卷帘门 + 两组大百叶 + 门牌 + 状态灯
    box('door', (4.0, 0.08, 4.2), (-3.5, fy, PZ + 2.1), 'mid', bevel=0.02)
    for k in range(14):
        box(f'door.slat{k}', (3.9, 0.04, 0.05), (-3.5, fy - 0.05, PZ + 0.3 + k * 0.28), 'dark', bevel=0)
    for j, x in enumerate((2.0, 5.0)):
        box(f'louver{j}', (2.4, 0.08, 2.4), (x, fy, PZ + 3.2), 'dark', bevel=0.01)
        for k in range(9):
            box(f'louver{j}.b{k}', (2.3, 0.1, 0.05), (x, fy - 0.04, PZ + 2.15 + k * 0.26), 'mid', bevel=0)
    box('sign', (2.2, 0.05, 0.5), (-3.5, fy - 0.03, PZ + 4.8), 'clay', bevel=0)
    box('sign.bar', (2.0, 0.06, 0.08), (-3.5, fy - 0.05, PZ + 4.65), 'heat', bevel=0)
    box('led', (1.0, 0.04, 0.08), (3.5, fy - 0.03, PZ + 4.9), 'elec', bevel=0)
    # 侧面：竖向百叶带
    for s in (-1, 1):
        for k in range(18):
            box(f'side{s}.lv{k}', (0.08, 0.06, 3.2), (s * (L / 2 + 0.03), -W / 2 + 0.8 + k * 0.42, PZ + 2.6), 'dark', bevel=0)
    # 屋面：三台排风机 + 两台冷凝/辅助机组
    for k, x in enumerate((-4.5, 0.0, 4.5)):
        cyl(f'fan{k}', 0.8, 0.9, (x, 2.0, PZ + H + 0.75), 'clay', verts=32)
        cyl(f'fan{k}.hole', 0.7, 0.05, (x, 2.0, PZ + H + 1.22), 'dark', verts=32)
        ring(f'fan{k}.guard', 0.55, (x, 2.0, PZ + H + 1.28), 'mid', tube_r=0.02, n=28)
    for k, x in enumerate((-3.0, 3.0)):
        box(f'cond{k}', (4.0, 1.8, 1.6), (x, -2.2, PZ + H + 1.1), 'clay', bevel=0.05)
        for v in range(10):
            box(f'cond{k}.fin{v}', (0.05, 1.82, 1.2), (x - 1.8 + v * 0.4, -2.2, PZ + H + 1.1), 'dark', bevel=0)
    # 侧面进出水（-x 侧进 45℃ 余热，+x 侧出 60℃+ 热水）
    tube('in.hot', [(-L / 2 - 2.0, 1.5, 1.2), (-L / 2, 1.5, 1.2)], 0.22, 'heat', joints=False)
    tube('in.ret', [(-L / 2 - 2.0, 2.6, 1.0), (-L / 2, 2.6, 1.0)], 0.2, 'ret', joints=False)
    tube('out.hot', [(L / 2, 1.5, 3.0), (L / 2 + 1.2, 1.5, 3.0), (L / 2 + 1.2, 1.5, 1.2), (L / 2 + 2.0, 1.5, 1.2)], 0.24, 'heat')
    for k, y in enumerate((0.5, 2.5)):
        ring(f'out.band{k}', 0.27, (L / 2 + 1.2, 1.5, 2.0 + k * 0.4), 'heat', tube_r=0.03)
    return end()
