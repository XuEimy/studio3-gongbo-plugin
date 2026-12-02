import test from 'node:test';
import assert from 'node:assert/strict';
import { gpuCatalog } from '../src/gpu-catalog.js';
import { hardwareConfiguration, simulate, dailySeries, annualSamples, annualEstimate, weatherPresets, sites } from '../src/simulation.js';

const close = (actual, expected, epsilon = 1e-8) => assert.ok(Math.abs(actual - expected) < epsilon, `${actual} ≠ ${expected}`);

test('GPU configuration uses per-module card count, exact PCIe facts, and separate host estimate', () => {
  const config = hardwareConfiguration({ gpuType: 'l40s', gpuCount: 8, moduleCount: 4 });
  assert.equal(config.totalGpuCount, 32);
  close(config.maxGpuKW, 11.2);
  close(config.maxHostKW, 2);
  close(config.maxItKW, 13.2);
  close(config.perModuleMaxItKW, 3.3);
  close(config.peakFp32Tflops, 32 * 91.6);
  close(config.peakBf16Tflops, 32 * 362.05);
  assert.equal(config.memoryGB, 32 * 48);
});

test('changing GPU model changes power and comparable peak compute independently', () => {
  const common = { gpuCount: 4, moduleCount: 1, hour: 14, load: 0.75 };
  const a100 = simulate({ ...common, gpuType: 'a100-80-pcie' });
  const l40s = simulate({ ...common, gpuType: 'l40s' });
  const h100 = simulate({ ...common, gpuType: 'h100-pcie' });
  assert.ok(l40s.gpuPower > a100.gpuPower);
  assert.ok(l40s.computeTflops > h100.computeTflops);
  assert.ok(h100.computeBf16Tflops > l40s.computeBf16Tflops);
  close(h100.hardware.gpu.tdpW, 350);
  assert.equal(h100.hardware.gpu.memoryGB, 80);
  close(h100.computeTflops, 4 * 51.2 * h100.loadFactor);
  close(a100.referenceComputeTflops, a100.computeTflops);
});

test('module count scales installed compute, power, host, auxiliary, and generated heat', () => {
  const one = simulate({ gpuType: 'l40s', gpuCount: 8, moduleCount: 1 });
  const four = simulate({ gpuType: 'l40s', gpuCount: 8, moduleCount: 4 });
  for (const key of ['gpuPower', 'hostPower', 'it', 'aux', 'grid', 'heatRecovered', 'computeTflops', 'computeBf16Tflops']) {
    close(four[key], one[key] * 4);
  }
  const moreCards = hardwareConfiguration({ gpuType: 'l40s', gpuCount: 16, moduleCount: 1 });
  close(moreCards.peakFp32Tflops, one.hardware.peakFp32Tflops * 2);
  close(moreCards.maxGpuKW, one.hardware.maxGpuKW * 2);
});

test('powered idle hardware still draws electricity and produces heat while compute is zero', () => {
  const point = simulate({ gpuType: 'l40s', gpuCount: 8, moduleCount: 4, load: 0 });
  close(point.computeTflops, 0);
  close(point.computeBf16Tflops, 0);
  close(point.gpuPower, point.hardware.maxGpuKW * 0.2);
  close(point.hostPower, point.hardware.maxHostKW * 0.7);
  assert.ok(point.grid > 0 && point.heatRecovered > 0);
  const off = simulate({ gpuType: 'l40s', gpuCount: 0, moduleCount: 4 });
  close(off.grid, 0);
  close(off.heatRecovered, 0);
});

test('three heat sinks and zero-power configurations conserve recovered heat every hour', () => {
  for (const gpu of gpuCatalog) {
    for (const moduleCount of [0, 1, 4]) {
      for (const weather of Object.keys(weatherPresets)) {
        for (const site of sites) {
          for (const point of dailySeries({ gpuType: gpu.id, gpuCount: 8, moduleCount, weather, site, spaceEnabled: true, spaceArea: 200 })) {
            close(point.grid, point.it + point.aux);
            close(point.it, point.gpuPower + point.hostPower);
            close(point.heatRecovered, point.delivered + point.pipeLoss + point.rejected);
            close(point.delivered, point.greenhouseUsed + point.hotWaterUsed + point.spaceUsed);
            close(point.totalDemand, point.greenhouseDemand + point.hotWaterDemand + point.spaceDemand);
            close(point.deficit, point.greenhouseDeficit + point.hotWaterDeficit + point.spaceDeficit);
            assert.ok(point.spaceUsed >= 0 && point.spaceUsed <= point.spaceDemand + 1e-9);
            assert.ok(point.delivered <= point.heatRecovered + 1e-9);
          }
        }
      }
    }
  }
});

test('disabled heat sinks receive no heat and space heating is seasonal with night setback', () => {
  const common = { gpuType: 'l40s', gpuCount: 8, moduleCount: 4, spaceEnabled: true, spaceArea: 200, greenhouseEnabled: false, hotWaterEnabled: false };
  const winter = simulate({ ...common, weather: 'winter', hour: 12 });
  const summer = simulate({ ...common, weather: 'summer', hour: 12 });
  const night = simulate({ ...common, weather: { id: 'winter', minTemp: 5, maxTemp: 5, heating: true }, hour: 2 });
  const day = simulate({ ...common, weather: { id: 'winter', minTemp: 5, maxTemp: 5, heating: true }, hour: 12 });
  close(winter.greenhouseDemand, 0);
  close(winter.hotWaterDemand, 0);
  assert.ok(winter.spaceDemand > 0 && winter.spaceUsed > 0);
  close(summer.spaceDemand, 0);
  close(summer.spaceUsed, 0);
  close(night.spaceDemand, day.spaceDemand * 0.25);
  const noSinks = simulate({ ...common, spaceEnabled: false });
  close(noSinks.totalDemand, 0);
  close(noSinks.rejected, noSinks.heatRecovered);
  close(noSinks.pipeLoss, 0);
});

test('annual samples are 288 weighted representative hours with 8760 hour coverage', () => {
  const params = { gpuType: 'l40s', gpuCount: 8, moduleCount: 4, spaceArea: 200, spaceEnabled: true };
  const samples = annualSamples(params);
  const annual = annualEstimate(params);
  assert.equal(samples.length, 288);
  assert.equal(samples.reduce((sum, point) => sum + point.weight, 0), 8760);
  assert.equal(new Set(samples.map((point) => point.month)).size, 12);
  close(annual.computeTflopsHours, samples.reduce((sum, point) => sum + point.computeTflops * point.weight, 0), 1e-5);
  close(annual.computeBf16TflopsHours, samples.reduce((sum, point) => sum + point.computeBf16Tflops * point.weight, 0), 1e-5);
  close(annual.grid, samples.reduce((sum, point) => sum + point.grid * point.weight, 0), 1e-6);
  close(annual.delivered, annual.greenhouseUsed + annual.hotWaterUsed + annual.spaceUsed, 1e-6);
  close(annual.heatRecovered, annual.delivered + annual.pipeLoss + annual.rejected, 1e-6);
  close(annual.totalDemand, annual.greenhouseDemand + annual.hotWaterDemand + annual.spaceDemand, 1e-6);
  close(annual.deficit, annual.greenhouseDeficit + annual.hotWaterDeficit + annual.spaceDeficit, 1e-6);
  assert.ok(annual.spaceUsed > 0 && annual.spaceDemand > annual.spaceUsed);
});
