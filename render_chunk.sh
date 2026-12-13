#!/usr/bin/env bash
# ONE of the 20 cloud render sessions.   bash render_chunk.sh K [TOTAL=20] [scale=1.0]
# Renders frames K, K+TOTAL, K+2*TOTAL ... (interleaved, so all 20 sessions finish together)
# into frames/, using every core of this machine, then pushes them to branch frames-KK.
set -u
cd "$(dirname "$0")"
K=$1; T=${2:-20}; SC=${3:-1.0}
PY=${PY:-/opt/bvenv/bin/python}
KK=$(printf %02d "$K")
N=$($PY -c "import json; s=json.load(open('shots.json')); print(int(round(s[-1][2]*60)))")
CORES=$(nproc); W=$(( CORES / 2 )); [ "$W" -lt 1 ] && W=1
MEMG=$(awk '/MemTotal/{print int($2/1048576)}' /proc/meminfo); WM=$(( MEMG / 13 ))   # one Eevee+Freestyle process peaks ~12.5 GB
[ "$WM" -lt 1 ] && WM=1; [ "$W" -gt "$WM" ] && W=$WM
mkdir -p frames logs
echo "chunk $K/$T start $(date) cores=$CORES local_workers=$W" >> render_status_$KK.txt
# inside this session: W processes, worker j takes chunk frames number j, j+W, ...
for j in $(seq 0 $((W - 1))); do
  (
    FR=$($PY -c "print(','.join(str(f/60) for f in range($K, $N, $T)[$j::$W]))")
    for try in $(seq 1 999); do       # headless Eevee crashes now and then; render.py skips frames on disk
      if $PY render.py -- frames 0 1 1 $SC "$FR" >> logs/chunk${KK}_$j.log 2>&1; then break; fi
      echo "worker $j crashed (try $try) $(date)" >> render_status_$KK.txt
    done
  ) &
done
wait
COUNT=$(ls frames | wc -l)
echo "chunk $K done $(date) images=$COUNT" >> render_status_$KK.txt
git checkout -b frames-$KK
git add -f frames render_status_$KK.txt
git commit -qm "frames chunk $KK ($COUNT images)"
for i in 1 2 3 4 5; do git push -u origin frames-$KK && break; sleep 20; done
