# 線路の床だけが宙に浮いて、その下に地面も橋げたも無い所をさがす。 under2.py <out（控えの名前）> → /tmp/under2.json
import sys,json,pickle;sys.path[:0]=['/home/claude/insp','/home/claude/yk','/home/claude/models','/home/claude/fix'];O=sys.argv[1]
import numpy as np,lib as L;from collections import defaultdict
sys.argv=['x'];from quality import graph
A,G=graph('/home/claude/out4_r1');A=np.array(A);SM=defaultdict(list)
for i in G:
    for j in G[i]:
        if i<j:
            d=A[j]-A[i];l=np.hypot(d[0],d[2])
            if l<.2: continue
            t=d[[0,2]]/l
            for u in np.arange(1.,l,2.): p=A[i]+d*u/l;SM[2+int(p[0]//1000),3+int(p[2]//1000)].append((*p,*t))
R=[]
for k,S in sorted(SM.items()):
    T,C,K=L.load(O,k)
    if not len(T): continue
    S=np.array(S);o=((k[0]-2)*1000,(k[1]-3)*1000);b=(o[0]-50,o[1]-50,o[0]+1050,o[1]+1050);g=K<=1
    if not g.any(): continue
    Gt=L.Grid(T[g],b);Ga=L.Grid(T,b);p=S[:,[0,2]];y=S[:,1];n=np.c_[-S[:,4],S[:,3]]
    top=Gt.tops(p,y+.4);bed=top>y-1.6;low=Gt.tops(p,y-1.6);nog=low<-1e8   # 床の下に地面なし
    sd=[]
    for s in(1,-1):
        off=np.arange(0,16,.5);H=np.stack([Gt.tops(p+n*s*q) for q in off],1);H=np.where(H<-1e8,-30,H);J=H[:,:-1]-H[:,1:];J=np.where(H[:,:-1]>y[:,None]+1.2,0,J);w=J.argmax(1);sd.append((J.max(1),off[w],H[np.arange(len(p)),np.minimum(w+1,len(off)-1)]))
    ok=bed&nog&(sd[0][0]>1.8)&(sd[1][0]>1.8)&(sd[0][2]<y-2.2)&(sd[1][2]<y-2.2)
    und=Ga.tops(p,y-1.);gird=(und>y-4.5)   # げたの底など
    for i in np.where(ok)[0]: R.append((*S[i].round(2).tolist(),round(float(sd[0][1][i]),1),round(float(sd[1][1][i]),1),round(float(sd[0][2][i]),1),round(float(sd[1][2][i]),1),bool(gird[i])))
json.dump(R,open('/tmp/under2.json','w'));P=np.array([r[:3] for r in R]);print('点',len(R),'げた無し',sum(not r[-1] for r in R))
from scipy.spatial import cKDTree;import scipy.sparse as sp;from scipy.sparse.csgraph import connected_components as cc
if len(P):
    t=cKDTree(P[:,[0,2]]);pr=t.query_pairs(9.,output_type='ndarray');m,lab=cc(sp.csr_matrix((np.ones(len(pr)),(pr[:,0],pr[:,1])),shape=(len(P),)*2),False);Q=[]
    for i in range(m): z=lab==i;q=[R[a] for a in np.where(z)[0]];Q.append((int(z.sum()),P[z].mean(0).round().tolist(),'落差',round(float(np.median(P[z][:,1])-np.median([a[7] for a in q])),1),'げた無し',sum(not a[-1] for a in q)))
    Q.sort(key=lambda q:-q[0]);print(m);[print(q) for q in Q[:60]]
