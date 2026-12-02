"""全系统配套基础设施（真实构造、真实尺寸，坐标为各自局部坐标，由 station_real.yard / site 摆放）：

  电    10 kV 开闭所（switchgear）、储能电池舱（bess）、光伏车棚（pv_canopy）
  热网  中继泵站（pumpstation）、定压补水及水处理（makeup）
  储热  跨季节地埋管储热机房（btes_plant）——钻孔群本身在运动场下，由 site 画示踪
  运维  能源管理中心（emc）：两层玻璃小楼，数字孪生调度大屏，屋面光伏
"""
import math
from mathutils import Vector
from .common import begin, end
from .real import Geo, T, RMATS, pipe, flange, valve, railing, louver, corrugated, fan_guard, h_beam, rounded

RMATS.update({
    'r_wall':   ('#ECE8E0', 0.0, 0.85),   # 涂料外墙
    'r_bess':   ('#2FAE66', 0.0, 0.4),    # 储能识别色带
    'r_screen': ('#1D3B6E', 0.2, 0.2),    # 调度大屏
    'r_frp':    ('#3E7CC4', 0.0, 0.3),    # 玻璃钢软化罐
})
PR = 0.084


def _flush(g, gs, name):
    g.flush(name + '.body', bevel=0.012)
    gs.flush(name + '.detail')


def _sign(gs, c, normal, w=0.6, h=0.4, band='heat'):
    o = Vector(normal).normalized(); ang = math.atan2(o.y, o.x) + math.pi / 2
    gs.box('r_sign', (w, 0.02, h), Vector(c), rot=(0, 0, ang))
    gs.box(band, (w, 0.025, h * 0.22), Vector(c) + Vector((0, 0, h * 0.39)), rot=(0, 0, ang))


def _warn(gs, c, normal):
    o = Vector(normal).normalized(); ang = math.atan2(o.y, o.x) - math.pi / 2
    prev = gs.M
    gs.M = prev @ T(Vector(c) + o * 0.012, (math.pi / 2, 0, ang))
    gs.poly('r_yellow', [(-0.12, -0.1), (0.12, -0.1), (0.0, 0.11)], 0, 0.005)
    gs.M = prev


# ---------------- 储能电池舱（20 尺） ----------------
def bess(tag=None):
    root = begin('bess', tag)
    g, gs = Geo(), Geo()
    L, W, H = 6.06, 2.44, 2.9
    hx, hy = L / 2, W / 2
    g.box('r_concrete', (L + 0.8, W + 0.8, 0.3), (0, 0, 0.15))
    z0 = 0.3
    for s in (-1, 1):
        corrugated(g, 'r_paint', (-hx + 0.16, s * (hy - 0.04)), (hx - 0.16, s * (hy - 0.04)), z0 + 0.16, z0 + H - 0.12, out=-s)
        g.box('r_paint', (L, 0.16, 0.16), (0, s * (hy - 0.08), z0 + 0.08))
        g.box('r_paint', (L, 0.1, 0.12), (0, s * (hy - 0.05), z0 + H - 0.06))
        gs.box('r_bess', (L - 0.4, 0.006, 0.08), (0, s * (hy + 0.001), z0 + H - 0.06))
        for k, x in enumerate((-1.6, 0.0, 1.6)):                           # 侧开检修门
            gs.box('r_paint', (1.2, 0.04, 2.3), (x, s * (hy + 0.02), z0 + 1.35))
            gs.box('r_dark', (0.01, 0.045, 2.3), (x, s * (hy + 0.021), z0 + 1.35))
            gs.box('r_steel', (0.03, 0.05, 0.2), (x + 0.12, s * (hy + 0.05), z0 + 1.3))
        _warn(gs, (-2.4, s * (hy + 0.04), z0 + 2.2), (0, s, 0))
    for x in (-1, 1):
        for s in (-1, 1):
            g.box('r_paint', (0.16, 0.16, H - 0.24), (x * (hx - 0.08), s * (hy - 0.08), z0 + H / 2))
    g.box('r_paint', (0.04, W - 0.3, H - 0.3), (-hx + 0.02, 0, z0 + H / 2))
    g.box('r_paint', (0.04, W - 0.3, H - 0.3), (hx - 0.02, 0, z0 + H / 2))
    g.box('r_paint', (L - 0.2, W - 0.2, 0.03), (0, 0, z0 + H - 0.03))
    for yy in (-0.6, 0.6):                                                   # 端部两台工业空调
        gs.box('r_white', (0.38, 0.95, 1.25), (hx + 0.2, yy, z0 + 1.35))
        gs.torus('r_dark', 0.3, 0.01, (hx + 0.395, yy, z0 + 1.55), (1, 0, 0), seg=20, tseg=4)
        gs.torus('r_dark', 0.16, 0.008, (hx + 0.395, yy, z0 + 1.55), (1, 0, 0), seg=16, tseg=4)
        gs.cyl('r_dark', 0.31, 0.01, (hx + 0.39, yy, z0 + 1.55), (1, 0, 0), seg=20)
        louver(gs, (hx + 0.4, yy, z0 + 0.95), (1, 0, 0), 0.8, 0.4)
    gs.box('r_red', (0.12, 0.5, 0.6), (-hx - 0.07, -0.6, z0 + 1.4))           # 消防控制箱
    gs.box('r_grey', (0.12, 0.7, 0.9), (-hx - 0.07, 0.55, z0 + 1.2))          # 汇流柜
    gs.cyl('r_steel', 0.015, 1.6, (-hx + 0.3, hy - 0.3, z0 + H + 0.8), seg=6)  # 避雷针
    _flush(g, gs, 'bess')
    end()
    return root


