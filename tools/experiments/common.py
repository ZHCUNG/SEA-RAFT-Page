from pathlib import Path
import sys,os,time,threading,json,gc,hashlib
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
import cv2 as cv,numpy as np, torch
from PIL import Image
import pynvml as nv
nv.nvmlInit()
gpu=nv.nvmlDeviceGetHandleByIndex(0)
def board():return round(nv.nvmlDeviceGetMemoryInfo(gpu).used/2**20,1)
boot=board()
torch.manual_seed(7)
np.random.seed(7)
torch.backends.cudnn.allow_tf32=False
torch.backends.cuda.matmul.allow_tf32=False
torch.set_num_threads(3)
O=Path('results')
O.mkdir(exist_ok=True)
def save(name,rgb):
 a=np.asarray(rgb)
 if a.dtype!=np.uint8:a=np.clip(np.rint(a),0,255).astype('uint8')
 Image.fromarray(a).save(O/(name+'.png'))
def tint(a,hi=None):
 if hi==None:hi=np.percentile(a,99.7)
 return cv.applyColorMap(np.uint8(np.clip(a/max(hi,1e-6),0,1)*255),cv.COLORMAP_VIRIDIS)[:,:,::-1]
def image_tensor(img):return torch.from_numpy(np.array(img,copy=True,order='C')).permute(2,0,1)[None].cuda().float()
def measure(model,run,label,steps=30):
 gc.collect();torch.cuda.empty_cache();torch.cuda.synchronize()
 for _ in range(6):run()
 torch.cuda.synchronize()
 torch.cuda.reset_peak_memory_stats()
 stop=threading.Event(); mem=[board()]
 def watch():
  while not stop.wait(0.008):mem.append(board())
 t=threading.Thread(target=watch,daemon=True);t.start()
 times=[]
 try:
  for _ in range(steps):
   torch.cuda.synchronize();start=time.perf_counter()
   y=run()
   torch.cuda.synchronize(); times.append(round((time.perf_counter()-start)*1000,4))
   del y
 finally:stop.set();t.join()
 mem.append(board())
 a=dict(input=label,params=sum(z.numel() for z in model.parameters()),gpu=torch.cuda.get_device_name(),torch=torch.__version__,cuda=torch.version.cuda,fp32=True,warmup=6,n=steps,ms=round(float(np.median(times)),2),p90=round(float(np.percentile(times,90)),2),allocated=round(torch.cuda.max_memory_allocated()/2**20,2),reserved=round(torch.cuda.max_memory_reserved()/2**20,2),board_start=boot,board_peak=max(mem),samples=len(mem))
 print(a,flush=True)
 a['times']=times;a['board_log']=mem
 return a
def dump(k,info):
 (O/(k+'.json')).write_text(json.dumps(info,ensure_ascii=False,indent=1,allow_nan=False),encoding='utf8')
