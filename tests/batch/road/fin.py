# 平面の仕上げ（なめらかに・橋脚よけ）と縦断
from solve import *
from ray import meshes
def smooth(l0,nf0,nf1,Rmin=22.,w0=None):
    """両端の数点を止めたまま、曲がりを一番なめらかにする（最小二乗）"""
    from scipy.sparse.linalg import spsolve
    n=len(l0);D=sp.diags([1,-2,1],[0,1,2],shape=(n-2,n)).tocsr();fx=np.zeros(n,bool);fx[:nf0]=1;fx[n-nf1:]=1;I=np.where(~fx)[0];F=np.where(fx)[0];l=l0
    def rad(l): t=np.unwrap(np.arctan2(*np.diff(l,axis=0).T[::-1]));return 4./max(np.abs(np.diff(t)).max(),1e-6)
    if len(I)<4: return l0,rad(l0)
    best=(rad(l0),l0)
    for a in(3,10,30,100,300,1000,4000,15000,60000):
        W=np.full(n,1.);Q=(a*(D.T@D)+sp.diags(W)).tocsr();B=W[:,None]*l0;x=l0.copy();rhs=B[I]-Q[I][:,F]@l0[F];x[I]=np.c_[[spsolve(Q[I][:,I].tocsc(),rhs[:,k]) for k in(0,1)]].T;R=rad(x)
        if R>best[0]: best=(R,x)
        if R>=Rmin: break
    return best[1],best[0]
# 新幹線・在来線の高架の橋脚（地面近くの灰色の立った面）
def piers():
    P=[]
    for f in glob.glob(O4+'data/tiles/*.xml'):
        s=open(f).read()
        if '<track ' not in s: continue
        m_=re.search(r'_(\d+)_(\d+)\.xml',f);o=np.array([(int(m_[1])-2)*1000+500,0,(int(m_[2])-3)*1000+500.])
        for p,t,c in meshes(O4.rstrip('/'),s,'sw_roads'):
            t=np.asarray(t,float);c=np.asarray(c);c=(c[:,0] if c.ndim==3 else c)[:,:3].astype(int);n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);v=np.abs(n[:,1])/(np.linalg.norm(n,axis=1)+1e-9)
            k=(v<.05)&(np.ptp(t[:,:,1],1)>2.2)&(np.abs(c[:,0]-c[:,2])<16)&(np.hypot(np.ptp(t[:,:,0],1),np.ptp(t[:,:,2],1))<4.5);P.append(t[k].mean(1)+o)
    P=[np.concatenate(P)];P=[P[0][P[0][:,1]>G(P[0][:,[0,2]])-2.5]]   # トンネルの内張りは橋脚ではない
    import dem as _d   # 高架駅・橋の柱
    for ov in('out_stn','out_stnT','out_stnN','out_brg','out_riv'):
        for g_ in glob.glob(f'/home/claude/{ov}/meshes/sw_shin/*.mesh'):
            m_=re.search(r'_(\d+)_(\d+)_\w+\.mesh',g_);o=np.array([(int(m_[1])-2)*1000+500,0,(int(m_[2])-3)*1000+500.]);_d.M=f'/home/claude/{ov}/';t,c=_d.load(g_.split(ov+'/')[1]);t=np.asarray(t,float);n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);v=np.abs(n[:,1])/(np.linalg.norm(n,axis=1)+1e-9);k=(v<.05)&(np.ptp(t[:,:,1],1)>2.2)&(np.hypot(np.ptp(t[:,:,0],1),np.ptp(t[:,:,2],1))<4.5);c_=t[k].mean(1)+o;c_=c_[t[k][:,:,1].min(1)<G(c_[:,[0,2]])+3.5] if k.any() else c_;P.append(c_)   # 上のほうのホームの柵・窓枠は数えない
    return np.concatenate(P)
f='/home/claude/road/piers.npy';PR=np.load(f) if os.path.exists(f) else piers();np.save(f,PR);KPi=cKDTree(PR[:,[0,2]])
sh=[SG.at(q,v)[:2] for z in SG.Z for q in(0,) for v in(0,)]
def pierhit(l,W):
    d,i=KPi.query(l);k=np.where(d<W+.7)[0];return k,d
