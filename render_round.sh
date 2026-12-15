#!/usr/bin/env bash
# ONE ROUND of the 30 fps plan, as a BLOCKING command (background processes get killed on these machines).
#   bash render_round.sh K [seconds=540] [scale=0.75]
# Renders worker K's frames from plan30.txt for at most `seconds`, then commits + pushes frames to branch f31-KK.
# Prints ALLDONE when every listed frame exists. Run it again and again until it prints ALLDONE.
set -u
cd "$(dirname "$0")"
K=$1; BUDGET=${2:-540}; SC=${3:-0.75}
PY=${PY:-/opt/bvenv/bin/python}
KK=$(printf %02d "$K")
mkdir -p frames logs
LIST=$(grep "^$KK:" plan30.txt | cut -d: -f2)
TODO=""
for t in $(echo "$LIST" | tr ',' ' '); do
  f=$($PY -c "print(int(round($t*60)))")
  ls frames/$(printf %04d "$f")_*.png >/dev/null 2>&1 || TODO="${TODO:+$TODO,}$t"
done
if [ -n "$TODO" ]; then
  timeout -s TERM "$BUDGET" $PY render.py -- frames 0 1 1 "$SC" "$TODO" >> logs/round_$KK.log 2>&1
fi
rm -f frames/*.tmp.png
N=$(ls frames | wc -l)
echo "round $(date -u +%H:%M) images=$N" >> render_status_$KK.txt
if [ "$N" -gt 0 ]; then
  git checkout -q -B f31-$KK
  git add -f frames render_status_$KK.txt
  git commit -qm "f31 chunk $KK ($N images)" || true
  for i in 1 2 3 4 5; do git push -q -f -u origin f31-$KK 2>/dev/null && break; sleep $((10 + RANDOM % 30)); done
fi
DONE=1
for t in $(echo "$LIST" | tr ',' ' '); do
  f=$($PY -c "print(int(round($t*60)))")
  ls frames/$(printf %04d "$f")_*.png >/dev/null 2>&1 || { DONE=0; break; }
done
if [ $DONE = 1 ]; then echo "ALLDONE images=$N"; else echo "MORE images=$N"; fi
