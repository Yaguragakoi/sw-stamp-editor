# 全体を上から見た絵（2 m/px）。海面より下は水の色を重ねる
from lib import *;import cv2
OUT=sys.argv[1];px=2.;TL=tiles(OUT);W,H=int(29000/px),int(14000/px);I=np.zeros((H,W,3),np.uint8);HH=np.full((H,W),-1e9,np.float32);I[:]=(70,110,150)
for k in TL:
    T,C,K=load(OUT,k)
    if not len(T): continue
    x0,z0=(k[0]-2)*1000.,(k[1]-3)*1000.;h,i,kk=rast(T,C,K,x0,z0,px,500,500);j0,i0=int(z0/px),int(x0/px)
    if j0<0 or i0<0 or j0+500>H or i0+500>W: continue
    none=h<-1e8;w=np.clip((-h)/6,0,1)[...,None]*.45+.4;u=(h<0);i=i.astype(float);i=np.where(u[...,None],i*(1-w)+np.array([64,116,160])*w,i);i[none]=(255,0,255);I[j0:j0+500,i0:i0+500]=i;HH[j0:j0+500,i0:i0+500]=h
np.save('/tmp/top_h.npy',HH);cv2.imwrite('/tmp/top.png',I[::-1,:,::-1]);print(len(TL),(HH<-1e8).mean())
