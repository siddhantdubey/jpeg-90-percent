"""Re-score every image in web/assets with an independent OpenCV SSIM and compare with FINDINGS.json."""
import json
from pathlib import Path
import cv2
from PIL import Image
import numpy as np
cv2.setNumThreads(1)
f=json.loads(Path('FINDINGS.json').read_text())
def read(name,mode,p):
    return np.asarray(Image.open(f'web/assets/{name}-{mode if p else "dct"}{p}.png').convert('RGB'))
def blur(x):
    return cv2.GaussianBlur(x,(11,11),1.5)[5:-5,5:-5]
def gray(x):
    return x@np.array([.299,.587,.114])
def ssim(x,y):
    a,b=blur(x),blur(y)
    c,d=(.01*255)**2,(.03*255)**2
    return np.mean((2*a*b+c)*(2*(blur(x*y)-a*b)+d)/((a*a+b*b+c)*(blur(x*x+y*y)-a*a-b*b+d)))
worst=0
cells=0
for name,rows in f['scores'].items():
    x=gray(read(name,'dct',0))
    for p,row in rows.items():
        for mode in ['dct','pixels','nearest','bicubic']:
            if mode not in row: continue
            y=gray(read(name,mode,int(p)))
            worst=max(worst,abs(ssim(x,y)-row[mode]))
            cells+=1
print('OpenCV',cv2.__version__,cells,'cells, max absolute SSIM discrepancy',worst)
# About 3e-15 against the committed FINDINGS.json. If you re-ran measure.py on another CPU or library
# stack, a handful of pixels can round the other way and move a score by ~1e-8, so allow 1e-6.
assert worst<1e-6
h=f['scores']['coffee'][str(f['hook'])]
print(f"latte at {f['hook']}%: changed {h['nonzero']:,} of {f['photos']['coffee']['slots']:,} ({h['changedPercent']:.4f}%), "
      f"SSIM dct {h['dct']:.3f} · bicubic {h['bicubic']:.3f} · nearest {h['nearest']:.3f} · blacked out {h['pixels']:.3f}")
