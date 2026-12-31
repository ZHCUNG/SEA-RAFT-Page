from common import *
from samples import *
import argparse
from safetensors.torch import load_file
sys.path.insert(0,'repos/sea/core')
from raft import RAFT
from extractor import ResNetFPN
from unittest.mock import patch
cfg=argparse.Namespace(**json.loads(Path('repos/sea/config/eval/spring-S.json').read_text()))
# Complete model checkpoint replaces all tensors. Skip the redundant ImageNet warm start.
with patch.object(ResNetFPN,'_init_weights',lambda *a:None):
 net=RAFT(cfg)
state=load_file('weights/spring-S.safetensors')
# Safetensors omits duplicate references. Restore only verified aliases, never synthesize tensors.
live=net.state_dict(keep_vars=True)
known={id(t):k for k,t in live.items() if k in state}
aliases={k:known[id(t)] for k,t in live.items() if k not in state}
for name,source in aliases.items():state[name]=state[source]
print('aliases',len(aliases),list(aliases.items())[:1],net.load_state_dict(state,strict=True))
net.eval().cuda()
@torch.inference_mode()
def predict(a,b):
 return net(a,b,iters=4,test_mode=True)
def outputs(a,b):
 p=predict(image_tensor(a),image_tensor(b))
 f=np.stack([v[0].permute(1,2,0).cpu().numpy() for v in p['flow']])
 info=torch.cat(p['info'])
 u=(info[:,:2].softmax(dim=1)*torch.stack([info[:,2].clamp(0,10),info[:,3].clamp(0,0)],1)).sum(1).cpu().numpy()
 assert len(f)==5 and np.isfinite(f).all() and np.isfinite(u).all()
 return f,u,info.cpu().numpy()
def showflow(f,scale):
 mag,ang=cv.cartToPolar(f[...,0],f[...,1],angleInDegrees=True)
 hsv=np.zeros((*mag.shape,3),np.uint8)
 hsv[...,0]=np.round(ang/2).astype('uint8')%180
 hsv[...,1]=np.minimum(mag*255/scale,255)
 hsv[...,2]=255
 return cv.cvtColor(hsv,cv.COLOR_HSV2RGB)
def pair(name,a,b):
 f,u,info=outputs(a,b)
 save(name+'_a',a);save(name+'_b',b)
 np.savez_compressed(O/(name+'.npz'),flow=f,info=info,uncertainty=u)
 scale=float(max(1,np.percentile(np.linalg.norm(f[-1],axis=-1),98)))
 us=float(max(.01,np.percentile(u,99)))
 for j in range(5):
  save(name+str(j),showflow(f[j],scale));save(name+'_u'+str(j),tint(u[j],us))
 np.save(O/(name+'_grid.npy'),f[:,::4,::4])
 return dict(vmax=scale,umax=us,shape=list(f.shape))
if __name__=='__main__':
 src=[Image.open('repos/sea/custom/image'+str(j)+'.jpg').convert('RGB') for j in (1,2)]
 print('original',src[0].size)
 def resize(w):return [np.array(im.resize((w,round(w*im.height/im.width/8)*8),Image.Resampling.LANCZOS)) for im in src]
 result={'bench':[],'shared_keys':aliases}
 for w in [512,768]:
  a,b=resize(w);x=image_tensor(a);y=image_tensor(b)
  result['bench'].append(measure(net,lambda:predict(x,y),f'{w}×{a.shape[0]} ×2')); del x,y
 result['real']=pair('real',a,b)
 tests=[]
 for n in names:
  a=crop(n,(512,320))
  for dx in [0,4,12,24]:
   b=cv.warpAffine(a,np.float32([[1,0,dx],[0,1,0]]),(512,320),borderMode=cv.BORDER_REFLECT_101)
   f,u,_=outputs(a,b)
   err=np.linalg.norm(f[:,:,:512-dx]-np.float32([dx,0]),axis=-1)
   tests.append(dict(name=n,dx=dx,epe=err.mean((1,2)).tolist(),median=np.median(f[-1,:,:512-dx],axis=(0,1)).tolist()))
 result['trials']=tests
 for dx in [0,4,12,24]:
  print('dx',dx,np.mean([x['epe'] for x in tests if x['dx']==dx],0))
 # masked foreground shifts; reference flow only at visible pixels
 a,gt=grab('teddy')
 a=np.array(a);m=np.uint8(np.array(gt)>128)
 a=cv.resize(a,(512,384));m=cv.resize(m,(512,384),interpolation=cv.INTER_NEAREST)
 bg=crop('book',(512,384))
 x=bg.copy();x[m>0]=a[m>0]
 y=bg.copy();y[:,28:][m[:,:-28]>0]=a[:,:-28][m[:,:-28]>0]
 result['motion']=pair('motion',x,y)
 f=np.load(O/'motion.npz')['flow']
 region=m.astype(bool);region[:,-28:]=False
 result['object_epe']=np.linalg.norm(f[:,region]-np.float32([28,0]),axis=-1).mean(1).tolist()
 print('object',result['object_epe'])
 dump('sea',result)
