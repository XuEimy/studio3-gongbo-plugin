import { createIcons, Boxes, Map, Network, Columns2, Info, Maximize, SlidersHorizontal, Snowflake, CloudSun, Sun, CloudSnow, ChevronRight, Box, BookmarkPlus, Scan, Layers2, Focus, Plus, Minus, Type, Building2, CheckCircle2, TriangleAlert, ArrowUpRight, Play, Pause, X, Download, ChartNoAxesCombined } from 'lucide';
import './style.css';
import '@fontsource/ibm-plex-mono/latin-400.css';
import '@fontsource/ibm-plex-mono/latin-500.css';
import { weatherPresets, sites, simulate, dailySeries, annualEstimate, hardwareConfiguration, annualSamples } from './simulation.js';
import { createCampusScene } from './scene.js';
import { DEFAULT_GPU, gpuCatalog } from './gpu-catalog.js';
import { createHardwareView } from './hardware-view.js';
import { createBenefitsView } from './benefits-view.js';
import './hardware.css';
import './benefits.css';

const $ = (s) => document.querySelector(s);
const state = { hour: 14, weather: 'winter', power: 13.2, gpuType: DEFAULT_GPU, gpuCount: 8, moduleCount: 4, metric: 'fp32', area: 72, spaceArea: 120, greenhouseEnabled: true, hotWaterEnabled: true, spaceEnabled: false, baselinePue: 1.35, heatCop: 3, site: 'A', load: .75, playing: false, speed: 1, layers: { power: true, heat: true, labels: true, buildings: true }, tab: 'overview' };
let saved;
try { saved = JSON.parse(localStorage.getItem('heatcore-scenarios-v2') || '[]'); if (!Array.isArray(saved)) saved = []; } catch { saved = []; }
let scene, annual, day, latest, toastTimer;
const n = (v, d = 1) => Number(v || 0).toFixed(d);
const icon = (name, cls = '') => `<i data-lucide="${name}" class="${cls}"></i>`;
const app = $('#app');
app.innerHTML = `
  <header class="topbar">
    <a class="brand" href="#" aria-label="工博热芯首页"><span class="brand-symbol">${icon('boxes')}</span><span><strong>工博热芯<span class="brand-slash"> / </span><small>HEAT CORE</small></strong><span class="brand-sub">同济大学嘉定校区 · 校园能源场景实验室</span></span></a>
    <nav class="main-nav" aria-label="主要视图"><button class="nav-button active" data-tab="overview">${icon('map')}<span>空间总览</span></button><button class="nav-button" data-tab="energy">${icon('network')}<span>能量调度</span></button><button class="nav-button" data-tab="compare">${icon('columns-2')}<span>方案比较</span><b id="saved-count">${saved.length}</b></button></nav>
    <div class="header-actions"><span class="simulation-badge"><span class="status-dot"></span>情景模拟</span><button class="icon-button" id="source-button" title="数据与模型说明" aria-label="数据与模型说明">${icon('info')}</button><button class="icon-button" id="present" title="切换演示模式" aria-label="切换演示模式">${icon('maximize')}</button></div>
  </header>
  <main class="workspace">
    <aside class="control-panel panel" aria-label="情景参数">
      <div class="panel-heading"><div><span class="eyebrow">SCENARIO CONFIG</span><h2>构建运行情景</h2></div><span class="small-square">${icon('sliders-horizontal')}</span></div>
      <section class="control-section"><h3>气候情景 <span>典型日</span></h3><div class="weather-switch" role="group" aria-label="气候情景"><button data-weather="winter" class="selected">${icon('snowflake')}<span>冬季</span><small>寒冷日</small></button><button data-weather="shoulder">${icon('cloud-sun')}<span>春秋</span><small>温和日</small></button><button data-weather="summer">${icon('sun')}<span>夏季</span><small>高温日</small></button></div><div class="weather-readout"><span id="weather-icon">${icon('cloud-snow')}</span><strong id="temperature">4.0<small>°C</small></strong><div><span id="weather-caption">冬季寒冷日</span><small>室外温度 · 情景值</small></div></div></section>
      <section class="control-section"><h3>部署位置 <span>建议点位</span></h3><div class="site-list">${sites.map(s => `<button class="site-option ${s.id === 'A' ? 'selected' : ''}" data-site="${s.id}"><span class="site-letter">${s.id}</span><span><strong>${s.name}</strong><small>${s.id === 'A' ? '生活热水与教学种植协同' : s.id === 'B' ? '公共展示与校园学习界面' : '科研任务接入与实验验证'}</small></span>${s.id === 'A' ? '<em>推荐</em>' : icon('chevron-right')}</button>`).join('')}</div></section>
      <section class="control-section"><h3>算力模块 <span>额定 IT 功率</span></h3><div class="power-switch" role="group" aria-label="模块额定功率">${[4,12,20].map(p=>`<button data-power="${p}" class="${p === 12 ? 'selected' : ''}"><strong>${p}</strong> kW</button>`).join('')}</div><div class="range-label"><label for="load">平均计算负载</label><output id="load-value">75%</output></div><input id="load" type="range" min="20" max="100" value="75" step="5"/><div class="range-ends"><span>轻载</span><span>满载</span></div><div class="range-label greenhouse-label"><label for="area">配套温室面积</label><output id="area-value">72 m²</output></div><input id="area" type="range" min="24" max="180" value="72" step="6"/><div class="range-ends"><span>24 m²</span><span>180 m²</span></div></section>
      <div class="configuration-foot"><div class="dimension"><span>${icon('box')} 设备核心</span><b id="module-dim">2.4 × 1.2 × 2.4 m</b></div><button class="primary-button" id="save">${icon('bookmark-plus')}保存当前方案</button></div>
    </aside>
    <section class="map-region" aria-label="嘉定校区三维地图">
      <div id="map-canvas"></div><div id="labels"></div>
      <div class="map-head"><div class="map-eyebrow"><span class="status-dot"></span>嘉定校区 / JIADING CAMPUS</div><h1>让每一份算力，<br>释放可用的温度。</h1><p>探索计算、余热与校园生活的空间连接</p></div>
      <div class="map-coordinate">31.2865° N &nbsp; 121.2093° E<span>WGS 84 · 建议部署情景</span></div>
      <div class="north-indicator"><b>N</b><svg viewBox="0 0 44 44"><path d="M22 4 31 34 22 28 13 34Z" fill="none" stroke="currentColor"/><path d="M22 4v24" stroke="currentColor"/></svg></div>
      <div class="map-loading" id="map-loading"><span></span><strong>正在构建嘉定校区</strong><small>加载开放地理底稿</small></div>
      <div class="map-view-buttons"><button class="icon-button" id="view-home" title="校园鸟瞰" aria-label="校园鸟瞰">${icon('scan')}</button><button class="icon-button" id="view-top" title="切换平面视角" aria-label="切换平面视角">${icon('layers-2')}</button><button class="icon-button" id="view-focus" title="聚焦部署点" aria-label="聚焦部署点">${icon('focus')}</button><span></span><button class="icon-button" id="zoom-in" title="放大地图" aria-label="放大地图">${icon('plus')}</button><button class="icon-button" id="zoom-out" title="缩小地图" aria-label="缩小地图">${icon('minus')}</button></div>
      <div class="map-bottom"><div class="layer-switches"><button data-layer="power" aria-pressed="true" class="on"><span class="line-key power"></span>电力</button><button data-layer="heat" aria-pressed="true" class="on"><span class="line-key heat"></span>余热</button><button data-layer="labels" aria-pressed="true" class="on">${icon('type')}标签</button><button data-layer="buildings" aria-pressed="true" class="on">${icon('building-2')}建筑</button></div><span class="map-hint">拖动旋转 · 滚轮缩放 · 点击节点</span></div>
      <div class="building-tooltip" id="building-tooltip" hidden></div>
      <div class="map-source" id="map-source">开放地图底稿加载中</div>
    </section>
    <aside class="insight-panel panel" aria-label="能量分析">
      <div class="panel-heading"><div><span class="eyebrow">ENERGY TELEMETRY</span><h2>此刻的能量账本</h2></div><span class="live-time" id="live-time">14:00</span></div>
      <div class="balance-status" id="balance-status">${icon('check-circle-2')}<span>正在计算供需匹配</span></div>
      <div class="energy-main"><div><span><i class="dot cyan"></i>电网输入</span><strong id="grid-value">9.5<small>kW</small></strong></div><div><span><i class="dot orange"></i>可回收余热</span><strong id="heat-value">8.1<small>kW</small></strong></div></div>
      <section class="distribution"><h3>热量分配 <span id="recovered-label">实时功率 / kW</span></h3><div class="energy-bar" id="energy-bar"></div><div class="allocation-list"><div><span><i class="dot green"></i>教学温室</span><strong id="greenhouse-value">0.0 <small>kW</small></strong></div><div><span><i class="dot cyan"></i>生活热水预热</span><strong id="water-value">0.0 <small>kW</small></strong></div><div><span><i class="dot magenta"></i>散热 / 未利用</span><strong id="rejected-value">0.0 <small>kW</small></strong></div><div><span><i class="dot muted"></i>输送损耗</span><strong id="loss-value">0.0 <small>kW</small></strong></div></div></section>
      <section class="utilization"><div class="ring-wrap"><svg viewBox="0 0 100 100"><circle class="ring-track" cx="50" cy="50" r="42"/><circle class="ring-progress" id="util-ring" cx="50" cy="50" r="42"/></svg><strong id="util-value">0<small>%</small></strong></div><div><h3>余热利用率</h3><p>进入热汇的热量 /<br>可回收热量</p><span id="deficit-text">热需求缺口 0.0 kW</span></div></section>
      <section class="day-summary"><h3>该情景运行 24 小时</h3><div><span>耗电量</span><strong id="daily-electric">0 <small>kWh</small></strong></div><div><span>实际用热</span><strong id="daily-heat">0 <small>kWh</small></strong></div><div><span>运行电费</span><strong class="cyan-text" id="daily-cost">¥ 0</strong></div><small>含辅助用电 · 不含需量、维护及设备折旧</small></section>
      <button class="text-button" id="ledger-button">查看模型与年度估算 ${icon('arrow-up-right')}</button>
    </aside>
    <section class="timeline panel" aria-label="时间控制">
      <div class="timeline-controls"><button class="play-button" id="play" aria-label="播放24小时">${icon('play')}</button><div><span>典型日推演</span><strong id="clock">14<span>:00</span></strong></div><button id="speed" class="speed-button" title="切换播放速度">1×</button></div>
      <div class="time-chart"><div class="chart-top"><span>24h 供需曲线</span><div><span><i class="line-key heat"></i>可回收余热</span><span><i class="line-key green"></i>热需求</span><span class="chart-unit">kW</span></div></div><svg id="daily-chart" viewBox="0 0 900 65" preserveAspectRatio="none" role="img" aria-label="全天余热供给和热需求曲线"></svg><input id="hour" type="range" aria-label="当前时间" min="0" max="23.99" step="0.1" value="14"/><div class="time-ticks">${[0,3,6,9,12,15,18,21,24].map(h=>`<span>${String(h).padStart(2,'0')}:00</span>`).join('')}</div></div>
      <div class="tariff"><span>当前情景电价</span><strong id="price">0.73<small>元/kWh</small></strong><span class="tariff-label" id="tariff-label">平时段 · 假设值</span></div>
    </section>
  </main>
  <footer class="footer"><span><i class="status-dot"></i>校园能源场景模拟 v1.0</span><span id="data-foot">真实校园底稿 · 参数化能源模型 · 非实时监测</span><button id="footer-source">数据来源与计算边界 ${icon('arrow-up-right')}</button></footer>
  <div class="toast" id="toast" role="status" hidden></div>
  <dialog id="info-dialog"><div class="dialog-head"><div><span class="eyebrow">MODEL & EVIDENCE</span><h2>数据来源与计算边界</h2></div><button class="icon-button close-dialog" aria-label="关闭说明">${icon('x')}</button></div><div class="dialog-body"><p class="dialog-intro">这是一套方案决策沙盘。校园几何使用开放地理底稿，模块点位与管路是设计建议，天气和能量数据是可调情景。</p><div class="info-grid"><section><h3>空间数据</h3><p id="source-detail">正在读取地理数据来源。</p><p>建筑高度缺失时用估算体块展示。设施符号经放大以便识别，真实占地应以尺寸和现场测绘为准。</p><a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap contributors · ODbL ↗</a></section><section><h3>能量模型</h3><p>计算功率随时间和负载变化，余热回收效率暂设 90%；温室按内外温差、日照修正估算需求。路径损失随建议输送距离估算。</p><p>生活热水节点表示低温预热，终温仍需既有热源保障；所有流线是建议连接，不代表真实校园管网。</p></section><section><h3>价格与尺寸</h3><p>电价情景：谷 0.43 / 平 0.73 / 峰 0.84 元/kWh。价格、需量费用、设备报价和实际电力容量均待校方确认。</p><p>12 kW设备舱按 2.4 × 1.2 × 2.4 m占位，72 m²温室按6 × 12 m占位。参数用于课程方案匹配。</p></section><section><h3>年度情景估算</h3><div id="annual-values"></div><p>按代表月份的典型日逐时积分；热量价值以替代 COP=3 热泵用电估算。未计入算力收入、蔬菜收入、投资和维护，不等同于利润。</p></section></div><div class="method-note">下一步验证：现场可用地、逐时计算负载、实际电费账单、热水需求、液冷温度、温室保温参数与管路施工条件。</div><button class="secondary-button" id="export">${icon('download')}导出当前情景 JSON</button></div></dialog>
  <dialog id="compare-dialog"><div class="dialog-head"><div><span class="eyebrow">SCENARIO COMPARISON</span><h2>让部署方案有据可比</h2></div><button class="icon-button close-dialog" aria-label="关闭比较">${icon('x')}</button></div><div class="dialog-body" id="compare-body"></div></dialog>
`;

