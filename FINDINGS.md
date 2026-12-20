# Findings

**The test passed.** Masking the smallest 90% of DCT positions gave luma SSIM 0.978112 on the latte, 0.982339 on Chelsea and 0.984473 on the rocket. All three cleared 0.95. The latte mask covered 1,036,800 positions and changed 1,036,049 (89.9348% of all positions); 751 were already zero.

Every number here is in [FINDINGS.json](FINDINGS.json), written by `python measure.py --full`. Each comparison uses n=3 fixed photos with one reconstruction per method and rate. The original scikit-image coffee PNG is a separate reference, n=1. In the code and JSON the latte is called `coffee`; the PNG reference is `originalCoffee`.

## Decision rule (fixed before scoring)

Predict luma SSIM ≥ 0.95 on each of the three photos after masking the smallest 90% of all full-resolution Y, Cb, Cr orthonormal 8×8 DCT coefficients together (by absolute value, chroma centred, zeros counted as positions). If any photo fails at 90%, report the first whole percent walking downward where all three pass. Then sweep 50, 75, 90, 95, 98 and 99%. Controls: an exact unmasked round trip, the same share of pixels blacked out (seed 816), nearest fill from the same mask, and a bicubic shrink to 10% of the area.

The latte crop was chosen by composition and screened for exact zeros (under 0.5% of positions) before any score was computed, so "90% masked" stays close to "90% changed". Three earlier coffee crops failed that screen and were not scored.

## What changed under the 90% mask

| Photo | All positions | Already zero | Changed to zero | Share of all positions changed |
| --- | ---: | ---: | ---: | ---: |
| Latte | 1,152,000 | 751 | 1,036,049 | 89.9348% |
| Chelsea | 369,600 | 53 | 332,587 | 89.9857% |
| Rocket | 768,000 | 70,458 | 620,742 | 80.8258% |
| Original coffee PNG | 720,000 | 0 | 648,000 | 90.0000% |

In `FINDINGS.json`, `masked` is the mask size, `nonzero` counts positions actually changed, and `changedPercent` gives their share of the full array. The mask size is fixed; the share actually changed depends on how many coefficients were already zero.

## Same value count at 90%

| Photo | Nearest fill | Smaller grid | Bicubic | Largest DCT kept | Blacked out |
| --- | ---: | --- | ---: | ---: | ---: |
| Latte | 0.751058 | 300×128 | 0.826065 | 0.978112 | 0.025251 |
| Chelsea | 0.697671 | 140×88 | 0.825204 | 0.982339 | 0.012267 |
| Rocket | 0.818003 | 200×128 | 0.855339 | 0.984473 | 0.036516 |
| Coffee PNG (reference) | 0.685151 | 192×125 | 0.785466 | 0.961856 | 0.033539 |

The latte keeps 115,200 values. For pixel methods that means 38,400 RGB triplets. For DCT it means the largest 115,200 magnitudes across all three planes, with their signs.

- **Nearest fill** removes 345,600 random pixels from the latte. SciPy's Euclidean distance transform gives the nearest kept pixel; each gap copies that whole RGB triplet. It uses exactly the same NumPy PCG64 permutation (seed 816) as the blacked-out control. Black paint accounts for much of that control's very low score.
- **Bicubic** uses Pillow BICUBIC down and back up, keeping exactly 10% of the area with the integer size pair closest in log aspect ratio.
- **DCT** keeps the largest magnitudes. Selection and reconstruction both differ across methods, so these scores cannot isolate the effect of the transform. Nothing is charged for storing the mask or positions, and there is no file-size estimate.

## Sweep

DCT / nearest-fill luma SSIM. The blacked-out sweep is in `FINDINGS.json` under `scores` (key `pixels`).

| Mask | Latte | Chelsea | Rocket |
| --- | --- | --- | --- |
| 0% | 1.000000 / 1.000000 | 1.000000 / 1.000000 | 1.000000 / 1.000000 |
| 50% | 0.999762 / 0.886158 | 0.999728 / 0.893575 | 0.999990 / 0.919900 |
| 75% | 0.996108 / 0.819820 | 0.997610 / 0.812026 | 0.997201 / 0.870421 |
| 90% | 0.978112 / 0.751058 | 0.982339 / 0.697671 | 0.984473 / 0.818003 |
| 95% | 0.934618 / 0.710458 | 0.937006 / 0.619777 | 0.961700 / 0.789055 |
| 98% | 0.836871 / 0.669020 | 0.755063 / 0.534210 | 0.894342 / 0.765651 |
| 99% | 0.746493 / 0.643200 | 0.593265 / 0.493113 | 0.827344 / 0.753715 |

## Method

The latte is Brigitte Tohm's CC0 photo, 4128×2322. Crop 3408×1420 at (120,630) and downsample once with Pillow Lanczos to a 960×400 RGB reference used by every method. Chelsea and the rocket use native centre crops of 440×280 and 640×400 (multiples of 40, so every block is complete and every percentage is an exact count). See [CREDITS.md](CREDITS.md).

Convert to full-resolution Y, Cb, Cr with chroma centred at zero. Apply an orthonormal DCT-II to each 8×8 block of each plane. Sort absolute values globally (stable ties), zero the smallest p%, invert, round and clip to RGB bytes. Unmasked round trips are byte-exact. SSIM uses brightness (.299 R + .587 G + .114 B), 11×11 Gaussian windows, sigma 1.5, population moments, valid centres, range 255, K1=.01, K2=.03, at native resolution.

`verify.py` recomputes all 66 method/photo/rate scores from the PNGs in `web/assets/` with OpenCV's GaussianBlur instead of SciPy. Maximum absolute discrepancy on the original run: 3.2e-15.

## Caveats

- **SSIM is brightness structure only.** There is no perception test and no test of colour fidelity.
- **This is the DCT idea inside JPEG, not JPEG.** No quantisation tables, no chroma subsampling, no entropy coding, no file sizes.
- **The mask is global across brightness and both colour planes** at equal resolution. On the latte it covers 295,766 of 384,000 brightness positions (77.0%), so brightness keeps more than 10% and colour keeps less. Individual blocks keep very different amounts: one brightness block on the cup rim at (600,104) keeps 26 of its 64 patterns.
- **Small n.** Three photos, one deterministic mask per cell, no error bars. The results apply to these photos.
- **Already-zero counts are floating-point sensitive.** Whether a DCT coefficient comes out exactly 0.0 depends on the CPU and library build. The tables are from the original x86_64 run (Python 3.14.4, NumPy 2.5.4, SciPy 1.18.1, Pillow 13.0.0). A fresh arm64 run (Python 3.13.8, NumPy 2.5.5, SciPy 1.18.1, Pillow 13.0.0) reproduced every count exactly and every score within 1e-12. An older stack (NumPy 1.26.4, SciPy 1.16.2, Pillow 12.1.0) found 752 latte zeros (1,036,048 changed) and 70,469 rocket zeros, with all six-decimal scores unchanged.
- On close inspection, nearest fill roughens the cup rim. At 99% DCT masking the foam loses texture and the wood grain breaks into blocks.
- The rocket's public-domain status comes from scikit-image's documentation, without independent confirmation from SpaceX.
