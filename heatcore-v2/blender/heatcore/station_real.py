"""能源站（真实尺度、真实构造）：设备区块 + 站场（混凝土地坪、管沟、电缆沟、围栏、灯杆）。

坐标沿用工博A 的本地坐标（x 向东、y 向北，米），设备摆位与 site.PLANT 一致，但全部按 1:1 真实尺寸：
  算力舱      3 个 40 尺温水液冷 IT 舱 + 1 个配电舱，中间通道走供回水母管
  换热机组    2 台板式换热器 + 2 台立式管道泵 + 4 根母管 + 控制柜（撬装）
  蓄热罐      Ø5.0 × 6.4 m，约 120 m³，铝皮保温，带护笼爬梯
  热泵机房    14 × 9 × 6 m 彩钢夹芯板厂房（卷帘门、百叶、屋面风机）
  干冷器      V 型，9.4 × 2.3 m，4 台 Ø1.2 m 风机，3 台
  箱式变电站  6.4 × 2.8 m，高压 / 变压器 / 低压三个隔间，2 台
站内管道走带钢格栅盖板的地下管沟，只在设备接口处出地面；电缆走混凝土盖板电缆沟。
"""
import math
from mathutils import Vector, Matrix
from .common import begin, end
from .real import Geo, T, pipe, flange, valve, railing, ladder, stair, louver, corrugated, fan_guard, h_beam, rounded

CL, CW, CH = 12.192, 2.438, 2.896          # 40 尺高箱
PAD_Z = 0.15                               # 站场混凝土地坪顶面
PR = 0.084                                 # DN150 管外半径


def _flush(g, gs, name):
    g.flush(name + '.body', bevel=0.012)
    gs.flush(name + '.detail')


# ======================= 算力舱 =======================
def container(g, gs, M, kind='it', door=1, base=0.45):
    """40 尺集装箱（局部原点 = 箱底中心）。前端（-x）为接管端，后端（+x）为双开箱门。door=±1：侧门在 ±y 侧。"""
    pg, ps = g.M, gs.M
    g.M = pg @ M; gs.M = ps @ M
    hx, hy, H = CL / 2, CW / 2, CH
    for x in (-5.6, 0.0, 5.6):                                         # 混凝土条形基础
        g.box('r_concrete', (0.7, CW + 0.3, base), (x, 0, -base / 2))
    for s in (-1, 1):
        g.box('r_paint', (CL, 0.16, 0.16), (0, s * (hy - 0.08), 0.08))       # 底侧梁
        g.box('r_paint', (CL, 0.1, 0.12), (0, s * (hy - 0.05), H - 0.06))    # 顶侧梁
        if kind == 'it':
            gs.box('r_dc', (CL - 0.6, 0.006, 0.07), (0, s * (hy + 0.001), H - 0.06))
        corrugated(g, 'r_paint', (-hx + 0.16, s * (hy - 0.04)), (hx - 0.16, s * (hy - 0.04)), 0.16, H - 0.12, out=-s)
    for e in (-1, 1):
        g.box('r_paint', (0.16, CW, 0.16), (e * (hx - 0.08), 0, 0.08))
        g.box('r_paint', (0.1, CW, 0.12), (e * (hx - 0.05), 0, H - 0.06))
    for x in (-1, 1):
        for s in (-1, 1):
            g.box('r_paint', (0.16, 0.16, H - 0.24), (x * (hx - 0.08), s * (hy - 0.08), H / 2))
            for z in (0.059, H - 0.059):                               # 角件 + 孔
                cx, cy = x * (hx - 0.089), s * (hy - 0.081)
                gs.box('r_paint', (0.178, 0.162, 0.118), (cx, cy, z))
                gs.box('r_dark', (0.124, 0.01, 0.06), (cx, s * (hy + 0.001), z))
                gs.box('r_dark', (0.01, 0.06, 0.06), (x * (hx + 0.001), cy, z))
                if z > 1:
                    gs.box('r_dark', (0.124, 0.064, 0.01), (cx, cy, H + 0.001))
    corrugated(g, 'r_paint', (-hx + 0.04, -hy + 0.16), (-hx + 0.04, hy - 0.16), 0.16, H - 0.12, out=-1)   # 前端墙
    g.box('r_paint', (CL - 0.2, CW - 0.2, 0.03), (0, 0, H - 0.03))      # 箱顶
    for k in range(int((CL - 0.4) / 0.5)):
        gs.box('r_paint', (0.05, CW - 0.26, 0.012), (-hx + 0.35 + k * 0.5, 0, H - 0.008))
    g.box('r_dark', (CL - 0.3, CW - 0.3, 0.1), (0, 0, 0.1))           # 箱底
    for s in (-1, 1):                                                   # 后端双开门
        yc = s * (CW / 4 - 0.01)
        g.box('r_paint', (0.04, CW / 2 - 0.1, H - 0.32), (hx - 0.01, yc, H / 2))
        for z in (0.55, 1.15, 1.75, 2.35):
            gs.box('r_paint', (0.03, CW / 2 - 0.2, 0.07), (hx + 0.02, yc, z))
        for k in (-1, 1):
            ry = yc + k * 0.27
            gs.sweep('r_steel', [(hx + 0.07, ry, 0.22), (hx + 0.07, ry, H - 0.22)], 0.014, 8)
            for z in (0.5, 1.45, 2.4):
                gs.box('r_steel', (0.06, 0.06, 0.05), (hx + 0.045, ry, z))
            for z in (0.2, H - 0.2):
                gs.box('r_steel', (0.07, 0.08, 0.08), (hx + 0.05, ry, z))
            gs.box('r_steel', (0.03, 0.04, 0.42), (hx + 0.1, ry + 0.09, 1.3), rot=(0.35, 0, 0))
        for z in (0.35, 1.1, 1.85, 2.6):
            gs.cyl('r_steel', 0.025, 0.12, (hx + 0.03, s * (hy - 0.1), z), seg=8)
    gs.box('r_dark', (0.045, 0.012, H - 0.32), (hx, 0, H / 2))
    # 侧门 + 钢梯 + 百叶
    dy = door * (hy + 0.02)
    dx = hx - 2.2
    gs.box('r_paint', (1.08, 0.05, 2.22), (dx, door * (hy + 0.01), 0.16 + 1.11))
    gs.box('r_grey', (0.95, 0.04, 2.1), (dx, dy + door * 0.02, 0.16 + 1.05))
    gs.box('r_steel', (0.03, 0.06, 0.18), (dx + 0.36, dy + door * 0.06, 1.2))
    gs.box('r_grey', (1.3, 0.55, 0.04), (dx, door * (hy + 0.3), 2.55))         # 雨棚
    gs.box('r_sign', (0.4, 0.01, 0.28), (dx - 0.85, dy + door * 0.03, 1.6))     # 标牌
    stair(gs, (dx, door * (hy + 1.15), -base), (0, -door, 0), base + 0.16, w=1.0)
    for lx in (-hx + 1.4, -hx + 3.0):
        louver(gs, (lx, door * (hy + 0.03), 1.75), (0, door, 0), 1.0, 0.8)
        louver(gs, (lx, -door * (hy + 0.03), 1.75), (0, -door, 0), 1.0, 0.8)
    ports = {}
    if kind == 'it':                                                    # 前端：供回水接管 + 阀门
        for nm, yy, z in (('sup', 0.45, 2.0), ('ret', -0.45, 1.3)):
            gs.cyl('r_grey', PR, 0.5, (-hx - 0.25, yy, z), (1, 0, 0))
            flange(gs, (-hx - 0.02, yy, z), (1, 0, 0), PR)
            valve(gs, (-hx - 0.3, yy, z), (1, 0, 0), PR)
            ports[nm] = (-hx - 0.5, yy, z)
    else:                                                               # 配电舱：端墙两台空调外机
        for yy in (-0.6, 0.6):
            gs.box('r_paint', (0.36, 0.85, 0.7), (-hx - 0.22, yy, 1.5))
            gs.torus('r_dark', 0.24, 0.01, (-hx - 0.405, yy, 1.5), (1, 0, 0), seg=20, tseg=4)
            gs.torus('r_dark', 0.14, 0.008, (-hx - 0.405, yy, 1.5), (1, 0, 0), seg=16, tseg=4)
            gs.cyl('r_dark', 0.25, 0.01, (-hx - 0.4, yy, 1.5), (1, 0, 0), seg=20)
            for z in (1.12, 1.88):
                gs.box('r_steel', (0.45, 0.04, 0.04), (-hx - 0.22, yy, z))
    gs.box('r_grey', (0.08, 0.6, 0.35), (-hx - 0.04, 0.0, 0.45))          # 电缆进线板
    for k in range(5):
        y = -0.24 + k * 0.12
        gs.sweep('r_rubber', rounded([(-hx - 0.08, y, 0.4), (-hx - 0.35, y, 0.4), (-hx - 0.35, y, -base - 0.2)], 0.15), 0.022, 6)
    g.M, gs.M = pg, ps
    return ports


