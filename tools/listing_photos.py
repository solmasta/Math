"""Usage: python3 tools/listing_photos.py config.json
Builds three 2000x1600 Etsy listing photos from rendered page PNGs."""
import json, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
c = json.load(open(sys.argv[1]))
W, H = 2000, 1600
SEMI = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'; REG = '/usr/share/fonts/opentype/inter/Inter-Regular.otf'
pg = lambda n, s: (lambda im: im.resize((int(im.width*s), int(im.height*s))))(Image.open(f"{c['pngDir']}/p{n}.png").convert('RGB'))
def place(bg, im, x, y, angle=0):
    sh = Image.new('RGBA', (im.width+80, im.height+80), (0,0,0,0))
    ImageDraw.Draw(sh).rectangle([40,48,40+im.width,48+im.height], fill=(60,40,30,90))
    layer = sh.filter(ImageFilter.GaussianBlur(18)); layer.paste(im, (40,40))
    if angle: layer = layer.rotate(angle, expand=True, resample=Image.BICUBIC)
    bg.paste(layer, (x,y), layer)
def band(bg, a, b):
    d = ImageDraw.Draw(bg); d.rectangle([0,H-170,W,H], fill='#b5562f')
    d.text((W//2,H-110), a, font=ImageFont.truetype(SEMI,48), fill='white', anchor='mm')
    d.text((W//2,H-50), b, font=ImageFont.truetype(REG,34), fill='#fbe6da', anchor='mm')
out = c['outDir']; n = c['pages']
# 1 hero
bg = Image.new('RGB', (W,H), '#efe4d8'); h = c['hero']
place(bg, pg(h[2],0.95), 1080, 330, -6); place(bg, pg(h[1],0.95), 860, 270, -2); place(bg, pg(1,1.02), 180, 200, 3)
band(bg, *c['band1']); bg.save(f'{out}/listing-photo-1.jpg', quality=92)
# 2 what's inside
bg = Image.new('RGB', (W,H), '#efe4d8'); d = ImageDraw.Draw(bg)
d.text((W//2,90), "What's inside", font=ImageFont.truetype(SEMI,64), fill='#2b2724', anchor='mm')
best = None
for cols in range(3, 9):
    rows = -(-n // cols); gap = 30; rg = 50
    s = min((W-80-(cols-1)*gap)/cols/816, (H-170-170-40-(rows-1)*rg)/rows/1056)
    if not best or s > best[0]: best = (s, cols, rows)
s, cols, rows = best; tw, th = int(816*s), int(1056*s); gap = 30; rg = 50
for i in range(n):
    im = Image.open(f"{c['pngDir']}/p{i+1}.png").convert('RGB').resize((tw,th))
    x = (W-(cols*tw+(cols-1)*gap))//2 + (i%cols)*(tw+gap); y = 175 + (i//cols)*(th+rg)
    bg.paste(im, (x,y)); d.rectangle([x,y,x+tw,y+th], outline='#d9cfc5', width=2)
band(bg, *c['band2']); bg.save(f'{out}/listing-photo-2.jpg', quality=92)
# 3 close-up
bg = Image.new('RGB', (W,H), '#efe4d8'); d = ImageDraw.Draw(bg)
place(bg, pg(c['closeup'],1.25), 120, 90)
tf, bf = ImageFont.truetype(SEMI,72), ImageFont.truetype(REG,40)
tb = d.multiline_textbbox((0,0), c['closeTitle'], font=tf, spacing=12)
bb = d.multiline_textbbox((0,0), c['closeText'], font=bf, spacing=12)
total = (tb[3]-tb[1]) + 50 + (bb[3]-bb[1]); y0 = (H-170-total)//2
d.multiline_text((1290,y0), c['closeTitle'], font=tf, fill='#2b2724', spacing=12)
d.multiline_text((1290,y0+(tb[3]-tb[1])+50), c['closeText'], font=bf, fill='#6f6760', spacing=12)
band(bg, *c['band3']); bg.save(f'{out}/listing-photo-3.jpg', quality=92)
print('ok')
