# 踏切の当たり：線路の中心 ±1.25 m の中で、レールの頭に対する路面の当たりの高さ。 xphys.py <out>
import sys,re,os,struct;sys.path[:0]=['/home/claude/insp','/home/claude/yk','/home/claude/models'];O=sys.argv[1].rstrip('/')+'/';sys.argv=['x']
import numpy as np;from ray import tracks;from dem import center;from scipy.spatial import cKDTree
X=np.load('/tmp/xing.npy');X=X[X[:,0]>-.12];C=X[:,[2,4]];cen=[]
for q in C:
    if not cen or min(np.hypot(*(q-c)) for c in cen)>14: cen.append(q)
R=[]
for c in cen:
    k=(2+int(c[0]//1000),3+int(c[1]//1000));P=[];S=[]
    for t in{(2+int((c[0]+a)//1000),3+int((c[1]+b)//1000)) for a in(-12,12) for b in(-12,12)}:
        f=O+f'data/tiles/arid_island_{t[0]}_{t[1]}.xml'
        if not os.path.exists(f): continue
        s=open(f).read();o=np.array([center(*t)[0],0,center(*t)[1]])
        for a,b in tracks(s):
            if np.hypot(*((a+b)/2+o-[c[0],0,c[1]])[[0,2]])<25: P.append((a+o)+(b-a)*np.linspace(0,1,30)[:,None])
        for p in set(re.findall(r'file_name="(meshes/sw_hw/[^"]*\.phys)"',s)):
            b=open(O+p,'rb').read();q=8
            for _ in range(struct.unpack_from('<H',b,6)[0]): m=struct.unpack_from('<H',b,q)[0];q+=2;S.append(np.frombuffer(b,'<f4',m*3,q).reshape(-1,3,3)+o);q+=m*12+2
    P=np.concatenate(P);T=np.concatenate(S).astype(float);T=T[np.hypot(*(T.mean(1)[:,[0,2]]-c).T)<16];u=np.array([(i,j) for i in range(7) for j in range(7-i)])/6;q=np.einsum('kb,tbc->tkc',np.c_[1-u.sum(1),u],T).reshape(-1,3);d,i=cKDTree(P[:,[0,2]]).query(q[:,[0,2]]);h=q[:,1]-P[i,1];m=(d<1.25)&(h>-.45)&(h<1.);R.append((round(float(h[m].max()),2) if m.any() else None,int(m.sum()),c.round(0).tolist()))
R.sort(key=lambda r:-(r[0] or -9));print(len(R));[print(r) for r in R]
