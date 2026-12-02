"""能源站“真实感”建模工具：真实材质 + 合并网格的几何构建器 + 工业零件库。

和白膜楼的区别
  * 尺度：全部按真实尺寸（人能走的梯子、1.1 m 栏杆、DN 管径），不再整体放大；
    设备要显眼就用真实的大设备（更多集装箱、更大的干冷器），而不是把小设备放大 2 倍。
  * 材质：漆面钢板、镀锌钢、铝皮保温、混凝土、橡胶、不锈钢板片……用金属度/粗糙度区分，
    彩色只出现在真实会有颜色的地方：管道色环（橙=供水、浅橙=回水）、蓝色换热器框架、红色阀门手轮、黄色安全栏杆。
  * 几何：一个设备的零件按材质合并成少量网格（Geo），渲染快、导出 glTF 也小。
"""
import math
import bpy
from mathutils import Vector, Matrix, Euler
from . import common

# ---------------- 材质 ----------------
#   名称: (sRGB, 金属度, 粗糙度)
RMATS = {
    'r_paint':   ('#E3E5E2', 0.0, 0.40),   # 集装箱 / 设备外壳白色面漆
    'r_panel':   ('#D5D8D7', 0.0, 0.45),   # 彩钢夹芯板
    'r_grey':    ('#9A9FA3', 0.0, 0.45),   # 灰色面漆（柜体、包边）
    'r_dark':    ('#3A3F44', 0.0, 0.50),   # 深灰（孔洞、缝、格栅底）
    'r_galv':    ('#A6ABAE', 0.85, 0.40),  # 热镀锌钢（管廊、栏杆、支架）
    'r_alu':     ('#CBD0D3', 1.0, 0.30),   # 铝皮保温外护
    'r_ss':      ('#C3C7CA', 0.95, 0.24),  # 不锈钢（板式换热器板片）
    'r_steel':   ('#5F656A', 0.8, 0.42),   # 钢件（螺栓、电机）
    'r_concrete': ('#C2BEB6', 0.0, 0.92),
    'r_joint':   ('#8E8A83', 0.0, 0.95),   # 混凝土伸缩缝
    'r_pit':     ('#6A6C6B', 0.0, 0.95),   # 管沟沟底（透过格栅看到）
    'r_blue':    ('#2B5C9C', 0.0, 0.34),   # 换热器框架、水泵
    'r_red':     ('#B3302A', 0.0, 0.38),   # 阀门手轮、消防
    'r_yellow':  ('#E5AE0E', 0.0, 0.42),   # 安全栏杆、联轴器罩、防撞柱
    'r_rubber':  ('#202325', 0.0, 0.75),   # 电缆、风机叶片
    'r_louver':  ('#7A8085', 0.4, 0.45),
    'r_fin':     ('#AEB8BC', 0.9, 0.34),   # 换热翅片
    'r_roof':    ('#B7BABB', 0.0, 0.85),   # 屋面卷材
    'r_sign':    ('#F2F2EF', 0.0, 0.50),
    'r_glass':   ('#DCE6EA', 0.0, 0.05),
    'r_dc':      ('#6E5CE8', 0.0, 0.38),   # 算力舱识别色带（细条）
    'r_cool':    ('#3AA3DC', 0.0, 0.38),   # 干冷器识别色带
    'r_light':   ('#FFF6E0', 0.0, 0.30),   # 灯具发光面
}


