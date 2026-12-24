# 車両の通り道をあける（仕上げの out5 を直接直す。何度かけてもよい）：ホームの縁は線路の中心から 1.72 m まで押し出し、線路に立つ駅舎の柱と、線路をよこぎるさやの壁は取り除く
import sys,re,os,glob,struct;sys.path[:0]=['/home/claude/yk','/home/claude/models'];OUT=sys.argv[1].rstrip('/')+'/';sys.argv=['x']
import numpy as np,geo,dem;from ray import tracks;from dem import center;from scipy.spatial import cKDTree
F={}
for b in('/home/claude/rom/','/home/claude/mod/',OUT):
    for f in glob.glob(b+'data/tiles/arid_island_*.xml'):
        m=re.search(r'island_(\d+)_(\d+)\.xml',f)
        if m: F[int(m[1]),int(m[2])]=f
Q=[];D=[]
for k,f in F.items():
    s=open(f,errors='replace').read()
    if '<track ' not in s: continue
    c=center(*k);o=np.array([c[0],0,c[1]])
    for a,b in tracks(s):
        a=a+o;b=b+o;l=np.hypot(*(b-a)[[0,2]])
        if l<.1: continue
        n=max(1,int(np.ceil(l/.5)))
        for i in range(n+1): Q.append(a+(b-a)*i/n);D.append((b-a)[[0,2]]/l)
Q=np.array(Q);D=np.array(D);KD=cKDTree(Q[:,[0,2]]);R=1.72
def near(v):
    """線路までの横の距離と、押し出す先（高さが合う線路だけ）"""
    d,i=KD.query(v[:,[0,2]],k=12,distance_upper_bound=4);w=v.copy();best=np.full(len(v),9.)
    for r in range(12):
        ok=np.isfinite(d[:,r]);j=np.where(ok,i[:,r],0);q=Q[j];h=v[:,1]-q[:,1];ok&=(h>-1.2)&(h<4.6);t=D[j];n=np.c_[-t[:,1],t[:,0]];off=((v-q)[:,[0,2]]*n).sum(1);al=np.abs(((v-q)[:,[0,2]]*t).sum(1));ok&=al<.6
        a=np.abs(off);best=np.where(ok&(a<best),a,best)
    return best
def push(v,shin=False):
    w=v.copy()   # 新幹線の駅は車両が大きい（2 階建て）ので、ホームは 2.02 m、屋根など高い所は 2.3 m まで
    for it in range(4):
        d,i=KD.query(w[:,[0,2]],k=1);q=Q[i];t=D[i];n=np.c_[-t[:,1],t[:,0]];h=w[:,1]-q[:,1];off=((w-q)[:,[0,2]]*n).sum(1);a=np.abs(off);al=np.abs(((w-q)[:,[0,2]]*t).sum(1))
        RR=np.where(h>3.4,2.3,2.02) if shin else np.full(len(h),R);k=(a>.75)&(a<RR)&(h>-1.2)&(h<(8. if shin else 4.6))&(al<.5)
        if not k.any(): break
        w[k,0]+=(n[:,0]*np.sign(off)*(RR+.005-a))[k];w[k,2]+=(n[:,1]*np.sign(off)*(RR+.005-a))[k]
    return w
def rphys(p):
    b=open(p,'rb').read();n=struct.unpack('<H',b[6:8])[0];q=8;L=[]
    for _ in range(n):
        m=struct.unpack('<H',b[q:q+2])[0];q+=2;L.append(np.frombuffer(b,'<f4',m*3,q).reshape(-1,3).copy());q+=m*12+2
    return L
def wphys(L,p):
    b=bytearray(b'phys')+struct.pack('<HH',2,len(L))
    for c in L: b+=struct.pack('<H',len(c));b+=c.astype('<f4').tobytes();b+=struct.pack('<H',0)
    open(p,'wb').write(bytes(b))
def comps(T):
    v=np.round(T.reshape(-1,3),2);_,ix=np.unique(v,axis=0,return_inverse=True);ix=ix.reshape(-1,3);from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components as cc
    n=ix.max()+1;_,l=cc(coo_matrix((np.ones(len(ix)*2),(np.r_[ix[:,0],ix[:,1]],np.r_[ix[:,1],ix[:,2]])),shape=(n,n)),directed=False);return l[ix[:,0]]
