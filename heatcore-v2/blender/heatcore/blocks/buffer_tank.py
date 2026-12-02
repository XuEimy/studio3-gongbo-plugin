"""区块 03b · 闭式蓄热罐（约 100 m³，情景假设）。

接在校园侧闭式回路上，不储存饮用水（避免军团菌风险）。热水在上、冷水在下自然分层：
罐顶一圈橙色、罐底一圈浅橙表示分层；一侧竖排温度测点。按约 4 小时 × 400 kW 的错峰量估算。
"""
import math
from ..common import begin, end, box, cyl, sphere, tube, ring

INFO = dict(id='buffer_tank', step='03', name='闭式蓄热罐', where='能源站内（建议）',
            size='Ø4.2 × 7.5 m · 约 100 m³（情景）', plan=(6.0, 6.0))

R, H, FZ = 2.1, 7.5, 0.5


def build(tag=None):
    root = begin('buffer_tank', tag)
    cyl('found', R + 0.6, FZ, (0, 0, FZ / 2), 'mid', verts=48)
    cyl('body', R, H, (0, 0, FZ + H / 2), 'clay', verts=64)
    sphere('roof', R, (0, 0, FZ + H), 'clay', scale=(1, 1, 0.22), seg=48)
    for k in range(1, 8):                                    # 保温外护板接缝
        cyl(f'seam{k}', R + 0.012, 0.04, (0, 0, FZ + k * H / 8), 'mid', verts=64)
    cyl('band.hot', R + 0.02, 0.45, (0, 0, FZ + H - 0.6), 'heat', verts=64)
    cyl('band.cool', R + 0.02, 0.45, (0, 0, FZ + 0.6), 'ret', verts=64)
    for k in range(6):                                       # 分层温度测点
        z = FZ + 0.9 + k * (H - 1.8) / 5
        cyl(f'tsensor{k}', 0.06, 0.18, (R + 0.09, 0, z), 'dark', rot=(0, math.pi / 2, 0), verts=12)
    tube('tsensor.conduit', [(R + 0.2, 0, FZ + 0.9), (R + 0.2, 0, FZ + H - 0.9)], 0.025, 'dark', joints=False)
    # 爬梯 + 护笼 + 罐顶平台
    a = math.radians(200)
    lx, ly = (R + 0.25) * math.cos(a), (R + 0.25) * math.sin(a)
    tx, ty = -math.sin(a), math.cos(a)
    for s in (-0.22, 0.22):
        tube(f'ladder{s}', [(lx + tx * s, ly + ty * s, FZ), (lx + tx * s, ly + ty * s, FZ + H + 0.3)], 0.025, 'mid', joints=False)
    for k in range(int(H / 0.3)):
        z = FZ + 0.3 + k * 0.3
        tube(f'rung{k}', [(lx - tx * 0.22, ly - ty * 0.22, z), (lx + tx * 0.22, ly + ty * 0.22, z)], 0.015, 'mid', joints=False)
    for k in range(int((H - 2.2) / 0.9)):
        z = FZ + 2.4 + k * 0.9
        ring(f'cage{k}', 0.45, (lx + math.cos(a) * 0.3, ly + math.sin(a) * 0.3, z), 'mid', tube_r=0.015, n=20)
    ring('roof.rail', R - 0.15, (0, 0, FZ + H + 0.95), 'mid', tube_r=0.03, n=48)
    for k in range(12):
        b = 2 * math.pi * k / 12
        cyl(f'roof.post{k}', 0.025, 0.6, ((R - 0.15) * math.cos(b), (R - 0.15) * math.sin(b), FZ + H + 0.65), 'mid', verts=8)
    cyl('vent', 0.15, 0.6, (0, 0, FZ + H + 0.6), 'mid', verts=16)
    # 接管：上部热水经外侧立管引到地面（橙），下部冷水口（浅橙）；末端法兰，由站内管线接出
    tube('nozzle.hot', [(0, -R, FZ + H - 0.8), (0, -R - 0.9, FZ + H - 0.8), (0, -R - 0.9, 1.0), (0, -R - 1.6, 1.0)], 0.16, 'heat')
    tube('nozzle.cool', [(0.6, -R, FZ + 0.8), (0.6, -R - 1.6, FZ + 0.8)], 0.15, 'ret')
    for k, (x, z) in enumerate(((0, 1.0), (0.6, FZ + 0.8))):
        ring(f'flange{k}', 0.2, (x, -R - 1.55, z), 'mid', tube_r=0.04, rot=(math.pi / 2, 0, 0), n=20)
    for k in range(3):                                       # 立管管卡
        ring(f'clamp{k}', 0.2, (0, -R - 0.9, FZ + 2.0 + k * 1.8), 'mid', tube_r=0.03, n=16)
    box('nameplate', (1.6, 0.05, 0.6), (0, -R - 0.03, FZ + H / 2), 'dark', bevel=0, rot=(0, 0, 0))
    return end()
