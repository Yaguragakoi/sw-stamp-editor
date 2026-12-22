import sys;sys.path[:0]=['/home/claude/yk','/home/claude/models','/home/claude/coast2']
import numpy as np,os,re,glob,shore,math
from dem import center
from map1 import ll
def big(px=10,out='/home/claude/out2/',f='/home/claude/shin/H10.npz',force=False):
    if os.path.exists(f) and not force: d=np.load(f);return d['H'],d['K']
    shore.OUT=out;NX,NZ=int(29000/px),int(17000/px);H=np.full((NZ,NX),np.nan,np.float32);K=np.zeros((NZ,NX,3),np.uint8)
    for X,Y in shore.tiles:
        ox,oz=center(X,Y)
        for q in shore.ref(X,Y):
            T,C=shore.load(q);T=T+[ox,0,oz]
            for t,c in zip(T,C[:,0]):
                x0,x1=t[:,0].min(),t[:,0].max();z0,z1=t[:,2].min(),t[:,2].max();i0,i1=int(max(0,np.ceil(x0/px-.5))),int(min(NX-1,np.floor(x1/px-.5)));j0,j1=int(max(0,np.ceil(z0/px-.5))),int(min(NZ-1,np.floor(z1/px-.5)))
                if i1<i0 or j1<j0: continue
                a,b,e=t;d=(b[2]-e[2])*(a[0]-e[0])+(e[0]-b[0])*(a[2]-e[2])
                if abs(d)<1e-6: continue
                x=(np.arange(i0,i1+1)+.5)*px;z=((np.arange(j0,j1+1)+.5)*px)[:,None];l1=((b[2]-e[2])*(x-e[0])+(e[0]-b[0])*(z-e[2]))/d;l2=((e[2]-a[2])*(x-e[0])+(a[0]-e[0])*(z-e[2]))/d;l3=1-l1-l2
                k=(l1>=-1e-5)&(l2>=-1e-5)&(l3>=-1e-5);y=l1*a[1]+l2*b[1]+l3*e[1];s=H[j0:j1+1,i0:i1+1];u=k&~(s>y);s[u]=y[u];K[j0:j1+1,i0:i1+1][u]=c
    np.savez(f,H=H,K=K);return H,K
def rails(out='/home/claude/out2/'):
    S=[];seen=set()
    for b in (out,'/home/claude/mod/'):
        for f in glob.glob(b+'data/tiles/*.xml'):
            n=os.path.basename(f)
            if n in seen: continue
            seen.add(n);m=re.search(r'_(\d+)_(\d+)\.xml',n)
            if not m: continue
            ox,oz=center(int(m[1]),int(m[2]));t=re.search(r'<train_tracks>([\s\S]*?)</train_tracks>',open(f).read())
            if not t: continue
            P={};L=[]
            for e in re.finditer(r'<track\b([^>]*?)(/>|>([\s\S]*?)</track>)',t[1]):
                i=re.search(r'\bid="([^"]*)"',e[1])[1];q=e[3] or '';g=lambda k:float((re.search(r'\b'+k+r'="([^"]*)"',q) or [0,0])[1]);P[i]=(ox+g('30'),g('31'),oz+g('32'));L+=[(i,x) for x in re.findall(r'<link\b[^>]*id="([^"]*)"',q)]
            S+=[(P[i],P[j]) for i,j in L if i in P and j in P and i<j]
    return np.array(S)