# ---------------- 10 kV 开闭所 ----------------
def switchgear(tag=None):
    root = begin('switchgear', tag)
    g, gs = Geo(), Geo()
    L, W, H = 10.0, 5.6, 4.2
    hx, hy = L / 2, W / 2
    g.box('r_concrete', (L + 0.6, W + 0.6, 0.45), (0, 0, 0.225))
    g.box('r_wall', (L, W, H), (0, 0, 0.45 + H / 2))
    g.box('r_grey', (L + 0.1, W + 0.1, 0.35), (0, 0, 0.45 + H + 0.17))       # 女儿墙
    g.box('r_alu', (L + 0.2, W + 0.2, 0.06), (0, 0, 0.45 + H + 0.37))
    g.box('r_roof', (L - 0.3, W - 0.3, 0.04), (0, 0, 0.45 + H + 0.05))
    g.box('r_wall', (L + 0.04, W + 0.04, 0.5), (0, 0, 0.7))                  # 勒脚
    for k, x in enumerate((-2.6, 2.6)):                                        # 南墙两樘钢大门
        for d in (-0.6, 0.6):
            gs.box('r_grey', (1.15, 0.05, 2.6), (x + d, -hy - 0.03, 0.45 + 1.3))
        gs.box('r_dark', (0.012, 0.055, 2.6), (x, -hy - 0.031, 0.45 + 1.3))
        gs.box('r_grey', (2.6, 0.06, 0.12), (x, -hy - 0.03, 0.45 + 2.68))
        louver(gs, (x, -hy - 0.06, 0.45 + 2.2), (0, -1, 0), 1.6, 0.5)
        _warn(gs, (x + 0.75, -hy - 0.06, 0.45 + 1.8), (0, -1, 0))
        gs.box('r_grey', (2.8, 0.9, 0.08), (x, -hy - 0.45, 0.45 + 3.0))      # 雨棚
    _sign(gs, (0.0, -hy - 0.04, 0.45 + 3.3), (0, -1, 0), 1.2, 0.45, 'elec')
    for s in (-1, 1):                                                          # 东西墙高窗 + 防护格栅
        for y in (-1.4, 1.4):
            gs.box('r_glass', (0.04, 1.0, 0.6), (s * (hx + 0.01), y, 0.45 + 3.4))
            for k in range(5):
                gs.box('r_steel', (0.05, 0.02, 0.64), (s * (hx + 0.04), y - 0.4 + k * 0.2, 0.45 + 3.4))
        louver(gs, (s * (hx + 0.03), 0, 0.45 + 0.9), (s, 0, 0), 1.0, 0.5)
    for k in range(10):                                                        # 门前电缆沟盖板
        gs.box('r_galv', (0.48, 0.9, 0.03), (-hx + 0.5 + k * 1.0, -hy - 1.6, 0.03))
    gs.sweep('r_steel', [(hx - 0.4, hy - 0.4, 0.45 + H + 0.4), (hx - 0.4, hy - 0.4, 0.45 + H + 2.2)], 0.02, 6)
    for x in (-hx - 0.6, hx + 0.6):
        gs.cyl('r_yellow', 0.09, 1.0, (x, -hy - 0.6, 0.5), seg=14)
    _flush(g, gs, 'sw')
    end()
    return root


