# 名所の場所さがし：目標のまわりで、平らで、線路・道路・建物に触れない所。道に近いほどよい
import sys,os,re,pickle,json;sys.path[:0]=['/home/claude/road','/home/claude/yk','/home/claude/shin','/home/claude/models'];os.environ['OUT4']='/home/claude/out4_r1t/';A_=sys.argv;sys.argv=['x'];os.chdir('/home/claude/road')
from fin import *
import solve as SV
from ray import meshes
from scipy import ndimage as nd
E,IC,RO,RM,LO,AK=pickle.load(open('/tmp/net_t.pkl','rb'));RD=[E]+RO+RM+[LO]
PQ=np.concatenate([np.c_[p.at(np.arange(0,p.L,4.)),np.full(len(np.arange(0,p.L,4.)),p.W if hasattr(p,'W') else 4.),np.full(len(np.arange(0,p.L,4.)),i),np.arange(0,p.L,4.)] for i,p in enumerate(RD)]);LOCI=[i for i,p in enumerate(RD) if p in RO];PA_=PQ;PQ=PQ[np.isin(PQ[:,3],LOCI)];KQ=cKDTree(PQ[:,:2])
O='/home/claude/out5_1224c';OCC={};NOT=[False]
def occ(k):   # 5 m の升目：地形いがいの物がある所
    k0=k;k=(*k0,NOT[0])
    if k in OCC: return OCC[k]
    G=np.zeros((200,200),bool);f=f'{O}/data/tiles/arid_island_{k[0]}_{k[1]}.xml'
    if not os.path.exists(f): f=f'/home/claude/mod/data/tiles/arid_island_{k[0]}_{k[1]}.xml'
    if os.path.exists(f):
        for p,t,c in meshes(O,open(f).read(),r'[^"]*'):
            if re.search(r'sw_roads/|sw_real/|sw_forest/'+('|sw_town/' if NOT[0] else ''),p) or t is None or not len(t): continue
            t=np.asarray(t);a=np.clip(((t.min(1)[:,[0,2]]+500)/5).astype(int),0,199);b=np.clip(((t.max(1)[:,[0,2]]+500)/5).astype(int),0,199)
            for (i0,j0),(i1,j1) in zip(a,b): G[j0:j1+1,i0:i1+1]=True
    OCC[k]=G;return G
