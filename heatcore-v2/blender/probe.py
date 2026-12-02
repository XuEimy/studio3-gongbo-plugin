import os, sys, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from heatcore import render
from mathutils import Vector
render.open_site()
dg = bpy.context.evaluated_depsgraph_get()
for x, y in ((-215.0, 50.0), (-235.0, 40.0)):
    o = Vector((x, y, 50)); d = Vector((0, 0, -1))
    hit = bpy.context.scene.ray_cast(dg, o, d)
    ok, loc, nor, idx, ob, mx = hit
    if ok:
        ev = ob.evaluated_get(dg); me = ev.data
        poly = me.polygons[idx] if idx < len(me.polygons) else None
        mat = me.materials[poly.material_index].name if poly and me.materials else None
        print('HIT', x, y, ob.name, round(loc.z, 3), 'normal', tuple(round(v, 2) for v in nor), 'mat', mat)
