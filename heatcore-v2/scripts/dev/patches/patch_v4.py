"""在 Mac 项目目录运行：能源站改回“白底 + 彩色点缀”，并加环境光遮蔽（GTAO）做精细渲染。"""
p = 'src/hero3d.js'
s = open(p, encoding='utf-8').read()
R = [
    ("import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';\n",
     "import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';\n"
     "import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';\n"
     "import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';\n"
     "import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';\n"
     "import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';\n"),
    # GTAO 需要普通深度：去掉对数深度，改成随镜头距离调整近裁面（精度反而更高）
    ("antialias: true, powerPreference: 'high-performance', logarithmicDepthBuffer: true });",
     "antialias: true, powerPreference: 'high-performance' });"),
    # 设备：机身回到近白的浅色，饱和色只给百叶、法兰、色带、门框这些点缀件
    ("""    datacenter: { clay: '#8b78ff', mid: '#c3b9ff', dark: '#3f2fd0', window: '#e4dfff' },
    heatpump: { clay: '#ffbf2e', mid: '#ffe08f', dark: '#b97c00' },
    exchanger: { clay: '#ff7f45', mid: '#ffbb95', dark: '#c94b14' },
    buffer_tank: { clay: '#ff9a62', mid: '#ffd0b3', dark: '#d9581a' },
    cooler: { clay: '#4fb3e8', mid: '#a9dcf5', dark: '#1f78b0' },
    power: { clay: '#3a8be0', mid: '#a3cbf2', dark: '#1a559e' },
    substation: { clay: '#ff6f3a', mid: '#ffb391', dark: '#b8400d' },
    greenhouse: { clay: '#55c27c', mid: '#b4e6c4', dark: '#2a8048', window: '#d8f3e1' },""",
     """    datacenter: { clay: '#f3f0ff', mid: '#ddd6ff', dark: '#7461ff', window: '#cfc6ff' },
    heatpump: { clay: '#fffaf0', mid: '#ffe9b3', dark: '#f2ad00' },
    exchanger: { clay: '#fff6f0', mid: '#ffdcc8', dark: '#ff7038' },
    buffer_tank: { clay: '#fdfaf7', mid: '#ffd8c2', dark: '#ff6a2b' },
    cooler: { clay: '#f3fafe', mid: '#d4ecf9', dark: '#3aa3dc' },
    power: { clay: '#f3f7fc', mid: '#d6e5f6', dark: '#2f7fd0' },
    substation: { clay: '#fff7f2', mid: '#ffdccb', dark: '#ff6a2b' },
    greenhouse: { clay: '#f4faf1', mid: '#d9efcf', dark: '#3b9d5b', window: '#e3f4e6' },"""),
    ("      c.roughness = 0.5; c.metalness = 0.06; c.emissive = new THREE.Color(t); c.emissiveIntensity = 0.1;\n",
     "      // 设备是漆面金属：比白膜楼略亮、略光滑；深色点缀件稍带自发光，阴影里也保持颜色\n"
     "      c.roughness = m.name === 'dark' ? 0.45 : 0.6; c.metalness = 0.05;\n"
     "      if (m.name === 'dark') { c.emissive = new THREE.Color(t); c.emissiveIntensity = 0.12; }\n"),
    ("  const padMat = new THREE.MeshStandardMaterial({ color: '#ffe6d6',",
     "  const padMat = new THREE.MeshStandardMaterial({ color: '#fbefe8',"),
    # 环线叠加管细一点，近看不压设备
    ("TubeGeometry(curve, Math.max(16, pts.length * 8), 1.3, 8, false), ringMat));",
     "TubeGeometry(curve, Math.max(16, pts.length * 8), 0.95, 10, false), ringMat));"),
    ("  heatify(ringMat, TRUNK, 1.8);", "  heatify(ringMat, TRUNK, 1.25);"),
]
for a, b in R:
    assert a in s, 'missing: ' + a[:70]
    s = s.replace(a, b, 1)

# 合成器：渲染 → GTAO（静态噪声 + 泊松降噪，不随时间抖动）→ 色调映射输出
a = "  host.appendChild(renderer.domElement);\n"
assert a in s
s = s.replace(a, a, 1)
a = "  const camera = new THREE.PerspectiveCamera(32, 1, 4, 5000);\n"
assert a in s
s = s.replace(a, a + """  const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4 }));
  composer.addPass(new RenderPass(scene, camera));
  const gtao = new GTAOPass(scene, camera, 1, 1);
  gtao.updateGtaoMaterial({ radius: 3.2, distanceExponent: 1.4, thickness: 2.0, scale: 1.0, samples: 16, distanceFallOff: 1.0 });
  gtao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 6, rings: 2, samples: 16 });
  gtao.blendIntensity = 0.85;
  composer.addPass(gtao);
  composer.addPass(new OutputPass());
""", 1)
# 渲染与尺寸
a = "    renderer.render(scene, camera);\n"
assert a in s
s = s.replace(a, """    // 近裁面随镜头距离走：深度精度够，远近都不会 z-fighting 闪烁
    const dist = camera.position.distanceTo(controls.target);
    const near = THREE.MathUtils.clamp(dist * 0.06, 2, 160), far = dist * 2.5 + 3000;
    if (Math.abs(near - camera.near) > camera.near * 0.02 || Math.abs(far - camera.far) > 50) { camera.near = near; camera.far = far; camera.updateProjectionMatrix(); }
    composer.render(dt);
""", 1)
a = "    renderer.setSize(r.width, r.height, false);\n"
assert a in s
s = s.replace(a, a + "    composer.setPixelRatio(renderer.getPixelRatio()); composer.setSize(r.width, r.height);\n", 1)
open(p, 'w', encoding='utf-8').write(s)
print('patched v4', len(s))
