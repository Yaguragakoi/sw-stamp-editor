# 道路網を決める：IC の場所、各駅からの一般道、縦断。結果は net.pkl
from net import *
import exp as EX,shore
from scipy.optimize import linprog
import scipy.sparse as sp
WE,WL,WR=9.,4.,2.6
sys.path.insert(0,'/home/claude/yk')
# ---- 細かい地面（2 m） ----
B0,O4='/home/claude/base/',os.environ.get('OUT4','/home/claude/out4/')
_R={}
def rast(T,px=2.):
    n=int(1000/px);Z=np.full((n,n),-99.,np.float32);T=T+500
    x0=np.ceil(T[:,:,0].min(1)/px-.5).clip(0).astype(int);x1=np.floor(T[:,:,0].max(1)/px-.5).clip(None,n-1).astype(int);z0=np.ceil(T[:,:,2].min(1)/px-.5).clip(0).astype(int);z1=np.floor(T[:,:,2].max(1)/px-.5).clip(None,n-1).astype(int)
    T=T.copy();T[:,:,1]-=500
    for t,i0,i1,j0,j1 in zip(T,x0,x1,z0,z1):
        if i1<i0 or j1<j0: continue
        a,b,e=t;D=(b[2]-e[2])*(a[0]-e[0])+(e[0]-b[0])*(a[2]-e[2])
        if abs(D)<1e-6: continue
        x=(np.arange(i0,i1+1)+.5)*px;z=((np.arange(j0,j1+1)+.5)*px)[:,None];l1=((b[2]-e[2])*(x-e[0])+(e[0]-b[0])*(z-e[2]))/D;l2=((e[2]-a[2])*(x-e[0])+(a[0]-e[0])*(z-e[2]))/D;k=(l1>=-1e-5)&(l2>=-1e-5)&(l1+l2<=1.00001);y=l1*a[1]+l2*b[1]+(1-l1-l2)*e[1];s=Z[j0:j1+1,i0:i1+1];u=k&(y>s);s[u]=y[u]
    return Z
def tileZ(k):
    if k in _R: return _R[k]
    f=f'/home/claude/road/z/{k[0]}_{k[1]}.npy';os.makedirs('/home/claude/road/z',exist_ok=True)
    if os.path.exists(f): _R[k]=np.load(f);return _R[k]
    if k not in shore.tiles: _R[k]=np.full((500,500),-99.,np.float32);return _R[k]
    shore.OUT=B0;T=np.concatenate([shore.load(q)[0] for q in shore.ref(*k)]).astype(float);A=rast(T);shore.OUT=O4;P=[shore.load(q) for q in shore.ref(*k)];T=np.concatenate([p[0] for p in P]).astype(float);C_=np.concatenate([p[1] for p in P])[:,0,:3].astype(int)
    m=((C_[:,1]>C_[:,0]+5)&(C_[:,1]>C_[:,2]+8))|((C_[:,0]>C_[:,2]+22));B=rast(T[m]);Z=np.where(B>-90,B,A);np.save(f,Z);_R[k]=Z;return Z
def G(P):
    P=np.atleast_2d(np.asarray(P,float));K=np.floor(P/1000).astype(int);o=np.empty(len(P))
    for k in {tuple(q) for q in K}:
        m=(K==k).all(1);Z=tileZ((k[0]+2,k[1]+3));j=((P[m,1]%1000)/2).astype(int).clip(0,499);i=((P[m,0]%1000)/2).astype(int).clip(0,499);o[m]=Z[j,i]
    return o
class Path:
    def __init__(s,l,name,W,kind):
        s.l=np.asarray(l,float);s.d=np.r_[0,np.cumsum(np.hypot(*np.diff(s.l,axis=0).T))];s.name=name;s.W=W;s.kind=kind;t=np.gradient(s.l,axis=0);s.t=t/np.hypot(*t.T)[:,None];s.n=np.c_[-s.t[:,1],s.t[:,0]];s.y=None;s.gap=[];s.xr=[];s.L=float(s.d[-1])
    def at(s,q,v=0.):
        q=np.asarray(q,float);n=np.stack([np.interp(q,s.d,s.n[:,k]) for k in(0,1)],-1);n=n/np.hypot(n[...,0],n[...,1])[...,None];p=np.stack([np.interp(q,s.d,s.l[:,k]) for k in(0,1)],-1);return p+n*np.asarray(v)[...,None]
    def h(s,q): return np.interp(q,s.d,s.y)
    def env(s):
        V=np.arange(-s.W-1.2,s.W+1.21,1.4);E=np.array([G(s.l+s.n*v) for v in V]);s.gc=G(s.l);m=E.max(0);sl=np.abs(np.diff(E,axis=0)).max(0)/1.4;m=np.where(m<-50,-5,m)
        mid_=[(s.l[:-1]+s.l[1:])/2];
        E2=np.array([G(mid_[0]+(s.n[:-1]+s.n[1:])/2*v) for v in V]).max(0);m[:-1]=np.maximum(m[:-1],E2);m[1:]=np.maximum(m[1:],E2);s.e=m+.12+.55*np.minimum(sl,1.);return s.e