DC_ROWS = (('it', 'it'), ('it', 'elec'))


def dc_rows_y(rows):
    return (2.75, -2.75) if len(rows) == 2 else (0.0,)


def dc_drop_y(rows):
    """母管下沟点（局部 y）：供水在前，回水再往外 0.8 m。"""
    return min(dc_rows_y(rows)) - 3.25


def dc_extent(rows):
    ys = dc_rows_y(rows)
    return 13.5, min(ys) - 1.25 - 1.3, max(ys) + 1.25 + 1.3


def datacenter(tag=None, rows=DC_ROWS):
    """算力舱：rows 为每排 (左, 右) 箱型（'it' 液冷 IT 舱 / 'elec' 配电舱 / None 空位），中间通道走母管。"""
    root = begin('datacenter', tag)
    g, gs = Geo(), Geo()
    base = 0.45
    ports = []
    for y, kinds in zip(dc_rows_y(rows), rows):
        for side, kind in zip((-1, 1), kinds):
            if not kind:
                continue
            rot = math.pi if side < 0 else 0.0
            door = -int(math.copysign(1, y)) * (1 if rot == 0 else -1)
            M = T((side * (1.2 + CL / 2), y, base), (0, 0, rot))
            p = container(g, gs, M, kind, door, base)
            for nm, q in p.items():
                w = M @ Vector(q)
                ports.append((nm, w))
    # 中间通道：供水母管（上）、回水母管（下），沿 y 走到南端（-y）下沟
    zs, zr = base + 2.0, base + 1.3
    yt, yb = max(dc_rows_y(rows)) + 0.85, dc_drop_y(rows)
    sup_path = [(0, yt, zs), (0, yb + 0.4, zs), (0, yb, -0.4)]
    ret_path = [(0, yt, zr), (0, yb - 0.4, zr), (0, yb - 0.8, -0.4)]
    pipe(gs, sup_path, PR, 'heat')
    pipe(gs, ret_path, PR, 'ret')
    for nm, w in ports:                                                # 各舱接管 → 母管
        z = zs if nm == 'sup' else zr
        pipe(gs, [(w.x, w.y, z), (0.0, w.y, z)], PR * 0.8, None, ins=0.04)
    for y in [v for v in (3.0, 0.0, -3.0) if yb + 0.6 < v < yt]:        # 母管支架
        h_beam(gs, (0, y, 0), (0, y, zs + 0.2), d=0.15, bf=0.15)
        gs.box('r_galv', (0.6, 0.12, 0.012), (0, y, zs + 0.2))
        gs.box('r_concrete', (0.5, 0.5, 0.2), (0, y, 0.1))
        gs.box('r_galv', (0.45, 0.1, 0.08), (0, y, zr - PR - 0.1))
    _flush(g, gs, 'dc')
    end()
    return root


# ======================= 换热机组撬 =======================
def phe(g, gs, px, y0=-0.45):
    """板式换热器：固定压紧板（蓝）+ 不锈钢板片组 + 活动压紧板 + 夹紧螺杆 + 上下导杆 + 支柱。返回 4 个接口。"""
    base, H, W = 0.32, 1.7, 0.7
    zc = base + 0.1 + H / 2
    y1 = y0 + 1.3
    g.box('r_blue', (W, 0.08, H), (px, y0, zc))
    g.box('r_blue', (W - 0.02, 0.07, H - 0.05), (px, y1, zc))
    n = 56
    pitch = (y1 - y0 - 0.1) / n
    for i in range(n):
        gs.box('r_ss', (W - 0.08, pitch * 0.62, H - 0.12), (px, y0 + 0.05 + (i + 0.5) * pitch, zc))
    g.box('r_galv', (0.07, y1 - y0 + 1.0, 0.1), (px, (y0 + y1) / 2 + 0.45, zc + H / 2 + 0.05))
    g.box('r_galv', (0.05, y1 - y0 + 1.0, 0.06), (px, (y0 + y1) / 2 + 0.45, base + 0.13))
    g.box('r_blue', (0.12, 0.14, H + 0.25), (px, y1 + 0.95, base + (H + 0.25) / 2))
    for dx, dz in ((-1, 0.62), (1, 0.62), (-1, 0.0), (1, 0.0), (-1, -0.62), (1, -0.62)):
        x = px + dx * (W / 2 + 0.035)
        gs.sweep('r_steel', [(x, y0 - 0.12, zc + dz), (x, y1 + 0.2, zc + dz)], 0.02, 8)
        for yy in (y0 - 0.07, y1 + 0.06):
            gs.cyl('r_steel', 0.042, 0.06, (x, yy, zc + dz), (0, 1, 0), seg=6)
    ports = []
    for dx, dz in ((-0.2, 0.75), (0.2, 0.5), (-0.2, -0.5), (0.2, -0.75)):
        gs.cyl('r_steel', PR * 0.9, 0.3, (px + dx, y0 - 0.19, zc + dz), (0, 1, 0))
        flange(gs, (px + dx, y0 - 0.34, zc + dz), (0, 1, 0), PR * 0.9)
        ports.append((px + dx, y0 - 0.35, zc + dz))
    return ports


def inline_pump(g, gs, c):
    """立式管道泵：泵体在母管上（进出口沿 x），电机竖在上面。"""
    x, y, z = c
    g.cyl('r_blue', 0.17, 0.32, (x, y, z), seg=20)
    for s in (-1, 1):
        flange(gs, (x + s * 0.22, y, z), (1, 0, 0), PR * 0.8, 'r_blue')
    g.cyl('r_blue', 0.1, 0.25, (x, y, z + 0.29), seg=16)
    g.cyl('r_blue', 0.16, 0.5, (x, y, z + 0.66), seg=24)
    for k in range(14):
        a = 2 * math.pi * k / 14
        gs.box('r_blue', (0.03, 0.012, 0.42), (x + math.cos(a) * 0.17, y + math.sin(a) * 0.17, z + 0.66), rot=(0, 0, a + math.pi / 2))
    g.cyl('r_dark', 0.165, 0.12, (x, y, z + 0.97), seg=24)
    gs.box('r_grey', (0.14, 0.12, 0.1), (x + 0.2, y, z + 0.78))
    gs.box('r_steel', (0.3, 0.3, 0.02), (x, y, z - 0.17))


def exchanger(tag=None):
    root = begin('exchanger', tag)
    g, gs = Geo(), Geo()
    Lx, Ly = 7.0, 4.0
    g.box('r_concrete', (Lx + 0.3, Ly + 0.3, 0.15), (0, 0, 0.075))
    for s in (-1, 1):
        g.box('r_galv', (Lx, 0.12, 0.16), (0, s * (Ly / 2 - 0.06), 0.23))
    for x in (-Lx / 2 + 0.06, -1.2, 1.2, Lx / 2 - 0.06):
        g.box('r_galv', (0.12, Ly - 0.24, 0.16), (x, 0, 0.23))
    g.box('r_galv', (Lx - 0.1, Ly - 0.1, 0.006), (0, 0, 0.313))
    HY = (-1.05, -1.3, -1.55, -1.8)                                    # 四根母管（z=0.62）：一次供、一次回、二次供、二次回
    HZ = 0.62
    kinds = ('heat', 'ret', 'heat', 'ret')
    for i, y in enumerate(HY):
        pipe(gs, [(-Lx / 2 - 0.4, y, -0.4), (-Lx / 2 - 0.4, y, HZ), (3.0, y, HZ)], PR * 0.8, kinds[i], ins=0.035, bands=2.2)
        valve(gs, (-Lx / 2 + 0.45, y, HZ), (1, 0, 0), PR * 0.8, up=(0, 0, 1))
        gs.cyl('r_steel', 0.012, 0.25, (-Lx / 2 + 1.0, y, HZ + 0.22), seg=6)              # 压力表
        gs.cyl('r_sign', 0.05, 0.02, (-Lx / 2 + 1.0, y + 0.01, HZ + 0.38), (0, 1, 0), seg=16)
    for x in (-2.6, -0.8, 1.0, 2.7):                                   # 母管支架
        gs.box('r_galv', (0.08, 0.95, 0.06), (x, -1.42, HZ - 0.13))
        for y in (-1.0, -1.85):
            gs.box('r_galv', (0.06, 0.06, HZ - 0.45), (x, y, 0.32 + (HZ - 0.45) / 2))
    order = {(-0.2, 'lo'): 0, (0.2, 'lo'): 1, (0.2, 'hi'): 2, (-0.2, 'hi'): 3}
    for px in (0.9, 2.6):
        ports = phe(g, gs, px)
        for (x, y, z), key in zip(ports, ((-0.2, 'hi'), (0.2, 'hi'), (-0.2, 'lo'), (0.2, 'lo'))):
            hy = HY[order[key]]
            pipe(gs, [(x, y, z), (x, hy, z), (x, hy, HZ)], PR * 0.7, None, ins=0.03)
    inline_pump(g, gs, (-2.2, HY[0], HZ))
    inline_pump(g, gs, (-1.4, HY[3], HZ))
    g.box('r_grey', (0.8, 0.5, 1.9), (-2.5, 1.4, 0.32 + 0.95))           # 控制柜
    gs.box('r_dark', (0.25, 0.01, 0.18), (-2.5, 1.145, 1.7))
    for k, mcol in enumerate(('r_red', 'r_yellow', 'r_cool')):
        gs.cyl(mcol, 0.018, 0.02, (-2.75 + k * 0.08, 1.143, 1.45), (0, 1, 0), seg=10)
    gs.box('r_steel', (0.02, 0.02, 0.2), (-2.2, 1.14, 1.2))
    gs.box('r_dark', (0.004, 0.006, 1.8), (-2.5, 1.147, 1.27))
    _flush(g, gs, 'hx')
    end()
    return root


