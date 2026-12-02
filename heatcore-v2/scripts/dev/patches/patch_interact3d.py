"""Mac 项目目录运行：3D 交互按站点区分（不再一律跳回工博A）+ 选中高亮 + 地面脉冲圈。"""
p = 'src/hero3d.js'; s = open(p, encoding='utf-8').read()

def rep(a, b):
    global s
    assert s.count(a) == 1, a[:80]
    s = s.replace(a, b, 1)

# 1) 镜头飞过去时保持当前朝向（不再每次转回固定方位角）
rep('''  function pose(target, dist, elevDeg) {
    const e = THREE.MathUtils.degToRad(elevDeg);
    const fwd = new THREE.Vector3(Math.sin(AZ), 0, -Math.cos(AZ));''',
'''  function pose(target, dist, elevDeg, az = AZ) {
    const e = THREE.MathUtils.degToRad(elevDeg);
    const fwd = new THREE.Vector3(Math.sin(az), 0, -Math.cos(az));''')
rep('''  const campusPose = pose(''', '''  const curAz = () => { const d = camera.position.clone().sub(controls.target); return Math.atan2(-d.x, d.z); };
  const campusPose = pose(''')

# 2) 点击：合并网格（楼栋换热小室、中继泵站）按点到的位置归到最近的楼 / 泵站
rep('''    const h = pick(e);
    if (h) { const root = h.obj.userData._root || h.obj; focusObject(root, root.userData.hc_kind === 'user' ? 3.0 : 2.4); onPick(root.userData, root); }''',
'''    const h = pick(e);
    if (!h) return;
    let root = h.obj.userData._root || h.obj, ud = root.userData;
    if (ud.hc_kind === 'substation') {                         // 换热小室是全校合并的一个网格：归到最近的那栋楼
      const u = nearestUser(h.point);
      if (u) { root = u; ud = { ...u.userData, _kiosk: true }; }
    }
    if (ud.hc_kind === 'pumpstation') {                        // 三座泵站也是一个网格：归到最近的那座
      const id = nearestPump(h.point);
      focusPoint(INFRA_ANCHOR[id], 16, 'pumpstation'); onPick({ ...ud, hc_infra: id }); return;
    }
    focusObject(root, ud.hc_kind === 'user' ? 3.0 : 2.4);
    select(root, ud.hc_kind === 'user' ? 'user' : ud.hc_kind, { glow: ud.hc_kind !== 'btes' });
    onPick(ud, root);''')

