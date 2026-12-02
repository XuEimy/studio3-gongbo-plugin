"""Mac 项目目录运行：替换 home.js 的 3D 交互段 + 追加样式。"""
p = 'src/home.js'; s = open(p, encoding='utf-8').read()
a = s.index('// ---------------- 实时 3D hero ----------------'); b = s.index('// ---------------- 原理区块')
s = s[:a] + open('/dev/fd/3', encoding='utf-8').read() if False else s
new = open('_hero_section.js', encoding='utf-8').read()
s = s[:a] + new + s[b:]
a = s.index('const ACCESS = {'); b = s.index('let DATA = null;')
s = s[:a] + s[b:]
s = s.replace("'06': { c: '--green', name: '教学温室', where: '工博A 北侧 · 接回水管', img: 'tank',", "'06': { c: '--green', name: '教学温室', where: '工博A 北侧 · 接回水管', img: 'greenhouse',", 1)
open(p, 'w', encoding='utf-8').write(s)
c = open('src/home.css', encoding='utf-8').read()
if '.st-switch' not in c:
    c += open('_interact.css', encoding='utf-8').read()
open('src/home.css', 'w', encoding='utf-8').write(c)
print('home ok')
