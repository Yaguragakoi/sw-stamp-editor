# 車の出現場所：高速の SA・PA と、景色のよい所の駐車場。mesh.py から exec される（S_, P3, G, MR などを使う）
import math
from map1 import ll as _ll
# (日本語, 地図の名前, 経度, 緯度, 本線の番号)
SA=[('港北PA','Kohoku PA',139.548,35.521,0),('海老名SA','Ebina SA',139.402,35.431,0),('中井PA','Nakai PA',138.973,35.316,0),('富士川SA','Fujikawa SA',138.618,35.153,0),('日本坂PA','Nihonzaka PA',138.46,34.98,0),('牧之原SA','Makinohara SA',138.166,34.778,0),('浜名湖SA','Hamanako SA',137.601,34.763,0),('上郷SA','Kamigo SA',137.165,35.03,0),('養老SA','Yoro SA',136.58,35.33,0),('多賀SA','Taga SA',136.29,35.216,0),('大津SA','Otsu SA',135.87,34.998,0),('舞子PA','Maiko PA',135.02,34.595,0),
 ('談合坂SA','Dangozaka SA',139.06,35.63,1),('双葉SA','Futaba SA',138.50,35.697,1),('諏訪湖SA','Suwako SA',138.08,36.03,1),('駒ヶ岳SA','Komagatake SA',137.93,35.76,1),('恵那峡SA','Enakyo SA',137.41,35.46,1)]
# (日本語, 地図の名前, 道, 目あての点)
VIEW=[('下田港駐車場','Shimoda Port','国道135号',(18600,990)),('今井浜駐車場','Imaihama Beach','国道135号',(18930,1222)),('城ヶ崎海岸駐車場','Jogasaki Coast','国道135号',(19300,1570)),('川奈海岸駐車場','Kawana Coast','国道135号',(19690,2446)),('小田原海岸駐車場','Odawara Beach','国道135号',(20190,3290)),
 ('玄岳展望駐車場','Kurotake Viewpoint','伊豆スカイライン',(19480,2850)),('亀石峠駐車場','Kameishi Pass','伊豆スカイライン',(19440,2350)),('天城高原駐車場','Amagi Kogen','伊豆スカイライン',(19450,1950)),('函南駐車場','Kannami','熱函道路',(19450,3055)),
 ('諏訪湖畔駐車場','Lake Suwa','国道20号 諏訪',(17285,9130)),('湘南海岸駐車場','Shonan Coast','国道134号',(22300,3350)),('相模湖駐車場','Lake Sagami','国道20号 相模湖',(20900,5520)),('姨捨駐車場','Obasute Viewpoint','国道19号 長野',(18000,11600)),('安曇野駐車場','Azumino','国道19号 長野',(17100,11170)),('鳥居峠駐車場','Torii Pass','国道19号',(16600,9500)),('琵琶湖駐車場','Lake Biwa','国道21号',(8300,8080)),('浜松中田島駐車場','Nakatajima','国道152号',(13450,2650)),('豊川稲荷駐車場','Toyokawa Inari','国道151号',(11830,3900))]
