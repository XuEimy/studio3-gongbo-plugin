import base64, json, sys, os
S = os.path.dirname(os.path.abspath(__file__)); H = os.path.join(S, '..', 'hero', 'out'); C = os.path.join(S, '..', 'hb', 'blender', 'models', 'closeups')
out, open_step = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else '')
rd = lambda p: open(os.path.join(S, p), encoding='utf-8').read()
b64 = lambda p: 'data:image/png;base64,' + base64.b64encode(open(p, 'rb').read()).decode()
h, css, js = rd('home.html'), rd('home.css'), rd('home.js')
css = css.replace('min-height: calc(100vh - 64px); min-height: calc(100svh - 64px);', 'min-height: 780px;')
imgs = {'/assets/hero-campus.png': os.path.join(H, 'hero-campus.png')}
for k, p in (('/assets/hero-campus-clay.png', 'hero-campus-clay.png'), ('/assets/hero-wide.png', 'hero-wide.png')):
    if os.path.exists(os.path.join(H, p)): imgs[k] = os.path.join(H, p)
for n in ('dc_hp', 'tank', 'cooler_power', 'sub_dorm', 'canteen'):
    imgs[f'/assets/closeups/{n}.png'] = os.path.join(C, n + '.png')
data = {k: b64(v) for k, v in imgs.items()}
fake = {'/assets/principle/plan.svg': rd('plan.svg'), '/assets/principle/cascade.json': rd('cascade.json'), '/assets/hero-campus.json': rd('hero-campus.json')}
shim = ('<script>window.__IMG__=' + json.dumps(data) + ';window.__TXT__=' + json.dumps(fake).replace('</', '<\\/') + ';'
        'const _f=window.fetch;window.fetch=(u)=>u in window.__TXT__?Promise.resolve(new Response(window.__TXT__[u])):Promise.resolve(new Response("",{status:404}));'
        'const _d=Object.getOwnPropertyDescriptor(HTMLImageElement.prototype,"src");Object.defineProperty(HTMLImageElement.prototype,"src",{set(v){const k=new URL(v,location.href).pathname;_d.set.call(this,window.__IMG__[k]||v)},get(){return _d.get.call(this)}});</script>')
for k, v in data.items():
    h = h.replace(f'src="{k}"', f'src="{v}"')
h = h.replace('src="/assets/hero-wide.png"', 'src="/assets/hero-wide.png"')
if open_step == 'erase':   # SIMULATE：模拟一笔 S 形擦除
    sim = "{ const st = document.querySelector('#stage'); const r = st.getBoundingClientRect(); st.dispatchEvent(new PointerEvent('pointerenter')); for (let i = 0; i <= 120; i++) { const t = i / 120; st.dispatchEvent(new PointerEvent('pointermove', { clientX: r.left + r.width * (0.15 + 0.7 * t), clientY: r.top + r.height * (0.55 + 0.25 * Math.sin(t * 6.3)) })); } }"
    js = js.replace("if (clay.status === 'fulfilled') { clayImg = clay.value; drawClay(); }", "if (clay.status === 'fulfilled') { clayImg = clay.value; drawClay(); " + sim + " }")
    open_step = ''
if open_step:
    js += f"\ngetJSON('/assets/principle/cascade.json').then(() => setTimeout(() => {{ document.querySelector('#stage-intro').classList.add('done'); openBlock('{open_step}'); }}, 0));"
    css += '*,*::before,*::after{transition:none!important}'
js = js.replace("seen = sessionStorage.getItem('heatcore-intro') === '1';", "seen = true;")   # 截图时跳过开屏
h = h.replace('<link rel="stylesheet" href="/src/home.css" />', '<style>' + css + '</style>').replace('<script type="module" src="/src/home.js"></script>', shim + '<script type="module">' + js + '</script>')
open(os.path.join(S, out), 'w', encoding='utf-8').write(h); print('ok', out, round(len(h) / 1e6, 1), 'MB')
