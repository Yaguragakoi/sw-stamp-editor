# 東京車庫の入口の仕上げ：バラストを 1 枚に、緑の桁の橋、架線の片づけ。先に ops1b.py
import sys;sys.path[:0]=['/home/claude/trk'];from kit import *;import json;from stretch import stretch;from delcomp import rphys,wphys;from scipy.spatial import cKDTree
O=sys.argv[1];J=json.load(open('/home/claude/trk/tokyo.json'));P3,P4=np.array(J['P3']),np.array(J['P4']);k,k2=(25,8),(26,8);T=Trk(O);N=lambda k,i:(k,f'swt1_{i}')
def follow(a,b,L):
    W=[a,b];s=0
    while s<L:
        nb=[m for m in T.nb(W[-1]) if m not in W and m!=T.tw.get(W[-2])]
        if not nb: break
        u=(T.p[W[-1]]-T.p[W[-2]])[XZ];m=max(nb,key=lambda m:(T.p[m]-T.p[W[-1]])[XZ]@u/np.hypot(*(T.p[m]-T.p[W[-1]])[XZ]) if np.hypot(*(T.p[m]-T.p[W[-1]])[XZ])>.05 else 99);s+=np.hypot(*(T.p[m]-T.p[W[-1]])[XZ]);W.append(m)
    return np.array([T.p[m] for m in W])
A=follow(N(k,106),N(k,40),160);C=follow(N(k,104),N(k,282),160)
def dens(P,h=.5): s=np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,XZ],axis=0).T))];q=np.arange(0,s[-1],h);return np.stack([np.interp(q,s,P[:,i]) for i in range(3)],1)
E3=follow(N(k2,113),N(k2,112),60);E4=follow(N(k2,218),N(k2,217),60);L3=dens(np.r_[P3,E3[1:]]);L4=dens(np.r_[P4,E4[1:]]);A,C=dens(A),dens(C)
MESH=lambda p:(lambda t,c:(np.asarray(t,float),(np.asarray(c)[:,0] if np.asarray(c).ndim==3 else np.asarray(c))[:,:3]))(*dem.load(p))
B=Obj('sxd','sw_rails','tokyo')
# 1. 路盤：A の外 2.7 m から L4 の外 2.5 m まで、1 枚で
rg=np.random.default_rng(4);BD=np.array([104,101,97]);y=lambda h:4.+h
u=np.array([.755,.656]);u/=np.hypot(*u);v=np.array([u[1],-u[0]])      # u＝北東、v＝南東
def lat(P,s): a=P[:,XZ]@u;i=np.argsort(a);return np.interp(s,a[i],(P[:,XZ]@v)[i])
s0=float(np.array([23948.,5170.])@u);s1=float(np.array([24016.6,5226.])@u);S=np.linspace(s0,s1,30);edN=lat(A,S)-3.;edS=np.maximum(lat(C,S),np.where(S>P4[0,XZ]@u,lat(L4,S),-1e9))+2.45
w=lambda s,b,h:np.array([*(u*s+v*b)[:1],y(h),(u*s+v*b)[1]]);TOPH=-.483
for i in range(len(S)-1):
    f=np.linspace(0,1,9);b0=edN[i]+(edS[i]-edN[i])*f;b1=edN[i+1]+(edS[i+1]-edN[i+1])*f
    for j in range(8): c=tuple((BD*rg.uniform(.965,1.03)).astype(int));B.quad(w(S[i],b0[j],TOPH),w(S[i+1],b1[j],TOPH),w(S[i+1],b1[j+1],TOPH),w(S[i],b0[j+1],TOPH),c,(0,1,0))
    for e0,e1,g in((edN[i],edN[i+1],-1),(edS[i],edS[i+1],1)): B.quad(w(S[i],e0,TOPH),w(S[i+1],e1,TOPH),w(S[i+1],e1+g*.95,-1.02),w(S[i],e0+g*.95,-1.02),tuple((BD*.92).astype(int)),(v[0]*g,1.,v[1]*g))
