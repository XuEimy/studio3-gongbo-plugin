"""Mac 项目目录运行：面板排版——头图置顶、标签单独一行、数字改成卡片、说明文字改成浅色标签、去掉横向滚动条。"""
p = 'src/home.js'; s = open(p, encoding='utf-8').read()
R = [
    ("[`IT <b>${fmt(d.assumptions.itKW)}</b> kW`, ", "[['新建算力', fmt(d.assumptions.itKW), 'kW'], "),
    ("[`平均回收 <b>${fmt(d.recoveredKW)}</b> kW`, ", "[['平均回收', fmt(d.recoveredKW), 'kW'], "),
    ("[`蓄热 <b>${fmt(d.assumptions.storageKWh)}</b> kWh`, ", "[['蓄热量', fmt(d.assumptions.storageKWh), 'kWh'], "),
    ("[`约 <b>${fmt(d.assumptions.persons)}</b> 人`, `全年 <b>${fmt(d.annual.dhw)}</b> MWh`]",
     "[['住宿人数', '约 ' + fmt(d.assumptions.persons), '人'], ['全年供热', fmt(d.annual.dhw), 'MWh']]"),
    ("[`约 <b>${fmt(d.assumptions.spaceArea)}</b> m²`, `全年 <b>${fmt(d.annual.byStageMWh.space)}</b> MWh`]",
     "[['采暖面积', '约 ' + fmt(d.assumptions.spaceArea), 'm²'], ['全年供热', fmt(d.annual.byStageMWh.space), 'MWh']]"),
    ("[`<b>${fmt(d.assumptions.greenhouseArea)}</b> m²`, `全年 <b>${fmt(d.annual.byStageMWh.greenhouse)}</b> MWh`]",
     "[['温室面积', fmt(d.assumptions.greenhouseArea), 'm²'], ['全年供热', fmt(d.annual.byStageMWh.greenhouse), 'MWh']]"),
    ("[`暑假散排 <b>${fmt(d.scen.summerVacation.rejected)}</b> kWh/日`, `全年 <b>${fmt(d.annual.rejectedMWh)}</b> MWh`]",
     "[['暑假散排', fmt(d.scen.summerVacation.rejected), 'kWh/日'], ['全年散排', fmt(d.annual.rejectedMWh), 'MWh']]"),
    ("[`<b>${fmt(d.system.holes)}</b> 孔 × 100 m`, `夏存 <b>${fmt(d.system.base.btesChargeMWh)}</b> MWh · 冬取 <b>${fmt(d.system.base.btesOutMWh)}</b> MWh`]",
     "[['钻孔 × 100 m', fmt(d.system.holes), '孔'], ['夏季存入', fmt(d.system.base.btesChargeMWh), 'MWh'], ['冬季取出', fmt(d.system.base.btesOutMWh), 'MWh']]"),
    ("[`热泵用电 <b>${fmt(d.system.base.hpGridMWh)}</b> MWh/年`, ", "[['热泵用电', fmt(d.system.base.hpGridMWh), 'MWh/年'], "),
    ("[`环线 <b>${fmt(DATA?.layoutRingKm || 2.4)}</b> km`, ", "[['环线长度', fmt(DATA?.layoutRingKm || 2.4), 'km'], "),
    ("[`覆盖率 <b>${d.system.base.coverage.newOnly.toFixed(0)}% → ${d.system.base.coverage.withBtes.toFixed(0)}%</b>`, ",
     "[['用热覆盖率', `${d.system.base.coverage.newOnly.toFixed(0)}% → ${d.system.base.coverage.withBtes.toFixed(0)}%`, ''], "),
    ("[`假设 <b>${fmt(sys.existingKW / 2)}</b> kW 电功率`, `D+E 冬季补热 <b>${fmt(sys.base.existingUsedMWh)}</b> MWh/年`]",
     "[['算力电功率（假设）', fmt(sys.existingKW / 2), 'kW'], ['D+E 冬季补热', fmt(sys.base.existingUsedMWh), 'MWh/年']]"),
    ("[`IT <b>${fmt(camp.itKW)}</b> kW`, `接 <b>${fmt(camp.buildings)}</b> 栋楼`, `回收约 <b>${fmt(camp.itKW * 0.75 * 0.9)}</b> kW`]",
     "[['IT 负载', fmt(camp.itKW), 'kW'], ['供热楼栋', fmt(camp.buildings), '栋'], ['回收热', '约 ' + fmt(camp.itKW * 0.75 * 0.9), 'kW']]"),
    ("[`IT <b>${fmt(camp.itKW)}</b> kW`, `回收约 <b>${fmt(camp.itKW * 0.75 * 0.9)}</b> kW`, ",
     "[['IT 负载', fmt(camp.itKW), 'kW'], ['回收热', '约 ' + fmt(camp.itKW * 0.75 * 0.9), 'kW'], "),
    ("const statsTag = (arr) => (arr && arr.length ? `<div class=\"stats\">${arr.map(t => `<span>${t}</span>`).join('')}</div>` : '');",
     """// 数字：[标签, 数值, 单位] → 数字卡片；纯文字 → 浅色说明标签
const statsTag = (arr) => {
  if (!arr || !arr.length) return '';
  const nums = arr.filter(Array.isArray), notes = arr.filter(x => !Array.isArray(x));
  return (nums.length ? `<div class="stat-grid n${Math.min(nums.length, 3)}">${nums.map(([l, v, u]) =>
    `<div class="stat"><span>${l}</span><b>${v}${u ? `<small>${u}</small>` : ''}</b></div>`).join('')}</div>` : '')
    + (notes.length ? `<div class="stats">${notes.map(t => `<span>${t}</span>`).join('')}</div>` : '');
};"""),
    ("""  panelBody.innerHTML = html;
  panelBody.scrollTop = 0;""", """  panelBody.innerHTML = html;
  // 配图放到最上面（站点切换 / 返回按钮下面）当面板的头图
  const img = panelBody.querySelector(':scope > img');
  if (img) {
    const fig = document.createElement('figure'); fig.className = 'p-media'; fig.append(img);
    img.onerror = () => fig.remove();
    const head = panelBody.querySelector(':scope > .st-switch, :scope > .p-back');
    head ? head.after(fig) : panelBody.prepend(fig);
  }
  panelBody.scrollTop = 0;"""),
]
for a, b in R:
    assert s.count(a) == 1, a[:70]
    s = s.replace(a, b)
