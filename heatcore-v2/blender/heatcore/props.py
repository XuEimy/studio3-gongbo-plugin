"""站场道具（让场景“有人在用”）：工人、工程车、叉车、托盘、锥桶、油桶、备用管材、门卫亭、
监控、消火栓、灭火器箱、屋面光伏、气象杆、警示牌。全部真实尺寸，坐标为工博A 本地坐标。"""
import math
from mathutils import Vector
from .real import RMATS, T

RMATS.update({
    'r_hivis':  ('#FF7A1A', 0.0, 0.6),
    'r_skin':   ('#C99272', 0.0, 0.6),
    'r_navy':   ('#2E3A4F', 0.0, 0.7),
    'r_wood':   ('#A9825A', 0.0, 0.85),
    'r_carton': ('#C8A06E', 0.0, 0.85),
    'r_cone':   ('#F26A1B', 0.0, 0.5),
    'r_white':  ('#F2F2F0', 0.0, 0.35),
    'r_pv':     ('#1F2D44', 0.3, 0.18),
    'r_tire':   ('#1C1D1F', 0.0, 0.8),
})


def lathe(g, m, prof, c, seg=16):
    """绕竖轴旋转的轮廓（锥桶、消火栓、人头）。prof: [(半径, 高度)…]"""
    c = Vector(c)
    pts = [c + Vector((0, 0, z)) for r, z in prof]
    g.sweep(m, pts, 0, seg, True, True, radii=[max(1e-3, r) for r, z in prof])


def place(g, loc, rz=0.0):
    prev = g.M
    g.M = prev @ T(loc, (0, 0, rz))
    return prev


def worker(g, loc, rz=0.0, pose=0):
    """工人：深色工装裤 + 橙色反光背心 + 白色安全帽，身高约 1.75 m。"""
    prev = place(g, loc, rz)
    for s in (-1, 1):
        lean = 0.08 * s if pose == 1 else 0
        g.box('r_navy', (0.16, 0.14, 0.86), (lean, s * 0.1, 0.43))
        g.box('r_dark', (0.26, 0.12, 0.08), (lean + 0.04, s * 0.1, 0.04))
    g.box('r_navy', (0.24, 0.38, 0.2), (0, 0, 0.92))
    g.box('r_hivis', (0.26, 0.42, 0.52), (0, 0, 1.25))
    g.box('r_white', (0.265, 0.425, 0.04), (0, 0, 1.12))
    g.box('r_white', (0.265, 0.425, 0.04), (0, 0, 1.3))
    for s in (-1, 1):
        if pose == 2 and s > 0:                                   # 抬手指向设备
            g.box('r_hivis', (0.5, 0.11, 0.11), (0.22, s * 0.26, 1.42), rot=(0, -0.25, 0))
            g.box('r_skin', (0.1, 0.08, 0.08), (0.5, s * 0.26, 1.5))
        else:
            g.box('r_hivis', (0.11, 0.11, 0.5), (0, s * 0.27, 1.22))
            g.box('r_skin', (0.08, 0.08, 0.1), (0, s * 0.27, 0.92))
    g.box('r_skin', (0.08, 0.08, 0.08), (0, 0, 1.55))
    lathe(g, 'r_skin', [(0.0, 1.57), (0.08, 1.6), (0.1, 1.67), (0.09, 1.75), (0.0, 1.79)], (0, 0, 0), seg=12)
    lathe(g, 'r_white', [(0.14, 1.72), (0.125, 1.74), (0.11, 1.8), (0.06, 1.84), (0.0, 1.85)], (0, 0, 0), seg=14)
    g.M = prev


