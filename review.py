"""YouTube-simulator review of a finished render. Run it BEFORE showing the user.
usage: python review.py out.mp4 [project_dir=.]
Writes review/contact_sheet.jpg (1 frame / 3 s) and review/report.txt, prints the report.

Checks (each line ends PASS / WARN / FAIL):
  1. format     1080x1920, 30 fps, duration = shots.json end (+-0.3 s), audio present
  2. lag        duplicate frames (ffmpeg mpdecimate) < 2 %      (v1 beehive had 34 % = doubled 15 fps)
  3. motion     picture change per shot; flags shots under the low-motion line (boring for a viewer)
  4. brakes     camera speed drop at shot boundaries (eased cameras stop dead at every cut)
  5. stickers   every red cross / label / count sticker is really visible on its frame
  6. sync       words.json vs voice.wav: words land on speech (not on silence)
     offset     voice in the mp4 vs voice.wav per 20 s chunk (catches cut / remap / encode offsets)
  7. dark       frames that are too dark to read (night shots, black animals)
"""
import sys, os, json, subprocess, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont

MP4 = os.path.abspath(sys.argv[1]); PROJ = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else '.')
OUT = os.path.join(PROJ, 'review'); os.makedirs(OUT, exist_ok=True)
J = lambda n, d=None: json.load(open(os.path.join(PROJ, n), encoding='utf-8')) if os.path.exists(os.path.join(PROJ, n)) else d
REP = []


def say(name, ok, msg):
    line = f'{name:<9} {"PASS" if ok is True else ("WARN" if ok is None else "FAIL")}  {msg}'
    REP.append(line); print(line, flush=True)


def probe():
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height,r_frame_rate:format=duration',
                        '-of', 'json', MP4], capture_output=True, text=True)
    return json.loads(r.stdout)


def frames_at(times, w=270):
    """small RGB frames at the given seconds (one ffmpeg seek each)"""
    out = []
    for t in times:
        r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', MP4, '-frames:v', '1', '-vf', f'scale={w}:-2',
                            '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
        h = len(r.stdout) // (w * 3)
        out.append(np.frombuffer(r.stdout, np.uint8)[:w * h * 3].reshape(h, w, 3).astype(np.float32) if h else None)
    return out


# 1 format ---------------------------------------------------------------------------------------
p = probe(); v = [s for s in p['streams'] if s['codec_type'] == 'video'][0]; aud = any(s['codec_type'] == 'audio' for s in p['streams'])
dur = float(p['format']['duration']); num, den = map(int, v['r_frame_rate'].split('/')); fps = num / den
shots = J('shots.json', []); want = shots[-1][2] if shots else dur
say('format', v['width'] == 1080 and v['height'] == 1920 and abs(fps - 30) < 0.01 and aud and abs(dur - want) < 0.3,
    f"{v['width']}x{v['height']} {fps:.2f} fps {dur:.2f} s (plan {want:.2f} s) audio={'yes' if aud else 'NO'}")

# 2 lag: duplicate frames ------------------------------------------------------------------------
r = subprocess.run(['ffmpeg', '-v', 'info', '-i', MP4, '-vf', 'mpdecimate,showinfo', '-an', '-f', 'null', '-'], capture_output=True, text=True)
kept = len(re.findall(r'showinfo.*n:\s*\d+', r.stderr)); total = int(round(dur * fps)); dup = max(0.0, 1 - kept / max(1, total))
say('lag', dup < 0.02 if dup < 0.05 else False, f'{dup * 100:.1f} % duplicate frames ({kept}/{total} unique) - target < 2 %')

# 3 motion per shot + 4 brakes -------------------------------------------------------------------
if shots:
    low, brakes, rows = [], [], []
    for n, a, b in shots:
        ts = np.linspace(a + 0.15, b - 0.15, 5) if b - a > 0.5 else [a + (b - a) / 2] * 2
        fr = frames_at(ts)
        d = [np.abs(fr[i + 1] - fr[i]).mean() for i in range(len(fr) - 1) if fr[i] is not None and fr[i + 1] is not None]
        m = float(np.mean(d)) if d else 0.0; rows.append((n, a, b, m))
    ms = np.array([r_[3] for r_ in rows]); line = max(2.0, float(np.percentile(ms, 20)))
    for n, a, b, m in rows:
        if m < line: low.append(f'{n} {a:.1f}-{b:.1f}s ({m:.1f})')
    say('motion', None if low else True, f'median change {np.median(ms):.1f}/frame-gap; low-motion shots: ' + (', '.join(low) or 'none'))
    for i in range(1, len(shots)):
        t = shots[i][1]; f = frames_at([t - 0.4, t - 0.25, t - 0.1])
        if all(x is not None for x in f):
            d1 = np.abs(f[1] - f[0]).mean(); d2 = np.abs(f[2] - f[1]).mean()
            if d1 > 1.0 and d2 < 0.35 * d1: brakes.append(f'{t:.1f}s')
    say('brakes', None if brakes else True, 'camera slows to a stop before cuts at: ' + (', '.join(brakes) or 'none'))

