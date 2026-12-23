# 川の上の橋げたの下の高さ（船が通れるか）。 python3 boat.py <out>
import sys,re,os,collections;sys.path[:0]=['/home/claude/yk','/home/claude/models'];O=sys.argv[1]
import numpy as np;from ray import meshes;from dem import center
from scipy.spatial import cKDTree
r=np.load('/home/claude/shin/rivers.npz');k=r['B']<-1.5;A=r['A'][k];W=r['W'][k];tr=collections.defaultdict(list)
for i,p in enumerate(A): tr[(2+int(p[0]//1000),3+int(p[1]//1000))].append(i)
R=[]
for t,I in tr.items():
    f=f'{O}/data/tiles/arid_island_{t[0]}_{t[1]}.xml'
    if not os.path.exists(f): continue
    c=center(*t);T=[np.asarray(q)+[c[0],0,c[1]] for p,q,_ in meshes(O,open(f).read(),r'[^"]*') if not re.search('forest|sw_real',p)]
    if not T: continue
    T=np.concatenate(T);n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);up=np.abs(n[:,1])/(np.linalg.norm(n,axis=1)+1e-9);T=T[(up>.5)&(T[:,:,1].min(1)>.15)]
    if not len(T): continue
    lo=T[:,:,[0,2]].min(1);hi=T[:,:,[0,2]].max(1)
    for i in I:
        p=A[i];m=((lo<=p)&(hi>=p)).all(1)
        if not m.any(): continue
        q=T[m];a,b,e=q[:,0],q[:,1],q[:,2];d=(b[:,2]-e[:,2])*(a[:,0]-e[:,0])+(e[:,0]-b[:,0])*(a[:,2]-e[:,2]);l1=((b[:,2]-e[:,2])*(p[0]-e[:,0])+(e[:,0]-b[:,0])*(p[1]-e[:,2]))/d;l2=((e[:,2]-a[:,2])*(p[0]-e[:,0])+(a[:,0]-e[:,0])*(p[1]-e[:,2]))/d;ok=(l1>=0)&(l2>=0)&(l1+l2<=1);h=(l1*a[:,1]+l2*b[:,1]+(1-l1-l2)*e[:,1])[ok]
        if len(h): R.append((i,h.min(),*p))
R.sort();G=[]
for i,h,x,z in R:
    if G and i-G[-1][-1]<8: G[-1][0]=min(G[-1][0],h);G[-1][-1]=i
    else: G.append([h,x,z,i])
print('橋',len(G));print([(round(float(h),1),round(x),round(z)) for h,x,z,i in sorted(G)])
