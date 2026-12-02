"""生成原理区块的全校平面图（SVG）：三座能源站 + 工博环线 + 接入的 57 栋楼。

输入：public/data/campus.geojson（OSM）+ public/assets/principle/site-layout.json（Blender 总装导出）
输出：public/assets/principle/plan.svg
SVG 只带 class 与 data-step（与原理区块步骤联动），颜色由 src/home.css 控制。
步骤：01 配电 · 02 算力舱 · 03 换热蓄热 · 07 干冷器 → 三座站；04 热水预热 → 宿舍 / 食堂 / 体育中心；
      05 采暖 · 泳池 · 公共区 → 教学楼 / 食堂 / 体育中心；06 温室。
运行：python3 scripts/build_principle_plan.py
"""
import json, math, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lay = json.load(open(os.path.join(ROOT, 'public', 'assets', 'principle', 'site-layout.json'), encoding='utf-8'))
geo = json.load(open(os.path.join(ROOT, 'public', 'data', 'campus.geojson'), encoding='utf-8'))
OUT = os.path.join(ROOT, 'public', 'assets', 'principle', 'plan.svg')
LON0, LAT0 = lay['origin']['lon'], lay['origin']['lat']


def local(lon, lat):
    return ((lon - LON0) * 111320 * math.cos(math.radians(LAT0)), (lat - LAT0) * 110574)


camp = [local(*c) for f in geo['features'] if f['properties']['kind'] == 'campus' for c in f['geometry']['coordinates'][0]]
X0, X1 = min(p[0] for p in camp) - 40, max(p[0] for p in camp) + 40
Y0, Y1 = min(p[1] for p in camp) - 40, max(p[1] for p in camp) + 40
W, H = X1 - X0, Y1 - Y0
P = lambda pts: ' '.join(f'{x - X0:.1f},{Y1 - y:.1f}' for x, y in pts)
S = lambda x, y: (round(x - X0, 1), round(Y1 - y, 1))
STEP_USER = {'dorm': '04', 'canteen': '04 05', 'sports': '04 05', 'teaching': '05'}

o = []
add = o.append
add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" class="plan plan-campus" role="img" aria-labelledby="plan-title plan-desc">')
add('<title id="plan-title">嘉定校区：三座能源站与工博环线</title>')
add(f'<desc id="plan-desc">工博A、工博B、工博C 三座液冷算力站沿道路由工博环线串联，接入 {len(lay["users"])} 栋楼。底图为 OSM 建筑、道路与水面。</desc>')
add(f'<polygon class="p-campus" points="{P(camp)}"/>')
served = {u['id'] for u in lay['users']}
for kind in ('water', 'road', 'building'):
    for f in geo['features']:
        p, g = f['properties'], f['geometry']
        if p['kind'] != kind:
            continue
        if kind == 'road' and g['type'] == 'LineString':
            if (p.get('highway') or '') in ('footway', 'path', 'steps'):
                continue
            add(f'<polyline class="p-road" stroke-width="{max(5, float(p.get("width") or 5)):g}" points="{P([local(*c) for c in g["coordinates"]])}"/>')
        elif g['type'] == 'Polygon' and p.get('osm_id') not in served:
            add(f'<polygon class="{"p-water" if kind == "water" else "p-bldg"}" points="{P([local(*c) for c in g["coordinates"][0]])}"/>')
for u in lay['users']:
    add(f'<polygon class="p-user p-{u["kind"]}" data-step="{STEP_USER.get(u["kind"], "04")}" points="{P(u["poly"])}"><title>{u["name"] or "建筑"} · {u["kind"]} · 工博{u.get("station", "")}</title></polygon>')
for ch in lay['mains']:
    add(f'<polyline class="p-route p-heat" data-step="04 05" points="{P(ch)}"/>')
for s in lay['spurs']:
    add(f'<polyline class="p-route p-spur" data-step="04 05" points="{P(s)}"/>')
for path in lay.get('ring', []):
    add(f'<polyline class="p-route p-trunk" data-step="01 02 03 07" points="{P(path)}"/>')
for lt in lay['lowTemp']:
    x, y = S(lt['x'], lt['y'])
    add(f'<circle class="p-low" data-step="06" cx="{x}" cy="{y}" r="9"/>')
for st in lay['stations']:
    x, y = S(st['x'], st['y'])
    label = st['name'].split(' · ')
    add(f'<g class="p-station" data-step="01 02 03 07"><circle cx="{x}" cy="{y}" r="22"/>'
        f'<text class="p-st-id" x="{x}" y="{y}">{st["id"]}</text>'
        f'<text class="p-st-name" x="{x}" y="{y + 52}">{label[0]}</text>'
        f'<text class="p-st-sub" x="{x}" y="{y + 82}">{label[1] if len(label) > 1 else ""}</text></g>')
add(f'<g class="p-north" transform="translate({W - 70:.0f} 80)"><path d="M0 -44 L24 30 L0 15 L-24 30 Z"/><text y="80">N</text></g>')
add(f'<g class="p-scale" transform="translate(60 {H - 60:.0f})"><path d="M0 0 H200 M0 -14 V14 M100 -9 V9 M200 -14 V14"/><text x="100" y="-26">200 m</text></g>')
add('</svg>')
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8').write('\n'.join(o))
print('wrote', OUT, os.path.getsize(OUT), 'bytes', f'{W:.0f}×{H:.0f} m')