# ======================= 蓄热罐 =======================
def buffer_tank(tag=None, R=2.5, Hs=6.4):
    root = begin('buffer_tank', tag)
    g, gs = Geo(), Geo()
    z0 = 0.4
    zt = z0 + Hs
    g.cyl('r_concrete', R + 0.35, z0, (0, 0, z0 / 2), seg=48)
    g.cyl('r_alu', R, Hs, (0, 0, z0 + Hs / 2), seg=64)
    g.sweep('r_alu', [(0, 0, zt), (0, 0, zt + 0.55)], 0, 64, True, True, radii=[R + 0.02, 0.35])
    for k in range(1, int(Hs)):                                        # 铝皮横缝
        gs.cyl('r_alu', R + 0.012, 0.03, (0, 0, z0 + k * 1.0), seg=64, caps=False)
    for k in range(int(Hs)):                                           # 竖向搭接缝（逐层错开）
        for j in range(8):
            a = 2 * math.pi * (j + 0.5 * (k % 2)) / 8
            gs.box('r_alu', (0.012, 0.03, 0.97), (math.cos(a) * (R + 0.006), math.sin(a) * (R + 0.006), z0 + k + 0.5), rot=(0, 0, a))
    for j in range(16):                                                # 罐顶径向缝
        a = 2 * math.pi * j / 16
        gs.sweep('r_alu', [(math.cos(a) * (R + 0.01), math.sin(a) * (R + 0.01), zt + 0.01), (math.cos(a) * 0.38, math.sin(a) * 0.38, zt + 0.54)], 0.012, 4)
    gs.sweep('r_steel', rounded([(0.6, 0.6, zt + 0.4), (0.6, 0.6, zt + 1.2), (0.95, 0.6, zt + 1.2), (0.95, 0.6, zt + 0.95)], 0.15), 0.06, 10)   # 呼吸阀弯管
    gs.cyl('r_steel', 0.32, 0.12, (-0.9, -0.6, zt + 0.33), seg=20)          # 顶部人孔
    flange(gs, (-0.9, -0.6, zt + 0.4), (0, 0, 1), 0.3, bolts=12)
    for j in range(12):                                                # 地脚锚箱
        a = 2 * math.pi * (j + 0.5) / 12
        gs.box('r_dark', (0.18, 0.22, 0.35), (math.cos(a) * (R + 0.1), math.sin(a) * (R + 0.1), z0 + 0.175), rot=(0, 0, a))
    # 底部人孔（朝东北）
    a = math.radians(35); d = Vector((math.cos(a), math.sin(a), 0))
    gs.cyl('r_steel', 0.33, 0.35, d * (R + 0.15) + Vector((0, 0, z0 + 0.9)), d, seg=24)
    flange(gs, d * (R + 0.33) + Vector((0, 0, z0 + 0.9)), d, 0.3, bolts=16)
    gs.cyl('r_steel', 0.42, 0.05, d * (R + 0.37) + Vector((0, 0, z0 + 0.9)), d, seg=24)
    # 液位计（东南）
    a = math.radians(315); d = Vector((math.cos(a), math.sin(a), 0))
    p = d * (R + 0.28)
    gs.sweep('r_ss', [p + Vector((0, 0, z0 + 0.6)), p + Vector((0, 0, zt - 0.4))], 0.035, 10)
    for z in (z0 + 0.6, zt - 0.4):
        gs.sweep('r_steel', [d * R + Vector((0, 0, z)), p + Vector((0, 0, z))], 0.025, 8)
    for z in (z0 + 2.0, z0 + 3.6, z0 + 5.2):
        gs.box('r_steel', (0.28, 0.05, 0.04), d * (R + 0.14) + Vector((0, 0, z)), rot=(0, 0, a))
    # 护笼爬梯（西侧）+ 罐顶栏杆
    a = math.radians(180); d = Vector((math.cos(a), math.sin(a), 0))
    ladder(gs, d * R + Vector((0, 0, z0)), d, zt, cage=True)
    pts = []
    for k in range(13):
        t = math.radians(120 + k * 10)
        pts.append((math.cos(t) * (R - 0.15), math.sin(t) * (R - 0.15), zt + 0.1 + 0.02))
    railing(gs, pts, h=1.1, m='r_yellow', toe=False)
    gs.box('r_galv', (1.0, 1.2, 0.05), (-R + 0.55, 0, zt + 0.1))
    # 接口：南侧上部热水口 / 下部冷水口（法兰 + 阀门，管道下到管沟）
    for nm, ang, z, kind in (('hot', 262, zt - 0.5, 'heat'), ('cold', 278, z0 + 0.5, 'ret')):
        a = math.radians(ang); d = Vector((math.cos(a), math.sin(a), 0))
        s0 = d * R + Vector((0, 0, z)); s1 = d * (R + 0.45) + Vector((0, 0, z))
        gs.cyl('r_steel', PR, 0.45, (s0 + s1) / 2, d)
        flange(gs, s0 + d * 0.1, d, PR)
        valve(gs, s0 + d * 0.3, d, PR)
        pipe(gs, [s1, s1 + d * 0.35, Vector((s1.x + d.x * 0.35, s1.y + d.y * 0.35, -0.4))], PR, kind)
    gs.box('r_sign', (0.9, 0.02, 0.5), (0, -R - 0.03, z0 + 2.4))           # 铭牌
    gs.cyl('heat', R + 0.015, 0.25, (0, 0, zt - 0.35), seg=64, caps=False)  # 罐顶识别色环
    _flush(g, gs, 'tank')
    end()
    return root


