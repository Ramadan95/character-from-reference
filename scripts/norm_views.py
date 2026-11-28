# Bring several views of one part (e.g. front and back) to one canvas: upright, same size, centred.
# Then put them side by side on one check sheet, to compare before spending generator credits.
#   py norm_views.py <out_dir> <view1.png> [<view2.png> ...] [size=1024] [fill=0.80] [upright=1]
# Each input is written to <out_dir>/<name>_norm.png; the check sheet is <out_dir>/_check_views.jpg.
import sys, os, numpy as np
from PIL import Image

def mask_of(im):
    a = np.asarray(im.convert('RGB')).astype(int)
    return (255 - a).max(axis=2) > 22          # anything that is not the white paper

def axis_angle(m):
    ys, xs = np.nonzero(m); p = np.stack([xs - xs.mean(), ys - ys.mean()], 1)
    w, v = np.linalg.eigh(p.T @ p); d = v[:, 1]
    if d[1] < 0: d = -d
    return float(np.degrees(np.arctan2(d[0], d[1])))   # tilt of the long axis from the vertical

def norm(path, out, size=1024, fill=0.80, upright=True):
    im = Image.open(path).convert('RGB'); m = mask_of(im); ang = axis_angle(m) if upright else 0.0
    if abs(ang) > 1.0:
        im = im.rotate(-ang, resample=Image.BICUBIC, expand=True, fillcolor=(255, 255, 255)); m = mask_of(im)
    ys, xs = np.nonzero(m); box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1); crop = im.crop(box)
    k = size * fill / max(crop.height, crop.width)          # the LONGER side fills `fill` of the canvas (a wide ring overflowed when only the height counted)
    crop = crop.resize((max(1, round(crop.width * k)), max(1, round(crop.height * k))), Image.LANCZOS)
    cv = Image.new('RGB', (size, size), (255, 255, 255)); cv.paste(crop, ((size - crop.width) // 2, (size - crop.height) // 2)); cv.save(out)
    print(os.path.basename(path), 'tilt %.1f' % ang, 'box', crop.size)

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if '=' not in a]
    opts = dict(a.split('=', 1) for a in sys.argv[1:] if '=' in a)
    if len(args) < 2: sys.exit(__doc__ or 'usage: py norm_views.py <out_dir> <view1.png> [<view2.png> ...] [size=1024] [fill=0.80] [upright=1]')
    out_dir, views = args[0], args[1:]
    size = int(opts.get('size', 1024)); fill = float(opts.get('fill', 0.80)); upright = opts.get('upright', '1') not in ('0', 'false', 'no')
    os.makedirs(out_dir, exist_ok=True)
    outs = []
    for v in views:
        o = os.path.join(out_dir, os.path.splitext(os.path.basename(v))[0] + '_norm.png')
        norm(v, o, size, fill, upright); outs.append(o)
    ims = [Image.open(o) for o in outs]
    sh = Image.new('RGB', (size * len(ims), size), (255, 255, 255))
    for i, im in enumerate(ims): sh.paste(im, (size * i, 0))
    k = 600 / size
    sh.resize((round(sh.width * k), 600), Image.LANCZOS).save(os.path.join(out_dir, '_check_views.jpg'), quality=90)
    print('check sheet ->', os.path.join(out_dir, '_check_views.jpg'))
