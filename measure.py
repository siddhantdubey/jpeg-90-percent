"""Mask the smallest DCT coefficients of three photos and score the result with luma SSIM.

python measure.py          # kill test: largest whole percent <= 90 where all three photos keep SSIM >= 0.95
python measure.py --full   # plus the 0-99% sweep and the pixel controls, written to FINDINGS.json
python measure.py --screen # exact-zero count of the latte input
"""
import json, hashlib, platform, time, sys
from pathlib import Path
import numpy as np
import scipy, PIL
from scipy.fft import dctn, idctn
from scipy.ndimage import gaussian_filter, distance_transform_edt
from math import isqrt, log
from PIL import Image

weights = np.array([.299, .587, .114])
matrix = np.stack([weights, ([0,0,1]-weights)/1.772, ([1,0,0]-weights)/1.402])
seed = 816
names = ['latte.jpg','chelsea.png','rocket.jpg']
sweep = [50,75,90,95,98,99]

def smooth(x):
    return gaussian_filter(x, 1.5, radius=5)

def similarity(a,b):
    x,y = a@weights,b@weights
    u,v = smooth(x),smooth(y)
    c,d = (.01*255)**2,(.03*255)**2
    l = (2*u*v+c)/(u*u+v*v+c)
    s = (2*(smooth(x*y)-u*v)+d)/(smooth(x*x)-u*u+smooth(y*y)-v*v+d)
    return float((l*s)[5:-5,5:-5].mean())

class Photo:
    def __init__(self,name):
        file = Path('photos')/name
        self.name = 'coffee' if name==names[0] else file.stem
        img = Image.open(file).convert('RGB')
        w,h = img.size
        sw,sh = w,h
        if name==names[0]:
            x,y,sw,sh = 120,630,3408,1420
            w,h = 960,400
        else:
            y,x = h%40//2,w%40//2
            h,w = h-h%40,w-w%40
            sw,sh = w,h
        self.h,self.w = h,w
        assert x+sw<=img.width and y+sh<=img.height and sw>=w and sh>=h and sw*h==sh*w
        crop = img.crop((x,y,x+sw,y+sh))
        self.rgb = np.array(crop.resize((w,h),Image.Resampling.LANCZOS))
        blocks = (self.rgb @ matrix.T).reshape(h//8,8,w//8,8,3)
        self.coef = dctn(blocks,axes=(1,3),norm='ortho')
        self.order = np.argsort(abs(self.coef).ravel(),kind='stable')
        self.mask = np.random.default_rng(seed).permutation(h*w)
        self.info = dict(source=name,width=w,height=h,x=x,y=y,slots=self.rgb.size,
                         cropWidth=sw,cropHeight=sh,resample='Lanczos' if w<sw else 'none',
                         zeros=int((self.coef==0).sum()),sha256=hashlib.sha256(file.read_bytes()).hexdigest())
        assert np.array_equal(self.restore(0),self.rgb)
    def masked(self,p):
        c = self.coef.copy()
        c.flat[self.order[:c.size*p//100]] = 0
        return c
    def counts(self,p):
        masked = self.coef.size*p//100
        after = self.masked(p)
        changed = int(np.count_nonzero(after!=self.coef))
        assert changed==max(0,masked-self.info['zeros'])
        return dict(masked=masked, nonzero=changed, changedPercent=100*changed/self.coef.size,
                    lumaMasked=int(np.count_nonzero(self.order[:masked]%3==0)))
    def restore(self,p):
        a = idctn(self.masked(p),axes=(1,3),norm='ortho').reshape(self.rgb.shape)
        return (a@np.linalg.inv(matrix.T)).round().clip(0,255).astype('uint8')
    def direct(self,p):
        a = self.rgb.copy()
        a.reshape(-1,3)[self.mask[:self.mask.size*p//100]] = 0
        return a
    def nearest(self,p):
        missing = np.zeros(self.mask.size,dtype=bool)
        missing[self.mask[:self.mask.size*p//100]] = True
        missing = missing.reshape(self.h,self.w)
        indices = distance_transform_edt(missing,return_distances=False,return_indices=True)
        assert not missing[tuple(indices)].any()
        return self.rgb[tuple(indices)]
    def reduced_size(self):
        count = self.mask.size//10
        sizes = [(count//h,h) for h in range(1,isqrt(count)+1) if count%h==0]
        return min(sizes,key=lambda wh:abs(log(wh[0]*self.h/(wh[1]*self.w))))
    def bicubic(self):
        small = Image.fromarray(self.rgb).resize(self.reduced_size(),Image.Resampling.BICUBIC)
        assert small.width*small.height*10==self.mask.size
        return np.array(small.resize((self.w,self.h),Image.Resampling.BICUBIC))

def controls(a,p):
    return dict(nearest=similarity(a.rgb,a.nearest(p)),bicubic=similarity(a.rgb,a.bicubic()),
                reducedSize=a.reduced_size())

def run(full):
    start = time.monotonic()
    pics = [Photo(n) for n in names]
    assert pics[0].info['zeros']*200 < pics[0].info['slots']
    rows = {a.name:{} for a in pics}
    def test(p):
        for a in pics:
            if p not in rows[a.name]:
                rows[a.name][p] = dict(dct=similarity(a.rgb,a.restore(p)),pixels=similarity(a.rgb,a.direct(p)),
                                       **a.counts(p))
                row = rows[a.name][p]
                if p==90:
                    row.update(controls(a,p))
                else:
                    row['nearest'] = similarity(a.rgb,a.nearest(p))
        print(p, [round(rows[a.name][p]['dct'],6) for a in pics],flush=True)
        return min(rows[a.name][p]['dct'] for a in pics)>=.95
    hook = next(p for p in range(90,-1,-1) if test(p))
    if full:
        for p in [0,*sweep]: test(p)
    old = Photo('coffee.png')
    reference = dict(photo=old.info,n=1,percent=90,dct=similarity(old.rgb,old.restore(90)),
                     pixels=similarity(old.rgb,old.direct(90)),**controls(old,90),**old.counts(90))
    out = dict(hook=hook,n=len(pics),originalCoffee=reference,side=8,patterns=64,seed=seed,photos={a.name:a.info for a in pics},
               scores=rows,sweep=sweep,version=[platform.python_version(),np.__version__,scipy.__version__,PIL.__version__],
               arch=platform.machine(),seconds=time.monotonic()-start,costUSD=0)
    out['protocol'] = dict(command='python measure.py'+(' --full' if full else ''),
                           nPhotos=len(pics),runsPerCell=1,pixels='random RGB blacked out',
                           nonzero='DCT positions changed to zero, changedPercent uses all slots as denominator',
                           nearest='same mask, Euclidean nearest kept RGB via SciPy EDT',
                           bicubic='90% only, exact 10% area, Pillow BICUBIC down and up')
    Path('FINDINGS.json').write_text(json.dumps(out,indent=2)+'\n')
    print(out['seconds'],hook)
if __name__=='__main__' and '--screen' in sys.argv:
    a=Photo(names[0])
    print(a.info,100*a.info['zeros']/a.info['slots'])
elif __name__=='__main__':
    run('--full' in sys.argv)
