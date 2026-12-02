p='src/hero3d.js'; s=open(p,encoding='utf-8').read()
R=[
("  clay: '#ffffff', mid: '#f1f1ef', dark: '#d8d8d5', window: '#cdd6de', ground: '#f2f2f0',\n  road: '#dcdde0', path: '#e5e6e8', curb: '#fafafa', mark: '#ffffff',",
 "  clay: '#ffffff', mid: '#fafaf9', dark: '#f0f0ee', window: '#eaeef1', ground: '#f6f6f5',\n  road: '#e8e9eb', path: '#eeeff0', curb: '#fcfcfc', mark: '#ffffff',"),
("scene.add(new THREE.HemisphereLight(0xffffff, 0xd6d8dc, 1.9));", "scene.add(new THREE.HemisphereLight(0xffffff, 0xe6e8ea, 2.0));"),
("new THREE.ShadowMaterial({ opacity: 0.16 })", "new THREE.ShadowMaterial({ opacity: 0.11 })"),
("gtao.blendIntensity = THREE.MathUtils.clamp(1.05 - dist / 700, 0.2, 0.8);   // 近看 AO 强、远看弱，白膜楼保持干净",
 "gtao.blendIntensity = THREE.MathUtils.clamp(0.9 - dist / 600, 0.08, 0.6);   // 近看有 AO、远看几乎没有，白膜保持干净不发灰"),
("    const halo = new THREE.Mesh(new THREE.TubeGeometry(curve, pts.length * 6, 0.45, 5, true), haloMat);",
 "    const ring = curve.getPoints(pts.length * 6).map(v => [v.x, -v.z]);\n    const halo = new THREE.Mesh(ribbonGeo(ring, 0.35, 0.14), haloMat);   // 地面细线：接入的楼（“余热”打开时发光）"),
("  const haloMat = new THREE.MeshStandardMaterial({ color: '#f6e8df', roughness: 0.8 });",
 "  const haloMat = new THREE.MeshStandardMaterial({ color: '#f7efe9', roughness: 0.8, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 });"),
("  r_carton: ['#C8A06E', 0, 0.85],", "  r_carton: ['#C8A06E', 0, 0.85], r_leaf: ['#5F9E4E', 0, 0.7], r_leaf2: ['#86B85E', 0, 0.7], r_pad: ['#C9B27C', 0, 0.9], r_soil: ['#6E5A45', 0, 0.95],"),
("      if (name === 'r_light') { m.emissive = new THREE.Color('#fff1c9'); m.emissiveIntensity = 0.6; }",
 "      if (name === 'r_light') { m.emissive = new THREE.Color('#fff1c9'); m.emissiveIntensity = 0.6; }\n"
 "      if (name === 'r_glass' || name === 'r_gglass') { m.transparent = true; m.opacity = name === 'r_gglass' ? 0.22 : 0.45; m.depthWrite = false; }"),
("  r_dc: ['#6E5CE8', 0, 0.38],", "  r_gglass: ['#E6F0EE', 0, 0.04], r_dc: ['#6E5CE8', 0, 0.38],"),
]
for a,b in R:
    assert a in s, a[:60]; s=s.replace(a,b,1)
open(p,'w',encoding='utf-8').write(s); print('ok')