_BG=[]
def lotgeo(kind): return (40.,24.,14.) if kind=='exp' else (24.,20.,4.)   # 半分の長さ、奥行き、入口のすりつけ
def okspot(p,q,sd,kind):
    L,D,tp=lotgeo(kind);W0=9. if kind=='exp' else float(p.W);a,b=q-L-tp-2,q+L+tp+2
    if a<(70 if kind=='exp' else 16) or b>p.L-(70 if kind=='exp' else 16): return None
    if any(u<b+20 and v>a-20 for u,v,_ in p.tun) or any(u<b+8 and v>a-8 for u,v,*_ in p.xr): return None
    if any(abs(c-q)<h+L+tp+(40 if kind=='exp' else 6) for c,_,h in p.gap): return None
    if p is ALL[0] and any(u-60<q<v+60 for u,v in SPAN): return None
    Q=np.linspace(a,b,13);y=p.h(Q);gr=np.abs(np.gradient(y,Q)).max();th=np.unwrap([math.atan2(*(p.at(k+1)-p.at(k))[::-1]) for k in Q])
    if gr>((.045 if p is XP[1] else .036) if kind=='exp' else .055) or np.ptp(th)>(.6 if kind=='exp' else .8): return None
    U,Vv=np.meshgrid(np.linspace(q-L,q+L,13),np.linspace(W0+1.,W0+D+1.5,8));P_=p.at(U.ravel(),sd*Vv.ravel());yr=p.h(U.ravel());g=G(P_)
    if MR.query(P_)[0].min()<9: return None
    for i in range(0,len(P_),3):
        for k in _AK.query_ball_point(P_[i],9.5):
            if _AP[k][4]!=next(j for j,o in enumerate(ALL) if o is p): return None
    if len(_FPT) and _FPT_K.query(P_)[0].min()<9: return None
    for c in _BG:
        if np.hypot(*(p.at(q,sd*(W0+D/2))-c)).min()<90: return None
    up=float((g-yr).max());dn=float((yr-g).max())
    if up>(5. if kind=='exp' else 4.5) or dn>((12. if p is XP[1] else 8.) if kind=='exp' else 6.) or g.min()<-20: return None
    return dn*.6+max(0,up)*1.5+gr*200+np.ptp(th)*20
