import re
p = 'home.html'; s = open(p, encoding='utf-8').read()
i0 = s.index('<div class="infra-grid">'); i1 = s.index('<div class="infra-cover">')
blk = s[i0:i1]
blk = re.sub(r'<li>(?!<span class="t">)(.*?)(<i( class="cand")?>.*?</i>)</li>', r'<li><span class="t">\1</span>\2</li>', blk)
s = s[:i0] + blk + s[i1:]
open(p, 'w', encoding='utf-8').write(s)
p = 'src/home.css'; s = open(p, encoding='utf-8').read()
if '.layer li .t' not in s:
    s += '.layer li .t { min-width: 0; }\n.layer li .t b { color: var(--ink); font-variant-numeric: tabular-nums; }\n'
open(p, 'w', encoding='utf-8').write(s); print('ok', blk.count('class="t"'))