# ======================= 热泵机房 =======================
def heatpump(tag=None):
    root = begin('heatpump', tag)
    g, gs = Geo(), Geo()
    Lx, Ly, H = 14.0, 9.0, 6.0
    hx, hy = Lx / 2, Ly / 2
    g.box('r_concrete', (Lx + 0.3, Ly + 0.3, 0.3), (0, 0, 0.15))
    walls = [((-hx, -hy), (hx, -hy)), ((hx, -hy), (hx, hy)), ((hx, hy), (-hx, hy)), ((-hx, hy), (-hx, -hy))]
    for a, b in walls:                                                 # 压型钢板墙（外凸 35 mm，间距 250 mm）
        corrugated(g, 'r_panel', a, b, 0.3, H, pitch=0.25, depth=0.03, flat=0.05, out=-1)
    g.box('r_panel', (Lx - 0.1, Ly - 0.1, H - 0.3), (0, 0, 0.3 + (H - 0.3) / 2))
    for x in (-1, 1):                                                  # 包角
        for y in (-1, 1):
            gs.box('r_grey', (0.18, 0.18, H - 0.3), (x * hx, y * hy, 0.3 + (H - 0.3) / 2))
    for a, b in walls:                                                 # 女儿墙压顶
        va, vb = Vector((*a, 0)), Vector((*b, 0))
        L = (vb - va).length; d = (vb - va).normalized()
        g.box('r_alu', (L + 0.25, 0.3, 0.12), ((va + vb) / 2) + Vector((0, 0, H + 0.6)), rot=(0, 0, math.atan2(d.y, d.x)))
        g.box('r_panel', (L, 0.2, 0.6), ((va + vb) / 2) + Vector((0, 0, H + 0.3)), rot=(0, 0, math.atan2(d.y, d.x)))
        g.box('r_grey', (L + 0.05, 0.06, 0.1), ((va + vb) / 2) + Vector((0, 0, 0.35)), rot=(0, 0, math.atan2(d.y, d.x)))
    g.box('r_roof', (Lx - 0.3, Ly - 0.3, 0.05), (0, 0, H + 0.03))
    for x in (-3.5, 1.0):                                              # 屋面排风机（蘑菇形）
        g.cyl('r_galv', 0.42, 0.5, (x, 1.8, H + 0.3), seg=24)
        g.sweep('r_galv', [(x, 1.8, H + 0.6), (x, 1.8, H + 0.95)], 0, 24, True, True, radii=[0.7, 0.15])
        g.cyl('r_dark', 0.44, 0.06, (x, 1.8, H + 0.58), seg=24)
    g.box('r_paint', (2.2, 1.2, 1.1), (4.0, -2.0, H + 0.6))            # 屋面新风机组
    fan_guard(gs, (4.5, -2.0), 0.38, H + 1.16)
    louver(gs, (3.3, -2.0 - 0.61, H + 0.6), (0, -1, 0), 1.0, 0.7)
    for x, y in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)):          # 落水管
        d = Vector((math.copysign(1, x), math.copysign(1, y), 0)) * 0.12
        gs.sweep('r_grey', rounded([(x + d.x, y + d.y, H + 0.5), (x + d.x * 1.8, y + d.y * 1.8, H + 0.3), (x + d.x * 1.8, y + d.y * 1.8, 0.35)], 0.2), 0.05, 10)
    # 南墙：卷帘门 + 雨棚 + 人行门
    yS = -hy - 0.04
    gs.box('r_grey', (4.0, 0.45, 0.5), (-2.5, yS - 0.2, 4.55))
    for x in (-4.4, -0.6):
        gs.box('r_grey', (0.12, 0.12, 4.3), (x, yS - 0.05, 0.3 + 2.15))
    gs.box('r_panel', (3.7, 0.04, 4.0), (-2.5, yS - 0.04, 0.3 + 2.0))
    for k in range(40):
        gs.box('r_dark', (3.68, 0.006, 0.008), (-2.5, yS - 0.065, 0.35 + k * 0.1))
    gs.box('r_yellow', (3.7, 0.08, 0.05), (-2.5, yS - 0.07, 0.33))
    gs.box('r_grey', (1.1, 0.05, 2.2), (2.5, yS - 0.03, 0.3 + 1.1))
    gs.box('r_paint', (0.95, 0.04, 2.05), (2.5, yS - 0.06, 0.3 + 1.05))
    gs.box('r_steel', (0.15, 0.04, 0.03), (2.85, yS - 0.1, 1.35))
    gs.box('r_grey', (1.6, 0.9, 0.06), (2.5, yS - 0.45, 2.75))
    gs.box('r_sign', (0.6, 0.02, 0.4), (3.6, yS - 0.03, 1.8))
    gs.box('r_red', (0.55, 0.22, 0.75), (4.6, yS - 0.12, 0.3 + 0.75))   # 消防箱
    gs.box('r_sign', (0.4, 0.01, 0.5), (4.6, yS - 0.235, 1.05))
    # 东西墙：带形窗 + 百叶
    for s in (-1, 1):
        x = s * (hx + 0.04)
        for yc in (-2.4, 0.0, 2.4):
            gs.box('r_grey', (0.08, 2.0, 1.3), (x, yc, 3.8))
            gs.box('r_glass', (0.05, 1.85, 1.15), (x + s * 0.02, yc, 3.8))
            gs.box('r_grey', (0.07, 0.05, 1.2), (x + s * 0.03, yc, 3.8))
            gs.box('r_grey', (0.12, 2.0, 0.06), (x + s * 0.06, yc, 3.12))
        louver(gs, (x + s * 0.02, 3.2, 1.6), (s, 0, 0), 1.4, 1.2)
    # 北墙：管道穿墙（带套管），下到管沟
    ports = {}
    for nm, x, kind in (('in', 2.2, 'heat'), ('out', 3.4, 'heat')):
        gs.cyl('r_grey', PR + 0.09, 0.12, (x, hy + 0.06, 1.2), (0, 1, 0), seg=20)
        pipe(gs, [(x, hy - 0.2, 1.2), (x, hy + 0.7, 1.2), (x, hy + 0.7, -0.4)], PR, kind)
    louver(gs, (-4.0, hy + 0.04, 2.0), (0, 1, 0), 2.0, 1.6)
    louver(gs, (-1.0, hy + 0.04, 2.0), (0, 1, 0), 2.0, 1.6)
    _flush(g, gs, 'hp')
    end()
    return root


# ======================= 干冷器 =======================
def cooler(tag=None):
    root = begin('cooler', tag)
    g, gs = Geo(), Geo()
    L, W = 9.4, 2.3
    hx, hy = L / 2, W / 2
    zf, zt = 1.0, 2.35
    for x in (-hx + 0.1, -hx / 3, hx / 3, hx - 0.1):                    # 支腿 + 混凝土墩
        for s in (-1, 1):
            g.box('r_galv', (0.12, 0.12, zf), (x, s * (hy - 0.06), zf / 2))
            g.box('r_concrete', (0.45, 0.45, 0.25), (x, s * (hy - 0.06), 0.125))
    for s in (-1, 1):
        g.box('r_galv', (L, 0.14, 0.16), (0, s * (hy - 0.07), zf))
        g.box('r_galv', (L, 0.12, 0.12), (0, s * (hy - 0.06), zt - 0.06))
    # V 形盘管：两片倾斜换热盘管（翅片面 + 镀锌边框）
    ang = math.atan2(hy - 0.25, zt - zf - 0.1)
    for s in (-1, 1):
        cy, cz = s * (hy - 0.25) / 2, (zf + zt) / 2
        g.box('r_fin', (L - 0.3, 0.1, (zt - zf) / math.cos(ang)), (0, cy, cz), rot=(s * ang, 0, 0))
        for k in range(int((L - 0.3) / 0.55)):
            gs.box('r_galv', (0.02, 0.11, (zt - zf) / math.cos(ang)), (-hx + 0.4 + k * 0.55, cy, cz), rot=(s * ang, 0, 0))
    for e in (-1, 1):                                                  # 端板
        g.box('r_galv', (0.04, W, zt - zf), (e * (hx - 0.02), 0, (zf + zt) / 2))
        g.box('r_galv', (0.04, W - 0.4, 0.3), (e * (hx - 0.02), 0, zf - 0.15))
    g.box('r_galv', (L, W, 0.04), (0, 0, zt))                           # 顶板
    gs.box('r_cool', (L - 0.2, 0.006, 0.08), (0, -hy - 0.004, zt - 0.08))
    gs.box('r_cool', (L - 0.2, 0.006, 0.08), (0, hy + 0.004, zt - 0.08))
    for k in range(4):
        x = -hx + 1.17 + k * 2.35
        fan_guard(gs, (x, 0), 0.6, zt + 0.34)
        gs.box('r_grey', (0.18, 0.1, 0.22), (x, -hy - 0.05, zf + 0.35))  # 检修开关
    # 进出水集管（东端）→ 下到管沟
    for nm, y, kind in (('in', -0.6, 'heat'), ('out', 0.6, 'ret')):
        gs.sweep('r_grey', [(hx + 0.15, y, zf + 0.2), (hx + 0.15, y, zt - 0.2)], 0.07, 12)
        for k in range(4):
            z = zf + 0.3 + k * 0.28
            gs.sweep('r_steel', [(hx - 0.02, y * 0.8, z), (hx + 0.15, y, z)], 0.02, 6)
        pipe(gs, [(hx + 0.15, y, zf + 0.2), (hx + 0.15, y, zf - 0.2), (hx + 0.75, y, zf - 0.2), (hx + 0.75, y, -0.4)], PR * 0.8, kind, ins=0.04, bands=1.2)
        valve(gs, (hx + 0.45, y, zf - 0.2), (1, 0, 0), PR * 0.8)
    gs.box('r_grey', (0.5, 0.25, 0.7), (-hx - 0.2, 0, zf + 0.2))          # 控制箱
    _flush(g, gs, 'cooler')
    end()
    return root


