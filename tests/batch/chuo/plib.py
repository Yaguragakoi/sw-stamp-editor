from net import *
from scipy.optimize import linprog
import scipy.sparse as sp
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
