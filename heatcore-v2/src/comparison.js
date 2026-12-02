/**
 * Electricity-only counterfactuals. Same hardware, workload and thermal demand.
 * No hardware price, capex, maintenance, rent, crop yield increase or guaranteed profit.
 * A kW power sample integrated for sampleHours × weight becomes kWh.
 */
export const comparisonDefaults = Object.freeze({
  baselinePue: 1.35,
  heatCop: 3,
  price: 0.73,
  sampleHours: 1,
  referenceTflopsPerGpu: 19.5,
  inputMode: 'power',
  budget: 100,
});

const finite = (v, fallback = 0) => Number.isFinite(Number(v)) ? Number(v) : fallback;
const positive = (v, fallback = 0) => Math.max(0, finite(v, fallback));
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const first = (object, keys, fallback = 0) => {
  for (const key of keys) if (object[key] !== undefined && Number.isFinite(Number(object[key]))) return Number(object[key]);
  return fallback;
};

/**
 * points: simulate outputs (power mode), optionally with `weight`=calendar days.
 * `computeTflops` is the modeled active FP32 dense throughput, not a benchmark.
 * Energy mode accepts accumulated kWh rows, e.g. representative monthly totals.
 * Exact time-of-use costing for those rows requires itCost, cost/gridCost,
 * totalDemandHeatCost and usefulHeatCost, all in currency before dividing by COP.
 * Without those cost integrals, options.price is explicitly a flat-tariff estimate.
 */
