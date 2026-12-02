"""细节特写：在总装场景里拉近渲染能源站和接入点，用于检查建模细节（也可用于原理区块配图）。

用法（heatcore-v2/ 下，先跑过 build_blocks.py --site）：
  blender -b -P blender/closeups.py -- [--only dc_hp,tank] [--res 960] [--samples 32] [--out blender/models/closeups]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from heatcore import common, render

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default

OUT = os.path.abspath(arg('--out', os.path.join(common.ROOT, 'blender', 'models', 'closeups')))
RES, SAMPLES = int(arg('--res', 960)), int(arg('--samples', 32))
ONLY = [s for s in (arg('--only') or '').split(',') if s]

render.open_site()
lay = render.layout()
# 不再画地面光环：管网埋地，接入楼只在网页里用细线标出
render.stage()
user = lambda key: next(u for u in lay['users'] if key in u['name'])
d11, c2 = user('11号'), user('二食堂')
SHOTS = {   # 名称: (取景中心, 观察方向, 距离, 焦距)
    'dc_hp': ((6, -12, 4), (1, -0.9, 0.75), 48, 40),          # 算力舱 + 热泵机房 + 管桥
    'tank': ((6, 12, 5), (1, -0.7, 0.55), 50, 40),            # 蓄热罐 + 换热站 + 温室
    'cooler_power': ((28, -29, 3), (1, -1.0, 0.8), 40, 40),   # 干冷器 + 箱变
    'sub_dorm': ((d11['x'], d11['y'], 3), (1, -1, 0.7), 22, 40),     # 友园 11 号楼换热机组
    'canteen': ((c2['x'] - 2, c2['y'], 4), (1, 0.35, 0.55), 34, 35),  # 二食堂东墙接入（从东侧看）
}
for name, (c, v, d, lens) in SHOTS.items():
    if ONLY and name not in ONLY:
        continue
    render.camera(c, v, d, lens, name='cam_' + name)
    render.render(os.path.join(OUT, name + '.png'), res=RES, samples=SAMPLES)
