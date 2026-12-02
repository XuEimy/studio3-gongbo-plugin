"""校园余热管网：沿 OSM 道路自动布线（最短路径树）。

做法
  1. 用 campus.geojson 里的道路折线建图：节点 = 折线顶点（按 0.5 m 网格合并），边权 = 长度。
  2. 从能源站接入点出发跑 Dijkstra，取到每个用户接入点的最短路径，合并成一棵树。
  3. 把树拆成“链”（两个分叉点之间的折线），按从能源站往外的方向排列，
     供水管画在行进方向左侧、回水管画在右侧，保证全网一致不交叉。
这是示意路由：真实管网要考虑地下管线、绿地、道路红线与施工条件。
"""
import heapq, math
from .common import campus, local

SNAP = 0.5


def _key(p):
    return (round(p[0] / SNAP), round(p[1] / SNAP))


class RoadGraph:
    def __init__(self):
        self.pos, self.adj = {}, {}
        for f in campus()['features']:
            if f['properties']['kind'] != 'road' or f['geometry']['type'] != 'LineString':
                continue
            pts = [local(*c) for c in f['geometry']['coordinates']]
            for a, b in zip(pts, pts[1:]):
                ka, kb = _key(a), _key(b)
                if ka == kb:
                    continue
                self.pos.setdefault(ka, a); self.pos.setdefault(kb, b)
                w = math.dist(a, b)
                self.adj.setdefault(ka, {})[kb] = w
                self.adj.setdefault(kb, {})[ka] = w

    def nearest(self, p, component=None):
        nodes = component or self.pos.keys()
        return min(nodes, key=lambda k: math.dist(self.pos[k], p))

    def component(self, start):
        seen, stack = {start}, [start]
        while stack:
            k = stack.pop()
            for n in self.adj[k]:
                if n not in seen:
                    seen.add(n); stack.append(n)
        return seen

    def dijkstra(self, src):
        dist, prev, q = {src: 0.0}, {}, [(0.0, src)]
        while q:
            d, k = heapq.heappop(q)
            if d > dist[k]:
                continue
            for n, w in self.adj[k].items():
                nd = d + w
                if nd < dist.get(n, 1e18):
                    dist[n], prev[n] = nd, k
                    heapq.heappush(q, (nd, n))
        return dist, prev


def dijkstra_multi(graph, sources):
    """以一组节点为起点（距离 0）的最短路径；用于“支线从环线上最近处接出”。"""
    dist, prev, q = {s: 0.0 for s in sources}, {}, [(0.0, s) for s in sources]
    heapq.heapify(q)
    while q:
        d, k = heapq.heappop(q)
        if d > dist[k]:
            continue
        for n, w in graph.adj[k].items():
            nd = d + w
            if nd < dist.get(n, 1e18):
                dist[n], prev[n] = nd, k
                heapq.heappush(q, (nd, n))
    return dist, prev


def tree(graph, root_xy, targets):
    """返回 (根节点, 每个用户的接入节点, 树的子节点表, 每个节点到根的路网距离)。"""
    root = graph.nearest(root_xy)
    comp = graph.component(root)
    dist, prev = graph.dijkstra(root)
    children, taps = {}, {}
    for name, xy in targets.items():
        t = graph.nearest(xy, comp)
        taps[name] = t
        k = t
        while k != root:
            p = prev[k]
            children.setdefault(p, set()).add(k)
            k = p
    return root, taps, children, dist


def chains(graph, root, children):
    """把树拆成从根往外的折线链；分叉点、用户接入点处断开。"""
    out = []
    stack = [(root, c) for c in sorted(children.get(root, ()))]
    while stack:
        start, nxt = stack.pop()
        line = [graph.pos[start], graph.pos[nxt]]
        k = nxt
        while len(children.get(k, ())) == 1:
            k = next(iter(children[k]))
            line.append(graph.pos[k])
        out.append(dict(start=start, end=k, pts=_simplify(line)))
        for c in sorted(children.get(k, ())):
            stack.append((k, c))
    return out


def _simplify(pts, tol=0.4):
    """去掉几乎共线的中间点，让管线更干净。"""
    if len(pts) < 3:
        return pts
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = out[-1], pts[i], pts[i + 1]
        cross = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
        if cross / max(math.dist(a, c), 1e-6) > tol:
            out.append(b)
    out.append(pts[-1])
    return out


def offset(pts, d):
    """折线向左偏移 d 米（斜接），用于供回水并排。"""
    if len(pts) < 2:
        return pts
    res = []
    for i, p in enumerate(pts):
        if i == 0:
            a, b = pts[0], pts[1]
        elif i == len(pts) - 1:
            a, b = pts[-2], pts[-1]
        else:
            a, b = pts[i - 1], pts[i + 1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        if 0 < i < len(pts) - 1:                       # 斜接修正
            (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], p, pts[i + 1]
            u1 = ((x1 - x0), (y1 - y0)); u2 = ((x2 - x1), (y2 - y1))
            l1, l2 = math.hypot(*u1) or 1, math.hypot(*u2) or 1
            n1 = (-u1[1] / l1, u1[0] / l1); n2 = (-u2[1] / l2, u2[0] / l2)
            mx, my = n1[0] + n2[0], n1[1] + n2[1]
            ml = math.hypot(mx, my) or 1
            mx, my = mx / ml, my / ml
            k = 1 / max(0.35, mx * n1[0] + my * n1[1])
            nx, ny = mx * k, my * k
        res.append((p[0] + nx * d, p[1] + ny * d))
    return res
