"""Rebuild the browser player's images in web/assets from the photos, checking each against FINDINGS.json.

Run after `python measure.py --full`. Every PNG is the exact uint8 image that was scored.
"""
from measure import Photo, names, similarity, np, Path, Image, json, time, sweep

start = time.monotonic()
find = json.loads(Path('FINDINGS.json').read_text())
hook = find['hook']
dest = Path('web/assets')
dest.mkdir(parents=True,exist_ok=True)
for name in names:
    a = Photo(name)
    assert a.info==find['photos'][a.name]
    for p in [0,*sweep]:
        images = [('dct',a.restore(p))]
        if p: images.extend([('pixels',a.direct(p)),('nearest',a.nearest(p))])
        if p==90: images.append(('bicubic',a.bicubic()))
        for mode,im in images:
            score = similarity(a.rgb,im)
            assert score==find['scores'][a.name][str(p)][mode]
            Image.fromarray(im).save(dest/f'{a.name}-{mode}{p}.png',optimize=True)
(dest/'findings.json').write_text(json.dumps(find))

# One 8x8 brightness block on the latte's cup rim: how many of its 64 patterns survive the global mask?
a = Photo(names[0])
x,y = 600,104
kept = a.masked(hook)[y//8,:,x//8,:,0]
print(f'rim block at ({x},{y}): {np.count_nonzero(kept)} of 64 patterns kept at {hook}%')
print(f'wrote {len(list(dest.glob("*.png")))} PNGs in {time.monotonic()-start:.1f} s')
