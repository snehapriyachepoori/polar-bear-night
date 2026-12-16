"""mix_codebruh.py: the dog-glasses music bed (codebruh-style music_bed.py) + this video's own SFX (retimed, sfx_new.json)
+ a soft wind bed, under the new channel voice -> mix.wav. Music comes in after the hook (music_in), quiet (music_gain)."""
import os, json
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
SR = 48000
rng = np.random.default_rng(7)
v, vsr = sf.read('voice.wav', dtype='float32')
if v.ndim > 1: v = v.mean(1)
v = np.interp(np.arange(int(len(v) * SR / vsr)) / SR, np.arange(len(v)) / vsr, v).astype(np.float32)
END = json.load(open('retime.json'))['end']; N = int(END * SR); tt = np.arange(N) / SR
voice = np.concatenate([v, np.zeros(max(0, N - len(v)), np.float32)])[:N]
MUSIC_IN, MUSIC_GAIN = 11.36, float(os.environ.get("MG", 0.42))
def t_(d): return np.arange(int(d * SR)) / SR
def lp(x, f): return sosfilt(butter(2, f, 'low', fs=SR, output='sos'), x)
def hp(x, f): return sosfilt(butter(2, f, 'high', fs=SR, output='sos'), x)
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)
def noise(d): return rng.standard_normal(int(d * SR))
def env(d, a=0.005, k=8.0): t = t_(d); return np.minimum(1, t / a) * np.exp(-k * t)
def ar(d, a=0.3, r=0.4): t = t_(d); return np.minimum(1, t / a) * np.minimum(1, np.maximum(0, (d - t) / r))
def place(buf, x, at, g=1.0):
    i = int(at * SR); j = min(len(buf), i + len(x))
    if j > i and i >= 0: buf[i:j] += x[:j - i] * g
def hz(n): return 440 * 2 ** ((n - 69) / 12)
def pluck(f, d=0.6, k=5.0): t = t_(d); return sum(np.sin(2 * np.pi * f * h * t) / h ** 1.7 for h in (1, 2, 3, 4)) * env(d, 0.004, k)
def piano(f, d=1.4): t = t_(d); return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(4 * np.pi * f * t) + 0.15 * np.sin(6 * np.pi * f * t)) * env(d, 0.006, 2.6)
def pad(fs, d, cut=1600, a=0.6, r=0.8):
    t = t_(d); x = sum(np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.004 * t) + 0.3 * np.sin(2 * np.pi * f * 0.996 * t) for f in fs)
    return lp(x * ar(d, a, r), cut)
def strings(fs, d, a=1.0, r=1.0):
    t = t_(d); x = sum(sum(np.sin(2 * np.pi * f * h * t + h) / h for h in range(1, 7)) * (1 + 0.003 * np.sin(2 * np.pi * 5 * t)) for f in fs)
    return lp(x * ar(d, a, r), 2400)
def kick(): t = t_(0.35); return np.sin(2 * np.pi * (50 + 90 * np.exp(-25 * t)) * t) * env(0.35, 0.002, 9)
def hat(): return hp(noise(0.05), 7000) * env(0.05, 0.001, 70)



# ---- music: the dog-glasses bed (light curious pluck + soft pad, 96 bpm)
def pluck2(f, d=0.5):
    t = t_(d); return sum(np.sin(2 * np.pi * f * h * t) / h ** 1.8 for h in (1, 2, 3)) * env(d, 0.004, 6)
def pad2(fs, d):
    t = t_(d); x = sum(np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 1.003 * t) for f in fs)
    a = np.minimum(1, t / 0.4) * np.minimum(1, (d - t) / 0.4); return lp(x * a, 1800)
