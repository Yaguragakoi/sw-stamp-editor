from rl import *;from plib import *
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
plt.rcParams['font.family']='Noto Sans CJK JP'
def line(PI,step=5.):
    """折れ点(x,z,半径) → 5 m おきの点"""
    P=[np.array(p[:2],float) for p in PI];n=len(P);R=[p[2] if len(p)>2 else 0 for p in PI];A=[0]*n;L=[np.hypot(*(P[i+1]-P[i])) for i in range(n-1)]
    for i in range(1,n-1): u=P[i]-P[i-1];v=P[i+1]-P[i];A[i]=abs(math.atan2(u[0]*v[1]-u[1]*v[0],u@v))
    T=[R[i]*math.tan(A[i]/2) for i in range(n)]
    for it in range(6):
        for i in range(n-1):
            s=T[i]+T[i+1]
            if s>L[i]*.985: k=L[i]*.985/s;T[i]*=k;T[i+1]*=k
    out=[P[0]];rep=[]
    for i in range(1,n-1):
        if A[i]<1e-4: continue
        r=T[i]/math.tan(A[i]/2);(r<R[i]-1) and rep.append((PI[i][:2],R[i],round(r)));u=(P[i]-P[i-1])/L[i-1];v=(P[i+1]-P[i])/L[i];s=1 if u[0]*v[1]-u[1]*v[0]>0 else -1;m=np.array([-u[1],u[0]])*s;a=P[i]-u*T[i];c=a+m*r
        for k in range(max(2,int(A[i]*r/2)+1)+1): t=A[i]*k/max(2,int(A[i]*r/2)+1);out.append(c-m*r*math.cos(t)+u*r*math.sin(t))
    out.append(P[-1]);O=np.array(out);O=O[np.r_[True,np.hypot(*np.diff(O,axis=0).T)>.01]];d=np.r_[0,np.cumsum(np.hypot(*np.diff(O,axis=0).T))];q=np.linspace(0,d[-1],int(round(d[-1]/step))+1);return np.c_[np.interp(q,d,O[:,0]),np.interp(q,d,O[:,1])],rep
PE=[(23925,5152),(23967,5194,90),(23921,5305,90),(23250,5305,400),(23050,5410,400),(22640,5420,500),(22330,5548,400),(22060,5548,400),(21880,5480,400),(21560,5480,500),(21080,5505,400),(20840,5600,350),(20580,5630,350),(20330,5730,400),(20080,5812,350),(19880,5800,350),(19570,5945,300),(19420,6200,350),(19285,6400,350),(19290,6530,120),(19120,6575,140),(18860,6485,250),(18580,6640,350),(18340,6735,300),(18190,6880,250),(18130,7060,350),(18020,7290,350),(18000,7480,300),(18035,7600,200),(17960,7800,300),(17800,8000,400),(17540,8430,500),(17338,8985,400),(17298,9200,700),(17278,9415,150),(17172,9528,170),(17020,9550,240),(16890,9650,260),(16780,9850,300),(16712,10040,300),(16745,10170)]
PW=[(16745,10170),(16712,10040,300),(16640,9870,200),(16400,9740,300),(16150,9520,350),(15950,9390,350),(15800,9300,300),(15640,9150,300),(15400,8990,300),(15200,8890,300),(15060,8760,250),(14990,8450,350),(14985,8210,150),(14820,8085,220),(14570,8030,220),(14370,7730,250),(14180,7650,200),(13980,7700,140),(13880,7510,250),(13690,7345,200),(13500,7375,350),(13250,7235,300),(13050,7155,400),(12800,7165,400),(12450,7000,450),(12000,7020,600),(11740,7030,180),(11620,6860,220),(11350,6745,300),(11150,6770,300),(10960,6880,300),(10440,6880,110),(10350,6700)]
PN=[(16712,10040),(16745,10170,300),(16945,10480,300),(16880,10720,350),(16880,11020,250),(17010,11190,250),(17300,11310,350),(17530,11430,400),(17900,11580,250),(18010,11790,200),(18200,11930,350),(18450,12130,500),(18720,12385)]
def prof(p,fix=[],lb=[],gm=.034,R=1500.,win=900.):
    p.g=hgt(p.l);a=hgt(p.l+p.n*5);b=hgt(p.l-p.n*5);p.e=np.maximum(p.g,np.maximum(a,b));e=np.maximum(p.e,2.6);tprof(p,e+.4,e+.6,fix,lb,gm,R,win,7.);return p
def show(PS,out):
    f,ax=plt.subplots(len(PS),1,figsize=(27,6*len(PS)));ax=np.atleast_1d(ax)
    for x,(p,F) in zip(ax,PS):
        x.fill_between(p.d,-5,p.g,color='#9a8');x.plot(p.d,p.y,'r',lw=2);x.set_ylim(-5,130);x.set_xlim(0,p.L);x.set_xticks(np.arange(0,p.L,200));x.tick_params(axis='x',rotation=90,labelsize=7);x.grid(alpha=.4)
        for q in np.arange(0,p.L,200): a=p.at(q);x.text(q,112,f'{a[0]:.0f},{a[1]:.0f}',fontsize=7,rotation=60)
        for a,b,y in F: x.axvspan(a,b,color='y',alpha=.4)
    plt.tight_layout();plt.savefig(out,dpi=58);plt.close()
def stq(p,x,z,L=110.): q=float(p.d[np.hypot(*(p.l-[x,z]).T).argmin()]);return q-L/2,q+L/2
if __name__=='__main__':
    Q=[]
    for n,PI,F in (('E',PE,[(23500,5305,5.6),(17395,9330,31.)]),('W',PW,[]),('N',PN,[])):
        l,rep=line(PI);print(n,len(l)*5,'縮めた',rep);p=Path(l,n,5,'rail');fx=[(*stq(p,x,z),y) for x,z,y in F]
        lb=[(p.L-140,p.L,66.)] if n=='E' else [];prof(p,fx,lb);print('トンネル',[(round(a),round(b-a),round(c)) for a,b,c in p.tun],'無理',round(p.bad,2),'高架最大',(p.y-p.g).max().round(1));Q.append((p,fx))
    show(Q,'p.png');pickle.dump([q[0] for q in Q],open('r2.pkl','wb'))
    import ov as O;O.big=lambda:(np.where(NA,np.nan,h),0);S0=np.load('S.npy')
    O.ov(17000,24500,4500,10000,'e.png',w=27,dpi=60,lines=[(q[0].l,'m-') for q in Q],S=S0);O.ov(9500,18900,6000,12800,'w.png',w=26,dpi=60,lines=[(q[0].l,'m-') for q in Q],S=S0)
