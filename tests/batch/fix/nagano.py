# 長野：折り返していた側線と、向こう側の線路をつないで複線にする。 nagano.py <out> [--check]
import sys,re,os;sys.path[:0]=['/home/claude/insp','/home/claude/yk','/home/claude/models'];O=sys.argv[1].rstrip('/');CK='--check' in sys.argv;sys.argv=['x']
import graph,geo,dem,numpy as np;from dem import center;from ray import meshes
N=graph.load(O);T=(20,15);n=lambda i:(T,f'swt1_{i}');o=np.array([center(*T)[0],0,center(*T)[1]])
a,b=N[n(97)][0],N[n(241)][0];ta=a-N[n(96)][0];tb=N[n(240)][0]-b;D=np.linalg.norm(b-a);ta=ta/np.linalg.norm(ta)*D;tb=tb/np.linalg.norm(tb)*D
F=lambda t:(2*t**3-3*t**2+1)*a+(t**3-2*t**2+t)*ta+(-2*t**3+3*t**2)*b+(t**3-t**2)*tb
K=int(round(D/8.));P=np.array([F(t) for t in np.linspace(0,1,K+1)]);print('長さ',D.round(1),'節',K-1,'高さ',P[:,1].min().round(2),P[:,1].max().round(2))
if CK:
    import lib as L;s=open(f'{O}/data/tiles/arid_island_20_15.xml').read();G=[];nm=[]
    for p,t,c in meshes(O,s,r'[^"]*'):
        if re.search('wire|_cat_',p): continue
        t=np.asarray(t,float)+o;m=np.hypot(*(t.mean(1)[:,[0,2]]-P.mean(0)[[0,2]]).T)<90;G.append(t[m]);nm+=[p[-22:]]*int(m.sum())
    G=np.concatenate(G);nm=np.array(nm);g=L.Grid(G,(P[:,0].min()-30,P[:,2].min()-30,P[:,0].max()+30,P[:,2].max()+30))
    for i in range(K):
        q=(P[i]+P[i+1])/2;u=(P[i+1]-P[i])[[0,2]];u/=np.hypot(*u);r=[]
        for la in(-2.4,-1.4,0,1.4,2.4): x=q[[0,2]]+np.array([-u[1],u[0]])*la;r.append(round(float(g.tops(x[None],q[1]+4.5)[0]-q[1]),2))
        print(q.round(0)[[0,2]],r)
    v=G.reshape(-1,3);c_=np.repeat(nm,3);import collections;C=collections.Counter()
    for i in range(K):
        d=P[i+1]-P[i];l=np.linalg.norm(d);u=d/l;w=v-P[i];al=w@u;la=np.abs(-w[:,0]*u[2]+w[:,2]*u[0]);m=(al>0)&(al<l)&(la<2.3)&(w[:,1]>.3)&(w[:,1]<5.5);C.update(c_[m].tolist())
    print('通り道にある物',C);sys.exit()
XZ=[0,2]
def local(P0,P1,v):   # 区間の局所座標（沿い, 横, レールの頭からの高さ）
    d=(P1-P0);l=np.hypot(*d[XZ]);u=d[XZ]/l;w=v-P0;al=w[...,0]*u[0]+w[...,2]*u[1];la=-w[...,0]*u[1]+w[...,2]*u[0];return np.stack([al/l,la,w[...,1]-al/l*d[1]],-1)
# 見本：側線のまっすぐな所
dem.M=O+'/';xf=f'{O}/data/tiles/arid_island_20_15.xml';x=open(xf).read();FL=sorted(set(re.findall(r'file_name="(meshes/sw_rails/[^"]*tracks_rl_\d+\.mesh)"',x)));GM={}
for p in FL: t,c=dem.load(p);c=np.asarray(c);GM[p]=[np.asarray(t,float)+o,(c[:,0] if c.ndim==3 else c)[:,:3]]
AT=np.concatenate([g[0] for g in GM.values()]);AC=np.concatenate([g[1] for g in GM.values()]);best=None
RLc=lambda c:(c[:,0]>70)&(np.abs(c.astype(int)-[79,71,71]).max(1)>3)&(np.abs(c.astype(int)-[101,92,91]).max(1)>3)&(np.abs(c.astype(int)-[98,96,92]).max(1)>3)
RAIL=SLP=None
cand=[]
for k in N:
    if k[0]!=T or len(N[k][1])!=2 or abs(N[k][0][1]-39.05)>.6: continue
    for q_ in N[k][1]:
        if len(N[q_][1])==2 and q_[0]==T and 5<np.linalg.norm(N[q_][0]-N[k][0])<17: 
            r_=[y for y in N[q_][1] if y!=k][0];p_=[y for y in N[k][1] if y!=q_][0];d0=N[k][0]-N[p_][0];d1=N[q_][0]-N[k][0];d2=N[r_][0]-N[q_][0];cr=lambda a,b:abs(a[0]*b[2]-a[2]*b[0])/np.linalg.norm(a)/np.linalg.norm(b);cand.append((cr(d0,d1)+cr(d1,d2),k,q_))
