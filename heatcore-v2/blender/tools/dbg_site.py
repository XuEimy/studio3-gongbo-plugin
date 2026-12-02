import bpy
bpy.ops.wm.open_mainfile(filepath='blender/models/principle_site.blend')
for o in bpy.data.objects:
    if o.name.startswith('site.imprint'):
        me = o.data
        big = [(round(p.area), [tuple(round(c, 1) for c in me.vertices[v].co[:2]) for v in p.vertices], round(p.center.z, 2)) for p in me.polygons if p.area > 800]
        print(o.name, len(me.polygons), 'faces; big:', len(big))
        for b in big[:6]:
            print('   ', b)