# ======================= 箱式变电站 =======================
def power(tag=None):
    root = begin('power', tag)
    g, gs = Geo(), Geo()
    L, W, H = 6.4, 2.8, 2.5
    hx, hy = L / 2, W / 2
    zb = 0.45
    g.box('r_concrete', (L + 0.6, W + 0.6, zb), (0, 0, zb / 2))
    g.box('r_panel', (L, W, H), (0, 0, zb + H / 2))
    g.box('r_grey', (L + 0.2, W + 0.2, 0.1), (0, 0, zb + H + 0.05))
    g.poly('r_grey', [(-hx - 0.1, -hy - 0.1), (-hx - 0.1, hy + 0.1), (hx + 0.1, hy + 0.1), (hx + 0.1, -hy - 0.1)][::-1], zb + H + 0.1, zb + H + 0.12)
    g.box('r_grey', (L + 0.1, 0.3, 0.18), (0, 0, zb + H + 0.2))
    for x in (-hx + 0.3, hx - 0.3):                                     # 吊耳
        for y in (-hy + 0.3, hy - 0.3):
            gs.box('r_steel', (0.06, 0.12, 0.12), (x, y, zb + H + 0.16))
    comps = ((-hx, -1.2, '高压'), (-1.2, 1.4, '变压器'), (1.4, hx, '低压'))
    for s in (-1, 1):
        y = s * (hy + 0.012)
        for x0, x1, nm in comps:
            w = x1 - x0 - 0.16
            for k, xc in enumerate((x0 + 0.08 + w / 4, x0 + 0.08 + 3 * w / 4)):
                gs.box('r_panel', (w / 2 - 0.02, 0.025, H - 0.3), (xc, y, zb + H / 2))
                gs.box('r_steel', (0.03, 0.04, 0.16), (xc + (0.4 if k == 0 else -0.4) * w / 2, y + s * 0.025, zb + 1.3))
                for z in (zb + 0.5, zb + H - 0.5):
                    gs.cyl('r_steel', 0.02, 0.1, (x0 + 0.1 if k == 0 else x1 - 0.1, y + s * 0.02, z), seg=8)
            gs.box('r_dark', (0.012, 0.03, H - 0.25), (x0 + 0.06, y, zb + H / 2))
            if nm == '变压器':
                for z in (zb + 0.55, zb + H - 0.55):
                    louver(gs, ((x0 + x1) / 2, y + s * 0.03, z), (0, s, 0), x1 - x0 - 0.6, 0.6)
            sx = (x0 + x1) / 2
            prev = gs.M
            gs.M = prev @ T((sx, y + s * 0.03, zb + 1.85), (math.pi / 2, 0, 0 if s < 0 else math.pi))
            gs.poly('r_yellow', [(-0.13, -0.11), (0.13, -0.11), (0.0, 0.12)], 0, 0.006)
            gs.M = prev
    for x in (-hx - 0.4, hx + 0.4):                                     # 防撞柱
        for y in (-hy - 0.4, hy + 0.4):
            gs.cyl('r_yellow', 0.09, 1.0, (x, y, 0.5), seg=16)
            for z in (0.55, 0.8):
                gs.cyl('r_dark', 0.092, 0.06, (x, y, z), seg=16)
    for k in range(4):                                                  # 电缆井盖板（西侧）
        g.box('r_galv', (0.6, 0.7, 0.03), (-hx - 0.65, -1.05 + k * 0.7, zb + 0.015))
    gs.box('r_sign', (0.7, 0.02, 0.45), (-1.6, -hy - 0.04, zb + 1.8))
    _flush(g, gs, 'power')
    end()
    return root


# ======================= 站场 =======================
PAD = (-5.5, 37.5, -46.5, 15.5)            # 旧整块地坪（已不用，保留给 site.validate 兼容）


def trench(g, pts, w=1.3, z=PAD_Z):
    """管沟：钢格栅盖板（纵向扁钢 + 每米一道横框）盖在深色沟槽上。"""
    for a, b in zip(pts, pts[1:]):
        a = Vector((*a, 0)); b = Vector((*b, 0))
        L = (b - a).length; d = (b - a).normalized(); n = Vector((-d.y, d.x, 0))
        ang = math.atan2(d.y, d.x); c = (a + b) / 2
        g.box('r_pit', (L + w, w, 0.01), c + Vector((0, 0, z + 0.004)), rot=(0, 0, ang))
        for k in (-1, 1):
            g.box('r_galv', (L + w, 0.06, 0.03), c + n * k * (w / 2) + Vector((0, 0, z + 0.015)), rot=(0, 0, ang))
        nb = int(w / 0.055)
        for i in range(1, nb):
            o = -w / 2 + i * w / nb
            g.box('r_galv', (L + w - 0.1, 0.006, 0.022), c + n * o + Vector((0, 0, z + 0.016)), rot=(0, 0, ang))
        m = int((L + w) / 1.0)
        for i in range(m + 1):
            p = a - d * (w / 2) + d * (i * (L + w) / m)
            g.box('r_galv', (0.03, w, 0.026), p + Vector((0, 0, z + 0.016)), rot=(0, 0, ang))


def cable_trench(g, pts, w=0.8, z=PAD_Z):
    """电缆沟：预制混凝土盖板（每块 0.5 m，带两个提手孔）。"""
    for a, b in zip(pts, pts[1:]):
        a = Vector((*a, 0)); b = Vector((*b, 0))
        L = (b - a).length; d = (b - a).normalized(); n = Vector((-d.y, d.x, 0))
        ang = math.atan2(d.y, d.x)
        m = max(1, int(L / 0.5))
        for i in range(m):
            p = a + d * ((i + 0.5) * L / m)
            g.box('r_concrete', (L / m - 0.015, w, 0.05), p + Vector((0, 0, z + 0.02)), rot=(0, 0, ang))
            for k in (-1, 1):
                g.box('r_dark', (0.05, 0.1, 0.01), p + n * k * (w * 0.28) + Vector((0, 0, z + 0.046)), rot=(0, 0, ang))




# ======================= 室外模块式热泵（工博B） =======================
def hp_modules(tag=None, n=2):
    """室外箱式水-水热泵机组（带隔声罩）：n 台并排在一块混凝土基础上，进出水管直接下沟。局部 +y 为接管侧。"""
    root = begin('heatpump', tag)
    g, gs = Geo(), Geo()
    L, W, H = 3.4, 1.7, 2.1
    span = n * (L + 0.8)
    g.box('r_concrete', (span + 0.6, W + 1.6, 0.25), (0, 0, 0.125))
    for i in range(n):
        x = -span / 2 + (L + 0.8) * (i + 0.5)
        g.box('r_paint', (L, W, H), (x, 0, 0.25 + H / 2))
        g.box('r_grey', (L + 0.1, W + 0.1, 0.08), (x, 0, 0.25 + H + 0.04))
        for s in (-1, 1):
            louver(gs, (x - 0.8, s * (W / 2 + 0.03), 0.25 + 1.2), (0, s, 0), 1.2, 1.1)
            gs.box('r_dark', (0.012, 0.03, H - 0.3), (x + 0.45, s * (W / 2 + 0.012), 0.25 + H / 2))
            gs.box('r_steel', (0.03, 0.04, 0.16), (x + 0.6, s * (W / 2 + 0.03), 0.25 + 1.2))
        gs.box('r_grey', (0.5, 0.25, 0.7), (x + L / 2 + 0.2, 0, 0.25 + 1.1))                   # 控制箱
        gs.box('r_sign', (0.4, 0.01, 0.25), (x - 0.2, -W / 2 - 0.02, 0.25 + 1.95))
        for k, (dx, kind) in enumerate(((0.6, 'heat'), (1.1, 'ret'))):
            pipe(gs, [(x + dx, W / 2 - 0.1, 0.25 + 0.6), (x + dx, W / 2 + 0.55, 0.25 + 0.6), (x + dx, W / 2 + 0.55, -0.4)], PR * 0.8, kind, ins=0.04, bands=1.0)
            valve(gs, (x + dx, W / 2 + 0.25, 0.25 + 0.6), (0, 1, 0), PR * 0.8)
    _flush(g, gs, 'hpm')
    end()
    return root


# ======================= 教学温室（Venlo 型玻璃温室） =======================
RMAT_GH = {'r_gglass': ('#E6F0EE', 0.0, 0.04), 'r_leaf': ('#5F9E4E', 0.0, 0.7), 'r_leaf2': ('#86B85E', 0.0, 0.7),
           'r_pad': ('#C9B27C', 0.0, 0.9), 'r_soil': ('#6E5A45', 0.0, 0.95)}


