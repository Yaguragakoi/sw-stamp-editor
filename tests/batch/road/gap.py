# 道路の継ぎ目を全部測る：つなぎ目での路面の段差・勾配の折れ・すき間。実際のメッシュの高さで見る。 python3 gap.py <out>
import sys,os,re,glob,collections;sys.path[:0]=['/home/claude/yk','/home/claude/shin','/home/claude/road'];O=sys.argv[1].rstrip('/');sys.argv=['x']
import numpy as np;from shot import E,IC,RO,RM,LO,AK
from ray import meshes;from dem import center
_C={}
def tile(k):
    if k in _C: return _C[k]
    f=next((b+f'/data/tiles/arid_island_{k[0]}_{k[1]}.xml' for b in(O,'/home/claude/mod') if os.path.exists(b+f'/data/tiles/arid_island_{k[0]}_{k[1]}.xml')),None);T=[]
    if f:
        o=np.array([center(*k)[0],0,center(*k)[1]])
        for p,t,c in meshes(O,open(f).read(),r'sw_(?:hw|roads|real|front|town|shin|rails)'):
            if 'poles' in p or '_tracks_' in p: continue
            t=np.asarray(t,float);n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);v=np.abs(n[:,1])/(np.linalg.norm(n,axis=1)+1e-9);t=t[v>.5]
            if len(t): T.append(t+o)
    T=np.concatenate(T) if T else np.zeros((0,3,3));g=collections.defaultdict(list)
    lo=np.floor(T[:,:,[0,2]].min(1)/8).astype(int);hi=np.floor(T[:,:,[0,2]].max(1)/8).astype(int)
    for i,(a,b) in enumerate(zip(lo,hi)):
        if (b-a).max()>40: continue
        for x in range(a[0],b[0]+1):
            for z in range(a[1],b[1]+1): g[x,z].append(i)
    _C[k]=(T,g);return _C[k]
def top(x,z,y,up=1.2,dn=3.):
    """(x,z) で y のすぐ近くにある一番上の面の高さ（タイルの境のそばでは、となりのタイルの面も見る）"""
    best=None;kx=[int(x//1000)];kz=[int(z//1000)]
    for K,w in((kx,x),(kz,z)):
        r=w%1000
        if r<40: K.append(K[0]-1)
        elif r>960: K.append(K[0]+1)
    for ix in kx:
        for iz in kz:
            T,g=tile((2+ix,3+iz))
            for i in g.get((int(x//8),int(z//8)),()):
                a,b,e=T[i];d=(b[2]-e[2])*(a[0]-e[0])+(e[0]-b[0])*(a[2]-e[2])
                if abs(d)<1e-7: continue
                l1=((b[2]-e[2])*(x-e[0])+(e[0]-b[0])*(z-e[2]))/d;l2=((e[2]-a[2])*(x-e[0])+(a[0]-e[0])*(z-e[2]))/d
                if l1<-1e-3 or l2<-1e-3 or l1+l2>1.001: continue
                h=l1*a[1]+l2*b[1]+(1-l1-l2)*e[1]
                if y-dn<h<y+up and (best is None or h>best): best=h
    return best
if __name__=='__main__':
    R=[]
    for p in [E]+RO+RM+[LO]:
        V=(-6.2,-2.6,2.6,6.2) if p.kind=='exp' else (0,) if p.kind=='ramp' else (-2.2,2.2)
        for v in V:
            a0=0 if p.kind!='loc' else -2.5 if getattr(p,'join0',None) else -6;a1=0 if p.kind!='loc' else 2.5 if getattr(p,'join',None) else -2 if p.ic else 6;q=np.arange(a0,p.L+a1,.5);P=p.at(np.clip(q,0,p.L),v);ex=np.where(q<0,q,np.where(q>p.L,q-p.L,0));t=np.stack([np.interp(np.clip(q,0,p.L),p.d,p.t[:,k]) for k in(0,1)],-1);P=P+t*ex[:,None];y=p.h(np.clip(q,0,p.L));prev=None
            for i in range(len(q)):
                h=top(P[i,0],P[i,1],y[i])
                if h is None: R.append((p.name,'穴',round(float(q[i]),1),round(p.L),0,P[i].round(1).tolist()));prev=None;continue
                if prev is not None and abs(h-prev)>.13: R.append((p.name,'段差',round(float(q[i]),1),round(p.L),round(float(h-prev),2),P[i].round(1).tolist()))
                prev=h
    S=[]
    for r in R:
        if S and S[-1][0]==r[0] and S[-1][1]==r[1] and abs(S[-1][2]-r[2])<8: 
            if abs(r[4])>abs(S[-1][4]): S[-1]=r
            continue
        S.append(r)
    print(collections.Counter(r[1] for r in S))
    for r in S: print(*r)
