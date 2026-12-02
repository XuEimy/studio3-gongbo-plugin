"""Mac 项目目录里运行：网页接入全系统配套设施（计算、3D 点击、标签、原理区块“基础设施全景”）。"""
import re
CASCADE_SYSTEM = "\n// ---------------- 全系统：新建算力 + 既有算力接入 + 跨季节储热（情景，待校准） ----------------\nexport const systemAssumptions = Object.freeze({\n  existingKW: 300,                 // 工博D + 工博E：济事楼、智信馆机房 / GPU 实验室，假设各 150 kW 电功率（候选，待核实）\n  existingRecovery: 0.8,           // 风冷 / 冷冻水回水能收回的比例\n  hpCOP: 4.0,                      // 热泵把约 25℃ 的机房余热提到 45℃：送出热 = 回收热 × COP / (COP − 1)\n  hygonKW: 500,                    // 海光千卡工科智算集群（位置未公开，只作情景，不在图上）\n  btes: { boreholeDepthM: 100, wPerM: 40, chargeEff: 0.9, recoveryEff: 0.55 },   // 运动场下钻孔群：每米 40 W 充热，跨季回收 55%\n});\n\nexport function campusSystem(users, holes = 230, sys = systemAssumptions, a = campusAssumptions) {\n  const plan = campusPlan(users, ['A', 'B', 'C'], a);\n  const v = a.vacationOccupancy;\n  const exDaily = (kw) => kw * 24 * sys.existingRecovery * sys.hpCOP / (sys.hpCOP - 1);\n  const run = (existingKW) => {\n    let used = 0, recovered = 0, rejected = 0, demand = 0, exUsed = 0, hpGrid = 0;\n    const periods = [];\n    for (const [days, season, vac] of a.months) {\n      for (const [w, occ] of [[1 - vac, 1], [vac, v]]) {\n        const d = campusDay(users, plan.itKW, season, occ, a), n = days * w;\n        const ex = Math.min(exDaily(existingKW), d.deficit);\n        used += n * d.used; recovered += n * d.recovered; rejected += n * d.rejected; demand += n * (d.used + d.deficit);\n        exUsed += n * ex; hpGrid += n * ex / sys.hpCOP;\n        periods.push({ season, n, rejected: d.rejected, deficit: d.deficit - ex });\n      }\n    }\n    const chargeKW = holes * sys.btes.boreholeDepthM * sys.btes.wPerM / 1000;\n    const offWinter = periods.filter(p => p.season !== 'winter');\n    const charge = offWinter.reduce((s, p) => s + p.n * Math.min(p.rejected, chargeKW * 24), 0) * sys.btes.chargeEff;\n    const winterDeficit = periods.filter(p => p.season === 'winter').reduce((s, p) => s + p.n * p.deficit, 0);\n    const btesOut = Math.min(charge * sys.btes.recoveryEff, winterDeficit);\n    const M = (x) => Math.round(x / 1000);\n    return {\n      demandMWh: M(demand), newUsedMWh: M(used), existingUsedMWh: M(exUsed), btesChargeMWh: M(charge), btesOutMWh: M(btesOut),\n      rejectedMWh: M(rejected - charge / sys.btes.chargeEff), hpGridMWh: M(hpGrid), chargeKW: Math.round(chargeKW),\n      coverage: { newOnly: used / demand * 100, withExisting: (used + exUsed) / demand * 100, withBtes: (used + exUsed + btesOut) / demand * 100 },\n      utilization: { newOnly: used / recovered * 100, withBtes: (used + btesOut) / recovered * 100 },\n    };\n  };\n  return { itKW: plan.itKW, existingKW: sys.existingKW, hygonKW: sys.hygonKW, holes, assumptions: sys,\n    base: run(sys.existingKW), hygon: run(sys.existingKW + sys.hygonKW) };\n}\n"

# ---------- 1) cascade.js：全系统测算 ----------
p = 'src/cascade.js'; s = open(p, encoding='utf-8').read()
if 'campusSystem' not in s:
    s += CASCADE_SYSTEM
    open(p, 'w', encoding='utf-8').write(s)