def van(g, loc, rz=0.0):
    """厢式工程车（白车身 + 橙色腰线），5.4 × 2.0 × 2.3 m。"""
    prev = place(g, loc, rz)
    side = [(-2.7, 0.35), (2.7, 0.35), (2.7, 0.95), (2.55, 1.25), (1.9, 2.25), (-2.7, 2.3)]
    prev2 = g.M
    g.M = prev2 @ T((0, 1.0, 0), (math.pi / 2, 0, 0))
    g.poly('r_white', [(x, z) for x, z in side], 0, 2.0)
    g.M = prev2
    g.box('r_pv', (0.02, 1.7, 0.75), (2.22, 0, 1.75), rot=(0, -0.95, 0))              # 前挡风
    for s in (-1, 1):
        g.box('r_pv', (0.9, 0.02, 0.55), (1.45, s * 1.005, 1.75))                       # 车门窗
        g.box('r_hivis', (5.2, 0.015, 0.14), (-0.1, s * 1.008, 1.05))
        g.box('r_dark', (0.02, 0.01, 1.2), (0.8, s * 1.006, 1.2))
        for x in (-1.75, 1.75):
            g.cyl('r_tire', 0.36, 0.26, (x, s * 0.88, 0.36), (0, 1, 0), seg=18)
            g.cyl('r_galv', 0.2, 0.27, (x, s * 0.88, 0.36), (0, 1, 0), seg=12)
    g.box('r_dark', (0.06, 1.9, 0.25), (2.72, 0, 0.62))                                 # 前保险杠
    g.box('r_dark', (0.06, 1.9, 0.18), (-2.72, 0, 0.5))
    for s in (-1, 1):
        g.box('r_light', (0.03, 0.25, 0.12), (2.7, s * 0.7, 0.95))
        g.box('r_red', (0.03, 0.12, 0.35), (-2.71, s * 0.86, 1.2))
    g.box('r_galv', (2.6, 1.4, 0.05), (-1.0, 0, 2.38))                                  # 车顶行李架
    for k in range(4):
        g.sweep('r_alu', [(-2.2 + k * 0.4, -0.6, 2.45), (-2.2 + k * 0.4, 0.6, 2.45)], 0.04, 8)  # 车顶备用管
    g.M = prev


def forklift(g, loc, rz=0.0):
    prev = place(g, loc, rz)
    g.box('r_yellow', (1.9, 1.05, 0.7), (0, 0, 0.6))
    g.box('r_dark', (0.6, 1.05, 0.75), (-0.75, 0, 0.75))                                 # 配重
    g.box('r_dark', (0.45, 0.45, 0.1), (0.0, 0, 1.05))
    g.box('r_dark', (0.1, 0.45, 0.5), (-0.22, 0, 1.3))
    for s in (-1, 1):
        g.box('r_dark', (0.06, 0.06, 1.25), (0.55, s * 0.45, 1.6))                     # 护顶架
        g.box('r_dark', (0.06, 0.06, 1.25), (-0.5, s * 0.45, 1.6))
        g.box('r_steel', (0.08, 0.12, 2.3), (1.05, s * 0.3, 1.2))                       # 门架
        g.box('r_steel', (1.1, 0.12, 0.05), (1.65, s * 0.25, 0.12))                     # 货叉
        g.box('r_steel', (0.05, 0.12, 0.6), (1.12, s * 0.25, 0.4))
        for x, r in ((0.6, 0.3), (-0.6, 0.25)):
            g.cyl('r_tire', r, 0.22, (x, s * 0.5, r), (0, 1, 0), seg=16)
    g.box('r_dark', (1.1, 1.0, 0.05), (0, 0, 2.23))
    g.box('r_steel', (0.1, 0.8, 0.12), (1.05, 0, 0.9))
    g.M = prev


def pallet(g, loc, rz=0.0, h=3):
    prev = place(g, loc, rz)
    for x in (-0.55, 0.0, 0.55):
        g.box('r_wood', (0.1, 1.0, 0.1), (x, 0, 0.05))
    for k in range(5):
        g.box('r_wood', (1.2, 0.12, 0.025), (0, -0.44 + k * 0.22, 0.115))
    for i in range(h):
        for a in (-0.29, 0.29):
            for b in (-0.24, 0.24):
                g.box('r_carton', (0.56, 0.46, 0.34), (a, b, 0.3 + i * 0.35))
    g.M = prev


