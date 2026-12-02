// 工博热芯首页：顶部栏、hero 舞台（开屏拉近 / 擦除白膜 / 点击区块放大 + 半边介绍面板）、原理区块（平面图联动 + 测算数字）。
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const fmt = (v) => Number(v).toLocaleString('zh-CN', { maximumFractionDigits: 0 });
const getJSON = (url) => fetch(url).then(r => r.ok ? r.json() : Promise.reject(r.status));
const getText = (url) => fetch(url).then(r => r.ok ? r.text() : Promise.reject(r.status));
const loadImg = (src) => new Promise((ok, bad) => { const i = new Image(); i.onload = () => ok(i); i.onerror = bad; i.src = src; });

// ---------------- 顶部栏 ----------------
const topbar = $('#topbar'), nav = $('#nav'), menu = $('#menu');
const onScroll = () => topbar.classList.toggle('scrolled', scrollY > 8);
addEventListener('scroll', onScroll, { passive: true }); onScroll();
menu.addEventListener('click', () => {
  const open = nav.classList.toggle('open');
  menu.setAttribute('aria-expanded', String(open));
  menu.setAttribute('aria-label', open ? '关闭菜单' : '打开菜单');
});
nav.addEventListener('click', (e) => { if (e.target.closest('a')) { nav.classList.remove('open'); menu.setAttribute('aria-expanded', 'false'); } });
const links = $$('a[href^="#"]', nav);
const targets = links.map(a => $(a.getAttribute('href'))).filter(Boolean);
if ('IntersectionObserver' in window && targets.length > 1) {
  const io = new IntersectionObserver((es) => es.forEach(e => {
    if (!e.isIntersecting) return;
    links.forEach(a => { const on = a.getAttribute('href') === '#' + e.target.id; a.classList.toggle('active', on); on ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'); });
  }), { rootMargin: '-45% 0px -50% 0px' });
  targets.forEach(t => io.observe(t));
}

// ---------------- 区块介绍（点击编号时显示） ----------------
const BLOCKS = {
  '01': { c: '--elec', name: '配电接入', where: '每站两台箱变（示意）', img: 'cooler_power',
    text: '校园电网经两台箱变接入能源站，给算力舱、水泵和热泵供电。电源点和容量需要与学校后勤核实。',
    stats: (d) => [['新建算力', fmt(d.assumptions.itKW), 'kW'], '位置为示意'] },
  '02': { c: '--violet', name: '算力舱', where: '工博A 350 · B 200 · C 150 kW（情景）', img: 'dc_hp',
    text: '两个 40 尺温水液冷舱。芯片用冷板直接液冷，出水约 45℃，约 90% 的耗电变成可用的热水。',
    stats: (d) => [['平均回收', fmt(d.recoveredKW), 'kW'], '负载 75%（假设）'] },
  '03': { c: '--amber', name: '换热 · 蓄热 · 提温', where: '三座站内 · 工博环线', img: 'tank',
    text: '换热站把芯片回路的热交给校园管网；100 m³ 闭式蓄热罐错开用热高峰；热泵把一部分热水提温到 60℃ 以上。',
    stats: (d) => [['蓄热量', fmt(d.assumptions.storageKWh), 'kWh'], '约 1/3 天回收量'] },
  '04': { c: '--heat', name: '热水预热', where: `${18} 栋友园宿舍 + 二食堂、一食堂`, img: 'sub_dorm',
    text: '每栋楼外墙一台换热机组，即热式预热自来水。分高温段和低温段，饮用水侧不储存温水。',
    stats: (d) => [['住宿人数（约）', fmt(d.assumptions.persons), '人'], ['全年供热', fmt(d.annual.dhw), 'MWh']] },
  '05': { c: '--peach', name: '公共区地暖', where: '二食堂、一食堂 · 接回水管', img: 'canteen',
    text: '宿舍用过的约 33℃ 回水，正好够食堂公共区的低温地暖，只在采暖季运行。',
    stats: (d) => [['采暖面积（约）', fmt(d.assumptions.spaceArea), 'm²'], ['全年供热', fmt(d.annual.byStageMWh.space), 'MWh']] },
  '06': { c: '--green', name: '教学温室', where: '工博A 北侧 · 接回水管', img: 'greenhouse',
    text: '温室只要 20℃ 以上的水，排在最低温的一级，冬天给作物保温。',
    stats: (d) => [['温室面积', fmt(d.assumptions.greenhouseArea), 'm²'], ['全年供热', fmt(d.annual.byStageMWh.greenhouse), 'MWh']] },
  '07': { c: '--sky', name: '干冷器兜底', where: '每站三台 · 按满负荷选型', img: 'cooler_power',
    text: '学期里热量几乎都能用掉；暑假宿舍空了，大部分热靠干冷器排掉，保证芯片一直有散热出路。',
    stats: (d) => [['暑假散排', fmt(d.scen.summerVacation.rejected), 'kWh/日'], ['全年散排', fmt(d.annual.rejectedMWh), 'MWh']] },
  '08': { c: '--heat', name: '跨季节储热', where: '主运动场草坪下 · 钻孔群 + 跑道外储热机房', img: 'btes',
    text: '夏天和暑假用不完的热，不再全靠干冷器排掉，而是灌进运动场草坪下约 100 m 深的钻孔群，把土壤慢慢加热；到冬天再抽出来补采暖缺口。地面上只看得到集分水器井和机房，草坪照常用。',
    stats: (d) => d.system ? [['钻孔 × 100 m', fmt(d.system.holes), '孔'], ['夏季存入', fmt(d.system.base.btesChargeMWh), 'MWh'], ['冬季取出', fmt(d.system.base.btesOutMWh), 'MWh']] : [] },
  '09': { c: '--elec', name: '配电 · 储能 · 光伏', where: '工博A 南侧开闭所 · 各站储能舱 · 屋面与车棚光伏', img: 'a2',
    text: '新建 10 kV 开闭所从校园配电网取电，直埋电缆送到三座站的箱变；每站一个储能舱削峰填谷、断电时保证芯片冷却泵不停；热泵机房、能源管理中心屋面和 B、C 站车棚铺光伏。',
    stats: (d) => d.system ? [['热泵用电', fmt(d.system.base.hpGridMWh), 'MWh/年'], '容量待供电部门核实'] : [] },
  '10': { c: '--peach', name: '热网配套', where: `${3} 座中继泵站 · 定压补水及水处理 · 楼栋热计量`, img: 'pump',
    text: '环线一圈约 2.4 km，每段中点设一座中继泵站补压；工博A 南侧的定压补水装置用软化水给全网补水、稳压；每栋楼的换热小室里装热量表，按用量结算。冬季尖峰由学校既有热源补足（位置待核实）。',
    stats: (d) => [['环线长度', fmt(DATA?.layoutRingKm || 2.4), 'km'], '泵站扬程待水力计算'] },
  '11': { c: '--violet', name: '能源管理中心', where: '工博A 南侧 · 两层玻璃小楼', img: 'emc',
    text: '数字孪生调度：把算力任务和用热放在一起排——冬天多排训练任务、夏天少排或把热存进地下；监控五座站、三座泵站和 58 栋楼的温度、流量与电量。光纤和热网同沟敷设。',
    stats: (d) => d.system ? [['用热覆盖率', `${d.system.base.coverage.newOnly.toFixed(0)}% → ${d.system.base.coverage.withBtes.toFixed(0)}%`, ''], '新建 + 既有 + 储热'] : [] },
};
let DATA = null;                                                    // cascade.json + 派生值

// ---------------- 实时 3D hero ----------------
// 交互按“当前站点”走：点站名标签 → 全站面板（设备、供热的楼、切换站点）；点设备 → 这一站的这台设备；
// 底部色块和编号按当前站点定位，这一站没有的（如 B、C 没有温室）才退回工博A。
const heroEl = $('#top'), sceneEl = $('#scene'), labels = $('#scene-labels'), tip = $('#scene-tip');
const panel = $('#block-panel'), panelBody = $('#panel-body'), heatBtn = $('#heat-toggle');
const KIND = { dorm: '宿舍', canteen: '食堂', sports: '体育中心', teaching: '教学楼 / 图书馆' };
const KIND_COLOR = { dorm: '--heat', canteen: '--peach', sports: '--sky', teaching: '--green' };
const USE = { dorm: '生活热水预热（高温段 + 低温段）', canteen: '热水预热 + 公共区低温地暖', sports: '泳池恒温 + 淋浴热水', teaching: '冬季低温采暖（接回水管）' };
const STATIONS = {
  A: { name: '工博A · 生活区站', short: '工博A', img: 'st_A',
    site: '沿友园北侧的湖岸展开：算力舱、热泵房、蓄热罐顺着湖边排开，干冷器贴着水面一字排开，北面是教学温室；南侧另有 10 kV 开闭所、能源管理中心和定压补水组成的配套区。' },
  B: { name: '工博B · 南区站', short: '工博B', img: 'st_B',
    site: '顺着南区斜路的狭长空地斜向排布：算力舱居中，干冷器排在后排，换热机组在一侧，储能舱和光伏车棚靠路，方便检修车进出。' },
  C: { name: '工博C · 学院区站', short: '工博C', img: 'st_C',
    site: '学院楼群之间、沿主路的空地。学院楼主要是冬季采暖，45℃ 直接够用，所以这一站不设热泵房；车棚屋面铺光伏。' },
  D: { name: '工博D · 济事楼接入站', short: '工博D', img: 'st_D', access: true, src: '济事楼（软件学院）' },
  E: { name: '工博E · 智信馆接入站', short: '工博E', img: 'access', access: true, src: '智信馆（电子与信息工程学院）' },
};
const KIND_STEP = { power: '01', datacenter: '02', exchanger: '03', buffer_tank: '03', heatpump: '03', substation: '04', canteen: '05', greenhouse: '06', cooler: '07',
  btes: '08', bess: '09', switchgear: '09', pv: '09', pumpstation: '10', makeup: '10', emc: '11' };
const KIND_LABEL = { power: '箱变配电', datacenter: '液冷算力舱', exchanger: '换热机组', buffer_tank: '蓄热罐', heatpump: '热泵机房', cooler: '干冷器',
  greenhouse: '教学温室', bess: '储能舱', pv: '光伏车棚', switchgear: '10 kV 开闭所', emc: '能源管理中心', makeup: '定压补水', canteen: '食堂地暖', btes: '跨季节储热', pumpstation: '中继泵站' };
const KIND_TEXT = {
  exchanger: '板式换热器把算力舱的芯片回路和工博环线隔开：两边的水不混，只交换热量，环线出了问题也碰不到芯片。',
  buffer_tank: '约 100 m³ 闭式蓄热罐：夜里算力照常发热、楼里用得少，先存进罐里，早晚洗澡高峰再放出来。',
  heatpump: '热泵把一部分 45℃ 热水再提到 60℃ 以上，给需要更高水温的生活热水和定期消毒用。',
  datacenter: '40 尺温水液冷舱：芯片用冷板直接液冷，出水约 45℃，约 90% 的耗电变成可用的热水。需要选支持冷板液冷的机型。',
  bess: '储能舱：谷电时充、峰电时放；校园停电时保证芯片冷却泵和环线循环泵不停，芯片不会过热。',
  pv: '车棚屋面铺光伏，白天直接给站内水泵、热泵用电，车棚下面照常停车。',
  switchgear: '新建 10 kV 开闭所从校园配电网取电，直埋电缆送到三座站的箱变。电源点和容量待后勤、供电部门核实。',
  makeup: '定压补水装置：用软化水给全网补水、稳压，防止管网结垢和汽化。',
  canteen: '宿舍用过的约 33℃ 回水，正好够食堂公共区的低温地暖，只在采暖季运行。',
};
const ACCESS_TEXT = {
  heatpump: '两台模块式热泵把机房回水（约 25℃）的热提到 45℃，送上工博环线。夏天用不上时，机房照常用自己的冷机。',
  exchanger: '换热机组把热泵出水和工博环线隔开，并装热量表，按送出的热量计量。',
};
const KIND_IMG = { datacenter: 'dc_hp', heatpump: 'dc_hp', exchanger: 'tank', buffer_tank: 'tank', cooler: 'cooler_power', power: 'cooler_power', greenhouse: 'greenhouse',
  bess: 'a2', switchgear: 'a2', makeup: 'a2', emc: 'emc', btes: 'btes', pumpstation: 'pump', canteen: 'canteen' };
const KIND_STATS = { bess: ['削峰填谷', '断电保冷却泵', '容量待供电部门核实'], pv: ['白天自发自用', '车棚下照常停车'], exchanger: ['两侧水不混', '带热量计量'] };
const PUMPS = { P1: '工博环线 A—B 段中点', P2: '工博环线 B—C 段中点', P3: '工博环线 C—A 段中点' };
const EQUIP_ORDER = ['datacenter', 'power', 'exchanger', 'buffer_tank', 'heatpump', 'cooler', 'bess', 'pv', 'greenhouse'];
let api = null, zoomed = null, cur = 'A';

const colorOf = (kind) => BLOCKS[KIND_STEP[kind]]?.c || '--heat';
const imgTag = (name, alt) => (name ? `<img src="/assets/closeups/${name}.png" alt="${alt}" loading="lazy" onerror="this.remove()" />` : '');
// 数字：[标签, 数值, 单位] → 数字卡片；纯文字 → 浅色说明标签
const statsTag = (arr) => {
  if (!arr || !arr.length) return '';
  const nums = arr.filter(Array.isArray), notes = arr.filter(x => !Array.isArray(x));
  return (nums.length ? `<div class="stat-grid n${Math.min(nums.length, 3)}">${nums.map(([l, v, u]) =>
    `<div class="stat"><span>${l}</span><b>${v}${u ? `<small>${u}</small>` : ''}</b></div>`).join('')}</div>` : '')
    + (notes.length ? `<div class="stats">${notes.map(t => `<span>${t}</span>`).join('')}</div>` : '');
};
const crumb = (sid) => (STATIONS[sid] ? `<button type="button" class="p-back" data-go="station:${sid}">← ${STATIONS[sid].name}</button>` : '');
const switcher = (sid) => `<div class="st-switch" role="group" aria-label="切换站点">${Object.keys(STATIONS).map(k =>
  `<button type="button" data-go="station:${k}" class="${k === sid ? 'on' : ''}${STATIONS[k].access ? ' acc' : ''}" aria-pressed="${k === sid}">${STATIONS[k].short.slice(2)}</button>`).join('')}</div>`;
const equipOf = (sid) => {
  const kinds = api ? api.kindsOf(sid) : [];
  const list = EQUIP_ORDER.filter(k => kinds.includes(k));
  if (sid === 'A') list.push('switchgear', 'emc', 'makeup');          // 工博A 南侧配套区
  return list;
};
const equipBtns = (sid, skip) => equipOf(sid).filter(k => k !== skip).map(k =>
  `<button type="button" data-go="kind:${k}:${sid}" style="--c:var(${colorOf(k)})"><i></i>${KIND_LABEL[k]}</button>`).join('');

function setCur(sid) {
  if (!STATIONS[sid]) return;
  cur = sid;
  $$('.station-tag', labels).forEach(t => t.classList.toggle('on', t.dataset.station === sid));
}
function showPanel(html, color, key) {
  panel.style.setProperty('--c', color);
  panelBody.innerHTML = html;
  // 配图放到最上面（站点切换 / 返回按钮下面）当面板的头图
  const img = panelBody.querySelector(':scope > img');
  if (img) {
    const fig = document.createElement('figure'); fig.className = 'p-media'; fig.append(img);
    img.onerror = () => fig.remove();
    const head = panelBody.querySelector(':scope > .st-switch, :scope > .p-back');
    head ? head.after(fig) : panelBody.prepend(fig);
  }
  panelBody.scrollTop = 0;
  panel.hidden = false;
  requestAnimationFrame(() => panel.classList.add('show'));
  zoomed = key; api?.setPanel(true); heroEl.classList.add('panel-open');
  $$('#chips-legend button[data-step]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.step === key)));
}
function closeBlock() {
  if (!zoomed) return;
  zoomed = null; api?.setPanel(false); api?.clearSelect(); heroEl.classList.remove('panel-open');
  panel.classList.remove('show');
  setTimeout(() => { if (!zoomed) panel.hidden = true; }, 500);
  $$('#chips-legend button[data-step]').forEach(b => b.setAttribute('aria-pressed', 'false'));
}

// 全站面板：概况 + 站内设备 + 供热的楼 + 切换站点
function openStation(sid, { focus = true } = {}) {
  const s = STATIONS[sid]; if (!s) return;
  setCur(sid);
  const lay = api?.layout.stations.find(x => x.id === sid);
  const camp = DATA?.campus?.stations?.find(x => x.id === sid);
  const users = (api?.layout.users || []).filter(u => u.station === sid && u.name);
  const sys = DATA?.system;
  let body;
  if (s.access) {
    body = `<span class="tag">既有算力接入 · 候选</span><h3>${s.name}</h3><p class="where">热源：${s.src} 机房 / GPU 实验室（待核实）</p>`
      + '<p>学校已经在跑的算力，热量大多被空调和冷水机组白白排掉。接入站把机房回水（约 25℃）的热用两台模块式热泵提到 45℃，送上工博环线；只在冬季缺热时开。</p>'
      + statsTag(sys ? [['算力电功率（假设）', fmt(sys.existingKW / 2), 'kW'], ['D+E 冬季补热', fmt(sys.base.existingUsedMWh), 'MWh/年']] : []);
  } else {
    body = `<span class="tag">新建能源站</span><h3>${s.name}</h3><p class="where">${lay?.load || ''}</p><p>${s.site}</p>`
      + statsTag(camp ? [['IT 负载', fmt(camp.itKW), 'kW'], ['供热楼栋', fmt(camp.buildings), '栋'], ['回收热（约）', fmt(camp.itKW * 0.75 * 0.9), 'kW']] : []);
  }
  const eq = equipBtns(sid);
  const userHtml = users.length ? `<p class="sub">供热的楼 · ${users.length} 栋</p><div class="p-users">${users.slice(0, 12).map(u =>
    `<button type="button" data-go="user" data-id="${u.id}">${u.name}</button>`).join('')}${users.length > 12 ? `<span>等 ${users.length} 栋</span>` : ''}</div>` : '';
  showPanel(switcher(sid) + body + (eq ? `<p class="sub">站内设备 · 点一下飞过去</p><div class="p-equip">${eq}</div>` : '') + userHtml
    + imgTag(s.img, `${s.name}的细节渲染`), s.access ? 'var(--violet)' : 'var(--heat)', 'station:' + sid);
  if (focus) api?.focusStation(sid);
}

// 某一站的某一台设备
function openKind(kind, sid, { focus = true } = {}) {
  const step = KIND_STEP[kind], info = BLOCKS[step]; if (!info) return;
  const s = STATIONS[sid];
  if (s) setCur(sid);
  const camp = DATA?.campus?.stations?.find(x => x.id === sid);
  let stats = KIND_STATS[kind] || (DATA ? info.stats(DATA) : []);
  if (kind === 'datacenter' && camp) stats = [['IT 负载', fmt(camp.itKW), 'kW'], ['回收热（约）', fmt(camp.itKW * 0.75 * 0.9), 'kW'], '负载 75%（假设）'];
  const text = (s?.access && ACCESS_TEXT[kind]) || KIND_TEXT[kind] || info.text;
  const others = s ? equipBtns(sid, kind) : '';
  showPanel(crumb(sid)
    + `<span class="tag">${step}${s ? ' · ' + s.short : ''}</span><h3>${KIND_LABEL[kind] || info.name}</h3><p class="where">${s ? s.name : info.where}</p><p>${text}</p>`
    + statsTag(stats) + (others ? `<p class="sub">同站其他设备</p><div class="p-equip">${others}</div>` : '')
    + imgTag((['bess', 'pv'].includes(kind) && sid !== 'A' ? s?.img : null) || (s?.access ? s.img : null) || KIND_IMG[kind] || info.img, `${KIND_LABEL[kind] || info.name}的细节渲染`), `var(${info.c})`, step);
  if (focus) api?.focusKind(kind, sid);
}

// 底部色块 / 编号：按当前站点打开；这一站没有就退回工博A
const STEP_MAIN = { '01': ['power'], '02': ['datacenter'], '03': ['buffer_tank', 'heatpump', 'exchanger'], '06': ['greenhouse'], '07': ['cooler'] };
function openBlock(step, sid = cur, { focus = true } = {}) {
  if (STEP_MAIN[step]) {
    let s = sid, k = STEP_MAIN[step].find(x => api?.kindsOf(s).includes(x));
    if (!k) { s = 'A'; k = STEP_MAIN[step][0]; }
    return openKind(k, s, { focus });
  }
  const info = BLOCKS[step]; if (!info) return;
  const scoped = ['04', '05', '09'].includes(step);
  let s = scoped ? sid : null;
  if (scoped && api && !api.hasStep(step, s)) s = 'A';
  if (s) setCur(s);
  const where = step === '04' && s ? `${STATIONS[s].name} 供热的宿舍 · 离站最近的一栋` : step === '05' && s ? `${STATIONS[s].name} 供热的食堂` : step === '09' && s ? `${STATIONS[s].name} · 储能与光伏` : info.where;
  showPanel(crumb(s) + `<span class="tag">${step}${s ? ' · ' + STATIONS[s].short : ''}</span><h3>${info.name}</h3><p class="where">${where}</p><p>${info.text}</p>`
    + statsTag(DATA ? info.stats(DATA) : []) + imgTag(info.img, `${info.name}的细节渲染`), `var(${info.c})`, step);
  if (focus) api?.focusStep(step, s || 'A');
}
function openInfra(key, { focus = true } = {}) {
  if (key === 'btes') return openBlock('08', cur, { focus });
  if (key === 'emc' || key === 'switchgear') return openKind(key, 'A', { focus });
  const info = BLOCKS['10'];
  showPanel(`<span class="tag">10 · 热网</span><h3>中继泵站 ${key}</h3><p class="where">${PUMPS[key] || ''}</p>`
    + '<p>环线一圈约 2.4 km，单靠站里的循环泵压头不够：每段中点设一座半地下泵站补压，地面只露出一个小泵房和检修井。三座泵站和五座站一起由能源管理中心调度。</p>'
    + statsTag(['扬程待水力计算', '变频，一用一备']) + imgTag('pump', '中继泵站的细节渲染'), `var(${info.c})`, '10');
  if (focus) api?.focusInfra(key);
}
function openUser(u, { focus = false } = {}) {
  const k = u.hc_user, st = STATIONS[u.hc_station];
  if (st) setCur(u.hc_station);
  if (focus) api?.focusUser(u.hc_id);
  showPanel(crumb(u.hc_station) + `<span class="tag">${KIND[k] || '建筑'}</span><h3>${u.hc_name || '未命名建筑'}</h3><p class="where">${st ? st.name + ' 供热' : ''}</p>`
    + (u._kiosk ? '<p>你点到的是这栋楼外墙的换热小室：一台板换 + 一块热量表，经支线接到工博环线。</p>' : '')
    + `<dl><dt>用热方式</dt><dd>${USE[k] || ''}</dd><dt>建筑面积</dt><dd>约 ${fmt(u.hc_gfa)} m²（OSM 估算）</dd>`
    + `<dt>沿路距能源站</dt><dd>约 ${fmt(u.hc_road)} m</dd></dl>`
    + (u._kiosk ? '' : '<p>楼外墙一台换热机组，经支线接到校园管网；数字为情景估算，待后勤数据校准。</p>')
    + (st ? `<button type="button" class="p-go" data-go="station:${u.hc_station}">看 ${st.short} 全站 →</button>` : '')
    + imgTag(u._kiosk || k === 'dorm' ? 'sub_dorm' : k === 'canteen' ? 'canteen' : '', '楼栋换热小室的细节渲染'), `var(${KIND_COLOR[k] || '--heat'})`, 'user:' + u.hc_id);
}
const onPick = (ud) => {
  if (ud.hc_kind === 'user') return openUser(ud);
  if (ud.hc_kind === 'pumpstation') return openInfra(ud.hc_infra || 'P1', { focus: false });
  if (STATIONS[ud.hc_station]) return openKind(ud.hc_kind, ud.hc_station, { focus: false });
  openBlock(KIND_STEP[ud.hc_kind] || ud.hc_step, cur, { focus: false });
};
const onHover = (ud, e) => {
  if (!ud) { tip.hidden = true; return; }
  const r = sceneEl.getBoundingClientRect();
  tip.textContent = ud.hc_kind === 'user' ? `${ud.hc_name || '建筑'} · ${KIND[ud.hc_user] || ''}`
    : ud.hc_kind === 'substation' ? '楼栋换热小室'
    : (KIND_LABEL[ud.hc_kind] || BLOCKS[KIND_STEP[ud.hc_kind]]?.name || ud.hc_kind) + (STATIONS[ud.hc_station] ? ` · ${STATIONS[ud.hc_station].short}` : '');
  tip.style.left = (e.clientX - r.left) + 'px'; tip.style.top = (e.clientY - r.top) + 'px'; tip.hidden = false;
};
function setHeat(on) { api?.setHeat(on); heatBtn.setAttribute('aria-pressed', String(on)); }

panelBody.addEventListener('click', (e) => {
  const b = e.target.closest('[data-go]'); if (!b) return;
  const [t, a, c] = b.dataset.go.split(':');
  if (t === 'station') openStation(a);
  else if (t === 'kind') openKind(a, c);
  else if (t === 'user') { const ud = api?.focusUser(b.dataset.id); if (ud) openUser(ud); }
});
$('#chips-legend').addEventListener('click', (e) => { const b = e.target.closest('button[data-step]'); if (b) zoomed === b.dataset.step ? closeBlock() : openBlock(b.dataset.step); });
labels.addEventListener('click', (e) => { const b = e.target.closest('button[data-step]'); if (b) openBlock(b.dataset.step); });
$('#panel-close').addEventListener('click', closeBlock);
addEventListener('keydown', (e) => { if (e.key === 'Escape') closeBlock(); });
heatBtn.addEventListener('click', () => setHeat(heatBtn.getAttribute('aria-pressed') !== 'true'));
$('#view-home').addEventListener('click', () => { closeBlock(); cur === 'A' ? api?.home() : api?.focusStation(cur); });
$('#view-campus').addEventListener('click', () => { closeBlock(); api?.campus(); });
sceneEl.addEventListener('pointerdown', () => heroEl.classList.add('touched'), { once: true });

import('./hero3d.js').then(({ createHero3D }) => createHero3D(sceneEl, {
  onPick, onHover, onProgress: (p) => { $('#scene-bar').style.width = Math.round(p * 100) + '%'; },
})).then((a) => {
  api = a;
  $('#scene-loading').hidden = true; labels.hidden = false;
  const steps = $$('button[data-step]', labels), tags = $$('.station-tag', labels);
  tags.forEach(t => { t.setAttribute('role', 'button'); t.tabIndex = 0; });
  tags.forEach(t => t.addEventListener('click', () => openStation(t.dataset.station)));
  tags.forEach(t => t.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openStation(t.dataset.station); } }));
  setCur('A');
  const INFRA_TAGS = [['btes', '跨季节储热'], ['emc', '能源管理中心'], ['switchgear', '10 kV 开闭所'], ['P1', '中继泵站 P1'], ['P2', '中继泵站 P2'], ['P3', '中继泵站 P3']];
  const infraTags = INFRA_TAGS.map(([key, text]) => { const b = document.createElement('button'); b.type = 'button'; b.className = 'infra-tag'; b.textContent = text; b.dataset.infra = key; b.addEventListener('click', (e) => { e.stopPropagation(); openInfra(key); }); labels.appendChild(b); return b; });
  api.onFrame(() => {
    for (const b of steps) {
      const p = api.stepScreen(b.dataset.step, cur);
      b.classList.toggle('off', !p || !p.visible || Boolean(zoomed));
      if (p) b.style.transform = `translate(${p.x}px, ${p.y}px)`;
    }
    for (const t of infraTags) {
      const p = api.infraScreen(t.dataset.infra);
      t.classList.toggle('off', !p || !p.visible || Boolean(zoomed));
      if (p) t.style.transform = `translate(${p.x}px, ${p.y}px) translateX(-50%)`;
    }
    for (const t of tags) {
      const p = api.stationScreen(t.dataset.station);
      t.classList.toggle('off', !p || !p.visible);
      if (p) t.style.transform = `translate(${p.x}px, ${p.y}px) translateX(-50%)`;
    }
  });
  let seen = false;
  try { seen = sessionStorage.getItem('heatcore-intro3d') === '1'; } catch { seen = false; }
  const play = !reduce && !seen;
  api.intro(play);
  try { sessionStorage.setItem('heatcore-intro3d', '1'); } catch { /* 隐私模式下不记 */ }
  setTimeout(() => setHeat(true), play ? 5000 : 400);              // 推镜结束后，余热从能源站向外点亮
}).catch((err) => {
  console.warn('3D 载入失败，改用静态图', err);
  $('#scene-loading').hidden = true; $('#scene-fallback').hidden = false;
  $('.hero-tools').hidden = true; $('#stage-hint').hidden = true;
});

