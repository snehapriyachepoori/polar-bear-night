#!/usr/bin/env bash
# FINAL session: gather the 20 frames-XX branches, check nothing is missing, post (stickers, captions,
# night grades), mix, encode -> out.mp4.     bash assemble.sh [TOTAL=20]
set -u
cd "$(dirname "$0")"
T=${1:-20}; PY=${PY:-/opt/bvenv/bin/python}
mkdir -p frames logs final
git fetch origin
for k in $(seq 0 $((T - 1))); do
  KK=$(printf %02d "$k")
  git checkout "origin/frames-$KK" -- frames || echo "MISSING branch frames-$KK"
done
$PY - <<'EOF'
import os, anim as AN
need = []
for f in range(int(AN.END * AN.FPS)):
    t, pl = AN.plan(f)
    need += [f'{f:04d}_{s}.png' for s, w in pl]
have = set(os.listdir('frames')); miss = [n for n in need if n not in have]
print(len(need), 'needed', len(miss), 'missing', miss[:20])
open('missing.txt', 'w').write('\n'.join(miss))
EOF
if [ -s missing.txt ]; then     # render the few missing ones here
  TIMES=$(sed 's/_.*//' missing.txt | sort -u | awk '{printf "%s%.4f", (NR>1?",":""), $1/30}')
  $PY render.py -- frames 0 1 1 1.0 "$TIMES" >> logs/missing.log 2>&1
fi
$PY post.py > logs/post.log 2>&1
$PY mix.py  > logs/mix.log 2>&1
ffmpeg -y -framerate 30 -i final/%04d.png -i mix.wav -c:v libx264 -crf 17 -preset slow -pix_fmt yuv420p \
  -vf "scale=1080:1920:flags=lanczos" -c:a aac -b:a 192k -af loudnorm=I=-14:TP=-1 -shortest -movflags +faststart out.mp4 > logs/encode.log 2>&1
ls -la out.mp4
