p='src/home.js'; s=open(p,encoding='utf-8').read()
for a,b in [("where: '能源站东侧 · 两台箱变（示意）'","where: '每站两台箱变（示意）'"),
            ("where: '秋谷苑东侧 · A 点位'","where: '工博A 350 · B 200 · C 150 kW（情景）'"),
            ("where: '能源站内'","where: '三座站内 · 工博环线'"),
            ("where: '能源站北侧 · 接回水管'","where: '工博A 北侧 · 接回水管'"),
            ("where: '能源站东侧三台 · 按满负荷选型'","where: '每站三台 · 按满负荷选型'")]:
    assert a in s, a; s=s.replace(a,b,1)
open(p,'w',encoding='utf-8').write(s); print('ok')