def win(c,R):
    n=int(R/5);cx,cz=int(c[0]/5),int(c[1]/5);G=np.zeros((2*n+1,2*n+1),bool);H=np.full(G.shape,np.nan)
    X=(np.arange(cx-n,cx+n+1)+.5)*5;Z=(np.arange(cz-n,cz+n+1)+.5)*5;xx,zz=np.meshgrid(X,Z)
    for kx in np.unique((X//1000).astype(int)):
        for kz in np.unique((Z//1000).astype(int)):
            m=((xx//1000)==kx)&((zz//1000)==kz);k=(int(kx)+2,int(kz)+3)
            try: z=SV.tileZ(k)
            except Exception: continue
            i=(xx[m]%1000);j=(zz[m]%1000);H[m]=z[np.minimum((j/2).astype(int),499),np.minimum((i/2).astype(int),499)];G[m]=occ(k)[(j/5).astype(int),(i/5).astype(int)]
    H=np.where(H<-90,np.nan,H);return X,Z,H,G
def pick(name,c,rad,R=250,mode='flat',wroad=1.,hmin=1.5):
    X,Z,H,G=win(c,R+rad);s=int(np.ceil(rad/5));n=2*s+1;yy,xx=np.mgrid[-s:s+1,-s:s+1];D=(yy**2+xx**2)<=s*s
    bad=nd.binary_dilation(G|np.isnan(H),structure=D);mx=nd.maximum_filter(np.nan_to_num(H,nan=-9),footprint=D);mn=nd.minimum_filter(np.nan_to_num(H,nan=-9),footprint=D);P=np.stack(np.meshgrid(X,Z),-1);dr,ir=KQ.query(P.reshape(-1,2));dr=dr.reshape(H.shape);dist=np.hypot(P[...,0]-c[0],P[...,1]-c[1])
    ok=~bad&(mn>(hmin if mode!='coast' else .4))&(dist<R)
    if mode=='peak': sc=-H*3+(mx-mn)*.3+dist*.03
    else: sc=(mx-mn)*4+dist*.06+wroad*np.clip(dr-rad-38,0,150)*.12+np.where(dr<rad+34,8,0)*wroad
    if mode=='coast':
        w=nd.minimum_filter(np.nan_to_num(H,nan=-9),size=n+14)<-.6;sc=sc+np.where(w,0,60)
    sc=np.where(ok,sc,1e9);j,i=np.unravel_index(sc.argmin(),sc.shape)
    if sc[j,i]>1e8: return None
    p=P[j,i];d,q=KQ.query(p);return dict(name=name,p=p.tolist(),h=float(H[j,i]),rng=[float(mn[j,i]),float(mx[j,i])],dr=float(d),road=RD[int(PQ[q,3])].name,rp=PQ[q,:2].tolist(),dist=float(dist[j,i]),rad=rad)
def link(r):
    c=np.array(r['p']);X,Z,H,G=win(c,470);n=len(X);idx=lambda p:(np.clip(((p[:,1]-Z[0])/5+.5).astype(int),0,n-1),np.clip(((p[:,0]-X[0])/5+.5).astype(int),0,n-1))
    GG=nd.binary_dilation(G,iterations=0);best=None
    for i in KQ.query_ball_point(c,450)[::3]:
        o=RD[int(PQ[i,3])];q=PQ[i,4];a=PQ[i,:2]
        if q<25 or q>o.L-25: continue
        t=(o.at(q+1.)-o.at(q-1.))/2;t=np.ravel(t);nn=np.array([-t[1],t[0]]);nn=nn if nn@(c-a)>0 else -nn;m=a+nn*32;d=c-m;D=np.hypot(*d)
        if D<r['rad']+4 or (d/D)@nn<.1: continue
        e=c-d/D*(r['rad']-3);L=np.hypot(*(e-m));pts=np.concatenate([a+nn*np.arange(12,32,2.5)[:,None],m+(e-m)*np.arange(0,1.001,2.5/max(L,3))[:,None]])
        if L>430: continue
        j,k=idx(pts);h=H[j,k]
        if np.isnan(h).any() or GG[j,k].any() or h.min()<1.2: continue
        lin=np.linspace(o.h(np.array([q]))[0],r['h'],len(h));dev=np.abs(h-lin).max();gr=abs(lin[-1]-lin[0])/(L+32)
        if gr>.11 or dev>14: continue
        s=L+dev*25+gr*600
        if best is None or s<best[0]: best=(s,o.name,a.round(1).tolist(),m.round(1).tolist(),e.round(1).tolist(),round(L+32),round(float(dev),1),round(gr,3))
    return best

import json;CN=dict(p=0,r=[])
F=json.load(open('/home/claude/land2/want_h.json'));OUT_=[]
for a in F:
    B=None;c=np.array(a[1],float)
    for dx in range(-600,601,75):
        for dz in range(-600,601,75):
            if np.hypot(dx,dz)>620: continue
            try: r=pick(a[0],[c[0]+dx,c[1]+dz],38,55,'flat',1)
            except Exception: continue
            CN['p']+=bool(r);r and CN['r'].append(round(r['rng'][1]-r['rng'][0]))
            if not r or r['rng'][1]-r['rng'][0]>13: continue
            l=link(r)
            l or print('リンク無し',np.round(r['p']),r['dr'],r['road'],r['rng'],flush=True)
            if not l: continue
            sc=l[0]+np.hypot(dx,dz)*.25+(r['rng'][1]-r['rng'][0])*8
            if B is None or sc<B[0]: r['link']=l;B=(sc,r)
    if B: OUT_.append(B[1]);r=B[1];print(a[0],np.round(r['p']).tolist(),'h',round(r['h'],1),np.round(r['rng'],1).tolist(),r['link'][1],r['link'][5:],flush=True)
    else: print(a[0],'なし',CN,flush=True)
json.dump(OUT_,open('/home/claude/land2/site_h.json','w'),ensure_ascii=False,default=float)
