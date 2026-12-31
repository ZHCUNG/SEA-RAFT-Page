import zipfile,io
from PIL import Image,ImageOps
import numpy as np
from pathlib import Path
names=['sheep','teddy','flower','scissors','book','llama']
def grab(n, archive='inputs/GrabCut.zip'):
 with zipfile.ZipFile(archive) as z:
  def read(key):
   fn=next(f for f in z.namelist() if key in f and Path(f).stem==n)
   return Image.open(io.BytesIO(z.read(fn)))
  return read('/data_GT/').convert('RGB'),read('/boundary_GT/').convert('RGB').getchannel('B')
def crop(n,size,archive='inputs/GrabCut.zip'):
 return np.array(ImageOps.fit(grab(n,archive)[0],size,method=Image.Resampling.LANCZOS))
if __name__=='__main__':
 for n in names:print(n,grab(n)[0].size,np.unique(grab(n)[1]))
 print(Image.open('repos/sea/custom/image1.jpg').size)
