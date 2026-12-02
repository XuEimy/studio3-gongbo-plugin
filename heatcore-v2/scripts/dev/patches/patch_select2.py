"""Mac 项目目录运行：选中效果去掉扩散的水波纹，改成贴合轮廓的地面描边 + 柔和光斑（淡入后静止）。"""
p = 'src/hero3d.js'; s = open(p, encoding='utf-8').read()
a = s.index('  // ---------- 选中效果：设备 / 楼体一层呼吸光')
b = s.index('  const userRoots = roots.filter(')
NEW = r'''  // ---------- 选中效果：物体一层柔光 + 地面贴着外轮廓的一圈描边 + 底下一片柔和光斑（淡入后静止，不做扩散波纹） ----------
  const GLOW = { user: '#ff6a2b', datacenter: '#7a5cff', emc: '#7a5cff', power: '#2f8fd8', bess: '#2f8fd8', pv: '#2f8fd8', switchgear: '#2f8fd8',
    exchanger: '#f5a300', buffer_tank: '#f5a300', heatpump: '#f5a300', cooler: '#3aa3dc', greenhouse: '#2fae66', canteen: '#ff8a50', makeup: '#ff8a50',
    pumpstation: '#ff8a50', btes: '#ff6a2b', station: '#ff6a2b' };
  const selected = new Map(), glowMats = [];             // 网格 → 原材质；高亮用的克隆材质
  const poolTex = (() => {
    const c = document.createElement('canvas'); c.width = c.height = 256;
    const g = c.getContext('2d'), r = g.createRadialGradient(128, 128, 0, 128, 128, 128);
    r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.5, 'rgba(255,255,255,.5)'); r.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = r; g.fillRect(0, 0, 256, 256);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
  })();
  const overlay = (extra) => new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -12, ...extra });
  const pool = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), overlay({ map: poolTex }));
  pool.visible = false; pool.renderOrder = 2; scene.add(pool);
  const edge = new THREE.Mesh(new THREE.BufferGeometry(), overlay({}));
  edge.visible = false; edge.renderOrder = 3; scene.add(edge);
  let selT0 = -1;
  function hullXZ(objs) {                                         // 选中物体在地面上的凸包（x, z）
    const pts = [], v3 = new THREE.Vector3();
    objs.forEach(o => o.traverse((m) => {
      if (!m.isMesh) return;
      m.updateWorldMatrix(true, false);
      const pos = m.geometry.attributes.position, step = Math.max(1, Math.floor(pos.count / 20000));
      for (let i = 0; i < pos.count; i += step) { v3.fromBufferAttribute(pos, i).applyMatrix4(m.matrixWorld); pts.push([v3.x, v3.z]); }
    }));
    pts.sort((p, q) => p[0] - q[0] || p[1] - q[1]);
    const cross = (o, p, q) => (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0]);
    const lo = [], hi = [];
    for (const p of pts) { while (lo.length > 1 && cross(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop(); lo.push(p); }
    for (let i = pts.length - 1; i >= 0; i--) { const p = pts[i]; while (hi.length > 1 && cross(hi[hi.length - 2], hi[hi.length - 1], p) <= 0) hi.pop(); hi.push(p); }
    lo.pop(); hi.pop();
    return lo.concat(hi);
  }
  function rounded(h, r) {                                        // 凸包向外扩 r 米，拐角用圆弧（逆时针）
    const out = [], n = h.length;
    for (let i = 0; i < n; i++) {
      const p = h[i], a = h[(i - 1 + n) % n], b = h[(i + 1) % n];
      const t1 = Math.atan2(-(p[0] - a[0]), p[1] - a[1]), t2 = Math.atan2(-(b[0] - p[0]), b[1] - p[1]);
      let d = t2 - t1; while (d < 0) d += Math.PI * 2; while (d >= Math.PI * 2) d -= Math.PI * 2;
      const k = Math.max(1, Math.ceil(d / (Math.PI / 14)));
      for (let j = 0; j <= k; j++) { const t = t1 + d * j / k; out.push([p[0] + r * Math.cos(t), p[1] + r * Math.sin(t)]); }
    }
    return out;
  }
  function clearSelect() {
    selected.forEach((mat, mesh) => { mesh.material = mat; }); selected.clear();
    glowMats.forEach(m => m.dispose()); glowMats.length = 0;
    pool.visible = edge.visible = false; selT0 = -1;
  }
  function select(objs, kind, { glow = true, box = null } = {}) {
    clearSelect();
    const col = new THREE.Color(GLOW[kind] || '#ff6a2b'), list = [].concat(objs || []);
    if (glow) {
      const made = new Map();
      const conv = (x) => { if (!made.has(x)) { const c = x.clone(); c.emissive = col.clone(); c.emissiveIntensity = 0; made.set(x, c); glowMats.push(c); } return made.get(x); };
      list.forEach(o => o.traverse((m) => {
        if (!m.isMesh || selected.has(m)) return;
        selected.set(m, m.material);
        m.material = Array.isArray(m.material) ? m.material.map(conv) : conv(m.material);
      }));
    }
    const b = box || (list.length ? bounds(list) : null);
    if (!b) return;
    const c = b.getCenter(new THREE.Vector3()), sz = b.getSize(new THREE.Vector3()), size = Math.max(sz.x, sz.z);
    let h = list.length ? hullXZ(list) : [];
    if (h.length < 3) h = [[b.min.x, b.min.z], [b.max.x, b.min.z], [b.max.x, b.max.z], [b.min.x, b.max.z]];
    const ring = rounded(h, THREE.MathUtils.clamp(size * 0.05, 2, 7)).map(([x, z]) => [x, -z]);
    ring.push(ring[0], ring[1]);
    edge.geometry.dispose();
    edge.geometry = ribbonGeo(ring, THREE.MathUtils.clamp(size * 0.012, 0.45, 1.4), 0.32);
    edge.material.color.copy(col); edge.visible = true;
    pool.position.set(c.x, 0.28, c.z); pool.scale.set(size * 1.7 + 16, 1, size * 1.7 + 16);
    pool.material.color.copy(col); pool.visible = true;
    selT0 = performance.now();
  }
  function tickSelect(now) {
    if (selT0 < 0) return;
    const k = Math.min(1, (now - selT0) / 600), e = 1 - Math.pow(1 - k, 3);      // 淡入 0.6 秒后静止
    edge.material.opacity = 0.85 * e; pool.material.opacity = 0.22 * e;
    const breathe = 0.04 * Math.sin(now / 1000 * 1.6);                           // 物体柔光：很慢、很轻的呼吸
    glowMats.forEach(m => { m.emissiveIntensity = (0.2 + breathe) * e; });
  }
'''
s = s[:a] + NEW + s[b:]
assert 'pulses' not in s and 'pulseR' not in s
open(p, 'w', encoding='utf-8').write(s)
print('select2 ok')
