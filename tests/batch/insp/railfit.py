# 動かした節で、レールの見た目が線路のデータと合っているか。 railfit.py <前> <後>
import sys,re;sys.path[:0]=['/home/claude/insp','/home/claude/yk','/home/claude/models'];import graph,numpy as np,dem,collections
from dem import center
A,B=[x.rstrip('/') for x in sys.argv[1:3]];O=graph.load(A);N=graph.load(B);dem.M=B+'/';by=collections.defaultdict(list);D=[]
for k in N:
    if np.hypot(*(N[k][0]-O[k][0])[[0,2]])>.1 and len(N[k][1])==2: by[k[0]].append(k)
for t,ks in by.items():
    V=[]
    for p in set(re.findall(r'file_name="(meshes/sw_rails/[^"]*tracks_rl_\d+\.mesh)"',open(f'{B}/data/tiles/arid_island_{t[0]}_{t[1]}.xml').read())):
        T,C=dem.load(p);C=np.asarray(C).astype(int);C=(C[:,0] if C.ndim==3 else C)[:,:3];V.append(np.asarray(T,float)[C.min(1)>150].reshape(-1,3))
    V=np.concatenate(V)+[center(*t)[0],0,center(*t)[1]]
    for k in ks:
        p=N[k][0];a,b=[N[x][0] for x in N[k][1]];u=(b-a)[[0,2]];u/=np.hypot(*u);w=V[np.hypot(*(V-p)[:,[0,2]].T)<2.2]-p;al=w[:,0]*u[0]+w[:,2]*u[1];la=(-w[:,0]*u[1]+w[:,2]*u[0])[np.abs(al)<.25];D.append((max(np.abs(np.abs(la[la>0])-.93).min() if (la>0).any() else 9,np.abs(np.abs(la[la<0])-.93).min() if (la<0).any() else 9),k,p.round(0).tolist()))
d=np.array([x[0] for x in D]);print('節',len(d),'ずれ',np.percentile(d,[50,80,90,95,100]).round(2),'0.15 超',(d>.15).sum(),[(round(float(x[0]),2),x[1],x[2]) for x in sorted(D,key=lambda x:-x[0])[:8]])
