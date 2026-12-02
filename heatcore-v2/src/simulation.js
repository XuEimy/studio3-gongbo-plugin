/**
 * Transparent campus proposal model. Power is kW; one-hour energy is kWh.
 * No live meters, hydraulic network, crop physiology or heat pump is modeled.
 * Hot water is a low-temperature PREHEAT sink, not a guaranteed shower supply.
 */
import { gpuCatalog, DEFAULT_GPU, gpuScenarioAssumptions } from './gpu-catalog.js';

export const modelAssumptions = Object.freeze({
  recoveryEfficiency: 0.9,
  auxiliaryFraction: 0.06,
  standbyAuxiliary: 0.08,
  greenhouseSetpoint: 16,
  greenhouseLossCoefficient: 0.008,
  greenhouseSolarGain: 0.018,
  spaceSetpoint: 20,
  spaceLossCoefficient: 0.003,
  pipeLossPerMeter: 0.0005,
  maximumPipeLoss: 0.5,
  tariff: { valley: 0.43, flat: 0.73, peak: 0.84 },
  scope: '方案情景模拟；电价为假设；温室传热、负载与预热需求均待实测校准。',
});

export const weatherPresets = Object.freeze({
  winter: { id: 'winter', name: '冬季寒冷日', label: '冬季寒冷日', icon: 'snow', minTemp: 0, maxTemp: 7, solar: 0.6, heating: true, description: '低温情景，温室为主要热汇' },
  shoulder: { id: 'shoulder', name: '春秋过渡日', label: '春秋过渡日', icon: 'cloud', minTemp: 11, maxTemp: 21, solar: 0.8, heating: true, description: '白天温室负荷下降，转向热水预热' },
  summer: { id: 'summer', name: '夏季高温日', label: '夏季高温日', icon: 'sun', minTemp: 26, maxTemp: 34, solar: 1, heating: false, description: '温室停止供热，依靠全年预热热汇' },
});

/** Approximate great-circle distance, in metres; not underground pipe length. */
export function distanceMeters([lon1, lat1], [lon2, lat2]) {
  const rad = Math.PI / 180;
  const a = Math.sin((lat2 - lat1) * rad / 2) ** 2
    + Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin((lon2 - lon1) * rad / 2) ** 2;
  return 6371008.8 * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(Math.max(0, 1 - a)));
}

/**
 * Module and greenhouse anchors are proposed spaces checked against OSM footprints.
 * Hot-water anchors are OSM dining-building polygon centroids, not confirmed plant rooms.
 * Coordinates from public/data/campus.geojson, Shanghai Geofabrik snapshot 2026-11-17.
 */
export const sites = Object.freeze([
  { id: 'A', name: '学生生活区', label: '学生生活区', lon: 121.21385, lat: 31.28978,
    greenhouseCoordinates: [121.21385, 31.29002], hotWaterCoordinates: [121.213384, 31.289552],
    spaceCoordinates: [121.21341345, 31.28955935], spaceName: '秋谷苑公共区',
    hotWaterName: '秋谷苑餐厅（二食堂）', hotWaterOsmId: 'way/263927455/0',
    electricDistance: 30, status: '优先候选', description: '秋谷苑东侧建议部署点，以二食堂低温预热为全年热汇；场地与机房接入待核实。' },
  { id: 'B', name: '图书馆公共轴', label: '图书馆公共轴', lon: 121.2081, lat: 31.2887,
    greenhouseCoordinates: [121.20835, 31.2887], hotWaterCoordinates: [121.212744, 31.289543],
    spaceCoordinates: [121.20748515, 31.2886112], spaceName: '图书馆公共区',
    hotWaterName: '春禾苑餐厅（一食堂）', hotWaterOsmId: 'way/266233208/0',
    electricDistance: 80, status: '展示候选', description: '图书馆东侧建议部署点，展示可见性较强；远距离连接一食堂需校核施工与散热。' },
  { id: 'C', name: '科研实验区', label: '科研实验区', lon: 121.2089, lat: 31.2913,
    greenhouseCoordinates: [121.20915, 31.2912], hotWaterCoordinates: [121.212744, 31.289543],
    spaceCoordinates: [121.20926965, 31.2917121], spaceName: '新能源研究中心公共区',
    hotWaterName: '春禾苑餐厅（一食堂）', hotWaterOsmId: 'way/266233208/0',
    electricDistance: 40, status: '科研候选', description: '新能源工程研究中心南侧建议部署点，便于科研展示；向一食堂输热的路径待现场核实。' },
].map((site) => {
  const coordinates = [site.lon, site.lat];
  const hotWaterDistance = distanceMeters(coordinates, site.hotWaterCoordinates);
  return Object.freeze({ ...site, coordinates, distance: hotWaterDistance, hotWaterDistance,
    spaceDistance: distanceMeters(coordinates, site.spaceCoordinates),
    greenhouseDistance: distanceMeters(coordinates, site.greenhouseCoordinates),
    distanceSource: '按建议节点坐标计算的直线距离，非既有或实测管长；电力连接距离为情景假设。',
  });
}));