# ---------------- 能源管理中心 ----------------
def emc(tag=None):
    root = begin('emc', tag)
    g, gs = Geo(), Geo()
    L, W, H1 = 14.0, 8.0, 3.6
    hx, hy = L / 2, W / 2
    g.box('r_concrete', (L + 1.0, W + 1.0, 0.3), (0, 0, 0.15))
    for k in range(3):                                                         # 楼板 / 屋面板（白色）
        z = 0.3 + k * H1
        g.box('r_paint', (L + 0.6, W + 0.6, 0.35), (0, 0, z + 0.175))
    g.box('r_paint', (0.6, W, 2 * H1), (-hx + 0.3, 0, 0.3 + H1))             # 西侧实墙（楼梯间）
    for s in (-1, 1):                                                          # 南北玻璃幕墙 + 竖梃
        g.box('r_glass', (L - 0.8, 0.03, 2 * H1 - 0.4), (0.3, s * hy, 0.3 + H1))
        for i in range(15):
            gs.box('r_alu', (0.06, 0.12, 2 * H1), (-hx + 0.9 + i * (L - 1.2) / 14, s * (hy + 0.04), 0.3 + H1))
        for z in (0.3 + 1.2, 0.3 + H1 + 1.2):
            gs.box('r_alu', (L - 0.8, 0.1, 0.05), (0.3, s * (hy + 0.04), z))
    g.box('r_glass', (0.03, W - 0.4, 2 * H1 - 0.4), (hx, 0, 0.3 + H1))
    for k in range(7):
        gs.box('r_alu', (0.12, 0.06, 2 * H1), (hx + 0.04, -hy + 0.5 + k * (W - 1.0) / 6, 0.3 + H1))
    gs.box('r_screen', (0.08, 4.5, 1.8), (-hx + 0.7, 0, 0.3 + H1 + 0.6 + 1.5))  # 二层调度大屏
    for r in range(2):                                                         # 二层控制台
        gs.box('r_grey', (0.8, 5.0, 0.75), (-hx + 3.0 + r * 1.8, 0, 0.3 + H1 + 0.35 + 0.375))
        for k in range(4):
            gs.box('r_screen', (0.05, 0.55, 0.35), (-hx + 2.75 + r * 1.8, -1.8 + k * 1.2, 0.3 + H1 + 0.35 + 0.95))
    gs.box('r_paint', (3.0, 2.2, 0.15), (hx - 2.5, -hy - 1.1, 0.3 + 2.8))      # 入口雨棚
    for x in (hx - 3.8, hx - 1.2):
        gs.cyl('r_alu', 0.06, 2.8, (x, -hy - 2.0, 0.3 + 1.4), seg=10)
    _sign(gs, (hx - 2.5, -hy - 2.22, 0.3 + 3.05), (0, -1, 0), 2.4, 0.28, 'heat')
    zr = 0.3 + 2 * H1 + 0.35
    g.box('r_paint', (L + 0.6, 0.25, 0.9), (0, hy + 0.17, zr + 0.45))         # 女儿墙
    g.box('r_paint', (L + 0.6, 0.25, 0.9), (0, -hy - 0.17, zr + 0.45))
    t = math.radians(15)
    for row in range(3):                                                       # 屋面光伏
        y = -hy + 1.6 + row * 2.3
        gs.box('r_pv', (L - 3.0, 1.7, 0.035), (0.8, y, zr + 0.45), rot=(-t, 0, 0))
        for k in range(1, 6):
            gs.box('r_alu', (0.012, 1.7, 0.04), (0.8 - (L - 3.0) / 2 + k * (L - 3.0) / 6, y, zr + 0.452), rot=(-t, 0, 0))
    gs.box('r_white', (1.6, 1.2, 1.0), (-hx + 1.6, hy - 1.2, zr + 0.5))       # 屋面空调外机
    fan_guard(gs, (-hx + 1.6, hy - 1.2), 0.42, zr + 1.05)
    gs.sweep('r_galv', [(-hx + 0.8, -hy + 0.8, zr), (-hx + 0.8, -hy + 0.8, zr + 4.0)], 0.04, 8)   # 通信天线杆
    gs.box('r_white', (0.35, 0.08, 0.6), (-hx + 0.8, -hy + 0.9, zr + 3.4))
    gs.cyl('r_white', 0.3, 0.12, (-hx + 0.8, -hy + 0.75, zr + 2.6), (0, -1, 0), seg=16)
    _flush(g, gs, 'emc')
    end()
    return root


