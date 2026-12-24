# 踏切：レールの頭（＝track の y）と、その上の路面の高さの差。＋はレールが埋もれる、−0.12 より下は段差。 xing.py <out（控えの名前）>
import sys;sys.path[:0]=['/home/claude/insp','/home/claude/yk','/home/claude/models'];O=sys.argv[1];sys.argv=['x']
import numpy as np,re,os;from ray import meshes,tracks;from dem import center;import lib as L
from scipy.spatial import cKDTree
V=[]
for k in L.tiles(O):
    f=O+f'/data/tiles/arid_island_{k[0]}_{k[1]}.xml'
    if not os.path.exists(f): continue
    s=open(f).read()
    if '<track ' not in s: continue
    o=np.array([center(*k)[0],0,center(*k)[1]]);S=[]
    for a,b in tracks(s):
        d=b-a;l=np.hypot(d[0],d[2])
        for u in np.arange(.25,l,.5): S.append((*(a+d*u/l+o),-d[2]/l,d[0]/l))
    if not S: continue
    S=np.array(S);T=[];P=[];b=((k[0]-2)*1000-60,(k[1]-3)*1000-60,(k[0]-1)*1000+60,(k[1]-2)*1000+60)
    for kk in[(k[0]+i,k[1]+j) for i in(-1,0,1) for j in(-1,0,1)]:
        try: t,c,K=L.load(O,kk)
        except Exception: continue
        if not len(t): continue
        c=c.astype(int);g=np.ptp(c,axis=1)<14;dark=(c.max(1)<125)&(c.min(1)>45)&g;m=dark&~np.isin(K,[L.KN.index('rails'),L.KN.index('shin'),L.KN.index('real')]);n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);m&=np.abs(n[:,1])>.8*np.linalg.norm(n,axis=1)
        x=t.mean(1);m&=(x[:,0]>b[0])&(x[:,0]<b[2])&(x[:,2]>b[1])&(x[:,2]<b[3]);T.append(t[m])
    T=np.concatenate(T)
    if not len(T): continue
    G=L.Grid(T,b)
    for v in(-.72,0,.72):
        q=S[:,[0,2]]+S[:,3:5]*v;h=G.tops(q,S[:,1]+.9)-S[:,1]
        for i in np.where(h>-.75)[0]: V.append((h[i],v,*S[i,:3],*k))
V=np.array(V);print('路面のある点',len(V),'差の分布',np.percentile(V[:,0],[1,5,25,50,75,95,99]).round(3))
C=cKDTree(V[:,[2,4]]).query_pairs(6.,output_type='ndarray');import scipy.sparse as sp,scipy.sparse.csgraph as cg
n,l=cg.connected_components(sp.coo_matrix((np.ones(len(C)),(C[:,0],C[:,1])),shape=(len(V),)*2),directed=False);R=[]
for i in range(n):
    m=l==i;h=V[m,0];R.append((round(float(np.percentile(h,97)),2),round(float(np.percentile(h,3)),2),int(m.sum()),round(float((h>.02).mean()),2),round(float((h<-.12).mean()),2),*V[m][:,2:5].mean(0).round(0).astype(int).tolist()))
print('踏切',n,'（上97%, 下3%, 点, 埋もれる割合, 低い割合, x,y,z）');bad=[r for r in R if r[3]>.02 or r[4]>.08];bad.sort(key=lambda r:-(r[3]+r[4])*r[2]);print('おかしい',len(bad));[print(r) for r in bad[:60]]
np.save('/tmp/xing.npy',V)
