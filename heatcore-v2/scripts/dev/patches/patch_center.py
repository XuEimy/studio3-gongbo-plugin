p = 'src/hero3d.js'; s = open(p, encoding='utf-8').read()
a = "filter(([k]) => k.endsWith('.' + id) && !k.startsWith('greenhouse'))"
b = "filter(([k]) => k.endsWith('.' + id) && ['datacenter', 'exchanger', 'buffer_tank', 'heatpump', 'cooler', 'power'].includes(k.split('.')[0]))"
assert a in s; s = s.replace(a, b, 1); open(p, 'w', encoding='utf-8').write(s); print('ok')
