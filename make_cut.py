"""Builds the shortened-cut inputs (see cut.py) from the full-length originals (*_full.*). Safe to run again.
  voice_full.wav, words_full.json, lines_full.json, stickers_full.json, sfx_full.json, style_full.json
  -> voice.wav, words.json, lines.json, stickers.json, sfx.json, style.json, shots.json (new timeline)
usage: python make_cut.py"""
import json, os, shutil
import numpy as np, soundfile as sf
import cut as C

os.chdir(C.ROOT)
for n in ('voice.wav', 'words.json', 'lines.json', 'stickers.json', 'sfx.json', 'style.json'):
    b, e = os.path.splitext(n); full = f'{b}_full{e}'
    if not os.path.exists(full): shutil.copyfile(n, full)
J = lambda n: json.load(open(n, encoding='utf-8'))
W = lambda o, n: json.dump(o, open(n, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# voice: drop the cut spans, 15 ms fades at each join
v, sr = sf.read('voice_full.wav', dtype='float32'); keep = []; prev = 0.0
for a, b in C.CUTS + [(len(v) / sr, None)]:
    seg = v[int(prev * sr):int(a * sr)].copy(); f = int(0.015 * sr)
    if len(seg) > 2 * f:
        r = np.linspace(0, 1, f)
        if prev > 0: seg[:f] = (seg[:f].T * r).T
        if b is not None: seg[-f:] = (seg[-f:].T * r[::-1]).T
    keep.append(seg); prev = b if b is not None else 0
sf.write('voice.wav', np.concatenate(keep), sr)

W([dict(w, s=C.to_new(w['s']), e=C.to_new(w['e'])) for w in J('words_full.json') if not C.in_cut(w['s'])], 'words.json')
W([[i, C.to_new(a), C.to_new(b), txt] for i, a, b, txt in J('lines_full.json') if not C.in_cut(a)], 'lines.json')
W([dict(s, t=C.to_new(s['t'])) for s in J('sfx_full.json') if not C.in_cut(s['t'])], 'sfx.json')

st = J('style_full.json')
for g in st.get('grades', []): g['t'] = [C.to_new(g['t'][0]), C.to_new(g['t'][1])]
W(st, 'style.json')

# stickers: drop the ones inside cuts, rebuild the parts counter for the parts that are left
sk = [dict(s, t=[C.to_new(s['t'][0]), C.to_new(s['t'][1])]) for s in J('stickers_full.json')
      if s['kind'] != 'count' and not C.in_cut(s['t'][0])]
parts = [s['t'][0] for s in J('stickers_full.json') if s['kind'] == 'label' and not C.in_cut(s['t'][0])
         and s['text'] not in C.NOT_PARTS]
parts = [C.to_new(p) for p in sorted(parts)]
for i, a in enumerate(parts):
    b = parts[i + 1] if i + 1 < len(parts) else (C.to_new(C.LOOP_START) if C.LOOP_START else C.END)
    sk.append({'t': [a, b], 'kind': 'count', 'n': i + 1, 'of': len(parts), 'x': 0.86, 'y': 0.05})
W(sk, 'stickers.json')

W([[n, a, b] for n, a, b, off in C.SHOTS], 'shots.json')
print(f'cut: {C.END:.1f} s, {len(C.SHOTS)} shots, {C.n_frames()} frames, voice {sum(len(k) for k in keep) / sr:.1f} s, parts {len(parts)}')
