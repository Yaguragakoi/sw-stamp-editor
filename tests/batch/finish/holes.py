# 地形の小さな穴を 0.25 m で探し、まわりの高さ・色の小さな板でふさぐ（追加メッシュ swh）
import sys,os,json
sys.path[:0]=['/home/claude/yk','/home/claude/models']
import numpy as np,geo,shore
from scipy import ndimage as nd
O=sys.argv[1];BASE=sys.argv[2].rstrip('/');shore.OUT=BASE+'/';INS={}
sys.path.append('/home/claude/shin')
import base as shb
from scipy.spatial import cKDTree
from scipy.interpolate import griddata
_S=shb.rails(BASE+'/');_R=np.concatenate([_S[:,0]+(_S[:,1]-_S[:,0])*u for u in np.linspace(0,1,9)]);KR=cKDTree(_R[:,[0,2]])
sys.path.append('/home/claude/road')
_av=sys.argv;sys.argv=['x']
from shot import E as _E,RO as _RO,RM as _RM,LO as _LO
sys.argv=_av;_RD=[];_RW=[]
for _p in [_E]+_RO+_RM+[_LO]: _q=np.arange(0,_p.L,2.);_a=_p.at(_q);_RD.append(np.c_[_a[:,0],_p.h(_q),_a[:,1]]);_RW.append(np.full(len(_q),float(_p.W)))
_RD=np.concatenate(_RD);_RW=np.concatenate(_RW);KRDW=cKDTree(_RD[:,[0,2]])
def onroad(x,z,lo,hi):
    for i in KRDW.query_ball_point((x,z),12.):
        if np.hypot(x-_RD[i,0],z-_RD[i,2])<_RW[i]+1.3 and _RD[i,1]-.1<hi and lo<_RD[i,1]+6.3: return True
    return False
def curved(V,P,L,k,ex,H,K,px,o):
    # 急な所：まわりの高さをなめらかに結んだ面でふさぐ。線路の上の空間には張らない
    h=H[ex];hole=L[ex]==k;big=nd.binary_dilation(hole,np.ones((3,3)),2);ring=big&~np.isnan(h);jj,ii=np.where(ring);X=(ex[1].start+ii+.5)*px-500;Z=(ex[0].start+jj+.5)*px-500;Yv=h[ring];C_=K[ex][ring]
    u,cn=np.unique(C_,axis=0,return_counts=True);col=tuple(int(q) for q in u[cn.argmax()]);n=0
    x0,x1,z0,z1=X.min(),X.max(),Z.min(),Z.max();st=.5;gx=np.arange(x0,x1+st,st);gz=np.arange(z0,z1+st,st);GX,GZ=np.meshgrid(gx,gz)
    Q=np.c_[X,Z];Y=griddata(Q,Yv,(GX,GZ),'linear');N_=griddata(Q,Yv,(GX,GZ),'nearest');Y=np.where(np.isnan(Y),N_,Y)-.05
    from scipy.ndimage import distance_transform_edt
    for a in range(len(gz)-1):
        for b in range(len(gx)-1):
            cx,cz=gx[b]+st/2,gz[a]+st/2;i=int((cx+500)/px)-ex[1].start;j=int((cz+500)/px)-ex[0].start
            if not(0<=j<big.shape[0] and 0<=i<big.shape[1]) or not big[max(0,j-1):j+2,max(0,i-1):i+2].any(): continue
            y=Y[a:a+2,b:b+2].mean();d_,q=KR.query((cx+o[0],cz+o[1]))
            if d_<2.7 and _R[q,1]-.45<Y[a:a+2,b:b+2].max() and Y[a:a+2,b:b+2].min()<_R[q,1]+5.8: continue
            if onroad(cx+o[0],cz+o[1],Y[a:a+2,b:b+2].min(),Y[a:a+2,b:b+2].max()): continue
            p=[(gx[b],Y[a,b],gz[a]),(gx[b+1],Y[a,b+1],gz[a]),(gx[b+1],Y[a+1,b+1],gz[a+1]),(gx[b],Y[a+1,b],gz[a+1])]
            for S in(V,P): S.quad(*p,col,(0,1,0))
            n+=1
    return n