def dodge(r):
    """橋脚に当たる所を、横にふくらませてよける"""
    k,d=pierhit(r.l,r.W)
    if not len(k): return 0
    n=0
    for g in np.split(k,np.where(np.diff(k)>8)[0]+1):
        c=float(r.d[g[len(g)//2]]);best=None
        for s in sorted(np.arange(-14,14.1,.5),key=abs):
            w=np.exp(-((r.d-c)/38)**4)*np.clip(np.minimum(r.d/25,(r.L-r.d)/25),0,1);l=r.l+r.n*(s*w)[:,None];a=max(0,g[0]-14);b=min(len(l),g[-1]+15)
            if not len(pierhit(l[a:b],r.W)[0]): best=l;break
        if best is None: print('  橋脚をよけられない',r.name,np.round(r.at(c)));continue
        r2=Path(best,r.name,r.W,r.kind);r.l,r.d,r.t,r.n,r.L=r2.l,r2.d,r2.t,r2.n,r2.L;n+=1
    return n
GRD={'国道135号':(.075,260.,420.),'伊豆スカイライン':(.085,260.,420.),'亀石':(.11,160.,300.),'取付':(.12,120.,200.)}
def GR(n): return next((v for k,v in GRD.items() if k in n),(.095,260.,420.))
from vdp import rprof
def PF(r,e,fix,lb):
    if getattr(r,'dp',None): rprof(r,e,lb,[(max(0,a),min(r.L,b),y) for a,b,y in fix],r.dp)
    else: tprof(r,e,e+.05,fix,lb,*GR(r.name))
def finalize(r):
    r.R=0
    n1=int(102/4) if r.ic else 7 if r.join else 3
    l,R=smooth(r.l,3,n1,getattr(r,'Rm',None) or 22.);p=Path(l,r.name,r.W,r.kind);keep={k:getattr(r,k,None) for k in('y1','y0','ic','join','end','icq','join0','xi','dp','Rm','via')};r.__dict__.update(p.__dict__);r.__dict__.update(keep);nd_=dodge(r);r.R=R
    r.gap=[]
    if r.join:
        o=r.join[0];K=cKDTree(o.at(np.arange(0,o.L,.5)));d,i=K.query(r.l[-1]);r.jq=i*.5;r.jsd=1 if (o.at(r.jq,1.)-o.at(r.jq))@(r.l[-2]-r.l[-1])>0 else -1;o.gap.append((r.jq,r.jsd,WL+6))
    if getattr(r,'join0',None):
        o=r.join0[0];K=cKDTree(o.at(np.arange(0,o.L,.5)));d,i=K.query(r.l[0]);r.jq0=i*.5;r.jsd0=1 if (o.at(r.jq0,1.)-o.at(r.jq0))@(r.l[1]-r.l[0])>0 else -1;o.gap.append((r.jq0,r.jsd0,WL+6))
    e=r.env();e=np.where(r.gc<1.0,np.maximum(e,3.6),e);X=railx(r,2.2,'c');r.xr=[];fix=[];lb=[]
    for a,b,y,y0,y1 in X:
        g=float(np.median(G(r.at(np.linspace(a,b,5)))));
        if y>g+6.8: continue                       # 下をくぐる
        if y<g-7: lb.append((a-8,b+8,y+9.));continue   # 線路のトンネルの上
        r.xr.append((a,b,y));fix.append((a-2.5,b+2.5,y-.025));e[(r.d>a-9)&(r.d<b+9)]=np.minimum(e[(r.d>a-9)&(r.d<b+9)],y-.03)
    for a,b,y,y0,y1 in railx(r,6.,'s'):
        g=float(np.median(G(r.at(np.linspace(a,b,5)))));r.xs=getattr(r,'xs',[])+[(a,b,y,g)]
        if y-g>7.2 or y<g-9: 
            if y<g-9: lb.append((a-8,b+8,y+9.))
            if y-g>7.2: r.ub=getattr(r,'ub',[])+[(a,b,y-1.6-4.6)]
            continue
        lb.append((a-4,b+4,y+10.2));print('  新幹線を上で越える',r.name,round(y,1),round(g,1))
    for q_,y_ in getattr(r,'via',None) or []: fix.append((q_-5,q_+5,y_));e[np.abs(r.d-q_)<9]=np.minimum(e[np.abs(r.d-q_)<9],y_)
    fl=(8. if r.L>60 else 2.5) if not any(np.hypot(*(r.l[0]-(np.array(z['c'])+np.array(z['d'])*sg_*z['b']+np.array(z['o'])*27.2)))<4 for z in PZ.values() for sg_ in(1,-1)) else 1.5
    if r.y0 is not None: fix.append((0,fl,r.y0-.0));e[r.d<9]=np.minimum(e[r.d<9],r.y0)
    if getattr(r,'y1',None) is not None: fix.append((r.L-1.5,r.L,r.y1));e[r.d>r.L-9]=np.minimum(e[r.d>r.L-9],r.y1)
    if r.join: o=r.join[0];yj=float(o.h(r.jq));fix.append((r.L-WL-1.5,r.L,yj-.03));e[r.d>r.L-14]=np.minimum(e[r.d>r.L-14],yj)
    if getattr(r,'join0',None): o=r.join0[0];yj=float(o.h(r.jq0));fix.append((0,WL+1.5,yj-.03));e[r.d<14]=np.minimum(e[r.d<14],yj)
    if r.ic:   # IC の下は平ら
        gi=float(np.max(e[r.d>r.L-102+18-14]));lo_=r.L-42-30
    PF(r,e,fix,lb);r.under=[]
    low=[(a-2,b+2,u) for a,b,u in getattr(r,'ub',[]) if r.h((a+b)/2)>u-.05]
    if low:   # 新幹線の桁の下で高さが足りない：そこだけ下げて引き直す
        for a,b,u in low: e[(r.d>a-10)&(r.d<b+10)]=np.minimum(e[(r.d>a-10)&(r.d<b+10)],u)
        PF(r,e,fix+low,lb);r.under=[]
    for a,b,u in getattr(r,'ub',[]):
        if r.h((a+b)/2)>u: print('  くぐる所の余裕が足りない',r.name,round(float(r.h((a+b)/2)),1),round(u,1))
    if r.tun: print('  トンネル',r.name,[(round(a),round(b-a),round(c)) for a,b,c in r.tun])
    if r.bad>.15 or r.R<15: print('  !',r.name,'縦断の無理',round(r.bad,2),'R',round(r.R))
