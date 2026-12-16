"""retime.py: pin each new voice sentence to the picture beat it talks about -> retime.json.
retime.json = [[new_t, old_t], ...] piecewise linear: the frame shown at new time T is the old (60 fps) frame at map(T).
Also converts sfx.json (old picture time) -> sfx_new.json (new time). Run in the project folder."""
import json, numpy as np
W = json.load(open('words.json'))
# sentence i of script.txt -> old picture time where its beat starts (SCREENPLAY.md beat table)
HOOK = (60.02, 61.45)   # cold open (sentence 0): over your shoulder, the bear 30 m away walking toward you (frame 6)
OLD = [None, 0.0, 3.4, 6.5, 10.0, 12.2, 14.0, 16.4, 19.4, 22.4, 24.0, 26.5, 32.0, 34.4, 36.2, 40.0, 42.2, 45.0,
       48.0, 50.0, 54.5, 58.0, 60.0, 61.5, 64.0, 67.5, 72.0, 75.5, 79.0, 82.0, 86.0]
WORD_PINS = {'snap': 5.3, 'survive': 88.4}          # single words that must land on an exact picture moment
LEAD = 0.12                                          # the picture starts a hair before the words
sent = [l.strip() for l in open('script.txt', encoding='utf-8') if l.strip()]
assert len(sent) == len(OLD), (len(sent), len(OLD))
starts, i = [], 0
for s in sent:
    n = len(s.split()); starts.append(W[i]['s']); i += n
assert i == len(W), (i, len(W))
hook_end = starts[1] - LEAD
pins = [[0.0, HOOK[0]], [hook_end - 0.001, HOOK[1]]]
pins += [[st - LEAD if k > 1 else hook_end, o] for k, (st, o) in enumerate(zip(starts, OLD)) if k >= 1]
for w in W:
    key = w['w'].strip('.,!?').lower()
    if key in WORD_PINS: pins.append([round(w['s'] - 0.04, 3), WORD_PINS[key]])
END = round(W[-1]['e'] + 0.8, 2)
pins.append([END, 90.0 - 1 / 60])
pins.sort()
json.dump({'end': END, 'map': pins, 'hook_end': round(hook_end, 3)}, open('retime.json', 'w'), indent=1)
print(f'new length {END} s (old 90.0)')
for (a, x), (b, y) in zip(pins, pins[1:]):
    sp = (y - x) / (b - a)
    flag = '  <- fast' if sp > 1.6 else ('  <- slow' if sp < 0.6 else '')
    print(f'new {a:6.2f}-{b:6.2f}  old {x:5.1f}-{y:5.1f}  speed {sp:4.2f}x{flag}')
# sfx: old picture time -> new time (inverse map)
main = [p for p in pins if p[0] >= hook_end]; nt = [p[0] for p in main]; ot = [p[1] for p in main]
src = json.load(open('sfx.json')); sfx = []
for s in src:
    s2 = dict(s); s2['t'] = round(float(np.interp(s['t'], ot, nt)), 3); sfx.append(s2)
    if HOOK[0] - 0.3 <= s['t'] <= HOOK[1]:          # the hook reuses the encounter's sounds (breath, heartbeat)
        h = dict(s); h['t'] = round(max(0.0, (s['t'] - HOOK[0]) / (HOOK[1] - HOOK[0]) * hook_end), 3); sfx.append(h)
sfx.append({'t': round(hook_end - 0.2, 3), 'kind': 'whoosh', 'g': 0.2})      # the cut back to the start
sfx.sort(key=lambda x: x['t'])
json.dump(sfx, open('sfx_new.json', 'w'), indent=0)
print(len(sfx), 'sfx retimed -> sfx_new.json')
