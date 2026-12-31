"""Package only local, measured pilot outputs. Browser scripts work over file:// too."""
from pathlib import Path
import numpy as np, os, csv, base64, json, shutil
from bundles import build
from experiments.samples import grab, names
from PIL import Image
import cv2 as cv
site=Path(__file__).resolve().parents[1]
p=site.parent/'pilot'
os.chdir(p)
R=p/'results'
D=p/'supplement/data'
F=p/'supplement/figures'
A=site/'assets'
A.mkdir(exist_ok=True)
def dump(file,key,obj):
    file.write_text(key+'='+json.dumps(obj,separators=(',',':'),allow_nan=False)+';\n',encoding='utf8')
def encode(arr):
    return base64.b64encode(arr.tobytes()).decode()
def datafile(name):
    f=(R if name in ('sea','check','benchmark') else D)/(name+'.csv')
    with f.open(encoding='utf-8-sig') as stream:
        return list(csv.DictReader(stream))
def image(src,dest,photo=False):
    if photo: Image.open(src).save(dest,quality=95,method=5)
    else: shutil.copyfile(src,dest)
meta={}
for n in ['real','motion']+names+['fullmoon']:
    simple=n in ['real','motion']
    sub=A/n
    sub.mkdir(exist_ok=True)
    with np.load((R if simple else D/'raw')/(n+'.npz')) as pack:
        f,u=pack['flow'],pack['uncertainty']
    _,h,w,_=f.shape
    # Keep interpolation in double precision across NumPy versions.
    u99 = float(np.percentile(u, np.float64(99)))
    cap = float(max(1, np.percentile(np.linalg.norm(f[-1], axis=-1), np.float64(98)))) if simple else 28
    info=dict(w=w,h=h,u=u99,cap=cap)
    meta[n]=info
    for side in ['a','b']:
        src=R/(n+'_'+side+'.png') if simple else F/n/(side+'.png') if n=='fullmoon' else D/'raw'/(n+'_'+side+'.png')
        image(src,sub/(side+'.webp'),True)
    grid=np.concatenate([f,u[...,None]],axis=3)[:,::4,::4,:].astype('<f4')
    if n=='real':
        info['presets']=[grid[:,y//4,x//4,:].tolist() for x,y in [(420,288),(440,200),(300,320)]]
    if n=='motion':
        m=cv.resize(np.uint8(np.array(grab('teddy')[1])>128),(512,384),interpolation=cv.INTER_NEAREST)
        m[:,-28:]=0
        info['mask']=encode(m[::4,::4])
        info['pixels']=encode(np.packbits(m))
        E=np.linalg.norm(f-np.float32([28,0]),axis=-1)
        info['epe']=E[:,m>0].mean(1).tolist()
        np.testing.assert_allclose(info['epe'],json.loads((R/'sea.json').read_text())['object_epe'])
    for j in range(5):
        dump(sub/(str(j)+'.js'),'window.GRIDS["'+n+str(j)+'"]',encode(grid[j]))
        for layer in (['flow'] if simple else ['flow','u','error','rank']+(['detail'] if n=='scissors' else [])):
            image(R/(n+str(j)+'.png') if simple else F/n/(layer+str(j)+'.png'),sub/(layer+str(j)+'.png'))
        if simple:
            blue=np.array([239,248,255])+np.minimum(u[j]/info['u'],1)[:,:,None]*np.array([-224,-185,-124])
            Image.fromarray(blue.round().astype('uint8')).save(sub/('u'+str(j)+'.png'))
        if n=='motion':
            color=cv.applyColorMap(np.uint8(np.minimum(E[j],1)*255),cv.COLORMAP_VIRIDIS)[:,:,::-1]
            Image.fromarray(np.where(m[:,:,None]>0,color,210)).save(sub/('error'+str(j)+'.png'))
dump(A/'meta.js','window.META',meta)
tables={}
def val(k,v):
    if k in ('name','group','region','path','mode','excluded'):return v
    try:return float(v)
    except ValueError:return v
for t in ['latency','per_image','summary','quintiles','quintile_summary','changes','change_summary','leave_one_out','sea','check']:
    tables[t]=[{k:val(k,v) for k,v in r.items()} for r in datafile(t)]
# Compact per-pixel quintile labels keep file:// rendering independent of canvas readback.
red=np.asarray(Image.open(A/'book'/'rank4.png'))[:,:488,0]
bins=np.zeros_like(red)
for i,c in enumerate([231,175,105,47,13],1):
    bins[red==c]=i
assert bins.min()>0
dump(A/'book'/'bins.js','window.BOOK_BINS',encode(bins))
dump(A/'numbers.js','window.TABLES',tables)
shutil.copyfile(p/'repos/sea/LICENSE',A/'LICENSE.txt')
build(p,A)
print('Prepared',len(meta),'scenes')