# 5 stickers visible -----------------------------------------------------------------------------
miss = []
for s in J('stickers.json', []):
    a, b = s['t']; t = (a + b) / 2; f = frames_at([t], w=540)[0]
    if f is None: continue
    h, w = f.shape[:2]; x, y = int(s.get('x', 0.5) * w), int(s.get('y', 0.5) * h)
    box = f[max(0, y - 70):y + 70, max(0, x - 120):x + 120]
    R, G, B = box[..., 0], box[..., 1], box[..., 2]
    if s['kind'] == 'cross': hit = ((R > 170) & (G < 90) & (B < 90)).mean()
    elif s['kind'] in ('label', 'count', 'tag'): hit = ((R > 200) & (G > 170) & (B < 110)).mean()
    else: continue
    if hit < 0.01: miss.append(f"{s['kind']} '{s.get('text', '')}' {a:.1f}s")
say('stickers', not miss, 'not visible: ' + (', '.join(miss) or 'none'))

# 6 voice / caption sync ------------------------------------------------------------------------
# The music bed never stops, so "silence" in the final mix is music, and quiet words ("a", "to") look
# like they fall on silence (false FAIL on the beehive Short). So: words are checked against voice.wav
# (the clean voice), and the final audio is checked against voice.wav for an OFFSET per 20 s chunk
# (that is what a cut / remap bug really causes).
words = J('words.json', [])
def env_of(sig, sr=8000):
    return np.sqrt(np.convolve(sig * sig, np.ones(400) / 400, 'same'))[::80]          # 100 Hz envelope
if words and aud:
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', MP4, '-ac', '1', '-ar', '8000', '-f', 's16le', '-'], capture_output=True)
    em = env_of(np.frombuffer(r.stdout, np.int16).astype(np.float32))
    vw = os.path.join(PROJ, 'voice.wav')
    if os.path.exists(vw):
        r = subprocess.run(['ffmpeg', '-v', 'error', '-i', vw, '-ac', '1', '-ar', '8000', '-f', 's16le', '-'], capture_output=True)
        ev = env_of(np.frombuffer(r.stdout, np.int16).astype(np.float32)); src = 'voice.wav'
    else:
        ev = em; src = 'final mix (no voice.wav: quiet words may be false alarms)'
    floor = np.percentile(ev, 30) * 1.5
    bad = [w for w in words if w['e'] - w['s'] > 0.12 and ev[int(w['s'] * 100):int(w['e'] * 100)].max(initial=0) < floor]
    say('sync', len(bad) <= max(2, len(words) // 100), f'{len(bad)} of {len(words)} words fall on silence in {src}'
        + (' e.g. ' + ', '.join(f"'{w['w']}'@{w['s']:.1f}" for w in bad[:6]) if bad else ''))
    if ev is not em:
        offs = []
        n = min(len(ev), len(em))
        for a0 in range(0, n - 500, 2000):                                               # 20 s chunks
            a1 = min(a0 + 2000, n)                                                       # last chunk: same length in both
            v_ = ev[a0:a1] - ev[a0:a1].mean(); m_ = em[a0:a1] - em[a0:a1].mean()
            k = max(range(-50, 51), key=lambda k: float((np.roll(v_, k) * m_).sum()))
            offs.append((a0 / 100, k * 10))
        worst = max(offs, key=lambda o: abs(o[1]))
        say('offset', abs(worst[1]) <= 80, 'voice in the mp4 vs voice.wav, per 20 s: worst ' + f'{worst[1]} ms at {worst[0]:.0f} s (target <= 80 ms)')

# 7 too dark + contact sheet --------------------------------------------------------------------
ts = list(np.arange(0.5, dur, 3.0)); fr = frames_at(ts, w=216)
dark = [f'{t:.0f}s' for t, f in zip(ts, fr) if f is not None and f.mean() < 55]
say('dark', None if dark else True, 'hard-to-read dark frames: ' + (', '.join(dark) or 'none'))
cols = 8; rws = (len(fr) + cols - 1) // cols; h = fr[0].shape[0]
sheet = Image.new('RGB', (cols * 216, rws * (h + 22)), (20, 20, 20)); d = ImageDraw.Draw(sheet)
for i, (t, f) in enumerate(zip(ts, fr)):
    if f is None: continue
    x, y = (i % cols) * 216, (i // cols) * (h + 22)
    sheet.paste(Image.fromarray(f.astype(np.uint8)), (x, y + 22)); d.text((x + 4, y + 4), f'{t:.1f}s', fill=(255, 255, 255))
sheet.save(os.path.join(OUT, 'contact_sheet.jpg'), quality=88)
open(os.path.join(OUT, 'report.txt'), 'w').write('\n'.join(REP) + '\n')
print('->', os.path.join(OUT, 'contact_sheet.jpg'))