const hardwareView=createHardwareView(app,{onChange:setParam});
const benefitsView=createBenefitsView($('#benefit-view'),{getParams:params,onChange:changes=>{Object.assign(state,changes);recalculateDay();render();}});
function refreshIcons() { createIcons({ icons: {Boxes, Map, Network, Columns2, Info, Maximize, SlidersHorizontal, Snowflake, CloudSun, Sun, CloudSnow, ChevronRight, Box, BookmarkPlus, Scan, Layers2, Focus, Plus, Minus, Type, Building2, CheckCircle2, TriangleAlert, ArrowUpRight, Play, Pause, X, Download,ChartNoAxesCombined}, attrs: { 'stroke-width': 1.6 } }); }
function timeText(hour) { const mins = Math.round(hour * 60) % 1440; return `${String(Math.floor(mins / 60)).padStart(2,'0')}:${String(mins % 60).padStart(2,'0')}`; }
function toast(message) { $('#toast').textContent = message; $('#toast').hidden = false; clearTimeout(toastTimer); toastTimer = setTimeout(()=>$('#toast').hidden = true, 3200); }
function params() { return {...state,power:hardwareConfiguration(state).maxItKW}; }

function chart(data) {
  const max = Math.max(6, ...data.map(d=>Math.max(d.heatRecovered, d.totalDemand))) * 1.12;
  const points = (key) => [...data,data[0]].map((d,i)=>`${i/24*900},${60 - key(d)/max*55}`).join(' ');
  $('.chart-unit').textContent=`0–${n(max,0)} kW`;
  const supply = points(d=>d.heatRecovered), demand = points(d=>d.totalDemand);
  $('#daily-chart').innerHTML = `<defs><linearGradient id="heat-fill" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#ed9b62" stop-opacity=".13"/><stop offset="1" stop-color="#ed9b62" stop-opacity="0"/></linearGradient></defs><path d="M0 20H900M0 40H900M0 60H900" fill="none" stroke="#456070" stroke-opacity=".23" stroke-dasharray="3 5"/><polygon points="0,65 ${supply} 900,65" fill="url(#heat-fill)"/><polyline points="${demand}" stroke="#78d7ac" stroke-width="1.5" fill="none" stroke-dasharray="5 4"/><polyline points="${supply}" stroke="#ed9b62" stroke-width="2" fill="none"/><line id="chart-cursor" x1="${state.hour/24*900}" y1="0" x2="${state.hour/24*900}" y2="65" stroke="#c9eff3" stroke-opacity=".55"/>`;
}
function recalculateDay() {
  state.power=hardwareConfiguration(state).maxItKW;
  day = dailySeries(params()); annual = annualEstimate(params()); chart(day);
  const total = (k) => day.reduce((s,d)=>s+(d[k]||0),0);
  $('#daily-electric').innerHTML = `${n(total('grid'),0)} <small>kWh</small>`;
  $('#daily-heat').innerHTML = `${n(total('delivered'),0)} <small>kWh</small>`;
  $('#daily-cost').textContent = `¥ ${n(total('cost'),1)}`;
  renderAnnual();
  benefitsView.update(params());
}
function renderAnnual() {
  const vals={electricity:annual.electricity,heatRecovered:annual.heatRecovered,heatUsed:annual.heatUsed,electricityCost:annual.cost,heatValue:annual.avoidedHeatPumpValue};
  $('#annual-values').innerHTML = Object.entries(vals).map(([k,v])=>`<div class="annual-row"><span>${({electricity:'年用电量',heatRecovered:'年回收热量',heatUsed:'年实际用热',electricityCost:'年用电成本',heatValue:'热量替代价值'})[k]}</span><strong>${n(v,0)} ${k.includes('Cost')||k.includes('Value')?'元':'kWh'}</strong></div>`).join('');
}
function render() {
  latest = simulate(params()); const d = latest;
  document.querySelectorAll('[data-weather]').forEach(b=>b.classList.toggle('selected',b.dataset.weather===state.weather));
  document.querySelectorAll('[data-site]').forEach(b=>b.classList.toggle('selected',b.dataset.site===state.site));
  $('#clock').innerHTML = `${timeText(state.hour).split(':')[0]}<span>:${timeText(state.hour).split(':')[1]}</span>`;
  $('#live-time').textContent = timeText(state.hour);
  $('#hour').value = state.hour;
  $('#temperature').innerHTML = `${n(d.temp)}<small>°C</small>`;
  $('#weather-caption').textContent = ({winter:'冬季寒冷日',shoulder:'春秋温和日',summer:'夏季高温日'})[state.weather];
  $('#weather-icon').innerHTML=icon(({winter:'cloud-snow',shoulder:'cloud-sun',summer:'sun'})[state.weather]);
  $('#grid-value').innerHTML = `${n(d.grid)}<small>kW</small>`;
  $('#heat-value').innerHTML = `${n(d.heatRecovered)}<small>kW</small>`;
  for(const [id,k] of [['greenhouse-value','greenhouseUsed'],['water-value','hotWaterUsed'],['rejected-value','rejected'],['loss-value','pipeLoss']]) $(id.startsWith('#')?id:'#'+id).innerHTML = `${n(d[k])} <small>kW</small>`;
  const util = d.utilization;
  $('#util-value').innerHTML = `${n(util,0)}<small>%</small>`;
  $('#util-ring').style.strokeDasharray = `${util/100*264} 264`;
  $('#deficit-text').textContent = `热需求缺口 ${n(d.deficit)} kW`;
  $('#balance-status').classList.toggle('warning',d.deficit > .5);
  $('#balance-status').innerHTML = `${icon(d.deficit > .5 ? 'triangle-alert' : 'check-circle-2')}<span>${d.deficit > .5 ? '热需求高于供给，需要辅助热源' : d.rejected > 1 ? '存在余热富余，可增加低温热汇' : '热量得到有效利用'}</span>`;
  const denom = Math.max(.01, d.heatRecovered);
  $('#energy-bar').innerHTML = [['greenhouseUsed','green'],['hotWaterUsed','cyan'],['spaceUsed','blue'],['rejected','magenta'],['pipeLoss','muted']].map(([k,c])=>`<span class="bg-${c}" style="width:${d[k]/denom*100}%" title="${k}: ${n(d[k])} kW"></span>`).join('');
  $('#price').innerHTML = `${n(d.price,2)}<small>元/kWh</small>`;
  $('#tariff-label').textContent = `${d.price < .5 ? '谷' : d.price > .8 ? '峰' : '平'}时段 · 假设值`;
  const cursor = $('#chart-cursor'); if(cursor) { cursor.setAttribute('x1',state.hour/24*900);cursor.setAttribute('x2',state.hour/24*900); }
  scene?.update(d, state);
  hardwareView.update(d,state);
  refreshIcons();
}
function setParam(key, value) {
  state[key] = value;
  document.querySelectorAll(`[data-${key}]`).forEach(b=>b.classList.toggle('selected',String(value) === b.dataset[key]));
  if(key==='load') $('#load-value').textContent = `${Math.round(value*100)}%`;
  if(key==='area') $('#area-value').textContent = `${value} m²`;
  const capacity=hardwareConfiguration(state).maxItKW;
  $('#matched-area').textContent=`${n(capacity*.9/.15,0)}–${n(capacity*.9/.1,0)} m²`;
  $('#greenhouse-size').textContent=`6 × ${n(state.area/6,0)} m`;
  recalculateDay(); render();
}

