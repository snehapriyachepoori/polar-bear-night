"""Finishing pass: dissolves + stickers + captions -> final/{f:04d}.png
usage: python post.py [first] [last]

Reads (all in the project folder):
  shots.json    [["A", 0.0, 3.2], ["B", 3.2, 6.0], ...]   same list as anim.py SHOTS
  words.json    from tts.py
  stickers.json list of sticker dicts (see STICKERS below); optional
  style.json    {"mode": "build"} (bru3D) or {"mode": "invent"} (Most Important Invention); optional

STICKERS (times in seconds, x/y as 0-1 of the frame):
  {"t":[4.2,7.0], "kind":"label",  "text":"the whelping box", "x":0.5, "y":0.30}   yellow-outlined part name
  {"t":[..], "kind":"tag",    "text":"20 gal", "sub":"76 L", "x":0.45, "y":0.28}   number tag with small unit line
  {"t":[..], "kind":"danger", "text":"the power goes out", "x":0.5, "y":0.35}      red warning words
  {"t":[..], "kind":"check",  "x":0.5, "y":0.45}   green tick      {"kind":"cross"}  red X
  {"t":[..], "kind":"ff",     "text":"day 3", "x":0.08, "y":0.07}  fast-forward time skip
  {"t":[..], "kind":"bar",    "text":"4-6 weeks", "k":[0.0,1.0], "x":0.5, "y":0.24}   progress bar filling over t
  {"t":[..], "kind":"inset",  "img":"insets/wild.png", "x":0.25, "y":0.16, "w":0.34}   rounded picture card
  {"t":[..], "kind":"arrow",  "pts":[[0.3,0.6],[0.5,0.5]], "color":"red"}   arrow (red/green/blue/white)
  {"t":[..], "kind":"vs",     "text":"red", "text2":"pink", "x":0.5, "y":0.32}   A -> B swap words
  {"t":[..], "kind":"pause",  "x":0.12, "y":0.08}   white II pause icon (top left, before a rewind)
  {"t":[..], "kind":"rewind", "x":0.12, "y":0.08}   white << icon + moving white VHS streak lines over the frame
                              (use motion.rewind_windows(REWINDS) for t; put the red cross + pause 0.3-0.5 s before)
  {"t":[..], "kind":"sparkle","x":0.5, "y":0.4, "r":0.12}   white 4-point stars twinkling where a part appeared
  {"t":[..], "kind":"flash", "k":0.9}   white full-frame flash, peaks mid-window (3 frames: microscope dive)
  {"t":[..], "kind":"subscribe", "x":0.5, "y":0.66}   channel subscribe pop-up: red SUBSCRIBE + bell, a pointer
                              clicks at 45 %, turns grey SUBSCRIBED, bell rings (2.0-2.4 s, once per video;
                              sfx: click at a+0.45*dur, ding at a+0.5*dur)
Every sticker pops in with a small scale bounce and fades out over 0.15 s.
"""
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ = os.getcwd()
FPS = 60; W, H = 1440, 2560
def sp(v): return max(1, int(round(v * W / 1080)))   # pixel sizes were designed at 1080 wide: scale them with W

def _load(n, d):
    p = os.path.join(PROJ, n)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else d

SHOTS = _load('shots.json', [])
WORDS = _load('words.json', [])
STICK = _load('stickers.json', [])
MODE = _load('style.json', {}).get('mode', 'build')
GRADES = _load('style.json', {}).get('grades', [])
CAP = _load('style.json', {}).get('captions', MODE)   # 'build' | 'invent' | 'center' (Leox style: centre, spoken word yellow)
XF = _load('style.json', {}).get('xf', 0.1)  # dissolve half-length (s); 0 = hard cut (screenplay-guide.md)
FONT_P = os.path.join(ROOT, '..', 'assets', 'Poppins-Bold.ttf')
if not os.path.exists(FONT_P): FONT_P = os.path.join(PROJ, 'assets', 'Poppins-Bold.ttf')
_fc = {}
def font(px):
    px = int(px)
    if px not in _fc: _fc[px] = ImageFont.truetype(FONT_P, px)
    return _fc[px]

def sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def pop(t, a, b):
    """scale and alpha for a sticker shown from a to b"""
    if t < a or t > b: return 0.0, 0.0
    u = (t - a) / 0.22
    s = 1.0 if u >= 1 else (sm(u) * 1.12 if u < 0.7 else 1.12 - 0.12 * (u - 0.7) / 0.3)
    al = min(1.0, (t - a) / 0.08, (b - t) / 0.15)
    return max(s, 0.01), max(0.0, al)

def plan(f):
    t = f / FPS; out = []
    for n, a, b in SHOTS:
        if a <= t < b: out = [(n, 1.0)]
    for i in range(1, len(SHOTS)):
        bnd = SHOTS[i][1]
        if abs(t - bnd) < XF:
            k = sm((t - bnd + XF) / (2 * XF)); out = [(SHOTS[i - 1][0], 1 - k), (SHOTS[i][0], k)]
    if not out and SHOTS: out = [(SHOTS[-1][0], 1.0)]
    return t, out

# ------------------------------------------------------------------ captions
def caption_chunks():
    """build mode: 1-2 words per chunk. invent mode: 2-5 word phrases with karaoke highlight."""
    ch = []; cur = []
    lim = 2 if CAP in ('build', 'center', 'codebruh') else 4
    for w in WORDS:
        cur.append(w)
        end_sent = w['w'].endswith(('.', '?', '!', ','))
        if len(cur) >= lim or end_sent:
            ch.append(cur); cur = []
    if cur: ch.append(cur)
    return ch
CHUNKS = caption_chunks()

def draw_caption(im, t):
    cur = None
    for i, c in enumerate(CHUNKS):
        nxt = CHUNKS[i + 1][0]['s'] if i + 1 < len(CHUNKS) else c[-1]['e'] + 0.4
        if c[0]['s'] - 0.03 <= t < nxt - 0.03: cur = c
    if not cur: return im
    d = ImageDraw.Draw(im)
    clean = lambda s: s.strip(' .,!?;:"').lower() if CAP == 'build' else s.strip(' ,;:"')
    if CAP == 'center':           # Leox style: big words in the centre, the spoken word yellow
        F = font(W * 0.080); sw = sp(10); y = H * 0.54
        parts = [clean(w['w']) for w in cur]
        widths = [d.textlength(p + ' ', font=F) for p in parts]
        x = (W - sum(widths) + d.textlength(' ', font=F)) / 2
        for w, p, wd in zip(cur, parts, widths):
            on = w['s'] - 0.03 <= t < w['e'] + 0.05
            d.text((x, y), p, font=F, fill=(255, 214, 40) if on else (255, 255, 255), stroke_width=sw, stroke_fill=(18, 16, 20))
            x += wd
    elif CAP == 'codebruh':       # Code Bruh: white 1-2 words at ~70 % height, thick dark outline
        txt = ' '.join(clean(w['w']) for w in cur); F = font(W * 0.066); y = H * 0.70; sw = sp(9)
        bb = d.textbbox((0, 0), txt, font=F, stroke_width=sw)
        x = (W - (bb[2] - bb[0])) / 2 - bb[0]
        d.text((x, y), txt, font=F, fill=(255, 255, 255), stroke_width=sw, stroke_fill=(25, 22, 26))
    elif CAP == 'build':          # small, quiet, just below centre
        txt = ' '.join(clean(w['w']) for w in cur); F = font(W * 0.058); y = H * 0.77; sw = 7
        bb = d.textbbox((0, 0), txt, font=F, stroke_width=sw)
        x = (W - (bb[2] - bb[0])) / 2 - bb[0]
        d.text((x, y), txt, font=F, fill=(255, 255, 255), stroke_width=sw, stroke_fill=(25, 22, 26))
    else:                        # bold karaoke at 75 % height, spoken word in orange
        F = font(W * 0.068); sw = 9; y = H * 0.75
        parts = [clean(w['w']) for w in cur]
        widths = [d.textlength(p + ' ', font=F) for p in parts]
        x = (W - sum(widths)) / 2
        for w, p, wd in zip(cur, parts, widths):
            on = w['s'] - 0.03 <= t < w['e'] + 0.05
            d.text((x, y), p, font=F, fill=(255, 150, 30) if on else (255, 255, 255), stroke_width=sw, stroke_fill=(20, 16, 22))
            x += wd
    return im

