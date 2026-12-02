import json, math, sys
d=json.load(open("public/data/campus.geojson"))
lay=json.load(open("public/assets/principle/site-layout.json",encoding="utf-8"))
A=(121.21385,31.28978)
def xy(lon,lat): return ((lon-A[0])*111320*math.cos(math.radians(A[1])), (lat-A[1])*110574)
def plan(rot_deg, title):
    r=math.radians(rot_deg)   # 顺时针旋转 rot_deg 度
    def T(p):
        x,y=p; return (x*math.cos(r)-y*math.sin(r)*-1*-1 if False else x*math.cos(r)+y*math.sin(r), -x*math.sin(r)+y*math.cos(r))
    allp=[T(xy(*c)) for f in d["features"] if f["properties"]["kind"]=="campus" for c in f["geometry"]["coordinates"][0]]
    x0=min(p[0] for p in allp)-80; x1=max(p[0] for p in allp)+80; y0=min(p[1] for p in allp)-80; y1=max(p[1] for p in allp)+80
    S=lambda p:(round(p[0]-x0,1), round(y1-p[1],1))
    P=lambda pts:" ".join("%s,%s"%S(T(q)) for q in pts)
    o=[f'<svg viewBox="0 0 {x1-x0:.0f} {y1-y0:.0f}" style="width:100%;display:block;border-radius:8px;background:#fff">']
    feats=d["features"]
    for f in feats:
        if f["properties"]["kind"]=="campus": o.append(f'<polygon points="{P([xy(*c) for c in f["geometry"]["coordinates"][0]])}" fill="#e7eefc" stroke="#3b6fd8" stroke-width="6" stroke-dasharray="20 12"/>')
    for f in feats:
        k=f["properties"]["kind"]; g=f["geometry"]
        if k=="water": o.append(f'<polygon points="{P([xy(*c) for c in g["coordinates"][0]])}" fill="#9fd0f2"/>')
        if k=="sport": o.append(f'<polygon points="{P([xy(*c) for c in g["coordinates"][0]])}" fill="#c6e6c6"/>')
    for f in feats:
        p=f["properties"]; g=f["geometry"]
        if p["kind"]=="road" and g["type"]=="LineString" and p.get("highway") not in ("footway","path","steps"):
            o.append(f'<polyline points="{P([xy(*c) for c in g["coordinates"]])}" fill="none" stroke="#a8b0b9" stroke-width="{max(5,float(p.get("width") or 4)):.0f}" stroke-linecap="round"/>')
    for f in feats:
        if f["properties"]["kind"]=="building": o.append(f'<polygon points="{P([xy(*c) for c in f["geometry"]["coordinates"][0]])}" fill="#bdbdbd"/>')
    for u in lay.get("users",[]): o.append(f'<polygon points="{P(u["poly"])}" fill="#ff8a50"/>')
    done=set()
    for f in feats:
        p=f["properties"]; g=f["geometry"]; n=p.get("name")
        if p["kind"]=="road" and n and n.startswith(("嘉","曹安","春归")) and n not in done and g["type"]=="LineString" and len(g["coordinates"])>2:
            c=g["coordinates"][len(g["coordinates"])//2]; X,Y=S(T(xy(*c))); done.add(n)
            o.append(f'<text x="{X}" y="{Y}" font-size="46" fill="#1f4fb8" font-weight="700" paint-order="stroke" stroke="#fff" stroke-width="8">{n}</text>')
        if n and "门" in n and p["kind"]!="road":
            q=[xy(*c) for c in g["coordinates"][0]]; X,Y=S(T((sum(a for a,b in q)/len(q), sum(b for a,b in q)/len(q))))
            o.append(f'<text x="{X}" y="{Y}" font-size="46" fill="#111" font-weight="700" paint-order="stroke" stroke="#fff" stroke-width="8">{n}</text>')
    X,Y=S(T((0,0))); o.append(f'<circle cx="{X}" cy="{Y}" r="26" fill="#ff5a1f" stroke="#fff" stroke-width="6"/><text x="{X+34}" y="{Y+14}" font-size="46" font-weight="700" fill="#ff5a1f" paint-order="stroke" stroke="#fff" stroke-width="8">能源站 A</text>')
    nx,ny=math.sin(r),math.cos(r)
    o.append(f'<g transform="translate({x1-x0-130:.0f},140)"><circle r="70" fill="#fff" stroke="#ddd" stroke-width="4"/><line x1="0" y1="0" x2="{nx*60:.0f}" y2="{-ny*60:.0f}" stroke="#d33" stroke-width="12" stroke-linecap="round"/><text x="{nx*100-16:.0f}" y="{-ny*100+16:.0f}" font-size="46" font-weight="700" fill="#d33">N</text></g>')
    o.append('</svg>')
    return f'<figure><figcaption>{title}</figcaption>'+"".join(o)+'</figure>'
img='/home/pac/.t3/userdata/attachments/14ed4503-d670-4acc-9443-4bee3190ad4b-9ef43580-753a-4609-88cd-19d698e3f42c.jpg'
html=f'''<style>.g{{display:grid;grid-template-columns:1fr 1fr;gap:16px;align-items:start}}figure{{margin:0}}figcaption{{font-weight:600;margin-bottom:8px}}img.shot{{width:100%;border-radius:8px;display:block}}.note{{margin-top:10px;color:var(--muted-foreground);font-size:13px}}</style>
<div class="g"><figure><figcaption>你的地图截图（北约朝右上）</figcaption><img class="shot" src="{img}"></figure>{plan(54.6,"我们的 OSM 数据，顺时针转 55°，和截图同朝向")}</div>
<p class="note">橙色 = 当前接入余热管网的 18 栋宿舍和 2 个食堂；能源站 A 在秋谷苑东侧。</p>'''
open('../page/compare.html','w',encoding='utf-8').write(html); print('ok', len(html))