cand.sort(key=lambda z:z[0]);print('まっすぐな候補',[(round(float(z[0]),4),z[1][1],z[2][1]) for z in cand[:4]])
for _,k0,k1 in cand[:60]:
    i=k0[1];A,B=N[k0][0],N[k1][0]
    q=local(A,B,AT);m=((q[...,0]>-.004)&(q[...,0]<1.004)&(np.abs(q[...,1])<1.6)).all(1);r=m&RLc(AC);e=np.minimum(np.abs(q[r][...,0]),np.abs(q[r][...,0]-1))
    if r.sum()==36 and e.max()<.02 and np.isclose(q[r][...,0],0,atol=.02).any() and np.isclose(q[r][...,0],1,atol=.02).any():
        RAIL=(np.concatenate([np.round(q[r][...,:1]),q[r][...,1:]],-1),AC[r]);L0=np.hypot(*(B-A)[XZ]);s=m&~RLc(AC);c0=q[s].mean(1);print('見本',i,'レールの三角形',int(r.sum()),'長さ',L0.round(2),'枕木の三角形',int(s.sum()));qs=q[s];SC=AC[s]
        from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components as cc
        uq,ix=np.unique(qs.reshape(-1,3).round(4),axis=0,return_inverse=True);ix=ix.reshape(-1,3);k,lb=cc(coo_matrix((np.ones(2*len(ix)),(np.r_[ix[:,0],ix[:,1]],np.r_[ix[:,1],ix[:,2]])),shape=(len(uq),)*2),directed=False);lt=lb[ix[:,0]];SLP=[]
        print('  三角形',int(r.sum()),int(s.sum()),'箱',k)
        for j in range(k):
            h=lt==j;z=qs[h];
            if np.ptp(z[...,1])>2.5: y=z.copy();y[...,0]=(y[...,0]-y[...,0].mean())*L0;SLP.append((z[...,0].mean()*L0,y,SC[h]))
        if len(SLP)>=5: break
md=max(len(s[1]) for s in SLP);SLP=[s for s in SLP if len(s[1])==md];SLP.sort(key=lambda s:s[0]);gap=np.median(np.diff([s[0] for s in SLP]));print('枕木',len(SLP),'間隔',gap.round(3))
# いらない線路：97→92 の合流部、241→折り返し→264
def chain(k,a):
    I=[k,a]
    while len(N[I[-1]][1])==2: I.append([y for y in N[I[-1]][1] if y!=I[-2]][0])
    return I
C1=chain(n(92),n(103));i97=C1.index(n(97));GO1=C1[1:i97];C2=chain(n(240),n(241));GO2=C2[2:];W1=np.array([N[k][0] for k in C1[:i97+1]]);W2=np.array([N[k][0] for k in C2[1:]]);print('外す節',len(GO1),len(GO2))
def dist(P,w):
    a=P[:-1];d=P[1:]-a;t=np.clip(((w[:,None]-a)*d).sum(2)/(d*d).sum(1),0,1);return np.linalg.norm(w[:,None]-a-d*t[...,None],axis=2).min(1)
gone=set(GO1+GO2);OT=[(N[k][0][XZ],N[q][0][XZ]) for k in N if k not in gone for q in N[k][1] if q not in gone and k<q and np.hypot(*(N[k][0]-P.mean(0))[XZ])<260 and abs(N[k][0][1]-39)<4];OT=[z for z in OT];OA=np.array([z[0] for z in OT]);OB=np.array([z[1] for z in OT])
def dO(w):
    r=np.full(len(w),9.)
    for a0,b0 in zip(OA,OB):
        d=b0-a0;t=np.clip((w-a0)@d/(d@d),0,1);r=np.minimum(r,np.hypot(*(w-a0-t[:,None]*d).T))
    return r