def greenhouse(tag=None, L=16.0, spans=2, bay=4.8, hg=4.0):
    """两连栋 Venlo 玻璃温室：混凝土矮墙、铝合金立柱与天沟、玻璃屋面 + 屋脊天窗（部分开启）、
    栽培床与生菜、地面供暖轨道管、内循环风机；西山墙湿帘、东山墙排风机（风机-湿帘降温）。局部 x 为长度方向。"""
    from .real import RMATS
    RMATS.update(RMAT_GH)
    root = begin('greenhouse', tag)
    g, gs = Geo(), Geo()
    W = spans * bay
    hx, hy = L / 2, W / 2
    ridge = hg + 0.85
    g.box('r_concrete', (L + 0.4, W + 0.4, 0.12), (0, 0, 0.06))
    for s in (-1, 1):                                                  # 矮墙
        g.box('r_concrete', (L + 0.3, 0.2, 0.5), (0, s * hy, 0.25))
    for e in (-1, 1):
        g.box('r_concrete', (0.2, W + 0.3, 0.5), (e * hx, 0, 0.25))
    xs = [-hx + i * L / 4 for i in range(5)]
    for yy in [-hy + k * bay for k in range(spans + 1)]:                 # 立柱 + 天沟
        for x in xs:
            g.box('r_alu', (0.1, 0.1, hg - 0.5), (x, yy, 0.5 + (hg - 0.5) / 2))
        g.box('r_alu', (L + 0.3, 0.26, 0.2), (0, yy, hg))
    for k in range(spans):                                              # 屋面：每跨一条屋脊、两坡玻璃
        yc = -hy + bay * (k + 0.5)
        ang = math.atan2(ridge - hg, bay / 2)
        sl = math.hypot(bay / 2, ridge - hg)
        for s in (-1, 1):
            cy, cz = yc + s * bay / 4, (hg + ridge) / 2
            g.box('r_gglass', (L, sl, 0.012), (0, cy, cz + 0.1), rot=(-s * ang, 0, 0))
            for i in range(int(L / 1.0) + 1):                            # 玻璃压条
                gs.box('r_alu', (0.03, sl, 0.04), (-hx + i * L / int(L / 1.0), cy, cz + 0.12), rot=(-s * ang, 0, 0))
        g.box('r_alu', (L + 0.2, 0.08, 0.08), (0, yc, ridge + 0.12))
        for i in range(4):                                              # 屋脊天窗：交错开启 18°
            x = -hx + L / 8 + i * L / 4
            s = 1 if (i + k) % 2 == 0 else -1
            prev = gs.M
            gs.M = prev @ T((x, yc, ridge + 0.12), (0, 0, 0)) @ T((0, 0, 0), (-s * (ang + math.radians(18)), 0, 0))
            gs.box('r_gglass', (1.9, 1.0, 0.02), (0, s * 0.5, 0))
            gs.box('r_alu', (1.95, 0.04, 0.05), (0, s * 1.0, 0))
            gs.M = prev
    for s in (-1, 1):                                                   # 侧墙玻璃 + 横档
        g.box('r_gglass', (L, 0.012, hg - 0.5), (0, s * hy, 0.5 + (hg - 0.5) / 2))
        for z in (1.6, 2.8):
            gs.box('r_alu', (L, 0.05, 0.05), (0, s * (hy + 0.02), z))
    for e in (-1, 1):                                                   # 山墙玻璃
        g.box('r_gglass', (0.012, W, hg - 0.5), (e * hx, 0, 0.5 + (hg - 0.5) / 2))
        for k in range(spans):                                          # 山墙三角玻璃
            yc = -hy + bay * (k + 0.5)
            prev = g.M
            g.M = prev @ T((e * hx - 0.006, 0, 0), (0, math.pi / 2, 0))
            g.poly('r_gglass', [(-hg, yc - bay / 2), (-hg, yc + bay / 2), (-ridge, yc)][::-1], 0, 0.012)
            g.M = prev
    # 西山墙湿帘 + 水槽；东山墙两台排风机
    gs.box('r_pad', (0.12, W - 1.0, 1.4), (-hx - 0.08, 0, 1.4))
    gs.box('r_galv', (0.25, W - 0.9, 0.15), (-hx - 0.12, 0, 0.62))
    gs.box('r_galv', (0.2, W - 0.9, 0.1), (-hx - 0.1, 0, 2.15))
    for yy in (-hy / 2, hy / 2):
        gs.box('r_galv', (0.45, 1.4, 1.4), (hx + 0.2, yy, 1.5))
        gs.torus('r_steel', 0.58, 0.012, (hx + 0.43, yy, 1.5), (1, 0, 0), seg=24, tseg=4)
        gs.torus('r_steel', 0.35, 0.008, (hx + 0.43, yy, 1.5), (1, 0, 0), seg=20, tseg=4)
        gs.cyl('r_dark', 0.6, 0.02, (hx + 0.42, yy, 1.5), (1, 0, 0), seg=24)
    gs.box('r_alu', (0.06, 1.8, 2.2), (hx + 0.03, 0, 1.6))                       # 推拉门
    # 栽培床 + 生菜
    for j in range(4):
        y = -hy + 1.4 + j * (W - 2.8) / 3
        gs.box('r_galv', (L - 2.6, 1.3, 0.06), (0.3, y, 0.85))
        for x in (-hx + 1.6, 0.3, hx - 1.0):
            gs.box('r_galv', (0.05, 1.1, 0.8), (x, y, 0.42))
        gs.box('r_soil', (L - 2.7, 1.2, 0.04), (0.3, y, 0.9))
        for i in range(int((L - 3.0) / 0.32)):
            for r in (-0.4, 0.0, 0.4):
                px = -hx + 1.6 + 0.16 + i * 0.32
                m = 'r_leaf' if (i + int(r * 10)) % 3 else 'r_leaf2'
                from .props import lathe
                lathe(gs, m, [(0.04, 0.92), (0.13, 0.98), (0.11, 1.06), (0.0, 1.1)], (px, y + r, 0), seg=6)
    for j in range(5):                                                  # 地面供暖轨道管（两根一组）
        y = -hy + 0.7 + j * (W - 1.4) / 4
        for d in (-0.15, 0.15):
            gs.sweep('heat', [(-hx + 0.4, y + d, 0.25), (hx - 0.4, y + d, 0.25)], 0.026, 8)
        for x in (-hx + 1.0, 0.0, hx - 1.0):
            gs.box('r_galv', (0.06, 0.5, 0.12), (x, y, 0.16))
    for x in (-hx / 2, hx / 2):                                         # 内循环风机
        for yy in (-hy / 2, hy / 2):
            gs.cyl('r_grey', 0.28, 0.35, (x, yy, 3.3), (1, 0, 0), seg=16, caps=False)
            gs.cyl('r_dark', 0.27, 0.01, (x, yy, 3.3), (1, 0, 0), seg=16)
            gs.sweep('r_steel', [(x, yy, 3.6), (x, yy, hg - 0.05)], 0.008, 4)
    gs.box('r_grey', (0.6, 0.3, 1.2), (-hx - 1.2, hy - 1.0, 0.7))                 # 控制箱 + 储水桶
    gs.cyl('r_dark', 0.7, 1.6, (-hx - 1.5, -hy + 1.2, 0.8), seg=20)
    _flush(g, gs, 'gh')
    end()
    return root


# ======================= 楼栋换热机组（预制小室） =======================
def kiosk(tag=None):
    """楼栋换热机组小室（3.0 × 1.6 × 2.3 m）：板换、泵、表计都在柜内，管道从地下进出，旁边一个阀门井。局部 +y 朝建筑。"""
    root = begin('substation', tag)
    g, gs = Geo(), Geo()
    L, W, H = 3.0, 1.6, 2.3
    g.box('r_concrete', (L + 0.4, W + 0.4, 0.3), (0, 0, 0.15))
    g.box('r_panel', (L, W, H), (0, 0, 0.3 + H / 2))
    g.box('r_grey', (L + 0.16, W + 0.16, 0.07), (0, 0, 0.3 + H + 0.035))
    g.box('r_grey', (L + 0.02, W * 0.5, 0.06), (0, 0, 0.3 + H + 0.1))
    gs.box('heat', (L + 0.165, 0.004, 0.05), (0, -(W + 0.165) / 2, 0.3 + H + 0.02))
    for k, xc in enumerate((-L / 4, L / 4)):                            # 正面双开门
        gs.box('r_panel', (L / 2 - 0.08, 0.02, H - 0.25), (xc, -W / 2 - 0.01, 0.3 + H / 2))
        gs.box('r_steel', (0.03, 0.04, 0.15), (xc + (0.55 if k == 0 else -0.55), -W / 2 - 0.035, 0.3 + 1.2))
    gs.box('r_dark', (0.012, 0.022, H - 0.2), (0, -W / 2 - 0.012, 0.3 + H / 2))
    for e in (-1, 1):
        louver(gs, (e * (L / 2 + 0.03), 0, 0.3 + 1.5), (e, 0, 0), 0.9, 0.7)
        louver(gs, (e * (L / 2 + 0.03), 0, 0.3 + 0.6), (e, 0, 0), 0.9, 0.4)
    gs.box('r_sign', (0.5, 0.01, 0.3), (-L / 4, -W / 2 - 0.025, 0.3 + 1.75))
    prev = gs.M
    gs.M = prev @ T((L / 4, -W / 2 - 0.025, 0.3 + 1.75), (math.pi / 2, 0, 0))
    gs.poly('r_yellow', [(-0.11, -0.09), (0.11, -0.09), (0.0, 0.1)], 0, 0.005)
    gs.M = prev
    gs.cyl('r_galv', 0.12, 0.25, (L / 2 - 0.4, 0, 0.3 + H + 0.25), seg=12)           # 排风帽
    gs.sweep('r_galv', [(L / 2 - 0.4, 0, 0.3 + H + 0.38), (L / 2 - 0.4, 0, 0.3 + H + 0.5)], 0, 12, True, True, radii=[0.2, 0.04])
    for x in (-L / 2 + 0.2, L / 2 - 0.2):                                # 吊耳
        gs.box('r_steel', (0.06, 0.1, 0.1), (x, 0, 0.3 + H + 0.12))
    # 阀门井（铸铁井盖 + 井圈）
    gs.cyl('r_concrete', 0.55, 0.12, (L / 2 + 1.0, -0.2, 0.06), seg=20)
    gs.cyl('r_steel', 0.4, 0.04, (L / 2 + 1.0, -0.2, 0.14), seg=20)
    for k in range(5):
        gs.box('r_dark', (0.6, 0.01, 0.004), (L / 2 + 1.0, -0.2 - 0.24 + k * 0.12, 0.162))
    _flush(g, gs, 'kiosk')
    end()
    return root


