import test from 'node:test';
import assert from 'node:assert/strict';
import { cascadeDay, cascadeScenarios, cascadeAnnual, demands, cascadeAssumptions as A } from '../src/cascade.js';

const close = (a, b, eps = 1e-6) => assert.ok(Math.abs(a - b) <= eps * Math.max(1, Math.abs(b)), `${a} ≉ ${b}`);

test('每个工况能量守恒：回收 = 利用 + 管损 + 散排', () => {
  for (const s of cascadeScenarios()) close(s.recovered, s.used + s.loss + s.rejected);
});

test('水温沿梯级单调下降，且不低于冷水温度', () => {
  for (const s of cascadeScenarios()) {
    let t = A.supplyC;
    for (const st of s.stages) {
      assert.ok(st.inC <= t + 1e-9 && st.outC <= st.inC + 1e-9, `${s.id} ${st.id}`);
      t = st.outC;
    }
    assert.ok(t >= s.demands.cold, `${s.id} 回水 ${t} 低于冷水 ${s.demands.cold}`);
  }
});

test('各级供给不超过需求', () => {
  for (const s of cascadeScenarios()) for (const st of s.stages) assert.ok(st.used <= st.demand + 1e-9, `${s.id} ${st.id}`);
});

test('冬季学期热水需求远大于回收热，散排接近 0，存在缺口', () => {
  const w = cascadeDay('winter', 1);
  assert.ok(w.demands.dhw > w.recovered * 2);
  assert.ok(w.rejected < w.recovered * 0.01);
  assert.ok(w.deficit > 0);
});

test('暑假在校人数少，散排明显多于夏季学期', () => {
  const term = cascadeDay('summer', 1), hol = cascadeDay('summer', A.vacationOccupancy);
  assert.ok(hol.rejected > term.rejected + 1000);
  assert.equal(hol.demands.space, 0);
});

test('冬季高温段受限于 33℃ 出口，低温用户能拿到热', () => {
  const w = cascadeDay('winter', 1);
  const high = w.stages.find(s => s.id === 'dhwHigh');
  close(high.outC, 33, 1e-9);
  assert.ok(w.stages.find(s => s.id === 'space').used > 0);
});

test('需求按在校率缩放', () => {
  const full = demands('shoulder', 1), half = demands('shoulder', 0.5);
  close(half.dormM3, full.dormM3 / 2);
});

test('全年：守恒且利用率在 0~100%', () => {
  const y = cascadeAnnual();
  close(y.recovered, y.used + y.loss + y.rejected, 1e-6);
  assert.ok(y.utilization > 0 && y.utilization < 100);
});
