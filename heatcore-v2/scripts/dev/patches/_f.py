def edit(p, pairs):
    s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, a[:60]); s = s.replace(a, b, 1)
    open(p, 'w', encoding='utf-8').write(s)
edit('home.html', [('<p class="k">新建三站，每年少用电</p>', '<p class="bn-k">新建三站，每年少用电</p>'),
  ('<article class="src-card">\n            <h3>模型与渲染</h3>', '<article class="src-card half">\n            <h3>模型与渲染</h3>'),
  ('<article class="src-card">\n            <h3>待核实清单</h3>', '<article class="src-card half">\n            <h3>待核实清单</h3>')])
edit('src/home.css', [('.bn-save .k {', '.bn-save .bn-k {'),
  ('.bn-compare, .bn-save { padding: 26px; border-radius: 18px; background: var(--surface); }',
   '.bn-compare, .bn-save { padding: 26px; border-radius: 18px; background: var(--surface); }\n.bn-compare { display: flex; flex-direction: column; justify-content: center; }'),
  ('.src-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }\n.src-card { padding: 22px; border-radius: 16px; background: var(--surface); }',
   '.src-grid { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 16px; }\n.src-card { grid-column: span 2; padding: 22px; border-radius: 16px; background: var(--surface); }\n.src-card.half { grid-column: span 3; }'),
  ('  .src-grid { grid-template-columns: 1fr 1fr; }', '  .src-grid { grid-template-columns: 1fr 1fr; }\n  .src-card, .src-card.half { grid-column: auto; }'),
  ('  .scene-cards, .src-grid { grid-template-columns: 1fr; }', '  .scene-cards, .src-grid { grid-template-columns: 1fr; }\n  .src-card.wide { grid-column: auto; }')])
edit('src/home.js', [("title=\"${t} ${fmt(v)} MWh\"><span>${fmt(v)}</span></i>`;", "title=\"${t} ${fmt(v)} MWh\">${v / T > 0.07 ? `<span>${fmt(v)}</span>` : ''}</i>`;")])
print('fix ok')