B.quad(w(s0,edN[0],TOPH),w(s0,edS[0],TOPH),w(s0-3.2,edS[0],-.9),w(s0-3.2,edN[0],-.9),tuple(BD),(-u[0],3,-u[1]))
# 2. 橋：L3・L4 の古い桁（つなぎ目まで）を外し、元と同じ緑の桁を新しい線に
o2=np.array([center(*k2)[0],0,center(*k2)[1]]);t_,N_=tris('/home/claude/o5_bk',k2);KC=cKDTree(np.r_[A,C][:,XZ]);K34=cKDTree(np.r_[L3,L4][:,XZ])
XJ=24040.5
def old(tt):   # 桁の部品で、L3・L4 のつなぎ目より手前のもの（コンクリートの橋脚・橋台は残す）
    uq,ix,n,lb=comps(tt,2);lo=np.full((n,3),1e9);hi=-lo;np.minimum.at(lo,lb,uq);np.maximum.at(hi,lb,uq);c=(lo+hi)/2;d=KC.query(c[:,XZ])[0];return (d>3.6)&(hi[:,0]<XJ)&(lo[:,2]>5215)&(c[:,2]<5243)&(lo[:,1]>2.05)&(hi[:,1]<4.6),lb[ix[:,0]],hi,lo
x=T.xml(k2);p=re.search(r'file_name="(meshes/[^"]*arid_island_26_8_b1_0.mesh)"',x)[1];dem.M=O+'/';t,c=MESH(p);b,ti,hi,lo=old(t+o2);m=b[ti];XE=float(hi[b][:,0].max());print('外した桁',int(b.sum()),'部品、端 x',round(XE,1));os.unlink(O+'/'+p);geo.write_mesh(t[~m],c[~m].astype(np.uint8),O+'/'+p)
p=re.search(r'file_name="(meshes/[^"]*arid_island_26_8_b1.phys)"',x)[1];t=np.concatenate(rphys(O+'/'+p)).astype(float);b,ti,hi,lo=old(t+o2);m=b[ti];os.unlink(O+'/'+p);z=t[~m];wphys([z[i:i+20000] for i in range(0,len(z),20000)],O+'/'+p);print('当たり',int(m.sum()),'枚')
GR,GD,GT=(98,124,112),(76,100,92),(104,130,118)
def girder(P,name):
    a=P[:,0];q=P[(a>24014.6)&(a<XE+.6)][::6];d,r=frame(q);R=np.c_[r[:,0],np.zeros(len(r)),r[:,1]];Y=lambda i,b,h:q[i]+R[i]*b+[0,h,0]
    for i in range(len(q)-1):
        cc=tuple((BD*rg.uniform(.97,1.03)).astype(int));B.quad(Y(i,-2.4,-.49),Y(i+1,-2.4,-.49),Y(i+1,2.4,-.49),Y(i,2.4,-.49),cc,(0,1,0));B.quad(Y(i,-2.4,-1.75),Y(i+1,-2.4,-1.75),Y(i+1,2.4,-1.75),Y(i,2.4,-1.75),(70,88,82),(0,-1,0),False)
        for g in(-1,1):
            nn=(R[i][0]*g,0,R[i][2]*g);ni=(-nn[0],0,-nn[2]);B.quad(Y(i,g*2.5,-1.8),Y(i+1,g*2.5,-1.8),Y(i+1,g*2.5,.4),Y(i,g*2.5,.4),GR,nn);B.quad(Y(i,g*2.4,-.6),Y(i+1,g*2.4,-.6),Y(i+1,g*2.4,.4),Y(i,g*2.4,.4),GD,ni)
            for h0,h1 in((.38,.47),(-1.85,-1.76)):
                B.quad(Y(i,g*2.31,h1),Y(i+1,g*2.31,h1),Y(i+1,g*2.62,h1),Y(i,g*2.62,h1),GT,(0,1,0));B.quad(Y(i,g*2.62,h0),Y(i+1,g*2.62,h0),Y(i+1,g*2.62,h1),Y(i,g*2.62,h1),GT,nn);B.quad(Y(i,g*2.31,h0),Y(i+1,g*2.31,h0),Y(i+1,g*2.31,h1),Y(i,g*2.31,h1),GT,ni,False);B.quad(Y(i,g*2.31,h0),Y(i+1,g*2.31,h0),Y(i+1,g*2.62,h0),Y(i,g*2.62,h0),GD,(0,-1,0),False)
            c_=Y(i,g*2.56,0);B.box(c_[XZ],d[i],r[i],.05,.07,4-1.76,4+.38,GD,False)
    for i,sg in((0,-1),(len(q)-1,1)):
        for g in(-1,1): B.quad(Y(i,g*2.4,-1.8),Y(i,g*2.5,-1.8),Y(i,g*2.5,.4),Y(i,g*2.4,.4),GD,(d[i][0]*sg,0,d[i][1]*sg))
        B.quad(Y(i,-2.4,-1.75),Y(i,2.4,-1.75),Y(i,2.4,-.49),Y(i,-2.4,-.49),GD,(d[i][0]*sg,0,d[i][1]*sg))
    print(name,'桁',q[0].round(1),q[-1].round(1),'節',len(q))
