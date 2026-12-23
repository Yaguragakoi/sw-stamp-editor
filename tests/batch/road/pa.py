# 車の出現場所：高速の SA・PA と、景色のよい所の駐車場。mesh.py から exec される（S_, P3, G, MR などを使う）
import math
from map1 import ll as _ll
# (日本語, 地図の名前, 経度, 緯度, 本線の番号)
SA=[('港北PA','Kohoku PA',139.548,35.521,0),('海老名SA','Ebina SA',139.402,35.431,0),('中井PA','Nakai PA',138.973,35.316,0),('富士川SA','Fujikawa SA',138.618,35.153,0),('日本坂PA','Nihonzaka PA',138.46,34.98,0),('牧之原SA','Makinohara SA',138.166,34.778,0),('浜名湖SA','Hamanako SA',137.601,34.763,0),('上郷SA','Kamigo SA',137.165,35.03,0),('養老SA','Yoro SA',136.58,35.33,0),('多賀SA','Taga SA',136.29,35.216,0),('大津SA','Otsu SA',135.87,34.998,0),('舞子PA','Maiko PA',135.02,34.595,0),
 ('談合坂SA','Dangozaka SA',139.06,35.63,1),('双葉SA','Futaba SA',138.50,35.697,1),('諏訪湖SA','Suwako SA',138.08,36.03,1),('駒ヶ岳SA','Komagatake SA',137.93,35.76,1),('恵那峡SA','Enakyo SA',137.41,35.46,1)]
# (日本語, 地図の名前, 道, 目あての点)
VIEW=[('下田港駐車場','Shimoda Port','国道135号',(18600,990)),('今井浜駐車場','Imaihama Beach','国道135号',(18930,1222)),('城ヶ崎海岸駐車場','Jogasaki Coast','国道135号',(19300,1570)),('川奈海岸駐車場','Kawana Coast','国道135号',(19690,2446)),('小田原海岸駐車場','Odawara Beach','国道135号',(20190,3290)),
 ('玄岳展望駐車場','Kurotake Viewpoint','伊豆スカイライン',(19480,2850)),('亀石峠駐車場','Kameishi Pass','伊豆スカイライン',(19440,2350)),('天城高原駐車場','Amagi Kogen','伊豆スカイライン',(19450,1950)),('函南駐車場','Kannami','熱函道路',(19450,3055)),
 ('諏訪湖畔駐車場','Lake Suwa','国道20号 諏訪',(17285,9130)),('湘南海岸駐車場','Shonan Coast','国道134号',(22300,3350)),('相模湖駐車場','Lake Sagami','国道20号 相模湖',(20900,5520)),('碓氷峠駐車場','Usui Pass','国道18号 碓氷',(20300,9990)),('日光街道駐車場','Nikko Kaido','日光街道',(25330,10250)),('姨捨駐車場','Obasute Viewpoint','国道19号 長野',(18000,11600)),('安曇野駐車場','Azumino','国道19号 長野',(17100,11170)),('鳥居峠駐車場','Torii Pass','国道19号',(16600,9500)),('琵琶湖駐車場','Lake Biwa','国道21号',(8300,8080)),('浜松中田島駐車場','Nakatajima','国道152号',(13450,2650)),('豊川稲荷駐車場','Toyokawa Inari','国道151号',(11830,3900))]
