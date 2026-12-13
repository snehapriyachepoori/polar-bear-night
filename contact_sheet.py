"""contact_sheet.py [dir]  -> dir/contact.jpg : every {frame}_{shot}.png of a check render, labelled time + shot."""
import sys, os, glob
from PIL import Image, ImageDraw, ImageFont
import timing
D = sys.argv[1] if len(sys.argv) > 1 else 'frames_check'
fs = sorted(glob.glob(os.path.join(D, '[0-9]*_*.png')))
desc = {n: w for n, a, b, sc, w in timing.SHOTS_FULL}
TW = 270; cols = 7
ims = []
for p in fs:
    im = Image.open(p).convert('RGB'); th = int(im.height * TW / im.width)
    ims.append((os.path.basename(p), im.resize((TW, th), Image.LANCZOS)))
TH = ims[0][1].height; LH = 44; rows = (len(ims) + cols - 1) // cols
sheet = Image.new('RGB', (cols * (TW + 8) + 8, rows * (TH + LH + 8) + 8), (25, 25, 30))
font = ImageFont.truetype('assets/Poppins-Bold.ttf', 15); small = ImageFont.truetype('assets/Poppins-Bold.ttf', 10)
d = ImageDraw.Draw(sheet)
for i, (n, im) in enumerate(ims):
    f, shot = n[:-4].split('_', 1); x = 8 + (i % cols) * (TW + 8); y = 8 + (i // cols) * (TH + LH + 8)
    sheet.paste(im, (x, y))
    d.text((x, y + TH + 2), f'{int(f) / timing.FPS:.1f}s  {shot}', fill=(255, 230, 120), font=font)
    d.text((x, y + TH + 22), desc.get(shot, '')[:48], fill=(200, 200, 210), font=small)
sheet.save(os.path.join(D, 'contact.jpg'), quality=88); print('contact', len(ims), sheet.size)