def lp(s,lo,target,fix=[],lb=[],gm=.09,R=300,soft=2000.):
    """fix:[(q0,q1,y)] lb:[(q0,q1,y)]。下限・固定はやわらかく（だめなら少し外す）"""
    n=len(s.l);d=s.d;t=np.maximum(target,lo);LB=lo.copy()
    for a,b,y in lb: k=(d>=a)&(d<=b);LB[k]=np.maximum(LB[k],y)
    F=np.full(n,np.nan)
    for a,b,y in fix:
        k=(d>=a-.1)&(d<=b+.1)
        if not k.any(): k[np.abs(d-(a+b)/2).argmin()]=1
        F[k]=y(d[k]) if callable(y) else y
    fx=~np.isnan(F);LB[fx]=-50;t[fx]=F[fx]
    I=sp.eye(n).tocsr();dd=np.diff(d);D=sp.diags([-1/dd,1/dd],[0,1],shape=(n-1,n)).tocsr();D2=D[1:]-D[:-1];O=lambda m:sp.csr_matrix((m,n))
    # 変数：y, u(|y-t|), s(下限からの不足)
    A=sp.vstack([sp.hstack([I,-I,O(n)]),sp.hstack([-I,-I,O(n)]),sp.hstack([-I,O(n),-I]),sp.hstack([D,O(n-1),O(n-1)]),sp.hstack([-D,O(n-1),O(n-1)]),sp.hstack([D2,O(n-2),O(n-2)]),sp.hstack([-D2,O(n-2),O(n-2)])]).tocsr()
    ds_=(dd[1:]+dd[:-1])/2;b=np.r_[t,-t,-LB,np.full(2*(n-1),gm),ds_/R,ds_/R];w=np.where(fx,soft*60,1.)
    r=linprog(np.r_[np.zeros(n),w,np.full(n,soft/4)],A_ub=A,b_ub=b,bounds=[(-60,400)]*n+[(0,None)]*(2*n),method='highs')
    if r.x is None: raise Exception('縦断が解けない '+s.name)
    s.y=r.x[:n];s.bad=float(max(r.x[2*n:].max(),np.abs(s.y-F)[fx].max() if fx.any() else 0));return s
def tprof(s,e,tgt,fix,lb,gm,R,win,dmin=5.):
    """山は筒（トンネル）で抜ける：幅 win より狭い山を削った線を下限にして解き、浅い所は上に戻す"""
    k=max(3,int(win/np.median(np.diff(s.d))));o=nd.grey_opening(np.pad(e,k,mode='edge'),k)[k:-k];free=e-o>dmin+1;lo=np.where(free,o-3,e)
    for a_,b_,y_ in fix:
        if not callable(y_): lo=np.where(free,np.minimum(lo,y_+gm*.8*np.maximum(0,np.maximum(a_-s.d,s.d-b_))),lo)
    for it in range(6):
        lp(s,lo,np.where(free,np.minimum(tgt,o+1),tgt),fix,lb,gm,R);dep=e-s.y;m=dep>.05;bad=0
        if not m.any(): break
        i=np.where(m)[0]
        for g in np.split(i,np.where(np.diff(i)>1)[0]+1):
            if dep[g].max()<dmin or len(g)<5:
                if dep[g].max()>.12: lo[g]=e[g];free[g]=0;bad=1
        if not bad: break
    s.tun=[];i=np.where(e-s.y>.12)[0]
    for g in (np.split(i,np.where(np.diff(i)>1)[0]+1) if len(i) else []): float((e-s.y)[g].max())>8.5 and s.tun.append((float(s.d[max(0,g[0]-1)]),float(s.d[min(len(s.d)-1,g[-1]+1)]),float((e-s.y)[g].max())))
    return s
def railx(p,half,cls):
    """路線 p が線路にかかる区間 [(q0,q1,レール高,最小y,最大y)]"""
    M=mid[~SHIN] if cls=='c' else mid[SHIN];K=cKDTree(M[:,[0,2]]);q=np.arange(0,p.L,1.);P=p.at(q);d,i=K.query(P);k=np.where(d<half)[0]
    if not len(k): return []
    return [(q[a[0]],q[a[-1]],float(M[i[a],1].mean()),float(M[i[a],1].min()),float(M[i[a],1].max())) for a in np.split(k,np.where(np.diff(k)>6)[0]+1)]