const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const numeric = (value, fallback) => Number.isFinite(Number(value)) ? Number(value) : fallback;
const gaussian = (hour, center, width) => Math.exp(-0.5 * ((hour - center) / width) ** 2);
const normalizedHour = (hour) => ((numeric(hour, 12) % 24) + 24) % 24;

export function tariffAtHour(hour) {
  const h = normalizedHour(hour);
  if (h < 6 || h >= 22) return { period: '低谷', price: modelAssumptions.tariff.valley };
  if ((h >= 8 && h < 11) || (h >= 18 && h < 21)) return { period: '高峰', price: modelAssumptions.tariff.peak };
  return { period: '平段', price: modelAssumptions.tariff.flat };
}

function resolveSite(site) {
  if (typeof site === 'object' && site !== null) return { ...sites[0], ...site };
  return sites.find((candidate) => candidate.id === site) || sites[0];
}

function resolveWeather(weather) {
  if (typeof weather === 'object' && weather !== null) return { ...weatherPresets.winter, ...weather };
  return weatherPresets[weather] || weatherPresets.winter;
}

/**
 * Board-level manufacturer peaks plus separately identified host assumptions.
 * Aggregate VRAM is installed capacity, not a unified memory address space.
 */
export function hardwareConfiguration({ gpuType = DEFAULT_GPU, gpuCount = 8, moduleCount = 4 } = {}) {
  const gpu = gpuCatalog.find((candidate) => candidate.id === gpuType)
    || gpuCatalog.find((candidate) => candidate.id === DEFAULT_GPU);
  const cardsPerModule = clamp(Math.floor(numeric(gpuCount, 8)), 0, 128);
  const modules = clamp(Math.floor(numeric(moduleCount, 4)), 0, 64);
  const totalGpuCount = cardsPerModule * modules;
  const maxGpuKW = totalGpuCount * gpu.tdpW / 1000;
  const maxHostKW = Math.ceil(cardsPerModule / 4) * modules * gpuScenarioAssumptions.serverOverheadKWPerFourGPUs;
  const maxItKW = maxGpuKW + maxHostKW;
  return {
    gpu, gpuType: gpu.id, gpuCount: cardsPerModule, moduleCount: modules,
    totalGpuCount, peakFp32Tflops: totalGpuCount * gpu.fp32Tflops,
    peakBf16Tflops: totalGpuCount * gpu.bf16DenseTflops,
    memoryGB: totalGpuCount * gpu.memoryGB,
    maxGpuKW, maxHostKW, maxItKW, perModuleMaxItKW: modules > 0 ? maxItKW / modules : 0,
    scenarioAssumptions: gpuScenarioAssumptions,
  };
}

