# 18_15：まわりのタイルが海（−30 m）なのに 1 枚だけ山のまま残っていたタイルを海底に直す
import sys,re,os;sys.path[:0]=['/home/claude/yk','/home/claude/models'];import shore,geo,numpy as np
O='/home/claude/out4/';shore.OUT=O;T,C=shore.load(shore.ref(17,15)[0]);C=C[:,0] if C.ndim==3 else C;k=T[:,:,1].max(1)<-29;col=np.median(C[k],axis=0)[:3]
g=np.linspace(-500,500,21);V=[];K=[];r=np.random.default_rng(1)
for i in range(20):
    for j in range(20):
        a,b,c,d=(g[i],-30,g[j]),(g[i],-30,g[j+1]),(g[i+1],-30,g[j+1]),(g[i+1],-30,g[j]);
        for t in((a,b,c),(a,c,d)): V.append(np.array(t,float));K.append(np.clip(col*r.uniform(.96,1.04),0,255))
n=np.cross(V[0][1]-V[0][0],V[0][2]-V[0][0]);q=np.cross(T[k][0][1]-T[k][0][0],T[k][0][2]-T[k][0][0])
if n[1]*q[1]<0: V=[v[[0,2,1]] for v in V]
b='meshes/sw_roads/arid_island_18_15_rsea';geo.write_mesh(np.array(V),np.array(K).astype(np.uint8),O+b+'.mesh');S=geo.Soup();S.P=V;S.C=[(0,0,0)]*len(V);geo.write_phys(S,O+b+'.phys')
s=open('/home/claude/rom/data/tiles/arid_island_18_15.xml').read().replace('meshes/sw_real/arid_island_18_15.mesh',b+'.mesh').replace('meshes/sw_real/arid_island_18_15.phys',b+'.phys');assert s.count('rsea')==2;open(O+'data/tiles/arid_island_18_15.xml','w').write(s);print('18_15 を海に',col)
