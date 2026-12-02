/**
 * 校园规模串联梯级测算（情景假设，透明可改）。
 *
 * 系统：约 400 kW IT 的温水液冷算力舱 → 换热站（供水 45℃）→ 校园管网（沿道路，约 1.7 km 主干）
 *   热量按温度从高到低依次取用（梯级串联）：
 *     ① 热水预热·高温段（18 栋宿舍 + 2 个食堂，楼栋换热机组）  45℃ → 33℃
 *     ② 食堂公共区地暖（低温用户，接回水管）                 33℃ → 28℃
 *     ③ 教学温室（低温用户，接回水管）                       28℃ → 25℃
 *     ④ 热水预热·低温段（自来水 8~22℃ 仍能吸收末端低温热）     25℃ → 冷水温度 + 3℃
 *     ⑤ 干冷器兜底：仍有剩余时排到空气中，保证回水不高于 25℃
 *   热水预热只是预热，终温（≥60℃）由热泵提温机房或楼内既有设备保障；缺口不计入本测算的回收收益。
 *
 * 方法：日能量平衡（kWh/日）。管网流量按回收热量与 20 K 温差设定，每一级最多把水温降到自己的出口温度。
 * 管损沿用 simulation.js 的 1 − e^(−0.0005·L)，L 为沿道路的平均距离。温室需求直接取 simulation.js。
 * 所有参数都是情景假设，宿舍人数、用水量、冷水温度、寒暑假在校率需要后勤数据校准。
 */
import { dailySeries } from './simulation.js';

export const cascadeAssumptions = Object.freeze({
  itKW: 400, loadFactor: 0.75, recovery: 0.9, auxFraction: 0.05,
  supplyC: 45, returnC: 25,
  dorm: { buildings: 18, gfa: 182603, m2PerPerson: 12, litresPerPersonDay: 40, avgRoadM: 225,
    source: 'OSM 轮廓面积 × 层数（多数为估算），A 点位 300 m 内宿舍主楼' },
  canteen: { count: 2, mealsPerDay: 3000, litresPerMeal: 5, avgRoadM: 61, vacationFloor: 0.3 },
  preheatTargetC: 35,
  coldWaterC: { winter: 8, shoulder: 15, summer: 22 },
  space: { area: 3000, uValueKW: 0.003, setpoint: 20, outdoorAvgC: { winter: 4, shoulder: 16, summer: 30 },
    occupiedHours: 14, standbyFactor: 0.25, roadM: 61 },
  greenhouse: { area: 72, roadM: 40 },
  pipeLossPerMeter: 0.0005, maximumPipeLoss: 0.5,
  storage: { volumeM3: 100, deltaK: 20 },
  vacationOccupancy: 0.15,
  months: [ // [天数, 季节, 假期占比]
    [31, 'winter', 0.55], [28, 'winter', 0.6], [31, 'shoulder', 0], [30, 'shoulder', 0], [31, 'shoulder', 0],
    [30, 'summer', 0], [31, 'summer', 0.8], [31, 'summer', 1], [30, 'summer', 0.1], [31, 'shoulder', 0.1],
    [30, 'shoulder', 0], [31, 'winter', 0],
  ],
});

const KWH_PER_M3K = 1.163;
const lossRate = (m, a = cascadeAssumptions) => Math.min(a.maximumPipeLoss, 1 - Math.exp(-a.pipeLossPerMeter * m));

/** 某季节、某在校率下各类用户的日需求（kWh/日）。 */
export function demands(season, occupancy = 1, a = cascadeAssumptions) {
  const cold = a.coldWaterC[season];
  const persons = a.dorm.gfa / a.dorm.m2PerPerson;
  const canteenOcc = Math.max(a.canteen.vacationFloor, occupancy);
  const dormM3 = persons * a.dorm.litresPerPersonDay * occupancy / 1000;
  const canteenM3 = a.canteen.count * a.canteen.mealsPerDay * a.canteen.litresPerMeal * canteenOcc / 1000;
  const dhw = (dormM3 + canteenM3) * KWH_PER_M3K * Math.max(0, a.preheatTargetC - cold);
  const dT = Math.max(0, a.space.setpoint - a.space.outdoorAvgC[season]);
  const heatingSeason = season !== 'summer';
  const space = heatingSeason ? a.space.area * a.space.uValueKW * dT
    * (a.space.occupiedHours + (24 - a.space.occupiedHours) * a.space.standbyFactor) * canteenOcc : 0;
  const gh = dailySeries({ weather: season, area: a.greenhouse.area, site: 'A', greenhouseEnabled: true, hotWaterEnabled: false })
    .reduce((s, h) => s + h.greenhouseDemand, 0);
  return { persons, dormM3, canteenM3, cold, dhw, space, greenhouse: gh };
}