# ---------------- 中继泵站 ----------------
def pumpstation(tag=None):
    root = begin('pumpstation', tag)
    g, gs = Geo(), Geo()
    L, W, H = 6.4, 4.4, 3.8
    hx, hy = L / 2, W / 2
    g.box('r_concrete', (L + 0.4, W + 0.4, 0.3), (0, 0, 0.15))
    for a, b in (((-hx, -hy), (hx, -hy)), ((hx, -hy), (hx, hy)), ((hx, hy), (-hx, hy)), ((-hx, hy), (-hx, -hy))):
        corrugated(g, 'r_panel', a, b, 0.3, 0.3 + H, pitch=0.25, depth=0.03, flat=0.05, out=-1)
    g.box('r_panel', (L - 0.1, W - 0.1, H), (0, 0, 0.3 + H / 2))
    g.box('r_grey', (L + 0.3, W + 0.3, 0.12), (0, 0, 0.3 + H + 0.06))
    for x in (-1, 1):
        for y in (-1, 1):
            gs.box('r_grey', (0.14, 0.14, H), (x * hx, y * hy, 0.3 + H / 2))
    gs.box('r_grey', (2.2, 0.05, 2.6), (-1.2, -hy - 0.04, 0.3 + 1.3))          # 卷帘门
    for k in range(25):
        gs.box('r_dark', (2.18, 0.006, 0.006), (-1.2, -hy - 0.066, 0.35 + k * 0.1))
    gs.box('r_grey', (2.4, 0.3, 0.35), (-1.2, -hy - 0.15, 0.3 + 2.8))
    gs.box('r_grey', (0.95, 0.04, 2.1), (1.6, -hy - 0.03, 0.3 + 1.05))
    gs.box('r_steel', (0.12, 0.03, 0.03), (1.9, -hy - 0.07, 0.3 + 1.05))
    _sign(gs, (1.6, -hy - 0.05, 0.3 + 2.6), (0, -1, 0), 0.8, 0.4)
    for s in (-1, 1):
        louver(gs, (s * (hx + 0.03), 0, 0.3 + 2.6), (s, 0, 0), 1.6, 0.8)
    for x in (-1.5, 1.5):                                                      # 屋面排风帽
        g.cyl('r_galv', 0.25, 0.35, (x, 0, 0.3 + H + 0.3), seg=16)
        g.sweep('r_galv', [(x, 0, 0.3 + H + 0.48), (x, 0, 0.3 + H + 0.72)], 0, 16, True, True, radii=[0.42, 0.08])
    for x in (-2.2, 0.0, 2.2):                                                 # 门外阀门井
        gs.cyl('r_concrete', 0.55, 0.1, (x, hy + 1.3, 0.05), seg=20)
        gs.cyl('r_steel', 0.4, 0.04, (x, hy + 1.3, 0.12), seg=20)
    _flush(g, gs, 'pump')
    end()
    return root


