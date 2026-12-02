p='src/hero3d.js'; s=open(p,encoding='utf-8').read()
R=[
("""    datacenter: { clay: '#f3f0ff', mid: '#ddd6ff', dark: '#7461ff', window: '#cfc6ff' },
    heatpump: { clay: '#fffaf0', mid: '#ffe9b3', dark: '#f2ad00' },
    exchanger: { clay: '#fff6f0', mid: '#ffdcc8', dark: '#ff7038' },
    buffer_tank: { clay: '#fdfaf7', mid: '#ffd8c2', dark: '#ff6a2b' },
    cooler: { clay: '#f3fafe', mid: '#d4ecf9', dark: '#3aa3dc' },
    power: { clay: '#f3f7fc', mid: '#d6e5f6', dark: '#2f7fd0' },
    substation: { clay: '#fff7f2', mid: '#ffdccb', dark: '#ff6a2b' },
    greenhouse: { clay: '#f4faf1', mid: '#d9efcf', dark: '#3b9d5b', window: '#e3f4e6' },""",
"""    datacenter: { clay: '#ebe6ff', mid: '#d6cdff', dark: '#7d6cff', window: '#c9bfff' },
    heatpump: { clay: '#fff3d6', mid: '#ffe3a0', dark: '#eaa600' },
    exchanger: { clay: '#ffefe6', mid: '#ffd5bd', dark: '#ff7038' },
    buffer_tank: { clay: '#fcf6f2', mid: '#ffd5bd', dark: '#ff6a2b' },
    cooler: { clay: '#e9f6fd', mid: '#cbe8f8', dark: '#3aa3dc' },
    power: { clay: '#e9f1fb', mid: '#cfe0f4', dark: '#2f7fd0' },
    substation: { clay: '#fff0e6', mid: '#ffd5bd', dark: '#ff6a2b' },
    greenhouse: { clay: '#eef7ea', mid: '#d3ecc8', dark: '#3b9d5b', window: '#e0f2e3' },"""),
("gtao.updateGtaoMaterial({ radius: 3.2, distanceExponent: 1.4, thickness: 2.0,",
 "gtao.updateGtaoMaterial({ radius: 1.8, distanceExponent: 1.6, thickness: 1.5,"),
("gtao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 6, rings: 2, samples: 16 });",
 "gtao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 8, rings: 2, samples: 16 });"),
("    composer.render(dt);\n",
 "    gtao.blendIntensity = THREE.MathUtils.clamp(1.05 - dist / 700, 0.2, 0.8);   // 近看 AO 强、远看弱，白膜楼保持干净\n    composer.render(dt);\n"),
]
for a,b in R:
    assert a in s, a[:60]; s=s.replace(a,b,1)
open(p,'w',encoding='utf-8').write(s); print('v5 ok')