_BG=[]
import sys as _sy;_sy.path.insert(0,'/home/claude/road')
from pageo import *
import pageo as _pg
def okspot(p,q,sd,kind):
    E_=ext(kind);W0=9. if kind[:3]=='exp' else float(p.W);a,b=q-E_-2,q+E_+2
    if a<(60 if kind[:3]=='exp' else 14) or b>p.L-(60 if kind[:3]=='exp' else 14): return None
    if any(u<b+14 and v>a-14 for u,v,_ in p.tun) or any(u<b+8 and v>a-8 for u,v,*_ in p.xr): return None
    if any(abs(c-q)<h+E_+(25 if kind[:3]=='exp' else 6) for c,_,h in p.gap): return None
    if p is ALL[0] and any(u-60<q<v+60 for u,v in SPAN): return None
    Q=np.linspace(a,b,25);y=p.h(Q);gr=np.abs(np.gradient(y,Q)).max();th=np.unwrap([math.atan2(*(p.at(k+1)-p.at(k))[::-1]) for k in Q])
    if gr>((.05 if p is XP[1] else .038) if kind[:3]=='exp' else .055) or np.ptp(th)>(.75 if kind[:3]=='exp' else .8): return None
    U,Vv=area(kind,W0,4.);k=Vv>W0+.5;U,Vv=U[k],Vv[k];P_=p.at(q+U,sd*Vv);yr=p.h(q+U);g=G(P_)
    if MR.query(P_)[0].min()<8: return None
    me=next(j for j,o in enumerate(ALL) if o is p)
    for i in range(0,len(P_),2):
        for k in _AK.query_ball_point(P_[i],9.):
            if _AP[k][4]!=me: return None
    if len(_FPT) and _FPT_K.query(P_)[0].min()<9: return None
    for c in _BG:
        if np.hypot(*(p.at(q,sd*(W0+16))-c)).min()<(200 if kind[:3]=='exp' else 90): return None
    up=np.maximum(0,g-yr);dn=np.maximum(0,yr-g);mu,md=(9.,13.) if kind[:3]=='exp' else (5.5,7.)
    if up.max()>mu or dn.max()>md or g.min()<-20: return None
    return float(dn.max()*.5+up.max()*.7+dn.mean()+up.mean()*1.5+gr*200+np.ptp(th)*12)
