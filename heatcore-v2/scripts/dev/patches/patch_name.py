p='src/hero3d.js'; s=open(p,encoding='utf-8').read()
a="    if (name === 'lamp') { m.emissive"
assert a in s
if "m.name = name;" not in s:
    s=s.replace(a,"    m.name = name;\n"+a,1)
open(p,'w',encoding='utf-8').write(s); print('ok')
