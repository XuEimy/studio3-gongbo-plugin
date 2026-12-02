import test from 'node:test';
import assert from 'node:assert/strict';
import { simulate, dailySeries, annualEstimate, sites, weatherPresets, tariffAtHour, distanceMeters } from '../src/simulation.js';

const close = (actual, expected, epsilon = 1e-8) => assert.ok(Math.abs(actual - expected) < epsilon, `${actual} ≠ ${expected}`);

test('all weather, site and hour combinations conserve recovered heat and grid energy', () => {
  for (const weather of Object.keys(weatherPresets)) {
    for (const site of sites) {
      for (const power of [0, 4, 12, 20]) {
        for (const point of dailySeries({ weather, site, power })) {
          close(point.grid, point.it + point.aux);
          close(point.heatRecovered, point.pipeLoss + point.delivered + point.rejected);
          close(point.delivered, point.greenhouseUsed + point.hotWaterUsed);
          close(point.deficit, point.greenhouseDeficit + point.hotWaterDeficit);
          assert.ok(point.greenhouseUsed <= point.greenhouseDemand + 1e-9);
          assert.ok(point.hotWaterUsed <= point.hotWaterDemand + 1e-9);
          assert.ok(point.delivered <= point.heatRecovered + 1e-9);
          assert.ok(point.grid >= 0 && point.deficit >= 0 && point.rejected >= 0);
          assert.ok(point.loadFactor >= 0 && point.loadFactor <= 1);
          assert.ok(point.utilization >= 0 && point.utilization <= 100);
        }
      }
    }
  }
});

test('summer shuts greenhouse heating off and excess remains visible', () => {
  const point = simulate({ hour: 14, weather: 'summer', power: 20 });
  close(point.greenhouseDemand, 0);
  close(point.greenhouseUsed, 0);
  assert.ok(point.hotWaterUsed > 0);
  assert.ok(point.rejected > 0);
});

test('larger winter greenhouse raises demand; undersizing produces deficit', () => {
  const small = simulate({ hour: 2, area: 36, power: 4 });
  const large = simulate({ hour: 2, area: 144, power: 4 });
  assert.ok(large.greenhouseDemand > small.greenhouseDemand);
  assert.ok(large.deficit > small.deficit);
  close(large.heatRecovered, small.heatRecovered);
});

test('longer preheat connections lose more heat with identical summer demand and capacity', () => {
  const nearby = simulate({ hour: 20, weather: 'summer', power: 4, site: 'A' });
  const far = simulate({ hour: 20, weather: 'summer', power: 4, site: 'B' });
  assert.ok(far.pipeLoss > nearby.pipeLoss);
  assert.ok(far.delivered < nearby.delivered);
});

test('long connections remain distinguishable and attenuation stays bounded', () => {
  const p500 = simulate({ weather: 'summer', power: 4, site: { hotWaterDistance: 500 } });
  const p540 = simulate({ weather: 'summer', power: 4, site: { hotWaterDistance: 540 } });
  const distant = simulate({ weather: 'summer', power: 4, site: { hotWaterDistance: 10000 } });
  assert.ok(p540.hotWaterLossRate > p500.hotWaterLossRate);
  close(p500.hotWaterLossRate, 1 - Math.exp(-0.0005 * 500));
  close(distant.hotWaterLossRate, 0.5);
  close(distant.heatRecovered, distant.pipeLoss + distant.delivered + distant.rejected);
});

test('site distances derive from actual suggestion anchors and dining-building coordinates', () => {
  for (const site of sites) {
    close(site.distance, distanceMeters(site.coordinates, site.hotWaterCoordinates));
    close(site.hotWaterDistance, site.distance);
    close(site.greenhouseDistance, distanceMeters(site.coordinates, site.greenhouseCoordinates));
    assert.ok(!Object.hasOwn(site, 'score'));
    assert.ok(site.hotWaterName.includes('食堂'));
  }
  assert.ok(sites[0].distance < 60);
  assert.ok(sites[1].distance > 400);
  assert.ok(sites[2].distance > 400);
});

test('hours wrap and tariff boundaries use valley, flat and peak scenarios', () => {
  close(simulate({ hour: -1 }).temp, simulate({ hour: 23 }).temp);
  close(simulate({ hour: 24 }).it, simulate({ hour: 0 }).it);
  assert.equal(tariffAtHour(5.99).price, 0.43);
  assert.equal(tariffAtHour(6).price, 0.73);
  assert.equal(tariffAtHour(8).price, 0.84);
  assert.equal(tariffAtHour(11).price, 0.73);
  assert.equal(tariffAtHour(22).price, 0.43);
});

test('zero power and zero greenhouse preserve heat demand and valid economics', () => {
  const point = simulate({ power: 0, area: 0 });
  close(point.grid, 0);
  close(point.heatRecovered, 0);
  close(point.cost, 0);
  close(point.greenhouseDemand, 0);
  assert.ok(point.hotWaterDemand > 0);
  close(point.deficit, point.hotWaterDemand);
});

test('annual integration conserves energy, scales with power and uses only utilized heat for value', () => {
  const base = annualEstimate({ power: 12 });
  const large = annualEstimate({ power: 20 });
  const zero = annualEstimate({ power: 0 });
  assert.equal(base.hours, 8760);
  assert.equal(base.months.reduce((days, month) => days + month.days, 0), 365);
  close(base.heatRecovered, base.delivered + base.pipeLoss + base.rejected, 1e-6);
  close(base.electricity, base.months.reduce((sum, month) => sum + month.grid, 0));
  assert.ok(large.electricity > base.electricity);
  assert.ok(base.heatUsed <= base.heatRecovered);
  close(base.avoidedHeatPumpValue, base.heatUsed * 0.73 / 3);
  close(zero.cost, 0);
  close(zero.heatUsed, 0);
  assert.ok(zero.deficit > 0);
});
