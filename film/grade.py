import sys,numpy as np
from scipy.ndimage import gaussian_filter as G, gaussian_filter1d as G1
from PIL import Image
src,out,ex=sys.argv[1],sys.argv[2],float(sys.argv[3]); a=np.load(src).astype(float)*ex; h,w,_=a.shape; k=w/1920
hi=np.clip(a-1,0,14); b=sum(np.stack([G(hi[...,c],s*k) for c in range(3)],-1)*g for s,g in((4,.1),(16,.07),(60,.06),(170,.05)))
st=np.clip(a-5,0,12).mean(-1); st=G1(G1(st,90*k,axis=1),1.2*k,axis=0)[...,None]*np.array([.45,.75,1.])*.28
c=a+b+st; y,x=np.mgrid[0:h,0:w]; r=((x/w-.5)**2+((y/h-.5)*.6)**2); c*=(1-1.15*r)[...,None]
l=c.mean(-1,keepdims=True); c=l+(c-l)*1.06; c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14); c=np.clip(c,0,1)**(1/2.2)
c=c+np.array([-.008,.002,.012])*(1-c)**3; rng=np.random.default_rng(1); c+=G(rng.normal(0,1,(h,w)),.6*k)[...,None]*.017
Image.fromarray((np.clip(c,0,1)*255).astype('uint8')).save(out)