import re,glob
names=sorted(re.search(r'island_(\d+_\d+)\.xml',f)[1] for f in glob.glob(BASE+'/data/tiles/*.xml'))
for nm in names:
    X,Y=map(int,nm.split('_'));T=[];C=[]
    for q in shore.ref(X,Y): t,c=shore.load(q);T.append(t);C.append(c)
    if not T: continue
    for dx in (-1,0,1):
        for dz in (-1,0,1):
            if dx or dz:
                for q in shore.ref(X+dx,Y+dz):
                    t,c=shore.load(q);t=t+[dx*1000,0,dz*1000];k=(t[:,:,0].max(1)>-500)&(t[:,:,0].min(1)<500)&(t[:,:,2].max(1)>-500)&(t[:,:,2].min(1)<500)
                    if k.any(): T.append(t[k]);C.append(c[k])
    T=np.concatenate(T).astype(float);C=np.concatenate(C)[:,0];px=.25;n=4000;H=np.full((n,n),np.nan,np.float32);K=np.zeros((n,n,3),np.uint8)
    lo=((T[:,:,[0,2]].min(1)+500)/px-.5).astype(int).clip(0,n-1);hi=((T[:,:,[0,2]].max(1)+500)/px+.5).astype(int).clip(0,n-1)
    for t,c,(i0,j0),(i1,j1) in zip(T,C,lo,hi):
        a,b,e=t;d=(b[2]-e[2])*(a[0]-e[0])+(e[0]-b[0])*(a[2]-e[2])
        if abs(d)<1e-7: continue
        x=-500+(np.arange(i0,i1+1)+.5)*px;z=(-500+(np.arange(j0,j1+1)+.5)*px)[:,None];l1=((b[2]-e[2])*(x-e[0])+(e[0]-b[0])*(z-e[2]))/d;l2=((e[2]-a[2])*(x-e[0])+(a[0]-e[0])*(z-e[2]))/d;l3=1-l1-l2
        k=(l1>=-1e-4)&(l2>=-1e-4)&(l3>=-1e-4);y=l1*a[1]+l2*b[1]+l3*e[1];s=H[j0:j1+1,i0:i1+1];u=k&~(s>y);s[u]=y[u];K[j0:j1+1,i0:i1+1][u]=c
    N=np.isnan(H);N[:3]=N[-3:]=0;N[:,:3]=N[:,-3:]=0;L,m=nd.label(N,np.ones((3,3)))
    if not m: continue
    V,P=geo.Soup(),geo.Soup();rep=[]
    for k,sl in enumerate(nd.find_objects(L),1):
        A=(L[sl]==k).sum()*px*px;j,i=sl
        if A>60: A<900 and rep.append(('大・曲面',round(A),curved(V,P,L,k,(slice(max(0,j.start-3),j.stop+3),slice(max(0,i.start-3),i.stop+3)),H,K,px,shb.center(X,Y)),(i.start*px-500,j.start*px-500)));A>=900 and rep.append(('大',round(A),(i.start*px-500,j.start*px-500)));continue
        ex=(slice(max(0,j.start-3),j.stop+3),slice(max(0,i.start-3),i.stop+3));h=H[ex];ring=nd.binary_dilation(L[ex]==k,np.ones((3,3)),2)&~np.isnan(h)
        jj,ii=np.where(ring);yy=h[ring];xx=(ex[1].start+ii+.5)*px-500;zz=(ex[0].start+jj+.5)*px-500
        # まわりに合わせた面。実際の地面より 4 cm 下
        M=np.c_[xx-xx.mean(),zz-zz.mean(),np.ones(len(xx))];w,*_=np.linalg.lstsq(M,yy,rcond=None);off=min(0,np.percentile(yy-M@w,10))-.04
        if np.std(yy-M@w)>.5: rep.append(('曲面',curved(V,P,L,k,ex,H,K,px,shb.center(X,Y)),(round(float(xx.mean())),round(float(zz.mean())))));continue
        f=lambda x,z:(x,float(w@[x-xx.mean(),z-zz.mean(),1]+off),z);x0,x1,z0,z1=xx.min()-.2,xx.max()+.2,zz.min()-.2,zz.max()+.2
        u,cn=np.unique(K[ex][ring],axis=0,return_counts=True);col=tuple(int(q) for q in u[cn.argmax()]);_o=shb.center(X,Y)
        if onroad(float(xx.mean())+_o[0],float(zz.mean())+_o[1],float(yy.min()),float(yy.max())): continue
        for S in (V,P): S.quad(f(x0,z0),f(x1,z0),f(x1,z1),f(x0,z1),col,(0,1,0))
        rep.append((round(float(A),2),(round(float(xx.mean())),round(float(zz.mean())))))
    print(nm,len(rep),rep[:6])
    if V.P:
        os.makedirs(O+'/meshes/sw_coast',exist_ok=True);t=f'arid_island_{nm}';geo.write_meshes(V,f'{O}/meshes/sw_coast/{t}_h1');geo.write_phys(P,f'{O}/meshes/sw_coast/{t}_h1.phys')
        INS[t]=dict(meshes=[f'\t\t<mesh id="swh_h1" file_name="meshes/sw_coast/{t}_h1_0.mesh">\n\t\t\t<transform/>\n\t\t</mesh>'],physics_meshes=[f'\t\t<physics_mesh id="swh_h1_ph" file_name="meshes/sw_coast/{t}_h1.phys">\n\t\t\t<transform/>\n\t\t</physics_mesh>'])
json.dump(INS,open(O+'/insert_holes.json','w'))