# ---------------- 定压补水及水处理（带雨棚的室外撬） ----------------
def makeup(tag=None):
    root = begin('makeup', tag)
    g, gs = Geo(), Geo()
    L, W = 7.0, 3.6
    g.box('r_concrete', (L + 0.6, W + 0.6, 0.25), (0, 0, 0.125))
    for x in (-L / 2 + 0.2, L / 2 - 0.2):                                       # 轻钢雨棚
        for y in (-W / 2 + 0.2, W / 2 - 0.2):
            h_beam(gs, (x, y, 0.25), (x, y, 3.6), d=0.15, bf=0.15)
    g.box('r_grey', (L + 0.6, W + 0.8, 0.08), (0, 0, 3.7), rot=(math.radians(4), 0, 0))
    for k in range(int(L / 0.25)):
        gs.box('r_grey', (0.02, W + 0.8, 0.04), (-L / 2 + k * 0.25, 0, 3.75), rot=(math.radians(4), 0, 0))
    for i, x in enumerate((-2.6, -1.8)):                                       # 两台软化罐（玻璃钢）+ 控制头
        gs.sweep('r_frp', [(x, -0.8, 0.25), (x, -0.8, 1.9), (x, -0.8, 2.1)], 0, 20, True, True, radii=[0.3, 0.3, 0.15])
        gs.box('r_white', (0.25, 0.2, 0.22), (x, -0.8, 2.2))
    gs.cyl('r_white', 0.42, 1.2, (-2.2, 0.8, 0.85), seg=20)                    # 盐箱
    gs.cyl('r_white', 0.44, 0.04, (-2.2, 0.8, 1.47), seg=20)
    gs.sweep('r_red', [(0.2, 0.0, 0.5), (0.2, 0.0, 0.7), (0.2, 0.0, 2.0), (0.2, 0.0, 2.25)], 0, 24, True, True, radii=[0.2, 0.45, 0.45, 0.15])   # 定压膨胀罐
    for x in (0.0, 0.4):
        gs.box('r_steel', (0.06, 0.6, 0.06), (x, 0.0, 0.4))
    for k, x in enumerate((1.6, 2.4)):                                         # 补水泵 ×2
        from .station_real import inline_pump
        inline_pump(g, gs, (x, 0.9, 0.7))
    pipe(gs, [(1.0, 0.9, 0.7), (3.4, 0.9, 0.7), (3.4, 0.9, -0.4)], PR * 0.6, 'ret', ins=0.03, bands=1.0)
    pipe(gs, [(-2.6, -0.8, 0.5), (-2.6, -1.4, 0.5), (1.6, -1.4, 0.5), (1.6, 0.9, 0.5)], PR * 0.4, None, ins=0.02)
    gs.box('r_grey', (0.8, 0.4, 1.8), (3.0, -1.2, 0.25 + 0.9))                # 控制柜
    gs.box('r_screen', (0.3, 0.01, 0.22), (3.0, -1.405, 0.25 + 1.4))
    _sign(gs, (0.0, -W / 2 - 0.45, 3.4), (0, -1, 0), 1.6, 0.35)
    _flush(g, gs, 'makeup')
    end()
    return root


