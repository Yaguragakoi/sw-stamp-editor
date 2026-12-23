# 街：駅を中心に通りの升目を敷き、目印・ビル・店・家を並べる。沿線には田んぼ・集落・ビニールハウス。道路沿いには店や道の駅
import sys,os,re,json,math,collections,pickle
OD=sys.argv[1]
src=open('/home/claude/coast2/front.py').read();sys.argv=['front.py','/tmp/_none'];os.chdir('/home/claude/coast2')
exec(src[:src.index('stat=[];PLZ=[]')])
sys.path[:0]=['/home/claude/town','/home/claude/road']
from kit import *;import kit,land
from scipy import ndimage as nd
sys.argv=['x'];import solve as RS
E_,IC,RO,RM,LO,AK=pickle.load(open('/home/claude/road/net.pkl','rb'))
rng=np.random.default_rng(2024);r=rng
RP=[];RY=[];RL=[];
for p in [E_]+RO+RM+[LO]:
    q=np.arange(0,p.L,.9);W=9. if p.kind=='exp' else float(p.W)
    for v in np.linspace(-W,W,int(2*W/.9)+1): RP.append(p.at(q,v));RY.append(p.h(q));RL.append(np.full(len(q),p.kind=='loc'))
RP=np.concatenate(RP);RY=np.concatenate(RY);RL=np.concatenate(RL);OPN=[];EXT=collections.Counter();KRD=cKDTree(RP)
LOC=np.concatenate([p.at(np.arange(0,p.L,1.5),np.full(len(np.arange(0,p.L,1.5)),v)) for p in RO for v in(-p.W,p.W)]);KLOC=cKDTree(LOC)
FP=np.load('/home/claude/coast2/front_pts2.npy');KF=cKDTree(FP)          # 駅前（店・広場）の細かい点
PADW=np.load('/home/claude/yk/padw.npy');rv=np.load('/home/claude/shin/rivers.npz');KRV=cKDTree(rv['A']);PLN=[]
V_=collections.defaultdict(lambda:(geo.Soup(),geo.Soup(),[]));cnt=collections.Counter()
# 滑走路の進入路：高い物を置かない（中心線の延長 1.6 km、幅 ±110 m）
AIR=[]
for f in glob.glob('/home/claude/out4/data/tiles/*.xml')+[q for q in glob.glob('/home/claude/mod/data/tiles/*.xml') if not os.path.exists(q.replace('/mod/','/out4/'))]:
    m=re.search(r'island_(\d+)_(\d+)\.xml',f);s_=open(f,errors='replace').read()
    for e in re.finditer(r'<mesh id="[^"]*"[^>]*file_name="[^"]*(?:szo_0|_runway)\.mesh"[^>]*>\s*<transform([^>]*)/>',s_):
        g=lambda k,d=0.:float((re.search(r'\b'+k+r'="([^"]*)"',e[1]) or [0,d])[1]);o=np.array(center(int(m[1]),int(m[2])));a=np.array([g('20'),g('22',1.)]);AIR.append((o+[g('30'),g('32')],a/np.hypot(*a)))
def tallok(p,h):
    for c,a in AIR:
        d=np.asarray(p)-c;u=abs(d@a);v=abs(d@[-a[1],a[0]])
        if u<1500 and v<120+u*.05 and h>5+max(0,u-450)*.06: return False
    return True
print('滑走路',len(AIR))
KRn=cKDTree(rp)
_G={};_O={}
def gtile(k):
    """2.5 m 升：地面の高さ（使えない所は nan）と線路までの距離"""
    if k not in _G:
        x0,z0=k[0]*1000.,k[1]*1000.
        try: H,K=HM[k[0]+2,k[1]+3] if (k[0]+2,k[1]+3) in HM else (ht((x0+500,z0+500)),HM[k[0]+2,k[1]+3])[1]
        except Exception: _G[k]=(np.full((400,400),np.nan,np.float32),np.zeros((400,400),np.float32),None);return _G[k]
        c=K.astype(int);ok=(H>1.25)&(c[...,1]>=c[...,0]-6)&(c[...,1]>c[...,2]+6);g=(np.arange(400)+.5)*2.5;p=np.stack(np.meshgrid(x0+g,z0+g),-1).reshape(-1,2);d=KR.query(p)[0].reshape(400,400)
        i=np.clip(((p+1000)/5).astype(int),0,[5399,2599]);q,j=KRV.query(p);ok&=(KP.query(p)[0]>=14).reshape(400,400)&~PADW[i[:,1],i[:,0]].reshape(400,400)&(q>rv['W'][j]+3.5).reshape(400,400)&(KRD.query(p)[0]>.8).reshape(400,400)&(KF.query(p)[0]>2.4).reshape(400,400)
        _G[k]=(np.where(ok,H,np.nan).astype(np.float32),d.astype(np.float32),None)
    return _G[k]
def look(P):
    """点の列 → (使える高さ or nan, 線路までの距離, ふさがっているか)"""
    P=np.atleast_2d(P);K=np.floor(P/1000).astype(int);h=np.empty(len(P));d=np.empty(len(P));o=np.zeros(len(P),bool)
    for k in {tuple(q) for q in K}:
        m=(K==k).all(1);q=P[m]-np.array(k)*1000.;G_,D_,_=gtile(k);i=(q/2.5).astype(int).clip(0,399);h[m]=G_[i[:,1],i[:,0]];d[m]=D_[i[:,1],i[:,0]];O_=_O.get(k)
        if O_ is not None: i=q.astype(int).clip(0,999);o[m]=O_[i[:,1],i[:,0]]
    return h,d,o
_K=np.array([(i,j) for i in(-1,0,1) for j in(-1,0,1)]);ALLP=[]
def use(P,r=1):
    P=np.atleast_2d(np.asarray(P,float))
    if not len(P): return
    ALLP.append(P);Q=(P[:,None]+_K[None]*.7).reshape(-1,2) if r else P;K=np.floor(Q/1000).astype(int)
    for k in {tuple(q) for q in K}: m=(K==k).all(1);i=(Q[m]-np.array(k)*1000.).astype(int).clip(0,999);_O.setdefault(k,np.zeros((1000,1000),bool))[i[:,1],i[:,0]]=1
def taken(p,r=0): return bool(look(p)[2][0])
_lp=np.concatenate([np.array(v) for v in pickle.load(open('/home/claude/road/extra.pkl','rb'))[1].values()]);_lp=_lp[KRD.query(_lp)[0]>.95];use(_lp);use(_lp+[.9,.9]);use(_lp-[.9,.9])   # SA・駐車場の敷地には何も建てない
def good(p,rl=8.):
    h,d,_=look(p);return None if np.isnan(h[0]) or d[0]<rl else float(h[0])