def rmat(name):
    if name in ('heat', 'ret', 'elec', 'trunk', 'green', 'glass', 'clay'):
        return common.mat(name)
    m = bpy.data.materials.get(name)
    if m:
        return m
    hx, metal, rough = RMATS[name]
    col = common.hexc(hx)
    m = bpy.data.materials.new(name)
    m.diffuse_color = col; m.metallic = metal; m.roughness = rough
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = col
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    if name == 'r_paint':                                   # 面漆：一层很薄的清漆
        common._setin(b, 0.25, 'Coat Weight')
        common._setin(b, 0.2, 'Coat Roughness')
    if name == 'r_glass':
        common._setin(b, 0.9, 'Transmission Weight', 'Transmission')
        common._setin(b, 1.45, 'IOR')
    if name == 'r_light':
        common._setin(b, col, 'Emission Color', 'Emission')
        common._setin(b, 2.0, 'Emission Strength')
    if name in ('r_concrete', 'r_galv', 'r_alu', 'r_panel'):
        # 轻微的颜色/粗糙度起伏，避免“塑料感”的完全均匀表面（只影响 Cycles，glTF 只取基础值）
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = 1.6 if name == 'r_concrete' else 0.6
        common._setin(nz, 8.0, 'Detail')
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        lo, hi = (0.93, 1.04) if name == 'r_concrete' else (0.96, 1.03)
        ramp.color_ramp.elements[0].color = tuple(c * lo for c in col[:3]) + (1,)
        ramp.color_ramp.elements[1].color = tuple(min(1, c * hi) for c in col[:3]) + (1,)
        nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
        rr = nt.nodes.new('ShaderNodeMapRange')
        rr.inputs['To Min'].default_value = rough * 0.85; rr.inputs['To Max'].default_value = min(1, rough * 1.15)
        nt.links.new(nz.outputs['Fac'], rr.inputs['Value'])
        nt.links.new(rr.outputs['Result'], b.inputs['Roughness'])
    return m


# ---------------- 几何构建器 ----------------
def T(loc=(0, 0, 0), rot=(0, 0, 0)):
    return Matrix.Translation(Vector(loc)) @ Euler(rot).to_matrix().to_4x4()


def axis_matrix(axis):
    """把局部 z 轴转到 axis 方向的旋转矩阵（4×4）。"""
    a = Vector(axis).normalized()
    return Vector((0, 0, 1)).rotation_difference(a).to_matrix().to_4x4()