_f='/home/claude/coast2/front_pts2.npy';_FPT=np.array([np.array(z['c'])+np.array(z['d'])*u+np.array(z['o'])*v for z in PZ.values() for u in range(-46,47,8) for v in range(0,34,8)]);_FPT_K=cKDTree(_FPT)
def glyphfit(s): return s
def lot(p,q0,sd,kind,name,en):
    L,D,tp=lotgeo(kind);W0=9. if kind=='exp' else float(p.W);W1=W0+D;R=lambda u,v,h=0.:P3(p,q0+u,sd*v,h);wall=[]
    edge=lambda u:W0+min(1.,max(0.,(L+tp-abs(u))/tp))*min(5.,D)   # 入口の線
    us=np.unique(np.r_[np.arange(-L-tp,-L,3.5),np.linspace(-L,L,int(L/2)+1),np.arange(L+tp,L,-3.5)])
    for a,b in zip(us[:-1],us[1:]):
        m=(a+b)/2;va,vb=edge(a),edge(b);S_.q(R(a,W0-.3,-.0),R(b,W0-.3,-.0),R(b,vb),R(a,va),AS2,(0,1,0),hit=True)
        if abs(m)>L: wall.append(((a,va),(b,vb)))
        else:
            for v0,v1 in((W0+5.,W0+5+(D-5)/2),(W0+5+(D-5)/2,W1)): S_.q(R(a,v0),R(b,v0),R(b,v1),R(a,v1),AS2,(0,1,0),hit=True)
            wall.append(((a,W1),(b,W1)))
    for s in(-1,1):
        for v0,v1 in((W0+5.,W0+5+(D-5)/2),(W0+5+(D-5)/2,W1)): wall.append(((s*L,v0),(s*L,v1)))
    C_=R(0,W0+D/2)
    for (a,va),(b,vb) in wall:   # 擁壁と柵
        A,B=R(a,va),R(b,vb);n=(A+B)/2-C_;n[1]=0;n/=np.linalg.norm(n);g=[min(float(G(x[[0,2]])[0]),x[1])-.8 for x in(A,B)];S_.q(A,B,(B[0],g[1],B[2]),(A[0],g[0],A[2]),CON2,n,hit=True)
        t=B-A;ln=np.hypot(t[0],t[2]);t2=np.array([t[0],t[2]])/ln;c=(A+B)/2;c2=c[[0,2]]-n[[0,2]]*.18;h0=min(A[1],B[1])
        S_.q(A,B,B+[0,.75,0],A+[0,.75,0],CON,n,hit=True);A1,B1=A-n*.3,B-n*.3;S_.q(A1,B1,B1+[0,.75,0],A1+[0,.75,0],CON,-n,hit=True);S_.q(A+[0,.75,0],B+[0,.75,0],B1+[0,.75,0],A1+[0,.75,0],(196,194,188),(0,1,0),hit=True)
    def ln(u0,u1,v0,v1,c=WHT):
        E_=np.linspace(u0,u1,max(1,int(math.ceil((u1-u0)/2.)))+1)
        for a_,b_ in zip(E_[:-1],E_[1:]):
            F_=np.linspace(v0,v1,max(1,int(math.ceil((v1-v0)/5.)))+1)
            for c_,d_ in zip(F_[:-1],F_[1:]): S_.q(R(a_,c_,.035),R(b_,c_,.035),R(b_,d_,.035),R(a_,d_,.035),c,(0,1,0))
    i=int(np.clip(np.searchsorted(p.d,q0),1,len(p.d)-1));t=p.t[i];nn=p.n[i]*sd
    def bx(u,v,hu,hv,z0,z1,c,hit=True,top=None): S_.box(p.at(q0+u,sd*v),t,nn,hu,hv,float(p.h(q0+u))+z0,float(p.h(q0+u))+z1,c,hit,top)
    # 本線との間の島
    if kind=='exp':
        for a,b in zip(np.arange(-22,22,4.),np.arange(-18,23,4.)): bx((a+b)/2,W0+2.6,2.02,1.,-.2,.28,CON,True,(112,140,78))
        for u in(-16,0,16): treeS(p.at(q0+u,sd*(W0+2.6)),float(p.h(q0+u))+.25,4.6)
    # 作業台の枠：奥行き 18.5 × 幅 16.5
    cu,cv=(17.,W1-10.6) if kind=='exp' else (11.5,W1-9.9);y4=[(cu-8.3,cu+8.3,cv-9.2,cv-8.95),(cu-8.3,cu+8.3,cv+8.95,cv+9.2),(cu-8.3,cu-8.05,cv-9.2,cv+9.2),(cu+8.05,cu+8.3,cv-9.2,cv+9.2)]
    for k in y4: ln(*k,(236,196,70))
    # 駐車ます
    e=cu-9.6;u=-L+1.4;hh=W1-5.4
    while u<e+.1: ln(u-.07,u+.07,hh,W1-.5);u+=3.1
    if kind=='exp':   # 売店とトイレ
        bx(-L+7.,W0+8.2,6.,2.6,-.4,3.6,(232,228,218),True,(120,132,142));bx(-L+7.,W0+8.2,6.3,2.9,3.3,3.75,(36,120,86) if True else 0,False);bx(-L+7.,W0+8.2,4.6,2.65,.5,2.6,(92,122,142),False)
        for k in range(3): bx(-L+15.+k*1.2,W0+7.4,.5,.42,0,1.85,((222,60,50),(40,96,176),(240,240,238))[k])
    else:
        bx(-L+4.,W1-8.2+.0,2.4,1.1,-.3,.45,(150,110,74),True) if False else None
        for k in(0,1): bx(-L+15.5+k*1.2,W1-6.4,.5,.42,0,1.85,((222,60,50),(40,96,176))[k]) if False else None
    # 看板
    su,sv=(L-3.,W0+1.6) if kind=='exp' else (cu+1.,W0+1.0);bs=p.at(q0+(su if kind=='exp' else -L+1.2),sd*sv);yb=float(p.h(q0+su));H=6.2 if kind=='exp' else 4.6
    S_.box(bs,t,nn,.14,.14,yb-.5,yb+H,STEEL);W_=2.6 if kind=='exp' else 2.1;S_.box(bs,t,nn,.12,W_*.5+.6,yb+H-2.6,yb+H,(28,86,164) if kind!='exp' else GRN,False)
    for f in(1,-1):
        c=bs+t*f*.15;S_.text('P',(c[0],yb+H-.85,c[1]),(t[0]*f,0,t[1]*f),1.35,WHT);S_.text(name,(c[0],yb+H-2.05,c[1]),(t[0]*f,0,t[1]*f),.62,WHT,W_+.75)
    for u in(-L+2.,e+.3,L-1.5): c=p.at(q0+u,sd*(W1-.9));y=float(p.h(q0+u));S_.box(c,t,nn,.08,.08,y,y+5.6,(96,100,106),False);S_.box(c-nn*.7,t,nn,.14,.75,y+5.6,y+5.75,(70,74,80),False);S_.L.append((c[0]-nn[0]*1.2,y+5.3,c[1]-nn[1]*1.2,13,(8,7.6,6.6)))
    p.gap.append((q0,sd,L+tp-.5));p.__dict__.setdefault('open',[]).append((q0-L-tp+2,q0+L+tp-2,sd))
    PTS[p.name]+=[p.at(q0+u,sd*v) for u in np.arange(-L-1,L+1.1,2.) for v in np.arange(W0,W1+2.1,2.)];_BG.append(p.at(q0,sd*(W0+D/2)))
    # 作業台：ますの手前の角（道に近い側の外）。向きは道から奥へ
    bu=cu-9.4;b=p.at(q0+bu,sd*(cv-5.));a=p.at(q0+cu,sd*cv);s=p.at(q0+bu-2.2,sd*(cv-6.5));qs=np.linspace(q0+cu-8,q0+cu+8,5);ya=float(p.h(qs).max())
    PARK.append(dict(name=name,en=en,b=b,by=float(p.h(q0+bu)),a=a,ay=ya,ez=nn,s=s,sy=float(p.h(q0+bu-2.2)),kind=kind))