beat = 60 / 96; prog = [[261.6, 329.6, 392.0], [220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [196.0, 246.9, 293.7]]
music = np.zeros(N); bar = 4 * beat
for b in range(int(END / bar) + 1):
    ch = prog[b % 4]; at = b * bar
    place(music, pad2([f / 2 for f in ch], bar + 0.4), at, 0.05)
    for i, n in enumerate([0, 2, 1, 2, 0, 2, 1, 2]):
        place(music, pluck2(ch[n] * 2, 0.45), at + i * beat / 2, 0.06 if i % 2 == 0 else 0.04)
    place(music, lp(noise(0.04), 6000) * env(0.04, 0.001, 80), at + beat, 0.02)
music *= np.clip((tt - MUSIC_IN) / 1.2, 0, 1) * MUSIC_GAIN
# rewinds: the music stops for the freeze + rewind (old 34.4-36.2 and 62.8-64.0, in new time)
RT = json.load(open('retime.json'))['map']; nt = [p[0] for p in RT]; ot = [p[1] for p in RT]
for a, b in ((34.4, 36.2), (62.8, 64.0)):
    A, B = np.interp([a, b], ot, nt); music[(tt >= A) & (tt < B)] *= 0.0
# soft wind bed (it's the Arctic)
wind = lp(noise(END + 1)[:N], 500) * 0.5 * (1 + 0.3 * np.sin(2 * np.pi * 0.13 * tt))
def sfx(kind):
    if kind == 'pop':    t = t_(0.12); return np.sin(2 * np.pi * (500 + 900 * t / 0.12) * t) * env(0.12, 0.002, 30)
    if kind in ('click', 'clack'): return bp(noise(0.05), 1500, 6000) * env(0.05, 0.001, 70)
    if kind == 'whoosh': d = 0.45; return bp(noise(d), 400, 3000) * np.sin(np.pi * t_(d) / d) ** 2
    if kind == 'thud':   t = t_(0.3); return np.sin(2 * np.pi * (80 * np.exp(-8 * t) + 38) * t) * env(0.3, 0.003, 14) + lp(noise(0.3), 400) * env(0.3, 0.002, 30) * 0.5
    if kind == 'splash': return bp(noise(0.7), 700, 7000) * env(0.7, 0.01, 5)
    if kind == 'ding':   t = t_(0.9); return (np.sin(2 * np.pi * 1320 * t) + 0.5 * np.sin(2 * np.pi * 2640 * t)) * env(0.9, 0.002, 5)
    if kind == 'ting':   t = t_(1.2); return (np.sin(2 * np.pi * 2093 * t) + 0.3 * np.sin(2 * np.pi * 3136 * t)) * env(1.2, 0.002, 4)
    if kind == 'snap':   a = lp(noise(0.25), 200) * env(0.25, 0.001, 12); a[:int(0.12 * SR)] += bp(noise(0.12), 300, 5000) * env(0.12, 0.0005, 40); return a
    if kind == 'crunch': return np.concatenate([bp(noise(0.04), 900, 4500) * env(0.04, 0.001, 70) for _ in range(4)])
    if kind == 'sniff':  d = 0.3; return bp(noise(d), 1500, 6000) * np.sin(np.pi * t_(d) / d) ** 3
    if kind == 'breath': d = 1.4; return bp(noise(d), 300, 1400) * np.sin(np.pi * t_(d) / d) ** 2 * 0.6
    if kind == 'pant':   return np.concatenate([bp(noise(0.25), 400, 2200) * np.sin(np.pi * t_(0.25) / 0.25) ** 2 for _ in range(6)])
    if kind == 'yawn':   t = t_(0.8); return np.sin(2 * np.pi * (180 - 60 * t) * t) * ar(0.8, 0.2, 0.4) * 0.5 + bp(noise(0.8), 200, 900) * ar(0.8, 0.2, 0.4) * 0.3
    if kind == 'snore':  d = 1.6; return lp(noise(d), 200) * np.sin(np.pi * t_(d) / d) ** 2
    if kind == 'whistle': t = t_(2.0); return np.sin(2 * np.pi * (700 + 120 * np.sin(2 * np.pi * 0.7 * t)) * t) * ar(2.0, 0.6, 0.8) * 0.3
    if kind == 'hum':    t = t_(2.8); return (np.sin(2 * np.pi * (110 + 80 * t) * t) * 0.6 + np.sin(2 * np.pi * (220 + 160 * t) * t) * 0.3) * ar(2.8, 0.4, 0.3)
    if kind == 'thump':  t = t_(0.25); return np.sin(2 * np.pi * 120 * t) * env(0.25, 0.002, 18)
    if kind == 'hiss':   return hp(noise(1.6), 3000) * ar(1.6, 0.1, 0.3) * 0.3
    if kind == 'slurp':  t = t_(0.5); return bp(noise(0.5), 500, 2500) * np.abs(np.sin(2 * np.pi * 9 * t)) * ar(0.5, 0.05, 0.1)
    if kind == 'scratch': t = t_(0.4); return bp(noise(0.4), 800, 5000) * np.abs(np.sin(2 * np.pi * 7 * t)) * ar(0.4, 0.01, 0.1)
    if kind == 'rewind': t = t_(0.8); return np.sin(2 * np.pi * (1500 - 900 * t) * t) * 0.3 * ar(0.8, 0.05, 0.1) + bp(noise(0.8), 2000, 6000) * 0.3 * ar(0.8, 0.05, 0.1)
    if kind == 'shutter': return np.concatenate([bp(noise(0.03), 2000, 7000) * env(0.03, 0.001, 90), np.zeros(int(0.05 * SR)), bp(noise(0.03), 1500, 6000) * env(0.03, 0.001, 90)])
    if kind == 'velcro': d = 0.35; return bp(noise(d), 1500, 7000) * (np.random.default_rng(1).random(int(d * SR)) > 0.6) * ar(d, 0.02, 0.05)
    if kind == 'zip':    t = t_(0.4); return bp(noise(0.4), 2000, 6000) * np.abs(np.sin(2 * np.pi * 60 * t)) * ar(0.4, 0.02, 0.05)
    if kind == 'crackle': d = 2.0; return hp(noise(d), 3000) * (np.random.default_rng(2).random(int(d * SR)) > 0.985) * 3
    if kind == 'heartbeat': return np.concatenate([np.concatenate([sfx('thump'), np.zeros(int(0.12 * SR)), sfx('thump') * 0.7, np.zeros(int(0.4 * SR))]) for _ in range(3)])
    if kind == 'flap':   d = 2.0; t = t_(d); return bp(noise(d), 200, 1500) * np.abs(np.sin(2 * np.pi * 3.1 * t)) * ar(d, 0.1, 0.3)
    if kind == 'chatter': d = 1.2; t = t_(d); return bp(noise(d), 2000, 5000) * (np.sin(2 * np.pi * 14 * t) > 0.7) * ar(d, 0.05, 0.2)
    if kind == 'muffle': return lp(noise(2.5), 250) * ar(2.5, 0.5, 1.0) * 0.4
    if kind == 'bubbles': return np.concatenate([np.sin(2 * np.pi * (600 + 400 * t_(0.06) / 0.06) * t_(0.06)) * env(0.06, 0.003, 40) for _ in range(8)])
    if kind == 'drip':   t = t_(0.2); return np.sin(2 * np.pi * (900 - 2000 * t) * t) * env(0.2, 0.002, 25)
    if kind == 'ear':    return bp(noise(0.08), 1000, 4000) * env(0.08, 0.002, 40)
    if kind == 'patter': return np.concatenate([bp(noise(0.03), 1500, 5000) * env(0.03, 0.001, 90) * 0.5 for _ in range(10)])
    if kind == 'skid':   d = 0.6; return bp(noise(d), 600, 5000) * env(d, 0.01, 4)
    if kind == 'shout':  t = t_(0.6); return np.sign(np.sin(2 * np.pi * 180 * t)) * bp(noise(0.6), 300, 1800) * ar(0.6, 0.03, 0.2) * 0.4
    if kind == 'clap':   return bp(noise(0.06), 900, 4000) * env(0.06, 0.001, 60)
    if kind == 'fwoosh': d = 0.6; t = t_(d); return bp(noise(d), 500, 6000) * env(d, 0.003, 4) + np.sin(2 * np.pi * (300 + 900 * t) * t) * env(d, 0.003, 6) * 0.3
    if kind == 'fizz':   return hp(noise(3.0), 2500) * ar(3.0, 0.05, 1.0) * 0.5
    if kind == 'huff':   d = 0.5; return lp(noise(d), 700) * np.sin(np.pi * t_(d) / d) ** 2
    if kind == 'pen':    return np.concatenate([bp(noise(0.12), 2000, 6000) * ar(0.12, 0.02, 0.03) for _ in range(4)])
    if kind == 'bird':   t = t_(0.5); return np.sin(2 * np.pi * (2400 + 600 * np.sin(2 * np.pi * 9 * t)) * t) * ar(0.5, 0.05, 0.2) * 0.4
    return np.zeros(10)

fx = np.zeros(N)
for s in json.load(open('sfx_new.json')):
    x = sfx(s['kind'])
    if len(x) > 20: place(fx, x / (np.abs(x).max() + 1e-9), s['t'], s.get('g', 0.18))
e = np.abs(voice); k = int(0.12 * SR); e = np.convolve(e, np.ones(k) / k, 'same')
duck = 1 - 0.45 * np.clip(e / (e.max() * 0.25 + 1e-9), 0, 1)
mix = voice + music * duck + wind * 0.04 * duck + fx
mix = mix / (np.abs(mix).max() + 1e-9) * 0.9
sf.write(os.environ.get('OUT', 'mix.wav'), mix.astype(np.float32), SR)
print(os.environ.get('OUT', 'mix.wav'), END, 's')