export function comparePeriod(points = [], options = {}) {
  const cfg = { ...comparisonDefaults, ...options };
  const baselinePue = Math.max(1, finite(cfg.baselinePue, 1.35));
  const heatCop = Math.max(0.1, finite(cfg.heatCop, 3));
  const referenceTflopsPerGpu = Math.max(0.01, finite(cfg.referenceTflopsPerGpu, 19.5));
  const mode = cfg.inputMode === 'energy' ? 'energy' : 'power';
  const totals = {
    hours: 0, itElectricity: 0, moduleElectricity: 0, baselineComputeElectricity: 0,
    recoveredHeat: 0, usefulHeat: 0, greenhouseHeat: 0, hotWaterHeat: 0, spaceHeat: 0,
    pipeLoss: 0, rejectedHeat: 0, unrecoveredHeat: 0, totalHeatDemand: 0, backupHeat: 0,
    moduleComputeCost: 0, baselineComputeCost: 0, totalHeatValue: 0, usefulHeatValue: 0,
    greenhouseHeatValue: 0, hotWaterHeatValue: 0, spaceHeatValue: 0,
    computeTflopsHours: 0,
  };
  let flatTariffFallback = false;

  for (const point of Array.isArray(points) ? points : []) {
    const weight = positive(point.weight, 1);
    const hours = positive(point.sampleHours, positive(cfg.sampleHours, 1));
    const factor = (mode === 'power' ? hours : 1) * weight;
    const integrate = (keys, fallback = 0) => positive(first(point, keys, fallback)) * factor;
    const it = integrate(['it', 'IT', 'itElectricity']);
    const grid = integrate(['grid', 'electricity', 'moduleElectricity']);
    const greenhouse = integrate(['greenhouseUsed', 'greenhouseHeat']);
    const hotWater = integrate(['hotWaterUsed', 'hotWaterHeat']);
    const space = integrate(['spaceUsed', 'spaceHeat']);
    const useful = integrate(['delivered', 'heatUsed', 'usefulHeat'], first(point, ['greenhouseUsed', 'greenhouseHeat']) + first(point, ['hotWaterUsed', 'hotWaterHeat']) + first(point, ['spaceUsed', 'spaceHeat']));
    const recovered = integrate(['heatRecovered', 'recoveredHeat']);
    const demand = Math.max(useful, integrate(['totalDemand', 'totalHeatDemand'], first(point, ['delivered', 'heatUsed']) + positive(point.deficit)));
    const price = positive(point.price, positive(cfg.price, 0.73));
    const backup = Math.max(0, demand - useful);
    const costIntegral = (key, energy) => {
      if (mode === 'power') return energy * price;
      if (point[key] !== undefined) return positive(point[key]) * weight;
      flatTariffFallback = true;
      return energy * positive(cfg.price, 0.73);
    };
    const itCost = costIntegral('itCost', it);
    let moduleComputeCost;
    if (mode === 'energy' && (point.gridCost !== undefined || point.cost !== undefined)) moduleComputeCost = positive(point.gridCost ?? point.cost) * weight;
    else moduleComputeCost = costIntegral('gridCost', grid);
    const heatDemandCost = costIntegral('totalDemandHeatCost', demand) / heatCop;
    const heatUsefulCost = costIntegral('usefulHeatCost', useful) / heatCop;
    const greenhouseCost = costIntegral('greenhouseHeatCost', greenhouse) / heatCop;
    const hotWaterCost = costIntegral('hotWaterHeatCost', hotWater) / heatCop;
    const spaceCost = costIntegral('spaceHeatCost', space) / heatCop;

    totals.hours += mode === 'power' ? hours * weight : positive(point.hours, positive(point.days) * 24) * weight;
    totals.itElectricity += it;
    totals.moduleElectricity += grid;
    totals.baselineComputeElectricity += it * baselinePue;
    totals.recoveredHeat += recovered;
    totals.usefulHeat += useful;
    totals.greenhouseHeat += greenhouse;
    totals.hotWaterHeat += hotWater;
    totals.spaceHeat += space;
    totals.pipeLoss += integrate(['pipeLoss']);
    totals.rejectedHeat += integrate(['rejected', 'rejectedHeat']);
    totals.unrecoveredHeat += Math.max(0, it - recovered);
    totals.totalHeatDemand += demand;
    totals.backupHeat += backup;
    totals.moduleComputeCost += moduleComputeCost;
    totals.baselineComputeCost += itCost * baselinePue;
    totals.totalHeatValue += heatDemandCost;
    totals.usefulHeatValue += heatUsefulCost;
    totals.greenhouseHeatValue += greenhouseCost;
    totals.hotWaterHeatValue += hotWaterCost;
    totals.spaceHeatValue += spaceCost;
    totals.computeTflopsHours += mode === 'power'
      ? positive(point.computeTflops) * hours * weight
      : positive(point.computeTflopsHours) * weight;
  }

  const coolingElectricitySaving = totals.baselineComputeElectricity - totals.moduleElectricity;
  const coolingCostSaving = totals.baselineComputeCost - totals.moduleComputeCost;
  const usefulHeatElectricityEquivalent = totals.usefulHeat / heatCop;
  const baselineTotalElectricity = totals.baselineComputeElectricity + totals.totalHeatDemand / heatCop;
  const moduleTotalElectricity = totals.moduleElectricity + totals.backupHeat / heatCop;
  const baselineTotalCost = totals.baselineComputeCost + totals.totalHeatValue;
  const moduleBackupCost = Math.max(0, totals.totalHeatValue - totals.usefulHeatValue);
  const moduleTotalCost = totals.moduleComputeCost + moduleBackupCost;
  const budget = positive(cfg.budget, 100);
  const normalized = (cost, compute, heat) => {
    const ratio = cost > 0 ? budget / cost : 0;
    return {
      electricityBudget: budget,
      computeTflopsHours: compute * ratio,
      equivalentReferenceGpuHours: compute * ratio / referenceTflopsPerGpu,
      usefulHeat: heat * ratio,
      usefulHeatValue: cost > 0 ? totals.usefulHeatValue * ratio : 0,
      modeledRuntimeHours: totals.hours * ratio,
      valid: cost > 0,
    };
  };
  const baselinePerBudget = normalized(totals.baselineComputeCost, totals.computeTflopsHours, 0);
  baselinePerBudget.usefulHeatValue = 0;
  const modulePerBudget = normalized(totals.moduleComputeCost, totals.computeTflopsHours, totals.usefulHeat);
  const fixedComputeBudget = totals.baselineComputeCost;

  return {
    totals: {
      ...totals,
      equivalentReferenceGpuHours: totals.computeTflopsHours / referenceTflopsPerGpu,
      baselineWasteHeat: totals.itElectricity,
      moduleWasteHeat: Math.max(0, totals.itElectricity - totals.usefulHeat),
      utilization: totals.recoveredHeat > 0 ? totals.usefulHeat / totals.recoveredHeat * 100 : 0,
    },
    sameBudget: {
      budget,
      baseline: baselinePerBudget,
      module: modulePerBudget,
      extraComputeTflopsHours: modulePerBudget.computeTflopsHours - baselinePerBudget.computeTflopsHours,
      extraUsefulHeat: modulePerBudget.usefulHeat,
      extraHeatValue: modulePerBudget.usefulHeatValue,
      // An additional fixed-compute view keeps the same workload and reports unused
      // cash as cash. It never calls the smaller actual module bill equal spending.
      fixedCompute: {
        budget: fixedComputeBudget,
        baselineCost: totals.baselineComputeCost,
        moduleCost: totals.moduleComputeCost,
        usefulHeat: totals.usefulHeat,
        heatValue: totals.usefulHeatValue,
        unspentBudget: Math.max(0, coolingCostSaving),
        budgetShortfall: Math.max(0, -coolingCostSaving),
        feasible: totals.moduleComputeCost <= fixedComputeBudget + 1e-9,
      },
      method: `每${budget}元等预算指标按各自电费归一化运行时长与服务产出，不代表同一时段突破GPU能力；同算力预算视图另列未花费余额。`,
    },
    sameService: {
      computeTflopsHours: totals.computeTflopsHours,
      equivalentReferenceGpuHours: totals.computeTflopsHours / referenceTflopsPerGpu,
      usefulHeatRequired: totals.totalHeatDemand,
      baseline: { computeElectricity: totals.baselineComputeElectricity, heatingElectricity: totals.totalHeatDemand / heatCop, electricity: baselineTotalElectricity, computeCost: totals.baselineComputeCost, heatingCost: totals.totalHeatValue, cost: baselineTotalCost, wasteHeat: totals.itElectricity, heatProvided: totals.totalHeatDemand },
      module: { computeElectricity: totals.moduleElectricity, heatingElectricity: totals.backupHeat / heatCop, electricity: moduleTotalElectricity, computeCost: totals.moduleComputeCost, heatingCost: moduleBackupCost, cost: moduleTotalCost, wasteHeat: Math.max(0, totals.itElectricity - totals.usefulHeat), heatProvided: totals.usefulHeat + totals.backupHeat },
      electricitySaving: baselineTotalElectricity - moduleTotalElectricity,
      costSaving: baselineTotalCost - moduleTotalCost,
      electricitySavingPercent: baselineTotalElectricity > 0 ? (baselineTotalElectricity - moduleTotalElectricity) / baselineTotalElectricity * 100 : 0,
      coolingElectricitySaving,
      coolingCostSaving,
      heatElectricitySaving: usefulHeatElectricityEquivalent,
      heatCostSaving: totals.usefulHeatValue,
      method: '同样GPU、同样计算负载与同样热需求；传统另用热泵或电加热供热，模块回收热量后仍需为缺口补热。',
    },
    assumptions: { baselinePue, heatCop, referenceTflopsPerGpu, budget, inputMode: mode, flatTariffFallback, scenario: true },
    scope: '只比较运行电费与已交付热量，GPU计算性能为情景指标；未计资本投入、维护、需量、电价差异、网络与作物产量实测。传统IT热量按未回收全部排散；模块废热包含未回收、管损和主动散热，不把辅助设备散热算作已回收热。',
  };
}