def cone(g, loc):
    x, y = loc[:2]
    g.box('r_dark', (0.38, 0.38, 0.04), (x, y, loc[2] + 0.02))
    lathe(g, 'r_cone', [(0.15, loc[2] + 0.04), (0.11, loc[2] + 0.3), (0.05, loc[2] + 0.62), (0.02, loc[2] + 0.7)], (x, y, 0), seg=14)
    g.cyl('r_white', 0.095, 0.1, (x, y, loc[2] + 0.42), seg=14, caps=False, r2=0.08)


def drum(g, loc, m='r_blue'):
    x, y, z = loc
    g.cyl(m, 0.29, 0.88, (x, y, z + 0.44), seg=20)
    for zz in (0.02, 0.3, 0.58, 0.86):
        g.torus(m, 0.29, 0.012, (x, y, z + zz), seg=20, tseg=4)
    g.cyl('r_steel', 0.03, 0.02, (x + 0.15, y, z + 0.885), seg=8)


def pipe_stack(g, loc, rz=0.0, n=(4, 3), L=6.0, r=0.11):
    prev = place(g, loc, rz)
    for x in (-L / 2 + 0.6, L / 2 - 0.6):
        g.box('r_wood', (0.15, 1.3, 0.15), (x, 0, 0.075))
    rows = n
    for i in range(rows[0]):
        g.cyl('r_grey', r, L, (0, -0.33 + i * 0.22, 0.15 + r), (1, 0, 0), seg=14)
    for i in range(rows[1]):
        g.cyl('r_grey', r, L, (0, -0.22 + i * 0.22, 0.15 + r + 0.19), (1, 0, 0), seg=14)
    for s in (-1, 1):
        g.box('r_wood', (0.08, 0.1, 0.55), (s * (L / 2 - 0.6), -0.55, 0.42))
        g.box('r_wood', (0.08, 0.1, 0.55), (s * (L / 2 - 0.6), 0.55, 0.42))
    g.M = prev


def booth(g, loc, rz=0.0):
    """门卫亭 3.0 × 2.4 × 2.7 m：窗带、门、空调外机、挑檐。"""
    prev = place(g, loc, rz)
    g.box('r_concrete', (3.3, 2.7, 0.2), (0, 0, 0.1))
    g.box('r_paint', (3.0, 2.4, 2.5), (0, 0, 1.45))
    g.box('r_grey', (3.5, 2.9, 0.12), (0, 0, 2.76))
    for s in (-1, 1):
        g.box('r_pv', (2.4, 0.03, 0.9), (0, s * 1.21, 1.75))
        g.box('r_pv', (0.03, 1.8, 0.9), (s * 1.51, 0, 1.75)) if s < 0 else None
    g.box('r_grey', (0.03, 0.9, 2.0), (1.51, 0.5, 1.2))
    g.box('r_steel', (0.05, 0.03, 0.15), (1.53, 0.85, 1.2))
    g.box('r_white', (0.3, 0.8, 0.55), (0.2, -1.4, 0.6))
    g.cyl('r_dark', 0.2, 0.01, (0.2, -1.555, 0.6), (0, 1, 0), seg=16)
    g.box('r_sign', (1.2, 0.02, 0.3), (0, 1.22, 2.45))
    g.box('r_red', (1.2, 0.025, 0.06), (0, 1.225, 2.3))
    for k in (-1, 1):                                                                    # 道闸
        pass
    g.M = prev


def barrier(g, loc, rz=0.0, L=5.0):
    prev = place(g, loc, rz)
    g.box('r_paint', (0.35, 0.35, 1.0), (0, 0, 0.5))
    g.box('r_red', (0.36, 0.36, 0.08), (0, 0, 0.75))
    for k in range(10):
        g.box('r_red' if k % 2 == 0 else 'r_white', (L / 10, 0.06, 0.08), (0.2 + (k + 0.5) * L / 10, 0, 0.95))
    g.M = prev


