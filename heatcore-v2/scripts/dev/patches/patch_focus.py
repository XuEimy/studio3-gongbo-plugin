p = 'src/hero3d.js'; s = open(p, encoding='utf-8').read()
a = "  const STATION_ANCHOR = Object.fromEntries(layout.stations.map(s => [s.id, toThree(s.x, s.y, 18)]));"
b = """  // 站名标签、热力波纹的中心：取该站实际设备的包围盒中心（B、C 夸张放大后与原中心不同）
  const stationCenter = (id) => {
    const objs = Object.entries(groups).filter(([k]) => k.endsWith('.' + id) && !k.startsWith('greenhouse')).flatMap(([, v]) => v);
    return objs.length ? bounds(objs).getCenter(new THREE.Vector3()) : null;
  };
  const STATION_ANCHOR = Object.fromEntries(layout.stations.map((s, i) => {
    const c = stationCenter(s.id) || toThree(s.x, s.y);
    heat.uStations.value[i]?.set(c.x, 0, c.z);
    return [s.id, new THREE.Vector3(c.x, 22, c.z)];
  }));"""
assert a in s; s = s.replace(a, b, 1)
a = "    stationScreen(id) {"
b = "    focusStation(id) { const c = STATION_ANCHOR[id]; if (c) flyTo(pose(new THREE.Vector3(c.x, 0, c.z), 170, 38), 1500); },\n    stationScreen(id) {"
assert a in s; s = s.replace(a, b, 1)
open(p, 'w', encoding='utf-8').write(s)
p = 'src/home.js'; s = open(p, encoding='utf-8').read()
a = "tags = $$('.station-tag', labels);\n"
b = a + "  tags.forEach(t => t.addEventListener('click', () => { closeBlock(); api.focusStation(t.dataset.station); }));\n"
assert a in s; s = s.replace(a, b, 1); open(p, 'w', encoding='utf-8').write(s)
p = 'src/home.css'; s = open(p, encoding='utf-8').read()
s += "\n.scene-labels .station-tag { pointer-events: auto; cursor: pointer; }\n.scene-labels .station-tag:hover { background: var(--heat); }\n"
open(p, 'w', encoding='utf-8').write(s); print('ok')
