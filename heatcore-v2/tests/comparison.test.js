import test from 'node:test';
import assert from 'node:assert/strict';
import { comparePeriod, compareDaily, cropScenario, combineAnnualBenefits } from '../src/comparison.js';

const close = (a, b, message = '') => assert.ok(Math.abs(a - b) < 1e-8, `${message} ${a} != ${b}`);
const point = (overrides = {}) => ({ it: 10, grid: 11.5, heatRecovered: 9, delivered: 7, greenhouseUsed: 4, hotWaterUsed: 2, spaceUsed: 1, pipeLoss: 0.2, rejected: 1.8, deficit: 3, totalDemand: 10, price: 0.5, computeTflops: 195, ...overrides });

test('same-service comparison preserves equal heat and compute and separates the two saving sources', () => {
  const result = compareDaily([point(), point({ price: 1 })], { baselinePue: 1.35, heatCop: 3 });
  close(result.sameService.baseline.heatProvided, 20);
  close(result.sameService.module.heatProvided, 20);
  close(result.sameService.computeTflopsHours, 390);
  close(result.sameService.equivalentReferenceGpuHours, 20);
  close(result.sameService.baseline.electricity, 27 + 20 / 3);
  close(result.sameService.module.electricity, 23 + 6 / 3);
  close(result.sameService.costSaving, result.sameService.coolingCostSaving + result.sameService.heatCostSaving);
  close(result.sameService.electricitySaving, result.sameService.coolingElectricitySaving + result.sameService.heatElectricitySaving);
});

test('same PUE and no recovered thermal service produce no electricity or cost benefit', () => {
  const result = compareDaily([point({ grid: 13.5, heatRecovered: 0, delivered: 0, greenhouseUsed: 0, hotWaterUsed: 0, spaceUsed: 0, pipeLoss: 0, rejected: 0, totalDemand: 0, deficit: 0 })]);
  close(result.sameService.costSaving, 0);
  close(result.sameService.electricitySaving, 0);
  close(result.totals.baselineWasteHeat, result.totals.moduleWasteHeat);
  close(result.sameBudget.module.usefulHeat, 0);
});

test('waste heat includes unrecovered heat, pipe losses and rejected heat', () => {
  const result = compareDaily([point()]);
  close(result.totals.baselineWasteHeat, 10);
  close(result.totals.moduleWasteHeat, 3);
  close(result.totals.moduleWasteHeat, result.totals.unrecoveredHeat + result.totals.pipeLoss + result.totals.rejectedHeat);
});

test('a waste-heat module can have negative savings when overhead is high and heat has no use', () => {
  const result = compareDaily([point({ grid: 15, delivered: 0, greenhouseUsed: 0, hotWaterUsed: 0, spaceUsed: 0, totalDemand: 0, deficit: 0 })], { baselinePue: 1.1 });
  close(result.sameService.electricitySaving, -4);
  close(result.sameService.costSaving, -2);
  assert.equal(result.sameBudget.fixedCompute.feasible, false);
});

test('100-currency output normalization does not disguise the fixed-compute unused budget', () => {
  const result = compareDaily([point()], { budget: 100 });
  close(result.sameBudget.baseline.computeTflopsHours / result.totals.computeTflopsHours * result.totals.baselineComputeCost, 100);
  close(result.sameBudget.module.computeTflopsHours / result.totals.computeTflopsHours * result.totals.moduleComputeCost, 100);
  close(result.sameBudget.fixedCompute.unspentBudget, result.totals.baselineComputeCost - result.totals.moduleComputeCost);
  assert.equal(result.sameBudget.fixedCompute.feasible, true);
  const expensive = compareDaily([point({ grid: 16 })]);
  assert.equal(expensive.sameBudget.fixedCompute.feasible, false);
  assert.ok(expensive.sameBudget.fixedCompute.budgetShortfall > 0);
});

test('weighted sample integration matches repeated representative days', () => {
  const weighted = comparePeriod([point({ weight: 31 })]);
  const repeated = comparePeriod(Array.from({ length: 31 }, () => point()));
  close(weighted.sameService.costSaving, repeated.sameService.costSaving);
  close(weighted.totals.computeTflopsHours, repeated.totals.computeTflopsHours);
  close(weighted.totals.hours, 31);
});

test('energy rows explicitly flag flat-tariff estimates and can preserve exact cost integrals', () => {
  const flat = comparePeriod([point()], { inputMode: 'energy', price: 0.7 });
  assert.equal(flat.assumptions.flatTariffFallback, true);
  const exact = comparePeriod([point({ itCost: 5, gridCost: 5.75, totalDemandHeatCost: 5, usefulHeatCost: 3.5, greenhouseHeatCost: 2, hotWaterHeatCost: 1, spaceHeatCost: 0.5 })], { inputMode: 'energy' });
  assert.equal(exact.assumptions.flatTariffFallback, false);
  close(exact.sameService.costSaving, compareDaily([point()]).sameService.costSaving);
});

test('crop gross sales never silently enter energy savings or incremental income', () => {
  const crop = cropScenario({ area: 72, annualGreenhouseUsed: 5, annualGreenhouseDemand: 10 });
  close(crop.annualYieldKg, 1440);
  close(crop.grossRevenue, 11520);
  close(crop.attributedMargin, 0);
  const comparison = compareDaily([point()]);
  const combined = combineAnnualBenefits(comparison, crop);
  close(combined.annualOperatingBenefit, comparison.sameService.costSaving);
  close(combined.countedCropMargin, 0);
  assert.equal(combined.isProfit, false);
});

test('additional heated crops exclude the same greenhouse heat saving from combined value', () => {
  const crop = cropScenario({ area: 72, annualGreenhouseUsed: 5, annualGreenhouseDemand: 10, cropAdditional: true, productionRequiresHeat: true });
  close(crop.annualHeatCoverage, 0.5);
  close(crop.attributedMargin, crop.marginBeforeHeating * 0.5);
  const comparison = compareDaily([point()]);
  const combined = combineAnnualBenefits(comparison, crop);
  close(combined.excludedGreenhouseHeatValue, comparison.totals.greenhouseHeatValue);
  close(combined.annualOperatingBenefit, comparison.sameService.costSaving - comparison.totals.greenhouseHeatValue + crop.attributedMargin);
  const noHeat = cropScenario({ cropAdditional: true, productionRequiresHeat: true });
  close(noHeat.attributedMargin, 0);
});

test('empty and zero-compute scenarios remain finite with no invented budget output', () => {
  const result = comparePeriod([]);
  close(result.sameService.costSaving, 0);
  close(result.sameBudget.module.usefulHeat, 0);
  assert.equal(result.sameBudget.module.valid, false);
  const heatOnly = compareDaily([point({ it: 0, grid: 0, computeTflops: 0, delivered: 0, heatRecovered: 0, greenhouseUsed: 0, hotWaterUsed: 0, spaceUsed: 0 })]);
  close(heatOnly.sameService.costSaving, 0);
});