open(p, 'w', encoding='utf-8').write(s)

c = open('src/home.css', encoding='utf-8').read()
c += """
/* ---------- 面板排版：头图 → 标签 → 标题 → 说明 → 数字卡片 → 设备 ---------- */
.hero3d .panel-body { overflow-x: hidden; }
.panel-body .p-media { margin: 0 0 18px; aspect-ratio: 16 / 9; border-radius: 14px; overflow: hidden; background: var(--surface); box-shadow: 0 1px 0 rgba(17, 18, 20, .04), 0 8px 24px rgba(17, 18, 20, .08); }
.panel-body .p-media img { width: 100%; height: 100%; object-fit: cover; border-radius: 0; }
.panel-body .st-switch, .panel-body .p-back { margin-bottom: 14px; }
.panel-body .tag { display: flex; margin: 0; }
.panel-body h3 { margin: 6px 0 4px; }
.panel-body .where { margin: 0 0 12px; line-height: 1.5; }
.panel-body > p:not(.where):not(.sub) { line-height: 1.7; }
.panel-body .stat-grid { display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); gap: 1px; margin: 0 0 12px; border-radius: 14px; overflow: hidden;
  background: color-mix(in srgb, var(--c) 20%, #fff); border: 1px solid color-mix(in srgb, var(--c) 20%, #fff); }
.panel-body .stat-grid.n1 { --n: 1; } .panel-body .stat-grid.n2 { --n: 2; } .panel-body .stat-grid.n3 { --n: 3; }
.panel-body .stat { display: flex; flex-direction: column; gap: 3px; min-width: 0; padding: 10px 12px 11px; background: color-mix(in srgb, var(--c) 6%, #fff); }
.panel-body .stat span { overflow: hidden; font-size: 11.5px; color: var(--ink-3); white-space: nowrap; text-overflow: ellipsis; }
.panel-body .stat b { font: 600 19px/1.2 var(--font-mono); letter-spacing: -.02em; color: color-mix(in srgb, var(--c) 72%, #000); font-variant-numeric: tabular-nums; white-space: nowrap; }
.panel-body .stat b small { margin-left: 4px; font-size: 11px; font-weight: 500; letter-spacing: 0; color: var(--ink-2); }
.panel-body .stats { gap: 6px; margin-bottom: 16px; }
.panel-body .stats span { padding: 4px 10px; background: transparent; border: 1px solid var(--line); font-family: inherit; font-size: 12px; color: var(--ink-3); }
.panel-body .stat-grid + .stats { margin-top: -2px; }
.panel-body .sub { margin: 4px 0 8px; }
@media (max-width: 1000px) {
  .panel-body .p-media { display: none; }
  .panel-body .stat { padding: 8px 10px; }
  .panel-body .stat b { font-size: 16px; }
}
@media (max-width: 560px) {
  .panel-body .stats { display: none; }
  .panel-body .stat-grid { margin-bottom: 10px; }
}
"""
open('src/home.css', 'w', encoding='utf-8').write(c)
print('panel layout ok')