girder(L3,'L3');girder(L4,'L4')
# 橋台：2 本をまとめて受ける
s_=float(np.array([24016.,5225.])@u);bn,bs=lat(L3,s_)-2.7,lat(L4,s_)+2.7;c_=u*s_+v*(bn+bs)/2;B.box(c_,u,v,.9,(bs-bn)/2,-1.5,2.18,(162,160,154))
g=ground_at(O,np.array([L3[(np.abs(L3[:,0]-24033)).argmin()][XZ],L4[(np.abs(L4[:,0]-24033)).argmin()][XZ]]),2.,skip='tracks|poles|wire|_b1')
# 3. 架線：いまの線路の上にない電線を消し、新しい 2 本に張る
KT=cKDTree(np.concatenate([np.linspace(T.p[a],T.p[b],24)[:,XZ] for a,b in T.segs() if T.p[a][1]<9 and 23880<T.p[a][0]<24180 and 5080<T.p[a][2]<5390]))
Kz=cKDTree(np.r_[L3[L3[:,0]<24043],L4[L4[:,0]<24043]][:,XZ])
for kk in(k,k2):
    o=np.array([center(*kk)[0],0,center(*kk)[1]]);x=T.xml(kk)
    for p in sorted(set(re.findall(r'file_name="(meshes/[^"]*_poles_\d+\.mesh)"',x))):
        dem.M=O+'/';t,c=MESH(p);W=t+o;e=W.mean(1);dk=(np.abs(c.astype(int)-[66,66,66]).max(1)<9)|(np.abs(c.astype(int)-[98,68,56]).max(1)<9);z=(e[:,0]>23944)&(e[:,0]<24160)&(e[:,2]>5160)&(e[:,2]<5372)&(e[:,1]>9.)&(e[:,1]<10.35)&(np.abs(W[:,:,XZ]-e[:,None][:,:,XZ]).max((1,2))<30)
        v3=np.stack([KT.query(W[:,j][:,XZ])[0] for j in range(3)],1).max(1);m=dk&z&((v3>.62)|((Kz.query(e[:,XZ])[0]<.7)&(cKDTree(np.r_[A,C][:,XZ]).query(e[:,XZ])[0]>.7)))
        if m.any(): print('消した電線',p[-20:],int(m.sum()));os.unlink(O+'/'+p);geo.write_mesh(t[~m],c[~m].astype(np.uint8),O+'/'+p)
for P,e in((L3,24043.),(L4,24043.)):
    q=P[P[:,0]<e];q=q[::12];
    if len(q)%4: q=np.r_[q[:len(q)//4*4+1]] if len(q)//4*4+1<=len(q) else q
    H=[6.2-.35*(1-abs((i%6)-3)/3) if i%6 else 6.2 for i in range(len(q))]
    for i in range(len(q)-1): wire(B,q[i]+[0,5.15,0],q[i+1]+[0,5.15,0],.04,(66,66,66));wire(B,q[i]+[0,H[i],0],q[i+1]+[0,H[i+1],0],.04,(66,66,66))
    end=P[(np.abs(P[:,0]-e)).argmin()];wire(B,q[-1]+[0,5.15,0],end+[0,5.15,0],.04,(66,66,66));wire(B,q[-1]+[0,H[-1],0],end+[0,6.2,0],.04,(66,66,66))
B.save(O)
# 4. 柱：線路に近い足
stretch(O,k,'poles_0',(23954.5,5186.4),(23961.,5178.2),2.1);stretch(O,k2,'poles_0',(24007.8,5237.9),(24021.4,5220.6),3.4);import chk as CK;CK._G.clear()
K_=cKDTree(np.r_[L3,L4][:,XZ])
for kk in(k,k2):
    t,Nn=tris(O,kk);LG=[]
    for nm in sorted(set(x for x in Nn if '_poles_' in x)):
        uq,ix,n,lb=comps(t[Nn==nm]);LG+=[((uq[lb==i].min(0)+uq[lb==i].max(0))/2,nm) for i in range(n) if np.ptp(uq[lb==i][:,1])>5 and np.ptp(uq[lb==i][:,0])<1.2]
    for q,nm in LG:
        d_=K_.query(q[XZ])[0]
        if d_<3. and q[0]<24046: print('近い柱',nm,q.round(1).tolist(),'L3/L4 から',round(float(d_),2),'A/C から',round(float(KC.query(q[XZ])[0]),2),[a.round(1).tolist() for a,_ in LG if 5<np.hypot(*(a-q)[XZ])<28 and abs((a-q)[XZ]@u/np.hypot(*(a-q)[XZ]))<.3])
