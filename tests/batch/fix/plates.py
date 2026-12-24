# 地形のメッシュに混じった、線路のそばに浮く灰色の板（路盤のかけら）を部品ごと消す（見た目と当たり）。 plates.py <out> [--dry]
import sys,re,os,glob,struct;sys.path[:0]=['/home/claude/yk','/home/claude/models'];O=sys.argv[1].rstrip('/')+'/';DRY='--dry' in sys.argv;sys.argv=['x']
import dem,geo,numpy as np
from dem import center
from scipy.spatial import cKDTree;from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components as cc
exec(open('/home/claude/port/ngycut.py').read().split("X0,X1")[0].split("sys.argv=['x']\n",1)[1])
Q=np.load('/tmp/env.npz')['Q'];K=cKDTree(Q[:,[0,2]])
for f in sorted(glob.glob(O+'data/tiles/arid_island_*.xml')):
    k=re.search(r'island_(\d+)_(\d+)\.xml',f)
    if not k: continue
    k=tuple(map(int,k.groups()));c=center(*k);o=np.array([c[0],0,c[1]])
    if not (np.abs(Q[:,[0,2]]-c)<520).all(1).any(): continue
    ps=sorted(set(re.findall(r'file_name="(meshes/sw_roads/[^"]*)"',open(f).read())));G=[]
    for p in ps:
        if not p.endswith('.mesh') or not os.path.exists(O+p): continue
        dem.M=O;T,C=dem.load(p);T=np.asarray(T,float)+o;C=np.asarray(C);C=(C[:,0] if C.ndim==3 else C)[:,:3];c_=C.astype(int);g=np.where((np.ptp(c_,1)<14)&(c_.max(1)<125)&(c_.min(1)>70)&(K.query(T.mean(1)[:,[0,2]])[0]<20))[0]
        if not len(g): continue
        v,ix=np.unique(T[g].reshape(-1,3).round(2),axis=0,return_inverse=True);ix=ix.reshape(-1,3);n,l=cc(coo_matrix((np.ones(2*len(ix)),(np.r_[ix[:,0],ix[:,1]],np.r_[ix[:,1],ix[:,2]])),shape=(len(v),)*2),directed=False);lt=l[ix[:,0]];d,j=K.query(v[:,[0,2]]);h=v[:,1]-Q[j,1];lo=np.full(n,99.);np.minimum.at(lo,l,h);hi=np.full(n,-99.);np.maximum.at(hi,l,h);dm=np.full(n,99.);np.minimum.at(dm,l,d)
        b=(lo>.05)&(hi<1.6)&(dm<9);r=g[b[lt]]
        if len(r): print(k,p[-12:],'板',int(b.sum()),'三角形',len(r),'高さ',lo[b].min().round(2),hi[b].max().round(2),'場所',T[r].mean((0,1)).round(0)[[0,2]]);G.append(T[r])
        if len(r) and not DRY: m=np.ones(len(T),bool);m[r]=False;os.unlink(O+p);geo.write_mesh(T[m]-o,C[m].astype(np.uint8),O+p)
    if not G or DRY: continue
    G=np.concatenate(G)
    for p in ps:
        if not p.endswith('.phys') or not os.path.exists(O+p): continue
        L=rphys(O+p);KG=cKDTree(G.mean(1));rr=np.linalg.norm(G-G.mean(1)[:,None],axis=2).max();a=G[:,0];e1=G[:,1]-a;e2=G[:,2]-a;nn=np.cross(e1,e2);dn=(nn*nn).sum(1);N=[];x=0
        for t in L:
            t=t.astype(float);m=t.mean(1)+o;keep=np.ones(len(t),bool);d,_=KG.query(m)
            for i in np.where(d<rr+.1)[0]:
                w=m[i]-a;u=(np.cross(w,e2)*nn).sum(1)/dn;v=(np.cross(e1,w)*nn).sum(1)/dn;z=np.abs((w*nn).sum(1))/np.sqrt(dn)
                if ((u>-.02)&(v>-.02)&(u+v<1.02)&(z<.06)).any(): keep[i]=False
            x+=int((~keep).sum())
            if keep.any(): N.append(t[keep])
        if x: os.unlink(O+p);wphys(N,O+p)
        print('  当たり',p[-12:],x)
