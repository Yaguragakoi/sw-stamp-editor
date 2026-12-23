import numpy as np
from scipy.ndimage import uniform_filter1d as uf
def vdp(d,g,flat=[],lb=[],ub=[],start=None,end=None,G0=.011,K=3,st=10.,turn=.35,tun=5.,deep=8.5,ym=150.,via=.25,hold=[]):
    """d,g: 5 m おきの距離と地面。flat:[(a,b,y or None)] 水平にする区間。lb/ub:[(a,b,y)]"""
    n=int(d[-1]/st)+1;q=np.arange(n)*st;gg=np.interp(q,d,g);dy=G0*st;N=int(ym/dy);Y=np.arange(N)*dy;nk=2*K+1;INF=1e9
    def cost(i):
        a=gg[i]-Y;c=np.where(a<-.6,via*(-a-.6)+np.where(a<-6,.6+.12*(-a-6),0),np.where(a<1.5,.25*np.abs(a+.3),np.where(a<deep,.6+1.1*(a-1.5),tun+np.where(a<deep+2,1.,0))))
        c=np.where(Y<2.8,c+30*(2.8-Y),c)
        for x,z,y in lb:
            if x<=q[i]<=z: c=np.where(Y<y,c+60*(y-Y)+30,c)
        for x,z,y in ub:
            if x<=q[i]<=z: c=np.where(Y>y,c+60*(Y-y)+30,c)
        for x,z,y in flat:
            if x<=q[i]<=z and y is not None: c=c+400*np.abs(Y-y)
        return c
    fl=np.zeros(n,bool)
    for x,z,_ in flat: fl|=(q>=x)&(q<=z)
    D=np.full((nk,N),INF);D[:]=cost(0)
    if start is not None: D+=400*np.abs(Y-start)
    BK=np.zeros((n,nk,N),np.int8)
    for i in range(1,n):
        E=np.full((nk,N),INF);c=cost(i)
        for k in range(nk):
            if fl[i] and k!=K: continue
            best=D[k].copy();b=np.zeros(N,np.int8)
            for m in(-1,1):
                if 0<=k+m<nk: v=D[k+m]+turn;u=v<best;best[u]=v[u];b[u]=m
            s=k-K;r=np.full(N,INF);rb=np.zeros(N,np.int8)
            if s>=0: r[s:]=best[:N-s];rb[s:]=b[:N-s]
            else: r[:s]=best[-s:];rb[:s]=b[-s:]
            E[k]=r+c;BK[i,k]=rb
        D=E
    if end is not None: D=D+400*np.abs(Y-end)
    k,j=np.unravel_index(D.argmin(),D.shape);tot=D[k,j];o=[Y[j]]
    for i in range(n-1,0,-1): m=BK[i,k,j];j=j-(k-K);k=k+m;o.append(Y[j])
    y=np.array(o[::-1]);y=np.interp(d,q,y);y2=uf(uf(y,7,mode='nearest'),7,mode='nearest')
    for x,z,_ in flat: w=(d>=x)&(d<=z);y2[w]=np.median(y[w]);
    return y2,tot

def eprof(s,e,lb,fix,G0=.016):
    """高速道路の縦断：尾根はトンネル、谷は橋"""
    y,c=vdp(s.d,e,flat=[(a,b,y) for a,b,y in fix],lb=lb,G0=G0,K=3,turn=.6,tun=7.,deep=9.,via=.3,ym=170.);s.y=uf(uf(y,9,mode='nearest'),9,mode='nearest')
    for a,b,v in fix: w=(s.d>=a)&(s.d<=b);k=v-s.y[w].mean();s.y=s.y+k*np.exp(-(np.maximum(0,np.maximum(a-s.d,s.d-b))/40)**2);s.y[w]=v
    s.bad=0.;s.tun=[];d=e-s.y;i=np.where(d>.12)[0]
    for g in (np.split(i,np.where(np.diff(i)>1)[0]+1) if len(i) else []):
        if d[g].max()>8.5:   # 浅い両端（土かぶり 4 m 未満）は切り通しにする
            k=g[(s.gc-s.y)[g]>7.2]
            for k in np.split(k,np.where(np.diff(k)>7)[0]+1) if len(k) else []:
                if len(k)>=4: s.tun.append((float(s.d[k[0]]),float(s.d[k[-1]]),float(d[k].max())))
    # 短すぎる筒はつなげる・捨てる
    r=[]
    for t in s.tun:
        if r and t[0]-r[-1][1]<25: r[-1]=(r[-1][0],t[1],max(r[-1][2],t[2]))
        else: r.append(t)
    s.tun=[t for t in r if t[1]-t[0]>30];return s

def rprof(s,e,lb,fix,gm=.1):
    """一般道の縦断（山道用）：トンネル・橋・切り通しを費用で選ぶ"""
    y,c=vdp(s.d,e,flat=[(a-3,b+3,y) for a,b,y in fix],lb=lb,G0=gm/3,K=3,st=5.,turn=.12,tun=5.5,deep=8.5,via=.22,ym=160.)
    s.y=uf(uf(y,5,mode='nearest'),5,mode='nearest')
    for a,b,v_ in fix:
        w=(s.d>=a-.1)&(s.d<=b+.1);k=v_-s.y[w].mean() if w.any() else 0;s.y=s.y+k*np.exp(-(np.maximum(0,np.maximum(a-s.d,s.d-b))/22)**2);s.y[w]=v_
    s.bad=0.;s.tun=[];d=e-s.y;i=np.where(d>.12)[0]
    for g in (np.split(i,np.where(np.diff(i)>1)[0]+1) if len(i) else []):
        if d[g].max()>8.5:
            k=g[(s.gc-s.y)[g]>7.2]
            for k in np.split(k,np.where(np.diff(k)>7)[0]+1) if len(k) else []:
                if len(k)>=4: s.tun.append((float(s.d[k[0]]),float(s.d[k[-1]]),float(d[k].max())))
    s.tun=[t for t in s.tun if t[1]-t[0]>24]
    return s