# 3) focusObject 保持朝向 + 选中效果
rep('''  function focusObject(objOrList, distMul = 2.4) {
    const b = bounds([].concat(objOrList));
    const c = b.getCenter(new THREE.Vector3()), size = b.getSize(new THREE.Vector3());
    const d = Math.max(70, Math.max(size.x, size.z, size.y * 1.5) * distMul);
    flyTo(pose(new THREE.Vector3(c.x, 0, c.z), d, 38));
  }''',
'''  function focusObject(objOrList, distMul = 2.4, minD = 70) {
    const b = bounds([].concat(objOrList));
    const c = b.getCenter(new THREE.Vector3()), size = b.getSize(new THREE.Vector3());
    const d = Math.max(minD, Math.max(size.x, size.z, size.y * 1.5) * distMul);
    flyTo(pose(new THREE.Vector3(c.x, 0, c.z), d, 38, curAz()));
  }
  function focusPoint(p, r, kind) {
    if (!p) return;
    flyTo(pose(new THREE.Vector3(p.x, 0, p.z), 95, 38, curAz()));
    select([], kind, { glow: false, box: new THREE.Box3(new THREE.Vector3(p.x - r, 0, p.z - r), new THREE.Vector3(p.x + r, 1, p.z + r)) });
  }

  // ---------- 选中效果：设备 / 楼体一层呼吸光 + 地面两圈向外扩散的脉冲环 ----------
  const GLOW = { user: '#ff6a2b', datacenter: '#7a5cff', emc: '#7a5cff', power: '#2f8fd8', bess: '#2f8fd8', pv: '#2f8fd8', switchgear: '#2f8fd8',
    exchanger: '#f5a300', buffer_tank: '#f5a300', heatpump: '#f5a300', cooler: '#3aa3dc', greenhouse: '#2fae66', canteen: '#ff8a50', makeup: '#ff8a50',
    pumpstation: '#ff8a50', btes: '#ff6a2b', station: '#ff6a2b' };
  const selected = new Map(), glowMats = [];             // 网格 → 原材质；高亮用的克隆材质
  const pulseGeo = new THREE.RingGeometry(0.93, 1, 96).rotateX(-Math.PI / 2);
  const pulses = [0, 0.5].map((phase) => {
    const m = new THREE.Mesh(pulseGeo, new THREE.MeshBasicMaterial({ color: '#ff6a2b', transparent: true, opacity: 0, depthWrite: false }));
    m.visible = false; m.renderOrder = 3; m.userData.phase = phase; scene.add(m); return m;
  });
  let pulseR = 10;
  function clearSelect() {
    selected.forEach((mat, mesh) => { mesh.material = mat; }); selected.clear();
    glowMats.forEach(m => m.dispose()); glowMats.length = 0;
    pulses.forEach(p => { p.visible = false; });
  }
  function select(objs, kind, { glow = true, box = null } = {}) {
    clearSelect();
    const col = new THREE.Color(GLOW[kind] || '#ff6a2b'), list = [].concat(objs || []);
    if (glow) {
      const made = new Map();
      const conv = (x) => { if (!made.has(x)) { const c = x.clone(); c.emissive = col.clone(); c.emissiveIntensity = 0.3; made.set(x, c); glowMats.push(c); } return made.get(x); };
      list.forEach(o => o.traverse((m) => {
        if (!m.isMesh || selected.has(m)) return;
        selected.set(m, m.material);
        m.material = Array.isArray(m.material) ? m.material.map(conv) : conv(m.material);
      }));
    }
    const b = box || (list.length ? bounds(list) : null);
    if (!b) return;
    const c = b.getCenter(new THREE.Vector3()), sz = b.getSize(new THREE.Vector3());
    pulseR = Math.max(sz.x, sz.z) * 0.6 + 5;
    pulses.forEach(p => { p.position.set(c.x, 0.45, c.z); p.material.color.copy(col); p.visible = true; });
  }
  function tickSelect(now) {
    const t = now / 1000;
    glowMats.forEach(m => { m.emissiveIntensity = 0.2 + 0.14 * Math.sin(t * 3.2); });
    for (const p of pulses) {
      if (!p.visible) continue;
      const k = (t * 0.55 + p.userData.phase) % 1;
      p.scale.setScalar(pulseR * (0.85 + k * 0.6)); p.material.opacity = 0.6 * (1 - k);
    }
  }
  const userRoots = roots.filter(o => o.userData.hc_kind === 'user');
  const userCenter = new Map(userRoots.map(o => [o, bounds([o]).getCenter(new THREE.Vector3())]));
  function nearestUser(p) {
    let best = null, bd = Infinity;
    userCenter.forEach((c, o) => { const d = Math.hypot(c.x - p.x, c.z - p.z); if (d < bd) { bd = d; best = o; } });
    return best;
  }
  function nearestPump(p) {
    let best = 'P1', bd = Infinity;
    for (const [k, a] of Object.entries(INFRA_ANCHOR)) { if (!/^P\\d/.test(k)) continue; const d = Math.hypot(a.x - p.x, a.z - p.z); if (d < bd) { bd = d; best = k; } }
    return best;
  }''')

# 4) 区块编号锚点按站点算（原来写死工博A）
a = s.index('  const dormId = layout.users.find(')
b = s.index('  // 站名标签、热力波纹的中心')
s = s[:a] + s[b:]
rep('''  // 配套设施标签锚点（储热、能源管理中心、开闭所、中继泵站）''',
'''  // 区块 → 每个站点对应的对象（没有的站返回空，由页面决定退回哪一站）
  const STATION_EQUIP = ['datacenter', 'exchanger', 'buffer_tank', 'heatpump', 'cooler', 'power', 'bess', 'pv', 'greenhouse'];
  const stationObjs = (id) => STATION_EQUIP.flatMap(k => groups[k + '.' + id] || []);
  const STEP_KINDS = { '01': ['power'], '02': ['datacenter'], '03': ['buffer_tank', 'exchanger', 'heatpump'], '06': ['greenhouse'], '07': ['cooler'],
    '08': ['btes'], '09': ['switchgear', 'bess', 'pv'], '10': ['makeup'], '11': ['emc'] };
  function userOf(sid, kinds) {                                  // 该站供热范围内、离站最近的某类楼
    const c = STATION_ANCHOR[sid]; if (!c) return null;
    let best = null, bd = Infinity;
    for (const o of userRoots) {
      const u = o.userData; if (u.hc_station !== sid || !kinds.includes(u.hc_user)) continue;
      const p = userCenter.get(o), d = Math.hypot(p.x - c.x, p.z - c.z);
      if (d < bd) { bd = d; best = o; }
    }
    return best;
  }
  function stepObjs(step, sid, first = false) {
    if (step === '04') { const o = userOf(sid, ['dorm']) || userOf(sid, ['sports']); return o ? [o] : []; }
    if (step === '05') { const o = userOf(sid, ['canteen']); return o ? [o] : []; }
    const lists = (STEP_KINDS[step] || []).map(k => groups[k + '.' + sid] || groups[k] || []).filter(l => l.length);
    return first ? (lists[0] || []) : lists.flat();
  }
  const anchorCache = new Map();
  function stepAnchor(step, sid) {
    const key = step + sid;
    if (!anchorCache.has(key)) {
      const objs = stepObjs(step, sid, true); let p = null;
      if (objs.length) { const b = bounds(objs); p = new THREE.Vector3((b.min.x + b.max.x) / 2, Math.min(b.max.y + 4, 30), (b.min.z + b.max.z) / 2); }
      anchorCache.set(key, p);
    }
    return anchorCache.get(key);
  }
  // 配套设施标签锚点（储热、能源管理中心、开闭所、中继泵站）''')