class Geo:
    """按材质累积几何，最后合并成一个多材质网格对象。M 是当前的放置矩阵（可嵌套）。"""

    def __init__(self):
        self.parts = {}
        self.M = Matrix.Identity(4)

    def push(self, M):
        prev = self.M
        self.M = self.M @ M
        return prev

    def _put(self, m, verts, faces, smooth):
        V, F, S = self.parts.setdefault(m, ([], [], []))
        o = len(V)
        V.extend(tuple(self.M @ Vector(v)) for v in verts)
        F.extend(tuple(i + o for i in f) for f in faces)
        S.extend([smooth] * len(faces))

    # —— 基本体 ——
    def box(self, m, size, loc, rot=(0, 0, 0)):
        sx, sy, sz = (s / 2 for s in size)
        M = T(loc, rot)
        verts = [tuple(M @ Vector((x, y, z))) for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)]
        faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        self._put(m, verts, faces, False)

    def poly(self, m, pts, z0, z1):
        """逆时针平面多边形拉伸（屋面山墙、三角警示牌等）。pts 为 (x, y)。"""
        n = len(pts)
        verts = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
        faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
        faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        self._put(m, verts, faces, False)

    def sweep(self, m, pts, r, seg=12, caps=True, smooth=True, radii=None):
        """沿折线扫掠圆截面（平行移动标架，拐角不扭）。radii 可逐点给半径（锥体）。"""
        P = [Vector(p) for p in pts]
        n = len(P)
        if n < 2:
            return
        Tg = []
        for i in range(n):
            if i == 0:
                t = P[1] - P[0]
            elif i == n - 1:
                t = P[-1] - P[-2]
            else:
                t = (P[i + 1] - P[i]).normalized() + (P[i] - P[i - 1]).normalized()
            Tg.append(t.normalized() if t.length > 1e-9 else Vector((0, 0, 1)))
        ref = Vector((0, 0, 1)) if abs(Tg[0].z) < 0.9 else Vector((1, 0, 0))
        N = Tg[0].cross(ref).normalized()
        verts = []
        for i in range(n):
            if i:
                v = Tg[i - 1].cross(Tg[i])
                if v.length > 1e-7:
                    N = Matrix.Rotation(Tg[i - 1].angle(Tg[i]), 3, v.normalized()) @ N
            B = Tg[i].cross(N)
            ri = radii[i] if radii else r
            for k in range(seg):
                a = 2 * math.pi * k / seg
                verts.append(tuple(P[i] + (N * math.cos(a) + B * math.sin(a)) * ri))
        faces = []
        for i in range(n - 1):
            for k in range(seg):
                a, b = i * seg + k, i * seg + (k + 1) % seg
                faces.append((a, b, b + seg, a + seg))
        self._put(m, verts, faces, smooth)
        if caps:
            s0 = verts[:seg]; s1 = verts[-seg:]
            self._put(m, s0, [tuple(range(seg - 1, -1, -1))], False)
            self._put(m, s1, [tuple(range(seg))], False)

    def cyl(self, m, r, h, loc, axis=(0, 0, 1), seg=16, r2=None, caps=True):
        a = Vector(axis).normalized()
        c = Vector(loc)
        self.sweep(m, [c - a * h / 2, c + a * h / 2], r, seg, caps, True, None if r2 is None else [r, r2])

    def torus(self, m, R, r, loc, axis=(0, 0, 1), seg=32, tseg=6, arc=(0.0, 2 * math.pi)):
        M = T(loc) @ axis_matrix(axis)
        full = abs(arc[1] - arc[0] - 2 * math.pi) < 1e-6
        n = seg if full else seg + 1
        verts = []
        for i in range(n):
            u = arc[0] + (arc[1] - arc[0]) * i / seg
            cu, su = math.cos(u), math.sin(u)
            for k in range(tseg):
                v = 2 * math.pi * k / tseg
                rr = R + r * math.cos(v)
                verts.append(tuple(M @ Vector((rr * cu, rr * su, r * math.sin(v)))))
        faces = []
        for i in range(seg):
            i2 = (i + 1) % n if full else i + 1
            for k in range(tseg):
                k2 = (k + 1) % tseg
                faces.append((i * tseg + k, i2 * tseg + k, i2 * tseg + k2, i * tseg + k2))
        self._put(m, verts, faces, True)

    def strip(self, m, prof, z0, z1):
        """竖向拉伸一条平面折线（波纹板、压型钢板墙）。prof: [(x, y)…]，外侧法线在行进方向右手侧。"""
        verts = []
        for x, y in prof:
            verts += [(x, y, z0), (x, y, z1)]
        faces = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(prof) - 1)]
        self._put(m, verts, faces, False)

    # —— 输出 ——
    def flush(self, name, bevel=0.0):
        if not self.parts:
            return None
        V, F, S, MI, mats = [], [], [], [], []
        for mi, (m, (v, f, s)) in enumerate(self.parts.items()):
            o = len(V)
            V += v; F += [tuple(i + o for i in ff) for ff in f]; S += s; MI += [mi] * len(f)
            mats.append(m)
        me = bpy.data.meshes.new(common._n(name))
        me.from_pydata(V, [], F)
        me.polygons.foreach_set('use_smooth', S)
        me.polygons.foreach_set('material_index', MI)
        for m in mats:
            me.materials.append(rmat(m))
        me.validate(); me.update()
        o = bpy.data.objects.new(common._n(name), me)
        common._add(o)
        if bevel:
            md = o.modifiers.new('bevel', 'BEVEL')
            md.width = bevel; md.segments = 1; md.limit_method = 'ANGLE'; md.angle_limit = math.radians(40)
            md.harden_normals = False
        self.parts = {}
        return o


# ---------------- 折线工具 ----------------
def rounded(pts, R, k=5):
    """折线拐角改成半径 R 的弯头（二次贝塞尔近似圆弧）。"""
    P = [Vector(p) for p in pts]
    if len(P) < 3:
        return [tuple(p) for p in P]
    out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]
        u1, u2 = (b - a), (c - b)
        if u1.length < 1e-6 or u2.length < 1e-6:
            continue
        ang = u1.angle(u2)
        if ang < 1e-3:
            out.append(b); continue
        d = min(R * math.tan(ang / 2), 0.45 * u1.length, 0.45 * u2.length)
        p0, p2 = b - u1.normalized() * d, b + u2.normalized() * d
        for j in range(k + 1):
            t = j / k
            out.append(p0 * (1 - t) ** 2 + b * 2 * (1 - t) * t + p2 * t * t)
    out.append(P[-1])
    return [tuple(p) for p in out]


def segs(pts):
    P = [Vector(p) for p in pts]
    return [(P[i], P[i + 1]) for i in range(len(P) - 1)]


