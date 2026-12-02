"""在 Mac 项目目录里运行（python3 - < 本文件）：原理区块改成全校方案（三站 + 工博环线），平面图改为全校范围。"""
import re

# ---------- 1) home.html：原理区块文案 ----------
p = 'home.html'
s = open(p, encoding='utf-8').read()
pairs = [
    ('<p class="eyebrow"><span class="dot"></span>原理 · 嘉定校区 A 点位 · 校园规模情景</p>',
     '<p class="eyebrow"><span class="dot"></span>原理 · 嘉定校区 · 三站 + 工博环线</p>'),
    ('秋谷苑东侧放一个约 400 kW 的液冷算力舱。余热顺着校园道路下的管网，先给 <b data-num="assumptions.dorms">18</b> 栋宿舍和两个食堂预热洗澡水，再给食堂公共区地暖和温室；剩下的低温热回到热水预热的末端，实在用不完才由干冷器排掉。',
     '按全校用热负荷聚出三个中心——生活区、南区、学院区——各建一座液冷算力站（工博A / B / C），用一条沿道路的“工博环线”串起来。每座站把环线水温补到 45℃，沿线 <b data-num="assumptions.buildings">57</b> 栋楼按温度从高到低取热：先宿舍和食堂的热水，再教学楼采暖、泳池和公共区，最后温室；夏天学院区用不完的热顺着环线送到宿舍区，实在用不完才由干冷器排掉。'),
    ('<li><i class="k heat"></i>供水 ~45℃</li>', '<li><i class="k trunk"></i>工博环线主干</li><li><i class="k heat"></i>供水 ~45℃</li>'),
    ('底图为 OSM 建筑与道路（© OpenStreetMap contributors）。管网沿道路用最短路径自动布线，是示意路由；能源站摆位已避开建筑、道路和水面，但仍待现场核实。设备在图上和 3D 模型里都做了放大。',
     '底图为 OSM 建筑与道路（© OpenStreetMap contributors）。三站位置按用热负荷中心选在最近的空地，环线与支线沿道路用最短路径自动布线，是示意路由，待现场核实；设备在 3D 模型里做了放大。'),
    ('<p class="where">能源站东侧两台箱变 · 位置示意</p><p>校园电网经两台箱变接入能源站。电源点、容量和路由需要与学校后勤核实。</p>',
     '<p class="where">每站两台箱变 · 位置示意</p><p>校园电网经箱变接入三座能源站。电源点、容量和路由需要与学校后勤核实。</p>'),
    ('<p class="where">秋谷苑东侧 · A 点位</p><p>两个 40 尺温水液冷舱，冷板出水约 45℃。需要选支持冷板液冷的机型——L40S 这类 PCIe 卡是风冷的。</p>',
     '<p class="where">工博A 350 kW · 工博B 200 kW · 工博C 150 kW（情景）</p><p>每站两个 40 尺温水液冷舱，冷板出水约 45℃。总规模按夏季学期基础用热定，保证全年余热大多有去处；需要选支持冷板液冷的机型。</p>'),
    ('<p class="where">能源站内</p><p>换热站把芯片回路的热交给校园管网；约 100 m³ 闭式蓄热罐错开用热高峰；热泵机房把一部分热水提温到 60℃ 以上，补足热水终温。</p>',
     '<p class="where">三座站内 · 工博环线</p><p>换热站把芯片回路的热交给环线；每站约 100 m³ 闭式蓄热罐错开用热高峰；热泵机房把一部分热水提温到 60℃ 以上。环线把三站串起来，在站与站之间调配季节差。</p>'),
    ('<h3>热水预热 · 宿舍与食堂</h3><p class="where">18 栋友园宿舍 + 二食堂、一食堂 · 沿道路平均约 225 m</p>',
     '<h3>热水预热 · 宿舍、食堂、体育中心</h3><p class="where"><span data-num="assumptions.dorms">26</span> 栋宿舍 + <span data-num="assumptions.canteens">3</span> 个食堂 + 体育中心淋浴</p>'),
    ('<h3>食堂公共区地暖</h3><p class="where">二食堂、一食堂公共区 · 接回水管</p><p>宿舍用过的约 33℃ 回水，正好够低温地暖和风机盘管用，只在采暖季运行。</p>',
     '<h3>教学楼采暖 · 泳池 · 公共区</h3><p class="where"><span data-num="assumptions.teaching">27</span> 栋教学楼和图书馆 · 体育中心泳池 · 食堂公共区 · 接回水管</p><p>热水用过的约 33℃ 回水，正好够低温采暖、风机盘管和泳池恒温。采暖只在冬季，泳池全年都要。</p>'),
    ('<p class="chips"><span>约 <b data-num="assumptions.spaceArea">3000</b> m²（假设）</span>',
     '<p class="chips"><span>约 <b data-num="assumptions.spaceArea">678062</b> m²（OSM 估算）</span>'),
    ('<p class="where">能源站北侧 · 接回水管</p>', '<p class="where">工博A 北侧 · 接回水管</p>'),
    ('<p class="where">能源站东侧三台 · 按满负荷选型</p><p>学期里热量几乎都能用掉；暑假宿舍空了，大部分热要靠干冷器排掉，保证芯片一直有散热出路。这部分不算收益。</p>',
     '<p class="where">每站三台 · 按满负荷选型</p><p>学期里热量几乎都能用掉；暑假宿舍空了，大部分热要靠干冷器排掉，保证芯片一直有散热出路。这部分不算收益。</p>'),
]
for a, b in pairs:
    if a in s:
        s = s.replace(a, b, 1)
    else:
        print('未找到（跳过）：', a[:40])
s = re.sub(r'<p class="assume" id="assume">.*?</p>',
           '<p class="assume" id="assume">测算假设：三站合计 <b data-num="assumptions.itKW">700</b> kW IT（按夏季学期基础用热的 80% 定规模）、平均负载 75%、回收率 90%；宿舍人均 12 m²、每人每天 40 L；三个食堂各 3000 份/天；泳池 1250 m²；教学楼按 1.2 W/m²K、每天 10 小时采暖；寒暑假在校率 15%；按全校汇总、假设环线可在站间调配。都需要后勤数据校准，不是实测，也不等于收益。数字由 src/cascade.js（campusPlan）生成。</p>',
           s, count=1, flags=re.S)
open(p, 'w', encoding='utf-8').write(s)
print('html ok')

