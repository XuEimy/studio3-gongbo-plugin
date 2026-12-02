p='src/hero3d.js'; s=open(p,encoding='utf-8').read()
# 1) 真实材质表 + 环境贴图
a="import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';\n"
s=s.replace(a, a+"import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';\n",1)
a="const HEAT_MATS = new Set(['heat', 'trunk', 'ret', 'elec']);"
s=s.replace(a, a+"""
// 能源站真实材质（与 blender/heatcore/real.py、props.py 同名同参数）：[颜色, 金属度, 粗糙度]
const REAL = {
  r_paint: ['#E3E5E2', 0, 0.4], r_panel: ['#D5D8D7', 0, 0.45], r_grey: ['#9A9FA3', 0, 0.45], r_dark: ['#3A3F44', 0, 0.5],
  r_galv: ['#A6ABAE', 0.85, 0.4], r_alu: ['#CBD0D3', 1, 0.3], r_ss: ['#C3C7CA', 0.95, 0.24], r_steel: ['#5F656A', 0.8, 0.42],
  r_concrete: ['#C2BEB6', 0, 0.92], r_joint: ['#8E8A83', 0, 0.95], r_pit: ['#6A6C6B', 0, 0.95], r_blue: ['#2B5C9C', 0, 0.34],
  r_red: ['#B3302A', 0, 0.38], r_yellow: ['#E5AE0E', 0, 0.42], r_rubber: ['#202325', 0, 0.75], r_louver: ['#7A8085', 0.4, 0.45],
  r_fin: ['#AEB8BC', 0.9, 0.34], r_roof: ['#B7BABB', 0, 0.85], r_sign: ['#F2F2EF', 0, 0.5], r_glass: ['#9FB3BC', 0.2, 0.08],
  r_dc: ['#6E5CE8', 0, 0.38], r_cool: ['#3AA3DC', 0, 0.38], r_light: ['#FFF6E0', 0, 0.3],
  r_hivis: ['#FF7A1A', 0, 0.6], r_skin: ['#C99272', 0, 0.6], r_navy: ['#2E3A4F', 0, 0.7], r_wood: ['#A9825A', 0, 0.85],
  r_carton: ['#C8A06E', 0, 0.85], r_cone: ['#F26A1B', 0, 0.5], r_white: ['#F2F2F0', 0, 0.35], r_pv: ['#1F2D44', 0.3, 0.18], r_tire: ['#1C1D1F', 0, 0.8],
};""",1)
a="  const matCache = new Map();\n  function material(name) {\n    if (matCache.has(name)) return matCache.get(name);\n    let m;\n"
assert a in s
s=s.replace(a, a+"""    if (REAL[name]) {                                  // 能源站：真实材质 + 环境反射（金属才有质感）
      const [c, metal, rough] = REAL[name];
      m = new THREE.MeshStandardMaterial({ color: c, metalness: metal, roughness: rough, envMap: envTex, envMapIntensity: metal > 0.5 ? 0.9 : 0.35, side: THREE.DoubleSide });
      if (name === 'r_light') { m.emissive = new THREE.Color('#fff1c9'); m.emissiveIntensity = 0.6; }
      m.name = name; matCache.set(name, m); return m;
    }
""",1)
a="  const composer = new EffectComposer("
assert a in s
s=s.replace(a,"  const pmrem = new THREE.PMREMGenerator(renderer);\n  const envTex = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;\n"+a,1)
# 2) 去掉网页自己画的站场底板 / 围栏 / 发光边框（站场模型已自带）
i0=s.index("  const m4Fence = new THREE.Matrix4();")
i1=s.index("postMesh.castShadow = true; scene.add(postMesh);")
i1=s.index("\n",i1)+1
s=s[:i0]+s[i1:]
# 3) 树再少：约九分之一
s=s.replace("% 5) === 0;","% 9) === 0;",1).replace("树只保留约五分之一","树只保留约九分之一",1)
open(p,'w',encoding='utf-8').write(s); print('ok')