/** 一天的梯级分配。返回各级的进出水温、需求、供给、管损、缺口，以及散排与利用率。 */
export function cascadeDay(season = 'winter', occupancy = 1, a = cascadeAssumptions) {
  const d = demands(season, occupancy, a);
  const itKWh = a.itKW * a.loadFactor * 24;
  const recovered = itKWh * a.recovery;
  const perK = recovered / (a.supplyC - a.returnC);          // 每降 1 K 释放的热量
  const lowDemand = d.space + d.greenhouse > 0;
  const dhwLowFloor = Math.min(a.returnC, d.cold + 3);
  const plan = [
    { id: 'dhwHigh', name: '热水预热·高温段', demand: d.dhw, road: a.dorm.avgRoadM, outC: lowDemand ? 33 : Math.max(a.returnC, d.cold + 3) },
    { id: 'space', name: '食堂公共区地暖', demand: d.space, road: a.space.roadM, outC: d.greenhouse > 0 ? 28 : a.returnC },
    { id: 'greenhouse', name: '教学温室', demand: d.greenhouse, road: a.greenhouse.roadM, outC: a.returnC },
    { id: 'dhwLow', name: '热水预热·低温段', demand: 0, road: a.dorm.avgRoadM, outC: dhwLowFloor },
  ];
  let temp = a.supplyC, remaining = recovered, dhwUsed = 0;
  const stages = [];
  for (const s of plan) {
    const lr = lossRate(s.road, a);
    const demand = s.id === 'dhwLow' ? Math.max(0, d.dhw - dhwUsed) : s.demand;
    const cap = Math.max(0, (temp - s.outC) * perK);
    const input = Math.min(cap, demand > 0 ? demand / (1 - lr) : 0, remaining);
    const used = input * (1 - lr);
    const inC = temp;
    remaining -= input; temp -= input / perK;
    if (s.id.startsWith('dhw')) dhwUsed += used;
    stages.push({ id: s.id, name: s.name, inC, outC: temp, demand, input, used, loss: input * lr, lossRate: lr });
  }
  const rejected = remaining;                                  // 干冷器把剩余热量排掉
  const returnC = Math.max(temp - rejected / perK, Math.min(temp, a.returnC));
  const used = stages.reduce((s, x) => s + x.used, 0);
  const loss = stages.reduce((s, x) => s + x.loss, 0);
  const totalDemand = d.dhw + d.space + d.greenhouse;
  return {
    season, occupancy, demands: d, itKWh, gridKWh: itKWh * (1 + a.auxFraction), recovered,
    stages, used, loss, rejected, returnC,
    deficit: Math.max(0, totalDemand - used),
    utilization: used / recovered * 100,
    storageKWh: a.storage.volumeM3 * KWH_PER_M3K * a.storage.deltaK,
  };
}

/** 典型工况：学期 / 假期 × 冬 / 春秋 / 夏。 */
export function cascadeScenarios(a = cascadeAssumptions) {
  const v = a.vacationOccupancy;
  return [
    { id: 'winterTerm', label: '冬季学期', ...cascadeDay('winter', 1, a) },
    { id: 'winterVacation', label: '寒假', ...cascadeDay('winter', v, a) },
    { id: 'shoulderTerm', label: '春秋学期', ...cascadeDay('shoulder', 1, a) },
    { id: 'summerTerm', label: '夏季学期', ...cascadeDay('summer', 1, a) },
    { id: 'summerVacation', label: '暑假', ...cascadeDay('summer', v, a) },
  ];
}

