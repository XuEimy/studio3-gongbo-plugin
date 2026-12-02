"""区块 05/06 的载体 · 秋谷苑餐厅（二食堂）。

轮廓直接取自 OSM（way/263927455/0），本地原点放在轮廓形心，总装时按真实坐标摆放。
高度 15 m 是 OSM 数据里的类型估算（非实测），按 3 层 × 5 m 处理。
立面：每层窗带 + 竖梃，楼层线脚，女儿墙；首层南向入口雨棚；东墙设备间门（热水预热接入处）。
屋面：空调机组、厨房排风机、风管、天窗——均为示意，不代表实际屋面设备。
"""
import math
from ..common import begin, end, box, cyl, prism, edges, along, footprint, centroid

INFO = dict(id='canteen', step='05·06', name='秋谷苑餐厅（二食堂）', where='OSM 真实轮廓 way/263927455/0',
            size='约 56 × 48 m，高 15 m（估算）', plan=None)

OSM_ID = 'way/263927455/0'
HEIGHT, FLOORS = 15.0, 3


def outline():
    pts = footprint(OSM_ID)
    cx, cy = centroid(pts)
    return [(x - cx, y - cy) for x, y in pts], (cx, cy)


def build():
    root = begin('canteen')
    pts, _ = outline()
    fh = HEIGHT / FLOORS
    prism('shell', pts, 0, HEIGHT, 'clay')
    es = edges(pts)
    for i, e in enumerate(es):
        L = e['L']
        mid = along(e, L / 2)
        if L >= 3.0:
            for f in range(FLOORS):
                wh = 3.0 if f == 0 else 2.2                    # 首层更高的通透窗
                zc = f * fh + (0.4 + wh / 2 if f == 0 else 1.2 + wh / 2)
                wl = L - 1.2
                c = along(e, L / 2, 0.04)
                box(f'e{i}.win{f}', (wl, 0.1, wh), (c[0], c[1], zc), 'window', bevel=0, rot=(0, 0, e['ang']))
                n = max(1, int(wl / 1.6))
                for k in range(n + 1):
                    t = 0.6 + k * wl / n
                    p = along(e, t, 0.08)
                    box(f'e{i}.mul{f}.{k}', (0.1, 0.1, wh), (p[0], p[1], zc), 'clay', bevel=0, rot=(0, 0, e['ang']))
            for f in range(1, FLOORS):                          # 楼层线脚
                c = along(e, L / 2, 0.12)
                box(f'e{i}.band{f}', (L + 0.2, 0.3, 0.35), (c[0], c[1], f * fh), 'clay', bevel=0.02, rot=(0, 0, e['ang']))
        c = along(e, L / 2, -0.12)                              # 女儿墙
        box(f'e{i}.parapet', (L + 0.25, 0.25, 1.0), (c[0], c[1], HEIGHT + 0.5), 'clay', bevel=0.02, rot=(0, 0, e['ang']))
    # 入口雨棚：朝南（外法线 y 最负）且较长的一边
    south = max(es, key=lambda e: -e['n'][1] * e['L'])
    w = min(10.0, south['L'] - 2)
    c = along(south, south['L'] / 2, 1.6)
    box('canopy', (w, 3.2, 0.3), (c[0], c[1], 4.2), 'clay', bevel=0.04, rot=(0, 0, south['ang']))
    for s in (-1, 1):
        p = along(south, south['L'] / 2 + s * (w / 2 - 0.6), 2.8)
        cyl(f'canopy.col{s}', 0.12, 4.05, (p[0], p[1], 2.03), 'clay', verts=16)
    # 东墙设备间门：外法线 x 最大的一边（朝向算力模块）
    east = max(es, key=lambda e: e['n'][0] * min(e['L'], 20))
    p = along(east, east['L'] / 2, 0.06)
    box('plantroom.door', (2.4, 0.12, 2.8), (p[0], p[1], 1.4), 'mid', bevel=0.01, rot=(0, 0, east['ang']))
    for k in range(5):
        p = along(east, east['L'] / 2, 0.1)
        box(f'plantroom.lv{k}', (2.0, 0.06, 0.04), (p[0], p[1], 3.3 + k * 0.12), 'dark', bevel=0, rot=(0, 0, east['ang']))
    # 屋面设备（示意）
    R = HEIGHT
    for k, (x, y) in enumerate(((-8, 6), (-8, 1))):
        box(f'ahu{k}', (6.0, 2.4, 1.8), (x, y, R + 0.9), 'clay', bevel=0.05)
        for v in range(8):
            box(f'ahu{k}.lv{v}', (0.05, 2.0, 1.2), (x - 2.0 + v * 0.55, y, R + 0.95), 'dark', bevel=0)
    for k, (x, y) in enumerate(((6, -6), (9, -6), (12, -6))):
        cyl(f'exhaust{k}', 0.55, 1.0, (x, y, R + 0.5), 'clay', verts=28)
        cyl(f'exhaust{k}.cap', 0.75, 0.12, (x, y, R + 1.25), 'mid', verts=28)
        cyl(f'exhaust{k}.neck', 0.3, 0.2, (x, y, R + 1.1), 'dark', verts=20)
    box('duct', (9.0, 0.9, 0.7), (9, -3.8, R + 0.35), 'mid', bevel=0.03)
    box('skylight', (10.0, 4.0, 0.5), (2, 7, R + 0.25), 'window', bevel=0.05)
    box('skylight.frame', (10.4, 4.4, 0.2), (2, 7, R + 0.1), 'clay', bevel=0.03)
    return end()
