# 踏切の路面を、上下線それぞれのレールの高さに沿わせる（見た目と当たり）。小田原の線路の上に残っていた地面も下げる。 xfix.py <out>
import sys,os,re,struct;sys.path[:0]=['/home/claude/insp','/home/claude/yk','/home/claude/models'];O=sys.argv[1].rstrip('/')+'/';sys.argv=['x']
import numpy as np,geo,dem;from ray import tracks;from dem import center;from scipy.spatial import cKDTree;import scipy.sparse as sp,scipy.sparse.csgraph as cg
def rphys(p):
    b=open(p,'rb').read();n=struct.unpack_from('<H',b,6)[0];q=8;L=[]
    for _ in range(n): m=struct.unpack_from('<H',b,q)[0];q+=2;L.append(np.frombuffer(b,'<f4',m*3,q).reshape(-1,3,3).astype(float));q+=m*12;assert struct.unpack_from('<H',b,q)[0]==0;q+=2
    return L
def wphys(L,p):
    b=bytearray(b'phys')+struct.pack('<HH',2,len(L))
    for c in L: b+=struct.pack('<H',len(c)*3)+c.astype('<f4').tobytes()+struct.pack('<H',0)
    if os.path.exists(p): os.unlink(p)
    open(p,'wb').write(bytes(b))
def sub(T,C,near,mx):   # 近くの大きい三角形を細かくする
    out=[];oc=[];st=T;sc=C
    for _ in range(12):
        e=np.linalg.norm(st[:,[1,2,0]]-st,axis=2);k=near(st)&(e.max(1)>mx);out.append(st[~k]);oc.append(sc[~k]);st=st[k];sc=sc[k]
        if not len(st): break
        j=e[k].argmax(1);r=np.arange(len(st));a,b,c=st[r,j],st[r,(j+1)%3],st[r,(j+2)%3];m=(a+b)/2;st=np.concatenate([np.stack([a,m,c],1),np.stack([m,b,c],1)]);sc=np.concatenate([sc,sc])
    return np.concatenate(out+[st]),np.concatenate(oc+[sc])
V=np.load('/tmp/xing.npy');V=V[V[:,0]>-.4];C=cKDTree(V[:,[2,4]]).query_pairs(8.,output_type='ndarray');n,l=cg.connected_components(sp.coo_matrix((np.ones(len(C)),(C[:,0],C[:,1])),shape=(len(V),)*2),directed=False);S=[]
for i in range(n):
    h=V[l==i]
    if h[:,0].max()>.6 or np.median(h[:,0])<-.1 or(h[:,0].max()<=0 and h[:,0].min()>-.1): continue
    S.append(h[:,[2,4]])
print('直す踏切',len(S));TR={}
def trk(k):
    if k not in TR:
        f=O+f'data/tiles/arid_island_{k[0]}_{k[1]}.xml';o=np.array([center(*k)[0],0,center(*k)[1]]);P=[]
        if os.path.exists(f):
            for a,b in tracks(open(f).read()): m=max(2,int(np.linalg.norm(b-a)/.4)+1);P.append(a+(b-a)*np.linspace(0,1,m)[:,None]+o)
        TR[k]=np.concatenate(P) if P else np.zeros((0,3))
    return TR[k]