document.querySelectorAll('[data-weather]').forEach(b=>b.addEventListener('click',()=>setParam('weather',b.dataset.weather)));
document.querySelectorAll('[data-power]').forEach(b=>b.addEventListener('click',()=>setParam('power',+b.dataset.power)));
document.querySelectorAll('[data-site]').forEach(b=>b.addEventListener('click',()=>{setParam('site',b.dataset.site);scene?.focusSite(b.dataset.site);}));
$('#load').addEventListener('input',e=>setParam('load',+e.target.value/100));
$('#area').addEventListener('input',e=>setParam('area',+e.target.value));
$('#hour').addEventListener('input',e=>{state.hour=+e.target.value;render();});
$('#play').addEventListener('click',()=>{state.playing=!state.playing;$('#play').innerHTML=icon(state.playing?'pause':'play');$('#play').setAttribute('aria-label',state.playing?'暂停时间推演':'播放24小时');refreshIcons();});
$('#speed').addEventListener('click',()=>{state.speed=state.speed===1?2:state.speed===2?4:1;$('#speed').textContent=state.speed+'×';});
document.querySelectorAll('[data-layer]').forEach(b=>b.addEventListener('click',()=>{const k=b.dataset.layer;state.layers[k]=!state.layers[k];b.classList.toggle('on',state.layers[k]);b.setAttribute('aria-pressed',state.layers[k]);scene?.setLayer(k,state.layers[k]);}));
$('#view-home').addEventListener('click',()=>scene?.setView('home'));
$('#view-top').addEventListener('click',()=>scene?.setView('top'));
$('#view-focus').addEventListener('click',()=>scene?.focusSite(state.site));
$('#zoom-in').addEventListener('click',()=>scene?.zoom(.8));
$('#zoom-out').addEventListener('click',()=>scene?.zoom(1.25));
$('#present').addEventListener('click',()=>{app.classList.toggle('presentation');$('#present').setAttribute('aria-pressed',app.classList.contains('presentation'));setTimeout(()=>scene?.resize(),250);});
function openInfo(){renderAnnual();$('#info-dialog').showModal();}
for(const id of ['source-button','footer-source','ledger-button']) $('#'+id).addEventListener('click',openInfo);
document.querySelectorAll('.close-dialog').forEach(b=>b.addEventListener('click',()=>b.closest('dialog').close()));
document.querySelectorAll('dialog').forEach(d=>d.addEventListener('click',e=>{if(e.target===d){const r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)d.close();}}));
$('#save').addEventListener('click',()=>{saved.push({id:Date.now(),params:params(),label:`方案 ${saved.length+1}`,date:new Date().toLocaleDateString('zh-CN')});saved=saved.slice(-6);localStorage.setItem('heatcore-scenarios-v2',JSON.stringify(saved));$('#saved-count').textContent=saved.length;toast('已保存当前GPU配置，可在「方案比较」中查看');});
function renderCompare() {
  const rows = [...saved,{label:'当前情景',params:params(),current:true}];
  const metrics = [ ['GPU型号',p=>gpuCatalog.find(g=>g.id===p.gpuType)?.shortName||'旧功率配置'],['GPU配置',p=>`${p.moduleCount}模块 × ${p.gpuCount}卡`],['FP32理论峰值',p=>`${n(hardwareConfiguration(p).peakFp32Tflops,1)} TFLOPS`],['IT额定功率',p=>`${n(hardwareConfiguration(p).maxItKW,1)} kW`], ['部署点位',p=>sites.find(s=>s.id===p.site)?.name], ['温室面积',p=>`${p.area} m²`], ['气候情景',p=>({winter:'冬季',shoulder:'春秋',summer:'夏季'})[p.weather]], ['日模块耗电',p=>n(dailySeries(p).reduce((s,d)=>s+d.grid,0),0)+' kWh'], ['日实际用热',p=>n(dailySeries(p).reduce((s,d)=>s+d.delivered,0),0)+' kWh'], ['日模块电费',p=>'¥ '+n(dailySeries(p).reduce((s,d)=>s+d.cost,0),1)]];
  $('#compare-body').innerHTML = `${saved.length?'':'<p class="dialog-intro">先保存一个方案，再调整位置、功率或面积，即可比较不同部署情景。</p>'}<div class="comparison-scroll"><table><thead><tr><th>比较维度</th>${rows.map(r=>`<th>${r.label}${r.current?'<small>实时参数</small>':`<button data-load="${r.id}" class="text-button">载入</button>`}</th>`).join('')}</tr></thead><tbody>${metrics.map(([label,fn])=>`<tr><td>${label}</td>${rows.map(r=>`<td>${fn(r.params)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>${saved.length?'<button class="text-button danger" id="clear-saved">清空已保存方案</button>':''}`;
  document.querySelectorAll('[data-load]').forEach(b=>b.addEventListener('click',()=>{const s=saved.find(x=>x.id===+b.dataset.load);Object.assign(state,s.params);$('#area').value=state.area;$('#load').value=state.load*100;setParam('site',state.site);$('#compare-dialog').close();toast('已载入保存的方案');}));
  $('#clear-saved')?.addEventListener('click',()=>{saved=[];localStorage.setItem('heatcore-scenarios-v2','[]');$('#saved-count').textContent=0;renderCompare();});
}
document.querySelectorAll('[data-tab]').forEach(b=>b.addEventListener('click',()=>{if(b.dataset.tab==='compare'){renderCompare();$('#compare-dialog').showModal();return;}state.tab=b.dataset.tab;document.querySelectorAll('[data-tab]').forEach(x=>x.classList.toggle('active',x===b));app.classList.toggle('energy-mode',state.tab==='energy');app.classList.toggle('benefit-mode',state.tab==='benefit');$('#benefit-view').hidden=state.tab!=='benefit';if(state.tab==='benefit'){benefitsView.update(params());state.playing=false;$('#play').innerHTML=icon('play');$('#play').setAttribute('aria-label','播放24小时');refreshIcons();}else if(state.tab==='energy')scene?.focusSite(state.site);else scene?.setView('home');render();}));
$('#export').addEventListener('click',()=>{const blob=new Blob([JSON.stringify({version:2,title:'工博热芯嘉定校区GPU与能源对照情景',exportedAt:new Date().toISOString(),inputs:params(),hardware:hardwareConfiguration(state),instant:latest,daily:day,annual,assessment:benefitsView.getAssessment(),notes:'厂商GPU峰值规格 + 情景负载与经营模型；点位与管线为建议，非校园实时监测。'},null,2)],{type:'application/json'});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='heat-core-gpu-scenario.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
window.addEventListener('keydown',e=>{if(e.key==='Escape'&&app.classList.contains('presentation')){$('#present').click();}if(e.code==='Space'&&!['INPUT','BUTTON'].includes(document.activeElement.tagName)&&!document.querySelector('dialog[open]')){e.preventDefault();$('#play').click();}});

document.querySelector('label[for="load"]').textContent='计算负载基准';
$('#daily-cost').previousElementSibling.textContent='模块用电费';
$('.day-summary>small').textContent='含辅助用电；未计备用供热、需量及维护费用';
$('.footer>span:first-child').innerHTML='<i class="status-dot"></i>校园算力与能源模拟 v2.0';
$('.greenhouse-label').insertAdjacentHTML('beforebegin','<div class="matched-area"><span>额定余热匹配温室</span><b id="matched-area">72–108 m²</b><small>按峰值 100–150 W/m² 估算</small></div>');
$('#area').insertAdjacentHTML('afterend','<div class="range-ends"><span id="greenhouse-size">6 × 12 m</span><span>实际占地同步显示</span></div>');
$('#annual-values').insertAdjacentHTML('afterend','<p>按全年 8,760 可用小时与合成代表月积分，不随当前单日天气切换；未计停机与备用供热费用。</p>');
$('#source-detail').parentElement.insertAdjacentHTML('beforeend','<p><a href="/data/campus.geojson" download>下载开放空间底稿 ↗</a> · <a href="/data/sources.json" target="_blank" rel="noreferrer">查看来源记录 ↗</a></p>');
$('.info-grid').insertAdjacentHTML('beforeend',`<section class="gpu-sources"><h3>GPU规格与计算口径</h3>${gpuCatalog.map(g=>`<p><a href="${g.sourceUrl}" target="_blank" rel="noreferrer">${g.name} ↗</a><br>${g.memoryGB} GB，最大板卡功耗${g.tdpW} W；FP32 dense ${g.fp32Tflops} TFLOPS，BF16 dense ${g.bf16DenseTflops} TFLOPS。</p>`).join('')}<p>1 TFLOPS=每秒1万亿次浮点运算。峰值按卡数相加，当前产出按负载折算；不代表任务实测吞吐或统一显存。板卡TDP是上限，功率曲线、每4卡主机0.25 kW、辅助功耗和90%热回收效率属于独立情景假设。</p></section><section><h3>收益对照与原稿衔接</h3><p>原稿提出昼夜/季节下的计算服务、温室保温、冷水预热和建筑低温供暖。这版将GPU与三类热汇联动，并按同电费、同计算及供热服务计算对照。</p><p>供热端采用低温利用假设，空间采暖不代表夏季制冷；具体供回水温度和换热器仍需核验。光伏、储能和蓄热尚未计入当前公平对照，两边使用相同电价。</p><p>种植产量、售价和变动成本可在收益对照中修改。已有温室仅计供热替代；新增种植模式需按热覆盖率归因并去除重复供热价值，均不等于净利润。</p></section>`);
const priceSection=Array.from($('.info-grid').querySelectorAll('section')).find(s=>s.querySelector('h3')?.textContent==='价格与尺寸');
priceSection.querySelectorAll('p')[1].textContent='GPU数量决定模块IT额定功率；模块图标为放大示意，外壳尺寸需随服务器及液冷设备选型确认。温室以6m宽、面积÷6的长度动态显示。';
refreshIcons(); recalculateDay(); render();
createCampusScene($('#map-canvas'),$('#labels'),sites,{onSite:id=>{setParam('site',id);scene?.focusSite(id);},onBuilding:(p)=>{const t=$('#building-tooltip');t.innerHTML=`<button aria-label="关闭建筑信息">×</button><strong>${p.name||'校园建筑'}</strong><span>建筑高度 ${p.height||'估算'} m ${p.estimated?'· 估算体块':''}</span><small>开放地图底稿，非实测建筑模型</small>`;t.hidden=false;t.querySelector('button').onclick=()=>t.hidden=true;}}).then(result=>{
  scene=result;scene.update(latest,state);$('#map-loading').hidden=true;
  $('#map-source').innerHTML='<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap contributors</a> <span>· ODbL</span>';
  $('#source-detail').textContent=result.sourceText;
}).catch(err=>{$('#map-loading').innerHTML=`${icon('triangle-alert')}<strong>地图未能加载</strong><small>${err.message}</small><button class="secondary-button" onclick="location.reload()">重新加载</button>`;refreshIcons();console.error(err);});
let previous=performance.now(),lastUpdate=0;
function tick(now){const dt=Math.min(.1,(now-previous)/1000);previous=now;if(state.playing){state.hour=(state.hour+dt*.15*state.speed)%24;if(now-lastUpdate>150){render();lastUpdate=now;}}requestAnimationFrame(tick);}
requestAnimationFrame(tick);
window.__heatcore={state,get data(){return latest;},get assessment(){return benefitsView.getAssessment();},simulate,dailySeries,annualEstimate,hardwareConfiguration,setParam};