# ---------- 2) 数字脚本：写 system ----------
p = 'scripts/build_principle_numbers.mjs'; s = open(p, encoding='utf-8').read()
if 'campusSystem' not in s:
    s = s.replace("import { campusPlan, campusAssumptions as A } from '../src/cascade.js';",
                  "import { campusPlan, campusSystem, campusAssumptions as A } from '../src/cascade.js';", 1)
    a = "  campus: { itKW: p.itKW,"
    assert a in s
    s = s.replace(a, "  system: (() => { const q = campusSystem(users, layout.infra?.btes?.holes || 200); const f = (o) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, typeof v === 'number' ? Math.round(v * 10) / 10 : v])); "
                     "return { ...q, base: { ...q.base, coverage: f(q.base.coverage), utilization: f(q.base.utilization) }, hygon: { ...q.hygon, coverage: f(q.hygon.coverage), utilization: f(q.hygon.utilization) }, pumps: layout.infra?.pumps?.length || 0 }; })(),\n" + a, 1)
    s = s.replace("console.log('wrote', out, '· IT', p.itKW, 'kW ·', users.length, '栋 · 全年利用率', annual.utilization, '%');",
                  "console.log('wrote', out, '· IT', p.itKW, 'kW ·', users.length, '栋 · 全年利用率', annual.utilization, '% · 覆盖', JSON.stringify(data.system.base.coverage), '海光情景', JSON.stringify(data.system.hygon.coverage));", 1)
    open(p, 'w', encoding='utf-8').write(s)

# ---------- 3) 测试 ----------
p = 'tests/campus.test.js'; s = open(p, encoding='utf-8').read()
if 'campusSystem' not in s:
    s += """
import { campusSystem } from '../src/cascade.js';
test('全系统：既有算力与跨季节储热只增加覆盖率，且不超过 100%', () => {
  const lay = JSON.parse(readFileSync(new URL('../public/assets/principle/site-layout.json', import.meta.url)));
  const q = campusSystem(lay.users, 200);
  const c = q.base.coverage;
  assert.ok(c.newOnly > 0 && c.newOnly <= c.withExisting && c.withExisting <= c.withBtes && c.withBtes <= 100);
  assert.ok(q.hygon.coverage.withBtes >= c.withBtes);
  assert.ok(q.base.utilization.withBtes >= q.base.utilization.newOnly);
  assert.ok(q.base.btesOutMWh <= q.base.btesChargeMWh);
});
"""
    if "import { readFileSync }" not in s and "readFileSync" not in s.split('test(')[0]:
        s = "import { readFileSync } from 'node:fs';\n" + s
    open(p, 'w', encoding='utf-8').write(s)

# ---------- 4) hero3d.js ----------
p = 'src/hero3d.js'; s = open(p, encoding='utf-8').read()
R = [
    ("    uStations: { value: [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()] } };",
     "    uStations: { value: Array.from({ length: 6 }, () => new THREE.Vector3(1e6, 0, 1e6)) } };   // 最多 6 个热源（A–E + 储热）"),
    ("uniform vec3 uStations[3];", "uniform vec3 uStations[6];"),
    ("for (int i = 0; i < 3; i++) dH = min(dH, distance(vWorldH.xz, uStations[i].xz));",
     "for (int i = 0; i < 6; i++) dH = min(dH, distance(vWorldH.xz, uStations[i].xz));"),
    ("  const CLICKABLE = ['user', 'power', 'datacenter', 'exchanger', 'buffer_tank', 'heatpump', 'greenhouse', 'cooler', 'canteen', 'substation'];",
     "  const CLICKABLE = ['user', 'power', 'datacenter', 'exchanger', 'buffer_tank', 'heatpump', 'greenhouse', 'cooler', 'canteen', 'substation',\n"
     "    'btes', 'bess', 'switchgear', 'pv', 'pumpstation', 'makeup', 'emc'];"),
    ("      const map = { '01': 'power.A', '02': 'datacenter.A', '03': ['buffer_tank.A', 'exchanger.A', 'heatpump.A'], '06': 'greenhouse.A', '07': 'cooler.A', '05': 'canteen' };",
     "      const map = { '01': 'power.A', '02': 'datacenter.A', '03': ['buffer_tank.A', 'exchanger.A', 'heatpump.A'], '06': 'greenhouse.A', '07': 'cooler.A', '05': 'canteen',\n"
     "        '08': 'btes', '09': ['switchgear.A', 'bess.A', 'emc.A'], '10': ['makeup.A'], '11': ['emc.A', 'switchgear.A'] };"),
    ("    stationScreen(id) {",
     "    infraScreen(key) { const p = INFRA_ANCHOR[key]; return p && camera.position.distanceTo(controls.target) < 1500 ? project(p) : null; },\n    stationScreen(id) {"),
]
for a, b in R:
    assert a in s, a[:60]
    s = s.replace(a, b, 1)
