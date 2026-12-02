import sys, os
sys.path.insert(0, os.path.abspath('blender'))
import bpy
bpy.ops.wm.open_mainfile(filepath='blender/models/principle_site.blend')
from heatcore import common
objs = [o for c in bpy.data.collections if c.name.startswith('block_') for o in c.objects]
common.preview(os.path.abspath('blender/models/preview/site_A.png'), objs=objs, res=(1600, 1000), pad=1.1, direction=(1.0, -1.1, 0.85))
