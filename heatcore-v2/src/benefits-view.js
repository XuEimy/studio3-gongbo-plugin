import './benefits.css';
import { comparePeriod, compareDaily, cropScenario, combineAnnualBenefits } from './comparison.js';
import { dailySeries, annualSamples } from './simulation.js';
import { gpuCatalog } from './gpu-catalog.js';

const number = (value, decimals = 0) => Number(value || 0).toLocaleString('zh-CN', { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
const cash = (value, decimals = 0) => `${value < 0 ? '−' : ''}¥ ${number(Math.abs(value), decimals)}`;
const numeric = (value, fallback) => Number.isFinite(Number(value)) ? Number(value) : fallback;
const referenceGpu = gpuCatalog.find(gpu => gpu.id === 'l40s');

/**
 * A self-contained economic counterfactual view. Root owns the parameters and
 * layout; this module owns the three analysis tabs and presentation period.
 */
export function createBenefitsView(container, { getParams = () => ({}), onChange = () => {} } = {}) {
  container.classList.add('benefits-view');
  container.setAttribute('aria-label', '算力余热收益与电费对照');
  const state = {
    tab: 'service', period: 'day', baselinePue: 1.35, heatCop: 3,
    cropYield: 20, cropPrice: 8, cropVariableCost: 4, cropMode: 'existing',
  };
  let params = {}, assessment, lastModelKey = '', lastRenderKey = '';

  const current = () => state.period === 'annual' ? assessment.annual : assessment.daily;
  const periodLabel = () => state.period === 'annual' ? '全年情景' : '该典型日';
  const duration = () => state.period === 'annual' ? '8,760 可用小时 / 年' : '24 小时 / 典型日';

  function recalculate(nextParams) {
    params = { ...(nextParams || getParams()) };
    for (const key of ['baselinePue', 'heatCop', 'cropYield', 'cropPrice', 'cropVariableCost', 'cropMode']) {
      if (params[key] !== undefined) state[key] = params[key];
    }
    state.baselinePue = Math.min(2.5, Math.max(1, numeric(state.baselinePue, 1.35)));
    state.heatCop = Math.min(5, Math.max(1, numeric(state.heatCop, 3)));
    const { hour, playing, speed, layers, tab, ...modelParams } = params;
    const key = JSON.stringify([modelParams, state.baselinePue, state.heatCop, state.cropYield, state.cropPrice, state.cropVariableCost, state.cropMode]);
    if (key !== lastModelKey) {
      const dailyPoints = dailySeries(params);
      const annualPoints = annualSamples(params);
      const comparisonOptions = { baselinePue: state.baselinePue, heatCop: state.heatCop, referenceTflopsPerGpu: referenceGpu?.fp32Tflops || 91.6, budget: 100 };
      const daily = compareDaily(dailyPoints, comparisonOptions);
      const annual = comparePeriod(annualPoints, comparisonOptions);
      const greenhouseDemand = annualPoints.reduce((sum, point) => sum + point.greenhouseDemand * point.weight, 0);
      const crop = cropScenario({
        area: numeric(params.area, 72), yieldKgPerM2Year: state.cropYield,
        pricePerKg: state.cropPrice, nonEnergyCostPerKg: state.cropVariableCost,
        annualGreenhouseUsed: annual.totals.greenhouseHeat, annualGreenhouseDemand: greenhouseDemand,
        cropAdditional: state.cropMode === 'new-heated', productionRequiresHeat: state.cropMode === 'new-heated',
      });
      const combined = combineAnnualBenefits(annual, crop);
      assessment = { daily, annual, crop, combined, currentPeriod: state.period, inputs: { ...state }, annualGreenhouseDemand: greenhouseDemand };
      lastModelKey = key;
    }
    assessment.currentPeriod = state.period;
    assessment.inputs = { ...state };
  }

  function toolbar() {
    return `<div class="bv-heading"><div><span class="bv-kicker">COMPUTE × HEAT / VALUE COMPARISON</span><h2>同一份算力，余热多创造了什么？</h2></div><div class="bv-period" role="group" aria-label="对照统计周期"><button data-bv-period="day" class="${state.period === 'day' ? 'selected' : ''}" ${state.tab === 'crop' ? 'disabled title="种植产出采用年度情景"' : ''}>典型日</button><button data-bv-period="annual" class="${state.period === 'annual' ? 'selected' : ''}">全年</button></div></div>
      <div class="bv-navigation" role="tablist" aria-label="收益对照类型">${[['budget', '同电费产出'], ['service', '同服务省电'], ['crop', '温室产出']].map(([key, label]) => `<button role="tab" aria-selected="${state.tab === key}" class="${state.tab === key ? 'active' : ''}" data-bv-tab="${key}">${label}</button>`).join('')}</div>
      <div class="bv-assumptions"><label>传统机房 PUE <input aria-label="传统机房PUE" data-bv-field="baselinePue" type="number" min="1" max="2.5" step="0.05" value="${number(state.baselinePue, 2)}"/></label><label>替代供热 COP <input aria-label="基准供热COP" data-bv-field="heatCop" type="number" min="1" max="5" step="0.5" value="${number(state.heatCop, 1)}"/></label><span>可调情景假设 · COP=1 为电加热，COP&gt;1 为热泵供暖</span></div>`;
  }

  function resultRow(label, baseline, module, unit, decimals = 0) {
    return `<tr><th scope="row">${label}</th><td>${number(baseline, decimals)} <small>${unit}</small></td><td>${number(module, decimals)} <small>${unit}</small></td></tr>`;
  }

  function compositionBars(result) {
    const b = result.sameService.baseline, m = result.sameService.module;
    const itCost = result.totals.baselineComputeCost / state.baselinePue;
    const groups = [
      { name: '传统机房 + 独立供热', total: b.cost, values: [itCost, Math.max(0, b.computeCost - itCost), b.heatingCost], className: 'baseline' },
      { name: '工博热芯 + 缺口补热', total: m.cost, values: [itCost, Math.max(0, m.computeCost - itCost), m.heatingCost], className: 'module' },
    ];
    const max = Math.max(0.01, ...groups.map(group => group.total));
    return `<div class="bv-bars" aria-label="两种系统电费构成对照">${groups.map(group => `<div class="bv-bar-row ${group.className}"><div class="bv-bar-caption"><strong>${group.name}</strong><span>${cash(group.total, state.period === 'annual' ? 0 : 1)}</span></div><div class="bv-bar-track"><div class="bv-bar-fill" style="width:${group.total / max * 100}%">${group.values.map((value, index) => `<span class="bv-segment-${index}" style="width:${group.total > 0 ? value / group.total * 100 : 0}%" title="${['IT计算用电费', '冷却与辅助用电费', '补充供热用电费'][index]} ${cash(value, 1)}"></span>`).join('')}</div></div></div>`).join('')}<div class="bv-bar-legend"><span><i class="bv-segment-0"></i>IT计算</span><span><i class="bv-segment-1"></i>冷却与辅助</span><span><i class="bv-segment-2"></i>补充供热</span></div></div>`;
  }

  function serviceView() {
    const result = current(), service = result.sameService;
    const positive = service.costSaving >= 0;
    return `<div class="bv-result ${positive ? '' : 'negative'}"><div><span>${periodLabel()} · 同算力、同等热服务</span><h3>运行电费${positive ? '节省' : '增加'} <strong>${cash(Math.abs(service.costSaving), state.period === 'annual' ? 0 : 1)}</strong></h3><p>两边提供相同计算工作量与 ${number(service.usefulHeatRequired)} kWh 热服务，模块的供热缺口已计入补热电费。</p></div><div class="bv-result-side"><strong>${number(service.electricitySavingPercent, 1)}<small>%</small></strong><span>总用电变化对应的节省率</span></div></div>
      ${compositionBars(result)}
      <div class="bv-two-columns"><div class="bv-service-table"><table><caption>${duration()} · 算力为FP32理论负载折算，非实测吞吐</caption><thead><tr><th>相同服务 / 运行结果</th><th>传统系统</th><th>工博热芯</th></tr></thead><tbody>
      ${resultRow('计算产出', service.equivalentReferenceGpuHours, service.equivalentReferenceGpuHours, 'L40S等效卡时', 1)}
      ${resultRow('提供热服务', service.baseline.heatProvided, service.module.heatProvided, 'kWh')}
      ${resultRow('总用电', service.baseline.electricity, service.module.electricity, 'kWh')}
      ${resultRow('未利用IT废热', service.baseline.wasteHeat, service.module.wasteHeat, 'kWh')}
      <tr class="bv-total"><th>运行电费</th><td>${cash(service.baseline.cost, state.period === 'annual' ? 0 : 1)}</td><td>${cash(service.module.cost, state.period === 'annual' ? 0 : 1)}</td></tr></tbody></table></div>
      <div class="bv-breakdown"><h4>电费差额来自哪里</h4><div><span>冷却与辅助用电差额</span><strong class="${service.coolingCostSaving < 0 ? 'bv-negative' : ''}">${cash(service.coolingCostSaving, state.period === 'annual' ? 0 : 1)}</strong></div><p>传统IT用电 × PUE，与模块IT及辅助设备实际情景耗电比较。</p><div><span>回收余热替代供热费</span><strong>${cash(service.heatCostSaving, state.period === 'annual' ? 0 : 1)}</strong></div><p>只按已经送到温室、热水预热及空间供暖的热量计入，不把散热计为收益。</p><div class="bv-saving-kwh"><span>合计节电</span><strong>${number(service.electricitySaving, 1)} <small>kWh</small></strong></div></div></div>
      <details class="bv-details"><summary>展开计算公式与比较边界</summary><p>传统用电 = IT用电 × ${number(state.baselinePue, 2)} + 全部热需求 ÷ ${number(state.heatCop, 1)}。模块用电 = 模块电网输入 + 未满足热需求 ÷ ${number(state.heatCop, 1)}。两边使用相同GPU与计算负载，分时费用逐小时积分。</p><p>废热仅比较IT产生的热：传统按IT耗电全部未回收；模块为IT热量减去实际交付热量，包含未回收部分、管路损耗和主动散热。这里的空间空调仅指供暖，不把低温余热直接当成制冷能力。</p></details>`;
  }

  function budgetBar(label, baseline, module, unit) {
    const max = Math.max(0.01, baseline, module);
    return `<section class="bv-budget-measure"><div><h4>${label}</h4><span>${unit}</span></div><div class="bv-budget-line"><span>传统</span><div><i class="bv-budget-baseline" style="width:${baseline / max * 100}%"></i></div><strong>${number(baseline, 1)}</strong></div><div class="bv-budget-line"><span>热芯</span><div><i class="bv-budget-module" style="width:${module / max * 100}%"></i></div><strong>${number(module, 1)}</strong></div></section>`;
  }

  function budgetView() {
    const result = current(), b = result.sameBudget.baseline, m = result.sameBudget.module, fixed = result.sameBudget.fixedCompute;
    return `<div class="bv-result"><div><span>同等电费 · 统一折算至 100 元</span><h3>计算服务之外，还交付 <strong>${number(m.usefulHeat)} <small>kWh</small></strong> 可用热</h3><p>按${periodLabel()}的负载、天气和分时电价配比折算运行时长。两边花费相同，运行时长可以不同。</p></div></div>
      <div class="bv-budget-grid">${budgetBar('计算产出', b.equivalentReferenceGpuHours, m.equivalentReferenceGpuHours, 'L40S等效卡时')}${budgetBar('可用热服务', 0, m.usefulHeat, 'kWh')}</div>
      <div class="bv-value-row"><div><span>传统每100元得到</span><strong>计算服务</strong><p>计算热量排散，供热服务为 0。</p></div><span class="bv-value-plus">→</span><div><span>工博热芯每100元得到</span><strong>计算 + 余热利用</strong><p>额外热服务替代价值约 <b>${cash(m.usefulHeatValue, 1)}</b>；这是供热电费价值，不是现金销售收入。</p></div></div>
      <table class="bv-budget-table"><thead><tr><th>归一化至100元电费</th><th>传统系统</th><th>工博热芯</th></tr></thead><tbody>${resultRow('计算产出', b.equivalentReferenceGpuHours, m.equivalentReferenceGpuHours, 'L40S等效卡时', 1)}${resultRow('可用余热', 0, m.usefulHeat, 'kWh', 1)}${resultRow('热量替代价值', 0, m.usefulHeatValue, '元', 1)}${resultRow('折算运行时长', b.modeledRuntimeHours, m.modeledRuntimeHours, 'h', 1)}</tbody></table>
      <details class="bv-details"><summary>相同算力、电费预算下，差额如何处理</summary><p>如果坚持完成相同计算工作量，传统计算电费为${cash(fixed.baselineCost, 1)}，模块计算电费为${cash(fixed.moduleCost, 1)}。${fixed.feasible ? `模块在同样预算内还提供${number(fixed.usefulHeat, 1)} kWh热服务，并剩余${cash(fixed.unspentBudget, 1)}预算；剩余预算没有被当成已支出费用。` : `此情景模块超过原计算电费预算${cash(fixed.budgetShortfall, 1)}，不能宣称免费增加服务。`}</p><p>“L40S等效卡时” = FP32密集理论吞吐 × 运行小时 ÷ 91.6 TFLOPS。1等效卡时代表1张L40S在理论FP32峰值运行1小时的运算量。它是统一口径的负载折算，不是渲染帧数、模型token数或实际多卡任务性能；模型和显存需求仍需单独校核。</p></details>`;
  }

  function cropView() {
    const crop = assessment.crop, annual = assessment.annual, combined = assessment.combined;
    const newCrop = state.cropMode === 'new-heated';
    return `<div class="bv-crop-heading"><div><span>温室经营假设 · 全年</span><h3>把农作物产出与节能收益分开算</h3><p>面积来自左侧温室设置。以下产量与价格均可编辑，是课程经营情景，非市场报价或保产承诺。</p></div><strong>${number(crop.area)} <small>m²</small></strong></div>
      <div class="bv-crop-inputs"><label>年单位面积产量 <div><input data-bv-field="cropYield" type="number" min="0" max="150" step="1" value="${state.cropYield}" aria-label="年单位面积产量"/><span>kg/m²·年</span></div></label><label>作物销售价格 <div><input data-bv-field="cropPrice" type="number" min="0" max="100" step="0.5" value="${state.cropPrice}" aria-label="作物销售价格"/><span>元/kg</span></div></label><label>非能源变动成本 <div><input data-bv-field="cropVariableCost" type="number" min="0" max="100" step="0.5" value="${state.cropVariableCost}" aria-label="非能源变动成本"/><span>元/kg</span></div></label></div>
      <label class="bv-crop-mode">对照场景 <select data-bv-field="cropMode" aria-label="温室经营对照场景"><option value="existing" ${!newCrop ? 'selected' : ''}>原本已有温室，作物产出两边共有</option><option value="new-heated" ${newCrop ? 'selected' : ''}>新增且依赖余热的种植，按热覆盖率归因</option></select></label>
      <div class="bv-two-columns bv-crop-columns"><div><table><caption>种植账本，单列展示</caption><tbody><tr><th>估算年产量</th><td>${number(crop.annualYieldKg)} <small>kg</small></td></tr><tr><th>作物销售额</th><td>${cash(crop.grossRevenue)}</td></tr><tr><th>非能源变动成本</th><td>${cash(crop.nonEnergyCost)}</td></tr><tr><th>未扣供热及固定成本的毛贡献</th><td>${cash(crop.marginBeforeHeating)}</td></tr><tr><th>余热覆盖温室年热需求</th><td>${number(crop.heatCoveragePercent, 1)} <small>%</small></td></tr><tr class="bv-total"><th>计入新增的种植贡献</th><td>${cash(combined.countedCropMargin)}</td></tr></tbody></table><div class="bv-coverage"><div><span style="width:${crop.heatCoveragePercent}%"></span></div><p>温室获得余热 ${number(annual.totals.greenhouseHeat)} / 年热需求 ${number(assessment.annualGreenhouseDemand)} kWh</p></div></div><div class="bv-crop-attribution"><h4>${newCrop ? '新增种植：扣除重复的供热价值' : '已有种植：只计算供热替代'}</h4><p>${newCrop ? '只按余热覆盖率分摊新增种植毛贡献。已经计入种植贡献的温室热量，不再重复加上温室供热节省。' : '两种系统都可以种菜，作物销售额不能全部算成热芯带来的增量。默认只把实际替代的温室供热电费计入收益。'}</p><dl><div><dt>冷却与辅助电费差额</dt><dd>${cash(combined.coolingSaving)}</dd></div><div><dt>${newCrop ? '其他热汇的供热替代价值' : '全部热汇的供热替代价值'}</dt><dd>${cash(combined.countedHeatValue)}</dd></div><div><dt>新增种植贡献</dt><dd>${cash(combined.countedCropMargin)}</dd></div></dl><div class="bv-crop-final"><span>去重后的年度运行贡献</span><strong>${cash(combined.annualOperatingBenefit)}</strong></div><small>未计GPU购置、温室建设、土地、固定人工、维护和需量费用，不能视为项目净利润。</small></div></div>
      <details class="bv-details"><summary>展开种植公式与归因限制</summary><p>年产量 = ${number(crop.area)} m² × ${number(state.cropYield, 1)} kg/m²·年；销售额 = 年产量 × ${number(state.cropPrice, 1)} 元/kg。非能源变动成本 = 年产量 × ${number(state.cropVariableCost, 1)} 元/kg。</p><p>${newCrop ? `新增供热依赖种植贡献 = （销售额 − 非能源变动成本）× 余热覆盖率 ${number(crop.heatCoveragePercent, 1)}%；同一温室的供热替代价值 ${cash(annual.totals.greenhouseHeatValue)} 不再叠加。` : `原本已有种植的新增作物收入按0计，温室实际余热替代供热价值为 ${cash(annual.totals.greenhouseHeatValue)}，已经包含在供热替代价值中。`}</p><p>热覆盖率是对收益归因的保守情景，不是作物生长模型。未模拟品种、种植季、光照、水肥、损耗和热量时序对产量的影响；不能仅凭热量直接推导作物增产。</p></details>`;
  }

  function render() {
    const key = `${lastModelKey}|${state.tab}|${state.period}`;
    if (key === lastRenderKey) return;
    lastRenderKey = key;
    container.innerHTML = `${toolbar()}<div class="bv-scroll" role="tabpanel">${state.tab === 'service' ? serviceView() : state.tab === 'budget' ? budgetView() : cropView()}<div class="bv-footnote"><span>同硬件与负载 · 算力为理论折算非实测 · 分时积分 · 参数为情景假设</span><a href="${referenceGpu?.sourceUrl || 'https://www.nvidia.com/en-us/data-center/l40s/'}" target="_blank" rel="noreferrer">L40S规格口径 ↗</a></div></div>`;
  }

  container.addEventListener('click', event => {
    const tab = event.target.closest('[data-bv-tab]');
    const period = event.target.closest('[data-bv-period]');
    if (tab) {
      state.tab = tab.dataset.bvTab;
      if (state.tab === 'crop') state.period = 'annual';
      recalculate(getParams()); render();
    }
    if (period && !period.disabled) { state.period = period.dataset.bvPeriod; recalculate(getParams()); render(); }
  });
  container.addEventListener('change', event => {
    const input = event.target.closest('[data-bv-field]');
    if (!input) return;
    const key = input.dataset.bvField;
    state[key] = key === 'cropMode' ? input.value : Math.max(0, numeric(input.value, state[key]));
    if (key === 'baselinePue') state[key] = Math.min(2.5, Math.max(1, state[key]));
    if (key === 'heatCop') state[key] = Math.min(5, Math.max(1, state[key]));
    onChange({ [key]: state[key] });
    recalculate({ ...getParams(), [key]: state[key] }); render();
  });

  const update = nextParams => { recalculate(nextParams); render(); };
  update(getParams());
  return { update, getAssessment() { return assessment; } };
}
