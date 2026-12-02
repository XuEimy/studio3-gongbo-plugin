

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
        gs.box('r_dark', (0.25, 0.01, 0.15), (x + L / 2 + 0.33, -0.13, 0.25 + 1.3)) if False else None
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
        for k in range(spans):
            yc = -hy + bay * (k + 0.5)
            g.poly('r_gglass', [(yc - bay / 2, hg), (yc + bay / 2, hg), (yc, ridge)], 0, 0.012) if False else None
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
    'A': dict(  # 生活区站：西临道路、东北临湖；宿舍热水为主 → 大蓄热罐 + 热泵提温机房 + 温室
        origin=(0.0, 0.0), rot=0.0, tap=(-5.0, 4.2),
        items=[('datacenter', None, 8.0, -26.0, math.pi / 2, dict(rows=(('it', 'it'), ('it', 'elec')))),
               ('heatpump', None, 3.0, -4.5, 0.0, {}),
               ('exchanger', 'a', -1.6, 8.7, math.pi / 2, {}),
               ('exchanger', 'b', 2.6, 8.7, math.pi / 2, {}),
               ('buffer_tank', None, 12.0, 8.0, 0.0, dict(R=2.5, Hs=6.4)),
               ('cooler', 'a', 24.0, -40.0, math.pi / 2, {}),
               ('cooler', 'b', 24.0, -28.5, math.pi / 2, {}),
               ('cooler', 'c', 24.0, -17.0, math.pi / 2, {}),
               ('power', 'a', 33.0, -35.0, 0.0, {}),
               ('power', 'b', 33.0, -26.0, 0.0, {}),
               ('greenhouse', None, 8.0, 27.0, 0.0, {})],
        trenches=[[(-5.0, 4.2), (16.5, 4.2), (16.5, -35.6)], [(13.6, -26.0), (16.5, -26.0)],
                  [(16.5, -34.55), (25.0, -34.55)], [(16.5, -23.05), (25.0, -23.05)], [(16.5, -11.55), (25.0, -11.55)],
                  [(5.2, 0.2), (5.2, 4.2)], [(6.4, 0.2), (6.4, 4.2)]],
        cables=[[(29.6, -35.0), (28.6, -35.0), (28.6, -10.5), (11.0, -10.5), (11.0, -12.3)], [(29.6, -26.0), (28.6, -26.0)]],
        lights=[(-3.5, -40.0), (19.0, -46.0), (36.0, -40.0), (36.0, -18.0), (19.0, 1.0), (-3.5, -12.0)],
    ),
    'B': dict(  # 南区站：东北临斜向道路，整站顺路布置；200 kW，室外模块热泵，2 台干冷器
        origin=(-48.0, -509.0), rot=math.radians(-36.0), tap=(-22.0, 12.0),
        items=[('datacenter', None, 5.0, 0.0, math.pi, dict(rows=(('it', 'it'), (None, 'elec')))),
               ('exchanger', 'a', 27.0, 4.0, -math.pi / 2, {}),
               ('buffer_tank', None, 35.0, 5.5, math.pi, dict(R=2.0, Hs=5.2)),
               ('hp_modules', None, 18.0, 18.5, math.pi, dict(n=2)),
               ('cooler', 'a', -9.0, 18.5, 0.0, {}),
               ('cooler', 'b', 3.5, 18.5, 0.0, {}),
               ('power', 'a', -22.0, 4.0, math.pi / 2, {})],
        trenches=[[(-22.0, 12.0), (37.0, 12.0)], [(5.0, 6.4), (5.0, 12.0)], [(-3.55, 12.0), (-3.55, 18.5)], [(8.95, 12.0), (8.95, 18.5)],
                  [(26.0, 7.9), (26.0, 12.0)], [(35.0, 8.4), (35.0, 12.0)], [(17.0, 12.0), (17.0, 17.0)], [(19.5, 12.0), (19.5, 17.0)]],
        cables=[[(-20.4, 4.0), (-8.7, 4.0)]],
        lights=[(-26.0, 12.0), (12.0, 24.0), (40.0, 12.0), (14.0, -8.0)],
    ),
    'C': dict(  # 学院区站：北临东西向主路，一字排开；150 kW，冬季采暖为主（45℃ 直供，无热泵），夏季靠 3 台干冷器
        origin=(-704.0, -99.0), rot=0.0, tap=(-33.0, 18.0),
        items=[('datacenter', None, -8.0, 6.0, math.pi, dict(rows=(('it', 'elec'),))),
               ('exchanger', 'a', 12.0, 8.0, -math.pi / 2, {}),
               ('buffer_tank', None, 20.0, 7.0, math.pi, dict(R=2.0, Hs=5.2)),
               ('cooler', 'a', -26.0, 25.0, 0.0, {}),
               ('cooler', 'b', -14.0, 25.0, 0.0, {}),
               ('cooler', 'c', -2.0, 25.0, 0.0, {}),
               ('power', 'a', -28.0, 6.0, math.pi / 2, {})],
        trenches=[[(-33.0, 18.0), (24.0, 18.0)], [(-8.0, 9.6), (-8.0, 18.0)], [(11.0, 11.9), (11.0, 18.0)], [(20.0, 9.9), (20.0, 18.0)],
                  [(-20.55, 18.0), (-20.55, 25.0)], [(-8.55, 18.0), (-8.55, 25.0)], [(3.45, 18.0), (3.45, 25.0)]],
        cables=[[(-26.6, 6.0), (-21.6, 6.0)]],
        lights=[(-34.0, 18.0), (-6.0, 30.0), (26.0, 18.0), (2.0, -2.0)],
    ),
}
BUILD = {'datacenter': datacenter, 'heatpump': heatpump, 'exchanger': exchanger, 'buffer_tank': buffer_tank,
         'cooler': cooler, 'power': power, 'hp_modules': hp_modules, 'greenhouse': greenhouse}


def footprint(name, prm):
    """设备在自身局部坐标下的混凝土基础范围 (xmin, xmax, ymin, ymax)，外扩 1 m 作为检修场地。"""
    if name == 'datacenter':
        hx, y0, y1 = dc_extent(prm.get('rows', DC_ROWS))
        return (-hx - 0.5, hx + 0.5, y0 - 0.5, y1 + 0.5)
    if name == 'buffer_tank':
        r = prm.get('R', 2.5) + 1.4
        return (-r, r, -r, r)
    return {'heatpump': (-8.2, 8.2, -5.7, 5.7), 'exchanger': (-4.6, 4.3, -2.8, 2.8), 'cooler': (-5.6, 6.2, -2.0, 2.0),
            'power': (-4.4, 4.4, -2.4, 2.4), 'hp_modules': (-5.0, 5.0, -1.8, 2.6), 'greenhouse': (-10.2, 9.4, -5.6, 5.6)}[name]


def to_world(sid, x, y):
    st = STATIONS[sid]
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
        r = BUILD[name](tag, **prm)
        wx, wy = to_world(sid, x, y)
        r.location = (wx, wy, PAD_Z)
        r.rotation_euler = (0, 0, rz + rot)
        roots.append(r)
    root = begin('yard', sid)
    root.location = (ox, oy, 0); root.rotation_euler = (0, 0, rot)
    g, gs = Geo(), Geo()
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
    from . import props
    props.station_props(gs, sid)
    g.flush('yard.body', bevel=0.01)
    gs.flush('yard.detail')
    end()
    return roots + [root]


def tap_world(sid):
    return to_world(sid, *STATIONS[sid]['tap'])
