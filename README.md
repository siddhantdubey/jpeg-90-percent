# jpeg-90-percent: I deleted 90% of this photo. Can you tell?

<img src="media/before-after.png" width="380" align="right" alt="The latte photo, original on top and with 90% of its DCT coefficients deleted below">

This photo is stored as 1,152,000 numbers: 8×8 blocks of brightness and colour, each described by how much of 64 cosine
wave patterns it contains (the discrete cosine transform, the idea inside JPEG). I set the smallest 90% of those numbers
to zero and rebuilt the picture. **It still scores SSIM 0.978 against the original** (1 = identical), and all three
test photos stay above 0.95. Deleting 90% of the pixels instead and filling each gap with the nearest kept pixel scores
0.751; shrinking to a tenth of the pixels with bicubic scores 0.826.

<br clear="right">

The whole trick is three lines of [measure.py](measure.py):

```python
self.coef = dctn(blocks,axes=(1,3),norm='ortho')               # 8×8 DCT of every block, Y/Cb/Cr
self.order = np.argsort(abs(self.coef).ravel(),kind='stable')  # every coefficient, smallest first

c.flat[self.order[:c.size*p//100]] = 0                          # zero the smallest p%
```

Strictly, the mask covers 90% of the positions; 751 were already zero, so 1,036,049 numbers (89.93%) actually changed.

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python measure.py --full   # the 90% test plus the 0–99% sweep (~5 s), rewrites FINDINGS.json
python verify.py           # re-scores all 66 images in web/assets/ with an independent OpenCV SSIM
python export.py           # optional: rebuild web/assets/ from the photos
```

On an M-series Mac (Python 3.13, NumPy 2.5.5, SciPy 1.18.1, Pillow 13.0, OpenCV 5.1) this prints:

```
90 [0.978112, 0.982339, 0.984473]       # the test: SSIM of latte, cat, rocket at 90%
...
99 [0.746493, 0.593265, 0.827344]
OpenCV 5.1.0 66 cells, max absolute SSIM discrepancy 4.107825191113079e-15
latte at 90%: changed 1,036,049 of 1,152,000 (89.9348%), SSIM dct 0.978 · bicubic 0.826 · nearest 0.751 · blacked out 0.025
```

Drag between methods and mask levels in your browser. It is a plain static page, but it loads ES modules and
`fetch`es JSON, so it needs a local server rather than `file://`:

```bash
python3 -m http.server 8000 --directory web
# open http://localhost:8000
```

Pick a photo (latte, cat, rocket), drag from 0% to 99%, switch between DCT, nearest fill, blacked out and bicubic, and
hold **Hold to see original** to flip back.

## Results

Every method keeps the same 115,200 values of the latte (10%). Luma SSIM, 1 = identical:

| method at 90% | latte | Chelsea (cat) | rocket |
|---|---:|---:|---:|
| **zero the smallest 90% of DCT coefficients** | **0.978** | **0.982** | **0.984** |
| shrink to 10% of the area, bicubic back up | 0.826 | 0.825 | 0.855 |
| delete 90% of pixels at random, nearest-pixel fill | 0.751 | 0.698 | 0.818 |
| delete 90% of pixels at random, left black | 0.025 | 0.012 | 0.037 |

![The latte at 90%: DCT, bicubic, nearest fill and blacked out](media/methods-90.png)

How far can it go? DCT SSIM on the latte as the mask grows:

| masked | 50% | 75% | 90% | 95% | 98% | 99% |
|---|---:|---:|---:|---:|---:|---:|
| DCT | 1.000 | 0.996 | **0.978** | 0.935 | 0.837 | 0.746 |
| nearest fill | 0.886 | 0.820 | 0.751 | 0.710 | 0.669 | 0.643 |

At 99% the foam goes flat and the wood grain breaks into 8×8 blocks. Full tables, with six decimals, all three photos
and a fourth reference photo, are in [FINDINGS.md](FINDINGS.md) and [FINDINGS.json](FINDINGS.json).

## How it works

1. **Split colour from brightness.** Convert RGB to Y (brightness), Cb and Cr (colour), at full resolution.
2. **Cut into 8×8 blocks.** The 960×400 latte becomes 6,000 blocks per plane.
3. **DCT each block.** Any 8×8 block is exactly a weighted mix of 64 fixed cosine patterns, from flat to fine
   checkerboard. The DCT swaps 64 pixel values for 64 pattern weights. Nothing is lost yet: the round trip is byte-exact.
4. **Delete the small weights.** Sort all 1,152,000 weights in the photo by size and set the smallest 90% to zero.
   In a real photo most of the picture lives in a few smooth, large weights; the rest are tiny.
5. **Rebuild.** Inverse DCT, back to RGB, round to bytes, and compare with the original using SSIM on brightness
   (11×11 Gaussian window, σ 1.5).

The cut is global, not per block: busy blocks keep more patterns and flat ones keep almost none. One block on the cup's
rim keeps 26 of its 64.

**The comparisons** keep the same amount of data, 115,200 values = 38,400 RGB pixels:

- **Blacked out:** delete 90% of pixels at random (seed 816) and leave them black. Most of the bad score is the black paint.
- **Nearest fill:** the same random mask, but each gap copies the nearest kept pixel (SciPy's distance transform).
- **Bicubic:** shrink to exactly 10% of the area (300×128 for the latte) with Pillow's bicubic filter, then scale back up.

## Caveats

- **This is the idea inside JPEG, not JPEG.** No quantisation tables, chroma subsampling or entropy coding, and no file
  sizes. Storing *which* 10% of coefficients you kept costs bits too; nothing here charges for that.
- **SSIM measures brightness structure, not what you see.** There is no perception test and no colour score. The
  selection rules also differ (largest coefficients vs random pixels), so this is not a pure test of the transform.
- **Three photos, one fixed mask each, no error bars.** The latte crop was chosen by composition and screened for
  having almost no exact-zero coefficients before anything was scored.
- **The mask spans brightness and colour together.** On the latte, brightness keeps 23% of its coefficients and the two
  colour planes keep less, which helps the brightness-only score.
- **Exact zeros are floating-point sensitive.** The committed numbers come from an x86_64 run (Python 3.14, NumPy 2.5,
  SciPy 1.18, Pillow 13). A fresh arm64 run with current libraries reproduced every count exactly and every score to
  within 1e-12, but an older stack (NumPy 1.26, SciPy 1.16) found 752 already-zero latte coefficients instead of 751.
  `git diff FINDINGS.json` after `measure.py --full` shows what differs on your machine.

## Files

| file | what it does |
|---|---|
| `measure.py` | the experiment: DCT, mask, controls, SSIM, writes `FINDINGS.json` |
| `verify.py` | re-scores every image in `web/assets/` with OpenCV and checks it against `FINDINGS.json` |
| `export.py` | rebuilds the 60 PNGs in `web/assets/` from the photos, asserting each score |
| `web/` | the browser comparison player (`index.html`, `main.js`, images, font) |
| `photos/` | the four source photos, unmodified (licences in [CREDITS.md](CREDITS.md)) |
| `FINDINGS.md`, `FINDINGS.json` | every number, the decision rule and the caveats |
| `media/` | the README images |

MIT license for the code. The photos are CC0 or public domain and the font is SIL OFL 1.1; see [CREDITS.md](CREDITS.md).
