import sys, os
sys.path.insert(0, os.path.abspath('blender'))
import bpy
bpy.ops.wm.open_mainfile(filepath='blender/models/principle_site.blend')
from heatcore import common
common.preview(os.path.abspath('blender/models/preview/site_top.png'), res=(1200, 1050), direction=(0.0, 0.0, 1.0), pad=1.02)
