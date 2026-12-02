p = 'src/hero3d.js'; s = open(p, encoding='utf-8').read()
def rep(a, b):
    global s
    assert s.count(a) == 1, a[:70]; s = s.replace(a, b, 1)
rep("const baseShift = () => { const w = renderer.getSize(new THREE.Vector2()).x; return innerWidth <= 1000 ? 0 : panelOpen ? w * 0.23 : 0; };",
    "// 桌面：面板在右，画面往左让；手机：面板在下，画面往上让，选中的东西不被面板挡住\n  const baseShift = () => { const sz = renderer.getSize(new THREE.Vector2()); return innerWidth <= 1000 ? [0, panelOpen ? sz.y * 0.27 : 0] : [panelOpen ? sz.x * 0.23 : 0, 0]; };")
rep("let running = true, last = performance.now(), front = 0, target = 0, shift = 0, shiftT = 0;",
    "let running = true, last = performance.now(), front = 0, target = 0, shift = [0, 0], shiftT = [0, 0];")
rep("""    shift += (shiftT - shift) * Math.min(1, dt * 6);
    const sz = renderer.getSize(new THREE.Vector2());
    if (Math.abs(shift) > 0.5) camera.setViewOffset(sz.x, sz.y, shift, 0, sz.x, sz.y); else if (camera.view) camera.clearViewOffset();""",
"""    const kS = Math.min(1, dt * 6); shift[0] += (shiftT[0] - shift[0]) * kS; shift[1] += (shiftT[1] - shift[1]) * kS;
    const sz = renderer.getSize(new THREE.Vector2());
    if (Math.abs(shift[0]) > 0.5 || Math.abs(shift[1]) > 0.5) camera.setViewOffset(sz.x, sz.y, shift[0], shift[1], sz.x, sz.y); else if (camera.view) camera.clearViewOffset();""")
rep("resize(); shiftT = baseShift(); shift = shiftT;", "resize(); shiftT = baseShift(); shift = [...shiftT];")
open(p, 'w', encoding='utf-8').write(s)
c = open('src/home.css', encoding='utf-8').read()
c = c.replace("""  .hero3d .panel-body { max-width: none; width: 100%; max-height: 58%; }
}""", """  .hero3d .panel-body { max-width: none; width: 100%; max-height: 52%; }
}""", 1)
c = c.replace("""  .panel-body .st-switch { margin-bottom: 10px; }
}""", """  .panel-body .st-switch { margin-bottom: 10px; }
  .panel-body .stats { margin-bottom: 10px; }
  .panel-body .p-back { margin-bottom: 8px; }
  .panel-body .p-equip button { height: 28px; padding: 0 9px; font-size: 12px; }
}""", 1)
open('src/home.css', 'w', encoding='utf-8').write(c)
print('m ok')
