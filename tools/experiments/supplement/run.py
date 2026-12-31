"""Measure latency and +24 px crops after check_motion.py has made the six reference pairs."""
import sys, csv, json, hashlib, platform, random, time, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
for line in (ROOT.parent/'manifest.txt').read_text().splitlines():
    checksum, path = line.split('  ')
    if path in ('inputs/GrabCut.zip', 'weights/spring-S.safetensors'):
        assert hashlib.sha256((ROOT.parent/path).read_bytes()).hexdigest() == checksum
from sea_test import net, torch, np, image_tensor, outputs, crop, names, nv, Image, cv
from unittest.mock import patch
import raft
OUT = ROOT/'data'
RAW = OUT/'raw'
RAW.mkdir(parents=True,exist_ok=True)
cases = sorted(Path(f).stem for f in zipfile.ZipFile('inputs/GrabCut.zip').namelist()
               if '/data_GT/' in f and not f.endswith('/'))
assert len(set(cases)) == len(cases) == 50 and set(names) <= set(cases)
def pair(n):
    src = crop(n,(536,320))
    return src[:,24:], src[:,:512]
def input_pair(n):
    return tuple(map(image_tensor,pair(n)))
def write(name,rows):
    with (OUT/name).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
# init_only is a separate control. The ordinary runtime iters=0 still builds the volume.
paths=['init_only','0','1','2','3','4']
def configure(k):
    net.args.iters=0 if k=='init_only' else 4
    return 0 if k=='init_only' else int(k)

@torch.inference_mode()
def benchmark():
    pairs={n:input_pair(n) for n in names}
    checks=[]
    for n,(x,y) in pairs.items():
        ref=net(x,y,iters=configure('4'),test_mode=True)
        for k in paths:
            t=configure(k)
            with patch.object(raft,'CorrBlock',wraps=raft.CorrBlock) as corr:
                pred=net(x,y,iters=t,test_mode=True)
                assert corr.call_count==int(k!='init_only')
            assert len(pred['flow'])==t+1
            delta=[float((pred[key][-1]-ref[key][t]).abs().max()) for key in ('flow','info')]
            assert max(delta)<1e-5,delta
            e=torch.linalg.vector_norm(pred['final'][0,:,:,:488]-x.new_tensor([24,0])[:,None,None],dim=0)
            checks.append(dict(name=n,path=k,builds=corr.call_count,max_flow_diff=delta[0],
                               max_info_diff=delta[1],epe=e.mean().item()))
            del pred,e
        del ref
    write('checks.csv',checks)
    print('Verified all six paths on each pilot pair')
    # Warm up each path once on every input. Timings start with inputs resident on GPU.
    for n in names:
        for k in paths:
            net(*pairs[n],iters=configure(k),test_mode=True)
    torch.cuda.synchronize()
    rng=random.Random(20261221)
    log=[]
    for repeat in range(5):
        order=names.copy()
        rng.shuffle(order)
        for n in order:
            x,y=pairs[n]
            sequence=paths.copy()
            rng.shuffle(sequence)
            for pos,k in enumerate(sequence):
                t=configure(k)
                torch.cuda.synchronize()
                start=time.perf_counter_ns()
                yhat=net(x,y,iters=t,test_mode=True)
                torch.cuda.synchronize()
                ms=(time.perf_counter_ns()-start)/1e6
                del yhat
                log.append(dict(repeat=repeat+1,name=n,position=pos+1,path=k,ms=ms))
        print('Timing block',repeat+1)
    write('timings.csv',log)
    configure('4')

def main():
    reference = ROOT.parent / 'results' / 'check.json'
    if not reference.exists():
        raise SystemExit('Run python check_motion.py first to create results/check.json.')
    old = {d['name']: d for d in json.loads(reference.read_text(encoding='utf8')) if d['mode']=='crop'}
    env=dict(gpu=torch.cuda.get_device_name(),driver=str(nv.nvmlSystemGetDriverVersion()),
             python=platform.python_version(),pytorch=torch.__version__,cuda=torch.version.cuda,
             pillow=Image.__version__,numpy=np.__version__,opencv=cv.__version__,seed=20261221,
             tf32_matmul=torch.backends.cuda.matmul.allow_tf32,tf32_cudnn=torch.backends.cudnn.allow_tf32,
             samples=cases,pilot=names,checkpoint='spring-S',gt=[24,0],size_wh=[512,320],
             valid_x=[0,487],config=vars(net.args))
    (OUT/'environment.json').write_text(json.dumps(env,indent=2),encoding='utf8')
    benchmark()
    matches=[]
    for n in names+[n for n in cases if n not in names]:
        a,b=pair(n)
        f,u,info=outputs(a,b)
        assert f.shape==(5,320,512,2) and u.shape==(5,320,512) and np.isfinite(info).all()
        if n in names:
            err=np.linalg.norm(f[:,:,:488]-np.float32([24,0]),axis=-1)
            for area,z in [('full',err),('inner',err[:,32:-32,32:-32])]:
                for t,score in enumerate(z.mean((1,2))):
                    base=old[n][area][t]
                    matches.append(dict(name=n,region=area,step=t,old_epe=base,new_epe=float(score),
                                        delta=float(score)-base))
                    assert abs(score-base)<1e-5
        np.savez(RAW/(n+'.npz'),flow=f,uncertainty=u,info=info)
        if n in names:
            Image.fromarray(a).save(RAW/(n+'_a.png'))
            Image.fromarray(b).save(RAW/(n+'_b.png'))
        print('Saved',n)
    write('matches.csv',matches)
    print('Done')
if __name__=='__main__':
    main()
