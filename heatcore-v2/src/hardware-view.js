import { gpuCatalog, DEFAULT_GPU } from './gpu-catalog.js';
import { hardwareConfiguration } from './simulation.js';

export function createHardwareView(app, {onChange}) {
  app.classList.add('gpu-version');
  const $=s=>app.querySelector(s);
  const moduleSection=$('.power-switch').closest('section');
  moduleSection.classList.add('hardware-controls');
  moduleSection.querySelector('h3').innerHTML='GPU 模块配置 <span>同一部署点的模块组</span>';
  $('.power-switch').outerHTML=`<label class="field-label" for="gpu-type">GPU 型号</label><select id="gpu-type">${gpuCatalog.map(g=>`<option value="${g.id}" ${g.id===DEFAULT_GPU?'selected':''}>${g.shortName} · ${g.tdpW} W / 卡</option>`).join('')}</select><div class="hardware-counts"><label>每模块 GPU<select id="gpu-count" aria-label="每模块GPU数量">${[1,2,4,8].map(v=>`<option value="${v}" ${v===8?'selected':''}>${v} 张</option>`).join('')}</select></label><span>×</span><label>模块数量<select id="module-count" aria-label="模块数量">${[1,2,3,4,6,8].map(v=>`<option value="${v}" ${v===4?'selected':''}>${v} 个</option>`).join('')}</select></label></div><div class="hardware-caption" id="hardware-caption"></div>`;
  $('.panel-heading h2').textContent='配置计算与用热';
  $('.control-panel .panel-heading').after(moduleSection);
  const weatherSection=$('.weather-switch').closest('section');weatherSection.classList.add('compact-climate');
  weatherSection.querySelector('h3 span').id='weather-inline';
  const siteSection=$('.site-list').closest('section');siteSection.classList.add('compact-sites');
  siteSection.querySelector('h3 span').id='site-caption';
  app.querySelectorAll('[data-site]').forEach(b=>{b.title=b.querySelector('strong').textContent;});
  siteSection.insertAdjacentHTML('afterend',`<section class="control-section heat-sinks"><h3>启用热汇 <span>勾选参与分配</span></h3><div class="sink-checks"><label><input id="greenhouse-enabled" type="checkbox" checked>教学温室</label><label><input id="water-enabled" type="checkbox" checked>热水预热</label><label><input id="space-enabled" type="checkbox">空间采暖</label></div><label class="space-area" for="space-area">低温采暖面积 <input type="number" id="space-area" min="0" max="2000" step="20" value="120"> m²</label></section>`);
  const status=$('#balance-status');status.insertAdjacentHTML('afterend',`<section class="compute-output"><div class="compute-caption"><label for="compute-metric">计算产出</label><select id="compute-metric"><option value="fp32">FP32 · 通用浮点</option><option value="bf16">BF16 · dense 矩阵</option></select></div><strong id="compute-current">0<small>TFLOPS</small></strong><p id="compute-intuitive"></p><div class="compute-detail"><span id="compute-peak"></span><span id="compute-memory"></span></div><small class="compute-scope">当前值按负载折算；理论容量，非任务实测吞吐</small></section>`);
  $('.allocation-list').children[1].insertAdjacentHTML('afterend','<div><span><i class="dot blue"></i>公共空间低温采暖</span><strong id="space-value">0.0 <small>kW</small></strong></div>');
  $('#save').insertAdjacentHTML('beforebegin','<small class="module-footprint" id="module-footprint"></small>');
  $('.main-nav').insertAdjacentHTML('beforeend','<button class="nav-button benefit-nav" data-tab="benefit"><i data-lucide="chart-no-axes-combined"></i><span>收益对照</span></button>');
  $('.workspace').insertAdjacentHTML('beforeend','<section class="benefit-view panel" id="benefit-view" aria-label="收益对照" hidden></section>');
  const bindings=[['gpu-type','gpuType',String],['gpu-count','gpuCount',Number],['module-count','moduleCount',Number],['compute-metric','metric',String],['space-area','spaceArea',Number]];
  for(const [id,key,parse]of bindings) $('#'+id).addEventListener('change',e=>onChange(key,parse(e.target.value)));
  for(const [id,key]of [['greenhouse-enabled','greenhouseEnabled'],['water-enabled','hotWaterEnabled'],['space-enabled','spaceEnabled']]) $('#'+id).addEventListener('change',e=>onChange(key,e.target.checked));
  function update(data,params){
    const h=data.hardware||hardwareConfiguration(params),g=h.gpu||gpuCatalog.find(g=>g.id===params.gpuType)||gpuCatalog[1];
    const fp=params.metric==='bf16';const current=fp?data.computeBf16Tflops:data.computeTflops,peak=fp?h.peakBf16Tflops:h.peakFp32Tflops;
    $('#compute-current').innerHTML=`${Number(current||0).toLocaleString('en-US',{maximumFractionDigits:0})}<small>TFLOPS</small>`;
    $('#compute-intuitive').textContent=`每秒约 ${Number(current||0).toLocaleString('zh-CN',{maximumFractionDigits:0})} 万亿次 ${fp?'BF16矩阵':'FP32浮点'}运算（折算）`;
    $('#compute-peak').textContent=`峰值 ${Number(peak||0).toLocaleString('en-US',{maximumFractionDigits:0})} TFLOPS`;
    $('#compute-memory').textContent=`${h.totalGpuCount} 卡 · ${h.memoryGB} GB汇总`;
    $('#hardware-caption').innerHTML=`<b>${h.totalGpuCount} 张 ${g.shortName}</b><span>额定 IT ${h.maxItKW.toFixed(1)} kW</span>`;
    $('#module-dim').textContent=`${params.moduleCount} 个模块 × ${params.gpuCount} 卡`;
    $('#module-footprint').textContent=`单模块额定 IT ${h.perModuleMaxItKW.toFixed(1)} kW · 机柜占位待选型`;
    $('#space-value').innerHTML=`${data.spaceUsed.toFixed(1)} <small>kW</small>`;
    const match=$('#matched-area');if(match)match.textContent=`${(h.maxItKW*.9/.15).toFixed(0)}–${(h.maxItKW*.9/.1).toFixed(0)} m²`;
    $('#weather-inline').textContent=`${data.temp.toFixed(1)} °C · 情景值`;
    $('#site-caption').textContent=params.site==='A'?'学生生活区':params.site==='B'?'图书馆公共轴':'科研实验区';
    for(const [id,key,parse]of bindings) $('#'+id).value=params[key];
    for(const [id,key]of [['greenhouse-enabled','greenhouseEnabled'],['water-enabled','hotWaterEnabled'],['space-enabled','spaceEnabled']]) $('#'+id).checked=params[key];
    $('#space-area').disabled=!params.spaceEnabled;
  }
  return {update};
}