# ======================= 三座站：按各自场地与负荷布置 =======================
#   站局部坐标：x、y（米），站整体再按 origin + rot 摆到校园里。
#   设备: (区块, 标签, x, y, rz, 参数)
STATIONS = {
    'A': dict(  # 生活区站（夸张 1.25 倍）：西临道路、东北是湖、南临道路 → 设备沿湖西岸南北排、湖南岸东西排；宿舍热水为主 → 大罐 + 热泵提温机房 + 温室
        origin=(0.0, 0.0), rot=0.0, scale=1.25, pivot=(0.0, 0.0), tap=(-2.0, 10.0),
        items=[('datacenter', None, *(6.4, -18.0), math.pi / 2, dict(rows=(('it', 'it'), ('it', 'elec')))),
               ('heatpump', None, *(6.4, 3.2), 0.0, {}),
               ('exchanger', 'a', *(2.4, 14.8), math.pi / 2, {}),
               ('exchanger', 'b', *(8.8, 14.8), math.pi / 2, {}),
               ('buffer_tank', None, *(21.6, -18.4), 0.0, dict(R=2.5, Hs=6.4)),
               ('cooler', 'a', *(25.6, -29.6), 0.0, {}),
               ('cooler', 'b', *(38.0, -29.6), 0.0, {}),
               ('cooler', 'c', *(50.4, -29.6), 0.0, {}),
               ('power', 'a', *(27.68, -20.8), math.pi / 2, {}),
               ('greenhouse', None, *(9.76, 24.8), 0.0, dict(f=0.7))],
        trenches=[[(-2.0, 10.0), (16.4, 10.0), (16.4, -26.08), (56.0, -26.08)], [(12.32, -18.0), (16.4, -18.0)],
                  [(8.6, 8.32), (8.6, 10.0)], [(9.8, 8.32), (9.8, 10.0)],
                  [(3.84, 10.0), (3.84, 11.04)], [(10.24, 10.0), (10.24, 11.04)],
                  [(21.6, -21.84), (21.6, -26.08)],
                  [(31.04, -26.08), (31.04, -28.96)], [(43.44, -26.08), (43.44, -28.96)], [(55.84, -26.08), (55.84, -28.96)]],
        cables=[[(25.76, -16.8), (25.2, -13.6), (12.48, -13.6)]],
        lights=[(-2.4, -6.4), (14.4, -32.0), (56.4, -23.6), (17.44, 3.2), (-1.6, 19.2), (35.2, -26.08)],
    ),
    'B': dict(  # 南区站（夸张 1.6 倍）：东北临斜向道路，整站顺路布置；200 kW，室外模块热泵，2 台干冷器
        origin=(-48.0, -509.0), rot=math.radians(-36.0), scale=1.6, pivot=(-22.0, 0.0), tap=(-22.0, 12.0),
        items=[('datacenter', None, 5.0, 0.0, math.pi, dict(rows=(('it', 'it'), (None, 'elec')))),
               ('exchanger', 'a', 27.0, 4.0, -math.pi / 2, {}),
               ('buffer_tank', None, 35.0, 5.5, math.pi, dict(R=2.0, Hs=5.2)),
               ('hp_modules', None, 18.0, 18.5, math.pi, dict(n=2)),
               ('cooler', 'a', -9.0, 18.5, 0.0, {}),
               ('cooler', 'b', 3.5, 18.5, 0.0, {}),
               ('power', 'a', -22.0, 4.0, math.pi / 2, {}),
               ('bess', None, -12.0, -8.0, 0.0, {}),
               ('pv_canopy', None, -12.0, -17.0, 0.0, {})],
        trenches=[[(-22.0, 12.0), (37.0, 12.0)], [(5.0, 6.4), (5.0, 12.0)], [(-3.55, 12.0), (-3.55, 18.5)], [(8.95, 12.0), (8.95, 18.5)],
                  [(25.6, 7.9), (25.6, 12.0)], [(35.0, 8.4), (35.0, 12.0)], [(17.0, 12.0), (17.0, 17.1)], [(14.3, 17.1), (20.2, 17.1)]],
        cables=[[(-20.4, 4.0), (-8.7, 4.0)], [(-20.4, 2.0), (-12.0, 2.0), (-12.0, -5.6)]],
        lights=[(-26.0, 12.0), (12.0, 24.0), (40.0, 12.0), (14.0, -8.0)],
    ),
    'C': dict(  # 学院区站（夸张 1.8 倍）：北临东西向主路，一字排开；150 kW，冬季采暖为主（45℃ 直供，无热泵），夏季靠 3 台干冷器
        origin=(-704.0, -99.0), rot=0.0, scale=1.8, pivot=(20.0, 25.0), tap=(-33.0, 18.0),
        items=[('datacenter', None, -8.0, 6.0, math.pi, dict(rows=(('it', 'elec'),))),
               ('exchanger', 'a', 12.0, 8.0, -math.pi / 2, {}),
               ('buffer_tank', None, 20.0, 7.0, math.pi, dict(R=2.0, Hs=5.2)),
               ('cooler', 'a', -26.0, 25.0, 0.0, {}),
               ('cooler', 'b', -14.0, 25.0, 0.0, {}),
               ('cooler', 'c', -2.0, 25.0, 0.0, {}),
               ('power', 'a', -28.0, 6.0, math.pi / 2, {}),
               ('bess', None, -14.0, -3.0, 0.0, {}),
               ('pv_canopy', None, -2.0, -12.0, 0.0, {})],
        trenches=[[(-33.0, 18.0), (24.0, 18.0)], [(-8.0, 9.6), (-8.0, 18.0)], [(10.6, 11.9), (10.6, 18.0)], [(20.0, 9.9), (20.0, 18.0)],
                  [(-20.55, 18.0), (-20.55, 25.0)], [(-8.55, 18.0), (-8.55, 25.0)], [(3.45, 18.0), (3.45, 25.0)]],
        cables=[[(-26.6, 6.0), (-21.6, 6.0)], [(-26.6, 3.5), (-26.6, -3.0), (-18.2, -3.0)]],
        lights=[(-34.0, 18.0), (-6.0, 30.0), (26.0, 18.0), (2.0, -2.0)],
    ),
    'A2': dict(  # 工博A 南侧配套区（隔南路）：10 kV 开闭所、能源管理中心、储能舱、定压补水及水处理
        origin=(15.0, -72.0), rot=0.0, scale=1.15, pivot=(0.0, 0.0), tap=(9.4, -5.1),
        items=[('emc', None, -6.0, 5.2, math.pi / 2, {}),
               ('switchgear', None, 6.6, 6.0, math.pi / 2, {}),
               ('bess', None, -6.0, -6.0, 0.0, {}),
               ('makeup', None, 6.0, -6.0, 0.0, {})],
        trenches=[[(9.4, -5.6), (9.4, -4.6)]],
        cables=[[(3.0, 6.0), (1.0, 6.0), (1.0, -6.0), (-1.8, -6.0)], [(7.5, 0.0), (7.5, -3.4)]],
        lights=[(-10.5, -12.0), (11.0, 13.0), (11.0, -12.0)],
    ),
    'D': dict(  # 既有算力接入站（候选）：济事楼（软件学院）机房 / GPU 实验室余热 → 热泵提到 45℃ → 工博环线
        origin=(-333.1, -663.9), rot=math.pi / 2, scale=1.25, pivot=(0.0, 0.0), tap=(-9.0, -1.4), src='济事楼',
        items=[('hp_modules', None, -3.0, 0.0, math.pi, dict(n=2)),
               ('exchanger', 'a', 6.0, 0.0, math.pi / 2, {})],
        trenches=[[(-9.0, -1.4), (3.0, -1.4)], [(7.4, -3.9), (7.4, -1.4), (3.0, -1.4)]],
        cables=[], lights=[(-9.5, 5.0), (9.5, -5.0)],
    ),
    'E': dict(  # 既有算力接入站（候选）：智信馆（电子与信息工程学院）机房 / GPU 实验室余热
        origin=(-473.4, 25.9), rot=0.0, scale=1.25, pivot=(0.0, 0.0), tap=(-9.0, -1.4), src='智信馆',
        items=[('hp_modules', None, -3.0, 0.0, math.pi, dict(n=2)),
               ('exchanger', 'a', 6.0, 0.0, math.pi / 2, {})],
        trenches=[[(-9.0, -1.4), (3.0, -1.4)], [(7.4, -3.9), (7.4, -1.4), (3.0, -1.4)]],
        cables=[], lights=[(-9.5, 5.0), (9.5, -5.0)],
    ),
}
BUILD = {'datacenter': datacenter, 'heatpump': heatpump, 'exchanger': exchanger, 'buffer_tank': buffer_tank,
         'cooler': cooler, 'power': power, 'hp_modules': hp_modules, 'greenhouse': greenhouse}