def foot(c,ez,b,st=1.3):
    ex=np.array([ez[1],-ez[0]]);u,v=np.meshgrid(np.r_[np.arange(-b[0]+.35,b[1]-.35,st),b[1]-.35],np.r_[np.arange(.35,b[2]-.2,st),b[2]-.2]);return c+ex*u.reshape(-1,1)+ez*v.reshape(-1,1)
def put(l,c,ez,y,k=None): V,P,LT=V_[k or tile(c)];l.place(c,ez,y,V,P,LT)
STP=[];STC=[]   # 通りの点
# マリーナ：岸をさがす
import shore
def wet(p):
    k=tile(p)
    try: return ht(p)[0]
    except Exception: return -9
MR_=[];M=[('浜名湖マリーナ',(12640,3330),420),('びわ湖マリーナ',(8000,8350),900),('逗子マリーナ',(22120,3150),700),('下田マリーナ',(18560,860),1100),('伊勢湾マリーナ',(8350,4900),900),('相模湾マリーナ',(21200,3560),900),('淡路マリーナ',(1300,5750),700),('三河マリーナ',(11500,3700),900)]
for n,C,R in M:
    C=np.array(C,float);best=None
    for d in np.arange(0,R,16):
        for a in np.arange(0,6.283,max(.12,16/max(d,20))):
            c=C+d*np.array([math.cos(a),math.sin(a)]);h=wet(c)
            if not -4.5<h<2.2: continue
            for b in np.arange(0,6.283,.5236):
                ez=np.array([math.cos(b),math.sin(b)]);ex=np.array([ez[1],-ez[0]])
                if wet(c+ez*16)>-.9: continue
                w=[wet(c+ex*u+ez*v) for u in(-23,-12,0,12,23) for v in(20,34,48,62,80)]
                if max(w)>-1.5: continue
                g=[wet(c+ex*u-ez*v) for u in(-23,-10,0,10,23) for v in(2,8,14)]
                if max(g)>1.95 or not .7<np.mean([wet(c+ex*u-ez*v) for u in(-18,0,18) for v in(16.5,19)])<4: continue
                q=c+ex*np.array([-23,0,23,-23,0,23])[:,None]+ez*np.array([-14,-14,-14,58,58,58])[:,None]
                if KR.query(q)[0].min()<20 or KRD.query(q)[0].min()<14 or KP.query(q)[0].min()<20: continue
                best=(c,ez);break
            if best: break
        if best: break
    if not best: print('場所なし',n);continue
    c,ez=best;MR_.append((n,c,ez));use(foot(c,ez,(25,25,64)));use(foot(c-ez*16,ez,(25,25,17)));print(n,c.round(),'水深',round(min(wet(c+ez*v) for v in(20,40,60)),1))
pickle.dump(MR_,open('/home/claude/town/marina.pkl','wb'))

class Street:
    pass
def ribbon(pts,ys,hw,av,V,P):
    """通りの帯。pts：中心線、ys：高さ"""
    n=len(pts);t=np.gradient(pts,axis=0);t/=np.hypot(*t.T)[:,None];nn=np.c_[-t[:,1],t[:,0]];I=[0]
    while I[-1]<n-1:
        i=I[-1];j=i+1
        while j+1<n and j-i<10 and np.abs(ys[i:j+2]-np.linspace(ys[i],ys[j+1],j+2-i)).max()<.02: j+=1
        I.append(j)
    
    if n>9: I=sorted(set(I)|{1,2,3,4,n-5,n-4,n-3,n-2})
    def A(i,v,dy=0):   # 道路に突き当たる端は、相手の路面の傾きに合わせる
        x,z=pts[i][0]+nn[i][0]*v,pts[i][1]+nn[i][1]*v;y=ys[i]
        if i<5 or i>n-6:
            d_,k_=KRD.query((x,z))
            if d_<5 and abs(RY[k_]-y)<.9: w_=1-max(0,d_-.6)/4.4;y=y*(1-w_)+(RY[k_]-.012)*w_
        return (x,y+dy,z)
    def sk(i,s):   # 路肩の下：地面まで届かせる
        q=A(i,s*hw);
        try: h_=float(ht((q[0]+nn[i][0]*s*.3,q[2]+nn[i][1]*s*.3))[0])
        except Exception: h_=-99
        return -max(.7,min(4.5,q[1]-h_+.35)) if h_>-90 else -.7
    SKD={(i,s):sk(i,s) for i in I for s in(-1,1)}
    for i,j in zip(I[:-1],I[1:]):
        for S_ in(V,P): S_.quad(A(i,-hw),A(j,-hw),A(j,hw),A(i,hw),ASP,(0,1,0))
        for s in(-1,1): V.quad(A(i,s*hw),A(j,s*hw),A(j,s*(hw+.25),SKD[j,s]),A(i,s*(hw+.25),SKD[i,s]),(150,148,140),(nn[i][0]*s,.2,nn[i][1]*s))
        if av:
            for s in(-1,1): V.quad(A(i,s*(hw-.35)-.07,.02),A(j,s*(hw-.35)-.07,.02),A(j,s*(hw-.35)+.07,.02),A(i,s*(hw-.35)+.07,.02),WHT,(0,1,0))
    if av:
        for i in range(2,n-4,5): V.quad(A(i,-.07,.02),A(i+2,-.07,.02),A(i+2,.07,.02),A(i,.07,.02),WHT,(0,1,0))
def wires(P0,V,side):
    """電柱と電線（当たり判定なし）"""
    P0=[q for q in P0 if KRD.query(q[0])[0]>.45]
    if STC:   # ほかの通りの上に立てない
        A_=np.concatenate(STC);P0=[q for q in P0 if (np.hypot(A_[:,0]-q[0][0],A_[:,1]-q[0][1])>A_[:,2]+.1).all()]
    K=[]
    for (x,z),y,n in P0:
        geo.cyl(V,x,z,.15,y-.4,y+8.2,(140,136,128),5,top=False);n=np.array(n);
        for h,w in((7.6,.95),(6.9,.75)): geo.beam(V,(x-n[0]*w,y+h,z-n[1]*w),(x+n[0]*w,y+h,z+n[1]*w),.1,(120,122,124))
        if rng.random()<.4: geo.cyl(V,x+n[0]*.4,z+n[1]*.4,.3,y+5.4,y+6.4,(176,180,182),6,bottom=True)
        K.append([(x+n[0]*w,y+h+.1,z+n[1]*w) for h,w in((7.6,.85),(7.6,-.85),(6.9,.6))])
    for a,b in zip(K[:-1],K[1:]):
        for p,q in zip(a,b):
            p,q=np.array(p),np.array(q);L_=np.hypot(*(q-p)[[0,2]])
            if L_>42: continue
            m=(p+q)/2-[0,.45,0]
            for u,v in((p,m),(m,q)):
                e=np.array([0,.035,0]);w=np.array([-(q-p)[2],0,(q-p)[0]]);V.quad(u-e,v-e,v+e,u+e,(38,40,44),w);V.quad(u-e,v-e,v+e,u+e,(38,40,44),-w)
