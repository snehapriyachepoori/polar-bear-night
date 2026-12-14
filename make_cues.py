"""make_cues.py - writes shots.json, stickers.json, sfx.json, style.json from timing.py (the screenplay times).
python make_cues.py   (laptop, instant)"""
import json
from timing import SHOTS, REWINDS, E

S = []
def st(a, b, kind, **k): S.append(dict(t=[a, b], kind=kind, **k))

# progress row: 5 paws = 5 survival rules, each fills green when learned
rules = [0.0, E['rule1'], E['rule2'], E['rule3'], E['rule4'], E['rule5'], 90.0]
for i in range(6): st(rules[i], rules[i + 1], 'icons', n=5, done=i, shape='paw', x=0.5, y=0.065)
# Scene 1
st(0.0, 1.6, 'tag', text='1 night next to HIM?', sub='could YOU survive?', x=0.5, y=0.17)   # hook text from frame 1
for i, (a, txt) in enumerate(((1.6, '1 h'), (2.2, '2 h'), (2.8, '3 h'))): st(a, a + 0.58, 'tag', text=txt, x=0.5, y=0.30)
st(3.5, 4.6, 'label', text='breathing hole', x=0.5, y=0.42)
# Scene 2
st(6.6, 8.2, 'label', text="the seal's breathing hole", x=0.5, y=0.24)
st(10.0, 11.0, 'label', text='the right one', x=0.5, y=0.62)
# Scene 3
st(14.5, 16.3, 'tag', text='40 km/h', sub='only for seconds', x=0.5, y=0.24)
st(16.5, 19.4, 'bar', text='heat', k=[0.0, 1.0], x=0.5, y=0.20)
st(17.8, 19.4, 'danger', text='overheating!', x=0.5, y=0.30)
st(20.0, 21.0, 'label', text='hollow hair', x=0.5, y=0.28)
st(20.95, 21.12, 'flash', k=0.9)
st(21.1, 22.4, 'label', text='black skin', x=0.5, y=0.33)
st(21.4, 23.0, 'tag', text='10 cm', sub='of fat', x=0.72, y=0.56)
# Scene 4
st(27.0, 29.5, 'tag', text='far away', x=0.5, y=0.24)
st(27.0, 29.5, 'arrow', pts=[[0.82, 0.5], [0.22, 0.5]], color='white')
# Scene 5 (rewind 1)
(p0, r0, r1), (p1, q0, q1) = [(tp, tp + h, tp + h + (tp - back) / sp) for tp, h, back, sp in sorted(REWINDS)]
st(E['cross1'], p0 + 0.1, 'cross', x=0.5, y=0.45); st(p0, r0, 'pause', x=0.12, y=0.12); st(r0, r1, 'rewind', x=0.12, y=0.12)
st(37.0, 38.2, 'label', text='cook downwind', x=0.5, y=0.25)
st(38.3, 39.6, 'label', text='food sealed, far away', x=0.5, y=0.25)
st(39.0, 40.0, 'check', x=0.5, y=0.40)
# Scene 6
st(42.3, 45.0, 'tag', text='-40 °C', x=0.5, y=0.18)
st(43.0, 45.0, 'tag', text='5-10 min', sub='under 5 in wind', x=0.5, y=0.29)
st(43.2, 45.0, 'pain_ring', x=0.5, y=0.52, r=0.10)
st(45.1, 46.8, 'label', text='you', x=0.70, y=0.30); st(45.1, 46.8, 'label', text='bear', x=0.30, y=0.30)
st(45.4, 46.8, 'vs', text='shell', text2='fur', x=0.5, y=0.16)
st(45.9, 46.8, 'vs', text='warm layers', text2='fat', x=0.5, y=0.76)
st(47.4, 48.0, 'check', x=0.5, y=0.40)
# Scene 7
st(48.3, 50.0, 'danger', text='the tent loses heat', x=0.5, y=0.25)
st(52.2, 53.4, 'sparkle', x=0.5, y=0.45, r=0.14)
st(52.3, 53.4, 'label', text='snow house', x=0.5, y=0.22)
st(55.0, 58.0, 'label', text='cold trap', x=0.5, y=0.74)
st(57.0, 58.0, 'check', x=0.5, y=0.40)
# Scene 8 (rewind 2)
st(60.2, 61.5, 'tag', text='30 m', x=0.5, y=0.30)
st(61.6, 63.2, 'tag', text='bear ~40 km/h', sub='you ~20', x=0.5, y=0.22)
st(E['cross2'], p1 + 0.1, 'cross', x=0.5, y=0.45); st(p1, q0, 'pause', x=0.12, y=0.12); st(q0, q1, 'rewind', x=0.12, y=0.12)
st(65.5, 67.4, 'label', text='never run · stay together', x=0.5, y=0.22)
st(69.0, 71.0, 'label', text='flare between you and the bear', x=0.5, y=0.22)
st(70.6, 71.6, 'check', x=0.5, y=0.40)
# Scene 9-10
st(76.5, 79.0, 'label', text='keep your distance', x=0.5, y=0.24)
st(77.5, 78.6, 'check', x=0.5, y=0.40)
st(80.0, 82.0, 'heart', x=0.42, y=0.55, n=3, r=0.05)
st(84.6, 86.1, 'tag', text='only a few attacks', sub='a year, worldwide', x=0.5, y=0.25)
st(86.2, 90.0, 'label', text='Could YOU survive one night?', x=0.5, y=0.20)
st(87.4, 90.0, 'heart', x=0.62, y=0.48, n=2, r=0.04)