def cctv(g, pos, face):
    x, y, z = pos
    a = math.atan2(face[1], face[0])
    g.box('r_white', (0.32, 0.12, 0.12), (x + math.cos(a) * 0.25, y + math.sin(a) * 0.25, z), rot=(0, 0.3, a))
    g.box('r_galv', (0.25, 0.04, 0.04), (x + math.cos(a) * 0.1, y + math.sin(a) * 0.1, z + 0.08), rot=(0, 0, a))


def hydrant(g, loc):
    x, y, z = loc
    lathe(g, 'r_red', [(0.16, z), (0.12, z + 0.06), (0.1, z + 0.2), (0.1, z + 0.75), (0.12, z + 0.8), (0.08, z + 0.95), (0.0, z + 1.0)], (x, y, 0), seg=16)
    for a in (0, math.pi):
        g.cyl('r_red', 0.05, 0.14, (x + math.cos(a) * 0.15, y + math.sin(a) * 0.15, z + 0.55), (math.cos(a), math.sin(a), 0), seg=10)


def extinguisher(g, loc, rz=0.0):
    prev = place(g, loc, rz)
    g.box('r_red', (0.6, 0.3, 0.05), (0, 0, 0.05))
    for x in (-0.15, 0.15):
        g.cyl('r_red', 0.08, 0.55, (x, 0, 0.35), seg=14)
        g.cyl('r_dark', 0.03, 0.08, (x, 0, 0.66), seg=8)
    g.box('r_red', (0.6, 0.04, 0.9), (0, 0.15, 0.5))
    g.box('r_sign', (0.4, 0.01, 0.25), (0, 0.13, 0.85))
    g.M = prev


def pv_rows(g, x0, x1, ys, z, tilt=20):
    """屋面光伏：每排一列 1.0 m 宽组件，向南倾斜，铝支架。"""
    t = math.radians(tilt)
    for y in ys:
        L = x1 - x0
        g.box('r_pv', (L, 1.0, 0.035), ((x0 + x1) / 2, y, z + 0.35), rot=(-t, 0, 0))
        n = int(L / 1.0)
        for k in range(1, n):
            g.box('r_alu', (0.012, 1.0, 0.04), (x0 + k * L / n, y, z + 0.352), rot=(-t, 0, 0))
        for x in (x0 + 0.3, (x0 + x1) / 2, x1 - 0.3):
            g.box('r_alu', (0.04, 0.04, 0.55), (x, y + 0.35, z + 0.27))
            g.box('r_alu', (0.04, 0.04, 0.2), (x, y - 0.4, z + 0.1))


def weather_mast(g, loc):
    x, y, z = loc
    g.sweep('r_galv', [(x, y, z), (x, y, z + 3.0)], 0.04, 8)
    g.sweep('r_galv', [(x - 0.4, y, z + 2.9), (x + 0.4, y, z + 2.9)], 0.015, 6)
    for s in (-1, 1):
        lathe(g, 'r_white', [(0.0, z + 2.9), (0.05, z + 2.95), (0.0, z + 3.05)], (x + s * 0.4, y, 0), seg=10)
    g.box('r_white', (0.25, 0.15, 0.3), (x, y + 0.08, z + 1.6))
    g.box('r_pv', (0.6, 0.03, 0.4), (x, y - 0.08, z + 2.2), rot=(-0.6, 0, 0))


def warn_sign(g, loc, rz=0.0, m='r_yellow'):
    prev = place(g, loc, rz)
    g.box('r_sign', (0.5, 0.02, 0.4), (0, 0, 0))
    prev2 = g.M
    g.M = prev2 @ T((0, -0.012, 0.03), (math.pi / 2, 0, 0))
    g.poly(m, [(-0.13, -0.11), (0.13, -0.11), (0.0, 0.12)], 0, 0.004)
    g.M = prev2
    g.box('r_red', (0.5, 0.022, 0.07), (0, 0, -0.165))
    g.M = prev


