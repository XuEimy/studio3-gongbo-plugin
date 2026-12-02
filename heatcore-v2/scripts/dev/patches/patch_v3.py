"""在 Mac 项目目录运行：树更少且纯白、能源站高饱和上色、消除画面闪动。"""
p = 'src/hero3d.js'
s = open(p, encoding='utf-8').read()
R = [
    # 调色板：tree 改白；树干单独一个材质名（原来与环线 trunk 重名，树干会跟着热力发橙光）
    ("lamp: '#fff3d6', tree: '#dfeadb', trunk: '#e2ddd6',",
     "lamp: '#fff3d6', tree: '#ffffff', treeTrunk: '#f3f3f1',"),
    # 像素比提高一点，减轻窗格摩尔纹闪烁
    ("renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 1.75));",
     "renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));"),
    # 阴影：静态场景只算一次
    ("  renderer.shadowMap.type = THREE.PCFSoftShadowMap;\n",
     "  renderer.shadowMap.type = THREE.PCFSoftShadowMap;\n  renderer.shadowMap.autoUpdate = false;               // 场景是静态的：阴影只算一次，不随镜头移动而闪\n"),
    ("  sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.6;",
     "  sun.shadow.bias = -0.00012; sun.shadow.normalBias = 0.9;"),
    # 热力：去掉随时间的脉动（会被看成闪烁）
    ("        float flow = 0.88 + 0.12 * sin(dH * 0.12 - uTime * 1.4);", "        float flow = 1.0;"),
    # 树：只留约五分之一、更小、纯白、不投影
    ("  // 树只保留约三分之一（按位置散列挑选，结果稳定），颜色贴近白膜，不抢画面\n  const keep = (t) => (Math.abs(Math.round(t[0] * 7 + t[1] * 13)) % 3) === 0;\n  inst.trees = inst.trees.filter(keep).map(t => [t[0], t[1], t[2], t[3] * 0.85, t[4] * 0.85, t[5]]);",
     "  // 树只保留约五分之一（按位置散列挑选，结果稳定），纯白、不投影，只做点缀不抢画面\n  const keep = (t) => (Math.abs(Math.round(t[0] * 7 + t[1] * 13)) % 5) === 0;\n  inst.trees = inst.trees.filter(keep).map(t => [t[0], t[1], t[2], t[3] * 0.75, t[4] * 0.75, t[5]]);"),
    ("  instanced(trunkGeo, material('trunk'), inst.trees, place, false);\n  instanced(roundGeo, material('tree'), rounds, place);\n  instanced(coneGeo, material('tree'), cones, place);",
     "  instanced(trunkGeo, material('treeTrunk'), inst.trees, place, false);\n  instanced(roundGeo, material('tree'), rounds, place, false);\n  instanced(coneGeo, material('tree'), cones, place, false);"),
    # 能源站：高饱和主题色 + 微弱自发光 + 略带漆面质感，和纯白哑光的白膜楼拉开
    ("""    datacenter: { clay: '#ece7ff', mid: '#d8cfff', dark: '#6b5cff', window: '#b9b0ff' },
    heatpump: { clay: '#fff0cc', mid: '#ffe09a', dark: '#e3a400' },
    exchanger: { clay: '#ffe6d6', mid: '#ffcfb3', dark: '#ff7a3d' },
    buffer_tank: { clay: '#fff1e6', mid: '#ffd5bd', dark: '#ff7a3d' },
    cooler: { clay: '#e2f3fc', mid: '#c2e5f7', dark: '#3fa7dd' },
    power: { clay: '#e0edfa', mid: '#c5dbf3', dark: '#2f80d0' },
    substation: { clay: '#ffe4d2', mid: '#ffc9a8', dark: '#ff6a2b' },
    greenhouse: { clay: '#eaf6e4', mid: '#d3ecc8', dark: '#3c9e5c' },""",
     """    datacenter: { clay: '#8b78ff', mid: '#c3b9ff', dark: '#3f2fd0', window: '#e4dfff' },
    heatpump: { clay: '#ffbf2e', mid: '#ffe08f', dark: '#b97c00' },
    exchanger: { clay: '#ff7f45', mid: '#ffbb95', dark: '#c94b14' },
    buffer_tank: { clay: '#ff9a62', mid: '#ffd0b3', dark: '#d9581a' },
    cooler: { clay: '#4fb3e8', mid: '#a9dcf5', dark: '#1f78b0' },
    power: { clay: '#3a8be0', mid: '#a3cbf2', dark: '#1a559e' },
    substation: { clay: '#ff6f3a', mid: '#ffb391', dark: '#b8400d' },
    greenhouse: { clay: '#55c27c', mid: '#b4e6c4', dark: '#2a8048', window: '#d8f3e1' },"""),
    ("    if (!tinted.has(key)) { const c = m.clone(); c.color = new THREE.Color(t); c.name = m.name; tinted.set(key, c); }",
     "    if (!tinted.has(key)) {\n      const c = m.clone(); c.color = new THREE.Color(t); c.name = m.name;\n      c.roughness = 0.5; c.metalness = 0.06; c.emissive = new THREE.Color(t); c.emissiveIntensity = 0.1;\n      tinted.set(key, c);\n    }"),
    # 站场底板更明显的暖色，并用 polygonOffset 防止与道路面打架
    ("  const padMat = new THREE.MeshStandardMaterial({ color: '#fff2ea', roughness: 0.9 });",
     "  const padMat = new THREE.MeshStandardMaterial({ color: '#ffe6d6', roughness: 0.9, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 2 });"),
    # 循环里不再让阴影相机跟随镜头
    ("""    // 阴影相机跟随视点（按 25 m 取整，避免阴影闪动）
    const texel = (sc.right - sc.left) / sun.shadow.mapSize.x;
    const tx = Math.round(controls.target.x / texel) * texel, tz = Math.round(controls.target.z / texel) * texel;
    sun.position.set(tx + 260, 520, tz + 340); sun.target.position.set(tx, 0, tz);
""", ""),
]
for a, b in R:
    assert a in s, 'missing: ' + a[:70]
    s = s.replace(a, b, 1)

