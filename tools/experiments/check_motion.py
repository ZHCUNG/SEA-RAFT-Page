from sea_test import *
result=[]
for n in names:
 for mode in ['reflect','crop']:
  if mode=='reflect':
   a=crop(n,(512,320));b=cv.warpAffine(a,np.float32([[1,0,24],[0,1,0]]),(512,320),borderMode=cv.BORDER_REFLECT_101)
  else:
   src=crop(n,(536,320));a=src[:,24:];b=src[:,:512]
  f,u,info=outputs(a,b)
  if n=='book' and mode=='crop':
   save('crop_a',a);save('crop_b',b)
   np.save(O/'crop_grid.npy',f[:,::4,::4])
   np.savez_compressed(O/'crop.npz',flow=f,info=info,uncertainty=u)
  err=np.linalg.norm(f[:,:,:488]-np.float32([24,0]),axis=-1)
  if n=='book' and mode=='crop':
   for j in range(5):
    save('crop'+str(j),showflow(f[j],28))
    save('crop_u'+str(j),tint(u[j],np.percentile(u,99)))
    save('crop_err'+str(j),np.pad(tint(err[j],1.),((0,0),(0,24),(0,0))))
  result.append(dict(name=n,mode=mode,full=err.mean((1,2)).tolist(),inner=err[:,32:-32,32:-32].mean((1,2)).tolist()))
for mode in ['reflect','crop']:
 for k in ['full','inner']:
  e=np.array([r[k] for r in result if r['mode']==mode])
  print(mode,k,e.mean(0),sum(e[:,4]>e[:,2]))
dump('check',result)
