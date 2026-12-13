"""Shorten a finished video WITHOUT new TTS and WITHOUT touching anim.py.
Everything in anim.py stays in ORIGINAL ("old") time; this file maps the new, shorter timeline onto it.
No bpy import (post.py / make_cut.py use it too).

How to use (beehive example: 153.4 s -> 122.5 s):
  1. Pick whole loop steps that are OFF the title promise. Each cut must start and end on a SILENT gap
     between voice lines (check lines.json) and on a shot boundary (shots in anim.SHOTS).
  2. List them in CUTS as (old_start, old_end). Empty list = no cut (render.py then ignores this file).
  3. python make_cut.py  -> rebuilds voice.wav, words/lines/sfx/stickers/style/shots.json from the *_full originals.
  4. Check frames on the NEW timeline; never reuse frames rendered for the old timeline (names differ).
Beehive CUTS were [(31.3, 39.7), (50.9, 65.9), (102.3, 109.8)] = queen excluder, moving the hive, bird bath.
"""
import json, os

FPS = 60
_STY = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'style.json')
XF = json.load(open(_STY)).get('xf', 0.1) if os.path.exists(_STY) else 0.1   # 0 = hard cuts (screenplay-guide.md)
CUTS = []                                 # e.g. [(31.3, 39.7), (50.9, 65.9)]
NOT_PARTS = ('a beehive',)               # label stickers that are NOT a built part (left out of the parts N/M counter)
LOOP_START = None                         # old time where the loop-ending shot starts (parts counter stops there)
ROOT = os.path.dirname(os.path.abspath(__file__))
_SF = os.path.join(ROOT, 'shots_full.json')
if not os.path.exists(_SF) and os.path.exists(os.path.join(ROOT, 'shots.json')):
    import shutil; shutil.copyfile(os.path.join(ROOT, 'shots.json'), _SF)
FULL_SHOTS = json.load(open(_SF)) if os.path.exists(_SF) else []


def cut_before(old_t):
    """seconds removed before old time old_t"""
    return sum(b - a for a, b in CUTS if b <= old_t + 1e-6)


def in_cut(old_t):
    return any(a - 1e-6 < old_t < b - 1e-6 for a, b in CUTS)


def to_new(old_t):
    return round(old_t - cut_before(old_t), 3)


# kept shots on the new timeline: (name, new_start, new_end, offset); old time = new time + offset
SHOTS = []
for n, a, b in FULL_SHOTS:
    if in_cut(a): continue
    off = cut_before(a); SHOTS.append((n, round(a - off, 3), round(b - off, 3), off))
END = SHOTS[-1][2] if SHOTS else 0.0


def plan(f):
    """[(shot, weight, old_time)] for new frame f, with 0.2 s dissolves between kept shots."""
    t = f / FPS; out = []
    for n, a, b, off in SHOTS:
        if a <= t < b: out = [(n, 1.0, t + off)]
    for i in range(1, len(SHOTS)):
        bnd = SHOTS[i][1]
        if abs(t - bnd) < XF:
            k = (t - bnd + XF) / (2 * XF); k = k * k * (3 - 2 * k)
            p, q = SHOTS[i - 1], SHOTS[i]
            out = [(p[0], 1 - k, t + p[3]), (q[0], k, t + q[3])]
    if not out:
        n, a, b, off = SHOTS[-1]; out = [(n, 1.0, t + off)]
    return t, out


def n_frames():
    return int(round(END * FPS))