# ---------------- 跨季节储热机房（运动场边） ----------------
def btes_plant(tag=None):
    root = begin('btes', tag)
    g, gs = Geo(), Geo()
    L, W, H = 9.0, 6.0, 4.2
    hx, hy = L / 2, W / 2
    g.box('r_concrete', (L + 0.4, W + 0.4, 0.3), (0, 0, 0.15))
    for a, b in (((-hx, -hy), (hx, -hy)), ((hx, -hy), (hx, hy)), ((hx, hy), (-hx, hy)), ((-hx, hy), (-hx, -hy))):
        corrugated(g, 'r_panel', a, b, 0.3, 0.3 + H, pitch=0.25, depth=0.03, flat=0.05, out=-1)
    g.box('r_panel', (L - 0.1, W - 0.1, H), (0, 0, 0.3 + H / 2))
    g.box('r_grey', (L + 0.3, W + 0.3, 0.12), (0, 0, 0.3 + H + 0.06))
    for x in (-1, 1):
        for y in (-1, 1):
            gs.box('r_grey', (0.14, 0.14, H), (x * hx, y * hy, 0.3 + H / 2))
    gs.box('r_grey', (2.0, 0.05, 2.6), (-2.0, -hy - 0.04, 0.3 + 1.3))
    gs.box('r_dark', (0.012, 0.055, 2.6), (-2.0, -hy - 0.042, 0.3 + 1.3))
    for k in range(3):
        gs.box('r_glass', (1.2, 0.04, 0.8), (0.8 + k * 1.4, -hy - 0.02, 0.3 + 2.8))
        gs.box('r_alu', (1.26, 0.05, 0.86), (0.8 + k * 1.4, -hy - 0.01, 0.3 + 2.8))
    _sign(gs, (1.6, -hy - 0.05, 0.3 + 1.8), (0, -1, 0), 1.6, 0.45, 'heat')
    louver(gs, (hx + 0.03, 0, 0.3 + 2.5), (1, 0, 0), 2.0, 1.0)
    for k, y in enumerate((-1.6, 1.6)):                                       # 场地侧两个集分水器井
        gs.box('r_concrete', (2.2, 1.6, 0.12), (-hx - 1.6, y, 0.06))
        gs.box('r_steel', (1.8, 1.2, 0.03), (-hx - 1.6, y, 0.135))
        for j in range(-4, 5):
            gs.box('r_dark', (1.7, 0.008, 0.004), (-hx - 1.6, y + j * 0.13, 0.152))
    gs.cyl('r_galv', 0.2, 0.5, (2.8, 1.2, 0.3 + H + 0.3), seg=14)
    _flush(g, gs, 'btes')
    end()
    return root


# ---------------- 光伏车棚 ----------------
def pv_canopy(tag=None, L=12.0, W=5.6):
    root = begin('pv', tag)
    g, gs = Geo(), Geo()
    t = math.radians(8)
    n = int(L / 6.0) + 1
    for i in range(n):
        x = -L / 2 + i * L / (n - 1)
        gs.cyl('r_concrete', 0.35, 0.4, (x, 0, 0.2), seg=12)
        h_beam(gs, (x, 0, 0.4), (x, 0, 3.0), d=0.25, bf=0.2)
        for s in (-1, 1):
            h_beam(gs, (x, 0, 2.9), (x, s * W / 2, 2.9 + s * math.tan(t) * W / 2), d=0.2, bf=0.15)
        gs.box('r_grey', (0.35, 0.18, 0.5), (x, 0.15, 1.6))                    # 逆变器
    for s in (-1, 0, 1):
        gs.box('r_galv', (L + 0.4, 0.08, 0.12), (0, s * W / 3, 3.0 + s * math.tan(t) * W / 3), rot=(t, 0, 0))
    g.box('r_pv', (L + 0.6, W, 0.04), (0, 0, 3.12), rot=(t, 0, 0))
    m = int((L + 0.6) / 1.05)
    for k in range(1, m):
        gs.box('r_alu', (0.012, W, 0.045), (-L / 2 - 0.3 + k * (L + 0.6) / m, 0, 3.125), rot=(t, 0, 0))
    gs.box('r_alu', (L + 0.6, 0.012, 0.045), (0, 0, 3.125), rot=(t, 0, 0))
    for i in range(n - 1):                                                     # 棚下灯带
        gs.box('r_light', (1.2, 0.08, 0.02), (-L / 2 + (i + 0.5) * L / (n - 1), 0, 2.85))
    _flush(g, gs, 'pv')
    end()
    return root