for p,(t,c) in GM.items():
    m=np.where((np.hypot(*(t.mean(1)[:,XZ]-P.mean(0)[XZ]).T)<240)&(np.abs(t.mean(1)[:,1]-38.8)<2.))[0];v=t[m].reshape(-1,3)[:,XZ];d=np.minimum(dist(W1[:,XZ],v),dist(W2[:,XZ],v)).reshape(-1,3);e=dO(v).reshape(-1,3);r=RLc(c[m]);ctr=t[m].mean(1)[:,XZ];
    # レール：消す線路から 0.93 m、残す線路のどれにも合わないもの。枕木：真ん中が消す線路の上
    rl=r&(np.abs(d-.93)<.22).all(1)&~(np.abs(e-.93)<.2).all(1)
    y=t[m];s=np.where(~r)[0];uq,ix=np.unique(y[s].reshape(-1,3).round(2),axis=0,return_inverse=True);ix=ix.reshape(-1,3);k,lb=cc(coo_matrix((np.ones(2*len(ix)),(np.r_[ix[:,0],ix[:,1]],np.r_[ix[:,1],ix[:,2]])),shape=(len(uq),)*2),directed=False);cn=np.bincount(lb);cp=np.stack([np.bincount(lb,uq[:,z])/cn for z in(0,2)],1);sz=np.zeros(k);np.maximum.at(sz,lb,np.hypot(*(uq[:,XZ]-cp[lb]).T));g=(np.minimum(dist(W1[:,XZ],cp),dist(W2[:,XZ],cp))<.7)&(dO(cp)>.2)&(sz<3.);rm=rl.copy();rm[s[g[lb[ix[:,0]]]]]=True
    K_=np.ones(len(t),bool);K_[m[rm]]=False;GM[p]=[t[K_],c[K_]];
    if rm.any(): print(p[-14:],'消した',int(rl.sum()),'枕木',int(g.sum()))
nt=[];nc=[];S=0.;nx=gap/2
ND=[np.r_[0,0,0]]*0;mt=[]
for i in range(K+1): d=(P[min(K,i+1)]-P[max(0,i-1)])[XZ];mt.append(d/np.hypot(*d))
mt[0]=(ta/np.linalg.norm(ta))[XZ];mt[-1]=(tb/np.linalg.norm(tb))[XZ]
for i in range(K):
    A,B=P[i],P[i+1];z,c=RAIL;e=z[...,0]>.5;u=np.where(e[...,None],mt[i+1],mt[i]);bp=np.where(e[...,None],B,A);q=bp.copy();q[...,0]+=-u[...,1]*z[...,1];q[...,2]+=u[...,0]*z[...,1];q[...,1]+=z[...,2];nt.append(q);nc.append(c)
    l=np.hypot(*(B-A)[XZ]);u=(B-A)[XZ]/l
    while nx<S+l: f=(nx-S)/l;c0=A+(B-A)*f;_,y,c=SLP[len(nt)%len(SLP)];q=np.empty(y.shape);q[...,0]=c0[0]+u[0]*y[...,0]-u[1]*y[...,1];q[...,2]=c0[2]+u[1]*y[...,0]+u[0]*y[...,1];q[...,1]=c0[1]+y[...,2];nt.append(q);nc.append(c);nx+=gap
    S+=l
nt=np.concatenate(nt);nc=np.concatenate(nc);print('敷いた三角形',len(nt))
p=min(GM,key=lambda p:len(GM[p][0]));GM[p]=[np.concatenate([GM[p][0],nt]),np.concatenate([GM[p][1],nc])]
for p,(t,c) in GM.items(): geo.write_mesh(t-o,c.astype(np.uint8),'/tmp/ng.mesh');os.unlink(O+'/'+p);open(O+'/'+p,'wb').write(open('/tmp/ng.mesh','rb').read())
for k in GO1+GO2:
    assert k[0]==T,k;x,c=re.subn(r'\t\t<track id="'+re.escape(k[1])+r'"[^>]*>.*?</track>\n','',x,flags=re.S);assert c==1;x=re.sub(r'\t+<link id="'+re.escape(k[1])+r'"\s*/>\n','',x)
new='';ids=['swt1_97']+[f'swt1_n{i}' for i in range(1,K)]+['swt1_241']
for i in range(1,K): new+=f'\t\t<track id="{ids[i]}">\n\t\t\t<transform 30="{P[i][0]-o[0]:.3f}" 31="{P[i][1]:.4f}" 32="{P[i][2]-o[2]:.3f}"/>\n\t\t\t<links>\n\t\t\t\t<link id="{ids[i-1]}"/>\n\t\t\t\t<link id="{ids[i+1]}"/>\n\t\t\t</links>\n\t\t</track>\n'
x=x.replace('\t</train_tracks>',new+'\t</train_tracks>',1)
for a_,b_ in(('swt1_97',ids[1]),('swt1_241',ids[-2])): x,c=re.subn(r'(<track id="'+a_+r'"[^>]*>.*?<links>\n)',lambda m:m[1]+f'\t\t\t\t<link id="{b_}"/>\n',x,count=1,flags=re.S);assert c==1
os.unlink(xf);open(xf,'w').write(x)