# 5) 循环里刷新高亮
rep('''    composer.render(dt);''', '''    tickSelect(now);
    composer.render(dt);''')

# 6) API
a = s.index('    home() { flyTo(homePose, 1400); },')
b = s.index('    layout,\n  };')
s = s[:a] + '''    home() { clearSelect(); flyTo(homePose, 1400); },
    campus() { clearSelect(); flyTo(pose(toThree(-420, -260), 1700, 55), 1600); },
    setHeat(on) { target = on ? 1 : 0; },
    setPanel(open) { panelOpen = open; shiftT = baseShift(); },
    focusStep(step, sid = 'A') {
      const objs = stepObjs(step, sid); if (!objs.length) return false;
      const u = objs[0].userData.hc_kind === 'user';
      focusObject(objs, u ? 3.2 : step === '03' ? 2.0 : 2.6);
      select(objs, u ? 'user' : objs[0].userData.hc_kind, { glow: !objs.some(o => o.userData.hc_kind === 'btes') });
      return true;
    },
    hasStep(step, sid) { return stepObjs(step, sid).length > 0; },
    kindsOf(sid) { return Object.keys(groups).filter(k => k.endsWith('.' + sid)).map(k => k.split('.')[0]); },
    focusKind(kind, sid) {
      const objs = groups[kind + (sid ? '.' + sid : '')] || groups[kind] || []; if (!objs.length) return false;
      focusObject(objs, kind === 'btes' ? 1.6 : 2.4); select(objs, kind, { glow: kind !== 'btes' }); return true;
    },
    focusStation(id) {
      const objs = stationObjs(id);
      if (objs.length) { focusObject(objs, id === 'D' || id === 'E' ? 2.6 : 1.25, 90); select(objs, 'station', { glow: false }); return; }
      const c = STATION_ANCHOR[id]; if (c) flyTo(pose(new THREE.Vector3(c.x, 0, c.z), 170, 38, curAz()), 1500);
    },
    focusInfra(key) {
      if (/^P\\d/.test(key)) return focusPoint(INFRA_ANCHOR[key], 16, 'pumpstation');
      const objs = groups[key + '.A'] || groups[key] || [];
      if (objs.length) { focusObject(objs, key === 'btes' ? 1.6 : 2.4); select(objs, key, { glow: key !== 'btes' }); }
    },
    focusUser(id) { const o = userRoots.find(x => x.userData.hc_id === id); if (o) { focusObject(o, 3.0); select(o, 'user'); } return o?.userData || null; },
    clearSelect,
    onFrame(fn) { listeners.push(fn); },
    stepScreen(step, sid = 'A') {                                  // 镜头拉远时只留站名，区块编号隐藏
      const p = stepAnchor(step, sid);
      if (!p || camera.position.distanceTo(controls.target) > 900) return null;
      return project(p);
    },
    infraScreen(key) { const p = INFRA_ANCHOR[key]; return p && camera.position.distanceTo(controls.target) < 1500 ? project(p) : null; },
    stationScreen(id) { return STATION_ANCHOR[id] ? project(STATION_ANCHOR[id]) : null; },
''' + s[b:]
assert 'STEP_ANCHOR' not in s
open(p, 'w', encoding='utf-8').write(s)
print('hero3d ok')