# ---------------- 零件库 ----------------
def flange(g, c, axis, r, m='r_steel', bolts=8):
    """法兰：一片厚盘 + 一圈螺栓。r 为管外径。"""
    a = Vector(axis).normalized(); c = Vector(c)
    R = r * 1.85 + 0.03
    g.cyl(m, R, 0.035, c, a, seg=24)
    ref = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
    u = a.cross(ref).normalized(); v = a.cross(u)
    for i in range(bolts):
        t = 2 * math.pi * (i + 0.5) / bolts
        p = c + (u * math.cos(t) + v * math.sin(t)) * (R - 0.03)
        g.cyl('r_steel', 0.011, 0.075, p, a, seg=6)


def valve(g, c, axis, r, up=(0, 0, 1), m='r_grey'):
    """对夹蝶阀：阀体 + 两侧法兰 + 阀杆 + 蜗轮箱 + 红色手轮。"""
    a = Vector(axis).normalized(); c = Vector(c); u = Vector(up).normalized()
    if abs(a.dot(u)) > 0.9:
        u = a.cross(Vector((1, 0, 0))).normalized()
    g.cyl(m, r * 1.45, 0.07, c, a, seg=20)
    flange(g, c - a * 0.055, a, r, 'r_grey'); flange(g, c + a * 0.055, a, r, 'r_grey')
    top = c + u * (r * 1.45 + 0.12)
    g.cyl(m, 0.03, (top - c).length, (c + top) / 2, u, seg=8)
    w = a.cross(u)
    g.box('r_blue', (0.16, 0.12, 0.12), top + u * 0.06, rot=u.to_track_quat('Z', 'X').to_euler())
    hw = top + u * 0.06 + w * 0.12
    g.torus('r_red', 0.11, 0.012, hw, w, seg=20, tseg=5)
    for k in range(3):
        t = 2 * math.pi * k / 3
        q = hw + (a * math.cos(t) + u * math.sin(t)) * 0.11
        g.sweep('r_red', [hw, q], 0.007, 5, False)
    g.cyl('r_red', 0.02, 0.05, hw, w, seg=8)


def pipe(g, pts, r, kind='heat', ins=0.05, bend=None, bands=3.5, band_len=0.22):
    """保温管：铝皮外护 + 间隔色环（kind=heat 供水 / ret 回水 / None 不加）。返回圆角后的折线。"""
    R = r + ins
    path = rounded(pts, bend or max(0.5, R * 3.0))
    g.sweep('r_alu', path, R, 16, True, True)
    if kind and bands:
        acc = bands / 2
        for a, b in segs(path):
            L = (b - a).length
            if L < band_len * 2:
                acc -= L; continue
            d = (b - a).normalized()
            t = acc
            while t + band_len < L:
                if t > 0.1:
                    p0 = a + d * t
                    g.sweep(kind, [p0, p0 + d * band_len], R + 0.008, 16, True, True)
                    # 流向箭头：色环后面一个小三角（用扁锥体近似）
                    p1 = p0 + d * (band_len + 0.12)
                    g.sweep(kind, [p1, p1 + d * 0.16], R + 0.006, 12, True, True, radii=[R + 0.006, R * 0.3])
                t += bands
            acc = t - L
    return path


def shoe(g, p, r, z_beam):
    """管托：管道下的 T 形钢托，坐在管廊横梁上。"""
    p = Vector(p)
    h = p.z - r - z_beam
    if h > 0.02:
        g.box('r_galv', (0.25, 0.02, h), (p.x, p.y, z_beam + h / 2))
        g.box('r_galv', (0.25, 0.14, 0.012), (p.x, p.y, z_beam + 0.006))


def railing(g, pts, h=1.1, m='r_yellow', post=1.5, toe=True):
    """工业栏杆：立柱 + 扶手 + 中杆 + 踢脚板。pts 为地面（或平台面）上的折线，z 取点的 z。"""
    P = [Vector(p) for p in pts]
    for a, b in segs(P):
        L = (b - a).length
        if L < 1e-3:
            continue
        n = max(1, math.ceil(L / post))
        for i in range(n + 1):
            q = a.lerp(b, i / n)
            g.sweep(m, [q, q + Vector((0, 0, h))], 0.022, 8)
        if toe:
            d = (b - a).normalized()
            g.box(m, (L, 0.006, 0.1), (a + b) / 2 + Vector((0, 0, 0.06)), rot=(0, 0, math.atan2(d.y, d.x)))
    g.sweep(m, [p + Vector((0, 0, h)) for p in P], 0.024, 8, True)
    g.sweep(m, [p + Vector((0, 0, h * 0.52)) for p in P], 0.017, 8, True)


