# 踏切の停止線を左側の車線へ移す（右側に引いてあった）。 stopline.py <out>
import sys,re,os,glob,struct;sys.path[:0]=['/home/claude/road','/home/claude/yk','/home/claude/models','/home/claude/shin'];O=sys.argv[1].rstrip('/')+'/';sys.argv=['x']
import shot,dem,geo,numpy as np;from dem import center
from scipy.spatial import cKDTree;KT=cKDTree(np.load('/tmp/env.npz')['Q'][:,[0,2]]);L=[];BK=[]
for r in [shot.E]+shot.RO+shot.RM+[shot.LO]:
    for a,b,_ in getattr(r,'xr',[]):
        for q,sg in((a-3.6,-1),(b+3.6,1)):
            if 2<q<r.L-2:
                v=-1.75 if sg<0 else 1.75;c=r.at(q,v);w=np.linspace(.1,3.4,7)*-np.sign(v);z=q
                while 1.<z<r.L-1. and abs(z-q)<14 and KT.query(r.at(np.full(7,z),w))[0].min()<3.: z+=sg*.25
                BK.append(abs(z-q));L.append((c,q,z,sg,float(r.h(q)),r.at(q+.5)-r.at(q-.5),r))
n=0;done=set()
for f in sorted(glob.glob(O+'meshes/sw_hw/*_h1_*.mesh')):
    k=tuple(map(int,re.search(r'_(\d+)_(\d+)_h1',f).groups()));o=np.array(center(*k));dem.M=O
    J=[i for i,l in enumerate(L) if np.abs(l[0]-o).max()<520]
    if not J: continue
    T,C=dem.load(f[len(O):]);T=np.asarray(T,float);C=np.asarray(C);C=(C[:,0] if C.ndim==3 else C)[:,:3];w=C.min(1)>200;ch=0
    for i in J:
        c,q,z,sg,h,t,r=L[i];t=t/np.hypot(*t);nn=np.array([-t[1],t[0]]);d=T[:,:,[0,2]]+o-c;al=np.abs(d@t);la=np.abs(d@nn);m=w&(al<.45).all(1)&(la<1.95).all(1)&(np.abs(T[:,:,1]-h)<1.3).all(1)
        # 進む向きに細い区画線（幅 .14、長さがこの範囲を超える）は all(1) で外れる
        if m.any():
            u=T[m].reshape(-1,3);e=(u[:,[0,2]]+o-c);da=e@t;dl=e@nn;r0=r.at(q);n1=r.at(q,1.)-r0;s1=np.sign(n1@nn);v0=(1.75 if sg>0 else -1.75)+dl*s1;q2=np.clip(z+da,0,r.L);P=r.at(q2,v0+(3.5 if sg<0 else -3.5));y=r.h(q2)+(u[:,1]-r.h(np.clip(q+da,0,r.L)))
            T[m]=np.c_[P[:,0]-o[0],y,P[:,1]-o[1]].reshape(-1,3,3);ch+=int(m.sum());done.add(i)
    if ch: geo.write_mesh(T,C.astype(np.uint8),'/tmp/sl.mesh');os.unlink(f);open(f,'wb').write(open('/tmp/sl.mesh','rb').read());n+=ch
print('下げた',np.round([b for b in BK if b>0],1));print('停止線',len(L),'移した',len(done),'三角形',n);[print('無い',L[i][0].round(0)) for i in range(len(L)) if i not in done]
