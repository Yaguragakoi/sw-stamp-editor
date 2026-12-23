from fin import *
XP,IC,RO=pickle.load(open('net0.pkl','rb'));E,E2=XP
# ---- 本線の縦断 ----
print('--- 本線');dodgeE=0
e=E.env();e=np.where(E.gc<1.,np.maximum(e,5.),e);lb=[(AK[0]-30,AK[1]+30,26.)];E.y0=None
for a,b,y,y0,y1 in railx(E,WE+1.5,'c')+railx(E,WE+2.,'s'):
    g=float(np.median(G(E.at(np.linspace(a,b,5)))))
    lb.append((a-3,b+3,y1+10.3));print('線路を越える',round(a),np.round(E.at((a+b)/2)),'レール',round(y1,1),'地面',round(g,1))
for r in RO:
    for a,b,q in crossp(E,r,WE+WL+1):
        if r.end is not None and r.xi==0: continue
        ys=r.h(np.linspace(max(0,q-12),min(r.L,q+12),9)).max();lb.append((a-2,b+2,ys+6.7))
        if not r.ic: print('一般道を越える',r.name,round(a))
fix=[]
for r in RO:
    if r.end is not None and r.xi==0: fix.append((0,6,float(r.h(r.L))) if r.end==0 else (E.L-6,E.L,float(r.h(r.L))))
tprof(E,e,e+1.0,fix,lb,.055,1500.,1500.);print('本線トンネル',[(round(a),round(b-a),round(c)) for a,b,c in E.tun]);print('本線 無理',round(E.bad,2),'最高',E.y.max().round(1),'最大勾配',np.abs(np.gradient(E.y,E.d)).max().round(3),'高架の長さ',round(((E.y-E.gc)>3.6).sum()*5))
# ---- ランプ ----
e=E2.env();e=np.where(E2.gc<1.,np.maximum(e,5.),e);lb=[(a-3,b+3,y1+10.3) for a,b,y,y0,y1 in railx(E2,WE+1.5,'c')+railx(E2,WE+2.,'s')];fix=[]
for r in RO:
    if r.end is not None and r.xi==1: fix.append((0,6,float(r.h(r.L))) if r.end==0 else (E2.L-6,E2.L,float(r.h(r.L))));continue
    for a,b,q in crossp(E2,r,WE+WL+1): lb.append((a-2,b+2,float(r.h(np.linspace(max(0,q-12),min(r.L,q+12),9)).max())+6.7))
from vdp import eprof
eprof(E2,e+.3,lb,fix);print('中央道 トンネル',[(round(a),round(b-a),round(c)) for a,b,c in E2.tun],'最高',E2.y.max().round(1),'高架最大',(E2.y-E2.gc).max().round(1),'勾配',np.abs(np.gradient(E2.y,E2.d)).max().round(3),'高架の長さ',round(((E2.y-E2.gc)>3.6).sum()*5))
RM=[];E.gap=[];E2.gap=[]
def ss(x): x=np.clip(x,0,1);return x*x*(3-2*x)
for c in IC:
    r=c.get('road')
    r=next(o for o in RO if o.ic==c['n']) if any(o.ic==c['n'] for o in RO) else None
    if r is None: print('道のない IC',c['n']);c['road']=None;continue
    E=XP[c['x']];c['road']=r;q0=c['q'];sc=c['sc']={'大井松田':.6,'豊川':.75,'中津川':.98,'諏訪':.98,'韮崎':.98}.get(c['n'],1.)
    for sd in(1,-1):
        # 一般道が v=sd*40 を通る点
        for di in(1,-1):   # di：本線の進む向きに対して、手前(−1)か先(+1)
            u=np.arange(265*sc,WL-.01,-4.);u=np.r_[u,WL-.6] if u[-1]>WL else u;w=np.minimum(WR,WR*(265-u/sc)/36+.02);v=(WE+w)+(40-WE-WR)*ss((200-u/sc)/125);P=E.at(q0+di*u,sd*v);p=Path(P,f"{c['n']}ランプ",WR,'ramp');p.w=w;p.sep=np.abs(v)-w-WE;p.sd=sd;p.di=di;p.ic=c['n'];p.q0=q0;p.xi=c['x']
            e=p.env();yE=E.h(q0+di*u);K=cKDTree(r.at(np.arange(0,r.L,.5)));_,i=K.query(P[-1]);yl=float(r.h(i*.5));m=p.sep<.7;e=np.where(m,-20,e);j=int(m.sum())
            e[p.d>p.L-8]=np.minimum(e[p.d>p.L-8],yl);tprof(p,e,np.maximum(e,yE+(yl-yE)*ss((p.d-p.d[j-1])/(p.L-p.d[j-1]))),[(0,p.d[j-1],lambda q,f=(p.d.copy(),yE.copy()):np.interp(q,*f)),(p.L-3.,p.L,yl-.03)],[],.085 if sc==1 else .11,350.*sc**2,160.,4.)
            p.tun=[(a_,min(b_,p.L-34.),c_) for a_,b_,c_ in p.tun if min(b_,p.L-34.)-a_>20]   # 出口のすぐ前に坑口を置かない
            p.merge=j;p.rq=i*.5;p.rs=1 if (r.at(p.rq,1.)-r.at(p.rq))@(P[-2]-P[-1])>0 else -1;r.gap.append((p.rq,p.rs,WR+4.5));RM.append(p);_a,_b=float(u[0])+3,float(u[min(j,len(u)-1)]);E.gap.append((q0+di*(_a+_b)/2,sd,(_a-_b)/2))
            if p.bad>.15: print('! ランプ',c['n'],sd,di,round(p.bad,2),'高さ',round(float(yE[0]),1),'→',round(yl,1))
# ---- 淡路島のループ ----
E=XP[0];t=E.t[-1];n=E.n[-1];A=np.linspace(math.radians(152),math.radians(-152),40);U=[(0,4.75),(4,4.75),(8,4.8),(24,8)]+[(92+46*math.cos(a),46*math.sin(a)) for a in A]+[(24,-8),(8,-4.8),(4,-4.75),(0,-4.75)]
P=np.array([E.l[-1]+t*u+n*v for u,v in U]);dd=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];s=np.linspace(0,dd[-1],int(dd[-1]/4)+1);l=np.c_[np.interp(s,dd,P[:,0]),np.interp(s,dd,P[:,1])];l,R=smooth(l,3,3,30.);LO=Path(l,'淡路ループ',4.2,'loop');LO.c=E.l[-1]+t*92
e=LO.env();yL=float(E.y[-1]);tprof(LO,e,e+.4,[(0,3,yL),(LO.L-3,LO.L,yL)],[],.07,400.,200.);print('ループ R',round(R),'高さ',LO.y.min().round(1),LO.y.max().round(1),'トンネル',LO.tun,'無理',round(LO.bad,2),'中心',LO.c.round())
pickle.dump((E,IC,RO,[E2]+RM,LO,AK),open('net.pkl','wb'));print('ランプ',len(RM))