def ladder(g, base, out, top_z, cage=True, w=0.45, m='r_galv'):
    """直爬梯（带护笼）：base 为墙脚点，out 为离墙方向（水平单位向量）。"""
    b = Vector(base); o = Vector(out).normalized(); s = o.cross(Vector((0, 0, 1)))
    c = b + o * 0.22
    for k in (-1, 1):
        p = c + s * (w / 2) * k
        g.box(m, (0.06, 0.06, top_z - b.z + 1.1), p + Vector((0, 0, (top_z - b.z + 1.1) / 2)),
              rot=(0, 0, math.atan2(o.y, o.x)))
        for z in (b.z + 1.0, (b.z + top_z) / 2, top_z - 0.3):            # 墙上支架
            q = Vector((p.x, p.y, z))
            g.sweep(m, [q - o * 0.22, q], 0.015, 6)
    zz = b.z + 0.3
    while zz < top_z + 0.05:
        g.sweep(m, [c - s * w / 2 + Vector((0, 0, zz - b.z)), c + s * w / 2 + Vector((0, 0, zz - b.z))], 0.013, 6, False)
        zz += 0.3
    if not cage:
        return
    R = 0.36; cc = c + o * 0.3
    zz = b.z + 2.3
    hoops = []
    while zz < top_z + 1.0:
        hoops.append(zz); zz += 0.75
    for z in hoops:
        q = Vector((cc.x, cc.y, z))
        g.torus(m, R, 0.01, q, (0, 0, 1), seg=16, tseg=4,
                arc=(math.atan2(-o.y, -o.x) + 0.55, math.atan2(-o.y, -o.x) + 2 * math.pi - 0.55))
    for t in (-1.6, -0.8, 0.0, 0.8, 1.6):
        ang = math.atan2(o.y, o.x) + t
        d = Vector((math.cos(ang), math.sin(ang), 0))
        g.box(m, (0.04, 0.008, hoops[-1] - hoops[0]), cc + d * R + Vector((0, 0, (hoops[0] + hoops[-1]) / 2 - cc.z)),
              rot=(0, 0, ang + math.pi / 2))


def stair(g, base, d, rise, w=0.9, m='r_galv', rail='r_yellow'):
    """钢梯：base 为梯脚中心，d 为上行水平方向。踏步 0.18 高、0.25 深。"""
    b = Vector(base); d = Vector(d).normalized(); s = d.cross(Vector((0, 0, 1)))
    n = max(2, math.ceil(rise / 0.18)); h = rise / n; run = 0.25 * n
    ang = math.atan2(d.y, d.x); pitch = math.atan2(rise, run)
    for k in (-1, 1):
        mid = b + s * (w / 2) * k + d * (run / 2) + Vector((0, 0, rise / 2))
        g.box(m, (math.hypot(run, rise) + 0.1, 0.012, 0.2), mid, rot=(0, -pitch, ang))
    for i in range(n):
        q = b + d * (0.25 * i + 0.125) + Vector((0, 0, h * (i + 1) - 0.02))
        g.box(m, (0.25, w - 0.03, 0.03), q, rot=(0, 0, ang))
    for k in (-1, 1):
        p0 = b + s * (w / 2 + 0.03) * k + Vector((0, 0, 0.9 + h))
        p1 = p0 + d * run + Vector((0, 0, rise - h))
        g.sweep(rail, [p0, p1], 0.022, 8)
        for t in (0.0, 0.5, 1.0):
            q = p0.lerp(p1, t)
            g.sweep(rail, [q, q - Vector((0, 0, 0.9))], 0.02, 8)
    return b + d * run + Vector((0, 0, rise))


