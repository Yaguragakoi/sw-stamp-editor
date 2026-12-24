import sys;sys.path[:0]=['/home/claude/road','/home/claude/yk'];a=sys.argv;sys.argv=['x']
import cv2,numpy as np;from shot import E,RO,RM,LO
T=cv2.imread('/tmp/top.png');h=T.shape[0];out=a[1];ims=[]
for s in a[2:]:
    x0,x1,z0,z1=map(float,s.split(','));k=900/((z1-z0)/2);c=T[h-int(z1/2):h-int(z0/2),int(x0/2):int(x1/2)];c=cv2.resize(c,None,fx=k,fy=k,interpolation=cv2.INTER_AREA if k<1 else cv2.INTER_LINEAR)
    f=lambda x,z:(int((x-x0)/2*k),int((z1-z)/2*k))
    for p,col in [(E,(0,140,255))]+[(p,(0,0,255)) for p in RO]+[(p,(255,0,200)) for p in RM]:
        q=p.at(np.arange(0,p.L,8.));cv2.polylines(c,[np.array([f(*v) for v in q])],False,col,2)
        if p in RO:
            m=[v for v in q if x0<v[0]<x1 and z0<v[1]<z1]
            if m: i=RO.index(p);cv2.putText(c,str(i),f(*m[len(m)//2]),0,.6,(255,255,0),2)
    st=500 if x1-x0>2500 else 200 if x1-x0>900 else 100
    for v in np.arange(np.ceil(x0/st)*st,x1,st): cv2.putText(c,f'{v:.0f}',(f(v,0)[0],12),0,.45,(255,255,255),1);cv2.line(c,(f(v,0)[0],0),(f(v,0)[0],900),(200,200,200),1)
    for v in np.arange(np.ceil(z0/st)*st,z1,st): cv2.putText(c,f'{v:.0f}',(2,f(0,v)[1]),0,.45,(255,255,255),1);cv2.line(c,(0,f(0,v)[1]),(c.shape[1],f(0,v)[1]),(200,200,200),1)
    ims.append(c)
cv2.imwrite(out,np.hstack(ims))