_f='/home/claude/coast2/front_pts2.npy';_FPT=np.array([np.array(z['c'])+np.array(z['d'])*u+np.array(z['o'])*v for z in PZ.values() for u in range(-46,47,8) for v in range(0,34,8)]);_FPT_K=cKDTree(_FPT)
def lot(p,q0,sd,kind,name,en):
    W0=9. if kind[:3]=='exp' else float(p.W);dr=float(sd);E_=ext(kind);X=kind[:3]=='exp';Z=.72 if kind=='expc' else 1.;small=Z<1   # 左側通行：v>0 の側は +q へ進む
    R=lambda u,v,h=0.:P3(p,q0+dr*u,sd*v,h);IN=lambda u:float(inner(kind,u,W0));OU=lambda u:float(outer(kind,u,W0));C0=lambda u,v:p.at(q0+dr*u,sd*v);Y0=lambda u:float(p.h(q0+dr*u))
    us=np.unique(np.r_[np.arange(-E_,E_+.1,2.),E_]).round(3)
    def strip(u0,u1,f0,f1,c,h=0.,n=1,hit=True):
        U=[u0]+[u for u in us if u0<u<u1]+[u1]
        for a,b in zip(U[:-1],U[1:]):
            for k in range(n):
                g=lambda u,t:f0(u)+(f1(u)-f0(u))*t
                S_.q(R(a,g(a,k/n),h),R(b,g(b,k/n),h),R(b,g(b,(k+1)/n),h),R(a,g(a,(k+1)/n),h),c,(0,1,0),hit=hit)
    K=lambda v:(lambda u:v)
    # 舗装（島の内側はあけて緑地に）
    if X:
        for s in(-1,1):
            a,b=(-E_,-88.*Z) if s<0 else (88.*Z,E_);strip(a,b,K(W0-.3),K(W0),AS2,-.025);strip(a,b,K(W0),OU,AS2)
        strip(-88.*Z,88.*Z,IN,OU,AS2,n=5)
        isl=lambda u:max(W0+.02,IN(u)-.25);strip(-88.*Z,88.*Z,K(W0+.02),isl,(116,142,82),.02)
        U=[u for u in us if -80*Z<=u<=80*Z]
        for a,b in zip(U[:-1],U[1:]):   # 縁石
            A,B=R(a,IN(a)),R(b,IN(b));A1,B1=R(a,IN(a)-.25),R(b,IN(b)-.25);h=np.array([0,.16,0]);n=(A-A1);n[1]=0;S_.q(A-[0,.2,0],B-[0,.2,0],B+h,A+h,CON,n,hit=True);S_.q(A+h,B+h,B1+h,A1+h,(196,194,188),(0,1,0),hit=True);S_.q(A1+h,B1+h,B1-h,A1-h,CON,-n,hit=True)
        for u in np.array((-58,-44,-30,-16,-2,12,26,40,54))[::2 if small else 1]*Z: treeS(C0(u,(W0+IN(u))/2+.6),Y0(u),4.8+(u*7%5)*.25)
    else: strip(-E_,E_,K(W0-.3),K(W0),AS2,-.025);strip(-E_,E_,K(W0),OU,AS2,n=5)   # 道の下にもぐる分は少し下げる（ちらつき防止）
    # 外まわり：擁壁と低い壁
    c0=R(0,W0+12)
    for a,b in zip(us[:-1],us[1:]):
        if OU((a+b)/2)<W0+.8: continue
        A,B=R(a,OU(a)),R(b,OU(b));t=B-A;n=np.array([-t[2],0,t[0]]);n/=np.linalg.norm(n);m=(A+B)/2;n=n if n@(m-c0)>0 or abs(a)>60 and n@(m-R((a+b)/2,W0))>0 else -n;g=[min(float(G(x[[0,2]])[0]),x[1])-.9 for x in(A,B)];h=np.array([0,.7,0]);A1,B1=A-n*.3,B-n*.3
        S_.q(A,B,(B[0],g[1],B[2]),(A[0],g[0],A[2]),CON2,n,hit=True);S_.q(A,B,B+h,A+h,CON,n,hit=True);S_.q(A1,B1,B1+h,A1+h,CON,-n,hit=True);S_.q(A+h,B+h,B1+h,A1+h,(196,194,188),(0,1,0),hit=True)
    def ln(u0,v0,u1,v1,w=.14,c=WHT,dash=None):   # 線（どの向きでも）
        L_=math.hypot(u1-u0,v1-v0);x,y=(u1-u0)/L_,(v1-v0)/L_;n=max(1,int(math.ceil(L_/1.8)));T=[(k/n,(k+1)/n) for k in range(n)] if not dash else [(a/L_,min(1,(a+dash[0])/L_)) for a in np.arange(0,L_,sum(dash))]
        for a,b in T: S_.q(*[R(u0+(u1-u0)*t-y*w/2*s,v0+(v1-v0)*t+x*w/2*s,.035) for t,s in((a,-1),(b,-1),(b,1),(a,1))],c,(0,1,0))
    def curve(f,a,b,w=.16,c=WHT,dash=None):
        U=np.arange(a,b,2.)
        for i,u in enumerate(U):
            if dash and i%2: continue
            e=min(b,u+2.);ln(u,f(u),e,f(e),w,c)
    def arrow(u,v,s=1.):
        ln(u-1.8*s,v,u+.5*s,v,.24);S_.tri(R(u+.4*s,v-.6,.035),R(u+.4*s,v+.6,.035),R(u+1.9*s,v,.035),WHT,(0,1,0))
    def bx(u,v,hu,hv,z0,z1,c,hit=True,top=None):
        i=int(np.clip(np.searchsorted(p.d,q0+dr*u),1,len(p.d)-1));S_.box(C0(u,v),p.t[i],p.n[i]*sd,hu,hv,Y0(u)+z0,Y0(u)+z1,c,hit,top)
    def lampp(u,v):
        i=int(np.clip(np.searchsorted(p.d,q0+dr*u),1,len(p.d)-1));c=C0(u,v);t=p.t[i];nn=p.n[i]*sd;y=Y0(u);S_.box(c,t,nn,.09,.09,y,y+6.4,(96,100,106),False)
        for s in(-1,1): S_.box(c+nn*s*.8,t,nn,.14,.6,y+6.4,y+6.55,(70,74,80),False)
        S_.L.append((c[0],y+6.1,c[1],15,(9,8.6,7.6)))
    def bench(u,v): bx(u,v,.85,.22,.42,.5,(150,110,74));bx(u-.6,v,.05,.18,0,.42,(80,84,90),False);bx(u+.6,v,.05,.18,0,.42,(80,84,90),False)
    def board(u,v,lines,H,w,hh,col):   # 走ってくる車に向けた標識
        def busy(u_):
            c_=np.asarray(C0(u_,v))[:2];return any(np.hypot(*(o_.at(np.arange(0,o_.L,2.))-c_).T).min()<float(getattr(o_,'W',3) if o_.kind!='exp' else 9.)+.9 for o_ in ALL if o_ is not p and np.hypot(*(o_.l-c_).T).min()<30)
        for du in(0,-12,-24,-36,12,24,-50):   # ランプや側道の中に柱を立てない
            if not busy(u+du): u=u+du;break
        else: return
        i=int(np.clip(np.searchsorted(p.d,q0+dr*u),1,len(p.d)-1));t=p.t[i];nn=p.n[i];c=C0(u,v);y=Y0(u);f=-t*dr;S_.box(c-f*.2,t,nn,.12,.12,y-.6,y+H,STEEL);S_.box(c,t,nn,.07,w/2,y+H-hh,y+H,col,False)
        for k,(tx,sz) in enumerate(lines): S_.text(tx,(c[0]+f[0]*.1,y+H-hh*(k+.5)/len(lines),c[1]+f[1]*.1),(f[0],0,f[1]),sz,WHT,w*.88)
    if X:
        # 本線との境・ランプの線
        for s in(-1,1):
            a,b=(-124.*Z,-90.*Z) if s<0 else (90.*Z,124.*Z);curve(K(W0-.95+.3),a,b,.3,WHT,(1,1));curve(lambda u:OU(u)-.55,(-118. if s<0 else 64.)*Z,(-64. if s<0 else 118.)*Z,.16);curve(lambda u:IN(u)+.5,(-84. if s<0 else 50.)*Z,(-50. if s<0 else 84.)*Z,.16)
            for k in range(5): u=s*(83*Z-k*2.4);v1=max(W0+.1,IN(u)-.35);v0=W0+.05;(v1-v0>.5) and ln(u,v0,u-s*1.2,v1,.4)   # 分岐の先のゼブラ
        [arrow(s_*100*Z,11.2) for s_ in(-1,1)];[arrow(s_*68*Z,(IN(68*Z)+OU(68*Z))/2) for s_ in(-1,1)]
        for u in((-24,0,24) if small else (-36,-10,16,40)): arrow(u,20.8)
        ln(-46*Z,24.8,46*Z,24.8,.14,WHT,(2.5,2.5))
        # 奥：歩道・売店・トイレ・緑地
        V1,V2=43.5,46.5;H_=29. if small else 40.;SW=9.6 if small else 13.;S0=-6. if small else 0.;TU=15.5 if small else 25.5
        strip(-H_,H_,K(V1),K(V2),(176,172,162),.0+.14)
        for a,b in zip(np.arange(-H_,H_-.1,2.),np.arange(-H_+2,H_+.1,2.)): bx((a+b)/2,V1+.1,1.01,.12,-.1,.15,CON)
        bx(-H_,45,.12,1.5,-.1,.15,CON);bx(H_,45,.12,1.5,-.1,.15,CON)
        for a,b in((-H_,S0-SW-2),(S0+SW+3,TU-6),(TU+6,H_)):
            if b>a: strip(a,b,K(V2),K(DV-1.2),(116,142,82),.14)
        strip(S0-SW-2,S0+SW+3,K(V2),K(DV-1.2),(176,172,162),.14);strip(TU-6,TU+6,K(V2),K(DV-1.2),(176,172,162),.14)
        # 売店（ガラス張り、ひさし、看板）
        WL_=(236,231,220);RF=(74,92,108);bx(S0,50.2,SW,3.0,0,4.3,WL_,True);bx(S0,50.0,SW+.8,4.1,4.3,4.75,RF);bx(S0,50.2,SW-1,2.4,4.75,5.6,(222,216,204),False)
        nk=int((SW-2.)/1.5);[bx(S0+(k-(nk-1)/2)*3.,47.17,1.3,.05,.45,3.3,(92,122,142),False) for k in range(nk)]
        bx(S0,46.4,3.2,.12,3.4,4.6,(196,64,44),False)
        i=int(np.clip(np.searchsorted(p.d,q0+dr*S0),1,len(p.d)-1));f=-p.n[i]*sd;c=C0(S0,46.2);S_.text('売店・食堂',(c[0],Y0(S0)+4.0,c[1]),(f[0],0,f[1]),.78,WHT,5.8)
        for k,u in enumerate((-SW+1.2,-SW+2.4,SW-2.4,SW-1.2)): bx(S0+u,46.7,.5,.38,.14,2.0,((222,60,50),(40,96,176),(240,240,238),(60,140,90))[k])
        # トイレ
        bx(TU,50.4,5.4,2.6,0,3.5,(226,230,232),True);bx(TU,50.2,6.0,3.4,3.5,3.85,(52,112,150));bx(TU-2.5,47.75,1.1,.05,.14,2.5,(60,110,180),False);bx(TU+2.5,47.75,1.1,.05,.14,2.5,(206,84,96),False);c=C0(TU,47.6);S_.text('トイレ',(c[0],Y0(TU)+3.05,c[1]),(f[0],0,f[1]),.62,(50,60,80),3.)
        for u in((-26.,-20.,25.5) if small else (-37,-30,-22.,35.,38.)): treeS(C0(u,50.5),Y0(u)+.14,5.2)
        for u in((-23.,) if small else (-33.5,-26,-18.)): bench(u,48.)
        # 小型車のます（直角）：歩道の前
        n=8 if small else 12;u0=1.
        for k in range(n+1): ln(u0+k*3.2,37.6,u0+k*3.2,43.3)
        ln(u0,37.6,u0+n*3.2,37.6,.1) if False else None
        S_.q(R(u0+.2,38.2,.03),R(u0+3.,38.2,.03),R(u0+3.,43.2,.03),R(u0+.2,43.2,.03),(58,104,170),(0,1,0))   # 思いやります
        # 大型車のます（斜め 60 度）
        for k in range(2 if small else 4): a=(-9. if small else -19.)+k*4.6;ln(a,29.,a+6.6,29.+11.4,.16)
        # 車の作業台の場所
        cu,cv,bu,bv=(-20.,34.6,-10.4,41.6) if small else (-33.,34.6,-23.2,41.6)
        for u,v in(((-H_-1.6,45.),(2.,45.),(H_-1.,45.)) if small else ((-43,44.6),(-20,44.9),(8.,45.),(38.5,45.)))+((-6.,16.),(-50.*Z,16.),(50.*Z,16.)): lampp(u,v)
        board(-84,W0+2.6,[('P',2.),(name,.95),('出口',.8)],7.6,4.6,4.2,GRN);board(-170,W0+1.6,[('P',1.6),(name,.9)],6.2,4.4,2.9,GRN)
    else:
        for a,b in((-34.,-15.),(15.,34.)): curve(K(W0-.55),a,b,.14,WHT,(1,1))
        for a,b in zip(np.arange(-13,13,2.),np.arange(-11,14,2.)): bx((a+b)/2,W0+1.7,1.01,.9,-.15,.24,CON,True,(116,142,82))
        for u in(-9,0,9): treeS(C0(u,W0+1.7),Y0(u)+.2,3.8)
        arrow(-20,W0+4.2);arrow(20,W0+4.2)
        for k in range(8): ln(-3.+k*3.1,W0+17.6,-3.+k*3.1,W0+23.4)
        cu,cv,bu,bv=-14.2,W0+14.2,-4.6,W0+13.
        bx(24.6,W0+16.5,.12,2.4,0,0.1,CON,False) if False else None
        for u in(-23.5,-4.,22.5): lampp(u,W0+23.3)
        board(-15.5,W0+1.9,[('P',1.3),(name,.6)],4.6,3.6,2.3,(28,86,164))
    for a,b,c,d in((cu-8.4,cv-9.4,cu+8.4,cv-9.4),(cu-8.4,cv+9.4,cu+8.4,cv+9.4),(cu-8.4,cv-9.4,cu-8.4,cv+9.4),(cu+8.4,cv-9.4,cu+8.4,cv+9.4)): ln(a,b,c,d,.24,(236,196,70))
    if X: 
        for s in(-1,1): p.gap.append((q0+s*109.*Z,sd,21.5*Z))
    else: p.gap.append((q0,sd,E_-1.))
    p.__dict__.setdefault('open',[]).append((q0-E_+3,q0+E_-3,sd))
    U,V=area(kind,W0,2.);PTS[p.name]+=[p.at(q0+dr*u,sd*v) for u,v in zip(U,V)]+([p.at(q0+dr*u,sd*(float(OU(u))+1.6)) for u in us]);_BG.append(p.at(q0,sd*(W0+16)))
    i=int(np.clip(np.searchsorted(p.d,q0+dr*cu),1,len(p.d)-1));ya=max(float(p.h(q0+dr*(cu+k))) for k in(-8,0,8))
    PARK.append(dict(name=name,en=en,b=C0(bu,bv),by=Y0(bu),a=C0(cu,cv),ay=ya,ez=p.n[i]*sd,s=C0(bu+2.6,bv),sy=Y0(bu+2.6),kind=kind))
