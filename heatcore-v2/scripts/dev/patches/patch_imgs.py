p = 'src/home.js'; s = open(p, encoding='utf-8').read()
R = [("where: '主运动场草坪下 · 钻孔群 + 跑道外储热机房', img: 'station',", "where: '主运动场草坪下 · 钻孔群 + 跑道外储热机房', img: 'btes',"),
     ("where: '工博A 南侧开闭所 · 各站储能舱 · 屋面与车棚光伏', img: 'station',", "where: '工博A 南侧开闭所 · 各站储能舱 · 屋面与车棚光伏', img: 'a2',"),
     ("· 楼栋热计量`, img: 'station',", "· 楼栋热计量`, img: 'pump',"),
     ("where: '工博A 南侧 · 两层玻璃小楼', img: 'station',", "where: '工博A 南侧 · 两层玻璃小楼', img: 'emc',"),
     ("    + '<p class=\"where\">位置与机房规模为候选，需与信息化办公室、学院核实。</p>', 'var(--violet)', 'access:' + id);",
      "    + '<p class=\"where\">位置与机房规模为候选，需与信息化办公室、学院核实。</p>'\n    + '<img src=\"/assets/closeups/access.png\" alt=\"既有算力接入站的细节渲染\" loading=\"lazy\" />', 'var(--violet)', 'access:' + id);")]
for a, b in R:
    assert a in s, a[:50]; s = s.replace(a, b, 1)
open(p, 'w', encoding='utf-8').write(s); print('ok')
