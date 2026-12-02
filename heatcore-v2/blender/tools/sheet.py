import bpy, numpy as np, sys
args = sys.argv[sys.argv.index('--')+1:]
out, cols, files = args[0], int(args[1]), args[2:]
imgs = []
for f in files:
    im = bpy.data.images.load(f); w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
    imgs.append(a[::2, ::2])  # 缩小一半
h, w = imgs[0].shape[:2]
rows = (len(imgs) + cols - 1) // cols
sheet = np.ones((rows * h, cols * w, 4), np.float32)
for i, a in enumerate(imgs):
    r, c = divmod(i, cols)
    sheet[(rows - 1 - r) * h:(rows - r) * h, c * w:(c + 1) * w] = a   # Blender 像素原点在左下
o = bpy.data.images.new('s', cols * w, rows * h); o.pixels = sheet.ravel().tolist()
o.filepath_raw = out; o.file_format = 'PNG'; o.save()