export function simulate({ hour = 12, weather = 'winter', power = 12, area = 72, site = 'A', load = 0.75,
  gpuType, gpuCount = 8, moduleCount = 4, spaceArea = 0,
  greenhouseEnabled = true, hotWaterEnabled = true, spaceEnabled = false } = {}) {
  const h = normalizedHour(hour);
  const climate = resolveWeather(weather);
  const location = resolveSite(site);
  // Omitting gpuType preserves the original rated-power interface for old scenarios.
  const hardware = gpuType != null ? hardwareConfiguration({ gpuType, gpuCount, moduleCount }) : null;
  const capacity = hardware ? hardware.maxItKW : clamp(numeric(power, 12), 0, 500);
  const greenhouseArea = clamp(numeric(area, 72), 0, 10000);
  const heatedSpaceArea = clamp(numeric(spaceArea, 0), 0, 50000);
  const requestedLoad = clamp(numeric(load, 0.75), 0, 1);
  // Teaching/research day profile. The slider controls a reference load, not a measured mean.
  const workloadFactor = 0.78 + 0.24 * gaussian(h, 14, 4.2) + 0.08 * gaussian(h, 20, 2.3);
  const loadFactor = clamp(requestedLoad * workloadFactor, 0, 1);
  const gpuPower = hardware ? hardware.maxGpuKW * (gpuScenarioAssumptions.gpuIdleFraction
    + (1 - gpuScenarioAssumptions.gpuIdleFraction) * loadFactor) : 0;
  const hostPower = hardware ? hardware.maxHostKW * (0.7 + 0.3 * loadFactor) : 0;
  const it = hardware ? gpuPower + hostPower : capacity * loadFactor;
  const aux = capacity > 0 ? it * modelAssumptions.auxiliaryFraction
    + modelAssumptions.standbyAuxiliary * (hardware ? hardware.moduleCount : 1) : 0;
  const grid = it + aux;
  const heatRecovered = it * modelAssumptions.recoveryEfficiency;
  const computeTflops = hardware ? hardware.peakFp32Tflops * loadFactor : 0;
  const computeBf16Tflops = hardware ? hardware.peakBf16Tflops * loadFactor : 0;
  const temp = (climate.maxTemp + climate.minTemp) / 2 + (climate.maxTemp - climate.minTemp) / 2 * Math.cos((h - 14) * Math.PI / 12);
  const daylight = Math.max(0, Math.sin((h - 6) * Math.PI / 12));
  const greenhouseGross = greenhouseArea * modelAssumptions.greenhouseLossCoefficient * Math.max(0, modelAssumptions.greenhouseSetpoint - temp);
  const solarGain = greenhouseArea * modelAssumptions.greenhouseSolarGain * climate.solar * daylight;
  const greenhouseDemand = greenhouseEnabled && climate.heating ? Math.max(0, greenhouseGross - solarGain) : 0;
  // A nominal campus-side capacity for preheating domestic water. Not a campus measurement.
  const hotWaterDemand = hotWaterEnabled ? (1.6 + 3.8 * gaussian(h, 7, 1.7) + 2.4 * gaussian(h, 12, 2) + 5.2 * gaussian(h, 20, 2.1)) * (climate.id === 'summer' ? 0.85 : 1) : 0;
  const spaceOccupancy = h < 8 || h >= 22 ? 0.25 : 1;
  const spaceDemand = spaceEnabled && climate.heating ? heatedSpaceArea * modelAssumptions.spaceLossCoefficient
    * Math.max(0, modelAssumptions.spaceSetpoint - temp) * spaceOccupancy : 0;
  // Continuous attenuation on illustrative straight-line length; real routing and
  // insulation/flow/temperature require calibration before engineering use.
  const pipeLossRate = (distance) => clamp(1 - Math.exp(-Math.max(0, numeric(distance, 0)) * modelAssumptions.pipeLossPerMeter), 0, modelAssumptions.maximumPipeLoss);
  const greenhouseLossRate = pipeLossRate(location.greenhouseDistance);
  const hotWaterLossRate = pipeLossRate(location.hotWaterDistance);
  const spaceDistance = numeric(location.spaceDistance, location.hotWaterDistance + 30);
  const spaceLossRate = pipeLossRate(spaceDistance);

  // Dispatch recovered heat to the greenhouse first, then domestic-water preheat.
  // No phantom storage: leftover energy is rejected; shortages use an external backup.
  const greenhouseInput = Math.min(heatRecovered, greenhouseDemand / (1 - greenhouseLossRate));
  const greenhouseUsed = greenhouseInput * (1 - greenhouseLossRate);
  const remaining = Math.max(0, heatRecovered - greenhouseInput);
  const hotWaterInput = Math.min(remaining, hotWaterDemand / (1 - hotWaterLossRate));
  const hotWaterUsed = hotWaterInput * (1 - hotWaterLossRate);
  const afterHotWater = Math.max(0, remaining - hotWaterInput);
  const spaceInput = Math.min(afterHotWater, spaceDemand / (1 - spaceLossRate));
  const spaceUsed = spaceInput * (1 - spaceLossRate);
  const pipeLoss = greenhouseInput * greenhouseLossRate + hotWaterInput * hotWaterLossRate + spaceInput * spaceLossRate;
  const delivered = greenhouseUsed + hotWaterUsed + spaceUsed;
  const rejected = Math.max(0, heatRecovered - delivered - pipeLoss);
  const totalDemand = greenhouseDemand + hotWaterDemand + spaceDemand;
  const deficit = Math.max(0, totalDemand - delivered);
  const utilization = heatRecovered > 0 ? delivered / heatRecovered * 100 : 0;
  const tariff = tariffAtHour(h);
  const cost = grid * tariff.price;
  const note = heatRecovered === 0
    ? '模块未供热，热需求由备用系统承担。'
    : rejected > 0.3
      ? `余热剩余 ${rejected.toFixed(1)} kW，需拓展热汇或主动散热。`
      : deficit > 0.3
        ? `用热缺口 ${deficit.toFixed(1)} kW，需备用热源补足。`
        : '供需基本匹配，余热按温室、生活热水预热、低温空间采暖顺序分配。';

  return {
    hour: h, weather: climate.id, site: location.id, power: capacity, area: greenhouseArea,
    gpuType: hardware?.gpuType, gpuCount: hardware?.gpuCount, moduleCount: hardware?.moduleCount,
    hardware, gpuPower, hostPower, computeTflops, referenceComputeTflops: computeTflops, computeBf16Tflops,
    computeMetricNote: '厂商理论峰值×情景负载，非实测任务吞吐；FP32与BF16分别记录，不能混用。',
    load: requestedLoad, loadFactor, it, IT: it, aux, grid,
    heatRecovered, delivered, heatUsed: delivered, greenhouseUsed, hotWaterUsed, spaceUsed,
    greenhouseDemand, hotWaterDemand, spaceDemand, totalDemand,
    greenhouseDeficit: Math.max(0, greenhouseDemand - greenhouseUsed),
    hotWaterDeficit: Math.max(0, hotWaterDemand - hotWaterUsed),
    spaceDeficit: Math.max(0, spaceDemand - spaceUsed),
    greenhouseInput, hotWaterInput, spaceInput, pipeLoss, rejected, deficit, utilization,
    unrecoveredHeat: it - heatRecovered, temp, daylight, solarGain,
    price: tariff.price, tariff: tariff.period, cost, note,
    greenhouseLossRate, hotWaterLossRate, spaceLossRate, spaceArea: heatedSpaceArea, spaceOccupancy, spaceDistance,
    greenhouseEnabled: Boolean(greenhouseEnabled), hotWaterEnabled: Boolean(hotWaterEnabled), spaceEnabled: Boolean(spaceEnabled),
    spaceDistanceSource: '公共空间采暖连接距离暂按生活热水连接直线距离+30m设定，非实测管路。',
    matchedArea: { min: heatRecovered / 0.15, max: heatRecovered / 0.1 },
    ratedMatchedArea: { min: capacity * 0.9 / 0.15, max: capacity * 0.9 / 0.1 },
    scenario: true,
  };
}

