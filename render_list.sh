#!/usr/bin/env bash
# 30 fps plan: ONE of the 20 cloud render sessions.   bash render_list.sh K [scale=0.75]
# Renders only the frames listed for worker K in plan30.txt (even frames only; post.py repeats each one for the odd
# frame, so the 60 fps video stays 60 fps), at scale 0.75 (1080x1920; post.py upscales to 1440x2560).
# It pushes by ITSELF every 20 minutes (and at the end) to branch f30-KK, so frames reach GitHub without a session turn.
set -u
cd "$(dirname "$0")"
K=$1; SC=${2:-0.75}
PY=${PY:-/opt/bvenv/bin/python}
KK=$(printf %02d "$K")
if ! $PY -c "import bpy" 2>/dev/null; then
  echo "ERROR: $PY cannot import bpy. Set up /opt/bvenv first (see CLOUD_RENDER.md), then re-run." >&2; exit 1
fi
LIST=$(grep "^$KK:" plan30.txt | cut -d: -f2)
[ -z "$LIST" ] && { echo "no frames for worker $KK in plan30.txt" >&2; exit 1; }
CORES=$(nproc); W=$(( CORES / 2 )); [ "$W" -lt 1 ] && W=1
MEMG=$(awk '/MemTotal/{print int($2/1048576)}' /proc/meminfo); WM=$(( MEMG / 8 ))   # at scale 0.75 one process needs ~7.5 GB
[ "$WM" -lt 1 ] && WM=1; [ "$W" -gt "$WM" ] && W=$WM
mkdir -p frames logs
echo "f30 worker $K start $(date) cores=$CORES ram=${MEMG}G local_workers=$W scale=$SC frames=$(echo "$LIST" | tr ',' '\n' | wc -l)" >> render_status_$KK.txt

push_frames() {
  if [ "$(ls frames | wc -l)" -eq 0 ]; then echo "no frames rendered: not pushing" >> render_status_$KK.txt; return 1; fi
  git checkout -q -B f30-$KK
  git add -f frames render_status_$KK.txt
  git commit -qm "f30 chunk $KK $1 ($(ls frames | wc -l) images)" || true
  for i in 1 2 3 4 5; do git push -q -f -u origin f30-$KK && break; sleep $((20 + RANDOM % 40)); done
}

( while true; do sleep 1200; push_frames "progress"; done ) &
PUSHER=$!

for j in $(seq 0 $((W - 1))); do
  (
    FR=$(echo "$LIST" | tr ',' '\n' | awk -v w="$W" -v j="$j" '(NR-1)%w==j' | paste -sd, -)
    [ -z "$FR" ] && exit 0
    for try in $(seq 1 999); do       # headless Eevee crashes now and then; render.py skips frames on disk
      if $PY render.py -- frames 0 1 1 $SC "$FR" >> logs/f30_${KK}_$j.log 2>&1; then break; fi
      echo "worker $j crashed (try $try) $(date)" >> render_status_$KK.txt
    done
  ) &
done
wait $(jobs -p | grep -v "^$PUSHER$") 2>/dev/null
kill $PUSHER 2>/dev/null
echo "f30 chunk $K done $(date) images=$(ls frames | wc -l)" >> render_status_$KK.txt
push_frames "complete"
