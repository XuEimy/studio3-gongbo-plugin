p='src/hero3d.js'; s=open(p,encoding='utf-8').read()
i0=s.index("  // ---------- 工博环线：沿环线叠加")
i1=s.index("  // ---------- 被服务楼的地面轮廓")
new='''  // ---------- 工博环线：直埋在路下，地面只画一条示踪带（远看也能认出三站串成一个环；“余热”打开时发光） ----------
  const ringMat = new THREE.MeshStandardMaterial({ color: '#f1cfbf', roughness: 0.8, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 });
  heatify(ringMat, TRUNK, 1.25);
  function ribbonGeo(path, w, h) {
    const pos = [], idx = [];
    const P = path.map(([x, y]) => new THREE.Vector2(x, y));
    P.forEach((p, i) => {
      const a = P[Math.max(0, i - 1)], b = P[Math.min(P.length - 1, i + 1)];
      const d = new THREE.Vector2().subVectors(b, a).normalize();
      const n = new THREE.Vector2(-d.y, d.x).multiplyScalar(w / 2);
      const l = toThree(p.x + n.x, p.y + n.y, h), r = toThree(p.x - n.x, p.y - n.y, h);
      pos.push(l.x, l.y, l.z, r.x, r.y, r.z);
      if (i) { const k = i * 2; idx.push(k - 2, k - 1, k, k - 1, k + 1, k); }
    });
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setIndex(idx); geo.computeVertexNormals();
    return geo;
  }
  for (const path of layout.ring || []) {
    if (path.length < 2) continue;
    const m = new THREE.Mesh(ribbonGeo(path, 2.6, 0.16), ringMat);
    m.receiveShadow = true; scene.add(m);
  }

'''
s=s[:i0]+new+s[i1:]
s=s.replace("lamp: '#fff3d6', tree: '#ffffff',","lamp: '#fff3d6', manhole: '#a3a7aa', tree: '#ffffff',",1)
open(p,'w',encoding='utf-8').write(s); print('ok')