/** 24 samples at one-hour intervals; sum of kW samples represents a scenario day in kWh. */
export function dailySeries(params = {}) {
  return Array.from({ length: 24 }, (_, hour) => simulate({ ...params, hour }));
}

const representativeMonths = [
  { minTemp: 1, maxTemp: 8, solar: 0.5, days: 31 },
  { minTemp: 3, maxTemp: 10, solar: 0.55, days: 28 },
  { minTemp: 7, maxTemp: 15, solar: 0.7, days: 31 },
  { minTemp: 12, maxTemp: 21, solar: 0.8, days: 30 },
  { minTemp: 18, maxTemp: 26, solar: 0.85, days: 31 },
  { minTemp: 23, maxTemp: 29, solar: 0.65, days: 30 },
  { minTemp: 27, maxTemp: 35, solar: 1, days: 31 },
  { minTemp: 27, maxTemp: 34, solar: 0.95, days: 31 },
  { minTemp: 22, maxTemp: 29, solar: 0.8, days: 30 },
  { minTemp: 16, maxTemp: 24, solar: 0.7, days: 31 },
  { minTemp: 10, maxTemp: 17, solar: 0.6, days: 30 },
  { minTemp: 4, maxTemp: 11, solar: 0.5, days: 31 },
];

/** 12 × 24 representative points; weight is days represented by that hour. */
export function annualSamples(params = {}) {
  return representativeMonths.flatMap((climate, index) => {
    const isSummer = index >= 5 && index <= 8;
    const weather = { ...climate, id: isSummer ? 'summer' : 'winter', heating: !isSummer };
    return dailySeries({ ...params, weather }).map((point) => ({ ...point, month: index + 1, weight: climate.days }));
  });
}

