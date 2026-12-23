# 車で走れるか：全部の車線に沿って車の高さの線を飛ばし、当たる物を探す。つなぎ目の段差も測る。 python3 drive.py <out>
import sys,os,re,glob,collections;sys.path[:0]=['/home/claude/yk','/home/claude/shin','/home/claude/road']
import numpy as np;O=sys.argv[1].rstrip('/');sys.argv=['x']
from shot import E,IC,RO,RM,LO,AK
from ray import meshes,hits;from dem import center
from scipy.spatial import cKDTree
SG=collections.defaultdict(list)
for p in [E]+RO+RM+[LO]:
    q=np.arange(0,p.L,4.);V=(-6.2,-2.8,2.8,6.2) if p.kind=='exp' else (0,) if p.kind=='ramp' else (-2,2)
    for v in V:
        if p.kind=='exp' and abs(v)>3: qq=q[q>50]
        else: qq=q
        a=p.at(qq,v);y=p.h(qq);A=np.c_[a[:,0],y,a[:,1]]
        for i in range(len(A)-1): m=(A[i]+A[i+1])/2;SG[2+int(m[0]//1000),3+int(m[2]//1000)].append((A[i],A[i+1],p.name))
n=0
for (X,Y),S in sorted(SG.items()):
    f=next((b+f'/data/tiles/arid_island_{X}_{Y}.xml' for b in(O,'/home/claude/mod') if os.path.exists(b+f'/data/tiles/arid_island_{X}_{Y}.xml')),None)
    if not f: continue
    o=np.array([center(X,Y)[0],0,center(X,Y)[1]]);M=meshes(O,open(f).read(),r'sw_\w+')
    if not M: continue
    T=np.concatenate([np.asarray(m[1],float) for m in M]);src=np.concatenate([[k]*len(m[1]) for k,m in enumerate(M)]);C=np.concatenate([(np.asarray(m[2])[:,0] if np.asarray(m[2]).ndim==3 else np.asarray(m[2]))[:,:3] for m in M])
    H=hits([(a-o,b-o) for a,b,_ in S],T,R=((-.9,.35),(.9,.35),(0,1.2),(-.9,2.4),(.9,2.4),(0,3.7)));G=collections.defaultdict(list)
    for i,p,v,h in H: G[os.path.basename(M[src[i]][0]).split('_',4)[-1],round((p[0])/14),round(p[2]/14)].append((h,tuple((p+o).round(1).tolist()),C[i].tolist()))
    for k,g in G.items(): n+=1;print(X,Y,k[0],len(g),min(S,key=lambda q:np.abs((q[0]+q[1])/2-g[0][1]).sum())[2],g[0][1],'高さ',sorted({q[0] for q in g}),'色',g[0][2])
print('当たる所',n)
# つなぎ目
XP=[E,RM[0]]
for p in RM[1:]:
    E=XP[p.xi];q=E.at(p.q0+0);w=[]
    for u in(0,8,16,24): a=p.at(u);i=np.hypot(*(E.l-a).T).argmin();w.append(float(p.h(u)-E.y[i]))
    r=next(c['road'] for c in IC if c['n']==p.ic);i=np.hypot(*(r.l-p.l[-1]).T).argmin();e=float(p.y[-1]-r.y[i])
    if max(map(abs,w[:2]))>.12 or abs(e)>.12: print('段差',p.name,p.sd,p.di,np.round(w,2),round(e,2))
for r in RO:
    if r.join: o=r.join[0];i=np.hypot(*(o.l-r.l[-1]).T).argmin();e=float(r.y[-1]-o.y[i]);abs(e)>.12 and print('段差',r.name,'→',o.name,round(e,2))
