#!/usr/bin/env bash
# ONE of the 20 cloud render sessions.   bash render_chunk.sh K [TOTAL=20] [scale=1.0]
# Renders frames K, K+TOTAL, K+2*TOTAL ... (interleaved, so all 20 sessions finish together)
# into frames/, using every core this machine's RAM allows, and pushes them to branch frames-KK.
# TWO PASSES: pass 1 renders only this chunk's frames inside the TEST PARTS (hook 0-10 s, get-up 29-32.5 s,
# run 60-64 s, flare 67-71 s) and pushes them, so the test clips can be cut and checked after ~1-2 h while
# the rest keeps rendering. Pass 2 renders everything else and pushes again. render.py skips frames on disk.
set -u
cd "$(dirname "$0")"
K=$1; T=${2:-20}; SC=${3:-1.0}
PY=${PY:-/opt/bvenv/bin/python}
KK=$(printf %02d "$K")
if ! $PY -c "import bpy" 2>/dev/null; then    # a fresh container has no Blender: stop loudly, never push an empty branch
  echo "ERROR: $PY cannot import bpy. Set up /opt/bvenv first (see CLOUD_RENDER.md), then re-run." >&2; exit 1
fi
FPS=$($PY -c "import timing; print(timing.FPS)")
N=$($PY -c "import json; s=json.load(open('shots.json')); print(int(round(s[-1][2]*$FPS)))")
CORES=$(nproc); W=$(( CORES / 2 )); [ "$W" -lt 1 ] && W=1
MEMG=$(awk '/MemTotal/{print int($2/1048576)}' /proc/meminfo); WM=$(( MEMG / 14 ))   # one Eevee+Freestyle process at 1440x2560 peaks ~13.2 GB
[ "$WM" -lt 1 ] && WM=1; [ "$W" -gt "$WM" ] && W=$WM
mkdir -p frames logs
echo "chunk $K/$T start $(date) cores=$CORES ram=${MEMG}G local_workers=$W fps=$FPS frames=$N" >> render_status_$KK.txt

# frame list for pass P (1 = test parts, 2 = the rest), local worker j of W
frames_for() {
  $PY - "$K" "$N" "$T" "$1" "$2" "$W" "$FPS" <<'EOF'
import sys
K, N, T, P, j, W, FPS = (int(x) for x in sys.argv[1:8])
TEST = [(0.0, 10.0), (29.0, 32.5), (60.0, 64.0), (67.0, 71.0)]
mine = list(range(K, N, T))
inside = lambda f: any(a * FPS <= f < b * FPS for a, b in TEST)
sel = [f for f in mine if inside(f) == (P == 1)][j::W]
print(','.join(str(f / FPS) for f in sel))
EOF
}

push_frames() {      # commit everything rendered so far to frames-KK and push (retry: 20 sessions push at once)
  if [ "$(ls frames | wc -l)" -eq 0 ]; then echo "no frames rendered: not pushing" >> render_status_$KK.txt; return 1; fi
  git checkout -q -B frames-$KK
  git add -f frames render_status_$KK.txt
  git commit -qm "frames chunk $KK $1 ($(ls frames | wc -l) images)" || true
  for i in 1 2 3 4 5; do git push -q -f -u origin frames-$KK && break; sleep $((20 + RANDOM % 40)); done
}

for P in 1 2; do
  for j in $(seq 0 $((W - 1))); do
    (
      FR=$(frames_for $P $j)
      [ -z "$FR" ] && exit 0
      for try in $(seq 1 999); do       # headless Eevee crashes now and then; render.py skips frames on disk
        if $PY render.py -- frames 0 1 1 $SC "$FR" >> logs/chunk${KK}_p${P}_$j.log 2>&1; then break; fi
        echo "worker $j pass $P crashed (try $try) $(date)" >> render_status_$KK.txt
      done
    ) &
  done
  wait
  echo "chunk $K pass $P done $(date) images=$(ls frames | wc -l)" >> render_status_$KK.txt
  if [ $P = 1 ]; then push_frames "test parts"; else push_frames "complete"; fi
done
