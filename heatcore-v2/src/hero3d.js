// 首页实时 3D：嘉定校区白膜 + 余热管网（Three.js）
// 坐标：布局数据 x 向东、y 向北（米）→ three.js (x, 高度, -y)；glb 由 blender/export_web.py 导出，已是 Y 轴向上。
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const BG = 0xe9eaec;
const ORANGE = new THREE.Color('#ff6a2b');
const PEACH = new THREE.Color('#ffb48c');
// 白膜材质：模型比背景亮（白），彩色只做点缀
const PALETTE = {
  clay: '#ffffff', mid: '#fafaf9', dark: '#f0f0ee', window: '#eaeef1', ground: '#f6f6f5',
  road: '#e8e9eb', path: '#eeeff0', curb: '#fcfcfc', mark: '#ffffff',
  pitch: '#cfe5c6', court: '#c7dbe6', track: '#e9b9a4', water: '#b9daef',
  heat: '#f5e2d8', trunk: '#f0c9b5', ret: '#f4ebe5', elec: '#cfe0ea', green: '#bcd7b0', lamp: '#fff3d6', manhole: '#a3a7aa', tree: '#ffffff', treeTrunk: '#f3f3f1',
};
const HEAT_MATS = new Set(['heat', 'trunk', 'ret', 'elec']);
// 能源站真实材质（与 blender/heatcore/real.py、props.py 同名同参数）：[颜色, 金属度, 粗糙度]
const REAL = {
  r_paint: ['#E3E5E2', 0, 0.4], r_panel: ['#D5D8D7', 0, 0.45], r_grey: ['#9A9FA3', 0, 0.45], r_dark: ['#3A3F44', 0, 0.5],
  r_galv: ['#A6ABAE', 0.85, 0.4], r_alu: ['#CBD0D3', 1, 0.3], r_ss: ['#C3C7CA', 0.95, 0.24], r_steel: ['#5F656A', 0.8, 0.42],
  r_concrete: ['#C2BEB6', 0, 0.92], r_joint: ['#8E8A83', 0, 0.95], r_pit: ['#6A6C6B', 0, 0.95], r_blue: ['#2B5C9C', 0, 0.34],
  r_red: ['#B3302A', 0, 0.38], r_yellow: ['#E5AE0E', 0, 0.42], r_rubber: ['#202325', 0, 0.75], r_louver: ['#7A8085', 0.4, 0.45],
  r_fin: ['#AEB8BC', 0.9, 0.34], r_roof: ['#B7BABB', 0, 0.85], r_sign: ['#F2F2EF', 0, 0.5], r_glass: ['#9FB3BC', 0.2, 0.08],
  r_gglass: ['#E6F0EE', 0, 0.04], r_dc: ['#6E5CE8', 0, 0.38], r_cool: ['#3AA3DC', 0, 0.38], r_light: ['#FFF6E0', 0, 0.3],
  r_hivis: ['#FF7A1A', 0, 0.6], r_skin: ['#C99272', 0, 0.6], r_navy: ['#2E3A4F', 0, 0.7], r_wood: ['#A9825A', 0, 0.85],
  r_carton: ['#C8A06E', 0, 0.85], r_leaf: ['#5F9E4E', 0, 0.7], r_leaf2: ['#86B85E', 0, 0.7], r_pad: ['#C9B27C', 0, 0.9], r_soil: ['#6E5A45', 0, 0.95], r_cone: ['#F26A1B', 0, 0.5], r_white: ['#F2F2F0', 0, 0.35], r_pv: ['#1F2D44', 0.3, 0.18], r_tire: ['#1C1D1F', 0, 0.8],
};
const TRUNK = new THREE.Color('#e0430f');
const toThree = (x, y, h = 0) => new THREE.Vector3(x, h, -y);