def fits(c,ez,b,sy,lim=1.25,rl=8.5,own=True):
    """敷地 (b=左右の幅・奥行き) が置けるか → 台の高さ"""
    q=foot(c,ez,b,2.4);h,d,o=look(q)
    if o.any() or np.isnan(h).any() or (d<rl).any(): return None
    a,e=float(h.max()),float(h.min())
    if a-e>lim: return None
    y=a+.03
    if sy is not None and not -.75<y-sy<.95: return None
    return y,q,a-e
M2=[];RC_=[];POOL=collections.defaultdict(list);NPOOL=dict(house=60,shop=60,zak=48,office=36,mansion=24,machiya=30)
def fromp(g):
    k=getattr(g,'__name__','x')
    if k in('x','<lambda>'): k='house' if 'house' in g.__code__.co_names else k
    if k in('mich','rentacar') or k=='x' or k=='<lambda>': l=L();return l,g(l,rng),k
    q=POOL[k]
    if len(q)<NPOOL.get(k,10): l=L();b=g(l,rng);b=(b,float(max(t[:,1].max() for t in l.V.P)));q.append((l,b));return l,b[0],k
    l,b=q[rng.integers(len(q))];return l,b[0],k
def plinth(l,b,drop):
    """斜面の家：石積み・擁壁の台"""
    if drop<1.25: return l
    m=L();m.V.P=list(l.V.P);m.V.C=list(l.V.C);m.P.P=list(l.P.P);m.P.C=list(l.P.C);m.LT=list(l.LT);c=[(158,152,140),(150,148,142),(166,160,146)][int(rng.integers(3))];m.box(-b[0]+.25,b[1]-.25,-drop-1.2,.0,.3,b[2]-.1,c,True,'tnsew');return m
def scatter(name,C0,R,want):
    """坂の町：斜面に家を散らす（谷側を向く）"""
    n=0
    for _ in range(want*30):
        if n>=want: break
        a=rng.uniform(0,6.28);d=R*math.sqrt(rng.uniform(.02,1));c=C0+d*np.array([math.cos(a),math.sin(a)]);h0=look(np.array([c,c+[6,0],c-[6,0],c+[0,6],c-[0,6]]))[0]
        if np.isnan(h0).any(): continue
        g=np.array([h0[1]-h0[2],h0[3]-h0[4]]);k=np.hypot(*g);ez=g/k if k>.3 else np.array([math.cos(a),math.sin(a)]);ez=ez+rng.normal(0,.12,2);ez/=np.hypot(*ez);u=rng.random();l,b,kn=fromp(kit.shop if u<.2 and d<R*.45 else kit.machiya if u<.35 else kit.house);z=fits(c,ez,b,None,3.4,9.)
        if z is None or z[0]>70 or not tallok(c,9): continue
        put(plinth(l,b,z[2]),c,ez,z[0]);use(foot(c,ez,b));cnt[kn]+=1;n+=1
    return n
def lotsalong(pts,ys,hw,pick,gap=(0.3,2.2),skip=lambda i:False,lim=1.25,first=()):
    """通りの両側に敷地を並べる"""
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(pts,axis=0).T))];n=0
    for s in(-1,1):
        q=2.5
        while q<d[-1]-4:
            i=int(np.searchsorted(d,q));f=pick(pts[min(i,len(pts)-1)])
            if f is None or skip(i): q+=5;continue
            ok=False
            for g in f:
                l,b,kn=fromp(g)
                wl,wr=(b[0],b[1]);qc=q+(wl if s<0 else wr)
                if qc+(wr if s<0 else wl)>d[-1]-1.2: continue
                j=np.searchsorted(d,qc);j=min(max(1,j),len(pts)-1);u=(qc-d[j-1])/max(1e-6,d[j]-d[j-1]);p=pts[j-1]*(1-u)+pts[j]*u;t=pts[j]-pts[j-1];t/=np.hypot(*t);ez=np.array([-t[1],t[0]])*s;ex=np.array([ez[1],-ez[0]]);c=p+ez*(hw+.55);sy=ys[j-1]*(1-u)+ys[j]*u
                r_=fits(c,ez,b,sy,lim)
                if r_ is None or not tallok(c,max(t_[:,1].max() for t_ in l.V.P)): continue
                put(plinth(l,b,r_[2]),c,ez,r_[0])
                if kn in('mich','rentacar','konbini','gas','parking','hospital'):   # 道から乗り入れる斜路
                    V1,P1,_=V_[tile(c)];w0,w1=-b[0]+.4,b[1]-.4;q_=[(c+ex*w0-ez*.7,sy-.02),(c+ex*w1-ez*.7,sy-.02),(c+ex*w1+ez*.05,r_[0]+.085),(c+ex*w0+ez*.05,r_[0]+.085)];q_=[(a_[0],h_,a_[1]) for a_,h_ in q_]
                    for S_ in(V1,P1): S_.quad(*q_,ASP,(0,1,0))
                use(foot(c,ez,b));cnt[kn]+=1;kn=='mich' and M2.append((c.copy(),ez.copy(),r_[0]));kn=='rentacar' and RC_.append((c.copy(),ez.copy(),r_[0]));q+=wl+wr+rng.uniform(*gap);ok=True;n+=1;break
            if not ok: q+=3.5
    return n
def profile(P):
    """通りの中心線 → 高さ（地面より少し上でなめらか）と有効か"""
    t=np.gradient(P,axis=0);t/=np.hypot(*t.T)[:,None];return t
