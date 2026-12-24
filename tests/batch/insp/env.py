# カーブで車体が張り出す分を入れた、線路の左右に要る幅。 env.need(OUT) → Q(点),D(向き),W(左右の要る幅), shin(新幹線の線路か)
import sys,re,os,glob;sys.path[:0]=['/home/claude/yk','/home/claude/models']
import numpy as np;from ray import tracks;from dem import center;from scipy.spatial import cKDTree
def segs(OUT):
    F={};S=[]
    for b in('/home/claude/rom/','/home/claude/mod/',OUT.rstrip('/')+'/'):
        for f in glob.glob(b+'data/tiles/arid_island_*.xml'):
            m=re.search(r'island_(\d+)_(\d+)\.xml',f)
            if m: F[int(m[1]),int(m[2])]=f
    for k,f in F.items():
        s=open(f,errors='replace').read()
        if '<track ' not in s: continue
        o=np.array([center(*k)[0],0,center(*k)[1]])
        for a,b in tracks(s):
            if np.hypot(*(b-a)[[0,2]])>.1: S.append((a+o,b+o))
    return np.array(S)
def need(OUT,Lb=22.,Lw=15.,hw=1.5,step=.5):
    S=segs(OUT);E=np.concatenate([S[:,0],S[:,1]]);n=len(S);KT=cKDTree(E);pr=KT.query_pairs(.25,output_type='ndarray')
    import scipy.sparse as sp,scipy.sparse.csgraph as cg
    _,nd=cg.connected_components(sp.coo_matrix((np.ones(len(pr)),(pr[:,0],pr[:,1])),shape=(2*n,2*n)),directed=False);A=[{} for _ in range(nd.max()+1)];P=np.zeros((nd.max()+1,3));P[nd]=E
    for i in range(n):
        a,b=nd[i],nd[n+i]
        if a!=b: A[a][b]=1;A[b][a]=1
    # 有向の辺を 1 つずつ出発点にして、前へ道をたどる（分岐は両方）
    Q=[];D=[];
    for i in range(n):
        a,b=S[i];l=np.hypot(*(b-a)[[0,2]]);m=max(1,int(np.ceil(l/step)))
        for t in range(m+1): Q.append(a+(b-a)*t/m);D.append((b-a)[[0,2]]/l)
    Q=np.array(Q);D=np.array(D);KD=cKDTree(Q[:,[0,2]]);W=np.full((len(Q),2),hw);B=[];xs=np.arange(-(Lb-Lw)/2,Lw+(Lb-Lw)/2+.01,1.)
    def walk(path,l):
        p=path[-1];q=path[-2];u=(P[p]-P[q])[[0,2]];u/=np.hypot(*u)
        if l>Lw+8: yield path;return
        f=0
        for r in A[p]:
            v=(P[r]-P[p])[[0,2]];h=np.hypot(*v)
            if r!=q and h>1e-6 and u@v/h>.9:
                f=1;yield from walk(path+[r],l+h)
        if not f: yield path
    for a in range(len(A)):
        for b in A[a]:
            for path in walk([a,b],0.):
                p=P[path][:,[0,2]];s=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]
                l0=s[1]
                for t in np.arange(0,l0,1.):
                    if t+Lw>s[-1]: break
                    r=np.array([np.interp(t,s,p[:,j]) for j in(0,1)]);z=t+Lw;c=r
                    f=np.array([np.interp(z,s,p[:,j]) for j in(0,1)]);d=np.hypot(*(f-r));z=min(s[-1],z+Lw-d);f=np.array([np.interp(z,s,p[:,j]) for j in(0,1)]);B.append((*r,*f,a))
    B=np.array(B);u=B[:,2:4]-B[:,:2];u/=np.hypot(*u.T)[:,None];nn=np.c_[-u[:,1],u[:,0]];y=P[B[:,4].astype(int),1]
    for x in xs:
        for sg in(-1,1):
            c=B[:,:2]+u*x;pt=c+nn*sg*hw;d,i=KD.query(pt,k=12)
            for r in range(12):
                j=i[:,r];ok=(np.abs(Q[j,1]-y)<1.6)&(np.abs((D[j]*u).sum(1))>.93)&(d[:,r]<hw+1.4);al=np.abs(((pt-Q[j][:,[0,2]])*D[j]).sum(1));ok&=al<.4
                # 同じ線路の点だけ（車体の中心線の近く）
                ok&=np.hypot(*(c-Q[j][:,[0,2]]).T)<1.1;off=((pt-Q[j][:,[0,2]])*np.c_[-D[j][:,1],D[j][:,0]]).sum(1);sd=(off>0).astype(int);np.maximum.at(W,(j[ok],sd[ok]),np.abs(off[ok]))
    return Q,D,W
if __name__=='__main__':
    import time;t=time.time();Q,D,W=need(sys.argv[1]);np.savez('/tmp/env.npz',Q=Q,D=D,W=W);print(len(Q),round(time.time()-t),'秒 要る幅',np.percentile(W,[50,90,99,99.9,100]).round(2));m=np.hypot(Q[:,0]-19617,Q[:,2]-2690)<60;print('網代',W[m].max(0).round(2))