/** 全年：12 个月 × 天数，按假期占比混合学期日与假期日。 */
export function cascadeAnnual(a = cascadeAssumptions) {
  const keys = ['recovered', 'used', 'loss', 'rejected', 'deficit', 'gridKWh'];
  const total = Object.fromEntries(keys.map(k => [k, 0]));
  const byStage = {};
  for (const [days, season, vac] of a.months) {
    const term = cascadeDay(season, 1, a), hol = cascadeDay(season, a.vacationOccupancy, a);
    for (const k of keys) total[k] += days * ((1 - vac) * term[k] + vac * hol[k]);
    term.stages.forEach((s, i) => { byStage[s.id] = (byStage[s.id] || 0) + days * ((1 - vac) * s.used + vac * hol.stages[i].used); });
  }
  return { ...total, byStage, utilization: total.used / total.recovered * 100 };
}

// ======================================================================
// 全校规模（三座能源站 + 环网）：用户来自 Blender 总装导出的 site-layout.json
// 按全校汇总做梯级测算（环网可在站间调配热量）；各站算力按周边用热分摊。
// ======================================================================
export const campusAssumptions = Object.freeze({
  loadFactor: 0.75, recovery: 0.9, auxFraction: 0.05, supplyC: 45, returnC: 25,
  dorm: { m2PerPerson: 12, litresPerPersonDay: 40 },
  canteen: { mealsPerDay: 3000, litresPerMeal: 5, publicArea: 1500, vacationFloor: 0.3 },
  sports: { poolArea: 1250, poolKWhPerM2Day: { winter: 1.4, shoulder: 1.0, summer: 0.6 },
    showersPerDay: 1500, litresPerShower: 30, vacationFactor: 0.5 },
  teaching: { wPerM2K: 1.2, setpoint: 18, occupiedHours: 10, vacationFactor: 0.3 },
  greenhouseArea: 72, preheatTargetC: 35,
  coldWaterC: { winter: 8, shoulder: 15, summer: 22 },
  outdoorAvgC: { winter: 4, shoulder: 16, summer: 30 },
  space: { uValueKW: 0.003, setpoint: 20, occupiedHours: 14, standbyFactor: 0.25 },
  roadM: { dhw: 260, space: 320, low: 40 },
  pipeLossPerMeter: 0.0005, maximumPipeLoss: 0.5,
  vacationOccupancy: 0.15,
  sizing: { summerShare: 0.8, step: 50, minStationKW: 150 },
  storagePerStationM3: 100,
  months: cascadeAssumptions.months,
});

/** 各类用户在某季节、某在校率下的日需求（kWh/日），按温度级汇总。 */
export function campusDemands(users, season = 'winter', occupancy = 1, a = campusAssumptions) {
  const cold = a.coldWaterC[season], dT = Math.max(0, a.preheatTargetC - cold);
  const out = a.outdoorAvgC[season], heating = season !== 'summer';
  const k = (n) => users.filter(u => u.kind === n);
  const gfa = (n) => k(n).reduce((s, u) => s + (u.gfa || 0), 0);
  const canteenOcc = Math.max(a.canteen.vacationFloor, occupancy);
  const persons = gfa('dorm') / a.dorm.m2PerPerson;
  const dormM3 = persons * a.dorm.litresPerPersonDay * occupancy / 1000;
  const canteenM3 = k('canteen').length * a.canteen.mealsPerDay * a.canteen.litresPerMeal * canteenOcc / 1000;
  const sportsOcc = occupancy < 1 ? a.sports.vacationFactor : 1;
  const showerM3 = k('sports').length * a.sports.showersPerDay * a.sports.litresPerShower * sportsOcc / 1000;
  const dhw = (dormM3 + canteenM3 + showerM3) * KWH_PER_M3K * dT;
  const canteenSpace = heating ? k('canteen').length * a.canteen.publicArea * a.space.uValueKW * Math.max(0, a.space.setpoint - out)
    * (a.space.occupiedHours + (24 - a.space.occupiedHours) * a.space.standbyFactor) * canteenOcc : 0;
  const teach = heating ? gfa('teaching') * a.teaching.wPerM2K / 1000 * Math.max(0, a.teaching.setpoint - out) * a.teaching.occupiedHours
    * (occupancy < 1 ? a.teaching.vacationFactor : 1) : 0;
  const pool = k('sports').length * a.sports.poolArea * a.sports.poolKWhPerM2Day[season] * sportsOcc;
  const gh = dailySeries({ weather: season, area: a.greenhouseArea, site: 'A', greenhouseEnabled: true, hotWaterEnabled: false })
    .reduce((s, h) => s + h.greenhouseDemand, 0);
  return { cold, persons, dhw, space: canteenSpace + teach + pool, low: gh,
    parts: { dorm: dormM3 * KWH_PER_M3K * dT, canteen: canteenM3 * KWH_PER_M3K * dT, shower: showerM3 * KWH_PER_M3K * dT,
      canteenSpace, teaching: teach, pool, greenhouse: gh } };
}