# ------------------------------------------------------------------ stickers
YEL = (255, 205, 40); RED = (232, 60, 52); GRN = (70, 190, 80); BLU = (60, 140, 235); INK = (28, 24, 28)
COL = {'red': RED, 'green': GRN, 'blue': BLU, 'white': (250, 250, 250), 'yellow': YEL}

def _layer(): return Image.new('RGBA', (W, H), (0, 0, 0, 0))

def _paste_scaled(base, lay, cx, cy, s, al):
    if s != 1.0:
        bw, bh = int(W * s), int(H * s)
        lay = lay.resize((bw, bh), Image.LANCZOS)   # scale around the sticker centre (cx, cy)
        L = _layer(); L.paste(lay, (int(cx * W * (1 - s)), int(cy * H * (1 - s))), lay); lay = L
    if al < 1:
        a = np.asarray(lay).copy(); a[..., 3] = (a[..., 3] * al).astype(np.uint8); lay = Image.fromarray(a)
    base.alpha_composite(lay)

def _text_block(d, txt, F, cx, cy, fill, stroke, sw):
    lines = txt.split('\n'); y = cy
    hts = [d.textbbox((0, 0), l, font=F, stroke_width=sw) for l in lines]
    tot = sum(b[3] - b[1] for b in hts) + sp(8) * (len(lines) - 1); y = cy - tot / 2
    for l, b in zip(lines, hts):
        x = cx - (b[2] - b[0]) / 2 - b[0]
        d.text((x, y - b[1]), l, font=F, fill=fill, stroke_width=sw, stroke_fill=stroke); y += b[3] - b[1] + sp(8)

