import sys, os
sys.path.insert(0, os.path.abspath('blender'))
import bpy
bpy.ops.wm.open_mainfile(filepath='blender/models/principle_site.blend')
from heatcore import common
blocks = [o for c in bpy.data.collections if c.name.startswith('block_') for o in c.objects]
P = lambda n: os.path.abspath(f'blender/models/preview/{n}.png')
common.preview(P('site_net_top'), objs=blocks, res=(1400, 1500), direction=(0, 0, 1), pad=1.04)
common.preview(P('site_net_iso'), objs=blocks, res=(1800, 1100), direction=(1.0, -1.15, 0.9), pad=1.02)
plant = [o for c in bpy.data.collections if c.name.startswith('block_') and not c.name.startswith(('block_substation', 'block_site', 'block_canteen')) for o in c.objects]
common.preview(P('site_plant'), objs=plant, res=(1600, 1000), direction=(1.0, -1.2, 0.8), pad=1.15)
