# 在来線のホームの縁を、カーブの張り出しに合わせてなだらかに広げる。元（配った 1224d のホーム）から作り直す。 platedge.py <out> <元のフォルダ>
import sys,re,os,glob,struct;sys.path[:0]=['/home/claude/yk','/home/claude/models'];O,S=[a.rstrip('/')+'/' for a in sys.argv[1:3]];sys.argv=['x']
import numpy as np,geo,dem
from dem import center
from scipy.spatial import cKDTree
exec(open('/home/claude/port/ngycut.py').read().split("X0,X1")[0].split("sys.argv=['x']\n",1)[1])
z=np.load('/tmp/env.npz');Q,D,W=z['Q'],z['D'],z['W'];K=cKDTree(Q[:,[0,2]]);RA=np.maximum(1.82,1.74+np.minimum(W-1.5,.5));SL=1/28.;cache={}
def need(i,sd):   # 線路に沿ってなだらかに（1:28 より急に変えない）
    if (i,sd) not in cache:
        j=np.array(K.query_ball_point(Q[i,[0,2]],16.));j=j[(np.abs(D[j]@D[i])>.94)&(np.abs(Q[j,1]-Q[i,1])<1.2)];sg=(D[j]@D[i]<0).astype(int);v=(Q[j]-Q[i])[:,[0,2]];la=np.abs(-v[:,0]*D[i,1]+v[:,1]*D[i,0]);al=np.abs(v@D[i]);k=la<np.maximum(.5,al*al/90);cache[i,sd]=float((RA[j[k],sd^sg[k]]-np.hypot(*v[k].T)*SL).max())
    return cache[i,sd]
def push(v):
    d,i=K.query(v[:,[0,2]]);q=Q[i];n=np.c_[-D[i][:,1],D[i][:,0]];of=((v-q)[:,[0,2]]*n).sum(1);a=np.abs(of);sd=(of>0).astype(int);h=v[:,1]-q[:,1];al=np.abs(((v-q)[:,[0,2]]*D[i]).sum(1));w=v.copy();m=(a>.75)&(a<3.6)&(h>-1.3)&(h<4.6)&(al<.6)
    # その場の縁の距離：近くのホームの点の最小
    e=np.where(m,a,9.);key=[(int(x),int(y)) for x,y in zip(i,sd)];I=np.where(m)[0]
    if not len(I): return w,0,0.
    KV=cKDTree(v[I][:,[0,2]]);mx=0.;c=0;ED={}
    for r in I:
        nb=I[KV.query_ball_point(v[r,[0,2]],3.2)];t=np.abs((v[nb]-v[r])[:,[0,2]]@D[i[r]]);nb=nb[(t<1.)&(sd[nb]==sd[r])&(np.abs(Q[i[nb],1]-q[r,1])<1.2)];ED[r]=max(1.5,e[nb].min())
    top=[r for r in I if h[r]>.6 and h[r]<1.4 and a[r]<ED[r]+.03 and ED[r]<2.7];KT=cKDTree(v[top][:,[0,2]]) if top else None;top=np.array(top)   # 実際の縁
    def real(r):
        if KT is None: return 0.
        j=top[KT.query_ball_point(v[r,[0,2]],15.)];j=j[(np.abs(D[i[j]]@D[i[r]])>.94)&(np.abs(Q[i[j],1]-q[r,1])<1.2)]
        if not len(j): return 0.
        g=(D[i[j]]@D[i[r]]<0).astype(int);j=j[(sd[j]^g)==sd[r]]
        if not len(j): return 0.
        dl=np.abs((v[j]-v[r])[:,[0,2]]@D[i[r]]);return float((np.array([max(ED[x],need(int(i[x]),int(sd[x]))) for x in j])-dl*SL)[dl<14].max(initial=0.))
    for r in I:
        nb=I[KV.query_ball_point(v[r,[0,2]],3.2)];t=np.abs((v[nb]-v[r])[:,[0,2]]@D[i[r]]);nb=nb[(t<1.)&(sd[nb]==sd[r])&(np.abs(Q[i[nb],1]-q[r,1])<1.2)];ed=max(1.5,e[nb].min());R=max(need(int(i[r]),int(sd[r])),real(r));g=R-ed
        if g<=.004: continue
        f=np.clip(1-(a[r]-ed)/(4.*max(g,.35)),0,1);x=g*f*np.sign(of[r]);w[r,0]+=n[r,0]*x;w[r,2]+=n[r,1]*x;c+=1;mx=max(mx,g)
    return w,c,mx
N=0
for f in sorted(glob.glob(S+'meshes/sw_rails/*_swp*')):
    p=f[len(S):]
    if not os.path.exists(O+p): continue
    k=tuple(map(int,re.search(r'island_(\d+)_(\d+)',p).groups()));o=np.array([center(*k)[0],0,center(*k)[1]])
    if p.endswith('.mesh'): dem.M=S;T,C=dem.load(p);T=np.asarray(T,float);C=np.asarray(C);C=(C[:,0] if C.ndim==3 else C)[:,:3]
    else: L=rphys(f);T=np.concatenate(L).astype(float)
    u,ix=np.unique(T.reshape(-1,3).round(4),axis=0,return_inverse=True);w,c,mx=push(u+o);T=(w-o)[ix].reshape(-1,3,3);N+=c;os.unlink(O+p)
    if p.endswith('.mesh'): geo.write_mesh(T,C.astype(np.uint8),O+p)
    else: wphys([T[a:a+20000] for a in range(0,len(T),20000)],O+p)
print('動かした点',N)