def sticker(base, s, t):
    a, b = s['t']; sc, al = pop(t, a, b)
    if al <= 0: return
    k = s.get('kind'); cx, cy = s.get('x', 0.5), s.get('y', 0.3)
    lay = _layer(); d = ImageDraw.Draw(lay); X, Y = cx * W, cy * H
    if k == 'label':
        _text_block(d, s['text'], font(W * 0.060), X, Y, YEL, INK, sp(7))
    elif k == 'danger':
        _text_block(d, s['text'], font(W * 0.060), X, Y, RED, (255, 255, 255), sp(6))
    elif k == 'tag':
        _text_block(d, s['text'], font(W * 0.062), X, Y, YEL, INK, sp(7))
        if s.get('sub'): _text_block(d, s['sub'], font(W * 0.030), X, Y + W * 0.055, YEL, INK, sp(4))
    elif k in ('check', 'cross'):
        r = W * 0.075
        if k == 'cross':
            for dx in (-1, 1):
                d.line([(X - r, Y - r * dx), (X + r, Y + r * dx)], fill=INK, width=int(r * 0.55))
                d.line([(X - r, Y - r * dx), (X + r, Y + r * dx)], fill=RED, width=int(r * 0.38))
        else:
            pts = [(X - r, Y), (X - r * 0.25, Y + r * 0.75), (X + r, Y - r * 0.8)]
            d.line(pts, fill=INK, width=int(r * 0.5), joint='curve'); d.line(pts, fill=GRN, width=int(r * 0.33), joint='curve')
    elif k == 'count':                                  # parts-built tracker, top right
        txt = f"parts {s['n']}/{s['of']}"; F = font(W * 0.038)
        bb = d.textbbox((0, 0), txt, font=F); tw, th = bb[2] - bb[0], bb[3] - bb[1]
        d.rounded_rectangle([X - tw / 2 - sp(22), Y - th / 2 - sp(14), X + tw / 2 + sp(22), Y + th / 2 + sp(18)], radius=sp(26), fill=YEL, outline=INK, width=sp(5))
        d.text((X - tw / 2 - bb[0], Y - th / 2 - bb[1]), txt, font=F, fill=INK)
    elif k == 'ff':
        h = W * 0.030
        for i in range(2):
            x0 = X + i * h * 1.1
            d.polygon([(x0, Y - h), (x0 + h * 1.2, Y), (x0, Y + h)], fill=YEL, outline=INK, width=sp(4))
        if s.get('text'):
            F = font(W * 0.045); d.text((X + h * 2.8, Y - W * 0.03), s['text'], font=F, fill=(255, 255, 255), stroke_width=sp(5), stroke_fill=INK)
    elif k == 'bar':
        k0, k1 = s.get('k', [0, 1]); u = k0 + (k1 - k0) * sm((t - a) / max(0.3, (b - a) * 0.8))
        bw, bh = W * 0.62, W * 0.035; x0, y0 = X - bw / 2, Y
        d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=bh / 2, fill=(245, 245, 245), outline=INK, width=sp(4))
        if u > 0.02: d.rounded_rectangle([x0 + sp(4), y0 + sp(4), x0 + sp(4) + (bw - sp(8)) * u, y0 + bh - sp(4)], radius=bh / 2, fill=(255, 165, 40))
        if s.get('text'): _text_block(d, s['text'], font(W * 0.042), X, Y - W * 0.04, YEL, INK, sp(5))
    elif k == 'inset':
        p = os.path.join(PROJ, s['img'])
        if os.path.exists(p):
            wpx = int(W * s.get('w', 0.34)); img = Image.open(p).convert('RGBA')
            img = img.resize((wpx, int(img.height * wpx / img.width)), Image.LANCZOS)
            m = Image.new('L', img.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, *img.size], radius=sp(26), fill=255)
            x0, y0 = int(X - img.width / 2), int(Y - img.height / 2)
            d.rounded_rectangle([x0 - sp(8), y0 - sp(8), x0 + img.width + sp(8), y0 + img.height + sp(8)], radius=sp(32), fill=(245, 236, 215), outline=INK, width=sp(5))
            lay.paste(img, (x0, y0), m)
    elif k == 'arrow':
        pts = [(p[0] * W, p[1] * H) for p in s['pts']]; c = COL.get(s.get('color', 'red'), RED)
        d.line(pts, fill=INK, width=sp(30), joint='curve'); d.line(pts, fill=c, width=sp(20), joint='curve')
        (x1, y1), (x2, y2) = pts[-2], pts[-1]; ang = math.atan2(y2 - y1, x2 - x1); L = sp(52)
        tri = [(x2 + math.cos(ang) * sp(20), y2 + math.sin(ang) * sp(20)),
               (x2 + math.cos(ang + 2.5) * L, y2 + math.sin(ang + 2.5) * L), (x2 + math.cos(ang - 2.5) * L, y2 + math.sin(ang - 2.5) * L)]
        d.polygon(tri, fill=c, outline=INK, width=sp(5))
    elif k == 'vs':
        _text_block(d, s['text'], font(W * 0.062), X, Y, RED, (255, 255, 255), sp(6))
        d.line([(X, Y + W * 0.05), (X, Y + W * 0.11)], fill=(255, 255, 255), width=sp(10))
        d.polygon([(X - sp(18), Y + W * 0.10), (X + sp(18), Y + W * 0.10), (X, Y + W * 0.13)], fill=(255, 255, 255))
        _text_block(d, s['text2'], font(W * 0.062), X, Y + W * 0.18, (255, 120, 190), (255, 255, 255), sp(6))
    elif k in ('pause', 'rewind'):
        h = W * 0.032; wcol = (255, 255, 255)
        if k == 'pause':
            for dx in (-0.55, 0.55):
                d.rounded_rectangle([X + dx * h - h * 0.3, Y - h, X + dx * h + h * 0.3, Y + h], radius=sp(6), fill=wcol, outline=INK, width=sp(3))
        else:
            for i in range(2):
                x0 = X + h * 0.6 - i * h * 1.1
                d.polygon([(x0, Y - h), (x0 - h * 1.2, Y), (x0, Y + h)], fill=wcol, outline=INK, width=sp(3))
            rng = np.random.default_rng(int(t * FPS))            # VHS streaks: new set every frame
            for _ in range(6):
                yy = rng.uniform(0.1, 0.95) * H; ww = rng.uniform(0.3, 1.0) * W; xx = rng.uniform(-0.2, 0.6) * W
                d.rectangle([xx, yy, xx + ww, yy + rng.uniform(sp(3), sp(9))], fill=(255, 255, 255, int(rng.uniform(70, 150))))
            sc = 1.0                                              # streaks cover the frame, so never scale this layer
    elif k == 'sparkle':
        R = s.get('r', 0.12) * W; rng = np.random.default_rng(int(a * 100))
        u = (t - a) / max(0.2, b - a)
        for i in range(7):
            px, py = X + rng.uniform(-R, R), Y + rng.uniform(-R, R); ph = rng.uniform(0, 0.5)
            q = max(0.0, math.sin(math.pi * min(1.0, max(0.0, (u - ph * 0.6) / 0.5))))
            r = (10 + 14 * rng.random()) * q
            if r < 1: continue
            st = [(px, py - r), (px + r * 0.25, py - r * 0.25), (px + r, py), (px + r * 0.25, py + r * 0.25),
                  (px, py + r), (px - r * 0.25, py + r * 0.25), (px - r, py), (px - r * 0.25, py - r * 0.25)]
            d.polygon(st, fill=(255, 255, 255))
        sc = 1.0
    elif k == 'flash':                                  # white flash hiding the microscope-dive jump
        u = (t - a) / max(1e-6, b - a); lv = int(255 * max(0.0, 1 - abs(2 * u - 1)) * s.get('k', 0.9))
        base.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, lv))); return
    elif k == 'heart':                                  # hearts float up and fade (happy animal, the fix)
        R = s.get('r', 0.12) * W; rng = np.random.default_rng(int(a * 100) + 7); u = (t - a) / max(0.3, b - a)
        for i in range(s.get('n', 5)):
            ph = rng.uniform(0, 0.45); q = (u - ph) / 0.55
            if not 0 <= q <= 1: continue
            px = X + rng.uniform(-R, R) + math.sin(q * 6 + i) * W * 0.012; py = Y - q * R * 1.6
            r = W * (0.022 + 0.014 * rng.random()) * min(1.0, q * 4); al2 = int(255 * min(1.0, (1 - q) * 3))
            hl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); hd = ImageDraw.Draw(hl)
            hd.ellipse([px - r, py - r * 0.6, px, py + r * 0.3], fill=(240, 90, 120, al2), outline=INK + (al2,), width=sp(4))
            hd.ellipse([px, py - r * 0.6, px + r, py + r * 0.3], fill=(240, 90, 120, al2), outline=INK + (al2,), width=sp(4))
            hd.polygon([(px - r * 0.97, py), (px + r * 0.97, py), (px, py + r * 1.15)], fill=(240, 90, 120, al2))
            hd.line([(px - r * 0.95, py + r * 0.1), (px, py + r * 1.15), (px + r * 0.95, py + r * 0.1)], fill=INK + (al2,), width=sp(4))
            lay.alpha_composite(hl)
        sc = 1.0
    elif k == 'pain_ring':                              # pulsing red ring on the hurt body part (x, y on the frame)
        R = s.get('r', 0.09) * W; u = (t - a) * 2.2
        for j in range(2):
            q = (u + j * 0.5) % 1.0; rr = R * (0.7 + 0.6 * q); aa = int(230 * (1 - q))
            d.ellipse([X - rr, Y - rr, X + rr, Y + rr], outline=(232, 60, 52, aa), width=int(W * 0.010))
        d.ellipse([X - R * 0.7, Y - R * 0.7, X + R * 0.7, Y + R * 0.7], outline=INK, width=int(W * 0.012))
        d.ellipse([X - R * 0.7, Y - R * 0.7, X + R * 0.7, Y + R * 0.7], outline=RED, width=int(W * 0.007))
        sc = 1.0
    elif k == 'no_sign':                                # big red prohibition sign behind / over the mistake
        R = s.get('r', 0.30) * W; wd = int(R * 0.16)
        d.ellipse([X - R, Y - R, X + R, Y + R], outline=(232, 60, 52, 210), width=wd)
        c45 = R * 0.69
        d.line([(X - c45, Y - c45), (X + c45, Y + c45)], fill=(232, 60, 52, 210), width=wd)
    elif k == 'icons':                                  # progress row at the top: n icons, `done` filled, the newest pops
        n = s.get('n', 6); done = s.get('done', 0); shape = s.get('shape', 'paw'); r = W * 0.030; gap = W * 0.085
        x0 = X - gap * (n - 1) / 2
        for i in range(n):
            cxi = x0 + i * gap; full = i < done
            pz = 1.0 + (0.35 * max(0.0, 1 - (t - a) / 0.35) if i == done - 1 else 0.0)
            col = GRN if full else (250, 250, 250); rr = r * pz
            if shape == 'hoof':
                for dx in (-0.48, 0.48):
                    d.ellipse([cxi + dx * rr - rr * 0.45, Y - rr * 0.8, cxi + dx * rr + rr * 0.45, Y + rr * 0.8], fill=col, outline=INK, width=sp(4))
            elif shape == 'dot':
                d.ellipse([cxi - rr, Y - rr, cxi + rr, Y + rr], fill=col, outline=INK, width=sp(4))
            else:                                       # paw: pad + 4 toes
                d.ellipse([cxi - rr * 0.6, Y - rr * 0.1, cxi + rr * 0.6, Y + rr * 0.8], fill=col, outline=INK, width=sp(4))
                for tx, ty in ((-0.75, -0.35), (-0.27, -0.8), (0.27, -0.8), (0.75, -0.35)):
                    d.ellipse([cxi + tx * rr - rr * 0.26, Y + ty * rr - rr * 0.3, cxi + tx * rr + rr * 0.26, Y + ty * rr + rr * 0.3], fill=col, outline=INK, width=sp(3))
        sc = 1.0; al = 1.0
    elif k == 'subscribe':
        _subscribe(d, X, Y, (t - a) / max(0.5, b - a), t)
    _paste_scaled(base, lay, cx, cy, sc, al)


