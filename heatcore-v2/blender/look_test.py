"""对比白膜色调方案：在 hero 机位截一块局部，小图快速渲染。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from heatcore import common, render
argv = sys.argv[sys.argv.index('--') + 1:]
name, out = argv[0], argv[1]
render.open_site(); lay = render.layout(); render.halos(lay); render.stage(); render.look(name)
render.camera((-10, -4, 4), (1, -0.6, 0.62), 145, 35)
scene = bpy.context.scene
scene.render.use_border = True; scene.render.use_crop_to_border = True
scene.render.border_min_x, scene.render.border_max_x, scene.render.border_min_y, scene.render.border_max_y = 0.3, 0.8, 0.2, 0.75
render.render(out, res=1600, samples=32)
