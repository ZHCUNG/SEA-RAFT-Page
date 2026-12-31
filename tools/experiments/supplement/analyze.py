"""Independent CPU analysis of run.py files. No model or web code."""
from pathlib import Path
import csv,json
import numpy as np
from scipy.stats import rankdata
D=Path(__file__).resolve().parent/'data'
env=json.loads((D/'environment.json').read_text())
pilot=env['pilot']
def load(name):
    with (D/name).open() as f:
        return list(csv.DictReader(f))
def save(name,rows):
    with (D/name).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def group(n):
    return 'pilot6' if n in pilot else 'extra44'
groups={'pilot6':pilot,'extra44':[s for s in env['samples'] if s not in pilot],'all50':env['samples']}
steps=range(5)
areas=['full','inner']
def bins(u,e):
    # Split a tie crossing a boundary evenly by using its mean outcome for those slots.
    idx=np.argsort(u,kind='stable')
    s=u[idx]
    z=np.stack((e[idx],e[idx]>1),axis=1).astype(np.float64)
    limits=np.linspace(0,len(s),6,dtype=int)
    for k in limits[1:-1]:
        if s[k-1]==s[k]:
            l,r=np.searchsorted(s,s[k]),np.searchsorted(s,s[k],side='right')
            z[l:r]=z[l:r].mean(axis=0)
    return [dict(quintile=i+1,n=int(b-a),umin=s[a],umax=s[b-1],
                 epe=z[a:b,0].mean(),over1_pct=100*z[a:b,1].mean())
            for i,(a,b) in enumerate(zip(limits,limits[1:]))]
def bootmean(x):
    rng=np.random.default_rng(20261221)
    return np.percentile(rng.choice(x,(10000,len(x)),replace=True).mean(1),[2.5,97.5])
def stats():
    rows=[]; qr=[]; paired=[]
    for n in env['samples']:
        with np.load(D/'raw'/(n+'.npz')) as d:
            f=d['flow'][:,:,:488]; u=d['uncertainty'][:,:,:488]
            z=d['info'][:,:,:,:488]
            est=np.clip(z[:,2],0,10)/(1+np.exp(np.clip(z[:,1]-z[:,0],-80,80)))
            np.testing.assert_allclose(est,u,rtol=2e-5,atol=1e-7)
        err=np.linalg.norm(f-np.float32([24,0]),axis=-1)
        for area in areas:
            sel=slice(None) if area=='full' else slice(32,-32)
            E=err[:,sel,sel]; U=u[:,sel,sel]
            meta=dict(name=n,group=group(n),region=area)
            for t in steps:
                x=U[t].ravel();y=E[t].ravel()
                ranks=rankdata(x)
                rho=np.corrcoef(ranks,rankdata(y))[0,1]
                assert np.isfinite(rho)
                q=bins(x,y)
                for b in q:
                    qr.append(dict(**meta,step=t,**b))
                rows.append(dict(**meta,step=t,n=len(y),rho=rho,epe=y.mean(dtype=np.float64),
                                 over1_pct=(y>1).mean()*100,zero_u_pct=(x==0).mean()*100,
                                 q5_minus_q1=q[-1]['epe']-q[0]['epe']))
            de=E[4].astype(float)-E[2];du=U[4]-U[2]
            paired.append(dict(**meta,delta_epe=de.mean(),improved_pct=(de<0).mean()*100,
                               u_down_error_up_pct=((du<0)&(de>0)).mean()*100,
                               u_down_error_up_01_pct=((du<0)&(de>0.1)).mean()*100))
    save('per_image.csv',rows);save('quintiles.csv',qr);save('changes.csv',paired)
    totals=[];qsum=[];pairs=[]
    for key,ns in groups.items():
        for area in areas:
            base=dict(group=key,region=area,images=len(ns))
            p=[a for a in paired if a['name'] in ns and a['region']==area]
            diff=np.array([a['delta_epe'] for a in p])
            lo,hi=bootmean(diff)
            pairs.append(dict(**base,better=sum(diff<0),worse=sum(diff>0),mean_delta=diff.mean(),
                              median_delta=np.median(diff),lo=lo,hi=hi,
                              u_down_error_up_pct=np.mean([a['u_down_error_up_pct'] for a in p]),
                              u_down_error_up_01_pct=np.mean([a['u_down_error_up_01_pct'] for a in p])))
            for t in steps:
                def pick(r):
                    return r['name'] in ns and r['region']==area and r['step']==t
                r=list(filter(pick,rows)); assert len(r)==len(ns)
                rho=np.array([v['rho'] for v in r])
                d=np.array([v['q5_minus_q1'] for v in r])
                elo,ehi=bootmean(d);rl,rh=bootmean(rho)
                totals.append(dict(**base,step=t,epe=np.mean([v['epe'] for v in r]),
                                   median_epe=np.median([v['epe'] for v in r]),
                                   over1_pct=np.mean([v['over1_pct'] for v in r]),
                                   rho_mean=rho.mean(),rho_median=np.median(rho),rho_lo=rl,rho_hi=rh,
                                   positive_rho=sum(rho>0),q5_larger=sum(d>0),q5_minus_q1=d.mean(),
                                   qdiff_lo=elo,qdiff_hi=ehi))
                for q in range(1,6):
                    a=[v for v in filter(pick,qr) if v['quintile']==q]
                    qsum.append(dict(**base,step=t,quintile=q,n_per_image=a[0]['n'],
                                     epe=np.mean([v['epe'] for v in a]),
                                     over1_pct=np.mean([v['over1_pct'] for v in a])))
    save('summary.csv',totals);save('quintile_summary.csv',qsum);save('change_summary.csv',pairs)
    return totals
def timing(totals):
    paths=['init_only','0','1','2','3','4']
    times=load('timings.csv');checks=load('checks.csv');matches=load('matches.csv')
    assert len(matches)==60 and max(abs(float(v['delta'])) for v in matches)<1e-5
    assert len(times)==180 and len(checks)==36
    summary=[];paired=[];last=None
    for k in paths:
        sel=[a for a in checks if a['path']==k]
        assert len(sel)==6 and all(int(a['builds'])==int(k!='init_only') for a in sel)
        assert all(float(a[z])==0 for a in sel for z in ('max_flow_diff','max_info_diff'))
        epe=np.mean([float(a['epe']) for a in sel])
        step=int(k) if k!='init_only' else 0
        ref=next(a for a in totals if a['group']=='pilot6' and a['step']==step and a['region']=='full')
        assert abs(epe-ref['epe'])<1e-5
        keyed={(a['repeat'],a['name']):float(a['ms']) for a in times if a['path']==k}
        assert len(keyed)==30
        ms=np.array([keyed[v] for v in sorted(keyed)])
        p25,p50,p75,p90=np.percentile(ms,[25,50,75,90])
        summary.append(dict(path=k,n=len(ms),p25=p25,median=p50,p75=p75,p90=p90,maximum=max(ms),epe6=epe))
        if last is not None:
            paired.append(dict(start=last,end=k,median_paired_ms=np.median(ms-prior),
                               positive_count=sum(ms>prior),n=len(ms)))
        last=k;prior=ms
    save('latency.csv',summary);save('paired_timing.csv',paired)
if __name__=='__main__':
    timing(stats())
    print('Analysis and consistency checks passed.')
