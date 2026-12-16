#!/usr/bin/env bash
# FINAL session for the 30 fps plan: gather the old frames-XX branches (even frames rendered at 1440x2560) and the new
# f30-XX branches (even frames at 1080x1920), render any even frame still missing, post (post.py repeats each even
# frame for the odd one and upscales to 1440x2560), mix, encode -> out.mp4.     bash assemble30.sh
set -u
cd "$(dirname "$0")"
PY=${PY:-/opt/bvenv/bin/python}
mkdir -p frames logs final
git fetch origin
for k in $(seq 0 19); do
  KK=$(printf %02d "$k")
  git checkout "origin/f30-$KK" -- frames 2>/dev/null; git checkout "origin/f31-$KK" -- frames 2>/dev/null; git checkout "origin/f32-$KK" -- frames 2>/dev/null; git checkout "origin/f33-$KK" -- frames 2>/dev/null; git checkout "origin/f34-$KK" -- frames 2>/dev/null || true
done
for k in $(seq 0 19); do                 # older 60 fps branches fill in what f30 does not have (checkout never overwrites newer: do it first-wins)
  KK=$(printf %02d "$k")
  git ls-tree -r --name-only "origin/frames-$KK" frames 2>/dev/null | while read -r p; do
    [ -e "$p" ] || git checkout "origin/frames-$KK" -- "$p"
  done
done
$PY - <<'EOF'
import os, anim as AN
need = []
for f in range(0, int(AN.END * AN.FPS), 2):          # EVEN frames only: post.py repeats them for the odd frames
    t, pl = AN.plan(f)
    need += [f'{f:04d}_{s}.png' for s, w in pl]
have = set(os.listdir('frames')); miss = [n for n in need if n not in have]
print(len(need), 'needed', len(miss), 'missing', miss[:20])
open('missing.txt', 'w').write('\n'.join(miss))
EOF
if [ -s missing.txt ]; then     # render the few missing ones here (use several processes if there are many)
  TIMES=$(sed 's/_.*//' missing.txt | sort -u | awk '{printf "%s%.6f", (NR>1?",":""), $1/60}')
  timeout 600 $PY render.py -- frames 0 1 1 0.5 "$TIMES" >> logs/missing.log 2>&1 || true
  # any frame still missing (heavy Freestyle frame): reuse the nearest neighbouring even frame of the same shot
  $PY - <<'EOF2'
import os, shutil, re
for n in open('missing.txt').read().split():
    if os.path.exists('frames/'+n): continue
    f, shot = re.match(r'(\d+)_(.*)\.png', n).groups(); f = int(f)
    for d in (-2, 2, -4, 4, -6, 6):
        c = f'frames/{f+d:04d}_{shot}.png'
        if os.path.exists(c):
            shutil.copy(c, 'frames/'+n); print('fallback', n, 'from', c); break
EOF2
fi
$PY post.py > logs/post.log 2>&1
$PY mix.py  > logs/mix.log 2>&1
ffmpeg -y -framerate 60 -i final/%04d.png -i mix.wav -c:v libx264 -crf 17 -preset medium -pix_fmt yuv420p \
  -vf "scale=1440:2560:flags=lanczos" -c:a aac -b:a 192k -af loudnorm=I=-14:TP=-1 -shortest -movflags +faststart out.mp4 > logs/encode.log 2>&1
ls -la out.mp4
