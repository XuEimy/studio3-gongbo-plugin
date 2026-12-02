p = 'src/home.js'; s = open(p, encoding='utf-8').read()
def rep(a, b):
    global s
    assert s.count(a) == 1, a[:60]; s = s.replace(a, b, 1)
rep("bess: '储能舱：谷电时充、峰电时放；校园停电时保证芯片冷却泵和环线循环泵不停，芯片不会过热。容量待供电部门核实。',",
    "datacenter: '40 尺温水液冷舱：芯片用冷板直接液冷，出水约 45℃，约 90% 的耗电变成可用的热水。需要选支持冷板液冷的机型。',\n  bess: '储能舱：谷电时充、峰电时放；校园停电时保证芯片冷却泵和环线循环泵不停，芯片不会过热。',")
rep("const PUMPS = {", "const KIND_STATS = { bess: ['削峰填谷', '断电保冷却泵', '容量待供电部门核实'], pv: ['白天自发自用', '车棚下照常停车'], exchanger: ['两侧水不混', '带热量计量'] };\nconst PUMPS = {")
rep("  let stats = DATA ? info.stats(DATA) : [];", "  let stats = KIND_STATS[kind] || (DATA ? info.stats(DATA) : []);")
rep("+ imgTag(KIND_IMG[kind] || info.img, `${KIND_LABEL[kind] || info.name}的细节渲染`), `var(${info.c})`, step);",
    "+ imgTag((['bess', 'pv'].includes(kind) && sid !== 'A' ? s?.img : null) || (s?.access ? s.img : null) || KIND_IMG[kind] || info.img, `${KIND_LABEL[kind] || info.name}的细节渲染`), `var(${info.c})`, step);")
open(p, 'w', encoding='utf-8').write(s); print('fix ok')
