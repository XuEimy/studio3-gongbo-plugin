"""组装新的 home.js 与 hero3d.js（只读写 scratchpad/page 下的文件）。"""
import os
D = os.path.dirname(os.path.abspath(__file__))
rd = lambda n: open(os.path.join(D, n), encoding='utf-8').read()

# 1) hero3d.js：面板打开时视图左移（已插入过就跳过，保证可重复运行）
s = rd('hero3d.js')
if 'camera.setViewOffset' in s:
    pairs_needed = False
else:
    pairs_needed = True
pairs = [
    ("  let running = true, last = performance.now(), front = 0, target = 0;",
     "  let running = true, last = performance.now(), front = 0, target = 0, shift = 0, shiftT = 0;"),
    ("    controls.update();\n",
     "    controls.update();\n"
     "    // 面板打开时把画面往左让，选中的区块落在左半边\n"
     "    shift += (shiftT - shift) * Math.min(1, dt * 6);\n"
     "    const sz = renderer.getSize(new THREE.Vector2());\n"
     "    if (Math.abs(shift) > 0.5) camera.setViewOffset(sz.x, sz.y, shift, 0, sz.x, sz.y); else if (camera.view) camera.clearViewOffset();\n"),
    ("    setHeat(on) { target = on ? 1 : 0; },",
     "    setHeat(on) { target = on ? 1 : 0; },\n"
     "    setPanel(open) { shiftT = open && innerWidth > 1000 ? renderer.getSize(new THREE.Vector2()).x * 0.23 : 0; },"),
]
for a, b in (pairs if pairs_needed else []):
    if 'shiftT' in s and a.startswith('  let running'):
        continue
    assert a in s, a[:60]
    s = s.replace(a, b, 1)
open(os.path.join(D, 'hero3d.js'), 'w', encoding='utf-8').write(s)

# 2) home.js：把旧的“hero 舞台”整段换成实时 3D
s = rd('home.new.js')
a = s.index('// ---------------- hero 舞台 ----------------')
b = s.index('// ---------------- 原理区块')
s = s[:a] + rd('hero3d_home_part.js') + s[b:]
open(os.path.join(D, 'home3d.js'), 'w', encoding='utf-8').write(s)
print('ok', len(s))