OLD={'京都','京都新幹線','鎌倉','小田原','河津','伊豆急下田','伊東','岐阜','逗子','網代','伊豆稲取','伊豆熱川','久里浜'}
RAD={**{n:250 for n in BIG},**{n:175 for n in MID},'鎌倉':170,'逗子':150}
def zone(name,z):
    big=name in BIG;mid=name in MID;old=name in OLD;K=kit;F=lambda f,*a:(lambda l,r_:f(l,r_,*a));zk=F(K.zak,int(rng.integers(3,6)));zk.__name__='zak';u=rng.random();small=[K.house,K.shop]
    sh2=F(K.shop,2);sh2.__name__='shop'
    if big and not old:
        if z<.34: return [[K.office,K.zak,K.shop][0 if u<.42 else 1 if u<.85 else 2],K.zak,sh2]
        if z<.62: return [K.zak,zk,sh2] if u<.36 else [K.mansion,zk,K.house] if u<.62 else [K.shop,K.house] if u<.76 else [K.parking,sh2] if u<.84 else [K.park,K.house] if u<.88 else [K.konbini,K.house] if u<.93 else [K.house]
        return [K.mansion,K.house] if u<.16 else [K.konbini,K.house] if u<.2 else [K.park,K.house] if u<.25 else [K.gas,K.house] if u<.28 else [K.shrine,K.house] if u<.31 else [K.parking,K.house] if u<.35 else [K.house]
    if big or mid:
        if old:
            if z<.4: return [zk,sh2,K.machiya] if u<.28 and big else [sh2,K.machiya] if u<.45 else [K.machiya,sh2] if u<.92 else [K.parking,sh2]
            return [K.machiya,K.house] if u<.35 else [K.shrine,K.house] if u<.42 else [K.park,K.house] if u<.46 else [K.konbini,K.house] if u<.5 else [lambda l,r_:K.house(l,r_,rng.random()<.4),K.house]
        if z<.36: return [zk,sh2] if u<.4 else [sh2] if u<.82 else [F(K.office,int(rng.integers(5,9))),zk,sh2] if u<.92 else [K.parking,sh2]
        if z<.65: return [sh2,K.house] if u<.25 else [F(K.mansion,int(rng.integers(4,8))),K.house] if u<.33 else [K.konbini,K.house] if u<.38 else [K.parking,K.house] if u<.44 else [K.gas,K.house] if u<.48 else [K.house]
        return [K.shrine,K.house] if u<.05 else [K.park,K.house] if u<.1 else [K.house] if u<.93 else None
    if z<.45: return [sh2,K.machiya,K.house] if u<.45 else [K.machiya,K.house] if u<.7 else [K.house]
    return [K.shrine,K.house] if u<.06 else [lambda l,r_:K.house(l,r_,rng.random()<.5)] if u<.85 else None
def nm(f,n): f.__name__=n;return f
def _hg(P):
    r=[]
    for p in P:
        try: r.append(float(ht(p)[0]))
        except Exception: r.append(-99.)
    return np.array(r)
def reachout(SEG,F,T,a,b,name):
    """行き止まりの端を、近くの道・広場・別の通りまで段差なしで伸ばす。届かなければ地面へなだらかに下ろす"""
    D=[];new=[]
    for i,(P_,y,hw,av) in enumerate(SEG):
        d=np.r_[0,np.cumsum(np.hypot(*np.diff(P_,axis=0).T))];q=np.arange(0,d[-1]+.3,.5);D.append(np.c_[np.interp(q,d,P_[:,0]),np.interp(q,d,P_[:,1]),np.interp(q,d,y),np.full(len(q),hw),np.full(len(q),i)])
    if not D: return new
    D=np.concatenate(D);K=cKDTree(D[:,:2])
    def fr(p): d_=p-F.c;return d_@F.d,d_@F.o
    def inF(p):
        if T is None: return False
        u,v=fr(p);return abs(u)<b and 21.8<v<31.4
    def street(p,me,extra=0.):
        k=[j for j in K.query_ball_point(p,4.2) if D[j,4]!=me and np.hypot(*(D[j,:2]-p))<D[j,3]+extra];return min(k,key=lambda j:np.hypot(*(D[j,:2]-p))) if k else None
    for i,(P_,y,hw,av) in enumerate(SEG):
        for e,f in((0,1),(-1,-2)):
            p0=P_[e];t=p0-P_[f];L=np.hypot(*t)
            if L<1e-6: continue
            t=t/L;y0=float(y[e]);d,k=KRD.query(p0)
            if (d<1. and RL[k]) or inF(p0) or street(p0,i,.7) is not None: EXT['もともと']+=1;continue
            best=None
            for th in np.radians([0,14,-14,28,-28,42,-42,60,-60]):
                P=[p0];g=[];hit=None
                for n in range(1,31):
                    h_=th*min(1,max(0,(n-2)/6));c_,s_=math.cos(h_),math.sin(h_);u=np.array([t[0]*c_-t[1]*s_,t[0]*s_+t[1]*c_]);p=P[-1]+u;P.append(p);d,k=KRD.query(p)
                    if d<.55:
                        if RL[k]: hit=('道',float(RY[k])-.03)
                        break
                    if inF(p): hit=('広場',T-.03);break
                    j=street(p,i,-.25)
                    if j is not None and n>1: hit=('通り',float(D[j,2])-.012);break
                    nn=np.array([-u[1],u[0]]);W=np.array([p,p+nn*(hw+.3),p-nn*(hw+.3)]);h,dr,oc=look(W);kd=KRD.query(W)
                    if (dr<8.4).any() or oc.any() or ((kd[0]<1.2)&~RL[kd[1]]).any(): break
                    bad=np.isnan(h)
                    if bad.any():
                        near=(kd[0]<3.4)|np.array([inF(w_+ (F.o*k_)) for w_ in W for k_ in(0,)])|np.array([street(w_,i,2.) is not None for w_ in W])
                        if (bad&~near).any(): break
                if hit is None or len(P)<2: continue
                P=np.array(P);n=len(P);yy=hit[1];dy=yy-y0
                if abs(dy)/max(n-1,1)>.105 and abs(dy)>.12: continue
                w=np.linspace(0,1,n);w=w*w*(3-2*w);Y=y0+dy*w;tt=np.gradient(P,axis=0);tt/=np.hypot(*tt.T)[:,None];nn=np.c_[-tt[:,1],tt[:,0]];G_=np.max([_hg(P+nn*v) for v in(-hw,0,hw)],axis=0);m=np.zeros(n,bool);m[1:-1]=KRD.query(P[1:-1])[0]>2.
                Y2=np.where(m,np.maximum(Y,G_+.05),Y);s=np.abs(np.diff(Y2)/np.maximum(np.hypot(*np.diff(P,axis=0).T),.3))
                if s.max()>.2 or (Y2-G_)[m].max(initial=0)>2.4: continue
                sc=n+abs(math.degrees(th))*.12
                if best is None or sc<best[0]: best=(sc,P,Y2,hit[0])
            if best and best[3]=='道':   # 斜めに突き当たる角があかないように、路面の下へ少しもぐらせる
                P,Y=best[1],best[2];u=P[-1]-P[-2];u/=np.hypot(*u)
                for k_ in(1.,2.):
                    q=P[-1]+u*1.;d,k=KRD.query(q)
                    if d<.6 and RL[k]: P=np.r_[P,[q]];Y=np.r_[Y,float(RY[k])-.03]
                best=(best[0],P,Y,best[3])
            if best: new.append((best[1],best[2],hw,False));EXT[best[3]]+=1;OPN.append(p0);continue
            # 届かない：地面へなだらかに下ろす
            done=False
            for n in(3,4,5,6,8,10,12):
                P=np.array([p0+t*k for k in range(n+1)]);nn=np.array([-t[1],t[0]]);W=np.concatenate([P[1:]+nn*v for v in(-hw,0,hw)]);h,dr,oc=look(W)
                if np.isnan(h).any() or (dr<8.4).any() or oc.any() or street(P[-1],i,1.) is not None: break
                G_=np.max([_hg(P+nn*v) for v in(-hw,0,hw)],axis=0);g1=float(np.min([_hg(P[-1:]+nn*v)[0] for v in(-hw,0,hw)]));dy=g1-.04-y0
                if abs(dy)/n>.17: continue
                w=np.linspace(0,1,n+1);w=w*w*(3-2*w);Y=y0+dy*w;Y[1:-1]=np.maximum(Y[1:-1],G_[1:-1]+.03);
                if np.abs(np.diff(Y)).max()>.34: continue
                new.append((P,Y,hw,False));EXT['地面へ']+=1;OPN.append(p0);OPN.append(P[-1]);done=True;break
            if not done:
                q=_hg([p0+t*1.2]);
                if abs(q[0]-y0)<.3: OPN.append(p0);EXT['そのまま']+=1   # 地面と同じ高さ：囲わない
                else: EXT['車止め']+=1
    return new