def louver(g, c, normal, w, h, m='r_louver', n=None):
    """百叶：外框 + 斜叶片。normal 为朝外方向（水平）。"""
    o = Vector(normal).normalized(); c = Vector(c)
    ang = math.atan2(o.y, o.x)
    g.box('r_grey', (0.05, w + 0.08, 0.04), c + Vector((0, 0, h / 2)), rot=(0, 0, ang))
    g.box('r_grey', (0.05, w + 0.08, 0.04), c - Vector((0, 0, h / 2)), rot=(0, 0, ang))
    s = o.cross(Vector((0, 0, 1)))
    for k in (-1, 1):
        g.box('r_grey', (0.05, 0.04, h), c + s * (w / 2) * k, rot=(0, 0, ang))
    g.box('r_dark', (0.01, w, h), c - o * 0.03, rot=(0, 0, ang))
    n = n or max(3, int(h / 0.09))
    for i in range(n):                                   # 叶片向下倾斜 35°
        z = -h / 2 + (i + 0.5) * h / n
        prev = g.M
        g.M = prev @ T(c + o * 0.01 + Vector((0, 0, z)), (0, 0, ang)) @ T((0, 0, 0), (0, math.radians(35), 0))
        g.box(m, (0.075, w, 0.01), (0, 0, 0))
        g.M = prev


def corrugated(g, m, a, b, z0, z1, pitch=0.278, depth=0.036, flat=0.07, out=1):
    """梯形波纹板（集装箱侧板 / 压型钢板墙）：从 a 到 b 的直线上，外凸 depth。out=1 表示向行进方向右侧凸出。"""
    a = Vector((a[0], a[1], 0)); b = Vector((b[0], b[1], 0))
    L = (b - a).length; d = (b - a).normalized(); n = Vector((d.y, -d.x, 0)) * out
    slope = (pitch - 2 * flat) / 2
    prof = []
    s = 0.0
    while s < L - 1e-6:
        for ds, t in ((0, 0), (flat, 0), (slope, depth), (flat, depth), (slope, 0)):
            s2 = min(L, s + ds) if ds else s
            prof.append(a + d * s2 + n * t)
            s = s2
    prof.append(b)
    pts = [(p.x, p.y) for p in prof]
    if out < 0:
        pts = pts[::-1]
    g.strip(m, pts, z0, z1)


def fan_guard(g, c, R, z):
    """轴流风机：风筒 + 黑色叶片 + 同心圆网罩 + 放射钢丝。"""
    c = Vector((c[0], c[1], z))
    g.cyl('r_galv', R + 0.02, 0.32, c - Vector((0, 0, 0.16)), seg=32, caps=False)
    g.torus('r_galv', R + 0.02, 0.018, c, seg=32, tseg=6)
    g.cyl('r_dark', R, 0.01, c - Vector((0, 0, 0.3)), seg=32)
    g.cyl('r_steel', 0.09, 0.14, c - Vector((0, 0, 0.18)), seg=12)
    for k in range(6):
        a = 2 * math.pi * k / 6
        M = T(c - Vector((0, 0, 0.16)), (0, 0, a)) @ T((R * 0.5, 0, 0), (math.radians(28), 0, 0))
        prev = g.M; g.M = prev @ M
        g.box('r_rubber', (R * 0.85, 0.2, 0.012), (0, 0, 0))
        g.M = prev
    for rr in (R * 0.25, R * 0.5, R * 0.75, R * 0.97):
        g.torus('r_steel', rr, 0.0045, c + Vector((0, 0, 0.01)), seg=28, tseg=4)
    for k in range(12):
        a = 2 * math.pi * k / 12
        g.sweep('r_steel', [c + Vector((0, 0, 0.012)), c + Vector((math.cos(a) * R, math.sin(a) * R, 0.012))], 0.004, 4, False)


def h_beam(g, a, b, d=0.2, bf=0.2, m='r_galv'):
    """H 型钢：两块翼缘 + 腹板，从 a 到 b（任意方向）。"""
    a = Vector(a); b = Vector(b); L = (b - a).length
    ax = (b - a).normalized()
    R = axis_matrix(ax)
    prev = g.M; g.M = prev @ T((a + b) / 2) @ R
    for k in (-1, 1):
        g.box(m, (bf, 0.012, L), (0, k * (d / 2 - 0.006), 0))
    g.box(m, (0.008, d - 0.024, L), (0, 0, 0))
    g.M = prev
