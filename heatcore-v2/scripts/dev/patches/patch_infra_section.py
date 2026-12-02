"""Mac 项目目录运行：原理区块后加“基础设施全景”区块 + 导航入口 + 样式。"""
p = 'home.html'; s = open(p, encoding='utf-8').read()
SECTION = '''
      <section class="infra" id="infra" aria-labelledby="infra-title">
        <div class="infra-head">
          <p class="eyebrow"><span class="dot"></span>基础设施全景</p>
          <h2 id="infra-title">不只是三座站，是一整套校园能源基础设施。</h2>
          <p class="lead">从电进来、算力发热、热进管网、存进地下，到楼里用掉、全网调度，六层设施一起搭。点 3D 模型里的设施或标签可以看细节。</p>
        </div>
        <div class="infra-grid">
          <article class="layer" style="--c: var(--elec)"><span class="no">电</span><h3>配电 · 储能 · 光伏</h3>
            <ul><li>10 kV 开闭所（工博A 南侧，新建）<i>已建模</i></li><li>各站箱变、直埋电缆<i>已建模</i></li><li>储能舱 ×3：削峰填谷、断电保冷却泵<i>已建模</i></li><li>热泵房 / 管理中心屋面、B·C 车棚光伏<i>已建模</i></li></ul></article>
          <article class="layer" style="--c: var(--violet)"><span class="no">算</span><h3>算力热源</h3>
            <ul><li>工博A / B / C 新建液冷舱，合计 <b data-num="system.itKW">700</b> kW<i>已建模</i></li><li>工博D 济事楼、工博E 智信馆：既有机房余热 + 热泵接入<i class="cand">候选 · 待核实</i></li><li>海光千卡工科智算集群（约 <b data-num="system.hygonKW">500</b> kW）<i class="cand">情景 · 位置未公开</i></li></ul></article>
          <article class="layer" style="--c: var(--heat)"><span class="no">储</span><h3>日调节 + 跨季节储热</h3>
            <ul><li>每站闭式蓄热罐：错开早晚用热高峰<i>已建模</i></li><li>主运动场草坪下 <b data-num="system.holes">198</b> 孔 × 100 m 钻孔群：夏存冬取<i>已建模</i></li><li>夏存 <b data-num="system.base.btesChargeMWh">433</b> MWh · 冬取 <b data-num="system.base.btesOutMWh">238</b> MWh<i class="cand">情景估算</i></li></ul></article>
          <article class="layer" style="--c: var(--peach)"><span class="no">网</span><h3>热网</h3>
            <ul><li>工博环线 + 支线，全部直埋，地面只有井盖<i>已建模</i></li><li>中继泵站 ×<b data-num="system.pumps">3</b>（每段环线中点）<i>已建模</i></li><li>定压补水 + 软化水处理（工博A 南侧）<i>已建模</i></li><li>冬季尖峰接学校既有热源<i class="cand">位置待核实</i></li></ul></article>
          <article class="layer" style="--c: var(--green)"><span class="no">用</span><h3>用户端</h3>
            <ul><li><b data-num="assumptions.buildings">58</b> 栋楼各一台换热小室（含热量表）<i>已建模</i></li><li>宿舍 / 食堂热水、教学楼与风洞中心采暖、泳池、温室<i>已建模</i></li></ul></article>
          <article class="layer" style="--c: var(--ink)"><span class="no">管</span><h3>运维与调度</h3>
            <ul><li>能源管理中心：数字孪生，把算力任务和用热一起排<i>已建模</i></li><li>光纤与热网同沟，60 m 一个手孔<i>已建模</i></li></ul></article>
        </div>
        <div class="infra-cover">
          <h3>每加一层设施，校园全年用热能被覆盖多少</h3>
          <div class="cover-rows">
            <div class="cover-row"><span>新建三站</span><i style="--w: 17.9%" data-w="system.base.coverage.newOnly"></i><b><span data-num="system.base.coverage.newOnly" data-dec="0">18</span>%</b></div>
            <div class="cover-row"><span>+ 既有算力接入（D、E）</span><i style="--w: 30.2%" data-w="system.base.coverage.withExisting"></i><b><span data-num="system.base.coverage.withExisting" data-dec="0">30</span>%</b></div>
            <div class="cover-row"><span>+ 跨季节储热</span><i style="--w: 31.5%" data-w="system.base.coverage.withBtes"></i><b><span data-num="system.base.coverage.withBtes" data-dec="0">32</span>%</b></div>
            <div class="cover-row hygon"><span>+ 海光集群（情景）</span><i style="--w: 49%" data-w="system.hygon.coverage.withBtes"></i><b><span data-num="system.hygon.coverage.withBtes" data-dec="0">49</span>%</b></div>
          </div>
          <p class="assume">新建算力的热，全年利用率从 <b data-num="system.base.utilization.newOnly" data-dec="0">76</b>% 提到 <b data-num="system.base.utilization.withBtes" data-dec="0">82</b>%（夏天的余热存进地下）。既有算力按 2 × 150 kW、热泵 COP 4，只在缺热时计入；储热按每米 40 W 充热、跨季回收 55%。全部是情景假设，待后勤、信息化办公室数据校准。数字由 src/cascade.js（campusSystem）生成。</p>
        </div>
      </section>
'''
if 'id="infra"' not in s:
    i = s.index('</section>', s.index('id="principle"')) + len('</section>')
    s = s[:i] + '\n' + SECTION + s[i:]
    s = s.replace('          <a href="#principle">原理</a>\n', '          <a href="#principle">原理</a>\n          <a href="#infra">基础设施</a>\n', 1)
