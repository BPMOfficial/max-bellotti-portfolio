"""Adds the rod's exit to the page's image sequence and cuts the scroll bar's pictures. Run after encode.py.

  python encode_exit.py <render dir> <site public dir>

Render dir holds plate-d, fly-d, plate-m, fly-m, bar and nut, as written by exit.py. Prints the numbers src/lib/lathe.ts needs.
"""
import glob, io, os, sys
from PIL import Image, ImageChops

SRC, DST = sys.argv[1:3]
argv, sys.argv = sys.argv, [sys.argv[0], os.devnull, os.path.join(DST, "seq/lathe")]
from encode import PAGE, blend, ramp            # with no source folder it only lends its functions
FIRST = {"d": 192, "m": 191}


def save(im, path, hi):
    for q in range(84, 40, -4):
        b = io.BytesIO()
        im.save(b, "WEBP", quality=q, method=6)
        if b.tell() <= hi:
            break
    open(path, "wb").write(b.getvalue())
    return b.tell()


for cut in "dm":
    out = os.path.join(DST, "seq/lathe", cut)
    room = blend(os.path.join(SRC, f"plate-{cut}/plate.png"), 95, cut)
    page = Image.new("RGB", room.size, PAGE)
    mask = blend(Image.new("RGB", room.size, "white"), 95, cut).convert("L")
    fly = sorted(glob.glob(os.path.join(SRC, f"fly-{cut}/*.png")))
    total = 0
    for i, p in enumerate(fly):
        u = (i + 1) / len(fly)
        rod = Image.open(p).convert("RGBA")
        soft = ImageChops.lighter(mask, Image.new("L", mask.size, round(255 * ramp(u, .45, .85))))
        rod.putalpha(ImageChops.multiply(rod.getchannel("A"), soft))
        im = Image.blend(room, page, ramp(u, .42, .85)).convert("RGBA")
        im.alpha_composite(rod)
        total += save(im.convert("RGB"), os.path.join(out, f"{FIRST[cut] + i:04d}.webp"), 60e3 if cut == "d" else 35e3)
    page.save(os.path.join(out, f"{FIRST[cut] + len(fly):04d}.webp"), "WEBP", quality=90)
    a = Image.open(fly[-1]).getchannel("A").point(lambda v: 255 * (v > 127))
    x0, y0, x1, y1 = a.getbbox()
    w, h = a.size
    print(cut, "count", FIRST[cut] + len(fly), "x", round((x0 + x1) / 2 / w, 4), "shank", round((x1 - x0) / w, 4), "top", round(y0 / h, 4), "bottom", round(y1 / h, 4), total // 1000, "KB")

rod = os.path.join(DST, "rod")
os.makedirs(rod, exist_ok=True)
bar = Image.open(os.path.join(SRC, "bar/sprite.png"))
W = 160
for name, y0, y1, h in (("cap", 20, 34, 7), ("thread", 60, 149.8, 45), ("neck", 345, 502, 78), ("shank", 502, 1100, 299)):
    bar.resize((W, h), Image.LANCZOS, box=(20, y0, 340, y1)).save(os.path.join(rod, name + ".webp"), "WEBP", quality=90)
strip = Image.new("RGBA", (96 * 12, 48))
for i in range(12):
    strip.paste(Image.open(os.path.join(SRC, f"nut/nut{i:02d}.png")).resize((96, 48), Image.LANCZOS), (96 * i, 0))
strip.save(os.path.join(rod, "nut.webp"), "WEBP", quality=90)
print("rod", sum(os.path.getsize(p) for p in glob.glob(rod + "/*")) // 1000, "KB")