def city(name,F,R,PZ):
    """F：Site（原点・向き）、PZ：駅前広場の辞書か None"""
    big=name in BIG;st=[];a=24 if big else 19;b=(46 if big else 34) if PZ else 0;du,dv=54.,43.;v00=27.2 if PZ else 9.;T=PZ['T'] if PZ else None
    def valid(p,u,v,hw):
        if PZ and abs(u)<a+2 and -3<v<22: return 'x'
        if PZ and abs(u)<b+.6 and 21.4<v<33.8: return 'F'
        d,k=KRD.query(p)
        if d<hw*.5+1.6: return 'R'
        h=good(p,8.2 if hw<3.3 else 9.)
        if h is None or KF.query(p)[0]<2.2 or taken(p): return 'x'   # もう建物や別の街の通りがある所は通さない
        return h
    LN=[]
    for kind in('u','v'):   # u：横（v 一定）、v：縦（u 一定）
        n=int(R/(dv if kind=='u' else du))+1
        for k in range(-n,n+1):
            c0=v00+k*dv if kind=='u' else k*du;hw=3.5 if k==0 else 2.7;s=np.arange(-R-30,R+31,2.);g=[]
            pts=[]
            for q in s:
                u,v=(q,c0) if kind=='u' else (c0,q);p=F.w(u,v);pts.append(p)
                if u*u+(v-20)**2>R*R: g.append('x');continue
                h=[valid(F.w(u+(o if kind=='v' else 0),v+(o if kind=='u' else 0)),u,v,hw) for o in(0,-hw,hw)]
                bad=[x for x in h if isinstance(x,str)]
                g.append(('R' if 'R' in bad else 'F' if 'F' in bad else 'x') if bad else (max(h),max(h)-min(h)))
            pts=np.array(pts);i=0
            while i<len(s):
                if isinstance(g[i],str) or g[i][1]>1.1: i+=1;continue
                j=i
                while j+1<len(s) and not isinstance(g[j+1],str) and g[j+1][1]<=1.1 and abs(g[j+1][0]-g[j][0])<.42: j+=1
                if (j-i)*2>=16:
                    y=np.array([g[k_][0] for k_ in range(i,j+1)]);y=nd.maximum_filter1d(y,3);y=np.maximum(nd.gaussian_filter1d(y,1.6),y-.12)+.09;P=pts[i:j+1];e0=g[i-1] if i else 'x';e1=g[j+1] if j+1<len(s) else 'x'
                    LN.append(dict(k=kind,c=c0,hw=hw,s0=s[i],s1=s[j],P=P,y=y,e=(e0 if isinstance(e0,str) else 'x',e1 if isinstance(e1,str) else 'x'),P0=pts[i-1] if i else P[0],P1=pts[j+1] if j+1<len(s) else P[-1]))
                i=j+1
    # つながり：広場前の通り・道路から届くものだけ
    U=[l for l in LN if l['k']=='u'];Vv=[l for l in LN if l['k']=='v'];adj=collections.defaultdict(set)
    for i,l in enumerate(LN):
        for j,m in enumerate(LN):
            if l['k']=='u' and m['k']=='v' and l['s0']-3<=m['c']<=l['s1']+3 and m['s0']-3<=l['c']<=m['s1']+3: adj[i].add(j);adj[j].add(i)
    seed=[i for i,l in enumerate(LN) if 'R' in l['e'] or 'F' in l['e']];seen=set(seed);Q=list(seed)
    while Q:
        i=Q.pop()
        for j in adj[i]:
            if j not in seen: seen.add(j);Q.append(j)
    if not seen and LN: # 道に届かない所は一番大きなかたまり
        best=set()
        for i in range(len(LN)):
            c_={i};Q=[i]
            while Q:
                for j in adj[Q.pop()]:
                    if j not in c_: c_.add(j);Q.append(j)
            if len(c_)>len(best): best=c_
        seen=best if len(best)>2 else set()
    LN=[LN[i] for i in sorted(seen)];U=[l for l in LN if l['k']=='u'];Vv=[l for l in LN if l['k']=='v']
    # 端を道路・駅前通りの高さにすりつける
    for l in LN:
        for e,(end,pt) in enumerate(((0,'P0'),(-1,'P1'))):
            if l['e'][e] not in 'RF': continue
            p=l['P'][end];q=l[pt];t=(q-p)/max(1e-6,np.hypot(*(q-p)))
            if l['e'][e]=='F': yy=T-.03;reach=next((k for k in np.arange(0,5,.25) if (lambda w:21.8<w[1]<31.4 and abs(w[0])<b)(((p+t*k-F.c)@F.d,(p+t*k-F.c)@F.o))),None)
            else: dd,kk=KRD.query(p);yy=float(RY[kk])-.03;reach=next((k for k in np.arange(0,7,.25) if KRD.query(p+t*k)[0]<.55),None)
            if reach is None or abs(yy-l['y'][end])>1.3 or (l['e'][e]=='R' and not RL[kk]): continue
            m=min(len(l['y']),7);w=np.linspace(1,0,m)**1.3;dy=yy-l['y'][end]
            if end==0: l['y'][:m]+=dy*w;l['P']=np.r_[[p+t*reach],l['P']];l['y']=np.r_[yy,l['y']];l['s0']-=reach
            else: l['y'][-m:]+=dy*w[::-1];l['P']=np.r_[l['P'],[p+t*reach]];l['y']=np.r_[l['y'],yy];l['s1']+=reach
    # 縦の通りは、横の通りと交わる所で高さを合わせて切る
    SEG=[]
    for l in U: SEG.append((l['P'],l['y'],l['hw'],l['hw']>3))
    for m in Vv:
        s=np.r_[0,np.cumsum(np.hypot(*np.diff(m['P'],axis=0).T))]+m['s0'];y=m['y'].copy();cut=[]
        for l in U:
            if not(l['s0']-3<=m['c']<=l['s1']+3 and m['s0']-3.5<=l['c']<=m['s1']+3.5): continue
            sl=np.r_[0,np.cumsum(np.hypot(*np.diff(l['P'],axis=0).T))]+l['s0'];yc=float(np.interp(m['c'],sl,l['y']));d=np.abs(s-l['c']);k=np.clip(1-(d-l['hw'])/11,0,1);k=k*k*(3-2*k);y=y*(1-k)+yc*k;cut.append((l['c'],l['hw'],yc))
        g0=np.array([ht(p)[0] for p in m['P']]);y=np.maximum(y,np.minimum(g0+.05,y+.25));X=sorted(cut);lo=-1e9;parts=[]
        E1=[-1e9]+[c for c,_,_ in X]+[1e9]
        for i in range(len(X)+1):
            a0=X[i-1][0]+X[i-1][1]-.05 if i else s[0];b0=X[i][0]-X[i][1]+.05 if i<len(X) else s[-1];a0=max(a0,s[0]) if i==0 else a0
            if b0-a0<5: continue
            ss=np.unique(np.r_[a0,s[(s>a0+.3)&(s<b0-.3)],b0]);PP=np.c_[np.interp(ss,s,m['P'][:,0]),np.interp(ss,s,m['P'][:,1])]
            if a0<s[0] or b0>s[-1]: # 少し足りない分は延ばす
                t=(m['P'][-1]-m['P'][0]);t/=np.hypot(*t);PP=m['P'][0]+t*(ss-s[0])[:,None]
            yy=np.interp(ss,s,y)
            if i: yy[0]=X[i-1][2]
            if i<len(X): yy[-1]=X[i][2]
            SEG.append((PP,yy,m['hw'],m['hw']>3))
    SEG+=reachout(SEG,F,T,a,b,name)
    # 道や広場まで車で行ける通りだけ残す（どこにもつながらない島の道は作らない）
    if SEG:
        dn_=[(lambda d,P_:np.c_[np.interp(np.arange(0,d[-1]+.5,1.),d,P_[:,0]),np.interp(np.arange(0,d[-1]+.5,1.),d,P_[:,1])])(np.r_[0,np.cumsum(np.hypot(*np.diff(P_,axis=0).T))],P_) for P_,_,_,_ in SEG];ii=np.concatenate([np.full(len(d),i) for i,d in enumerate(dn_)]);KS_=cKDTree(np.concatenate(dn_));ad=collections.defaultdict(set);root=set()
        for i,(P_,y_,hw_,_) in enumerate(SEG):
            for e_ in(0,-1):
                p=P_[e_];d_,k_=KRD.query(p);u_,v_=(p-F.c)@F.d,(p-F.c)@F.o
                if (d_<1.2 and RL[k_] and abs(RY[k_]-y_[e_])<.6) or (T is not None and abs(u_)<b+1 and 20.5<v_<32.5): root.add(i)
                for j in KS_.query_ball_point(p,4.4):
                    if ii[j]!=i: ad[i].add(int(ii[j]));ad[int(ii[j])].add(i)
        ok_=set(root);Q_=list(root)
        while Q_:
            for j in ad[Q_.pop()]:
                if j not in ok_: ok_.add(j);Q_.append(j)
        EXT['島を外した']+=len(SEG)-len(ok_);SEG=[g_ for i,g_ in enumerate(SEG) if i in ok_]
    L_=0
    for P_,y,hw,av in SEG:
        d=np.r_[0,np.cumsum(np.hypot(*np.diff(P_,axis=0).T))];L_+=d[-1];t=profile(P_);nn=np.c_[-t[:,1],t[:,0]]
        # タイルごとに切って出す
        kk=[tile((P_[i]+P_[min(i+1,len(P_)-1)])/2) for i in range(len(P_))];i=0
        while i<len(P_)-1:
            j=i+1
            while j<len(P_)-1 and kk[j]==kk[i]: j+=1
            if j-i>=1: V,P,LT=V_[kk[i]];ribbon(P_[i:j+1],y[i:j+1],hw,av,V,P)
            i=j
        qd=np.arange(0,d[-1]+.4,.8);PD=np.c_[np.interp(qd,d,P_[:,0]),np.interp(qd,d,P_[:,1])];ND=np.c_[np.interp(qd,d,nn[:,0]),np.interp(qd,d,nn[:,1])]   # すき間なく「通り」にする
        for v in np.arange(-hw+.7,hw-.69,.6): use(PD+ND*v)
        STC.append(np.c_[PD,np.full(len(PD),hw)])
        STP.append((name,P_))
    # 目印
    C0=np.array([F.w(0,15)])[0];LMk=[]
    for f in [t_[name] for t_ in(land.LM,land.LM2) if name in t_]+land.LM3.get(name,[]):
        l=L();bb=f(l,rng);hg=max(t_[:,1].max() for t_ in l.V.P);best=None
        for P_,y,hw,av in SEG:
            d=np.r_[0,np.cumsum(np.hypot(*np.diff(P_,axis=0).T))]
            for q in np.arange(bb[0]-6,d[-1]-bb[1]+6.1,4.):
                j=min(max(1,np.searchsorted(d,q)),len(P_)-1);t=P_[j]-P_[j-1];t/=max(1e-6,np.hypot(*t));p=P_[j-1]+t*(q-d[j-1])
                for s in(-1,1):
                    ez=np.array([-t[1],t[0]])*s;c=p+ez*(hw+.55);D=np.hypot(*(c+ez*bb[2]/2-C0))
                    if best and D>=best[0]: continue
                    if not tallok(c,hg): continue
                    q_=fits(c,ez,bb,None,2.4,9.)
                    if q_: best=(D,c,ez,q_[0],q_[2])
        if best is None:   # 通りに面していなくても、近くの空き地に
            for D,lm_ in [(d_,k_) for k_ in(2.4,5.,8.) for d_ in range(34,int(R*1.5),10)]:
                for an in np.arange(0,6.28,.35):
                    c=C0+D*np.array([math.cos(an),math.sin(an)]);ez=-(C0-c)/D
                    if not tallok(c,hg): continue
                    q_=fits(c,ez,bb,None,lm_,9.)
                    if q_: best=(D,c,ez,q_[0],q_[2]);break
                if best: break
        if best: _,c,ez,y,dr=best;put(plinth(l,bb,dr),c,ez,y);ex=np.array([ez[1],-ez[0]]);use(foot(c,ez,bb));LMk.append(round(best[0]));MARK.append((name,c+ez*bb[2]/2,y,hg))
        else: LMk.append('×')
    # レンタカー（車の作業台）：駅に近い通りに 1 か所
    f=nm(lambda l,r_:land.rentacar(l,r_),'rentacar');n0=cnt['rentacar']
    for lim in(1.25,2.4):
        for i in sorted(range(len(SEG)),key=lambda i:np.hypot(*(SEG[i][0]-C0).T).min()):
            if cnt['rentacar']==n0: P_,y,hw,av=SEG[i];lotsalong(P_,y,hw,lambda p:[f] if cnt['rentacar']==n0 else None,lim=lim)
    # 病院・学校は先に場所を取る
    if big or name in MID:
        for f in(kit.hospital,kit.school):
            done=False
            for z_ in rng.permutation(len(SEG)):
                P_,y,hw,av=SEG[z_]
                if done or np.hypot(*(P_.mean(0)-C0))<R*.42: continue
                n0=cnt[f.__name__];once=[0]
                def pk(p): 
                    return [f] if not once[0] and cnt[f.__name__]==n0 else None
                lotsalong(P_,y,hw,pk);done=cnt[f.__name__]>n0
    n=0;o=[(np.hypot(*(s_[0].mean(0)-C0)),i) for i,s_ in enumerate(SEG)]
    for _,i in sorted(o): P_,y,hw,av=SEG[i];n+=lotsalong(P_,y,hw,lambda p:zone(name,np.hypot(*(p-C0))/R))
    if not big and n<40: n+=scatter(name,C0,R,(70 if name in('熱海','伊東') else 45)-n)
    # 電柱
    for P_,y,hw,av in SEG:
        if av and big: continue
        d=np.r_[0,np.cumsum(np.hypot(*np.diff(P_,axis=0).T))]
        if d[-1]<24: continue
        t=profile(P_);k=max(1,round((d[-1]-6)/27));PO=[]
        for q in np.linspace(3,d[-1]-3,k+1): j=int(np.clip(np.searchsorted(d,q),0,len(P_)-1));nn=np.array([-t[j][1],t[j][0]]);PO.append((P_[j]+nn*(hw+.28),float(y[j]),nn))
        wires(PO,V_[tile(P_.mean(0))][0],1)
    print(name,'通り',round(L_),'m','建物',n,'目印まで',LMk,flush=True)