# 固定阴影：覆盖整个校园，按光源视角紧贴包围盒，只渲染一次
anchor = "  scene.add(gltf.scene);\n"
assert anchor in s
s = s.replace(anchor, anchor + """
  // ---------- 阴影：固定覆盖全校（不跟镜头走 → 拖动、缩放时阴影不会游动或闪） ----------
  {
    const box = new THREE.Box3().setFromObject(gltf.scene);
    const c = box.getCenter(new THREE.Vector3());
    const dir = new THREE.Vector3(260, 520, 340).normalize();
    sun.position.copy(c).addScaledVector(dir, 2500); sun.target.position.copy(c);
    sc.position.copy(sun.position); sc.lookAt(c); sc.updateMatrixWorld(true);
    const inv = sc.matrixWorldInverse, lo = new THREE.Vector3(Infinity, Infinity, Infinity), hi = lo.clone().negate(), pt = new THREE.Vector3();
    for (let i = 0; i < 8; i++) {
      pt.set(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).applyMatrix4(inv);
      lo.min(pt); hi.max(pt);
    }
    sc.left = lo.x - 20; sc.right = hi.x + 20; sc.bottom = lo.y - 20; sc.top = hi.y + 20;
    sc.near = Math.max(1, -hi.z - 50); sc.far = -lo.z + 50;
    sc.updateProjectionMatrix();
    renderer.shadowMap.needsUpdate = true;
  }
""", 1)
# 其余模型（底板、围栏、树）加完后再算一次阴影
anchor2 = "  // ---------- 相机、控制器 ----------"
assert anchor2 in s
s = s.replace(anchor2, "  renderer.shadowMap.needsUpdate = true;\n\n" + anchor2, 1)
open(p, 'w', encoding='utf-8').write(s)
print('patched', len(s))
