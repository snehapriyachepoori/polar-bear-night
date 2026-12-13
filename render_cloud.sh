#!/usr/bin/env bash
# Full render on a Linux cloud machine (or any Linux box) with Blender 5.3 as the bpy Python package.
#   key frames first:  CHECK_TIMES="1.0,4.0,12.0,..." bash render_cloud.sh check   -> frames_check/
#   full render:       bash render_cloud.sh [workers=2] [scale=1.0]               -> frames/, final/, out.mp4
# One-time setup (Ubuntu, no GPU):  see references/cloud-render.md
#   python3 -m venv /opt/bvenv && /opt/bvenv/bin/pip install "bpy==5.3.*" numpy pillow scipy soundfile
#   apt-get install -y ffmpeg libegl1 libegl-mesa0 libgl1-mesa-dri libgles2 libxkbcommon0 libsm6 libxi6 libxrender1 libxxf86vm1 libxfixes3
# Workers: one Eevee process on CPU (Mesa llvmpipe) uses ~3 cores -> workers = cores / 2 (4 CPU -> 2).
set -u
cd "$(dirname "$0")"
PY=${PY:-/opt/bvenv/bin/python}          # Blender (bpy)
PYPOST=${PYPOST:-$PY}                     # post.py / mix.py (numpy pillow scipy soundfile)
OUT=${OUT:-out.mp4}
mkdir -p frames logs final
[ -f make_cut.py ] && [ -f cut.py ] && $PYPOST -c "import cut,sys; sys.exit(0 if cut.CUTS else 1)" && $PYPOST make_cut.py > logs/make_cut.log

if [ "${1:-}" = "check" ]; then
  for try in 1 2 3 4 5; do              # crashes are normal on headless Eevee; it resumes where it stopped
    $PY render.py -- frames_check 0 1 1 ${2:-1.0} "${CHECK_TIMES:?set CHECK_TIMES=seconds,...}" >> logs/check.log 2>&1 && exit 0
  done; exit 1
fi

W=${1:-2}; SC=${2:-1.0}
MEMG=$(awk '/MemTotal/{print int($2/1048576)}' /proc/meminfo); WM=$(( MEMG / 13 )); [ "$WM" -lt 1 ] && WM=1
[ "$W" -gt "$WM" ] && { echo "only $MEMG GB RAM: $WM worker(s) (each peaks ~12.5 GB)"; W=$WM; }
N=$($PYPOST -c "
try:
    import cut; assert cut.CUTS; print(cut.n_frames())
except Exception:
    import json; s = json.load(open('shots.json')); print(int(round(s[-1][2] * 60)))")
echo "started $(date)  workers=$W scale=$SC frames=$N" >> render_status.txt
# Interleave: worker i renders frames i, i+W, i+2W ... so all workers finish TOGETHER.
# (Splitting into halves left one worker idle for hours: the halves are not equally slow.)
for i in $(seq 0 $((W - 1))); do
  (
    for try in $(seq 1 999); do           # restart on crash (segfaults every few minutes are normal); skips frames on disk
      if $PY render.py -- frames $i $N $W $SC >> logs/cloud_$i.log 2>&1; then
        echo "part $i DONE $(date)" >> render_status.txt; break
      fi
      echo "part $i crashed (try $try) $(date)" >> render_status.txt
    done
  ) &
done
wait
echo "finished $(date)  frames on disk: $(ls frames | wc -l)" >> render_status.txt

$PYPOST post.py > logs/post.log 2>&1
$PYPOST mix.py  > logs/mix.log 2>&1
ffmpeg -y -framerate 60 -i final/%04d.png -i mix.wav -c:v libx264 -crf 17 -preset slow -pix_fmt yuv420p \
  -vf "scale=1440:2560:flags=lanczos" -c:a aac -b:a 192k -af loudnorm=I=-14:TP=-1 -shortest -movflags +faststart "$OUT" > logs/encode.log 2>&1
echo "done $(date)  $OUT: $(ls -la "$OUT" 2>/dev/null)" >> render_status.txt