MARK=[]
# 駅前の点
PZD={p['name']:p for p in json.load(open('/home/claude/road/plaza.json'))}
use(FP)
MICH=[]
def roadlots(p):
    q=np.arange(0,p.L,3.);P_=p.at(q);y=p.h(q);g=RS.G(P_);ok=(np.abs(y-g)<1.15)&np.array([not any(a-12<x<b+12 for a,b,_ in p.tun) and not any(a-14<x<b+14 for a,b,*_ in p.xr) and not any(abs(x-c)<h+9 for c,_,h in p.gap) for x in q])
    if p.ic: ok&=q<p.L-150
    i=0
    while i<len(q):
        if not ok[i]: i+=1;continue
        j=i
        while j+1<len(q) and ok[j+1]: j+=1
        if j-i>=5: yield P_[i:j+1],y[i:j+1]
        i=j+1
# 道の駅：IC ごとに近い道で 1 か所（車の作業台を置く）
MPOS=[]
for c in IC:
    n0=cnt['mich'];nmn={'岐阜羽島':'一宮'}.get(c['n'],c['n']);C_=E_.at(c['q']);f=nm(lambda l,r_,t='道の駅 '+nmn:land.mich(l,r_,t),'mich');T_=[]
    for p in RO:
        for P_,y in roadlots(p): T_.append((float(np.hypot(*(P_-C_).T).min()),len(T_),P_,y))
    for lim in(1.6,3.,5.):
        for D_,_,P_,y in sorted(T_,key=lambda t:t[0]):
            if cnt['mich']>n0 or D_>1500: break
            for h_ in(0,1):
                def pk(x_): return [f] if cnt['mich']==n0 and np.hypot(*(x_-C_))<1600 else None
                k0=len(ALLP);lotsalong(P_[::-1] if h_ else P_,y[::-1] if h_ else y,4.,pk,lim=lim)
                if cnt['mich']>n0: MPOS.append((nmn,*M2[-1]));break
    MICH.append((nmn,cnt['mich']>n0))
