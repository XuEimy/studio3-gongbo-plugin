"""Mac 项目目录运行：删掉 hero 左侧文字卡片，标题留作读屏用的隐藏文字，3D 画面回到居中。"""
import re
p = 'home.html'; s = open(p, encoding='utf-8').read()
a = s.index('        <div class="hero-copy">'); b = s.index('        <div class="hero-tools">')
s = s[:a] + '        <h1 id="hero-title" class="sr-only">工博热芯：算力的热，留在校园里</h1>\n\n' + s[b:]
open(p, 'w', encoding='utf-8').write(s)

p = 'src/home.css'; s = open(p, encoding='utf-8').read()
s = re.sub(r'\.hero3d \.hero-copy \{ position: absolute;.*?\n.*?\}\n', '', s, count=1)
for line in ['.hero3d .lead { font-size: 15.5px; margin-bottom: 24px; }\n', '.hero3d .cta { margin-bottom: 26px; }\n',
             '.hero3d .hero-facts b { font-size: 24px; }\n',
             '.hero3d .hero-copy { transition: opacity .45s ease, transform .45s ease; }\n',
             '.hero3d.panel-open .hero-copy { opacity: 0; pointer-events: none; transform: translate(-24px, -54%); }\n',
             '@media (max-width: 1000px) { .hero3d.panel-open .hero-copy { opacity: 1; transform: none; pointer-events: auto; } }\n']:
    assert line in s, line; s = s.replace(line, '', 1)
s = re.sub(r'  \.hero3d \.hero-copy \{ position: relative;[^\n]*\n', '', s, count=1)
if '.sr-only' not in s:
    s += '\n.sr-only { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; border: 0; }\n'
assert 'hero-copy' not in s
open(p, 'w', encoding='utf-8').write(s)

p = 'src/hero3d.js'; s = open(p, encoding='utf-8').read()
s = s.replace('panelOpen ? w * 0.23 : -w * 0.15;', 'panelOpen ? w * 0.23 : 0;', 1)
open(p, 'w', encoding='utf-8').write(s)
print('ok')
