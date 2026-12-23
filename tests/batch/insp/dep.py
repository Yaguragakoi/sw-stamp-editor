import sys;sys.path[:0]=['/home/claude/yk'];a=sys.argv;sys.argv=['x']
from quality import graph,chains;import numpy as np
A,G=graph(a[1]);O=np.array([23880.,5110.]);u=np.array([24180-23960,5390-5188.]);
P=A[:,[0,2]];m=(P[:,0]>23850)&(P[:,0]<24330)&(P[:,1]>5080)&(P[:,1]<5640)
# depot 直線の向き
e=[i for i in G if len(G[i])==1 and m[i]];print([A[i].round(2) for i in e])
d=np.array([.74310533,.66917446]);n=np.array([-d[1],d[0]]);O=np.array([23892.437,5126.834])
print('O',O,'d',d);import json
seen=set()
for i in np.where(m)[0]:
    if len(G.get(i,()))in(0,2): continue
    for j in G[i]:
        L=[i,j]
        while len(G[L[-1]])==2 and m[L[-1]]: L.append([k for k in G[L[-1]] if k!=L[-2]][0])
        k=tuple(sorted((L[0],L[-1])))+(len(L),)
        if k in seen: continue
        seen.add(k);Q=P[L]-O;print(len(L),' '.join(f'({x@d:.1f},{x@n:.2f},{A[t][1]:.2f})' for x,t in list(zip(Q,L))[::max(1,len(L)//24)]+[(Q[-1],L[-1])]))