for s in S:
    c=s.mean(0);R=np.hypot(*(s-c).T).max()+9;ks={(2+int((c[0]+a)//1000),3+int((c[1]+b)//1000)) for a in(-R,0,R) for b in(-R,0,R)};P=np.concatenate([trk(k) for k in ks]);P=P[np.hypot(*(P[:,[0,2]]-c).T)<R+8];KT=cKDTree(P[:,[0,2]]);KS=cKDTree(s);F={}
    for k in ks:
        f=O+f'data/tiles/arid_island_{k[0]}_{k[1]}.xml'
        if os.path.exists(f):
            for p in set(re.findall(r'file_name="(meshes/sw_hw/[^"]*)"',open(f).read())): F[p]=np.array([center(*k)[0],0,center(*k)[1]])
    D={};near=lambda T:np.hypot(*(np.moveaxis(T[:,:,[0,2]].mean(1),-1,0)-c[:,None]))<R+np.linalg.norm(T-T.mean(1)[:,None],axis=2).max(1)
    for p,o in F.items():
        if not os.path.exists(O+p): continue
        if p.endswith('.mesh'): dem.M=O;T,K=dem.load(p);T=np.asarray(T,float)+o;K=np.asarray(K);K=(K[:,0] if K.ndim==3 else K)[:,:3]
        else: L=rphys(O+p);T=np.concatenate(L)+o;K=np.zeros((len(T),3),np.uint8)
        g=near(T)
        if g.any(): D[p]=(T,K,g,o)
    Y=[]
    for p,(T,K,g,o) in D.items():
        if p.endswith('.mesh'):
            k=K.astype(int);nn=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);m=g&(np.ptp(k,1)<14)&(k.max(1)<125)&(np.abs(nn[:,1])>.8*np.linalg.norm(nn,axis=1));t,_=sub(T[m],K[m],lambda t:np.ones(len(t),bool),.8);Y.append(t.reshape(-1,3))
    Y=np.concatenate(Y);y0=P[KT.query(Y[:,[0,2]])[1],1];Y=Y[np.abs(Y[:,1]-y0)<1.2];KY=cKDTree(Y[:,[0,2]])
    def delta(q):
        d,i=KT.query(q[:,[0,2]],k=60);w=1/(d*d+.05)**3;yt=(w*P[i,1]).sum(1)/w.sum(1)-.03;e,j=KY.query(q[:,[0,2]],k=4);u=1/(e*e+1e-4);yr=(u*Y[j,1]).sum(1)/u.sum(1);z=np.clip((d[:,0]-1.3)/4.2,0,1);w=1-z*z*(3-2*z);ds=KS.query(q[:,[0,2]])[0];w*=np.clip((8-ds)/3,0,1);w*=(e[:,0]<1.2)&(np.abs(q[:,1]-yr)<.75);return w*(yt-yr)
    mx=0
    for p,(T,K,g,o) in D.items():
        q=T[g].reshape(-1,3);d0=np.abs(delta(q)).max() if len(q) else 0;z=np.hypot(*(T.mean(1)[:,[0,2]]-c).T)
        for ms in((.8,1.2,1.8,2.6) if p.endswith('.mesh') else (1.2,)):
            t,k=sub(T[g],K[g],lambda t:(KS.query(t.mean(1)[:,[0,2]])[0]<7+np.linalg.norm(t-t.mean(1)[:,None],axis=2).max(1))&(KT.query(t.mean(1)[:,[0,2]])[0]<5.6+np.linalg.norm(t-t.mean(1)[:,None],axis=2).max(1))&(np.abs(t.mean(1)[:,1]-P[KT.query(t.mean(1)[:,[0,2]])[1],1])<1.3),ms)
            f=t.reshape(-1,3);dl=delta(f);f[:,1]+=dl;t=f.reshape(-1,3,3);T2=np.concatenate([T[~g],t])-o;K2=np.concatenate([K[~g],k])
            if not p.endswith('.mesh'): break
            try: geo.write_mesh(T2,K2.astype(np.uint8),'/tmp/xf.mesh');break
            except AssertionError as e: print('  頂点が多い',p[-14:],ms,e)
        else: raise SystemExit('入らない '+p)
        mx=max(mx,np.abs(dl).max())
        if p.endswith('.mesh'):
            if os.path.exists(O+p): os.unlink(O+p)
            open(O+p,'wb').write(open('/tmp/xf.mesh','rb').read())
        else: wphys([T2[a:a+20000] for a in range(0,len(T2),20000)],O+p)
    print(c.round(0),'動かした最大',round(float(mx),3),{p[-12:]:(len(T),int(g.sum())) for p,(T,K,g,o) in D.items()},flush=True)
# 小田原：新幹線の線路の上に残っていた地面
k=(22,6);o=np.array([center(*k)[0],0,center(*k)[1]]);P=trk(k);P=P[np.hypot(P[:,0]-20295,P[:,2]-3656)<40];KT=cKDTree(P[:,[0,2]])
for p in set(re.findall(r'file_name="(meshes/sw_roads/[^"]*)"',open(O+'data/tiles/arid_island_22_6.xml').read())):
    if not os.path.exists(O+p): continue
    B=bytearray(open(O+p,'rb').read());c=0
    def low(a,st,m):
        q=np.array([struct.unpack_from('<3f',B,a+i*st) for i in range(m)])+o;d,i=KT.query(q[:,[0,2]]);w=np.where((d<3.4)&(q[:,1]>P[i,1]-.62)&(q[:,1]<P[i,1]+2.)&(np.hypot(q[:,0]-20295,q[:,2]-3656)<28))[0]
        for j in w: struct.pack_into('<f',B,a+j*st+4,P[i[j],1]-.62)
        return len(w)
    if p.endswith('.mesh'): c=low(14,28,struct.unpack_from('<H',B,8)[0])
    else:
        a=8
        for _ in range(struct.unpack_from('<H',B,6)[0]): m=struct.unpack_from('<H',B,a)[0];a+=2;c+=low(a,12,m);a+=m*12+2
    print(p,c)
    if c: os.unlink(O+p);open(O+p,'wb').write(B)
