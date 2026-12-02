import bpy, numpy as np, sys
src, dst, hexbg = sys.argv[sys.argv.index('--')+1:][:3]
img = bpy.data.images.load(src)
w, h = img.size
a = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
bg = [int(hexbg[i:i+2], 16)/255 for i in (1,3,5)]
bg = [v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4 for v in bg]
al = a[..., 3:4]
# Blender 的 PNG 为预乘外的直通 alpha 读入；按直通合成
out = a[..., :3]*al + np.array(bg, dtype=np.float32)*(1-al)
res = np.concatenate([out, np.ones((h, w, 1), np.float32)], axis=2)
o = bpy.data.images.new('o', w, h); o.pixels = res.ravel().tolist()
o.filepath_raw = dst; o.file_format = 'PNG'; o.save()
print('ok', a[..., 3].min(), a[..., 3].max())
