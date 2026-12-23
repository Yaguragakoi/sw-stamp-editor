# 陸続きにした所に残った、元の海岸の色（砂・茶色い崖）と、外した線路の跡の色を、まわりの野山の色に
import sys,os,re,json;O=sys.argv[1].rstrip('/')+'/';sys.path[:0]=['/home/claude/yk','/home/claude/models','/home/claude/shin'];sys.argv=['x']
import numpy as np,geo,shore;from scipy import ndimage as nd;from scipy.spatial import cKDTree;import base as shb
H=np.load('/home/claude/fix/H2.npy');sea=np.isnan(H)|(H<-.4);L,n=nd.label(sea);sz=np.bincount(L.ravel());big=sea&(sz[L]>120);ds=nd.distance_transform_edt(~big)*10
DT={tuple(map(int,k.split('_'))) for k in np.load('/home/claude/fix/D.npz').files};TS={(a+i,b+j) for a,b in DT for i in(-1,0,1) for j in(-1,0,1)}&set(map(tuple,shore.tiles));shore.OUT=O
S=shb.rails(O);R=np.concatenate([S[:,0]*(1-u)+S[:,1]*u for u in np.linspace(0,1,9)]);KR=cKDTree(R[:,[0,2]]);tot=[0,0,0];BK=cKDTree(np.load('/home/claude/fix/B.npy'))
def fam(C,v,t): v=np.array(v,float);k=C.sum(1)/v.sum();return (k>.85)&(k<1.18)&(np.abs(C-v*k[:,None]).max(1)<=t)
for X,Y in sorted(TS|{(25,8),(26,8)}):
    o=np.array([(X-2)*1000+500.,(Y-3)*1000+500.]);rng=np.random.default_rng(X*9+Y)
    for p in shore.ref(X,Y):
        T,K=shore.load(p);T=np.asarray(T,float);K=np.asarray(K);C=(K[:,0] if K.ndim==3 else K)[:,:3].astype(int).copy();m=T.mean(1);w=m[:,[0,2]]+o;j=np.clip((w[:,1]/10).astype(int),0,H.shape[0]-1);i=np.clip((w[:,0]/10).astype(int),0,H.shape[1]-1);d=ds[j,i];ch=np.zeros(len(T),bool)
        nz=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);nz=np.abs(nz[:,1])/(np.linalg.norm(nz,axis=1)+1e-9);jt=rng.uniform(.96,1.04,len(T))[:,None]
        if (X,Y) in TS:
            nb=BK.query(w)[0]<700
            a=nb&fam(C,(196,180,140),9)&(m[:,1]>.3)&(d>45);C[a]=(np.array((143,152,104))*jt)[a];tot[0]+=a.sum()
            b=nb&fam(C,(126,106,82),7)&(d>70)&(m[:,1]>2);hi=np.where((nz<.62)[:,None],(113,105,93),np.where((m[:,1]>22)[:,None],(62,86,50),(97,121,66)));C[b]=(hi*jt)[b];tot[1]+=b.sum();ch=a|b
        if (X,Y) in((25,8),(26,8)):
            a=(np.abs(C-[104,102,98]).max(1)<=4)&(nz>.8)&(KR.query(w)[0]>3.3)&(m[:,1]<8);g=((C[:,1]>C[:,0]+5)&(C[:,1]>C[:,2]+20))
            if a.any() and g.any(): C[a]=C[g][cKDTree(w[g]).query(w[a])[1]];tot[2]+=a.sum();ch|=a
        if ch.any(): os.makedirs(os.path.dirname(O+p),exist_ok=True);geo.write_mesh(T,np.clip(C,0,255).astype(np.uint8),O+p)
print('色を直した 砂・崖・線路跡',tot)