// ---------------- 原理区块：平面图 + 测算数字 ----------------
const planBox = $('#plan'), steps = $('#steps');
function linkPlan(svg) {
  planBox.innerHTML = svg;
  const els = $$('[data-step]', planBox), items = $$('li[data-step]', steps);
  const set = (step) => {
    planBox.classList.toggle('has-active', Boolean(step));
    els.forEach(el => el.classList.toggle('is-on', Boolean(step) && el.dataset.step.split(' ').includes(step)));
    items.forEach(li => li.classList.toggle('is-on', li.dataset.step === step));
  };
  items.forEach(li => {
    li.addEventListener('mouseenter', () => set(li.dataset.step));
    li.addEventListener('focus', () => set(li.dataset.step));
    li.addEventListener('mouseleave', () => set(null));
    li.addEventListener('blur', () => set(null));
  });
  els.forEach(el => {
    el.addEventListener('mouseenter', () => set(el.dataset.step.split(' ')[0]));
    el.addEventListener('mouseleave', () => set(null));
  });
}
function fillNumbers(c) {
  const scen = Object.fromEntries(c.scenarios.map(s => [s.id, s]));
  const annual = { ...c.annual, dhw: (c.annual.byStageMWh.dhwHigh || 0) + (c.annual.byStageMWh.dhwLow || 0) };
  DATA = { ...c, scen, annual };
  $$('[data-num]').forEach(el => {
    const v = el.dataset.num.split('.').reduce((o, k) => (o == null ? o : o[k]), DATA);
    if (typeof v !== 'number') return;
    const dec = Number(el.dataset.dec || 0);
    el.textContent = dec ? v.toFixed(dec) : fmt(v);
  });
  $$('[data-w]').forEach(el => { const v = el.dataset.w.split('.').reduce((o, k) => (o == null ? o : o[k]), DATA); if (typeof v === 'number') el.style.setProperty('--w', v + '%'); });
  const w = scen.winterTerm, bar = $('#cascade-bar');
  if (bar && w) {
    const colors = { dhwHigh: 'var(--heat)', space: 'var(--peach)', greenhouse: 'var(--green)', dhwLow: 'color-mix(in srgb, var(--heat) 55%, var(--water))' };
    const segs = w.stages.filter(s => s.used > 1).map(s =>
      `<div class="cascade-seg" style="--w:${Math.max(2, s.inC - s.outC)};--seg:${colors[s.id]}"><span class="t">${s.inC}℃</span>`
      + `<b>${s.name}</b><small>${s.inC}→${s.outC}℃ · ${fmt(s.used)} kWh</small></div>`);
    segs.push(`<div class="cascade-seg cool" style="--w:3"><span class="t">${w.returnC}℃</span><b>干冷器</b>`
      + `<small>${w.rejected > 1 ? fmt(w.rejected) + ' kWh' : '这天不用开'}</small></div>`);
    bar.innerHTML = segs.join('');
  }
  const tb = $('#season-table tbody'), tf = $('#season-table tfoot');
  if (tb) {
    const pct = (u) => `${u.toFixed(1)}%<span class="bar"><i style="width:${u}%"></i></span>`;
    tb.innerHTML = c.scenarios.map(s => `<tr class="${s.utilization < 50 ? 'warn' : ''}"><td>${s.label}</td><td>${fmt(s.recovered)}</td>`
      + `<td>${fmt(s.used)}</td><td>${pct(s.utilization)}</td><td>${fmt(s.loss)}</td><td>${fmt(s.rejected)}</td><td>${fmt(s.deficit)}</td></tr>`).join('');
    const y = c.annual;
    tf.innerHTML = `<tr><td>全年（MWh）</td><td>${fmt(y.recoveredMWh)}</td><td>${fmt(y.usedMWh)}</td><td>${pct(y.utilization)}</td>`
      + `<td>${fmt(y.lossMWh)}</td><td>${fmt(y.rejectedMWh)}</td><td>${fmt(y.deficitMWh)}</td></tr>`;
  }
  renderScenes(); renderBenefits();
}
// ---------------- 场景：一年五种工况，热分给了谁 ----------------
const FLOW = [
  { key: 'dhw', name: '热水预热', c: 'var(--heat)', step: '04', img: 'sub_dorm', title: '宿舍和食堂的热水',
    text: '每栋楼外墙一台换热机组，先把自来水预热，再交给楼里的热水设备。' },
  { key: 'space', name: '采暖 · 泳池', c: 'var(--peach)', step: '05', img: 'canteen', title: '教学楼采暖、泳池、食堂地暖',
    text: '热水用过的约 33℃ 回水，正好够低温采暖和泳池恒温。' },
  { key: 'greenhouse', name: '温室', c: 'var(--green)', step: '06', img: 'greenhouse', title: '教学温室',
    text: '最末一级，20℃ 以上的水就够给作物保温。' },
  { key: 'rejected', name: '干冷器散排', c: 'var(--sky)', step: '07', img: 'cooler_power', title: '干冷器兜底',
    text: '用不完的热排到空气里，保证芯片一直有散热出路。这部分不算收益。' },
];
const NOTES = {
  winterTerm: (s) => `冬天什么都缺热：回收的热几乎全用掉，一天还差 ${fmt(s.deficit)} kWh 靠学校既有热源补——这就是接入既有算力、海光集群的意义。`,
  winterVacation: (s) => `寒假宿舍人少，热水用得少，采暖还在，有 ${fmt(s.rejected)} kWh 只能排掉。`,
  shoulderTerm: (s) => `春秋学期最均衡：热水和采暖都要，利用率 ${s.utilization.toFixed(0)}%，几乎不用开干冷器。`,
  summerTerm: (s) => `夏季学期没有采暖，但洗澡、食堂、泳池都在，热依然够用，利用率 ${s.utilization.toFixed(0)}%。`,
  summerVacation: (s) => `暑假宿舍空了，${fmt(s.rejected)} kWh 只能由干冷器排掉——跨季节储热要做的，就是把这部分存进运动场下面，留到冬天用。`,
};
let sceneId = 'winterTerm';
function renderScenes() {
  const tabs = $('#scene-tabs'); if (!tabs || !DATA) return;
  const list = DATA.scenarios;
  tabs.innerHTML = list.map(s => `<button type="button" role="tab" data-id="${s.id}" aria-selected="${s.id === sceneId}">${s.label}</button>`).join('');
  const s = list.find(x => x.id === sceneId) || list[0];
  const st = Object.fromEntries(s.stages.map(x => [x.id, x]));
  const val = { dhw: (st.dhwHigh?.used || 0) + (st.dhwLow?.used || 0), space: st.space?.used || 0, greenhouse: st.greenhouse?.used || 0, rejected: s.rejected };
  const dem = { dhw: (st.dhwHigh?.demand || 0) + (st.dhwLow?.demand || 0), space: st.space?.demand || 0, greenhouse: st.greenhouse?.demand || 0 };
  const parts = [...FLOW.slice(0, 3).map(f => ({ ...f, v: val[f.key] })), { key: 'loss', name: '管损', c: 'color-mix(in srgb, var(--ink) 18%, #fff)', v: s.loss }, { ...FLOW[3], v: val.rejected }];
  $('#flow-rec').textContent = fmt(s.recovered);
  $('#flow-util').textContent = `用掉 ${s.utilization.toFixed(0)}%`;
  $('#flow-bar').innerHTML = parts.filter(p => p.v > 0.5).map(p => `<i style="--w:${p.v / s.recovered * 100}%;--c:${p.c}" title="${p.name} ${fmt(p.v)} kWh"></i>`).join('');
  $('#flow-legend').innerHTML = parts.map(p => `<li class="${p.v > 0.5 ? '' : 'zero'}"><i style="--c:${p.c}"></i>${p.name}<b>${fmt(p.v)}</b></li>`).join('');
  $('#flow-note').textContent = NOTES[s.id] ? NOTES[s.id](s) : '';
  $('#scene-cards').innerHTML = FLOW.map(f => {
    const v = val[f.key], d = dem[f.key];
    const meter = f.key === 'rejected' ? `<span class="m">占回收 <b>${(v / s.recovered * 100).toFixed(0)}%</b></span>`
      : `<span class="m">满足需求 <b>${d > 0.5 ? Math.min(100, v / d * 100).toFixed(0) + '%' : '—'}</b></span>`;
    return `<article class="scene-card${v > 0.5 ? '' : ' idle'}" style="--c:${f.c}"><img src="/assets/closeups/${f.img}.png" alt="${f.title}" loading="lazy" />`
      + `<div><p class="t">${f.name}</p><h3>${f.title}</h3><p class="v"><b>${fmt(v)}</b> kWh/日 ${meter}</p><p>${f.text}</p>`
      + `<button type="button" class="see" data-step="${f.step}">在 3D 里看 →</button></div></article>`;
  }).join('');
}
$('#scene-tabs')?.addEventListener('click', (e) => { const b = e.target.closest('button[data-id]'); if (b) { sceneId = b.dataset.id; renderScenes(); } });
$('#scene-cards')?.addEventListener('click', (e) => {
  const b = e.target.closest('button[data-step]'); if (!b) return;
  heroEl.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth' });
  setTimeout(() => openBlock(b.dataset.step), reduce ? 0 : 650);
});
// 收益对照：两条横向堆叠条，按传统做法合计归一
function renderBenefits() {
  const b = DATA?.benefits; if (!b || !$('#bn-legacy')) return;
  const T = b.legacyTotalMWh, seg = (v, c, t) => `<i style="--w:${v / T * 100}%;--c:${c}" title="${t} ${fmt(v)} MWh">${v / T > 0.07 ? `<span>${fmt(v)}</span>` : ''}</i>`;
  $('#bn-legacy').innerHTML = seg(b.itMWh, 'var(--violet)', '算力用电') + seg(b.legacyCoolingMWh, 'var(--sky)', '机房冷却') + seg(b.legacyHeatMWh, 'var(--peach)', '另外供热');
  $('#bn-module').innerHTML = seg(b.itMWh, 'var(--violet)', '算力用电') + seg(b.auxMWh, 'var(--sky)', '泵和干冷器')
    + `<em style="--w:${b.newSaveMWh / T * 100}%">省 ${fmt(b.newSaveMWh)}</em>`;
}

if (planBox && steps) {
  getText('/assets/principle/plan.svg').then(linkPlan)
    .catch(() => { planBox.innerHTML = '<p class="plan-missing">平面图未生成（scripts/build_principle_plan.py）</p>'; });
}
getJSON('/assets/principle/cascade.json').then(fillNumbers).catch(() => {
  const t = $('#season-table tbody');
  if (t) t.innerHTML = '<tr><td colspan="7">测算数据未生成（node scripts/build_principle_numbers.mjs）</td></tr>';
});
