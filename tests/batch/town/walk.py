# 街の通りを車で走れるか：通りの真ん中 ±1.4 m に線を飛ばして当たる物を探す。段差（25 cm 超）も数える
import sys,os,re,collections,pickle;sys.path[:0]=['/home/claude/yk','/home/claude/shin'];import numpy as np
from ray import meshes,hits;from dem import center
O=sys.argv[1].rstrip('/');ST=pickle.load(open('/home/claude/town/st.pkl','rb'));SG=collections.defaultdict(list)
for n,P in ST:
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]
    if d[-1]<4: continue
    q=np.arange(0,d[-1],2.);A=np.c_[np.interp(q,d,P[:,0]),np.interp(q,d,P[:,1])]
    for a,b in zip(A[:-1],A[1:]): m=(a+b)/2;SG[2+int(m[0]//1000),3+int(m[1]//1000)].append((a,b,n))
bad=collections.Counter();stp=0;tot=0;ex=[]
for (X,Y),S in sorted(SG.items()):
    o=np.array(center(X,Y));s=open(f'{O}/data/tiles/arid_island_{X}_{Y}.xml').read();M=meshes(O,s,r'sw_\w+');T=np.concatenate([np.asarray(m[1],float) for m in M]);src=np.concatenate([[k]*len(m[1]) for k,m in enumerate(M)]);C=np.concatenate([(np.asarray(m[2])[:,0] if np.asarray(m[2]).ndim==3 else np.asarray(m[2]))[:,:3] for m in M]).astype(int)
    R=(np.abs(C-[78,80,84]).max(1)<=2)&(np.ptp(T[:,:,1],1)<1.2)&np.array(['sw_town' in M[k][0] for k in src]);t=T[R];lo=t[:,:,[0,2]].min(1);hi=t[:,:,[0,2]].max(1)
    def y(p):
        k=np.where((lo<=p).all(1)&(hi>=p).all(1))[0];r=[]
        for i in k:
            a,b,c=t[i];D=(b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
            if abs(D)<1e-9: continue
            u=((b[2]-c[2])*(p[0]-c[0])+(c[0]-b[0])*(p[1]-c[2]))/D;v=((c[2]-a[2])*(p[0]-c[0])+(a[0]-c[0])*(p[1]-c[2]))/D
            if u>=-1e-6 and v>=-1e-6 and u+v<=1+1e-6: r.append(u*a[1]+v*b[1]+(1-u-v)*c[1])
        return max(r) if r else None
    L=[];last=None
    for a,b,n in S:
        ya,yb=y(a-o),y(b-o)
        if ya is None or yb is None: continue
        tot+=1
        if abs(ya-yb)>.5: stp+=1
        L.append((np.r_[a-o,ya][[0,2,1]],np.r_[b-o,yb][[0,2,1]]))
    if not L: continue
    for i,p,v,h in hits(L,T,R=((-1.4,.4),(1.4,.4),(0,1.2),(0,2.6))): nm=M[src[i]][0].split('/')[1];bad[nm,tuple(C[i].tolist())]+=1;ex.append((X,Y,nm,(p+[o[0],0,o[1]]).round(1).tolist(),h))
print('通り',tot*2,'m 急な段差',stp,'当たる物',sum(bad.values()));[print(k,v) for k,v in bad.most_common(20)];np.random.default_rng(1).shuffle(ex);[print(e) for e in ex[:12]]