def _subscribe(d, X, Y, u, t):
    """Channel subscribe pop-up: red SUBSCRIBE pill + bell; a white pointer glides in and clicks at u=0.45,
    the pill turns grey 'SUBSCRIBED' and the bell rings. Use a 2.0-2.4 s window, once per video."""
    clicked = u >= 0.45
    F = font(W * 0.046); txt = 'SUBSCRIBED' if clicked else 'SUBSCRIBE'
    bb = d.textbbox((0, 0), 'SUBSCRIBED', font=F); tw, th = bb[2] - bb[0], bb[3] - bb[1]
    press = 1.0 - 0.06 * max(0.0, 1 - abs(u - 0.45) / 0.05)          # small dip on the click
    pw, ph = (tw + sp(70)) * press, (th + sp(44)) * press
    x0 = X - pw / 2 - sp(55); y0 = Y - ph / 2
    d.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], radius=ph / 2, fill=(110, 110, 115) if clicked else RED, outline=INK, width=sp(6))
    b2 = d.textbbox((0, 0), txt, font=F)
    d.text((x0 + pw / 2 - (b2[2] - b2[0]) / 2 - b2[0], Y - (b2[3] - b2[1]) / 2 - b2[1]), txt, font=F, fill=(255, 255, 255))
    # bell in a white circle to the right
    bx, by, r = x0 + pw + sp(62), Y, ph * 0.52
    d.ellipse([bx - r, by - r, bx + r, by + r], fill=(255, 255, 255), outline=INK, width=sp(6))
    ring = math.sin(t * 40) * sp(9) * max(0.0, 1 - (u - 0.5) / 0.35) if u >= 0.5 else 0.0
    s = r * 0.55; cxb = bx + ring
    d.polygon([(cxb - s * 0.75, by + s * 0.5), (cxb - s * 0.55, by - s * 0.35), (cxb, by - s * 0.8), (cxb + s * 0.55, by - s * 0.35),
               (cxb + s * 0.75, by + s * 0.5)], fill=INK)
    d.ellipse([cxb - s * 0.2, by + s * 0.45, cxb + s * 0.2, by + s * 0.85], fill=INK)
    if u >= 0.5:                                                          # little ring lines
        for sd in (-1, 1):
            d.arc([bx - r * 1.35, by - r * 1.35, bx + r * 1.35, by + r * 1.35], 300 if sd > 0 else 200, 340 if sd > 0 else 240, fill=YEL, width=sp(7))
    # pointer: glides in from bottom right, clicks, leaves
    if 0.15 < u < 0.85:
        g = sm((u - 0.15) / 0.28) if u < 0.6 else 1 - sm((u - 0.6) / 0.25)
        px = X + sp(40) + (1 - g) * W * 0.30; py = Y + sp(10) + (1 - g) * W * 0.25
        q = 1.0 if abs(u - 0.45) > 0.04 else 0.85; P = sp(64) * q
        pts = [(0, 0), (0, 1.0), (0.27, 0.76), (0.45, 1.1), (0.6, 1.02), (0.43, 0.7), (0.76, 0.7)]
        d.polygon([(px + x * P, py + y * P) for x, y in pts], fill=(255, 255, 255), outline=INK, width=sp(5))