from . import infra as _infra
BUILD.update(bess=_infra.bess, switchgear=_infra.switchgear, emc=_infra.emc, makeup=_infra.makeup, pv_canopy=_infra.pv_canopy)


def footprint(name, prm):
    """设备在自身局部坐标下的混凝土基础范围 (xmin, xmax, ymin, ymax)，外扩 1 m 作为检修场地。"""
    f = prm.get('f', 1.0)
    if f != 1.0:
        return tuple(v * f for v in footprint(name, {k: v for k, v in prm.items() if k != 'f'}))
    if name == 'datacenter':
        hx, y0, y1 = dc_extent(prm.get('rows', DC_ROWS))
        return (-hx - 0.5, hx + 0.5, y0 - 0.5, y1 + 0.5)
    if name == 'buffer_tank':
        r = prm.get('R', 2.5) + 1.4
        return (-r, r, -r, r)
    return {'heatpump': (-8.2, 8.2, -5.7, 5.7), 'exchanger': (-4.6, 4.3, -2.8, 2.8), 'cooler': (-5.6, 6.2, -2.0, 2.0),
            'power': (-4.4, 4.4, -2.4, 2.4), 'hp_modules': (-5.0, 5.0, -1.8, 2.6), 'greenhouse': (-10.2, 9.4, -5.6, 5.6),
            'bess': (-4.0, 4.0, -2.2, 2.2), 'switchgear': (-6.0, 6.0, -4.8, 3.5), 'emc': (-8.0, 8.0, -6.4, 4.8),
            'makeup': (-4.4, 4.4, -2.6, 2.6), 'pv_canopy': (-6.8, 6.8, -3.2, 3.2)}[name]


def to_world(sid, x, y):
    """站局部 → 世界：先按 pivot 夸张放大 scale 倍，再旋转 rot、平移到 origin。"""
    st = STATIONS[sid]
    k = st.get('scale', 1.0); px, py = st.get('pivot', (0.0, 0.0))
    x, y = px + k * (x - px), py + k * (y - py)
    c, s = math.cos(st['rot']), math.sin(st['rot'])
    return (st['origin'][0] + c * x - s * y, st['origin'][1] + s * x + c * y)


def station_rects(sid, margin=0.0):
    """各设备基础在世界坐标下的四个角（用于避让树木 / 路灯、校验是否压路）。"""
    out = []
    for name, t, x, y, rz, prm in STATIONS[sid]['items']:
        x0, x1, y0, y1 = footprint(name, prm)
        x0 -= margin; x1 += margin; y0 -= margin; y1 += margin
        c, s = math.cos(rz), math.sin(rz)
        out.append([to_world(sid, x + c * px - s * py, y + s * px + c * py) for px, py in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
    return out


def yard(sid='A', offset=None):
    """按 STATIONS[sid] 建一座站：设备 + 各自的混凝土基础（不做围墙、不做整块大地坪）+ 管沟 + 电缆沟 + 灯杆 + 道具。"""
    st = STATIONS[sid]
    ox, oy = st['origin']; rot = st['rot']
    roots = []
    for name, t, x, y, rz, prm in st['items']:
        tag = t if sid == 'A' else f'{sid}{t or ""}'
        f = prm.get('f', 1.0)
        r = BUILD[name](tag, **{kk: v for kk, v in prm.items() if kk != 'f'})
        wx, wy = to_world(sid, x, y)
        k = st.get('scale', 1.0)
        r.location = (wx, wy, PAD_Z * k)
        r.rotation_euler = (0, 0, rz + rot)
        r.scale = (k * f, k * f, k * f)
        roots.append(r)
    root = begin('yard', sid)
    root.location = (ox, oy, 0); root.rotation_euler = (0, 0, rot)
    g, gs = Geo(), Geo()
    k = st.get('scale', 1.0); px, py = st.get('pivot', (0.0, 0.0))
    g.M = gs.M = T((px, py, 0)) @ Matrix.Diagonal((k, k, k, 1.0)) @ T((-px, -py, 0))   # 整站夸张放大
    for name, t, x, y, rz, prm in st['items']:                          # 每台设备自己的混凝土基础 + 伸缩缝
        x0, x1, y0, y1 = footprint(name, prm)
        prev = g.M; g.M = prev @ T((x, y, 0), (0, 0, rz))
        g.box('r_concrete', (x1 - x0, y1 - y0, PAD_Z), ((x0 + x1) / 2, (y0 + y1) / 2, PAD_Z / 2))
        g.M = prev
        prev = gs.M; gs.M = prev @ T((x, y, 0), (0, 0, rz))
        xx = x0 + 6.0
        while xx < x1 - 1.0:
            gs.box('r_joint', (0.012, y1 - y0 - 0.1, 0.004), (xx, (y0 + y1) / 2, PAD_Z + 0.001)); xx += 6.0
        gs.M = prev
    for path in st['trenches']:                                         # 管沟：两侧混凝土沟沿 + 钢格栅盖板
        for a, b in zip(path, path[1:]):
            a3, b3 = Vector((*a, 0)), Vector((*b, 0))
            L = (b3 - a3).length; d = (b3 - a3).normalized(); n = Vector((-d.y, d.x, 0))
            for k in (-1, 1):
                g.box('r_concrete', (L + 1.6, 0.18, PAD_Z + 0.02), (a3 + b3) / 2 + n * k * 0.74 + Vector((0, 0, (PAD_Z + 0.02) / 2)),
                      rot=(0, 0, math.atan2(d.y, d.x)))
        trench(gs, path)
    for path in st['cables']:
        cable_trench(gs, path)
    tx, ty = st['tap']                                                  # 外网接口阀门井
    g.box('r_concrete', (2.0, 2.0, 0.35), (tx - 0.6, ty, 0.175))
    gs.box('r_steel', (1.4, 1.4, 0.03), (tx - 0.6, ty, 0.36))
    for k in range(-3, 4):
        gs.box('r_dark', (1.3, 0.01, 0.004), (tx - 0.6, ty + k * 0.18, 0.377))
    for x, y in st['lights']:                                           # 灯杆 + 监控
        gs.cyl('r_concrete', 0.3, 0.5, (x, y, 0.25), seg=12)
        gs.cyl('r_galv', 0.09, 8.0, (x, y, 4.4), seg=12, r2=0.06)
        gs.sweep('r_galv', [(x, y, 8.2), (x + 0.9, y, 8.35)], 0.04, 8)
        gs.box('r_grey', (0.7, 0.32, 0.1), (x + 1.1, y, 8.33))
        gs.box('r_light', (0.6, 0.26, 0.01), (x + 1.1, y, 8.275))
        gs.box('r_white', (0.32, 0.12, 0.12), (x - 0.25, y, 6.2), rot=(0, 0.3, math.pi))
    rects = []
    for name, t, x, y, rz, prm in st['items']:
        x0, x1, y0, y1 = footprint(name, prm)
        rects.append((x, y, rz, x0, x1, y0, y1))
    def zat(px, py):                                                  # 道具落在设备基础上还是草地上
        for x, y, rz, x0, x1, y0, y1 in rects:
            c, sn = math.cos(-rz), math.sin(-rz)
            lx, ly = c * (px - x) - sn * (py - y), sn * (px - x) + c * (py - y)
            if x0 <= lx <= x1 and y0 <= ly <= y1:
                return PAD_Z
        return 0.0
    from . import props
    props.station_props(gs, sid, zat)
    g.flush('yard.body', bevel=0.01)
    gs.flush('yard.detail')
    end()
    return roots + [root]


def tap_world(sid):
    return to_world(sid, *STATIONS[sid]['tap'])
