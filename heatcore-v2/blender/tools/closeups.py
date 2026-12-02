import sys, os
sys.path.insert(0, os.path.abspath('blender'))
import bpy
bpy.ops.wm.open_mainfile(filepath='blender/models/campus.blend')
from heatcore import common
want = ['同济大学嘉定校区图书馆', '友园11号楼', '嘉定同济体育中心', 'way/266341640/0', '智信馆（电子与信息工程学院）', '朋园1号公寓', '同济大学嘉定校区小别墅', '同济大学风洞中心']
out = []
for w in want:
    o = bpy.data.objects.get('bldg.' + w)
    if not o:
        print('missing', w); continue
    for x in bpy.data.objects:
        x.hide_render = (x != o)
    path = os.path.abspath(f'blender/models/preview/c_{len(out)}.png')
    common.preview(path, objs=[o], res=(900, 675), pad=1.12)
    out.append(path)
    print('ok', w, o.get('style'), round(o.get('height', 0), 1))
open('../closeups.txt', 'w').write('\n'.join(out))
