# 縦断を決める動的計画：高さ×勾配。トンネル・切り通し・高架の費用を比べる
from r2 import *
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
def tunnels(p,deep=8.5):
    a=p.e-p.y;i=np.where(a>.3)[0];r=[]
    for g in np.split(i,np.where(np.diff(i)>1)[0]+1) if len(i) else []:
        if a[g].max()>deep: r.append((float(p.d[g[0]]),float(p.d[g[-1]]),float(a[g].max())))
    return r
def ground(p,w=5): p.g=hgt(p.l);p.e=np.maximum(p.g,np.maximum(hgt(p.l+p.n*w),hgt(p.l-p.n*w)));return p
YS=66.5
STA=dict(E=[('新宿',23500,5305,None),('八王子',21700,5480,None),('大月',20080,5812,None),('甲府',18560,6652,None),('小淵沢',17860,7925,None),('上諏訪',17395,9310,31.),('塩尻',16729,10105,YS)],W=[('塩尻',16729,10105,YS),('木曽福島',15120,8810,None),('中津川',13580,7360,None),('多治見',11850,7024,None)],N=[('塩尻',16729,10105,YS),('松本',16945,10440,None),('長野',18640,12310,None)])
if __name__=='__main__':
    Q=[]
    for n,PI in(('E',PE),('W',PW),('N',PN)):
        l,rep=line(PI);p=ground(Path(l,n,5,'rail'));fx=[(*stq(p,x,z,130.),y) for _,x,z,y in STA[n]]
        if n=='E': p0=dict(start=4.,flat=fx+[(0,30,4.)])
        elif n=='W': p0=dict(start=YS,end=4.,flat=fx+[(p.L-30,p.L,4.)],lb=[],)
        else: p0=dict(start=YS,flat=fx)
        p.y,c=vdp(p.d,p.e,**p0);p.fx=fx;print(n,round(p.L),'費用',round(c),'駅',[(s[0],round(float(p.h((a+b)/2)),1),round(float(np.median(p.g[(p.d>a)&(p.d<b)])),1),round(float(np.ptp(p.g[(p.d>a)&(p.d<b)])),1)) for s,(a,b,_) in zip(STA[n],fx)]);print('  トンネル',[(round(a),round(b-a),round(c)) for a,b,c in tunnels(p)],'高架最大',(p.y-p.g).max().round(1),'勾配',np.abs(np.gradient(p.y,p.d)).max().round(4));Q.append((p,[f[:2]+(0,) for f in fx]))
    show(Q,'p.png');pickle.dump([q[0] for q in Q],open('r2.pkl','wb'))