/** Twelve synthetic representative days × calendar days. Not TMY or a savings guarantee. */
export function annualEstimate(params = {}) {
  const keys = ['it', 'gpuPower', 'hostPower', 'aux', 'grid', 'heatRecovered', 'delivered', 'greenhouseUsed', 'hotWaterUsed', 'spaceUsed',
    'greenhouseDemand', 'hotWaterDemand', 'spaceDemand', 'greenhouseDeficit', 'hotWaterDeficit', 'spaceDeficit',
    'greenhouseInput', 'hotWaterInput', 'spaceInput', 'pipeLoss', 'rejected', 'deficit', 'totalDemand', 'cost'];
  const total = Object.fromEntries(keys.map((key) => [key, 0]));
  const samples = annualSamples(params);
  let computeTflopsHours = 0;
  let computeBf16TflopsHours = 0;
  const months = representativeMonths.map((climate, index) => {
    const monthlySamples = samples.filter((point) => point.month === index + 1);
    const month = { month: index + 1, days: climate.days };
    for (const key of keys) {
      month[key] = monthlySamples.reduce((sum, point) => sum + point[key] * point.weight, 0);
      total[key] += month[key];
    }
    month.computeTflopsHours = monthlySamples.reduce((sum, point) => sum + point.computeTflops * point.weight, 0);
    month.computeBf16TflopsHours = monthlySamples.reduce((sum, point) => sum + point.computeBf16Tflops * point.weight, 0);
    computeTflopsHours += month.computeTflopsHours;
    computeBf16TflopsHours += month.computeBf16TflopsHours;
    return month;
  });
  const heatUsed = total.delivered;
  return {
    ...total, electricity: total.grid, heatUsed, utilization: total.heatRecovered ? heatUsed / total.heatRecovered * 100 : 0,
    hardware: params.gpuType != null ? hardwareConfiguration(params) : null,
    computeTflopsHours, computeBf16TflopsHours,
    avoidedResistanceValue: heatUsed * 0.73,
    avoidedHeatPumpValue: heatUsed * 0.73 / 3,
    hours: 8760, months, scenario: true,
    method: '12个合成代表日×各月天数；全年可用8760小时，含负载曲线；不含停机、需求电费、设备投资与运维。',
    scope: '年度对比采用相同代表月气候，不随当前单日天气切换。热价值以实际用热量测算。',
  };
}
