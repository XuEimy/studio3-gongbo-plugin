import sys, os, math
sys.path.insert(0, os.path.abspath('blender'))
import bpy
bpy.ops.wm.open_mainfile(filepath='blender/models/principle_site.blend')
from heatcore import common
P = lambda n: os.path.abspath(f'blender/models/preview/{n}.png')
which = sys.argv[sys.argv.index('--') + 1]
inst = [o for o in bpy.data.objects if o.name.startswith(('env.tree', 'env.lamp'))]
def frame(pts):
    me = bpy.data.meshes.new('f'); me.from_pydata(pts, [], []); fo = bpy.data.objects.new('frame_box', me)
    bpy.context.scene.collection.objects.link(fo); return fo
if which == 'campus':
    for o in inst: o.hide_render = True
    fo = frame([(-1250, -1150, 0), (420, -1150, 0), (420, 430, 0), (-1250, 430, 0), (-400, -300, 30)])
    common.preview(P('env_campus'), objs=[fo], res=(1600, 1000), direction=(0.55, -1.0, 0.75), pad=1.0)
else:
    cx, cy = -20, 0
    for o in inst: o.hide_render = math.hypot(o.location.x - cx, o.location.y - cy) > 200
    fo = frame([(-90, -70, 0), (50, -70, 0), (50, 70, 0), (-90, 70, 0), (-20, 0, 25)])
    common.preview(P('env_station_a'), objs=[fo], res=(1400, 875), direction=(1.0, -1.1, 0.8), pad=1.0)
