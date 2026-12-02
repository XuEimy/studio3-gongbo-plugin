import json, math, sys
d=json.load(open("public/data/campus.geojson"))
A=(121.21385,31.28978)
def xy(lon,lat): return ((lon-A[0])*111320*math.cos(math.radians(A[1])), (lat-A[1])*110574)
polys=[]; roads=[]
for f in d["features"]:
    p=f["properties"]; g=f["geometry"]
    if p["kind"] in ("building","water") and g["type"]=="Polygon":
        polys.append((p["kind"],p.get("name") or p["osm_id"],[xy(*c) for c in g["coordinates"][0]]))
    if p["kind"]=="road" and g["type"]=="LineString":
        roads.append((float(p.get("width") or 4),[xy(*c) for c in g["coordinates"]]))
def inside(pt,r):
    x,y=pt;c=False
    for i in range(len(r)):
        x1,y1=r[i];x2,y2=r[i-1]
        if (y1>y)!=(y2>y) and x<(x2-x1)*(y-y1)/(y2-y1)+x1: c=not c
    return c
def segd(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy or 1)))
    return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
def check(name,cx,cy,w,dp,rot=0):
    if abs(math.sin(rot))>0.7: w,dp=dp,w
    pts=[(cx+sx*w/2*k1, cy+sy*dp/2*k2) for sx in (-1,0,1) for sy in (-1,0,1) for k1 in (1,) for k2 in (1,)]
    pts+= [(cx+w/2*t, cy+dp/2*s) for t in (-0.5,0.5) for s in (-1,1)]+[(cx+w/2*s, cy+dp/2*t) for t in (-0.5,0.5) for s in (-1,1)]
    bad=set()
    for p in pts:
        for k,n,r in polys:
            if inside(p,r): bad.add(f"{k}:{n}")
        for wd,line in roads:
            if any(segd(p,a,b)<wd/2+0.5 for a,b in zip(line,line[1:])): bad.add("road"); break
    print(f"{name:12} ({cx:6.1f},{cy:6.1f}) {w:5.1f}x{dp:5.1f}  ", "OK" if not bad else "CONFLICT "+", ".join(sorted(bad)))
L=json.loads(sys.argv[1])
for it in L: check(*it)
