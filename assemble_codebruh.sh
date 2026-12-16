#!/usr/bin/env bash
# Code Bruh voice version (16 Dec 2026): NO Blender. Gathers the already-rendered raw frames, retimes them to the new
# channel voice (retime.json, smooth frame blending), draws the new captions (Code Bruh, ~70 % height) + the same
# stickers, and encodes with the ready-made mix.wav / mix_no_music.wav (made on the laptop).   bash assemble_codebruh.sh
set -u
cd "$(dirname "$0")"
PY=${PY:-/opt/bvenv/bin/python}; command -v $PY >/dev/null || PY=python3
mkdir -p frames logs final
git fetch origin
for b in $(git branch -r | grep -E 'origin/frames-[0-9]+$' | sort); do git checkout "$b" -- frames 2>/dev/null || echo "MISSING $b"; done
ls frames | wc -l
$PY post.py > logs/post.log 2>&1; tail -3 logs/post.log
for m in mix mix_no_music; do
  ffmpeg -y -framerate 60 -i final/%04d.png -i $m.wav -c:v libx264 -crf 17 -preset slow -pix_fmt yuv420p \
    -c:a aac -b:a 192k -af loudnorm=I=-14:TP=-1 -shortest -movflags +faststart out_codebruh_${m#mix}.mp4 > logs/encode_$m.log 2>&1
done
mv out_codebruh_.mp4 out_codebruh_music.mp4 2>/dev/null
ls -la out_codebruh_*.mp4