/** 一天的全校梯级分配（与 cascadeDay 同一套温度级规则）。 */
export function campusDay(users, itKW, season = 'winter', occupancy = 1, a = campusAssumptions) {
  const d = campusDemands(users, season, occupancy, a);
  const lossRate = (m) => Math.min(a.maximumPipeLoss, 1 - Math.exp(-a.pipeLossPerMeter * m));
  const itKWh = itKW * a.loadFactor * 24, recovered = itKWh * a.recovery;
  const perK = recovered / (a.supplyC - a.returnC);
  const lowDemand = d.space + d.low > 0;
  const plan = [
    { id: 'dhwHigh', name: '热水预热·高温段', demand: d.dhw, road: a.roadM.dhw, outC: lowDemand ? 33 : Math.max(a.returnC, d.cold + 3) },
    { id: 'space', name: '采暖 · 泳池 · 公共区', demand: d.space, road: a.roadM.space, outC: d.low > 0 ? 28 : a.returnC },
    { id: 'greenhouse', name: '教学温室', demand: d.low, road: a.roadM.low, outC: a.returnC },
    { id: 'dhwLow', name: '热水预热·低温段', demand: 0, road: a.roadM.dhw, outC: Math.min(a.returnC, d.cold + 3) },
  ];
  let temp = a.supplyC, remaining = recovered, dhwUsed = 0;
  const stages = [];
  for (const s of plan) {
    const lr = lossRate(s.road);
    const demand = s.id === 'dhwLow' ? Math.max(0, d.dhw - dhwUsed) : s.demand;
    const cap = Math.max(0, (temp - s.outC) * perK);
    const input = Math.min(cap, demand > 0 ? demand / (1 - lr) : 0, remaining);
    const used = input * (1 - lr), inC = temp;
    remaining -= input; temp -= input / perK;
    if (s.id.startsWith('dhw')) dhwUsed += used;
    stages.push({ id: s.id, name: s.name, inC, outC: temp, demand, input, used, loss: input * lr, lossRate: lr });
  }
  const used = stages.reduce((s, x) => s + x.used, 0), loss = stages.reduce((s, x) => s + x.loss, 0);
  const totalDemand = d.dhw + d.space + d.low;
  return { season, occupancy, itKW, demands: d, itKWh, gridKWh: itKWh * (1 + a.auxFraction), recovered, stages, used, loss,
    rejected: remaining, returnC: Math.max(temp - remaining / perK, Math.min(temp, a.returnC)),
    deficit: Math.max(0, totalDemand - used), utilization: used / recovered * 100 };
}

