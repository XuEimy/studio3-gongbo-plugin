"""快速检查：单独建某座站（或温室 / 换热小室），出 Workbench 预览。用法：blender -b -P blender/station_preview.py -- B"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from heatcore import common, station_real, render
sid = sys.argv[sys.argv.index('--') + 1]
common.reset()
OUT = os.path.join(common.ROOT, 'blender', 'models', 'station_real')
if sid == 'kiosk':
    station_real.kiosk('test'); c, v, d = (0, 0, 1.2), (1, -1.2, 0.8), 9
elif sid == 'gh':
    station_real.greenhouse('test'); c, v, d = (0, 0, 2), (0.9, -1.0, 0.8), 30
else:
    station_real.yard(sid); st = station_real.STATIONS[sid]
    cx, cy = station_real.to_world(sid, 5, 8); c, v, d = (cx, cy, 0), (-0.5, -1.0, 1.1), 85
render.camera(c, v, d, 35, name='cam')
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.show_shadows = True
sc.render.resolution_x, sc.render.resolution_y = 1100, 700
sc.render.filepath = os.path.join(OUT, f'pv_{sid}.png'); bpy.ops.render.render(write_still=True)
print('ok', sid, len(sc.objects))