# ---------------------------------------------------------------- sound effects (kinds made in mix.py)
FX = []
def fx(t, kind, g=0.18): FX.append(dict(t=round(t, 3), kind=kind, g=g))
fx(0.6, 'ear', 0.06); fx(1.0, 'breath', 0.10)
for a in (1.6, 2.2, 2.8): fx(a, 'whoosh', 0.12)
fx(3.5, 'bubbles', 0.14); fx(4.7, 'drip', 0.10)
fx(E['snap'], 'snap', 0.32); fx(E['snap'] + 0.05, 'splash', 0.2); fx(E['snap'] + 0.1, 'whoosh', 0.18)
fx(6.6, 'ting', 0.12)
for i in range(5): fx(8.4 + 0.22 * i, 'pop', 0.12)
fx(10.0, 'sniff', 0.14); fx(10.3, 'sniff', 0.12)
fx(11.2, 'crunch', 0.12); fx(11.9, 'crunch', 0.10); fx(12.1, 'patter', 0.08)
for i in range(10): fx(E['charge'] + 0.16 * i, 'thud', 0.16)
fx(E['seal_flop'] + 0.35, 'splash', 0.2); fx(E['skid'], 'skid', 0.16); fx(16.2, 'pant', 0.14)
fx(16.5, 'hum', 0.14); fx(20.0, 'ting', 0.14); fx(21.1, 'thump', 0.12); fx(21.4, 'thump', 0.12)
fx(23.3, 'yawn', 0.12)
fx(24.4, 'snore', 0.08); fx(26.6, 'whistle', 0.10); fx(29.6, 'sniff', 0.16); fx(30.0, 'sniff', 0.16)
fx(32.0, 'hiss', 0.06); fx(33.4, 'slurp', 0.10)
fx(E['cross1'], 'scratch', 0.2); fx(34.8, 'rewind', 0.16)
fx(36.3, 'clack', 0.1); fx(37.3, 'hiss', 0.06); fx(38.3, 'click', 0.12); fx(39.0, 'ding', 0.14)
fx(40.6, 'velcro', 0.10); fx(41.05, 'shutter', 0.14); fx(42.5, 'crackle', 0.12); fx(43.2, 'heartbeat', 0.16)
fx(46.9, 'velcro', 0.10); fx(47.2, 'zip', 0.12); fx(47.4, 'ding', 0.14)
fx(48.0, 'flap', 0.14); fx(48.6, 'chatter', 0.10)
for i in range(0, 68, 3): fx(50.5 + i * 0.024, 'crunch', 0.05)
fx(52.6, 'thump', 0.14); fx(55.0, 'muffle', 0.10); fx(57.0, 'ding', 0.14)
fx(58.0, 'crunch', 0.08); fx(59.2, 'heartbeat', 0.12)
fx(61.6, 'whoosh', 0.14)
for i in range(6): fx(61.8 + 0.18 * i, 'thud', 0.16)
fx(E['cross2'], 'scratch', 0.2); fx(63.3, 'rewind', 0.16)
fx(64.4, 'shout', 0.10)
for i in range(12): fx(65.3 + 0.34 * i, 'clap', 0.12)
fx(E['flare_fire'], 'fwoosh', 0.3); fx(E['flare_land'], 'fizz', 0.18); fx(E['flinch'], 'huff', 0.18); fx(E['high_five'], 'clap', 0.2)
fx(70.8, 'ding', 0.14)
fx(76.0, 'pen', 0.08); fx(77.5, 'ding', 0.14); fx(78.0, 'bird', 0.08)
for i in range(5): fx(83.2 + 0.25 * i, 'pop', 0.12)
fx(85.0, 'ding', 0.16); fx(87.4, 'huff', 0.10)

STYLE = {
    "mode": "build", "captions": "center", "xf": 0,
    "music_in": 0.0, "music_gain": 1.0,
    "grades": [                                      # toon colours are flat: time of day is graded in post
        {"t": [14.0, 19.4], "mul": [0.97, 0.88, 0.90]}, {"t": [22.4, 24.0], "mul": [0.92, 0.82, 0.88]},
        {"t": [24.0, 45.0], "mul": [0.80, 0.86, 1.0], "sat": 1.25}, {"t": [46.8, 58.0], "mul": [0.80, 0.86, 1.0], "sat": 1.25},   # colour pass: night darkens the world, not the colours
        {"t": [58.0, 72.0], "mul": [0.72, 0.78, 0.95], "sat": 1.15}, {"t": [72.0, 90.0], "mul": [1.04, 0.98, 0.90]}],
}

if __name__ == '__main__':
    json.dump([list(s) for s in SHOTS], open('shots.json', 'w'), indent=0)
    json.dump(S, open('stickers.json', 'w', encoding='utf-8'), indent=0, ensure_ascii=False)
    json.dump(sorted(FX, key=lambda x: x['t']), open('sfx.json', 'w'), indent=0)
    json.dump(STYLE, open('style.json', 'w'), indent=1)
    print(len(SHOTS), 'shots,', len(S), 'stickers,', len(FX), 'sfx')
