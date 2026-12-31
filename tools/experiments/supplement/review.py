"""Generate static numeric diagnostic maps, sample checks and leave-one-out results."""
from analyze import D, load, save, pilot, groups, steps
import numpy as np, cv2 as cv, sys
from PIL import Image
from scipy.stats import rankdata
sys.path.insert(0,str(D.parents[1]))
import os
os.chdir(D.parents[1])
from samples import crop
F=D.parent/'figures'
F.mkdir(exist_ok=True)
def map_save(n,key,img):
    Image.fromarray(img).save(F/n/(key+'.png'))
def color(z,cap):
    return cv.applyColorMap(np.uint8(np.minimum(1,z/cap)*255),cv.COLORMAP_VIRIDIS)[:,:,::-1]
def maps():
    points=[];agg=[]
    for n in pilot+['fullmoon']:
        (F/n).mkdir(exist_ok=True)
        src=crop(n,(536,320))
        a=src[:,24:]; b=src[:,:512]
        assert np.array_equal(a[:,:488],b[:,24:])
        if n in pilot:
            for key,rgb in [('a',a),('b',b)]:
                assert np.array_equal(np.array(Image.open(D/'raw'/(n+'_'+key+'.png'))),rgb)
        else:
            for key,rgb in [('a',a),('b',b)]:
                map_save(n,key,rgb)
        with np.load(D/'raw'/(n+'.npz')) as d:
            f=d['flow'];U=d['uncertainty']
        e=np.linalg.norm(f[:,:,:488]-np.float32([24,0]),axis=-1)
        cap=np.percentile(U,99)
        np.save(F/n/'grid.npy',f[:,::4,::4])
        agg.append(dict(name=n,u_cap=cap,flow_cap=28,error_cap=1,
                        black_fraction=(a[:,:488].max(2)==0).mean(),unchanged_fraction=(a[:,:488]==b[:,:488]).all(2).mean()))
        for t in steps:
            mag,ang=cv.cartToPolar(f[t,:,:,0],f[t,:,:,1],angleInDegrees=True)
            hsv=np.zeros((*mag.shape,3),np.uint8)
            hsv[:,:,0]=np.round(ang/2).astype('uint8')%180
            hsv[:,:,1]=np.minimum(mag*255/28,255);hsv[:,:,2]=255
            map_save(n,'flow'+str(t),cv.cvtColor(hsv,cv.COLOR_HSV2RGB))
            map_save(n,'error'+str(t),np.pad(color(e[t],1.),((0,0),(0,24),(0,0))))
            if n=='scissors':
                map_save(n,'detail'+str(t),np.pad(color(e[t],0.1),((0,0),(0,24),(0,0))))
            blue=np.array([239,248,255])+np.minimum(U[t]/cap,1)[:,:,None]*np.array([-224,-185,-124])
            map_save(n,'u'+str(t),blue.round().astype('uint8'))
            # Valid pixels only. Per-image rank, never a cross-frame absolute scale.
            q=np.minimum(4,(rankdata(U[t,:,:488],axis=None).reshape(320,488)-1)//31232).astype(int)
            palette=np.array([[231,245,250],[175,215,238],[105,174,214],[47,113,169],[13,49,102]],np.uint8)
            map_save(n,'rank'+str(t),np.pad(palette[q],((0,0),(0,24),(0,0))))
            if n in ('scissors','book'):
                x,y=(240,132) if n=='scissors' else (240,160)
                u,v=map(float,f[t,y,x])
                points.append(dict(name=n,step=t,x=x,y=y,u=u,v=v,end_x=x+u,end_y=y+v,
                                   epe=e[t,y,x],U=U[t,y,x]))
    save('anchors.csv',points);save('map_scales.csv',agg)

def sensitivity():
    ss=load('per_image.csv');qs=load('quintiles.csv')
    loo=[];summary=[]
    for group in ['extra44','all50']:
        ns=groups[group]
        for area in ('full','inner'):
            rec={(r['name'],int(r['step'])):r for r in ss if r['region']==area}
            uqs={(r['name'],int(r['quintile'])):r for r in qs if r['region']==area and r['step']=='4'}
            def stats(n):
                delta=float(rec[n,4]['epe'])-float(rec[n,2]['epe'])
                return [delta,float(rec[n,4]['rho']),float(rec[n,4]['q5_minus_q1']),
                        float(uqs[n,5]['over1_pct'])-float(uqs[n,1]['over1_pct'])]
            a=np.array([stats(n) for n in ns])
            keys=['delta_epe','rho4','q5_minus_q1','over1_diff_pp']
            z=(a.sum(0)-a)/(len(a)-1)
            for n,x in zip(ns,z):
                loo.append(dict(group=group,region=area,excluded=n,**dict(zip(keys,x))))
            for k,y,m in zip(keys,a.T,z.T):
                summary.append(dict(group=group,region=area,metric=k,mean=y.mean(),median=np.median(y),
                                    positive=sum(y>0),tied=sum(y==0),negative=sum(y<0),
                                    loo_min=m.min(),min_excluded=ns[m.argmin()],
                                    loo_max=m.max(),max_excluded=ns[m.argmax()]))
    save('leave_one_out.csv',loo);save('sensitivity.csv',summary)
if __name__=='__main__':
    maps();sensitivity()