def treeS(c,y,h):
    S_.box(c,np.array([1.,0]),np.array([0,1.]),.13,.13,y,y+h*.45,(98,78,58),False);ic=[(0,1,0)]+[(math.cos(a)*.95,.25,math.sin(a)*.95) for a in np.arange(5)*1.2566]+[(math.cos(a+.6)*.8,-.5,math.sin(a+.6)*.8) for a in np.arange(5)*1.2566];P=[np.array([c[0]+x*h*.32,y+h*.66+z*h*.34,c[1]+w*h*.32]) for x,z,w in ic];o=np.array([c[0],y+h*.66,c[1]])
    F=[(0,1+k,1+(k+1)%5) for k in range(5)]+[(1+k,6+k,1+(k+1)%5) for k in range(5)]+[(6+k,6+(k+1)%5,1+(k+1)%5) for k in range(5)]
    for f in F: m=sum(P[i] for i in f)/3;k=.8+.3*(m[1]-y)/h;S_.tri(*[P[i] for i in f],tuple(int(v*k) for v in(92,128,66)),m-o)
PARK=[]
def choose():
    SEL=[]
    for n,en,lo,la,x in SA:
        p=XP[x];g=np.array(_ll(lo,la));q0=float(p.d[np.hypot(*(p.l-g).T).argmin()]);C=[]
        for sd in(1,-1):
            c=[(okspot(p,q,sd,'exp'),q) for q in np.arange(q0-1100,q0+1101,14.)];c=[(s+abs(q-q0)*.014,q) for s,q in c if s is not None]
            if c: C.append((min(c),sd))
        if not C: print('× SA',n);continue
        (s,q),sd=min(C);SEL.append((next(i for i,o in enumerate(ALL) if o is p),float(q),sd,'exp',n,en));hold(p,q,sd,'exp');print(n,'上り' if sd<0 else '下り','q',round(q),'ずれ',round(q-q0),np.round(p.at(q)))
    for n,en,rd,g in VIEW:
        p=next((r for r in RO if r.name==rd),None)
        if p is None: print('× 道',rd);continue
        C=[]
        for sd in(1,-1):
            for q in np.arange(40,p.L-40,6.):
                D_=float(np.hypot(*(p.at(q)-np.array(g,float))))
                if D_>520: continue
                s=okspot(p,q,sd,'loc')
                if s is not None: C.append((s+D_*.02,q,sd))
        if not C: print('× 駐車場',n);continue
        s,q,sd=min(C);SEL.append((next(i for i,o in enumerate(ALL) if o is p),float(q),sd,'loc',n,en));hold(p,q,sd,'loc');print(n,'ずれ',round(float(np.hypot(*(p.at(q)-np.array(g,float))))),np.round(p.at(q)))
    pickle.dump(SEL,open('/home/claude/road/parksel.pkl','wb'));return SEL
def hold(p,q,sd,kind): L,D,tp=lotgeo(kind);p.gap.append((q,sd,L+tp-.5));_BG.append(p.at(q,sd*((9. if kind=='exp' else p.W)+D/2)))
def parks():
    for i,q,sd,kind,n,en in pickle.load(open('/home/claude/road/parksel.pkl','rb')): lot(ALL[i],q,sd,kind,n,en)
