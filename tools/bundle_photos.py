"""Usage: python3 tools/bundle_photos.py config.json
Builds three 2000x1600 Etsy photos for a bundle from each book's rendered cover PNG (p1.png)."""
import json, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
c = json.load(open(sys.argv[1]))
W, H = 2000, 1600
SEMI = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'; REG = '/usr/share/fonts/opentype/inter/Inter-Regular.otf'
SERIF = '/usr/share/fonts/truetype/crosextra/Caladea-Bold.ttf'
F = lambda p, s: ImageFont.truetype(p, s)
books = c['books']  # [{png, label, topic, pages, price}]
cover = lambda b, s: (lambda im: im.resize((int(im.width * s), int(im.height * s))))(Image.open(b['png']).convert('RGB'))
def place(bg, im, x, y, angle=0):
    sh = Image.new('RGBA', (im.width + 80, im.height + 80), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([40, 48, 40 + im.width, 48 + im.height], fill=(60, 40, 30, 90))
    layer = sh.filter(ImageFilter.GaussianBlur(18)); layer.paste(im, (40, 40))
    if angle: layer = layer.rotate(angle, expand=True, resample=Image.BICUBIC)
    bg.paste(layer, (int(x), int(y)), layer)
def band(bg, a, b):
    d = ImageDraw.Draw(bg); d.rectangle([0, H - 170, W, H], fill='#b5562f')
    d.text((W // 2, H - 110), a, font=F(SEMI, 48), fill='white', anchor='mm')
    d.text((W // 2, H - 50), b, font=F(REG, 34), fill='#fbe6da', anchor='mm')
n = len(books); total = sum(b['price'] for b in books); pages = sum(b['pages'] for b in books)
out = c['outDir']

# 1 hero: fanned covers + bundle title
bg = Image.new('RGB', (W, H), '#efe4d8'); d = ImageDraw.Draw(bg)
d.text((W // 2, 120), c['title'], font=F(SERIF, 92), fill='#2b2724', anchor='mm')
d.text((W // 2, 215), c['subtitle'], font=F(REG, 40), fill='#6f6760', anchor='mm')
s = 0.78 if n <= 3 else 0.68 if n == 4 else 0.6
cw = 816 * s; span = min(W - 260 - cw, (n - 1) * cw * 0.72); x0 = (W - (span + cw)) / 2 - 40
for i, b in enumerate(books):
    t = i / (n - 1) if n > 1 else 0.5
    ang = (0.5 - t) * (5 * (n - 1)); yy = 330 + abs(t - 0.5) * 90
    place(bg, cover(b, s), x0 + t * span, yy, ang)
band(bg, f"{n} WORKBOOKS  ·  {pages} PAGES  ·  ANSWER KEYS INCLUDED", f"Save ${total - c['price']} compared with buying them separately")
bg.save(f'{out}/listing-photo-1.jpg', quality=92)

# 2 what's inside: covers in a row with labels
bg = Image.new('RGB', (W, H), '#efe4d8'); d = ImageDraw.Draw(bg)
d.text((W // 2, 100), "What's inside", font=F(SEMI, 64), fill='#2b2724', anchor='mm')
gap = 50; tw = min(520, (W - 160 - (n - 1) * gap) / n); s = tw / 816; th = 1056 * s
blockh = th + 40 + 52 + 2 * 44 + 60; x0 = (W - (n * tw + (n - 1) * gap)) / 2; y0 = 170 + (H - 170 - 170 - blockh) / 2 + 20
for i, b in enumerate(books):
    x = x0 + i * (tw + gap); im = cover(b, s); bg.paste(im, (int(x), int(y0))); d.rectangle([x, y0, x + tw, y0 + th], outline='#d9cfc5', width=2)
    cx = x + tw / 2; ty = y0 + th + 40
    d.text((cx, ty), b['label'], font=F(SEMI, 46), fill='#2b2724', anchor='mm')
    for j, line in enumerate(b['topic'].split('\n')):
        d.text((cx, ty + 58 + j * 44), line, font=F(REG, 36), fill='#6f6760', anchor='mm')
    d.text((cx, ty + 58 + len(b['topic'].split('\n')) * 44 + 20), f"{b['pages']} pages", font=F(SEMI, 34), fill='#b5562f', anchor='mm')
band(bg, "Practice pages, word problems, progress tracker, certificate", "Full answer keys in every book · Print as many copies as you need")
bg.save(f'{out}/listing-photo-2.jpg', quality=92)

# 3 value
bg = Image.new('RGB', (W, H), '#efe4d8'); d = ImageDraw.Draw(bg)
lh = 100; content = 150 + n * lh + 60 + 120 + 70; top = (H - 170 - content) / 2
d.rounded_rectangle([300, top - 30, W - 300, top + content + 30], 30, fill='#fffdfa', outline='#d9cfc5', width=3)
d.text((W // 2, top + 60), "Bundle and save", font=F(SERIF, 88), fill='#2b2724', anchor='mm')
row = top + 150
for b in books:
    d.text((400, row + lh / 2), f"{b['label']}: {b['short']}", font=F(REG, 46), fill='#2b2724', anchor='lm')
    d.text((W - 400, row + lh / 2), f"${b['price']}", font=F(SEMI, 46), fill='#2b2724', anchor='rm')
    d.line([400, row + lh, W - 400, row + lh], fill='#ece3d9', width=2); row += lh
row += 60
d.text((400, row), "Separately", font=F(REG, 46), fill='#6f6760', anchor='lm')
tb = d.textbbox((W - 400, row), f"${total}", font=F(SEMI, 50), anchor='rm'); d.text((W - 400, row), f"${total}", font=F(SEMI, 50), fill='#6f6760', anchor='rm')
d.line([tb[0] - 6, row, tb[2] + 6, row], fill='#b5562f', width=5)
row += 120
d.text((400, row), "Bundle price", font=F(SEMI, 60), fill='#b5562f', anchor='lm')
d.text((W - 400, row), f"${c['price']}", font=F(SEMI, 100), fill='#b5562f', anchor='rm')
band(bg, f"You save ${total - c['price']}", "One purchase · Instant download · Every grade ready when you are")
bg.save(f'{out}/listing-photo-3.jpg', quality=92)
print('ok')
