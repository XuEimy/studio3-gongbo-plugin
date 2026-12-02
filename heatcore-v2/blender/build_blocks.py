"""把每个区块分别建成独立的 .blend，并可选输出 Workbench 白模预览（检查用，非正式渲染）。

用法（在 heatcore-v2/ 下）：
  blender -b -P blender/build_blocks.py -- [--only compute,greenhouse] [--campus] [--site] [--preview] [--out blender/models]

输出：
  blender/models/<区块>.blend            每个区块一个文件，集合名 block_<区块>，根物体 <区块>.root
  blender/models/campus.blend            嘉定校区全部建筑白膜，每栋一个对象（--campus）
  blender/models/principle_site.blend    嘉定校区总装：全校白膜 + 各区块 + 管线（--site）
  blender/models/preview/<名>.png        白模预览（--preview）
  public/assets/principle/site-layout.json  摆位与管线数据，网页原理区块的平面图读这份（--site）
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from heatcore import common
from heatcore.blocks import BLOCKS

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default

OUT = os.path.abspath(arg('--out', os.path.join(common.ROOT, 'blender', 'models')))
ONLY = [s for s in (arg('--only') or '').split(',') if s]
PREVIEW = '--preview' in argv
SITE = '--site' in argv
CAMPUS = '--campus' in argv
os.makedirs(os.path.join(OUT, 'preview'), exist_ok=True)


def save(name):
    bpy.context.preferences.filepaths.save_version = 0      # 不生成 .blend1 备份
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, name + '.blend'), compress=True)


# 不带参数：建全部区块；--site / --campus：只建对应场景；--only a,b,site：按名单
names = [n for n in ONLY if n not in ('site', 'campus')] if ONLY else ([] if (SITE or CAMPUS) else list(BLOCKS))
for name in names:
    common.reset()
    BLOCKS[name].build()
    save(name)
    print(f'[block] {name}: {len(bpy.data.objects)} objects')
    if PREVIEW:
        common.preview(os.path.join(OUT, 'preview', name + '.png'))

if CAMPUS or 'campus' in ONLY:
    from heatcore import campus
    common.reset()
    col, n = campus.build()
    save('campus')
    print(f'[campus] {n} buildings')
    if PREVIEW:
        common.preview(os.path.join(OUT, 'preview', 'campus.png'), res=(1800, 1100), pad=1.05)

if SITE or 'site' in ONLY:
    from heatcore import site
    common.reset()
    site.build()
    save('principle_site')
    layout = os.path.join(common.ROOT, 'public', 'assets', 'principle', 'site-layout.json')
    os.makedirs(os.path.dirname(layout), exist_ok=True)
    site.export_layout(layout)
    print(f'[site] layout -> {layout}')
    print(f'[site] principle_site: {len(bpy.data.objects)} objects')
    if PREVIEW:
        common.preview(os.path.join(OUT, 'preview', 'principle_site.png'), res=(1600, 1000))