def treeS(c,y,h):
    S_.box(c,np.array([1.,0]),np.array([0,1.]),.13,.13,y,y+h*.45,(98,78,58),False);ic=[(0,1,0)]+[(math.cos(a)*.95,.25,math.sin(a)*.95) for a in np.arange(5)*1.2566]+[(math.cos(a+.6)*.8,-.5,math.sin(a+.6)*.8) for a in np.arange(5)*1.2566];P=[np.array([c[0]+x*h*.32,y+h*.66+z*h*.34,c[1]+w*h*.32]) for x,z,w in ic];o=np.array([c[0],y+h*.66,c[1]])
    F=[(0,1+k,1+(k+1)%5) for k in range(5)]+[(1+k,6+k,1+(k+1)%5) for k in range(5)]+[(6+k,6+(k+1)%5,1+(k+1)%5) for k in range(5)]
    for f in F: m=sum(P[i] for i in f)/3;k=.8+.3*(m[1]-y)/h;S_.tri(*[P[i] for i in f],tuple(int(v*k) for v in(92,128,66)),m-o)
PARK=[]
def choose():
    SEL=[]
    for n,en,lo,la,x in SA:
        p=XP[x];g=np.array(_ll(lo,la));q0=float(p.d[np.hypot(*(p.l-g).T).argmin()]);C=[]
        for kd in('exp','expc'):
            for sd in(1,-1):
                c=[(okspot(p,q,sd,kd),q) for q in np.arange(q0-(700 if kd=='exp' else 1300),q0+(701 if kd=='exp' else 1301),12.)];c=[(s+abs(q-q0)*.014,q) for s,q in c if s is not None]
                if c: C.append((min(c),sd,kd))
            if C: break
        if not C: print('× SA',n);continue
        (s,q),sd,kd=min(C);SEL.append((next(i for i,o in enumerate(ALL) if o is p),float(q),sd,kd,n,en));hold(p,q,sd,kd);print(n,kd,'上り' if sd<0 else '下り','q',round(q),'ずれ',round(q-q0),np.round(p.at(q)))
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
def hold(p,q,sd,kind): p.gap.append((q,sd,ext(kind)));_BG.append(p.at(q,sd*((9. if kind[:3]=='exp' else p.W)+16)))
def parks():
    for i,q,sd,kind,n,en in pickle.load(open('/home/claude/road/parksel.pkl','rb')): lot([o for o in ALL if not getattr(o,'added',False)][i],q,sd,kind,n,en)