# ------------------------------------------------------------------ paper grain + frame
GRAIN = None
def grain():
    global GRAIN
    if GRAIN is None:
        r = np.random.default_rng(3).normal(0, 1, (H // 2, W // 2)).astype(np.float32)
        g = Image.fromarray(np.clip(128 + r * 18, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
        GRAIN = (np.asarray(g, np.float32) - 128) / 128 * 0.035
    return GRAIN

RT = _load('retime.json', None)
def old_t(T):
    if not RT: return T
    return float(np.interp(T, [p[0] for p in RT['map']], [p[1] for p in RT['map']]))

def raw(fo):
    """composite of the old frame fo (its shot dissolves), falling back to a neighbour if one is missing"""
    for g in (fo, fo - 1, fo + 1, fo - 2, fo + 2):
        _, pl = plan(g); acc = None; ok = True
        for shot, wgt in pl:
            pth = os.path.join(PROJ, f'frames/{g:04d}_{shot}.png')
            if not os.path.exists(pth): ok = False; break
            im = np.asarray(Image.open(pth).convert('RGB').resize((W, H), Image.LANCZOS), np.float32)
            acc = im * wgt if acc is None else acc + im * wgt
        if ok and acc is not None: return acc
    raise FileNotFoundError(fo)

def frame(f):
    T = f / FPS; t = old_t(T); fo = t * FPS; f0 = int(fo); k = fo - f0
    acc = raw(f0)
    if k > 0.15 and RT: acc = acc * (1 - k) + raw(f0 + 1) * k     # smooth slow motion
    for g in GRADES:                                     # season / night colour grade, eased in and out over 0.4 s
        a_, b_ = g['t']; k = min(sm((t - a_ + 0.2) / 0.4), sm((b_ + 0.2 - t) / 0.4))
        if k > 0:
            acc = acc * (1 + (np.array(g['mul'], np.float32) - 1) * k)
            if g.get('sat'):                             # keep characters saturated under the night tint
                lum = acc.mean(axis=2, keepdims=True); acc = lum + (acc - lum) * (1 + (g['sat'] - 1) * k)
    if MODE == 'build': acc = acc * (1 + grain()[..., None])
    img = Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8)).convert('RGBA')
    for s in STICK:
        if RT and T < RT.get('hook_end', 0) and s.get('kind') == 'icons': continue   # no paw counter in the cold open
        sticker(img, s, t)
    img = draw_caption(img, T)
    img.convert('RGB').save(os.path.join(PROJ, f'final/{f:04d}.png'))

if __name__ == '__main__':
    os.makedirs(os.path.join(PROJ, 'final'), exist_ok=True)
    a = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    end = (int(RT['end'] * FPS) - 1) if RT else (int(SHOTS[-1][2] * FPS) - 1 if SHOTS else 0)
    b = int(sys.argv[2]) if len(sys.argv) > 2 else end
    import shutil
    for f in range(a, b + 1):
        out = os.path.join(PROJ, f'final/{f:04d}.png')
        if os.path.exists(out): continue
        t_, pl_ = plan(f)
        have = all(os.path.exists(os.path.join(PROJ, f'frames/{f:04d}_{sh}.png')) for sh, _ in pl_)
        if RT: have = True                              # retime: frame() finds its own old frames
        if f % 2 == 1 and not have:                     # only if a frame is missing: repeat the previous one
            prev = os.path.join(PROJ, f'final/{f - 1:04d}.png')
            if not os.path.exists(prev): frame(f - 1)
            shutil.copyfile(prev, out)
        else:
            frame(f)
    print('post done', a, b)