pickle.dump(MPOS,open('/home/claude/town/mich2.pkl','wb'))
for name,ex in ST.items():
    big=name in BIG
    if name in PZD:
        p=PZD[name];F=Site.__new__(Site);F.c=np.array(p['c']);F.d=np.array(p['d']);F.o=np.array(p['o']);city(name,F,RAD.get(name,130),p)
    else:
        best=None
        for e in ex: F=Site(e,0,3);k=sum(good(F.w(u,v)) is not None for u in range(-60,61,15) for v in range(5,100,15));best=max(best,(k,id(F),F)) if best else (k,id(F),F)
        city(name,best[2],RAD.get(name,130),None)
# 駅前通りの、どこにもつながらない端：地面へ下ろす斜路か、車止め
_ne=0
for name,p in PZD.items():
    F=Site.__new__(Site);F.c=np.array(p['c']);F.d=np.array(p['d']);F.o=np.array(p['o']);T=p['T'];b=p['b']
    for sg,e in zip((-1,1),p.get('e',['J','J'])):
        if e!='E': continue
        q0=F.w(sg*b,27.2)
        if len(STP) and min(np.hypot(*(P_[i]-q0).T) for _,P_ in STP for i in(0,-1))<6.5: continue
        V,P,LT=V_[tile(q0)];_ne+=1;h=[ht(F.w(sg*(b+u),v))[0] for u in(5,9) for v in(24.,27.2,30.4)];g=float(np.median(h));n=max(4.,min(14.,abs(T-g)/.09));W=lambda u,v,y:(*F.w(sg*(b+u),v)[:1],y,F.w(sg*(b+u),v)[1])
        if abs(T-g)<1.4 and max(h)-min(h)<1. and KR.query(np.array([F.w(sg*(b+u),v) for u in(2,n) for v in(23.2,27.2,31.2)]))[0].min()>6 and KRD.query(np.array([F.w(sg*(b+u),27.2) for u in(2,n)]))[0].min()>5:
            ge=max(ht(F.w(sg*(b+n),v))[0] for v in(23.2,27.2,31.2))+.04
            for S_ in(V,P):
                S_.quad(W(0,23.2,T),W(n,23.2,ge),W(n,31.2,ge),W(0,31.2,T),ASP,(0,1,0))
                for v,s_ in((23.2,-1),(31.2,1)): S_.quad(W(0,v,T),W(n,v,ge),W(n,v,ge-2),W(0,v,T-3),(150,148,142),(F.o[0]*s_,0,F.o[1]*s_))
        else:
            l=L();l.box(-4,4,0,.8,-.6,-.2,(176,174,168));l.box(-4,4,.85,1.2,-.62,-.18,(238,238,234),False)
            for k in range(4): l.box(-4+2*k,-3+2*k,.84,1.21,-.63,-.17,(206,56,44),False)
            l.place(q0,F.d*sg,T,V,P,LT)
