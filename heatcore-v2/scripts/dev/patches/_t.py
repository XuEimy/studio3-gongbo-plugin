p = 'src/hero3d.js'; s = open(p, encoding='utf-8').read()
def rep(a, b):
    global s
    assert s.count(a) == 1, a[:70]; s = s.replace(a, b, 1)
rep("function select(objs, kind, { glow = true, box = null } = {}) {", "function select(objs, kind, { glow = true, box = null, outline = true } = {}) {")
rep("    edge.material.color.copy(col); edge.visible = true;\n    pool.position.set(c.x, 0.28, c.z); pool.scale.set(size * 1.7 + 16, 1, size * 1.7 + 16);",
    "    edge.material.color.copy(col); edge.visible = outline;                     // 整站不描边：一圈线会像围墙\n    const ps = outline ? size * 1.2 + 10 : size * 0.9;\n    pool.position.set(c.x, 0.28, c.z); pool.scale.set(ps, 1, ps);")
rep("edge.material.opacity = 0.85 * e; pool.material.opacity = 0.22 * e;", "edge.material.opacity = 0.8 * e; pool.material.opacity = 0.12 * e;")
rep("select(objs, 'station', { glow: false }); return; }", "select(objs, 'station', { glow: false, outline: false }); return; }")
open(p, 'w', encoding='utf-8').write(s); print('tune ok')
