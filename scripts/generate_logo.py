from pathlib import Path
from PIL import Image, ImageDraw

size = 1024
grad_small = Image.new("RGB", (64, 64))
for y in range(64):
    for x in range(64):
        t = (x + y) / 126.0
        r = int(30 + (37 - 30) * t)
        g = int(58 + (99 - 58) * t)
        b = int(138 + (235 - 138) * t)
        grad_small.putpixel((x, y), (r, g, b))

grad = grad_small.resize((size, size), Image.Resampling.BICUBIC).convert("RGBA")
mask = Image.new("L", (size, size), 0)
ImageDraw.Draw(mask).rounded_rectangle((32, 32, 992, 992), radius=220, fill=255)

img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
img.paste(grad, (0, 0), mask)

draw = ImageDraw.Draw(img)
white = (255, 255, 255, 255)
draw.rounded_rectangle((181, 242, 259, 682), radius=14, fill=white)
draw.rounded_rectangle((181, 242, 471, 320), radius=14, fill=white)
draw.rounded_rectangle((181, 423, 431, 501), radius=14, fill=white)
draw.rounded_rectangle((181, 604, 471, 682), radius=14, fill=white)
draw.polygon(
    [(526, 242), (607, 242), (684, 524), (761, 242), (842, 242), (722, 682), (646, 682)],
    fill=white,
)
draw.rounded_rectangle((342, 746, 682, 782), radius=18, fill=(16, 185, 129, 255))

out = Path(__file__).resolve().parent.parent / "assets" / "ev-logo.png"
out.parent.mkdir(parents=True, exist_ok=True)
img.resize((256, 256), Image.Resampling.LANCZOS).save(out)
print("Saved:", out)