# 駅前：広場（ロータリー・歩道・バス停・街灯・木）と、向かいの店・裏の家。地形は変えず、台を置いて高さを合わせる
import sys,os,re,json,math,collections
sys.path[:0]=['/home/claude/yk','/home/claude/models']
import numpy as np
OUTD=sys.argv[1]
src=open('/home/claude/coast2/dress.py').read()
pre=src[:src.index('# ---- 灯台 ----')].replace("OUT=sys.argv[1];","").replace("default_rng(7)","default_rng(21)")
exec(pre)   # よける物・部品
ras=src[src.index('def raster('):src.index('HM={}')];exec(ras)
sys.path.append('/home/claude/shin')
import sgen as _g   # 高架駅の下は空けておく
_q=_g.stpts()
_dq=[_g.at(q,o)[:2] for q in np.arange(560,830,5) for o in range(-76,-28,7)];KR=cKDTree(np.concatenate([rp,np.array(_q),np.array(_dq)]))
import shore;shore.OUT='/home/claude/out4/'
HM={}
def ht(p):
    k=(2+int(p[0]//1000),3+int(p[1]//1000))
    if k not in HM:
        T=[];C=[]
        for q in shore.ref(*k): t,c=shore.load(q);T.append(t);C.append(c)
        HM[k]=raster(np.concatenate(T),np.concatenate(C)[:,0])
    H,K=HM[k];i=int((p[0]%1000)/2.5);j=int((p[1]%1000)/2.5);v=H[j,i];return (-9 if np.isnan(v) else float(v)),K[j,i]
TW={k:{a:np.array(v).reshape(-1,3,3) if a!='C' else np.array(v,np.uint8).reshape(-1,3,3) for a,v in d.items()} for k,d in json.load(open('town.json')).items()}
SZ={k:(d['S'][:,:,0].min(),d['S'][:,:,0].max(),d['S'][:,:,2].min(),d['S'][:,:,2].max()) for k,d in TW.items()}
E=json.load(open('exits.json'))+json.load(open('/home/claude/shin/exits_shin.json'));ST=collections.OrderedDict()
for e in E: ST.setdefault(e['name'],[]).append(e)
BIG={'新宿','大宮','大宮新幹線','宇都宮','新横浜','新大阪','東京新幹線','名古屋新幹線','京都新幹線','東京','横浜','名古屋','大阪','京都'};MID={'八王子','高崎','高崎新幹線','小山','小山新幹線','宇都宮新幹線','長野新幹線','熊谷','上田新幹線','日光','軽井沢新幹線','甲府','上諏訪','塩尻','松本','長野','中津川','多治見','静岡新幹線','小田原新幹線','大船','横須賀','静岡','浜松','小田原','岐阜','豊橋','沼津','逗子','鎌倉','伊東','熱海'}
rail=lambda p:KR.query(p)[0]
SOUP={}
_US=collections.defaultdict(list)   # もう物を置いた所（6 m の升目）
def use(P_):
    for p in P_: _US[int(p[0]//6),int(p[1]//6)].append((p[0],p[1]))
def taken(p,r=3.):
    a,b=int(p[0]//6),int(p[1]//6)
    return any(math.hypot(q[0]-p[0],q[1]-p[1])<r for i in(-1,0,1) for j in(-1,0,1) for q in _US.get((a+i,b+j),()))
class Site:
    def __init__(s,e,u0,v0): s.o=np.array(e['o']);s.d=np.array([s.o[1],-s.o[0]]);s.c=np.array([e['p'][0],e['p'][2]])+s.d*u0+s.o*v0
    def w(s,u,v): return s.c+s.d*u+s.o*v
def rng_h(S,u0,u1,v0,v1,st=4):
    H=[];ok=True
    for u in np.arange(u0,u1+.1,st):
        for v in np.arange(v0,v1+.1,st):
            p=S.w(u,v);h,c=ht(p);H.append(h)
            if taken(p,4.) or h<1.2 or max(int(c[0]),int(c[1]),int(c[2]))-min(int(c[0]),int(c[1]),int(c[2]))<14 or rail(p)<6.5: ok=False
    return min(H),max(H),ok and KP.query(S.w((u0+u1)/2,(v0+v1)/2))[0]>60
def tile(p): return 2+int(p[0]//1000),3+int(p[1]//1000)
AS=(74,76,80);WK=(168,166,158);CB=(196,194,188);WL=(232,232,226)
class Local:
    """敷地の座標 (u,v,y) で作って、最後に世界へ"""
    def __init__(s,S): s.S=S;s.V=geo.Soup();s.P=geo.Soup()
    def box(s,u0,u1,v0,v1,y0,y1,c,hit=True,faces='tnsew',top=None):
        geo.box(s.V,u0,u1,y0,y1,v0,v1,c,faces,top)
        if hit: geo.box(s.P,u0,u1,y0,y1,v0,v1,c)
    def flat(s,q,y,c): s.V.quad(*[(u,y,v) for u,v in q],c,(0,1,0))
    def put(s,V,P):
        S=s.S
        for A,B in ((s.V,V),(s.P,P)):
            for t,c in zip(A.P,A.C):
                q=np.c_[S.c[0]+S.d[0]*t[:,0]+S.o[0]*t[:,2],t[:,1],S.c[1]+S.d[1]*t[:,0]+S.o[1]*t[:,2]];B.P.append(q);B.C.append(c)   # d×o は右手 → 回転だけ（裏返らない）
def soup(k): return SOUP.setdefault(k,(geo.Soup(),geo.Soup(),[]))
def building(n,S,u,v,y,face,V,P):
    x0_,x1_,z0_,z1_=SZ[n];ez_=S.o*face;ex_=np.array([ez_[1],-ez_[0]]);c_=S.w(u,v);use([c_+ex_*a_+ez_*b_ for a_ in np.arange(x0_+.6,x1_,2.4) for b_ in np.arange(z0_+.6,z1_,2.4)])
    ez=S.o*face;ex=np.array([ez[1],-ez[0]]);c=S.w(u,v)
    for a,B,col in (('S',V,TW[n]['C']),('P',P,None)):
        for i,t in enumerate(TW[n][a]):
            q=np.c_[c[0]+ex[0]*t[:,0]+ez[0]*t[:,2],t[:,1]+y,c[1]+ex[1]*t[:,0]+ez[1]*t[:,2]];B.P.append(q);B.C.append(tuple(int(k) for k in col[i,0]) if col is not None else (100,)*3)
def tree(L,u,v,y,h=5.):
    g=rng.uniform(.9,1.1);L.box(u-.13,u+.13,v-.13,v+.13,y,y+h*.5,(98,78,58),False)
    q=IV*rng.uniform(.8,1.15,(12,1))*[h*.3,h*.34,h*.3]+[u,y+h*.68,v]
    for f in IF: m=q[list(f)].mean(0);k=.78+.3*(m[1]-y)/h;L.V.tri(*q[list(f)],tuple(int(x*g*k) for x in (92,128,66)),m-[u,y+h*.68,v])
def lamp(L,u,v,y,LT):
    L.box(u-.07,u+.07,v-.07,v+.07,y,y+5.2,(96,100,106),False);L.box(u-.5,u+.5,v-.13,v+.13,y+5.2,y+5.34,(70,74,80),False);L.box(u-.45,u+.45,v-.1,v+.1,y+5.15,y+5.2,(250,248,225),False,faces='tbnsew');w=L.S.w(u,v);LT.append((w[0],y+4.9,w[1]))
VC=27.2;HWS=4.0   # 駅前通りの車道の真ん中と半幅（一般道と同じ 8 m）
def ends(S,b,a,T):
    """駅前通りの両端：道路がつながる 'J'／別の道が横切る ('X',u,高さ)／何もない 'E'"""
    R=[]
    for sg in(-1,1):
        p=S.w(sg*b,VC);r='E'
        if len(EPT) and np.hypot(*(EPT-p).T).min()<7: r='J'
        elif KRS is not None:
            for u in np.arange(a-4,b+9,.5):
                Q=np.array([S.w(sg*u,v) for v in np.arange(VC-HWS,VC+HWS+.1,1.)]);d,k=KRS.query(Q)
                if d.min()<.55: r=('X',float(u),float(RSY[k[d.argmin()]]));break
        R.append(r)
    return R
def arc(L,cu,cv,r,a0,a1,y,c,h=.14,n=6):
    """歩道の角：四分円の外側を埋める（cu,cv は円の中心、角は中心から見て a0〜a1）"""
    A=np.linspace(a0,a1,n+1);P=[(cu+r*math.cos(t),cv+r*math.sin(t)) for t in A];am=(a0+a1)/2;k=(cu+r*(1 if math.cos(am)>0 else -1),cv+r*(1 if math.sin(am)>0 else -1))
    for p,q in zip(P[:-1],P[1:]):
        for S_ in(L.V,L.P): S_.tri((k[0],y+h,k[1]),(p[0],y+h,p[1]),(q[0],y+h,q[1]),WK,(0,1,0));S_.quad((p[0],y-.05,p[1]),(q[0],y-.05,q[1]),(q[0],y+h,q[1]),(p[0],y+h,p[1]),CB,(cu-p[0],0,cv-p[1]))
def slope(L,u0,u1,v0,v1,y0,y1,yb,c,side):
    """傾いた板（u0 で y0、u1 で y1）"""
    P=[(u0,y0,v0),(u1,y1,v0),(u1,y1,v1),(u0,y0,v1)]
    for S_ in(L.V,L.P):
        S_.quad(*P,c,(0,1,0))
        for v,w in((v0,-1),(v1,1)): S_.quad((u0,y0,v),(u1,y1,v),(u1,yb,v),(u0,yb,v),side,(0,0,w))
        S_.quad((u1,y1,v0),(u1,y1,v1),(u1,yb,v1),(u1,yb,v0),side,(1 if u1>u0 else -1,0,0))
def plaza(L,T,big,LT,foot,E=('J','J')):
    a=24 if big else 19;b=46 if big else 34;d=22;y=T;yb=T-4;s=.14;SD=(150,148,142);i0,i1=VC-HWS,VC+HWS;o1=33.2;B=[b,b]
    for k,e in enumerate(E):
        if isinstance(e,tuple): B[k]=max(a+.2,min(b,e[1]-min(14.,max(4.,abs(T-e[2])/.09))))
    L.box(-a,a,0,d,yb,y,SD,top=AS);L.box(-B[0],B[1],d,o1,yb,y,SD,top=AS)
    # 横切る道へのすりつけ
    for k,(e,sg) in enumerate(zip(E,(-1,1))):
        if not isinstance(e,tuple) or e[1]<B[k]+.5: continue
        slope(L,sg*B[k],sg*(e[1]+.35),i0,i1,y,e[2]+.0,yb,AS,SD)
        for v0,v1 in((d,i0),(i1,o1)): slope(L,sg*B[k],sg*(e[1]-1.2),v0,v1,y+s,e[2]+.1,yb,WK,CB)
        for v0,v1 in((VC+.15,VC+HWS-.3),) if sg>0 else ((VC-HWS+.3,VC-.15),):
            f=lambda q:y+(e[2]-y)*(q-B[k])/(e[1]+.35-B[k])+.03;L.V.quad(*[(sg*q,f(q),v) for q,v in((e[1]-1.7,v0),(e[1]-1.3,v0),(e[1]-1.3,v1),(e[1]-1.7,v1))],WL,(0,1,0))
    # 歩道：駅側・両わき・通りの両側
    OP=8.4;w=2.6;x0=a-w-OP   # 出入口の幅、出入口の内側の端
    L.box(-a,a,0,4.2,y-.1,y+s,CB,top=WK);L.box(-a,-a+w,4.2,i0,y-.1,y+s,CB,top=WK);L.box(a-w,a,4.2,i0,y-.1,y+s,CB,top=WK)
    L.box(-B[0],B[1],i1,o1,y-.1,y+s,CB,top=WK)
    for q,Bk in ((-1,B[0]),(1,B[1])):
        if Bk>a+.3: L.box(min(q*a,q*Bk),max(q*a,q*Bk),d,i0,y-.1,y+s,CB,top=WK)
    L.box(-x0,x0,19.4,i0,y-.1,y+s,CB,top=WK)                               # 広場と通りの間の歩道
    L.box(-x0+2.2,x0-2.2,20.0,21.2,y+s,y+.55,(150,128,104),top=(92,132,70))  # 植え込み
    for u in np.arange(-x0+4,x0-3.9,(2*x0-8)/max(1,round((2*x0-8)/5.5))): tree(L,u,20.6,y+.5,rng.uniform(3.6,4.8))
    for sg in(-1,1):   # 角を丸める
        for cu,m in((sg*(a-w-2.6),1),(sg*(x0+2.6),-1)):
            r=2.6;out=sg*m   # 角の向き（u 方向）
            arc(L,cu,4.2+r,r,*( (-math.pi/2,0) if out>0 else (math.pi,math.pi*1.5)),y,WK) if m>0 else None
    # 横断歩道（歩道の並びにそろえる）
    for sg in(-1,1):
        n=int((OP-1.0)/.9);u0=sg*(x0+OP/2)-n*.9/2+.2
        for k in range(n): L.flat([(u0+k*.9,19.8),(u0+k*.9+.46,19.8),(u0+k*.9+.46,22.4),(u0+k*.9,22.4)],y+.02,WL)
        v0,v1=(17.9,18.3);q0,q1=(x0+.3,x0+OP/2-.15) if sg<0 else (x0+.3,x0+OP-.3)
        if sg<0: L.flat([(-x0-OP+.4,v0),(-x0-.4,v0),(-x0-.4,v1),(-x0-OP+.4,v1)],y+.02,WL)   # 出口の停止線
    # 島とまわる車線
    n=24;ru,rv=(8.6,2.7) if big else (6.6,2.5);cv=11.4;ring=[(math.cos(k*2*math.pi/n)*ru,cv+math.sin(k*2*math.pi/n)*rv) for k in range(n)]
    for k in range(n):
        p,q=ring[k],ring[(k+1)%n]
        for S_,c in((L.V,(104,134,74)),(L.P,CB)): S_.quad((p[0],y,p[1]),(q[0],y,q[1]),(q[0],y+.26,q[1]),(p[0],y+.26,p[1]),CB,((p[0]+q[0]),0,(p[1]+q[1]-2*cv)));S_.tri((0,y+.26,cv),(p[0],y+.26,p[1]),(q[0],y+.26,q[1]),c,(0,1,0))
        f=lambda z,e:(z[0]*(1+e/ru),cv+(z[1]-cv)*(1+e/rv));L.flat([f(p,.35),f(q,.35),f(q,.5),f(p,.5)],y+.02,WL)
    for u in (-ru*.55,0,ru*.55): tree(L,u,cv+rng.uniform(-.3,.3),y+.24,rng.uniform(4.5,6.5))
    def arrow(u,v,du,dv):
        n_=(-dv,du);A=lambda s_,t_:(u+du*s_+n_[0]*t_,v+dv*s_+n_[1]*t_);L.flat([A(-1.3,-.12),A(.3,-.12),A(.3,.12),A(-1.3,.12)],y+.02,WL);L.V.tri(*[(p[0],y+.02,p[1]) for p in(A(.3,-.5),A(1.3,0),A(.3,.5))],WL,(0,1,0))
    # 左側通行のロータリー：右まわり（向きは座標の手なりで決まる）
    ac=ru+3.4
    arrow(0,cv+rv+2.0,TURN,0);arrow(0,cv-rv-2.0,-TURN,0);arrow(-ac,cv,0,TURN*1.);arrow(ac,cv,0,-TURN*1.)
    # バス・タクシー乗り場の枠（駅側の歩道にそって）
    for u0,u1,c in((-a+8.5,-a+17.5,(236,206,84)),(a-15.5,a-6.5,WL)):
        for q in((u0,u1,4.3,4.42),(u0,u1,6.75,6.87),(u0,u0+.12,4.42,6.75),(u1-.12,u1,4.42,6.75)): L.flat([(q[0],q[2]),(q[1],q[2]),(q[1],q[3]),(q[0],q[3])],y+.02,c)
    # 通りの線：中央線・外側線
    for q in np.arange(-B[0]+1,B[1]-3,5):
        if abs(q+1.3)>x0+OP+1 or abs(q+1.3)<x0-1: L.flat([(q,VC-.07),(q+2.6,VC-.07),(q+2.6,VC+.07),(q,VC+.07)],y+.02,WL)
    L.flat([(-B[0],i1-.62),(B[1],i1-.62),(B[1],i1-.48),(-B[0],i1-.48)],y+.02,WL)
    for q0,q1 in((-B[0],-(a-w)+.0),(-x0,x0),(a-w,B[1])):
        if q1>q0+1: L.flat([(q0,i0+.48),(q1,i0+.48),(q1,i0+.62),(q0,i0+.62)],y+.02,WL)
    # バス停の上屋・ベンチ
    for u in (-a+10,):
        for q in (0,4.6): L.box(u+q-.06,u+q+.06,3.0,3.12,y+s,y+2.75,(90,96,104))
        L.box(u-.6,u+5.2,1.9,4.0,y+2.75,y+2.88,(70,110,150));L.box(u+.4,u+4.2,2.4,2.8,y+s+.38,y+s+.46,(150,110,74));
        for q in (.7,3.9): L.box(u+q-.05,u+q+.05,2.45,2.75,y+s,y+s+.4,(80,84,90),False)
        L.box(u+5.6,u+5.68,3.5,3.58,y+s,y+2.4,(120,124,130),False);L.box(u+5.32,u+5.96,3.5,3.58,y+1.9,y+2.5,(40,110,190),False)
    L.box(a-7.2,a-7.12,3.6,3.68,y+s,y+2.5,(120,124,130),False);L.box(a-7.5,a-6.82,3.58,3.7,y+1.9,y+2.5,(236,180,40),False)   # タクシー乗り場の標識
    for u in (-a+1.3,a-1.3):
        for v in (8,16.5): tree(L,u,v,y+s,rng.uniform(4,5.5))
    for u,v in ((-a+4,3.6),(a-4,3.6),(-12,o1-.7),(12,o1-.7)): lamp(L,u,v,y+s,LT)
    for u in (a-13,a-17): L.box(u,u+3.2,1.1,2.3,y+s,y+.6,(140,112,92),top=(96,124,70))
    # 出口からの斜路
    fu,fv,fy=foot
    if fv<-.3:
        u=min(max(fu,-a+2),a-2);A=[(fu-1.6,fy,fv-.6),(fu+1.6,fy,fv-.6),(u+1.8,y+s,.05),(u-1.8,y+s,.05)]
        for S_ in (L.V,L.P):
            S_.quad(*A,WK,(0,1,0))
            for i,j in ((0,3),(1,2)): S_.quad(A[i],A[j],(A[j][0],A[j][1]-3,A[j][2]),(A[i][0],A[i][1]-3,A[i][2]),(150,148,142),(-1 if i==0 else 1,0,0))
TURN=1
import pickle as _pk0
class _PP:
    def at(s,q,v=0.):
        q=np.asarray(q,float);n=np.stack([np.interp(q,s.d,s.n[:,k]) for k in(0,1)],-1);n=n/np.hypot(n[...,0],n[...,1])[...,None];p=np.stack([np.interp(q,s.d,s.l[:,k]) for k in(0,1)],-1);return p+n*np.asarray(v)[...,None]
class _UP(_pk0.Unpickler):
    def find_class(s,m,n): return _PP if n=='Path' else super().find_class(m,n)
KRS=None;EPT=np.zeros((0,2));RSY=None
if os.path.exists('/home/claude/road/net.pkl') and not os.environ.get('NOROAD'):
    _N=_UP(open('/home/claude/road/net.pkl','rb')).load();_X=[];_Y=[]
    EPT=np.array([p.l[i] for p in _N[2] for i in(0,-1)])
    for p in _N[2]:
        q=np.arange(0,p.L,.8)
        for v in np.linspace(-p.W,p.W,11): _X.append(p.at(q,v));_Y.append(np.interp(q,p.d,p.y))
    _X=np.concatenate(_X);RSY=np.concatenate(_Y);KRS=cKDTree(_X)
stat=[];PLZ=[]
import pickle as _pk
FIX={p['name']:p for p in json.load(open('/home/claude/road/plaza_fixed.json'))} if os.path.exists('/home/claude/road/plaza_fixed.json') else {}
RDP=np.concatenate([np.array(v) for v in _pk.load(open('/home/claude/road/extra.pkl','rb'))[1].values()]) if os.path.exists('/home/claude/road/extra.pkl') and not os.environ.get('NOROAD') else np.zeros((0,2))
use(RDP)   # 新しい道路の上には何も置かない
def cell_spot(n,S,maxr=1.7):
    x0,x1,z0,z1=SZ[n];hs=[]
    for a_ in np.linspace(x0-1,x1+1,5):
        for b_ in np.linspace(z0-1,z1+1,5):
            ez=-S.o;exv=np.array([ez[1],-ez[0]]);p=S.c+exv*a_+ez*b_;h,c=ht(p);hs.append(h)
            if taken(p,4.6) or h<1.5 or not (int(c[1])>=int(c[0])-4 and int(c[1])>int(c[2])+8) or rail(p)<10 or KP.query(p)[0]<20: return None
    return max(hs) if max(hs)-min(hs)<maxr else None
def village(name,ex):
    got=[]
    for k in range(0):   # 家は town.py が並べる
        e=ex[rng.integers(len(ex))];r=rng.uniform(18,120);a=rng.uniform(-1.35,1.35);S=Site(e,r*math.sin(a),r*math.cos(a))
        if any(np.hypot(*(S.c-g))<16 for g in got): continue
        n=['shop_c','shop_a','house_gable_a','house_gable_b','house_gable_c','house_hip_a','house_hip_b','house_modern_a'][rng.integers(8) if r<60 else 2+rng.integers(6)];h=cell_spot(n,S)
        if h is None: continue
        V,P,_=soup(tile(S.c));building(n,S,0,0,h+.05,-1,V,P);got.append(S.c)
    return len(got)
ST.pop('小田原新幹線',None)   # 在来線の駅前広場と共用
for name,ex in ST.items():
    big=name in BIG;mid=name in MID;best=None
    if name in FIX:   # 広場は道路とつないだ位置で固定
        p_=FIX[name];c_=np.array(p_['c']);e=min((q for q in ex if np.dot(q['o'],p_['o'])>.99),key=lambda q:np.hypot(c_[0]-q['p'][0],c_[1]-q['p'][2]));q_=c_-[e['p'][0],e['p'][2]];o_=np.array(e['o']);d_=np.array([o_[1],-o_[0]]);best=(0,e,Site(e,float(q_@d_),float(q_@o_)),p_['T']-.06,float(q_@d_),float(q_@o_))
    for e in ex if best is None else ():
        for v0 in (2,4,7,11,16):
            for u0 in (0,6,-6,12,-12,18,-18):
                S=Site(e,u0,v0);a=24 if big else 19;b=46 if big else 34
                lo,hi,ok=rng_h(S,-a,a,0,22)
                if not ok or hi-lo>3.6: continue
                l2,h2,ok2=rng_h(S,-b,b,22,33)
                if not ok2 or max(hi,h2)-min(lo,l2)>4.2: continue
                sc=(max(hi,h2)-min(lo,l2))+v0*.06+abs(u0)*.04+abs(max(hi,h2)-e['p'][1])*.35
                if best is None or sc<best[0]: best=(sc,e,S,max(hi,h2),u0,v0)
    if best is None: stat.append(f'{name}: 広場なし・家 {village(name,ex)}');continue
    sc,e,S,top,u0,v0=best;V,P,LT=soup(tile(S.w(0,15)));L=Local(S);T=top+.06;En=ends(S,46 if big else 34,24 if big else 19,T)
    plaza(L,T,big,LT,(-u0,-v0,e['p'][1]),En);
    if name=='小田原':   # 通りの向かいに新幹線の駅：歩道をつなぐ
        L.box(6,31,33.2,40.4,T-3,T+.14,CB,top=WK)
        for k in range(8): L.flat([(14.5,23.7+k*.95),(18.2,23.7+k*.95),(18.2,24.2+k*.95),(14.5,24.2+k*.95)],T+.02,WL)
        for u in(7.5,29.5): lamp(L,u,38.5,T+.14,LT)
        for u in(10,26): L.box(u-1.5,u+1.5,36.6,38.0,T+.14,T+.6,(140,112,92),top=(96,124,70))
        use([S.w(u,v) for u in range(6,32,3) for v in range(33,41,3)])
    PLZ.append(dict(name=name,c=[float(x) for x in S.c],d=[float(x) for x in S.d],o=[float(x) for x in S.o],T=float(T),b=46 if big else 34,e=[x if isinstance(x,str) else 'X' for x in En]));L.put(V,P);_a,_b=(24,46) if big else (19,34);use([S.w(u,v) for u in np.arange(-_a,_a+1,3) for v in np.arange(0,22,3)]+[S.w(u,v) for u in np.arange(-_b,_b+1,3) for v in np.arange(22,33,2.5)])
    # 向かいの店
    A=(['zakkyo_a','office_a','zakkyo_b','store_a','zakkyo_a','mansion_a','shop_a'] if big else ['shop_a','zakkyo_a','store_a','shop_c','shop_b','apartment_a'] if mid else ['shop_c','store_a','shop_a','house_gable_a'])
    A=list(rng.permutation(A));W=[SZ[n][1]-SZ[n][0]+(1.2 if big else 2.4) for n in A];lim=2*(46 if big else 34)
    while sum(W)>lim: A.pop();W.pop()
    use([S.w(a_,v_) for a_ in(-3.5,0,3.5) for v_ in np.arange(33,60,3)]);u=-sum(W)/2;nb=0
    def spot(n,u,v,face,maxr=2.2):
        x0,x1,z0,z1=SZ[n];hs=[]
        for a_ in np.linspace(x0,x1,4):
            for b_ in np.linspace(z0,z1,4):
                ez=S.o*face;exv=np.array([ez[1],-ez[0]]);p=S.w(u,v)+exv*a_+ez*b_;h,c=ht(p);hs.append(h)
                if taken(p,2.8) or h<1.3 or not (int(c[1])>=int(c[0])-4 and int(c[1])>int(c[2])+8) or rail(p)<9 or KP.query(p)[0]<20: return None
        return (max(hs),min(hs)) if max(hs)-min(hs)<maxr else None
    for n,w in zip(A,W):
        x0,x1,z0,z1=SZ[n];v=33.6+min(z1,20)
        uc=u+w/2+(x0+x1)/2;h=spot(n,uc,v,-1,2.6)
        if h: 
            y=max(T+.1,h[0]+.05) if max(T,h[0])-h[1]<1.55 else h[0]+.05
            if y-h[1]<2.3:
                building(n,S,uc,v,y,-1,V,P);nb+=1
                if y-h[1]>1.4: q=Local(S);q.box(uc-(x1-x0)/2+.4,uc+(x1-x0)/2-.4,v-max(-z0,0)-3+3,v+4,h[1]-.5,y-1.2,(150,148,142));q.put(V,P)
        u+=w
    # 裏の家
    H=['house_gable_a','house_gable_b','house_gable_c','house_hip_a','house_hip_b','house_modern_a','house_modern_b','apartment_b'];nh=0;used=[]
    for v in ():   # 裏の家は town.py が並べる
        for uu in np.arange(-44,45,15.5):
            n=H[rng.integers(8 if (big or mid) else 7)];uu2=uu+rng.uniform(-1.5,1.5);h=spot(n,uu2,v,1 if rng.random()<.5 else -1,1.7)
            if h and rng.random()<.85: building(n,S,uu2,v,h[0]+.05,-1,V,P);nh+=1
    stat.append(f'{name}: 高低差{top-0:.1f} 店{nb} 家{nh} v0={v0}')
print('\n'.join(stat));json.dump(PLZ,open('/home/claude/road/plaza.json','w'),ensure_ascii=False)
FP=np.unique(np.concatenate([np.concatenate(v[0].P)[:,[0,2]] for v in SOUP.values()]).round(-1),axis=0);np.save('front_pts.npy',FP)
_rs={(float(a),float(b)) for a,b in RDP};np.save('front_pts2.npy',np.array([q for v in _US.values() for q in v if (float(q[0]),float(q[1])) not in _rs]))
INS={};os.makedirs(OUTD+'/meshes/sw_front',exist_ok=True)
SITE={}
for (X,Y),(V,P,LT) in SOUP.items():
    o=center(X,Y);t=f'arid_island_{X}_{Y}'
    for S_ in (V,P):
        for i in range(len(S_.P)): S_.P[i]=S_.P[i]-[o[0],0,o[1]]
    fs=geo.write_meshes(V,f'{OUTD}/meshes/sw_front/{t}_f1');geo.write_phys(P,f'{OUTD}/meshes/sw_front/{t}_f1.phys')
    INS[t]=dict(meshes=[f'\t\t<mesh id="swf_f1_{k}" file_name="meshes/sw_front/{os.path.basename(f)}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,f in enumerate(fs)],physics_meshes=[f'\t\t<physics_mesh id="swf_f1_ph" file_name="meshes/sw_front/{t}_f1.phys">\n\t\t\t<transform/>\n\t\t</physics_mesh>'],
      lights_omni=[f'\t\t<light id="swf_lt{k}" radius="9" is_render_halo="true">\n\t\t\t<transform 30="{x-o[0]:.3f}" 31="{y:.3f}" 32="{z-o[1]:.3f}"/>\n\t\t\t<color x="7" y="6.6" z="5.4"/>\n\t\t</light>' for k,(x,y,z) in enumerate(LT)])
    print(t,V.ntri(),P.ntri())
json.dump(INS,open(OUTD+'/insert_front.json','w'),ensure_ascii=False)
