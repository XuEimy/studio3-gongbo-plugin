import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { campusPlan, campusDay, campusDemands, campusAssumptions as A } from '../src/cascade.js';

const users = JSON.parse(readFileSync(new URL('../public/assets/principle/site-layout.json', import.meta.url), 'utf8')).users;
const close = (a, b, eps = 1e-6) => assert.ok(Math.abs(a - b) <= eps * Math.max(1, Math.abs(b)), `${a} ≉ ${b}`);

test('全校用户包含宿舍、食堂、体育中心与教学楼', () => {
  for (const k of ['dorm', 'canteen', 'sports', 'teaching']) assert.ok(users.some(u => u.kind === k), k);
});

test('每个工况能量守恒，供给不超过需求，水温单调下降', () => {
  const p = campusPlan(users);
  for (const s of p.scenarios) {
    close(s.recovered, s.used + s.loss + s.rejected);
    let t = A.supplyC;
    for (const st of s.stages) {
      assert.ok(st.used <= st.demand + 1e-9, `${s.id} ${st.id}`);
      assert.ok(st.outC <= st.inC + 1e-9 && st.inC <= t + 1e-9);
      t = st.outC;
    }
  }
});

test('总算力按夏季学期基础用热的 80% 定规模，各站分摊之和等于总量', () => {
  const p = campusPlan(users);
  const summer = campusDemands(users, 'summer', 1);
  const perKW = 24 * A.loadFactor * A.recovery;
  assert.ok(p.itKW <= (summer.dhw + summer.space + summer.low) * A.sizing.summerShare / perKW + 1e-9);
  assert.equal(p.stations.reduce((s, x) => s + x.itKW, 0), p.itKW);
  for (const s of p.stations) assert.ok(s.itKW >= A.sizing.minStationKW);
});

test('暑假散排多于夏季学期；冬季采暖与泳池进入中温级', () => {
  const p = campusPlan(users);
  const it = p.itKW;
  assert.ok(campusDay(users, it, 'summer', A.vacationOccupancy).rejected > campusDay(users, it, 'summer', 1).rejected);
  const w = campusDemands(users, 'winter', 1);
  assert.ok(w.parts.teaching > 0 && w.parts.pool > 0);
  assert.equal(campusDemands(users, 'summer', 1).parts.teaching, 0);
});

test('全年守恒、利用率在 0~100%', () => {
  const y = campusPlan(users).annual;
  close(y.recovered, y.used + y.loss + y.rejected, 1e-6);
  assert.ok(y.utilization > 0 && y.utilization < 100);
});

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

import { campusBenefits } from '../src/cascade.js';
test('收益对照：两边算力与用热相同，节电 = 传统合计 − 工博合计，且为正', () => {
  const lay = JSON.parse(readFileSync(new URL('../public/assets/principle/site-layout.json', import.meta.url)));
  const b = campusBenefits(lay.users, 200);
  close(b.legacyTotalMWh - b.moduleTotalMWh, b.newSaveMWh, 1e-6);
  assert.ok(b.coolingSaveMWh > 0 && b.legacyHeatMWh > 0 && b.newSaveMWh > b.coolingSaveMWh);
  assert.ok(b.totalSaveMWh >= b.newSaveMWh - 1e-9 && b.newSavePct > 0 && b.newSavePct < 100);
});