def station_props(g, sid, zat=lambda x, y: 0.0):
    """各站道具（站局部坐标）。zat(x, y) 给出该处地面高度（设备基础上 / 草地上）。"""
    Z = lambda x, y: zat(x, y)
    if sid == 'A':                                                     # 工博A（站局部坐标 = 世界坐标 / 1.25）
        van(g, (-2.0, -24.0, Z(-2.0, -24.0)), math.pi / 2)
        forklift(g, (13.2, 20.0, Z(13.2, 20.0)), 0.4)
        for k, (x, y) in enumerate(((14.8, 18.88), (14.8, 17.6))):
            pallet(g, (x, y, Z(x, y)), 0.05 * k, h=2 + k % 2)
        for (x, y, rz, pose) in ((*(6.4, -24.0), math.pi / 2, 2), (*(6.96, -23.2), -math.pi / 2, 0), (*(26.4, -26.0), 0.0, 2),
                                 (*(17.04, -1.6), math.pi, 1), (*(8.8, 13.6), 0.3, 0), (*(13.6, 24.4), 0.0, 2)):
            worker(g, (x, y, Z(x, y)), rz, pose)
        for x, y in ((15.52, -7.2), (17.28, -7.2), (15.52, -5.2), (17.28, -5.2)):
            cone(g, (x, y, Z(x, y)))
        for x, y, m in ((*(15.12, 7.2), 'r_blue'), (*(15.12, 6.64), 'r_blue'), (*(14.56, 6.92), 'r_grey')):
            drum(g, (x, y, Z(x, y)), m)
        hydrant(g, (-2.24, 5.6, Z(-2.24, 5.6)))
        extinguisher(g, (13.04, -7.2, Z(13.04, -7.2)), math.pi / 2); extinguisher(g, (24.8, -15.6, Z(24.8, -15.6)), 0.0)
        hp = Vector((6.4, 3.2, 0.15 + 6.05))
        pv_rows(g, hp.x - 6.3, hp.x + 1.2, (hp.y - 3.4, hp.y - 1.9, hp.y - 0.4), hp.z)
        weather_mast(g, (hp.x - 5.5, hp.y + 3.4, hp.z))
    elif sid == 'B':
        van(g, (-14.0, 4.0, Z(-14.0, 4.0)), 0.0)
        for (x, y, rz, pose) in ((5.0, 8.5, math.pi, 2), (27.5, 9.0, -math.pi / 2, 0), (-6.0, 15.5, 0.4, 2)):
            worker(g, (x, y, Z(x, y)), rz, pose)
        for x, y in ((24.0, 11.0), (24.0, 13.0), (27.2, 11.0), (27.2, 13.0)):
            cone(g, (x, y, Z(x, y)))
        pipe_stack(g, (-14.0, -6.0, Z(-14.0, -6.0)), 0.3, n=(3, 2))
        pallet(g, (31.0, -3.0, Z(31.0, -3.0)), 0.2)
        hydrant(g, (-24.0, 10.0, Z(-24.0, 10.0)))
        extinguisher(g, (-8.0, 7.0, Z(-8.0, 7.0)), 0.0)
        drum(g, (13.0, 15.0, Z(13.0, 15.0)), 'r_blue'); drum(g, (13.6, 15.0, Z(13.6, 15.0)), 'r_blue')
    elif sid == 'C':
        van(g, (-36.0, 9.0, Z(-36.0, 9.0)), math.pi / 2)
        for (x, y, rz, pose) in ((-8.0, 11.5, math.pi, 2), (-14.0, 21.0, 0.0, 0), (21.0, 12.0, math.pi / 2, 1)):
            worker(g, (x, y, Z(x, y)), rz, pose)
        forklift(g, (8.0, -1.0, Z(8.0, -1.0)), 0.6)
        pallet(g, (5.5, -2.0, Z(5.5, -2.0)), 0.0, h=2)
        for x, y in ((-10.0, 16.5), (-6.0, 16.5), (-10.0, 19.5), (-6.0, 19.5)):
            cone(g, (x, y, Z(x, y)))
        hydrant(g, (-32.0, 14.0, Z(-32.0, 14.0)))
        extinguisher(g, (-22.0, 2.0, Z(-22.0, 2.0)), math.pi)