def crossp(p,o,half):
    K=cKDTree(o.at(np.arange(0,o.L,1.)));q=np.arange(0,p.L,1.);d,i=K.query(p.at(q));k=np.where(d<half)[0]
    return [(q[a[0]],q[a[-1]],float(i[a[len(a)//2]])) for a in np.split(k,np.where(np.diff(k)>6)[0]+1)] if len(k) else []
# ---- 本線と IC ----
l,_,rep=EX.line();E=Path(l,'東名・名神',WE,'exp')
ICT=[('横浜町田',(22330,4595),350),('大井松田',(20405,3836),40),('沼津',(18950,3482),450),('静岡',(16700,3190),500),('浜松',(13300,2690),450),('豊川',(12000,3960),500),('名古屋',(10920,6200),500),('岐阜羽島',(9950,7466),1000),('米原',(8330,8080),500),('京都南',(5150,6860),620),('豊中',(3700,6480),420)]
# 仮の縦断（線路を越える・明石海峡）
def elb():
    lb=[]
    for a,b,y,y0,y1 in railx(E,WE+1.5,'c')+railx(E,WE+2.,'s'):
        gg=float(np.median(G(E.at(np.linspace(a,b,5)))));lb.append((a-3,b+3,y1+10.3))
    lb.append((AK[0]-30,AK[1]+30,26.));return lb
_w=np.array([(h[idx(p)]<.6) and p[0]<1900 for p in E.l]);AK=(float(E.d[_w].min()),float(E.d[_w].max()))   # 明石海峡の水面の区間
_e=E.env();_e=np.where(E.gc<1.,np.maximum(_e,5.),_e);tprof(E,_e,_e+1.,[],elb(),.055,1500.,1500.);print('本線トンネル',[(round(a),round(b-a),round(c)) for a,b,c in E.tun]);print('明石海峡',AK,'本線の最高',E.y.max().round(1),'無理',round(E.bad,2))
ED=edge;gsm=nd.gaussian_filter(h,1.5)
def icscore(q,hv=40.,full=True,E=None):
    U=np.arange(-255,256,15);best=None
    kap=np.abs(np.interp(q+U,E.d,np.gradient(np.unwrap(np.arctan2(E.t[:,1],E.t[:,0])),E.d))).max()
    r=[]
    for sd in(1,-1):
        V=np.arange(12,hv+9,7)*sd;P=np.array([E.at(q+u,v) for u in U for v in V if abs(v)<16+ (hv-8)*max(0,min(1,(215-abs(u))/110))+0]);J=np.clip((P[:,1]/10).astype(int),0,NZ-1);I_=np.clip((P[:,0]/10).astype(int),0,NX-1)
        bad=(NA|BL|SEA|RIV)[J,I_].sum()+(DC[J,I_]<14).sum()+((DS[J,I_]<16)&(SGH[J,I_]>-9)).sum()+(ED[J,I_]<9).sum();r.append((bad,float(np.ptp(gsm[J,I_]))))
    return r,kap
def ics(E,ICT,xi):
  IC=[]
  for n,p,R_ in ICT:
      q0=float(E.d[np.hypot(*(E.l-p).T).argmin()]);c=[]
      for q in np.arange(q0-R_,q0+R_+1,15):
          if q<330 or q>E.L-330: continue
          r,k=icscore(q,E=E);g0=float(gsm[idx(E.at(q))]);uu=np.arange(60,262,12.);vv=np.where(uu>200,11.6,11.6+(40-11.6)*(lambda x:x*x*(3-2*x))(np.clip((200-uu)/125,0,1)));pn=0.
          for s_ in(1,-1):
              for t_ in(1,-1): Y=E.h(q+s_*uu);gq=float(gsm[idx(E.at(q,t_*40.))]);yy=Y+(gq+.3-Y)*np.clip((200-uu)/150,0,1);gg=np.array([gsm[idx(p)] for p in E.at(q+s_*uu,t_*vv)]);pn+=float(np.clip(gg-yy-.8,0,None).sum())*5
          pn+=sum(max(0,abs(float(E.h(q+u))-g0-7)-7)*8 for u in(-235,235))+max(0,float(E.h(q))-g0-9)*8
          c.append((pn+r[0][0]*90+r[1][0]*90+r[0][1]+r[1][1]+abs(q-q0)*.02+k*2500*(k>1/400),q,r,k))
      s=min(c,key=lambda x:x[0]);IC.append(dict(x=xi,n=n,q=float(s[1]),r=s[2]));print(n,round(s[1]),np.round(E.at(s[1])),s[2],'R',round(1/max(s[3],1e-5)))
  return IC
IC=ics(E,ICT,0)
import chuo2 as C2
from vdp import eprof
from pline import pline
E2=Path(pline(C2.PI,5.),'中央自動車道',WE,'exp')
def elb2(p): return [(a-3,b+3,y1+10.3) for a,b,y,y0,y1 in railx(p,WE+1.5,'c')+railx(p,WE+2.,'s')]
_e=E2.env();eprof(E2,_e+.3,elb2(E2),[]);print('中央道',round(E2.L),'トンネル',[(round(a),round(b-a),round(c)) for a,b,c in E2.tun],'最高',E2.y.max().round(1),'高架最大',(E2.y-E2.gc).max().round(1),'勾配',np.abs(np.gradient(E2.y,E2.d)).max().round(3))
XP=[E,E2];IC+=ics(E2,C2.ICT,1)
if __name__=='__main__':
    pass