/** 全校方案：按夏季学期基础用热定总算力，再按各站周边用热分摊；给出典型工况与全年。 */
export function campusPlan(users, stations = ['A', 'B', 'C'], a = campusAssumptions) {
  const perKW = 24 * a.loadFactor * a.recovery;                    // 1 kW IT 一天回收的热（kWh）
  const base = campusDemands(users, 'summer', 1, a);
  const raw = (base.dhw + base.space + base.low) * a.sizing.summerShare / perKW;
  const itKW = Math.max(a.sizing.minStationKW * stations.length, Math.floor(raw / a.sizing.step) * a.sizing.step);
  // 各站分摊：算力 24 h 恒定发热，按各站用户“全年都有”的基础用热（夏季学期）分摊；冬季采暖靠环网调配，每站不少于 minStationKW
  const share = stations.map(s => { const d = campusDemands(users.filter(u => u.station === s), 'summer', 1, a); return d.dhw + d.space + d.low; });
  const tot = share.reduce((x, y) => x + y, 0) || 1;
  let alloc = share.map(v => Math.max(a.sizing.minStationKW, Math.round(itKW * v / tot / a.sizing.step) * a.sizing.step));
  const diff = itKW - alloc.reduce((x, y) => x + y, 0);
  alloc[alloc.indexOf(Math.max(...alloc))] += diff;                 // 余数给最大的站，保证合计不变
  const v = a.vacationOccupancy;
  const scenarios = [
    { id: 'winterTerm', label: '冬季学期', ...campusDay(users, itKW, 'winter', 1, a) },
    { id: 'winterVacation', label: '寒假', ...campusDay(users, itKW, 'winter', v, a) },
    { id: 'shoulderTerm', label: '春秋学期', ...campusDay(users, itKW, 'shoulder', 1, a) },
    { id: 'summerTerm', label: '夏季学期', ...campusDay(users, itKW, 'summer', 1, a) },
    { id: 'summerVacation', label: '暑假', ...campusDay(users, itKW, 'summer', v, a) },
  ];
  const keys = ['recovered', 'used', 'loss', 'rejected', 'deficit', 'gridKWh'];
  const annual = Object.fromEntries(keys.map(k => [k, 0])), byStage = {};
  for (const [days, season, vac] of a.months) {
    const t = campusDay(users, itKW, season, 1, a), h = campusDay(users, itKW, season, v, a);
    for (const k of keys) annual[k] += days * ((1 - vac) * t[k] + vac * h[k]);
    t.stages.forEach((s, i) => { byStage[s.id] = (byStage[s.id] || 0) + days * ((1 - vac) * s.used + vac * h.stages[i].used); });
  }
  return { itKW, stations: stations.map((id, i) => ({ id, itKW: alloc[i], buildings: users.filter(u => u.station === id).length })),
    persons: base.persons, scenarios, annual: { ...annual, byStage, utilization: annual.used / annual.recovered * 100 } };
}

// ---------------- 全系统：新建算力 + 既有算力接入 + 跨季节储热（情景，待校准） ----------------
export const systemAssumptions = Object.freeze({
  existingKW: 300,                 // 工博D + 工博E：济事楼、智信馆机房 / GPU 实验室，假设各 150 kW 电功率（候选，待核实）
  existingRecovery: 0.8,           // 风冷 / 冷冻水回水能收回的比例
  hpCOP: 4.0,                      // 热泵把约 25℃ 的机房余热提到 45℃：送出热 = 回收热 × COP / (COP − 1)
  hygonKW: 500,                    // 海光千卡工科智算集群（位置未公开，只作情景，不在图上）
  btes: { boreholeDepthM: 100, wPerM: 40, chargeEff: 0.9, recoveryEff: 0.55 },   // 运动场下钻孔群：每米 40 W 充热，跨季回收 55%
});