nP=nV=0
for k,f in sorted(F.items()):
    if not f.startswith(OUT) and '/mod/' not in f: continue
    s=open(f).read();c=center(*k);o=np.array([c[0],0,c[1]]);rm=[]
    for p,e in re.findall(r'<mesh [^>]*file_name="(meshes/sw_(?:rails|shin|hw)/arid_island_\d+_\d+_(?:swp\d+|s1|st|sn|v1|h1)_\d+\.mesh)"[^>]*>\s*<transform([^>]*)/>',s):
        assert '"' not in e;src=OUT if os.path.exists(OUT+p) else '/home/claude/mod/'
        if not os.path.exists(src+p): continue
        dem.M=src;T,C=dem.load(p);T=np.asarray(T,float);C=np.asarray(C);C=(C[:,0] if C.ndim==3 else C)[:,:3];v=T.reshape(-1,3)+o;keep=np.ones(len(T),bool)
        if '_v1_' in p or '_h1_' in p:
            if True:   # 壁の上の点を細かく見て、線路の中心に近いものだけ消す
                rr=np.linalg.norm(T-T.mean(1)[:,None],axis=2).max(1);cd_,ci_=KD.query(T.mean(1)[:,[0,2]]+o[[0,2]]);nn_=np.where(cd_<rr+2.4)[0];NB=np.zeros(len(T),bool)
                for s0_ in range(0,len(nn_),6000):
                    ix_=nn_[s0_:s0_+6000];U_=T[ix_];g=[(a,b) for a in np.linspace(0,1,15) for b in np.linspace(0,1,15) if a+b<=1.001];pt=np.concatenate([U_[:,0]*(1-a-b)+U_[:,1]*a+U_[:,2]*b for a,b in g])+o
                    d,i=KD.query(pt[:,[0,2]],k=1);h=pt[:,1]-Q[i][:,1];NB[ix_]=((d<(1.65 if '_v1_' in p else 2.1))&(h>(.5 if '_v1_' in p else .28))&(h<3.9)).reshape(len(g),-1).any(0)
                bad=NB;keep&=~bad
                if bad.any():
                    for t in T[bad]: rm.append((t.min(0)-.05,t.max(0)+.05,t))
                    print(k,p[-14:],'消した壁',int(bad.sum()))
        else:
            q=(np.abs(C.astype(int)-[70,76,86]).max(1)<2)&('_swp' in p)
            if q.any():
                L=comps(T);dd=near(v).reshape(-1,3).min(1)
                for l in np.unique(L[q]):
                    z=L==l;e_=np.ptp(T[z].reshape(-1,3),axis=0)
                    if e_[0]<1.6 and e_[2]<1.6 and e_[1]>3 and dd[z].min()<1.75: keep&=~z;V=T[z].reshape(-1,3);rm.append((V.min(0)-.03,V.max(0)+.03,None));nP+=1;print(k,p[-14:],'消した柱',(V.mean(0)+o).round(1),dd[z].min().round(2))
            w=push(v,'_swp' not in p);nV+=int((np.abs(w-v).max(1)>1e-4).sum());v=w
        T2=(v-o).reshape(-1,3,3)
        if not keep.all() or np.abs(T2-T).max()>1e-4: os.makedirs(os.path.dirname(OUT+p),exist_ok=True);geo.write_mesh(T2[keep],C[keep].astype(np.uint8),OUT+p)
    for p,e in re.findall(r'<physics_mesh [^>]*file_name="(meshes/sw_(?:rails|shin|hw)/arid_island_\d+_\d+_(?:swp\d+|s1|st|sn|v1|h1)\w*\.phys)"[^>]*>\s*<transform([^>]*)/>',s):
        src=OUT if os.path.exists(OUT+p) else '/home/claude/mod/'
        if not os.path.exists(src+p): continue
        L=rphys(src+p);N=[];ch=False
        for a in L:
            t=a.reshape(-1,3,3).astype(float);kp=np.ones(len(t),bool)
            for lo,hi,tt in rm:
                z=((t>=lo)&(t<=hi)).all((1,2))
                if tt is not None: n=np.cross(tt[1]-tt[0],tt[2]-tt[0]);n/=np.linalg.norm(n);z&=(np.abs((t-tt[0])@n)<.05).all(1)
                kp&=~z
            v=t.reshape(-1,3)+o
            if '_v1' not in p and '_h1' not in p: v=push(v,'_swp' not in p)
            t2=(v-o).reshape(-1,3,3);ch|=(not kp.all()) or np.abs(t2-t).max()>1e-4;t2=t2[kp]
            if len(t2): N.append(t2.reshape(-1,3))
        if ch: os.makedirs(os.path.dirname(OUT+p),exist_ok=True);wphys(N,OUT+p)
print('柱',nP,'押し出した点',nV)