print('駅前通りの端',_ne);print('---- 道路沿い')
SX=np.array([[e['p'][0],e['p'][2]] for e in E]);KST=cKDTree(SX);TOLL=[c['road'].at(c['road'].L-118.) for c in IC if c.get('road') is not None];_x=0
print('道の駅',MICH)
for p in RO:
    for P_,y in roadlots(p):
        def pk(x):
            d=KST.query(x)[0];u=rng.random();v=math.sin(x[0]/97)+math.sin(x[1]/83+1.7)+math.sin((x[0]+x[1])/51)
            if d>260 and v<-.1: return None
            K=kit
            if d<260: return [K.shop,K.house] if u<.4 else [K.konbini,K.house] if u<.48 else [K.gas,K.house] if u<.53 else [K.zak,K.shop,K.house] if u<.65 else [K.house]
            return [K.konbini,K.house] if u<.06 else [K.gas,K.house] if u<.11 else [K.shop,K.house] if u<.25 else [K.shrine,K.house] if u<.28 else [K.house] if u<.8 else None
        lotsalong(P_,y,4.,pk,gap=(.6,7.),lim=3.)
        d=np.r_[0,np.cumsum(np.hypot(*np.diff(P_,axis=0).T))]
        if d[-1]>60:
            t=profile(P_);PO=[]
            for q in np.arange(4,d[-1]-3,30.): j=int(np.clip(np.searchsorted(d,q),0,len(P_)-1));nn=np.array([-t[j][1],t[j][0]]);PO.append((P_[j]+nn*5.1,float(y[j])-.2,nn))
            wires([o_ for o_ in PO if not taken(o_[0],.5)],V_[tile(P_.mean(0))][0],1)
print('---- 沿線の田畑')
def country():
    M=mid_c=RS.mid[:,[0,2]];S0=RS.S;ln=np.hypot(*(S0[:,1]-S0[:,0])[:,[0,2]].T);n=0;T_=0
    ord_=rng.permutation(len(S0))
    for i in ord_:
        if T_>2600: break
        a,b=S0[i];t=(b-a)[[0,2]]
        if ln[i]<.3: continue
        t=t/np.hypot(*t);m=((a+b)/2)[[0,2]];nn=np.array([-t[1],t[0]])
        if rng.random()>min(1,ln[i]/6): continue
        v=math.sin(m[0]/310+1)+math.sin(m[1]/270)+math.sin((m[0]-m[1])/190)
        for s in(-1,1):
            for k in range(int(rng.integers(1,4))):
                dd=13+k*24.5;w=30.;f=(lambda l,r_:kit.greenhouse(l,r_,4)) if v>1.5 and rng.random()<.5 else None
                c=m+nn*s*dd;ez=nn*s;q=[c+t*u+ez*z for u in(-15,-7,0,7,15) for z in(.5,8,15,22)];H=[]
                if KST.query(c)[0]<150: continue
                for p in q:
                    h=good(p,10.5)
                    if h is None or taken(p,3.) or KF.query(p)[0]<8 or KRD.query(p)[0]<6: H=None;break
                    H.append(h)
                if H is None or max(H)-min(H)>.62 or max(H)>24: break
                l=L();kd=int(rng.integers(4)) if rng.random()<.35 else (0 if v>0 else 1);y=max(H)-.05
                if f: f(l,rng);y+=.05
                else: kit.paddy(l,rng,w,23.4,kd)
                ex=np.array([ez[1],-ez[0]]);put(l,c,ez,y);use(foot(c,ez,(15,15,23.6)));cnt['田畑' if not f else 'ハウス']+=1;T_+=1
    # 集落
    for _ in range(420):
        i=rng.integers(len(M));a=rng.uniform(0,6.28);c=M[i]+rng.uniform(45,170)*np.array([math.cos(a),math.sin(a)])
        if KST.query(c)[0]<230: continue
        g=0
        for k in range(int(rng.integers(4,10))):
            q=c+rng.uniform(-38,38,2);an=round(rng.uniform(0,6.28)/.785)*.785+.2;ez=np.array([math.cos(an),math.sin(an)]);l,b,kn=fromp(kit.house if rng.random()<.6 else kit.machiya);z=fits(q,ez,b,None,2.2,11.)
            if z and z[0]<60: put(plinth(l,b,z[2]),q,ez,z[0]);ex=np.array([ez[1],-ez[0]]);use(foot(q,ez,b));cnt['集落の家']+=1
country()
print(dict(cnt))
print('通りの端',dict(EXT));pickle.dump(OPN,open('/home/claude/town/open.pkl','wb'));pickle.dump(STP,open('/home/claude/town/st.pkl','wb'));pickle.dump(RC_,open('/home/claude/town/rc.pkl','wb'));np.save('/home/claude/town/pts.npy',np.concatenate(ALLP));pickle.dump(MARK,open('/home/claude/town/mark.pkl','wb'))
INS={};os.system('rm -rf '+OD);os.makedirs(OD+'/meshes/sw_town');tot=[]
for (X,Y),(V,P,LT) in V_.items():
    if (X,Y) not in shore.tiles or not V.P: print('タイルなし',X,Y,len(V.P));continue
    o=np.array(center(X,Y));t=f'arid_island_{X}_{Y}';A,C=np.array(V.P)-[o[0],0,o[1]],np.array(V.C,np.uint8);fs=[]
    for i,s0 in enumerate(range(0,len(A),21840)): f=f'meshes/sw_town/{t}_x1_{i}.mesh';geo.write_mesh(A[s0:s0+21840],C[s0:s0+21840],OD+'/'+f);fs.append(f)
    ph=False
    if P.P: Q=geo.Soup();Q.P=list(np.array(P.P)-[o[0],0,o[1]]);Q.C=[(0,0,0)]*len(Q.P);ph=geo.write_phys(Q,f'{OD}/meshes/sw_town/{t}_x1.phys')
    LT=LT[:60]
    INS[t]=dict(meshes=[f'\t\t<mesh id="swx_x1_{i}" file_name="{f}">\n\t\t\t<transform/>\n\t\t</mesh>' for i,f in enumerate(fs)],physics_meshes=[f'\t\t<physics_mesh id="swx_x1_ph" file_name="meshes/sw_town/{t}_x1.phys">\n\t\t\t<transform/>\n\t\t</physics_mesh>'] if ph else [],
     lights_omni=[f'\t\t<light id="swx_lt{k}" radius="{r_}" is_render_halo="true">\n\t\t\t<transform 30="{x-o[0]:.3f}" 31="{y:.3f}" 32="{z-o[1]:.3f}"/>\n\t\t\t<color x="{c_[0]}" y="{c_[1]}" z="{c_[2]}"/>\n\t\t</light>' for k,(x,y,z,r_,c_) in enumerate(LT)]);tot.append((len(A),len(P.P),t))
json.dump(INS,open(OD+'/insert_town.json','w'),ensure_ascii=False);print('三角形',sum(a for a,_,_ in tot),'当たり',sum(b for _,b,_ in tot),sorted(tot)[-6:])
