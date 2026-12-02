p='home.html'; s=open(p,encoding='utf-8').read()
a='<li><i class="k user"></i>接入的宿舍 / 食堂</li>'
b='<li><i class="k user"></i>宿舍 / 食堂</li><li><i class="k user teach"></i>教学楼</li><li><i class="k user sport"></i>体育中心</li>'
if a in s: s=s.replace(a,b,1); open(p,'w',encoding='utf-8').write(s); print('legend ok')
c='src/home.css'; t=open(c,encoding='utf-8').read()
if '.k.user.teach' not in t:
    t+='.k.user.teach { background: color-mix(in srgb, var(--green) 16%, var(--surface)); border-color: color-mix(in srgb, var(--green) 55%, var(--ink-3)); }\n.k.user.sport { background: color-mix(in srgb, var(--sky) 20%, var(--surface)); border-color: color-mix(in srgb, var(--sky) 60%, var(--ink-3)); }\n'
    open(c,'w',encoding='utf-8').write(t); print('css ok')
