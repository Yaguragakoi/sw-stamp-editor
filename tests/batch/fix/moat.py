# 地図の外側に足したタイルとの境が「四角い崖と細い海」になっている所を、陸続きの地形にする → fix/D.npz（タイルごと 51×51 の高さの足し分）
import numpy as np,scipy.sparse as sp;from scipy.sparse.linalg import spsolve;from scipy import ndimage as nd
V=np.load('/home/claude/fix/V.npz');V={tuple(map(int,k.split('_'))):V[k] for k in V.files}
NZ,NX=50*14+1,50*30+1;G=np.full((NZ,NX),-60.)
for (X,Y),v in V.items():
    j,i=(Y-3)*50,(X-2)*50
    if j+51<=NZ and i+51<=NX: G[j:j+51,i:i+51]=np.maximum(G[j:j+51,i:i+51],v)
Z=np.zeros((NZ,NX),bool);R=26    # 低い側 520 m まで直してよい
def side(k,d):
    j,i=(k[1]-3)*50,(k[0]-2)*50;s=np.s_
    Z[{'W':s[j:j+51,i+1:i+R],'E':s[j:j+51,i+50-R+1:i+50],'S':s[j+1:j+R,i:i+51],'N':s[j+50-R+1:j+50,i:i+51]}[d]]=True
L=[((3,5),'W'),((3,6),'W'),((2,12),'N'),((3,13),'W'),((2,14),'S'),((4,4),'W'),((3,5),'S'),((4,4),'S'),((5,4),'S'),((6,4),'S'),((7,4),'S'),((5,14),'N'),((25,15),'E'),((26,14),'N'),((27,15),'W'),((27,15),'E'),((28,14),'N'),((29,14),'N'),((30,7),'N'),((30,9),'N')]+[((29,y),'E') for y in range(8,15)]
for k,d in L: side(k,d)
# かどのタイル：両どなりの帯にはさまれた所（3 方向から境が来る角）も含める
for k,s in(((4,5),(slice(0,R),slice(0,R))),((3,14),(slice(0,R),slice(0,R))),((3,12),(slice(50-R,51),slice(0,R))),((29,15),(slice(0,0),slice(0,0))),((25,14),(slice(50-R,51),slice(50-R,51))),((27,14),(slice(50-R,51),slice(0,51)))):
    j,i=(k[1]-3)*50,(k[0]-2)*50;Z[j:j+51,i:i+51][s]=True
# 境の線そのもの：高い側の値に固定（G は最大を取ってある）
B=np.zeros_like(Z)
for (X,Y),v in V.items():
    j,i=(Y-3)*50,(X-2)*50
    for a,b,q,w in(((X+1,Y),None,v[:,50],lambda u:u[:,0]),((X,Y+1),None,v[50],lambda u:u[0])):
        if a in V:
            u=w(V[a]);m=np.abs(u-q)>.5
            if a[0]>X: B[j:j+51,i+50]|=m
            else: B[j+50,i:i+51]|=m
_n=[(3,5),(3,6),(2,12),(3,13),(2,14),(4,4),(5,4),(6,4),(7,4),(5,14),(25,15),(26,14),(27,15),(28,14),(29,14)]+[(29,y) for y in range(8,14)];_q=np.argwhere(B&nd.binary_dilation(Z,iterations=2));np.save('/home/claude/fix/B.npy',_q[:,::-1]*20.);Z&=~B;Z[0]=Z[-1]=False;Z[:,0]=Z[:,-1]=False
# 直す範囲の中の固定点：元の地形が十分自然な所（帯の内側の端）は境界条件として使う。海へ開いている所は海のまま
idx=-np.ones(Z.shape,int);q=np.argwhere(Z);idx[Z]=np.arange(len(q));print('直す点',len(q))
r=[];c=[];d=[];b=np.zeros(len(q))
for n,(j,i) in enumerate(q):
    r.append(n);c.append(n);d.append(4.)
    for dj,di in((1,0),(-1,0),(0,1),(0,-1)):
        t=idx[j+dj,i+di]
        if t>=0: r.append(n);c.append(t);d.append(-1.)
        else: b[n]+=max(G[j+dj,i+di],-12.)
F=G.copy();F[Z]=spsolve(sp.csr_matrix((d,(r,c)),shape=(len(q),)*2),b)
rng=np.random.default_rng(7);N=sum(nd.zoom(rng.normal(size=(NZ//s+3,NX//s+3)),s,order=3)[:NZ,:NX]*a for s,a in((12,1.),(5,.8),(3,.55),(2,.3)));N=1.1-np.abs(N)*1.25
e=np.clip(nd.distance_transform_edt(Z)/7,0,1);F0=F;F=np.where(Z,F+N*np.clip(np.abs(F)*.2,0.,17.)*e*(F>1),F);F=np.where(Z&(F0>2),np.maximum(F,np.minimum(F0,1.6+F0*.45)),F)
D={}
for (X,Y),v in V.items():
    j,i=(Y-3)*50,(X-2)*50
    if j+51>NZ or i+51>NX: continue
    f=F[j:j+51,i:i+51];z=(Z|B)[j:j+51,i:i+51];dh=np.where(z,np.maximum(f-v,0),0)
    if dh.max()>2.5 and (X,Y) not in((17,14),(17,15),(18,14),(19,14),(19,15)): D[f'{X}_{Y}']=dh
np.savez('/home/claude/fix/D.npz',**D);print(len(D),sorted(D))
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
fig,a=plt.subplots(2,2,figsize=(18,18))
for ax,(x0,x1,z0,z1) in zip(a.flat,((0,5500,0,4000),(23000,29500,9500,14000),(0,3000,8500,13500),(26000,29500,3500,9500))):
    g=np.gradient(F,20);sh=np.clip(.75-g[1]*.6-g[0]*.4,0.2,1.3);im=plt.cm.terrain(np.clip((F+30)/200,0,1))[...,:3]*sh[...,None];im[F<0]=(.3,.45,.6);ax.imshow(np.clip(im,0,1),origin='lower',extent=(-10,NX*20-10,-10,NZ*20-10));ax.contour(np.arange(NX)*20,np.arange(NZ)*20,Z,[.5],colors='r',linewidths=.5);ax.set_xlim(x0,x1);ax.set_ylim(z0,z1)
plt.tight_layout();plt.savefig('/tmp/moat.png',dpi=60)