a = "  const v = new THREE.Vector3();\n  function project(p) {"
assert a in s
s = s.replace(a, """  // 配套设施标签锚点（储热、能源管理中心、开闭所、中继泵站）
  const INFRA_ANCHOR = {};
  const inf = layout.infra || {};
  if (inf.btes) { INFRA_ANCHOR.btes = toThree(inf.btes.x, inf.btes.y, 12); heat.uStations.value[5].copy(toThree(inf.btes.x, inf.btes.y)); }
  if (inf.a2) for (const k of ['emc', 'switchgear']) if (inf.a2[k]) INFRA_ANCHOR[k] = toThree(inf.a2[k][0], inf.a2[k][1], 14);
  (inf.pumps || []).forEach(p => { INFRA_ANCHOR[p.id] = toThree(p.x, p.y, 10); });
""" + a, 1)
open(p, 'w', encoding='utf-8').write(s)

# ---------- 5) home.js ----------
p = 'src/home.js'; s = open(p, encoding='utf-8').read()
a = "};\nlet DATA = null;"
assert a in s
s = s.replace(a, """  '08': { c: '--heat', name: '跨季节储热', where: '主运动场草坪下 · 钻孔群 + 跑道外储热机房', img: 'station',
    text: '夏天和暑假用不完的热，不再全靠干冷器排掉，而是灌进运动场草坪下约 100 m 深的钻孔群，把土壤慢慢加热；到冬天再抽出来补采暖缺口。地面上只看得到集分水器井和机房，草坪照常用。',
    stats: (d) => d.system ? [`<b>${fmt(d.system.holes)}</b> 孔 × 100 m`, `夏存 <b>${fmt(d.system.base.btesChargeMWh)}</b> MWh · 冬取 <b>${fmt(d.system.base.btesOutMWh)}</b> MWh`] : [] },
  '09': { c: '--elec', name: '配电 · 储能 · 光伏', where: '工博A 南侧开闭所 · 各站储能舱 · 屋面与车棚光伏', img: 'station',
    text: '新建 10 kV 开闭所从校园配电网取电，直埋电缆送到三座站的箱变；每站一个储能舱削峰填谷、断电时保证芯片冷却泵不停；热泵机房、能源管理中心屋面和 B、C 站车棚铺光伏。',
    stats: (d) => d.system ? [`热泵用电 <b>${fmt(d.system.base.hpGridMWh)}</b> MWh/年`, '容量待供电部门核实'] : [] },
  '10': { c: '--peach', name: '热网配套', where: `${3} 座中继泵站 · 定压补水及水处理 · 楼栋热计量`, img: 'station',
    text: '环线一圈约 2.4 km，每段中点设一座中继泵站补压；工博A 南侧的定压补水装置用软化水给全网补水、稳压；每栋楼的换热小室里装热量表，按用量结算。冬季尖峰由学校既有热源补足（位置待核实）。',
    stats: (d) => [`环线 <b>${fmt(DATA?.layoutRingKm || 2.4)}</b> km`, '泵站扬程待水力计算'] },
  '11': { c: '--violet', name: '能源管理中心', where: '工博A 南侧 · 两层玻璃小楼', img: 'station',
    text: '数字孪生调度：把算力任务和用热放在一起排——冬天多排训练任务、夏天少排或把热存进地下；监控五座站、三座泵站和 58 栋楼的温度、流量与电量。光纤和热网同沟敷设。',
    stats: (d) => d.system ? [`覆盖率 <b>${d.system.base.coverage.newOnly.toFixed(0)}% → ${d.system.base.coverage.withBtes.toFixed(0)}%</b>`, '新建 + 既有 + 储热'] : [] },
};
const ACCESS = {
  D: { name: '工博D · 济事楼接入站（候选）', src: '济事楼（软件学院）' },
  E: { name: '工博E · 智信馆接入站（候选）', src: '智信馆（电子与信息工程学院）' },
};
let DATA = null;""", 1)
R = [
    ("const STATION = { A: '工博A · 生活区站', B: '工博B · 南区站', C: '工博C · 学院区站' };",
     "const STATION = { A: '工博A · 生活区站', B: '工博B · 南区站', C: '工博C · 学院区站', D: ACCESS.D.name, E: ACCESS.E.name };"),
    ("const KIND_STEP = { power: '01', datacenter: '02', exchanger: '03', buffer_tank: '03', heatpump: '03', substation: '04', canteen: '05', greenhouse: '06', cooler: '07' };",
     "const KIND_STEP = { power: '01', datacenter: '02', exchanger: '03', buffer_tank: '03', heatpump: '03', substation: '04', canteen: '05', greenhouse: '06', cooler: '07',\n"
     "  btes: '08', bess: '09', switchgear: '09', pv: '09', pumpstation: '10', makeup: '10', emc: '11' };"),
    ("    + `<img src=\"/assets/closeups/${info.img}.png\" alt=\"${info.name}的细节渲染\" loading=\"lazy\" />`, `var(${info.c})`, step);",
     "    + (info.img ? `<img src=\"/assets/closeups/${info.img}.png\" alt=\"${info.name}的细节渲染\" loading=\"lazy\" />` : ''), `var(${info.c})`, step);"),
    ("const onPick = (ud) => (ud.hc_kind === 'user' ? openUser(ud) : openBlock(KIND_STEP[ud.hc_kind] || ud.hc_step));",
     """function openAccess(id) {
  const a = ACCESS[id], sys = DATA?.system;
  showPanel(`<span class="tag">既有算力接入</span><h3>${a.name}</h3><p class="where">热源：${a.src} 机房 / GPU 实验室（候选，待核实）</p>`
    + '<p>学校已经在跑的算力，热量大多被空调和冷水机组白白排掉。接入站把机房回水（约 25℃）的热用两台模块式热泵提到 45℃，送上工博环线；夏天用不上时，机房照常用自己的冷机。</p>'
    + (sys ? `<div class="stats"><span>假设 <b>${fmt(sys.existingKW / 2)}</b> kW 电功率</span><span>全网冬季补热 <b>${fmt(sys.base.existingUsedMWh)}</b> MWh/年</span></div>` : '')
    + '<p class="where">位置与机房规模为候选，需与信息化办公室、学院核实。</p>', 'var(--violet)', 'access:' + id);
  api?.focusStation(id);
}
const onPick = (ud) => (ud.hc_kind === 'user' ? openUser(ud) : (ud.hc_station === 'D' || ud.hc_station === 'E') ? openAccess(ud.hc_station) : openBlock(KIND_STEP[ud.hc_kind] || ud.hc_step));"""),
    ("  tags.forEach(t => t.addEventListener('click', () => { closeBlock(); api.focusStation(t.dataset.station); }));\n",
     "  tags.forEach(t => t.addEventListener('click', () => { closeBlock(); ACCESS[t.dataset.station] ? openAccess(t.dataset.station) : api.focusStation(t.dataset.station); }));\n"
     "  const INFRA_TAGS = [['btes', '跨季节储热', '08'], ['emc', '能源管理中心', '11'], ['switchgear', '10 kV 开闭所', '09'], ['P1', '中继泵站', '10'], ['P2', '中继泵站', '10'], ['P3', '中继泵站', '10']];\n"
     "  const infraTags = INFRA_TAGS.map(([key, text, step]) => { const b = document.createElement('button'); b.type = 'button'; b.className = 'infra-tag'; b.textContent = text; b.dataset.infra = key; b.addEventListener('click', (e) => { e.stopPropagation(); openBlock(step); }); labels.appendChild(b); return b; });\n"),
    ("    for (const t of tags) {",
     "    for (const t of infraTags) {\n      const p = api.infraScreen(t.dataset.infra);\n      t.classList.toggle('off', !p || !p.visible || Boolean(zoomed));\n      if (p) t.style.transform = `translate(${p.x}px, ${p.y}px) translateX(-50%)`;\n    }\n    for (const t of tags) {"),
]
for a, b in R:
    assert a in s, a[:60]
    s = s.replace(a, b, 1)
open(p, 'w', encoding='utf-8').write(s)

# ---------- 6) home.html：D/E 站名标签 + 基础设施全景 ----------
p = 'home.html'; s = open(p, encoding='utf-8').read()
a = '            <span class="station-tag" data-station="C">工博C</span>\n'
assert a in s
if 'data-station="D"' not in s:
    s = s.replace(a, a + '            <span class="station-tag access" data-station="D">工博D · 接入</span>\n            <span class="station-tag access" data-station="E">工博E · 接入</span>\n', 1)
open(p, 'w', encoding='utf-8').write(s)
print('web ok')
