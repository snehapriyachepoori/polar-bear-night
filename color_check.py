"""Colour-richness check for check stills or final frames (image analysis only, safe to run on a laptop).

usage: python color_check.py frames_check/*.png

Per frame it reports:
  colourful%  pixels with HSV saturation >= 0.25 and value >= 0.25
  grey%       dull pixels: saturation < 0.12 and value 0.35-0.85 (washed grey or lilac, not white snow)
  dark%       pixels with value < 0.12
  mean sat    average saturation

FAIL when colourful% < 25, grey% > 30 or mean sat < 0.16.
Bright white snow (value > 0.85) is not counted as grey.
"""
import sys, glob
import numpy as np
from PIL import Image


def stats(p):
    im = Image.open(p).convert('RGB')
    im.thumbnail((270, 480))
    hsv = np.asarray(im.convert('HSV'), dtype=np.float32) / 255.0
    s, v = hsv[..., 1], hsv[..., 2]
    col = ((s >= 0.25) & (v >= 0.25)).mean() * 100
    grey = ((s < 0.12) & (v >= 0.35) & (v <= 0.85)).mean() * 100
    dark = (v < 0.12).mean() * 100
    return col, grey, dark, float(s.mean())


def main(paths):
    fails = 0
    print(f"{'frame':28s} colour%  grey%  dark%  meanSat  result")
    for p in paths:
        col, grey, dark, ms = stats(p)
        bad = []
        if col < 25: bad.append('dull')
        if grey > 30: bad.append('grey')
        if ms < 0.16: bad.append('low-sat')
        fails += bool(bad)
        res = 'FAIL ' + ','.join(bad) if bad else 'PASS'
        print(f"{p.replace(chr(92), '/').split('/')[-1]:28s} {col:6.1f} {grey:6.1f} {dark:6.1f}   {ms:5.2f}   {res}")
    print(f"\n{len(paths) - fails}/{len(paths)} PASS")
    return fails


if __name__ == '__main__':
    files = [f for a in sys.argv[1:] for f in sorted(glob.glob(a))]
    sys.exit(1 if main(files) else 0)