export function compareDaily(points = [], options = {}) {
  return comparePeriod(points, { ...options, inputMode: 'power' });
}

/**
 * Annual crop scenario, separate from energy savings. All commercial defaults are
 * editable placeholders, not market quotations or greenhouse production predictions.
 * Income is not inferred from kWh. No yield increase is claimed from waste heat alone.
 */
export function cropScenario({
  area = 72, yieldKgPerM2Year = 20, pricePerKg = 8, nonEnergyCostPerKg = 4,
  annualGreenhouseUsed = 0, annualGreenhouseDemand = 0,
  cropAdditional = false, productionRequiresHeat = false,
} = {}) {
  const cultivatedArea = positive(area);
  const annualYieldKg = cultivatedArea * positive(yieldKgPerM2Year);
  const grossRevenue = annualYieldKg * positive(pricePerKg);
  const nonEnergyCost = annualYieldKg * positive(nonEnergyCostPerKg);
  const marginBeforeHeating = grossRevenue - nonEnergyCost;
  const demand = positive(annualGreenhouseDemand);
  const annualHeatCoverage = demand > 0 ? clamp(positive(annualGreenhouseUsed) / demand, 0, 1) : 0;
  const attributedMargin = cropAdditional && productionRequiresHeat
    ? marginBeforeHeating * annualHeatCoverage : 0;
  return {
    area: cultivatedArea, annualYieldKg, grossRevenue, nonEnergyCost, marginBeforeHeating,
    annualHeatCoverage, heatCoveragePercent: annualHeatCoverage * 100,
    cropAdditional: Boolean(cropAdditional), productionRequiresHeat: Boolean(productionRequiresHeat),
    attributedMargin,
    includedByDefault: false,
    note: cropAdditional && productionRequiresHeat
      ? '新增且依赖供热的种植情景：按余热覆盖率保守分摊不含供热的种植毛贡献；同一份温室热量不再另计供热节省。仍未计温室投资、土地、固定人工等。'
      : '作物销售额单列；已有种植的销售额属于两种系统共有产出，默认增量收益为0，仅计算真实替代的供热电费。',
    assumptions: { yieldKgPerM2Year: positive(yieldKgPerM2Year), pricePerKg: positive(pricePerKg), nonEnergyCostPerKg: positive(nonEnergyCostPerKg), scenario: true },
  };
}

/** Call with an ANNUAL comparison and annual crop scenario only. */
export function combineAnnualBenefits(comparison, crop) {
  const coolingSaving = finite(comparison?.sameService?.coolingCostSaving);
  const allHeatValue = finite(comparison?.totals?.usefulHeatValue);
  const greenhouseHeatValue = finite(comparison?.totals?.greenhouseHeatValue);
  const additionalCrop = Boolean(crop?.cropAdditional && crop?.productionRequiresHeat);
  const countedHeatValue = additionalCrop ? allHeatValue - greenhouseHeatValue : allHeatValue;
  const countedCropMargin = additionalCrop ? finite(crop.attributedMargin) : 0;
  return {
    coolingSaving,
    countedHeatValue,
    countedCropMargin,
    excludedGreenhouseHeatValue: additionalCrop ? greenhouseHeatValue : 0,
    annualOperatingBenefit: coolingSaving + countedHeatValue + countedCropMargin,
    grossCropRevenueForDisplayOnly: positive(crop?.grossRevenue),
    isProfit: false,
    method: additionalCrop
      ? '冷却电费差额 + 非温室供热替代价值 + 按余热覆盖率分摊的新增种植毛贡献；排除同一温室热量的重复节省。'
      : '冷却电费差额 + 实际用热替代价值；作物总销售额单列，不计为新增收益。',
  };
}