export function campusSystem(users, holes = 230, sys = systemAssumptions, a = campusAssumptions) {
  const plan = campusPlan(users, ['A', 'B', 'C'], a);
  const v = a.vacationOccupancy;
  const exDaily = (kw) => kw * 24 * sys.existingRecovery * sys.hpCOP / (sys.hpCOP - 1);
  const run = (existingKW) => {
    let used = 0, recovered = 0, rejected = 0, demand = 0, exUsed = 0, hpGrid = 0;
    const periods = [];
    for (const [days, season, vac] of a.months) {
      for (const [w, occ] of [[1 - vac, 1], [vac, v]]) {
        const d = campusDay(users, plan.itKW, season, occ, a), n = days * w;
        const ex = Math.min(exDaily(existingKW), d.deficit);
        used += n * d.used; recovered += n * d.recovered; rejected += n * d.rejected; demand += n * (d.used + d.deficit);
        exUsed += n * ex; hpGrid += n * ex / sys.hpCOP;
        periods.push({ season, n, rejected: d.rejected, deficit: d.deficit - ex });
      }
    }
    const chargeKW = holes * sys.btes.boreholeDepthM * sys.btes.wPerM / 1000;
    const offWinter = periods.filter(p => p.season !== 'winter');
    const charge = offWinter.reduce((s, p) => s + p.n * Math.min(p.rejected, chargeKW * 24), 0) * sys.btes.chargeEff;
    const winterDeficit = periods.filter(p => p.season === 'winter').reduce((s, p) => s + p.n * p.deficit, 0);
    const btesOut = Math.min(charge * sys.btes.recoveryEff, winterDeficit);
    const M = (x) => Math.round(x / 1000);
    return {
      demandMWh: M(demand), newUsedMWh: M(used), existingUsedMWh: M(exUsed), btesChargeMWh: M(charge), btesOutMWh: M(btesOut),
      rejectedMWh: M(rejected - charge / sys.btes.chargeEff), hpGridMWh: M(hpGrid), chargeKW: Math.round(chargeKW),
      coverage: { newOnly: used / demand * 100, withExisting: (used + exUsed) / demand * 100, withBtes: (used + exUsed + btesOut) / demand * 100 },
      utilization: { newOnly: used / recovered * 100, withBtes: (used + btesOut) / recovered * 100 },
    };
  };
  return { itKW: plan.itKW, existingKW: sys.existingKW, hygonKW: sys.hygonKW, holes, assumptions: sys,
    base: run(sys.existingKW), hygon: run(sys.existingKW + sys.hygonKW) };
}

// ---------------- 收益对照：同样的算力、同样的用热，一年少用多少电（只算运行电费，情景假设） ----------------
// 传统做法 = 风冷机房（PUE）+ 楼里另外用热泵供同样的热（COP）；工博热芯 = 液冷舱（IT × (1 + 辅助耗电)）+ 余热直接供热。
// 两边算力相同、送进楼的热相同；缺口部分两边都由学校既有热源补，不计入。参数沿用 src/comparison.js 的默认值。
import { comparisonDefaults } from './comparison.js';
export const benefitAssumptions = Object.freeze({
  baselinePue: comparisonDefaults.baselinePue, heatCop: comparisonDefaults.heatCop, price: comparisonDefaults.price,
});
export function campusBenefits(users, holes = 200, b = benefitAssumptions, a = campusAssumptions) {
  const plan = campusPlan(users, ['A', 'B', 'C'], a);
  const sys = campusSystem(users, holes, systemAssumptions, a).base;
  const itMWh = plan.annual.recovered / a.recovery / 1000;
  const moduleMWh = itMWh * (1 + a.auxFraction);                 // 液冷舱：IT + 循环泵、干冷器
  const legacyComputeMWh = itMWh * b.baselinePue;                 // 传统机房：IT + 空调冷却
  const heatMWh = plan.annual.used / 1000;                        // 新建三站一年送进楼里的热
  const legacyHeatMWh = heatMWh / b.heatCop;                      // 传统做法供同样的热要用的电
  const newSaveMWh = legacyComputeMWh + legacyHeatMWh - moduleMWh;
  const existingSaveMWh = sys.existingUsedMWh / b.heatCop - sys.hpGridMWh;   // 既有算力：热泵提温也要电，只算差额
  const btesSaveMWh = sys.btesOutMWh / b.heatCop;                 // 储热：冬天放出的热（未计循环泵电耗）
  const wan = (mwh) => mwh * 1000 * b.price / 1e4;
  return {
    assumptions: { ...b, auxFraction: a.auxFraction },
    itMWh, moduleMWh, auxMWh: moduleMWh - itMWh, legacyComputeMWh, legacyCoolingMWh: legacyComputeMWh - itMWh, heatMWh, legacyHeatMWh,
    legacyTotalMWh: legacyComputeMWh + legacyHeatMWh, moduleTotalMWh: moduleMWh,
    coolingSaveMWh: legacyComputeMWh - moduleMWh, newSaveMWh, newSavePct: newSaveMWh / (legacyComputeMWh + legacyHeatMWh) * 100, newSaveWan: wan(newSaveMWh),
    existingSaveMWh, btesSaveMWh, totalSaveMWh: newSaveMWh + existingSaveMWh + btesSaveMWh, totalSaveWan: wan(newSaveMWh + existingSaveMWh + btesSaveMWh),
  };
}
