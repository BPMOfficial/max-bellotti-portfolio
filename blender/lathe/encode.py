"""Turns the rendered PNGs into the page's image sequence.

  python encode.py <render dir> <site public/seq/lathe dir>

Fades every edge to black, then lifts black to the page colour (#0a0b0d) so the picture has no border.
"""
import glob, io, os, sys
from PIL import Image, ImageChops

SRC, DST = sys.argv[1:3]
PAGE = (10, 11, 13)


def ramp(x, a, b):
    u = min(max((x - a) / (b - a), 0), 1)
    return u * u * (3 - 2 * u)


def line(n, f, size):
    """A mask that varies along one axis only."""
    m = Image.new("L", (n, 1))
    m.putdata([round(255 * f(i / (n - 1))) for i in range(n)])
    return m.resize(size, Image.NEAREST)


def blend(path, t, cut):
    im = (path if isinstance(path, Image.Image) else Image.open(path)).convert("RGB")
    w, h = im.size
    quiet = .85 * (1 - ramp(t, 22, 34)) if cut == "d" else 0       # keep the headline's side calm until the camera moves in
    fx, fy = (.17, .15) if cut == "d" else (.15, .11)
    across = line(w, lambda x: ramp(x, 0, fx) * ramp(1 - x, 0, fx) * (1 - quiet * (1 - ramp(x, .30, .46))), im.size)
    down = line(h, lambda y: ramp(y, 0, fy) * ramp(1 - y, 0, fy), im.size[::-1]).transpose(Image.ROTATE_270)
    corner = Image.radial_gradient("L").resize(im.size, Image.BICUBIC).point([round(255 * (1 - ramp(v / 255, .42, 1.0))) for v in range(256)])
    mask = ImageChops.multiply(ImageChops.multiply(across, down), corner)
    return ImageChops.screen(ImageChops.multiply(im, Image.merge("RGB", [mask] * 3)), Image.new("RGB", im.size, PAGE))


for cut, lo, hi in (("d", 30e3, 60e3), ("m", 20e3, 35e3)):
    f = sorted(glob.glob(os.path.join(SRC, cut, "*.png")))
    os.makedirs(os.path.join(DST, cut), exist_ok=True)
    sizes = []
    for i, p in enumerate(f):
        im = blend(p, i * 95 / max(1, len(f) - 1), cut)
        for q in range(86, 40, -4):
            b = io.BytesIO()
            im.save(b, "WEBP", quality=q, method=6)
            if b.tell() <= hi:
                break
        open(os.path.join(DST, cut, os.path.basename(p)[:-4] + ".webp"), "wb").write(b.getvalue())
        sizes.append(b.tell())
    if sizes:
        print(cut, len(sizes), "frames", sum(sizes) // 1000, "KB total, min/mean/max", min(sizes) // 1000, sum(sizes) // len(sizes) // 1000, max(sizes) // 1000)
for p in glob.glob(os.path.join(SRC, "poster", "*.png")):
    im = blend(p, 95, "d")
    im.save(os.path.join(DST, "poster.jpg"), quality=88, optimize=True, progressive=True)
    print("poster", im.size, os.path.getsize(os.path.join(DST, "poster.jpg")) // 1000, "KB")