export async function createHero3D(host, opts = {}) {
  const { onPick = () => {}, onHover = () => {}, onProgress = () => {}, base = '' } = opts;
  if (!window.WebGLRenderingContext) throw new Error('no-webgl');

  // ---------- 渲染器 / 场景 ----------
  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = false;               // 场景是静态的：阴影只算一次，不随镜头移动而闪
  host.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(BG);
  scene.fog = new THREE.Fog(BG, 2400, 5600);
  const camera = new THREE.PerspectiveCamera(32, 1, 4, 5000);
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envTex = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4 }));
  composer.addPass(new RenderPass(scene, camera));
  const gtao = new GTAOPass(scene, camera, 1, 1);
  gtao.updateGtaoMaterial({ radius: 1.8, distanceExponent: 1.6, thickness: 1.5, scale: 1.0, samples: 16, distanceFallOff: 1.0 });
  gtao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 8, rings: 2, samples: 16 });
  gtao.blendIntensity = 0.85;
  composer.addPass(gtao);
  composer.addPass(new OutputPass());

  scene.add(new THREE.HemisphereLight(0xffffff, 0xe6e8ea, 2.0));
  const sun = new THREE.DirectionalLight(0xfff4e6, 2.3);
  sun.castShadow = true;
  sun.shadow.mapSize.set(4096, 4096);
  sun.shadow.bias = -0.00012; sun.shadow.normalBias = 0.9;
  const sc = sun.shadow.camera; sc.left = -320; sc.right = 320; sc.top = 320; sc.bottom = -320; sc.near = 10; sc.far = 1600;
  scene.add(sun, sun.target);
  const shadowGround = new THREE.Mesh(new THREE.PlaneGeometry(8000, 8000), new THREE.ShadowMaterial({ opacity: 0.11 }));
  shadowGround.rotation.x = -Math.PI / 2; shadowGround.receiveShadow = true;
  scene.add(shadowGround);

  // ---------- 热力（余热从能源站向外扩散） ----------
  const heat = { uOn: { value: 0 }, uFront: { value: 0 }, uTime: { value: 0 },
    uStations: { value: Array.from({ length: 6 }, () => new THREE.Vector3(1e6, 0, 1e6)) } };   // 最多 6 个热源（A–E + 储热）
  function heatify(mat, color, strength) {
    mat.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, heat, { uHeatColor: { value: color }, uHeatStrength: { value: strength } });
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWorldH;')
        .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvWorldH = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
        varying vec3 vWorldH; uniform float uOn; uniform float uFront; uniform float uTime;
        uniform vec3 uStations[6]; uniform vec3 uHeatColor; uniform float uHeatStrength;`)
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        float dH = 1e9;
        for (int i = 0; i < 6; i++) dH = min(dH, distance(vWorldH.xz, uStations[i].xz));
        float lit = uOn * smoothstep(uFront, uFront - 80.0, dH);
        float flow = 1.0;
        diffuseColor.rgb = mix(diffuseColor.rgb, uHeatColor, lit * 0.85);
        totalEmissiveRadiance += uHeatColor * lit * flow * uHeatStrength;`);
    };
    mat.customProgramCacheKey = () => 'heat-' + color.getHexString() + strength;
  }

  const matCache = new Map();
  function material(name) {
    if (matCache.has(name)) return matCache.get(name);
    let m;
    if (REAL[name]) {                                  // 能源站：真实材质 + 环境反射（金属才有质感）
      const [c, metal, rough] = REAL[name];
      m = new THREE.MeshStandardMaterial({ color: c, metalness: metal, roughness: rough, envMap: envTex, envMapIntensity: metal > 0.5 ? 0.9 : 0.35, side: THREE.DoubleSide });
      if (name === 'r_light') { m.emissive = new THREE.Color('#fff1c9'); m.emissiveIntensity = 0.6; }
      if (name === 'r_glass' || name === 'r_gglass') { m.transparent = true; m.opacity = name === 'r_gglass' ? 0.22 : 0.45; m.depthWrite = false; }
      m.name = name; matCache.set(name, m); return m;
    }
    if (name === 'glass') m = new THREE.MeshStandardMaterial({ color: 0xf4f8f7, roughness: 0.15, transparent: true, opacity: 0.35, depthWrite: false });
    else m = new THREE.MeshStandardMaterial({ color: PALETTE[name] || PALETTE.clay, roughness: name === 'water' ? 0.35 : 0.82, metalness: 0 });
    m.name = name;
    if (name === 'lamp') { m.emissive = new THREE.Color('#fff1c9'); m.emissiveIntensity = 0.35; }
    if (HEAT_MATS.has(name)) heatify(m, name === 'elec' ? new THREE.Color('#2f8fd8') : name === 'ret' ? PEACH : name === 'trunk' ? TRUNK : ORANGE, name === 'ret' ? 0.5 : name === 'trunk' ? 1.5 : 1.1);
    matCache.set(name, m);
    return m;
  }

  // ---------- 资源 ----------
  const draco = new DRACOLoader().setDecoderPath(base + '/draco/');
  const loader = new GLTFLoader().setDRACOLoader(draco);
  const [gltf, inst, layout] = await Promise.all([
    loader.loadAsync(base + '/models/campus.glb', (e) => e.total && onProgress(e.loaded / e.total)),
    fetch(base + '/models/instances.json').then(r => r.json()),
    fetch(base + '/assets/principle/site-layout.json').then(r => r.json()),
  ]);
  layout.stations.forEach((s, i) => heat.uStations.value[i]?.copy(toThree(s.x, s.y)));

  const pickables = [];
  const groups = {};                                    // hc_kind + station → 对象
  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    const mapped = mats.map(m => material(m?.name || 'clay'));
    o.material = Array.isArray(o.material) ? mapped : mapped[0];
    o.castShadow = !o.name.startsWith('env.'); o.receiveShadow = true;
  });
  // 能源站设备着色：每类设备一种主题色（白膜楼保持纯白）
  const TINT = {
    datacenter: { clay: '#ebe6ff', mid: '#d6cdff', dark: '#7d6cff', window: '#c9bfff' },
    heatpump: { clay: '#fff3d6', mid: '#ffe3a0', dark: '#eaa600' },
    exchanger: { clay: '#ffefe6', mid: '#ffd5bd', dark: '#ff7038' },
    buffer_tank: { clay: '#fcf6f2', mid: '#ffd5bd', dark: '#ff6a2b' },
    cooler: { clay: '#e9f6fd', mid: '#cbe8f8', dark: '#3aa3dc' },
    power: { clay: '#e9f1fb', mid: '#cfe0f4', dark: '#2f7fd0' },
    substation: { clay: '#fff0e6', mid: '#ffd5bd', dark: '#ff6a2b' },
    greenhouse: { clay: '#eef7ea', mid: '#d3ecc8', dark: '#3b9d5b', window: '#e0f2e3' },
  };
  const tinted = new Map();
  function tint(kind, m) {
    const t = TINT[kind]?.[m.name];
    if (!t) return m;
    const key = kind + ':' + m.name;
    if (!tinted.has(key)) {
      const c = m.clone(); c.color = new THREE.Color(t); c.name = m.name;
      // 设备是漆面金属：比白膜楼略亮、略光滑；深色点缀件稍带自发光，阴影里也保持颜色
      c.roughness = m.name === 'dark' ? 0.45 : 0.6; c.metalness = 0.05;
      if (m.name === 'dark') { c.emissive = new THREE.Color(t); c.emissiveIntensity = 0.12; }
      tinted.set(key, c);
    }
    return tinted.get(key);
  }
  // 多材质对象导入后是“组 + 子网格”，extras 在组上：把属性同步给子网格，拾取时再回到组
  const CLICKABLE = ['user', 'power', 'datacenter', 'exchanger', 'buffer_tank', 'heatpump', 'greenhouse', 'cooler', 'canteen', 'substation',
    'btes', 'bess', 'switchgear', 'pv', 'pumpstation', 'makeup', 'emc'];
  const roots = [];
  gltf.scene.traverse((o) => { if (o.userData?.hc_kind) roots.push(o); });
  for (const node of roots) {
    const ud = node.userData;
    if (!CLICKABLE.includes(ud.hc_kind)) continue;
    node.traverse((m) => {
      if (!m.isMesh) return;
      m.userData = { ...ud, _root: node }; pickables.push(m);
      if (TINT[ud.hc_kind]) m.material = Array.isArray(m.material) ? m.material.map(x => tint(ud.hc_kind, x)) : tint(ud.hc_kind, m.material);
    });
    const key = ud.hc_kind + (ud.hc_station ? '.' + ud.hc_station : '');
    (groups[key] ||= []).push(node);
  }
  scene.add(gltf.scene);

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


  // ---------- 工博环线：直埋在路下，地面只画一条示踪带（远看也能认出三站串成一个环；“余热”打开时发光） ----------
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

  // ---------- 被服务楼的地面轮廓（热力打开时发光） ----------
  const haloMat = new THREE.MeshStandardMaterial({ color: '#f7efe9', roughness: 0.8, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 });
  heatify(haloMat, ORANGE, 1.4);
  for (const u of layout.users) {
    const pts = u.poly.map(([x, y]) => toThree(x, y, 0.25));
    const cx = pts.reduce((s, p) => s + p.x, 0) / pts.length, cz = pts.reduce((s, p) => s + p.z, 0) / pts.length;
    pts.forEach(p => { const dx = p.x - cx, dz = p.z - cz, L = Math.hypot(dx, dz) || 1; p.x += dx / L * 1.6; p.z += dz / L * 1.6; });
    const curve = new THREE.CatmullRomCurve3(pts, true, 'catmullrom', 0.02);
    const ring = curve.getPoints(pts.length * 6).map(v => [v.x, -v.z]);
    const halo = new THREE.Mesh(ribbonGeo(ring, 0.35, 0.14), haloMat);   // 地面细线：接入的楼（“余热”打开时发光）
    scene.add(halo);
  }

  // ---------- 树、路灯（实例化） ----------
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
  function instanced(geo, mat, rows, fn, shadow = true) {
    const mesh = new THREE.InstancedMesh(geo, mat, rows.length);
    rows.forEach((r, i) => { fn(r, m4); mesh.setMatrixAt(i, m4); });
    mesh.castShadow = shadow; mesh.receiveShadow = true;
    scene.add(mesh);
    return mesh;
  }
  const trunkGeo = new THREE.CylinderGeometry(0.14, 0.18, 2.4, 6).translate(0, 1.2, 0);
  const roundGeo = new THREE.IcosahedronGeometry(2.3, 1).scale(1, 1.05, 1).translate(0, 3.9, 0);
  const coneGeo = new THREE.ConeGeometry(1.9, 5.2, 8).translate(0, 4.6, 0);
  const place = ([x, y, rz, s, sz], m) => { q.setFromAxisAngle(up, rz); m.compose(toThree(x, y), q, new THREE.Vector3(s, sz, s)); };
  // 树只保留约九分之一（按位置散列挑选，结果稳定），纯白、不投影，只做点缀不抢画面
  const keep = (t) => (Math.abs(Math.round(t[0] * 7 + t[1] * 13)) % 9) === 0;
  inst.trees = inst.trees.filter(keep).map(t => [t[0], t[1], t[2], t[3] * 0.75, t[4] * 0.75, t[5]]);
  const rounds = inst.trees.filter(t => t[5] === 0), cones = inst.trees.filter(t => t[5] === 1);
  instanced(trunkGeo, material('treeTrunk'), inst.trees, place, false);
  instanced(roundGeo, material('tree'), rounds, place, false);
  instanced(coneGeo, material('tree'), cones, place, false);
  const poleGeo = new THREE.CylinderGeometry(0.07, 0.09, 6.6, 6).translate(0, 3.3, 0);
  const headGeo = new THREE.BoxGeometry(1.5, 0.12, 0.3).translate(0.7, 6.5, 0);
  const lampPlace = ([x, y, rz], m) => { q.setFromAxisAngle(up, rz); m.compose(toThree(x, y), q, new THREE.Vector3(1, 1, 1)); };
  instanced(poleGeo, material('curb'), inst.lamps, lampPlace, false);
  instanced(headGeo, material('lamp'), inst.lamps, lampPlace, false);

  renderer.shadowMap.needsUpdate = true;

  // ---------- 相机、控制器 ----------
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true; controls.dampingFactor = 0.08;
  const MAX_D = 2400;
  controls.minDistance = 40; controls.maxDistance = MAX_D;
  controls.maxPolarAngle = THREE.MathUtils.degToRad(78);
  controls.screenSpacePanning = false;
  // 和常用地图一致：北朝右上（从西南往东北看）
  const AZ = THREE.MathUtils.degToRad(55);
  function pose(target, dist, elevDeg, az = AZ) {
    const e = THREE.MathUtils.degToRad(elevDeg);
    const fwd = new THREE.Vector3(Math.sin(az), 0, -Math.cos(az));      // 东偏北 → three 的 (x, -z)
    return { target: target.clone(), pos: target.clone().addScaledVector(fwd, -dist * Math.cos(e)).add(new THREE.Vector3(0, dist * Math.sin(e), 0)) };
  }
  const curAz = () => { const d = camera.position.clone().sub(controls.target); return Math.atan2(-d.x, d.z); };
  const stationA = layout.stations.find(s => s.id === 'A');
  const homePose = pose(toThree(stationA.x - 40, stationA.y + 10), 330, 36);
  // 开场：先在全校正上方俯视（方位角不变，画面方向和之后一致），再一边降低、一边转成斜视飞向工博A
  const topPose = pose(toThree(-420, -260), 2300, 89.4);
  camera.position.copy(topPose.pos); controls.target.copy(topPose.target);

  let tween = null;
  const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  function flyTo(p, ms = 1600) {
    tween = { t0: performance.now(), ms, fromPos: camera.position.clone(), fromTgt: controls.target.clone(), toPos: p.pos, toTgt: p.target };
  }
  // 沿球面飞：目标点平移、距离按对数缩、仰角稍晚一点才压下来（先推近再倾斜），不会走直线穿过半空
  const sph = (p) => { const d = p.pos.clone().sub(p.target), dist = d.length(); return { t: p.target.clone(), dist, el: Math.asin(d.y / dist), az: Math.atan2(-d.x, d.z) }; };
  function orbitTo(from, to, ms, delay = 0) {
    tween = { orbit: true, t0: performance.now() + delay, ms, a: sph(from), b: sph(to) };
  }
  function orbitStep(tw, t) {
    const { a, b } = tw, k = ease(t), kEl = ease(THREE.MathUtils.clamp((t - 0.18) / 0.82, 0, 1));
    let dAz = b.az - a.az; while (dAz > Math.PI) dAz -= Math.PI * 2; while (dAz < -Math.PI) dAz += Math.PI * 2;
    const p = pose(a.t.clone().lerp(b.t, k), Math.exp(THREE.MathUtils.lerp(Math.log(a.dist), Math.log(b.dist), k)), THREE.MathUtils.radToDeg(THREE.MathUtils.lerp(a.el, b.el, kEl)), a.az + dAz * k);
    camera.position.copy(p.pos); controls.target.copy(p.target);
  }

  // ---------- 拾取 ----------
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
  let downAt = null, hovered = null;
  const pick = (ev) => {
    const r = renderer.domElement.getBoundingClientRect();
    ndc.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    const hit = ray.intersectObjects(pickables, false)[0];
    return hit ? { obj: hit.object, point: hit.point } : null;
  };
  renderer.domElement.addEventListener('pointerdown', (e) => { downAt = { x: e.clientX, y: e.clientY }; });
  renderer.domElement.addEventListener('pointerup', (e) => {
    if (!downAt || Math.hypot(e.clientX - downAt.x, e.clientY - downAt.y) > 5) return;   // 拖动不算点击
    const h = pick(e);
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
    onPick(ud, root);
  });
  renderer.domElement.addEventListener('pointermove', (e) => {
    if (e.buttons) return;
    const h = pick(e);
    const o = h?.obj || null;
    const ud = o ? (o.userData._root || o).userData : null;
    if (o !== hovered) { hovered = o; renderer.domElement.style.cursor = o ? 'pointer' : ''; }
    onHover(ud, e);
  });

  function bounds(objs) {
    const b = new THREE.Box3();
    objs.forEach(o => b.expandByObject(o));
    return b;
  }
  function focusObject(objOrList, distMul = 2.4, minD = 70) {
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

  // ---------- 选中效果：物体一层柔光 + 地面贴着外轮廓的一圈描边 + 底下一片柔和光斑（淡入后静止，不做扩散波纹） ----------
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
  function select(objs, kind, { glow = true, box = null, outline = true } = {}) {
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
    edge.material.color.copy(col); edge.visible = outline;                     // 整站不描边：一圈线会像围墙
    const ps = outline ? size * 1.2 + 10 : size * 0.9;
    pool.position.set(c.x, 0.28, c.z); pool.scale.set(ps, 1, ps);
    pool.material.color.copy(col); pool.visible = true;
    selT0 = performance.now();
  }
  function tickSelect(now) {
    if (selT0 < 0) return;
    const k = Math.min(1, (now - selT0) / 600), e = 1 - Math.pow(1 - k, 3);      // 淡入 0.6 秒后静止
    edge.material.opacity = 0.8 * e; pool.material.opacity = 0.12 * e;
    const breathe = 0.04 * Math.sin(now / 1000 * 1.6);                           // 物体柔光：很慢、很轻的呼吸
    glowMats.forEach(m => { m.emissiveIntensity = (0.2 + breathe) * e; });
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
    for (const [k, a] of Object.entries(INFRA_ANCHOR)) { if (!/^P\d/.test(k)) continue; const d = Math.hypot(a.x - p.x, a.z - p.z); if (d < bd) { bd = d; best = k; } }
    return best;
  }

  // ---------- 标注锚点（HTML 叠加层） ----------
  function anchor(key) {
    const objs = groups[key];
    if (!objs) return null;
    const b = bounds(objs);
    return new THREE.Vector3((b.min.x + b.max.x) / 2, b.max.y + 4, (b.min.z + b.max.z) / 2);
  }
  // 站名标签、热力波纹的中心：取该站实际设备的包围盒中心（B、C 夸张放大后与原中心不同）
  const stationCenter = (id) => {
    const objs = Object.entries(groups).filter(([k]) => k.endsWith('.' + id) && ['datacenter', 'exchanger', 'buffer_tank', 'heatpump', 'cooler', 'power'].includes(k.split('.')[0])).flatMap(([, v]) => v);
    return objs.length ? bounds(objs).getCenter(new THREE.Vector3()) : null;
  };
  const STATION_ANCHOR = Object.fromEntries(layout.stations.map((s, i) => {
    const c = stationCenter(s.id) || toThree(s.x, s.y);
    heat.uStations.value[i]?.set(c.x, 0, c.z);
    return [s.id, new THREE.Vector3(c.x, 22, c.z)];
  }));
  // 区块 → 每个站点对应的对象（没有的站返回空，由页面决定退回哪一站）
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
  // 配套设施标签锚点（储热、能源管理中心、开闭所、中继泵站）
  const INFRA_ANCHOR = {};
  const inf = layout.infra || {};
  if (inf.btes) { INFRA_ANCHOR.btes = toThree(inf.btes.x, inf.btes.y, 12); heat.uStations.value[5].copy(toThree(inf.btes.x, inf.btes.y)); }
  if (inf.a2) for (const k of ['emc', 'switchgear']) if (inf.a2[k]) INFRA_ANCHOR[k] = toThree(inf.a2[k][0], inf.a2[k][1], 14);
  (inf.pumps || []).forEach(p => { INFRA_ANCHOR[p.id] = toThree(p.x, p.y, 10); });
  const v = new THREE.Vector3();
  function project(p) {
    v.copy(p).project(camera);
    const r = renderer.domElement.getBoundingClientRect();
    return { x: (v.x + 1) / 2 * r.width, y: (1 - v.y) / 2 * r.height, visible: v.z < 1 && v.z > -1 };
  }

  // ---------- 循环 ----------
  // 桌面端：默认把画面往右让（左侧有文字卡片）；面板打开时往左让
  let panelOpen = false;
  // 桌面：面板在右，画面往左让；手机：面板在下，画面往上让，选中的东西不被面板挡住
  const baseShift = () => { const sz = renderer.getSize(new THREE.Vector2()); return innerWidth <= 1000 ? [0, panelOpen ? sz.y * 0.27 : 0] : [panelOpen ? sz.x * 0.23 : 0, 0]; };
  let running = true, last = performance.now(), front = 0, target = 0, shift = [0, 0], shiftT = [0, 0];
  const listeners = [];
  function frame(now) {
    requestAnimationFrame(frame);
    if (!running) return;
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    if (tween) {
      const t = THREE.MathUtils.clamp((now - tween.t0) / tween.ms, 0, 1), k = ease(t);
      if (tween.orbit) orbitStep(tween, t);
      else { camera.position.lerpVectors(tween.fromPos, tween.toPos, k); controls.target.lerpVectors(tween.fromTgt, tween.toTgt, k); }
      if (t >= 1) { tween = null; controls.maxDistance = MAX_D; }
    }
    controls.update();
    // 面板打开时把画面往左让，选中的区块落在左半边
    const kS = Math.min(1, dt * 6); shift[0] += (shiftT[0] - shift[0]) * kS; shift[1] += (shiftT[1] - shift[1]) * kS;
    const sz = renderer.getSize(new THREE.Vector2());
    if (Math.abs(shift[0]) > 0.5 || Math.abs(shift[1]) > 0.5) camera.setViewOffset(sz.x, sz.y, shift[0], shift[1], sz.x, sz.y); else if (camera.view) camera.clearViewOffset();
    // 热力：前沿从能源站向外推进 / 收回
    heat.uTime.value = now / 1000;
    front += ((target ? 1800 : 0) - front) * Math.min(1, dt * (target ? 0.55 : 1.6));
    heat.uFront.value = front; heat.uOn.value = target ? 1 : Math.min(1, front / 200);
    // 近裁面随镜头距离走：深度精度够，远近都不会 z-fighting 闪烁
    const dist = camera.position.distanceTo(controls.target);
    const near = THREE.MathUtils.clamp(dist * 0.06, 2, 160), far = dist * 2.5 + 3000;
    if (Math.abs(near - camera.near) > camera.near * 0.02 || Math.abs(far - camera.far) > 50) { camera.near = near; camera.far = far; camera.updateProjectionMatrix(); }
    gtao.blendIntensity = THREE.MathUtils.clamp(0.9 - dist / 600, 0.08, 0.6);   // 近看有 AO、远看几乎没有，白膜保持干净不发灰
    tickSelect(now);
    composer.render(dt);
    listeners.forEach(fn => fn());
  }
  function resize() {
    const r = host.getBoundingClientRect();
    renderer.setSize(r.width, r.height, false);
    composer.setPixelRatio(renderer.getPixelRatio()); composer.setSize(r.width, r.height);
    camera.aspect = r.width / Math.max(1, r.height); camera.updateProjectionMatrix();
  }
  new ResizeObserver(() => { resize(); shiftT = baseShift(); }).observe(host); resize(); shiftT = baseShift(); shift = [...shiftT];
  new IntersectionObserver(([e]) => { running = e.isIntersecting; last = performance.now(); }).observe(host);
  requestAnimationFrame(frame);

  return {
    intro(play = true) { if (play) {
      const top = pose(topPose.target, 2300 * THREE.MathUtils.clamp(1 / camera.aspect, 1, 1.3), 89.4);   // 竖屏视野窄，拉高一些，整个校园都在画面里
      controls.maxDistance = Math.max(MAX_D, top.pos.distanceTo(top.target) * 1.05);                     // 开场时临时放开最远距离，落地后恢复
      camera.position.copy(top.pos); controls.target.copy(top.target); orbitTo(top, homePose, 4200, 700); } else { camera.position.copy(homePose.pos); controls.target.copy(homePose.target); } },
    home() { clearSelect(); flyTo(homePose, 1400); },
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
      if (objs.length) { focusObject(objs, id === 'D' || id === 'E' ? 2.6 : 1.25, 90); select(objs, 'station', { glow: false, outline: false }); return; }
      const c = STATION_ANCHOR[id]; if (c) flyTo(pose(new THREE.Vector3(c.x, 0, c.z), 170, 38, curAz()), 1500);
    },
    focusInfra(key) {
      if (/^P\d/.test(key)) return focusPoint(INFRA_ANCHOR[key], 16, 'pumpstation');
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
    layout,
  };
}
