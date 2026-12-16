"""retime.py: pin each new voice sentence to the picture beat it talks about -> retime.json.
retime.json = [[new_t, old_t], ...] piecewise linear: the frame shown at new time T is the old (60 fps) frame at map(T).
Also converts sfx.json (old picture time) -> sfx_new.json (new time). Run in the project folder."""
import json, numpy as np
W = json.load(open('words.json'))
# sentence i of script.txt -> old picture time where its beat starts (SCREENPLAY.md beat table)
OLD = [0.0, 3.4, 6.5, 10.0, 12.2, 14.0, 16.4, 19.4, 22.4, 24.0, 26.5, 32.0, 34.4, 36.2, 40.0, 42.2, 45.0,
       48.0, 50.0, 54.5, 58.0, 60.0, 61.5, 64.0, 67.5, 72.0, 75.5, 79.0, 82.0, 86.0]
WORD_PINS = {'snap': 5.3, 'survive': 88.4}          # single words that must land on an exact picture moment
LEAD = 0.12                                          # the picture starts a hair before the words
sent = [l.strip() for l in open('script.txt', encoding='utf-8') if l.strip()]
assert len(sent) == len(OLD), (len(sent), len(OLD))
starts, i = [], 0
for s in sent:
    n = len(s.split()); starts.append(W[i]['s']); i += n
assert i == len(W), (i, len(W))
pins = [[max(0.0, st - LEAD) if k else 0.0, o] for k, (st, o) in enumerate(zip(starts, OLD))]
for w in W:
    key = w['w'].strip('.,!?').lower()
    if key in WORD_PINS: pins.append([round(w['s'] - 0.04, 3), WORD_PINS[key]])
END = round(W[-1]['e'] + 0.8, 2)
pins.append([END, 90.0 - 1 / 60])
pins.sort()
json.dump({'end': END, 'map': pins}, open('retime.json', 'w'), indent=1)
print(f'new length {END} s (old 90.0)')
for (a, x), (b, y) in zip(pins, pins[1:]):
    sp = (y - x) / (b - a)
    flag = '  <- fast' if sp > 1.6 else ('  <- slow' if sp < 0.6 else '')
    print(f'new {a:6.2f}-{b:6.2f}  old {x:5.1f}-{y:5.1f}  speed {sp:4.2f}x{flag}')
# sfx: old picture time -> new time (inverse map)
nt = [p[0] for p in pins]; ot = [p[1] for p in pins]
sfx = json.load(open('sfx.json'))
for s in sfx: s['t'] = round(float(np.interp(s['t'], ot, nt)), 3)
json.dump(sfx, open('sfx_new.json', 'w'), indent=0)
print(len(sfx), 'sfx retimed -> sfx_new.json')