open(p, 'w', encoding='utf-8').write(s)

p = 'src/home.js'; s = open(p, encoding='utf-8').read()
a = "  const w = scen.winterTerm, bar = $('#cascade-bar');"
if 'data-w' not in s:
    assert a in s
    s = s.replace(a, "  $$('[data-w]').forEach(el => { const v = el.dataset.w.split('.').reduce((o, k) => (o == null ? o : o[k]), DATA); if (typeof v === 'number') el.style.setProperty('--w', v + '%'); });\n" + a, 1)
open(p, 'w', encoding='utf-8').write(s)

p = 'src/home.css'; s = open(p, encoding='utf-8').read()
if '.infra-grid' not in s:
    s += '''
/* ---------- 3D 里的配套设施标签 ---------- */
.scene-labels .infra-tag { position: absolute; left: 0; top: 0; margin: -12px 0 0; padding: 3px 9px; border: 1px solid color-mix(in srgb, var(--ink) 14%, transparent); border-radius: 999px;
  background: rgba(255, 255, 255, .92); color: var(--ink); font: 600 11px var(--font-sans); white-space: nowrap; cursor: pointer; pointer-events: auto; will-change: transform;
  box-shadow: 0 2px 10px rgba(17, 18, 20, .08); transition: opacity .2s; }
.scene-labels .infra-tag:hover { background: var(--ink); color: #fff; }
.scene-labels .infra-tag.off { opacity: 0; pointer-events: none; }
.scene-labels .station-tag.access { background: #fff; color: var(--violet); border: 1px solid color-mix(in srgb, var(--violet) 40%, transparent); }

/* ---------- 基础设施全景 ---------- */
.infra { max-width: 1200px; margin: 0 auto; padding: 96px 24px 72px; }
.infra-head { max-width: 760px; }
.infra-head h2 { font-size: clamp(26px, 3.2vw, 40px); line-height: 1.2; margin: 10px 0 12px; letter-spacing: -.01em; }
.infra-head .lead { color: var(--ink-2); font-size: 16px; line-height: 1.7; }
.infra-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; margin-top: 36px; }
.layer { position: relative; padding: 22px 22px 18px; border-radius: 18px; background: var(--surface); border: 1px solid color-mix(in srgb, var(--ink) 8%, transparent); }
.layer .no { display: inline-grid; place-items: center; width: 34px; height: 34px; border-radius: 10px; background: color-mix(in srgb, var(--c) 14%, #fff); color: var(--c); font-weight: 700; }
.layer h3 { font-size: 17px; margin: 12px 0 10px; }
.layer ul { list-style: none; margin: 0; padding: 0; display: grid; gap: 8px; }
.layer li { font-size: 14px; line-height: 1.55; color: var(--ink-2); display: flex; justify-content: space-between; gap: 10px; align-items: baseline; }
.layer li i { flex: none; font-style: normal; font-size: 11px; padding: 1px 7px; border-radius: 999px; background: color-mix(in srgb, var(--green) 12%, #fff); color: var(--green); }
.layer li i.cand { background: color-mix(in srgb, var(--amber) 16%, #fff); color: #9a6b00; }
.infra-cover { margin-top: 28px; padding: 24px; border-radius: 18px; background: var(--surface); border: 1px solid color-mix(in srgb, var(--ink) 8%, transparent); }
.infra-cover h3 { font-size: 17px; margin: 0 0 16px; }
.cover-rows { display: grid; gap: 10px; }
.cover-row { display: grid; grid-template-columns: 190px 1fr 56px; align-items: center; gap: 12px; font-size: 14px; color: var(--ink-2); }
.cover-row i { height: 12px; border-radius: 999px; background: color-mix(in srgb, var(--ink) 6%, transparent); position: relative; overflow: hidden; }
.cover-row i::after { content: ''; position: absolute; inset: 0 auto 0 0; width: var(--w); border-radius: inherit; background: linear-gradient(90deg, var(--heat), var(--peach)); transition: width .8s; }
.cover-row.hygon i::after { background: repeating-linear-gradient(90deg, var(--violet) 0 8px, color-mix(in srgb, var(--violet) 55%, #fff) 8px 12px); }
.cover-row b { text-align: right; color: var(--ink); font-variant-numeric: tabular-nums; }
@media (max-width: 960px) { .infra-grid { grid-template-columns: 1fr 1fr; } }
@media (max-width: 620px) { .infra-grid { grid-template-columns: 1fr; } .cover-row { grid-template-columns: 1fr 56px; } .cover-row i { grid-column: 1 / -1; grid-row: 2; } }
'''
open(p, 'w', encoding='utf-8').write(s)
print('section ok')
