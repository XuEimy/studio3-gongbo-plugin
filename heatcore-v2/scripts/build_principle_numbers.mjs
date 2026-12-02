// 用 src/cascade.js 生成首页与原理区块的数字：public/assets/principle/cascade.json
// 主数字为全校规模（三座能源站 + 环网，用户来自 site-layout.json）；字段名与单站版一致，页面无需改代码。
// 运行：node scripts/build_principle_numbers.mjs
import { writeFileSync, readFileSync, mkdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { campusPlan, campusSystem, campusBenefits, campusAssumptions as A } from '../src/cascade.js';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const out = resolve(root, 'public/assets/principle/cascade.json');
const layout = JSON.parse(readFileSync(resolve(root, 'public/assets/principle/site-layout.json'), 'utf8'));
const users = layout.users;
const r = (v, d = 0) => Number(Number(v).toFixed(d));
const p = campusPlan(users);
const count = (k) => users.filter(u => u.kind === k).length;
const gfa = (k) => users.filter(u => u.kind === k).reduce((s, u) => s + (u.gfa || 0), 0);
const storageKWh = A.storagePerStationM3 * 1.163 * (A.supplyC - A.returnC) * p.stations.length;

const scenarios = p.scenarios.map(s => ({
  id: s.id, label: s.label, recovered: r(s.recovered), used: r(s.used), loss: r(s.loss), rejected: r(s.rejected),
  deficit: r(s.deficit), utilization: r(s.utilization, 1), returnC: r(s.returnC, 1),
  demand: { dhw: r(s.demands.dhw), space: r(s.demands.space), greenhouse: r(s.demands.low) },
  stages: s.stages.map(x => ({ id: x.id, name: x.name, inC: r(x.inC, 1), outC: r(x.outC, 1), used: r(x.used), demand: r(x.demand) })),
}));
const y = p.annual;
const annual = { recoveredMWh: r(y.recovered / 1000), usedMWh: r(y.used / 1000), lossMWh: r(y.loss / 1000),
  rejectedMWh: r(y.rejected / 1000), deficitMWh: r(y.deficit / 1000), utilization: r(y.utilization, 1),
  byStageMWh: Object.fromEntries(Object.entries(y.byStage).map(([k, v]) => [k, r(v / 1000)])) };
const data = {
  generatedBy: 'scripts/build_principle_numbers.mjs · src/cascade.js（campusPlan）',
  scope: '全校：三座能源站 + 环网；用户来自 Blender 总装导出的 site-layout.json',
  assumptions: {
    itKW: p.itKW, loadFactor: A.loadFactor, recovery: A.recovery, supplyC: A.supplyC, returnC: A.returnC,
    dorms: count('dorm'), canteens: count('canteen'), sports: count('sports'), teaching: count('teaching'), buildings: users.length,
    persons: r(p.persons), litresPerPersonDay: A.dorm.litresPerPersonDay, mealsPerDay: A.canteen.mealsPerDay,
    teachingGFA: r(gfa('teaching')), spaceArea: r(gfa('teaching') + count('canteen') * A.canteen.publicArea),
    poolArea: A.sports.poolArea, greenhouseArea: A.greenhouseArea, coldWaterC: A.coldWaterC, vacationOccupancy: A.vacationOccupancy,
    storageM3: A.storagePerStationM3 * p.stations.length, storageKWh: r(storageKWh), dormRoadM: A.roadM.dhw,
    mainLengthM: layout.stats.mainLength,
  },
  recoveredKW: r(p.itKW * A.loadFactor * A.recovery),
  scenarios, annual,
  system: (() => { const q = campusSystem(users, layout.infra?.btes?.holes || 200); const f = (o) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, typeof v === 'number' ? Math.round(v * 10) / 10 : v])); return { ...q, base: { ...q.base, coverage: f(q.base.coverage), utilization: f(q.base.utilization) }, hygon: { ...q.hygon, coverage: f(q.hygon.coverage), utilization: f(q.hygon.utilization) }, pumps: layout.infra?.pumps?.length || 0 }; })(),
  benefits: Object.fromEntries(Object.entries(campusBenefits(users, layout.infra?.btes?.holes || 200)).map(([k, v]) => [k, typeof v === 'number' ? Math.round(v * 10) / 10 : v])),
  campus: { itKW: p.itKW, itMW: r(p.itKW / 1000, 2), buildings: users.length, stations: p.stations, annual },
};
mkdirSync(dirname(out), { recursive: true });
writeFileSync(out, JSON.stringify(data, null, 1));
console.log('wrote', out, '· IT', p.itKW, 'kW ·', users.length, '栋 · 全年利用率', annual.utilization, '% · 覆盖', JSON.stringify(data.system.base.coverage), '海光情景', JSON.stringify(data.system.hygon.coverage));
