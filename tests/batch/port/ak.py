# 空港・港の部品（kit.L の座標：x 横、y 上、z 奥。正面は z=0 の手前 -z 側）
import sys,math;sys.path[:0]=['/home/claude/town','/home/claude/models']
import numpy as np;from kit import *
GRY=(150,154,158);DGR=(70,74,80);STL=(186,190,194);YEL=(236,196,52);ORG=(226,112,44);RED=(196,48,44);BLU=(36,92,168);GLA=(86,118,138);CLN=(206,208,204);RUB=(34,34,36)
def pol(n,r,a0=0): return [(r*math.cos(a0+i*2*math.pi/n),r*math.sin(a0+i*2*math.pi/n)) for i in range(n)]
def loft(l,S,c,ax='z',hit=False,cap=True):
    """S:[(位置, 中心x, 中心y, 半径x, 半径y, 色 or None)] を z 方向（ax='x' なら x 方向）につなぐ"""
    n=14;R=[]
    f=(lambda a,b,q:(a,b,q)) if ax=='z' else (lambda a,b,q:(q,b,a))
    for q,cx,cy,rx,ry,*_ in S: R.append([f(cx+rx*math.cos(i*2*math.pi/n),cy+ry*math.sin(i*2*math.pi/n),q) for i in range(n)])
    for k in range(len(S)-1):
        col=S[k][5] if len(S[k])>5 and S[k][5] else c
        for i in range(n):
            j=(i+1)%n;a=(i+.5)*2*math.pi/n;w=f(math.cos(a),math.sin(a),0);cc=col[i] if isinstance(col,list) else col
            l.quad(R[k][i],R[k][j],R[k+1][j],R[k+1][i],cc,w)
    if cap:
        for k,s in((0,-1),(len(S)-1,1)):
            m=f(S[k][1],S[k][2],S[k][0])
            for i in range(n): l.tri(m,R[k][i],R[k][(i+1)%n],c,f(0,0,s))
def wing(l,root,tip,cr,ct,tr,tt,c,ax,up=(0,1,0)):
    """翼：root/tip は前縁の点、cr/ct 翼弦（+z へ）、tr/tt 厚さ。ax: 厚さの向き"""
    r=np.array(root,float);t=np.array(tip,float);A=np.array(ax,float);Z=np.array([0,0,1.])
    P=lambda p,ch,th:[p,p+Z*ch*.3+A*th/2,p+Z*ch,p+Z*ch*.3-A*th/2]
    a,b=P(r,cr,tr),P(t,ct,tt);W=[A-Z*.3,A+Z*.2,-A+Z*.2,-A-Z*.3]
    for i in range(4): j=(i+1)%4;l.quad(a[i],a[j],b[j],b[i],c,W[i])
    l.quad(*b,c,t-r)
def jet(l,x,z,y=0.,s=1.,liv=(BLU,(226,230,234)),face=1,hit=True,n=14):
    """中型旅客機（全長 37 m）。機首が face*(-z) を向く。z は機首の位置"""
    T=L();W=(240,242,242);tail,belly=liv;R=1.98;cy=3.35
    def ring(c_top,c_bot): return [c_bot if 3.5<=((i+.5)%14)<0 or math.sin((i+.5)*2*math.pi/14)<-.35 else c_top for i in range(14)]
    rb=ring(W,belly)
    loft(T,[(.0,0,cy-.45,.12,.12),(.5,0,cy-.36,.75,.7),(1.4,0,cy-.2,1.2,1.2),(2.8,0,cy-.05,1.68,1.72),(4.6,0,cy,R,R,rb),(24.5,0,cy,R,R,rb),(29,0,cy+.35,1.7,1.62,rb),(33,0,cy+.95,1.02,.98,tail),(36,0,cy+1.4,.42,.45,tail),(37.2,0,cy+1.55,.16,.18)],W)
    for i in(-1,1):   # 窓・扉・線
        for q in np.arange(5.8,28.6,1.02):
            if 14.3<q<15.2: continue
            h=.44;x_=R*math.cos(.2)+.012;T.quad((i*x_,cy+.28,q),(i*x_,cy+.28,q+.36),(i*(x_-.06),cy+.28+h,q+.36),(i*(x_-.06),cy+.28+h,q),(56,66,78),(i,.1,0))
        for q in(4.9,28.9): T.quad((i*2.0,cy-.95,q),(i*2.0,cy-.95,q+.85),(i*1.93,cy+.95,q+.85),(i*1.93,cy+.95,q),(210,214,218),(i,0,0))
        T.quad((i*.12,cy+.62,2.05),(i*.98,cy+.42,2.5),(i*1.12,cy+1.02,3.15),(i*.12,cy+1.22,2.8),(40,48,58),(i*.3,.5,-1));T.quad((i*1.0,cy+.42,2.52),(i*1.5,cy+.4,3.5),(i*1.28,cy+1.0,3.75),(i*1.14,cy+1.02,3.17),(40,48,58),(i,.4,-.4))
        wing(T,(i*1.6,cy-1.15,12.2),(i*17.0,cy+.35,20.6),6.6,1.6,.8,.24,(206,210,214),(0,1,0));wing(T,(i*17.0,cy+.35,20.6),(i*17.5,cy+2.3,21.9),1.6,.8,.16,.08,tail,(1,0,0))
        T.box(i*5.6-.12,i*5.6+.12,cy-2.0,cy-.95,13.2,16.6,(206,210,214),False)
        e=pol(12,1.08);E=[(11.0,1.0),(11.5,1.08),(13.2,1.06),(14.7,.7)]
        for k in range(3):
            for a,b in zip(e,e[1:]+e[:1]): r0,r1=E[k][1]/1.08,E[k+1][1]/1.08;T.quad((i*5.6+a[0]*r0,cy-2.15+a[1]*r0,E[k][0]),(i*5.6+b[0]*r0,cy-2.15+b[1]*r0,E[k][0]),(i*5.6+b[0]*r1,cy-2.15+b[1]*r1,E[k+1][0]),(i*5.6+a[0]*r1,cy-2.15+a[1]*r1,E[k+1][0]),(STL if k==0 else W if k==1 else GRY),(a[0]+b[0],a[1]+b[1],0))
        for a,b in zip(e,e[1:]+e[:1]): T.tri((i*5.6,cy-2.15,11.35),(i*5.6+a[0]*.88,cy-2.15+a[1]*.88,11.05),(i*5.6+b[0]*.88,cy-2.15+b[1]*.88,11.05),(44,46,50),(0,0,-1));T.tri((i*5.6,cy-2.15,15.4),(i*5.6+a[0]*.62,cy-2.15+a[1]*.62,14.7),(i*5.6+b[0]*.62,cy-2.15+b[1]*.62,14.7),(90,92,96),(0,0,1))
        wing(T,(i*.6,cy+.95,31.4),(i*6.2,cy+1.5,34.6),3.4,1.4,.34,.14,(206,210,214),(0,1,0))
        T.beam((i*3.7,.45,18.4),(i*3.5,cy-1.1,18.2),.24,STL)   # 主脚
        for q in(18.0,18.85): Tcyl(T,i*3.7,.52,q,.52,.62)
    wing(T,(0,cy+1.5,27.6),(0,cy+8.0,33.4),6.2,2.3,.42,.18,tail,(1,0,0));T.beam((0,.3,4.9),(0,cy-1.7,5.0),.18,STL);[Tcyl(T,q,.34,4.9,.34,.24) for q in(-.22,.22)]
    if hit:
        g=T.P;g.P=[];g.C=[];geo.box(g,-1.9,1.9,1.4,cy+1.9,1.4,33,W);geo.box(g,-16.5,16.5,cy-1.1,cy-.3,16.5,20.5,W);geo.box(g,-.2,.2,cy+1.5,cy+8,30,35.5,W)
        for i in(-1,1): geo.box(g,i*5.6-1,i*5.6+1,cy-3.2,cy-1.1,11,14.7,W)
    put_(l,T,x,y,z,0 if face>0 else math.pi,s)
def Tcyl(T,x,y,z,r,w,c=RUB):
    P=pol(10,r)
    for a,b in zip(P,P[1:]+P[:1]): T.quad((x-w/2,y+a[1],z+a[0]),(x-w/2,y+b[1],z+b[0]),(x+w/2,y+b[1],z+b[0]),(x+w/2,y+a[1],z+a[0]),c,(0,a[1]+b[1],a[0]+b[0]));[T.tri((x+s*w/2,y,z),(x+s*w/2,y+a[1],z+a[0]),(x+s*w/2,y+b[1],z+b[0]),(120,122,126),(s,0,0)) for s in(-1,1)]
def put_(l,T,x,y,z,phi=0.,s=1.):
    c,sn=math.cos(phi)*s,math.sin(phi)*s
    for A,B in((T.V,l.V),(T.P,l.P)):
        for t,co in zip(A.P,A.C): t=np.asarray(t);B.P.append(np.stack([x+t[:,0]*c-t[:,2]*sn,y+t[:,1]*s,z+t[:,0]*sn+t[:,2]*c],1));B.C.append(co)
    for a,b,q,r,co in T.LT: l.LT.append((x+a*c-q*sn,y+b*s,z+a*sn+q*c,r,co))
def cessna(l,x,z,y=0.,phi=0.,c=RED):
    T=L();W=(240,240,238);loft(T,[(0,0,1.35,.12,.12),(.25,0,1.35,.42,.42),(1.3,0,1.35,.56,.52),(2.2,0,1.55,.62,.72),(3.8,0,1.6,.6,.75),(5.2,0,1.5,.36,.42),(7.6,0,1.55,.12,.16)],W);T.box(-5.4,5.4,2.24,2.38,1.9,3.35,W,False);T.box(-5.4,-4.4,2.23,2.39,1.88,3.37,c,False);T.box(4.4,5.4,2.23,2.39,1.88,3.37,c,False);T.box(-1.7,1.7,1.52,1.6,6.8,7.7,W,False);wing(T,(0,1.6,6.2),(0,3.0,7.1),1.5,.8,.12,.08,c,(1,0,0))
    for i in(-1,1): T.beam((i*.5,1.2,2.2),(i*3.0,2.26,2.5),.07,STL);T.beam((i*.4,1.,2.9),(i*1.15,.3,3.0),.08,STL);Tcyl(T,i*1.2,.25,3.0,.25,.14);T.quad((i*.62,1.62,2.1),(i*.61,1.62,3.5),(i*.52,2.12,3.4),(i*.54,2.12,2.35),(56,70,84),(i,.2,0))
    T.quad((-.5,1.68,1.75),(.5,1.68,1.75),(.42,2.14,2.2),(-.42,2.14,2.2),(56,70,84),(0,.5,-1));T.beam((0,.25,.8),(0,1.1,.9),.08,STL);Tcyl(T,0,.22,.8,.22,.12);T.box(-.07,.07,.5,2.2,-.06,-.02,(50,50,54),False);geo.box(T.P,-.6,.6,.3,2.2,0,7.6,W);geo.box(T.P,-5.4,5.4,2.2,2.4,1.9,3.35,W);put_(l,T,x,y,z,phi)
def heli_(l,x,z,y=0.,phi=0.,c=(214,64,52)):
    T=L();W=(238,238,236);loft(T,[(0,0,1.5,.2,.2),(.6,0,1.55,.8,.75),(1.6,0,1.7,1.12,1.05),(4.2,0,1.75,1.14,1.12),(5.6,0,2.0,.7,.75),(7,0,2.2,.3,.34),(11.2,0,2.4,.16,.2)],W)
    T.quad((-.7,1.75,.62),(.7,1.75,.62),(.85,2.55,1.5),(-.85,2.55,1.5),(46,58,70),(0,.6,-1));[T.quad((i*1.15,1.7,1.7),(i*1.16,1.7,3.6),(i*1.0,2.4,3.6),(i*.98,2.4,1.8),(46,58,70),(i,.2,0)) for i in(-1,1)]
    T.box(-1.18,1.18,1.2,1.45,1.4,5,c,False,'ew');T.box(-.55,.55,2.75,3.25,2.2,4.6,c,False);T.beam((0,3.2,3.2),(0,3.75,3.2),.22,DGR);[T.beam((0,3.75,3.2),(5.6*math.cos(a),3.68,3.2+5.6*math.sin(a)),.2,(60,62,66),h=.05) for a in(.4,1.97,3.54,5.11)];wing(T,(0,2.3,10.4),(0,4.0,11.4),1.1,.6,.12,.08,c,(1,0,0));T.box(.16,.22,2.4,4.2,11.1,11.25,(60,62,66),False)
    for i in(-1,1): T.beam((i*1.15,.12,.8),(i*1.15,.12,4.8),.12,DGR);[T.beam((i*1.15,.12,q),(i*.7,.95,q),.09,DGR) for q in(1.7,3.8)]
    geo.box(T.P,-1.1,1.1,.6,2.8,.3,5.6,W);geo.box(T.P,-.2,.2,2,2.6,5.6,11.6,W);put_(l,T,x,y,z,phi)
# ---- 地上の車両 ----
def wheels(T,L_): [Tcyl(T,x,r,z,r,.28) for x,z,r in L_]
def fueltruck(l,x,z,y=0,phi=0):
    T=L();T.box(-1.2,1.2,.75,1.0,0,8.6,DGR);T.box(-1.2,1.2,.6,2.6,0,1.9,(238,238,236));T.pane('s',-1.05,1.05,1.55,2.35,-.02,(50,60,72));[T.pane(f,.35,1.5,1.55,2.3,q,(50,60,72)) for f,q in(('e',1.22),('w',-1.22))];loft(T,[(2.3,0,2.05,1.1,.95),(8.5,0,2.05,1.1,.95)],(214,218,220));T.box(-1.12,1.12,1.95,2.15,2.4,8.4,RED,False,'ew');T.box(-.3,.3,2.95,3.15,2.6,8.2,GRY,False);T.box(-1.2,1.2,0.6,1.1,8.6,8.7,RED,False);wheels(T,[(s*1.05,q,.45) for s in(-1,1) for q in(1.2,6.6,7.6)]);geo.box(T.P,-1.2,1.2,.3,3,0,8.6,DGR);put_(l,T,x,y,z,phi)
def tug(l,x,z,y=0,phi=0,carts=3,r=None):
    T=L();T.box(-.75,.75,.35,1.0,0,2.6,(240,200,70));T.box(-.7,.7,1.0,1.9,1.1,1.2,GLA,False);T.box(-.7,.7,1.85,1.95,1.1,2.4,WHT,False);[T.beam((s*.65,1.,2.3),(s*.65,1.9,2.3),.07,DGR) for s in(-1,1)];wheels(T,[(s*.7,q,.32) for s in(-1,1) for q in(.5,2.1)]);z0=3.1;C=[(60,90,150),(150,60,60),(80,80,84),(170,140,90),(60,120,90),(200,200,196)]
    for i in range(carts):
        T.box(-.8,.8,.5,.62,z0,z0+2.7,GRY);T.beam((0,.5,z0-.5),(0,.5,z0),.08,DGR);wheels(T,[(s*.65,q,.24) for s in(-1,1) for q in(z0+.4,z0+2.3)])
        for a in range(3):
            for b in range(2): h=.45+.12*((a*7+b*3+i)%3);T.box(-.7+b*.74,-.06+b*.74,.62,.62+h,z0+.15+a*.84,z0+.9+a*.84,C[(a*2+b+i)%6],False)
        T.box(-.8,.8,.62,1.7,z0,z0+.05,GRY,False,'nsew');T.box(-.8,.8,.62,1.7,z0+2.65,z0+2.7,GRY,False,'nsew');T.box(-.82,.82,1.7,1.78,z0-.05,z0+2.75,(60,110,170),False);z0+=3.2
    geo.box(T.P,-.8,.8,.2,1.7,0,z0-.5,GRY);put_(l,T,x,y,z,phi)
def pushback(l,x,z,y=0,phi=0):
    T=L();T.box(-1.4,1.4,.45,1.35,0,6.2,(238,206,70));T.box(-1.3,.1,1.35,2.35,.5,2.0,WHT);T.pane('s',-1.2,0,1.5,2.2,.47,(50,60,72));T.pane('w',.6,1.9,1.5,2.2,-1.33,(50,60,72));T.beam((0,.5,6.2),(0,.4,9.4),.16,RED);wheels(T,[(s*1.15,q,.55) for s in(-1,1) for q in(1.3,4.9)]);[T.box(-1.42,1.42,.5,.75,q,q+.5,(40,40,42),False,'ew') for q in(.3,1.6,2.9,4.2,5.5)];geo.box(T.P,-1.4,1.4,.3,2.2,0,6.2,GRY);put_(l,T,x,y,z,phi)
def bus(l,x,z,y=0,phi=0,c=(230,120,50),name=None):
    T=L();T.box(-1.25,1.25,.4,3.1,0,10.6,WHT);T.box(-1.27,1.27,.7,1.5,.1,10.5,c,False,'ew');[T.pane(f,.5,10.1,1.7,2.65,q,(52,62,74)) for f,q in(('e',1.27),('w',-1.27))];T.pane('s',-1.1,1.1,1.3,2.6,-.03,(52,62,74));T.pane('s',-.9,.9,2.7,3.0,-.03,(250,200,90));T.pane('n',-.9,.9,1.7,2.6,10.63,(52,62,74));T.box(-.8,.8,3.1,3.35,3,6,CLN,False);wheels(T,[(s*1.05,q,.48) for s in(-1,1) for q in(2.2,7.9)]);T.P.P=[];T.P.C=[];geo.box(T.P,-1.25,1.25,.3,3.1,0,10.6,WHT);put_(l,T,x,y,z,phi)
def truck(l,x,z,y=0,phi=0,c=(60,110,180),box=(200,90,60),L20=False):
    """コンテナトレーラー（トラクター＋シャーシ）"""
    T=L();T.box(-1.2,1.2,.7,2.9,0,2.2,c);T.pane('s',-1.05,1.05,1.65,2.6,-.03,(46,56,68));[T.pane(f,.4,1.6,1.7,2.55,q,(46,56,68)) for f,q in(('e',1.22),('w',-1.22))];T.box(-1.15,1.15,.45,.75,-.1,.1,DGR,False);T.box(-1.1,1.1,2.9,3.3,.8,2.1,c,False);T.box(-.5,.5,.7,1.05,2.2,14.6,DGR);Z=6.1 if L20 else 12.1
    if box:
        T.box(-1.22,1.22,1.12,3.7,2.5,2.5+Z,box)
        for q in np.arange(2.9,2.4+Z,.62): [T.box(s*1.22-.03,s*1.22+.03,1.3,3.55,q,q+.3,sh(box,.86),False,'ew' ) for s in(-1,1)]
        T.pane('n',-1.05,1.05,1.3,3.5,2.5+Z+.02,sh(box,.9));[T.box(q-.04,q+.04,1.25,3.55,2.5+Z,2.56+Z,STL,False,'new') for q in(-.6,-.2,.2,.6)]
    wheels(T,[(s*1.05,q,.5) for s in(-1,1) for q in(1.1,3.6,11.0,12.3,13.6)]);[T.box(s*1.1-.15,s*1.1+.15,.9,1.05,3,14.4,DGR,False) for s in(-1,1)];T.P.P=[];T.P.C=[];geo.box(T.P,-1.2,1.2,.3,3.7 if box else 1.1,0,14.6,c);put_(l,T,x,y,z,phi)
def forklift(l,x,z,y=0,phi=0):
    T=L();T.box(-.6,.6,.3,1.15,.9,2.9,(236,150,40));[T.beam((a,.9,b),(a,2.15,b),.07,DGR) for a in(-.55,.55) for b in(1.1,2.5)];T.box(-.62,.62,2.1,2.2,1,2.6,DGR,False);[T.beam((a,.1,.75),(a,2.7,.75),.1,DGR) for a in(-.35,.35)];[T.box(a-.07,a+.07,.12,.18,-.5,.75,DGR,False) for a in(-.3,.3)];wheels(T,[(s*.55,q,.33) for s in(-1,1) for q in(1.2,2.5)]);T.box(-.5,.5,.2,1.2,-.45,.5,(180,140,96),False);geo.box(T.P,-.6,.6,.2,2.1,.7,2.9,ORG);put_(l,T,x,y,z,phi)
# ---- 灯火・標識 ----
def edgelight(l,x,z,y=0,c=(120,170,255),L_=False): l.box(x-.05,x+.05,y,y+.32,z-.05,z+.05,YEL,False,'nsew');l.box(x-.13,x+.13,y+.32,y+.55,z-.13,z+.13,c,False);L_ and l.light(x,y+.5,z,5,L_)
def twysign(l,t,x,z,y=0,phi=0,black=False):
    T=L();w=.55+.62*len(t);T.box(-w/2,w/2,.35,1.35,-.12,.12,(40,40,42) if black else YEL,False);[T.box(a-.05,a+.05,0,.35,-.05,.05,GRY,False) for a in(-w*.35,w*.35)];[T.text(t,0,.85,q,.72,YEL if black else (30,30,32),f) for q,f in((-.13,'s'),(.13,'n'))];put_(l,T,x,y,z,phi)
def windsock(l,x,z,y=0):
    l.beam((x,y,z),(x,y+6,z),.16,WHT,True)
    for i in range(5): a,b=.55-.07*i,.55-.07*(i+1);c=ORG if i%2==0 else WHT;P=pol(8,1.);[l.quad((x+.2+i*.75,y+5.7-.05*i*i+p[1]*a,z+p[0]*a),(x+.2+i*.75,y+5.7-.05*i*i+q[1]*a,z+q[0]*a),(x+.95+i*.75,y+5.7-.05*(i+1)**2+q[1]*b,z+q[0]*b),(x+.95+i*.75,y+5.7-.05*(i+1)**2+p[1]*b,z+p[0]*b),c,(0,p[1]+q[1],p[0]+q[0])) for p,q in zip(P,P[1:]+P[:1])]
    l.light(x,y+6.2,z,8,(14,2,1))
def papi(l,x,z,y=0,phi=0):
    T=L()
    for i in range(4): a=i*3.;T.box(a-.7,a+.7,.25,.7,-.5,.5,ORG,False);T.box(a-.55,a+.55,.32,.62,-.54,-.5,(255,240,230) if i<2 else (255,70,50),False);T.box(a-.5,a-.4,0,.25,-.3,.3,GRY,False);T.box(a+.4,a+.5,0,.25,-.3,.3,GRY,False);T.light(a,.6,-1.2,7,(12,11,9) if i<2 else (14,2,1))
    put_(l,T,x,y,z,phi)
def lamp(l,x,z,y=0,h=9.,two=True,hit=True):
    l.box(x-.3,x+.3,y-.2,y+.5,z-.3,z+.3,CONC,hit);l.beam((x,y+.4,z),(x,y+h,z),.17,STL,hit)
    for s in((-1,1) if two else (1,)): l.beam((x,y+h-.1,z),(x+s*1.5,y+h+.15,z),.1,STL);l.box(x+s*1.3-.45,x+s*1.3+.45,y+h+.05,y+h+.2,z-.18,z+.18,DGR,False);l.flat(x+s*1.3-.38,x+s*1.3+.38,z-.14,z+.14,y+h+.04,(255,250,225))
    l.light(x,y+h-.6,z,13,(9,8.4,7))
def fence(l,a,b,y=0,h=2.4,c=(170,176,178),step=2.6):
    a=np.array(a,float);b=np.array(b,float);D=np.hypot(*(b-a));n=max(1,int(D/step))
    for i in range(n+1): p=a+(b-a)*i/n;l.beam((p[0],y,p[1]),(p[0],y+h,p[1]),.07,c)
    for q in(.1,h*.5,h-.05): l.beam((a[0],y+q,a[1]),(b[0],y+q,b[1]),.05,c)
    nn=(b-a)[::-1]*[1,-1]
    for i in range(n*2): p=a+(b-a)*i/(2*n);q=a+(b-a)*(i+1)/(2*n);l.beam((p[0],y+.1,p[1]),(q[0],y+h-.05,q[1]),.025,c);l.beam((q[0],y+.1,q[1]),(p[0],y+h-.05,p[1]),.025,c)
    l.P.quad((a[0],y,a[1]),(b[0],y,b[1]),(b[0],y+h,b[1]),(a[0],y+h,a[1]),c,(nn[0],0,nn[1]));l.P.quad((a[0],y,a[1]),(b[0],y,b[1]),(b[0],y+h,b[1]),(a[0],y+h,a[1]),c,(-nn[0],0,-nn[1]))
def line_(l,P,w,y,c,dash=None):
    for a,b in zip(P[:-1],P[1:]):
        a,b=np.array(a,float),np.array(b,float);D=np.hypot(*(b-a));u=(b-a)/max(D,1e-6);n=np.array([-u[1],u[0]])*w/2;q=0.
        while q<D-.05:
            e=min(D,q+(dash[0] if dash else D));p0,p1=a+u*q,a+u*e;l.quad((p0[0]-n[0],y,p0[1]-n[1]),(p1[0]-n[0],y,p1[1]-n[1]),(p1[0]+n[0],y,p1[1]+n[1]),(p0[0]+n[0],y,p0[1]+n[1]),c,(0,1,0));q=e+(dash[1] if dash else 0)
def arc_(c,r,a0,a1,n=8): return [(c[0]+r*math.cos(math.radians(a0+(a1-a0)*i/n)),c[1]+r*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
# ---- 建物 ----
def bridge_(l,x,y,z0,z1,h=4.2,sx=0.):
    """搭乗橋：z0（建物）から z1（機体）へ（z1<z0）。sx：先の横ずれ"""
    m=z0-3.2;l.cyl(x,m,1.9,y,y+h+2.9,(214,216,216),12,True);l.box(x-1.5,x+1.5,y+h,y+h+2.7,m,z0+.2,(206,210,212),True,'tbsew')
    a=np.array([x,m-1.4]);b=np.array([x+sx,z1]);D=np.hypot(*(b-a));u=(b-a)/D;n=np.array([-u[1],u[0]])
    for q0,q1,w,hh,c in((0,D*.55,1.35,2.55,(226,228,228)),(D*.5,D-1.6,1.18,2.3,(214,218,220))):
        P=lambda q,s,k:(a[0]+u[0]*q+n[0]*s*w,y+k,a[1]+u[1]*q+n[1]*s*w)
        for hit in(True,): l.quad(P(q0,-1,h+hh),P(q1,-1,h+hh),P(q1,1,h+hh),P(q0,1,h+hh),c,(0,1,0),True);l.quad(P(q0,-1,h),P(q1,-1,h),P(q1,1,h),P(q0,1,h),sh(c,.7),(0,-1,0),True);[l.quad(P(q0,s,h),P(q1,s,h),P(q1,s,h+hh),P(q0,s,h+hh),c,(n[0]*s,0,n[1]*s),True) for s in(-1,1)]
        k=max(2,int((q1-q0)/2.2))
        for i in range(k): qa=q0+(q1-q0)*(i+.15)/k;qb=q0+(q1-q0)*(i+.85)/k;[l.quad(*[(p[0]+n[0]*s*.03,p[1],p[2]+n[1]*s*.03) for p in(P(qa,s,h+1.),P(qb,s,h+1.),P(qb,s,h+1.95),P(qa,s,h+1.95))],GLA,(n[0]*s,0,n[1]*s)) for s in(-1,1)]
    e=a+u*(D-.7);l.cyl(e[0],e[1],1.7,y+h-.1,y+h+2.6,(120,126,132),10,True);l.box(e[0]-1.5,e[0]+1.5,y+h,y+h+2.5,e[1]-1.4,e[1],(60,64,70),False,'tbsew')
    w_=a+u*(D-4.);[l.beam((w_[0]+n[0]*s*1.5,y+.6,w_[1]+n[1]*s*1.5),(w_[0]+n[0]*s*1.5,y+h,w_[1]+n[1]*s*1.5),.3,STL,True) for s in(-1,1)];[Tcyl(l,w_[0]+n[0]*s*1.5,y+.5,w_[1]+n[1]*s*1.5,.5,.45) for s in(-1,1)];l.box(w_[0]-1.8,w_[0]+1.8,y+h-.5,y+h-.1,w_[1]-.25,w_[1]+.25,STL,False)
def terminal(l,r,W,D,name,en,y=0.,gates=(),c1=(206,210,212),c2=(48,96,150),nose=42.):
    """旅客ターミナル。正面（-z）が駐機場、裏（+z）が車寄せ"""
    w=W/2;H=11.2;l.box(-w-1.5,w+1.5,y-1.,y+.12,-1.,D+9,CONC);l.box(-w,w,y+.12,y+4.4,1.2,D-.6,(188,190,190));l.box(-w,w,y+4.4,y+4.9,-.4,D+.4,c1);n=int(W/3.)
    # 1 階：荷さばき・車寄せの柱
    for i in range(n+1): x=-w+W*i/n;l.box(x-.22,x+.22,y+.12,y+4.4,-.2,.25,c1,False,'nsew')
    for i in range(0,n,2): x=-w+W*(i+.5)/n;l.pane('s',x-1.1,x+1.1,y+.2,y+3.4,1.15,(110,116,122));[l.pane('s',x-1.1,x+1.1,y+.2+k*.8,y+.26+k*.8,1.12,(84,88,94)) for k in range(5)]
    # 2・3 階：総ガラスと桟
    l.box(-w,w,y+4.9,y+H,.4,D-.2,GLA)
    for f,p,e in(('s',.4,-.06),('n',D-.2,.06)):
        for i in range(n*2+1): x=-w+W*i/(n*2);l.box(x-.06,x+.06,y+4.9,y+H,min(p,p+e*2),max(p,p+e*2),(226,230,232),False,'nsew')
        for h in(6.6,8.2,9.8): l.box(-w,w,y+h-.05,y+h+.05,min(p,p+e*1.6),max(p,p+e*1.6),(226,230,232),False,'tbns')
    for s in(-1,1):
        for q in np.arange(1.5,D-1,2.): l.box(min(s*w,s*(w+.1)),max(s*w,s*(w+.1)),y+4.9,y+H,q-.06,q+.06,(226,230,232),False,'new')
    # 波打つ屋根
    m=max(3,round(W/16));pr=lambda t:math.sin(t*math.pi)*2.1
    for i in range(m):
        x0=-w-1.2+(W+2.4)*i/m;x1=-w-1.2+(W+2.4)*(i+1)/m;k=8;X=[x0+(x1-x0)*j/k for j in range(k+1)];Y=[y+H+.25+pr(j/k) for j in range(k+1)]
        for a,b,p,q in zip(X[:-1],X[1:],Y[:-1],Y[1:]):
            l.quad((a,p,-3.),(b,q,-3.),(b,q,D+4.6),(a,p,D+4.6),(228,232,234),(0,1,0),True);l.quad((a,p-.35,-3.),(b,q-.35,-3.),(b,q-.35,D+4.6),(a,p-.35,D+4.6),(196,200,204),(0,-1,0))
            for z,s in((-3.,-1),(D+4.6,1)): l.quad((a,p-.35,z),(b,q-.35,z),(b,q,z),(a,p,z),c2,(0,0,s));l.quad((a,y+H,z*.0+(.4 if s<0 else D-.2)),(b,y+H,.4 if s<0 else D-.2),(b,q-.3,.4 if s<0 else D-.2),(a,p-.3,.4 if s<0 else D-.2),GLA,(0,0,s))
        for z in(-1.6,D+3.4): l.beam((x0,y+4.9,.4 if z<0 else D-.2),(x0,Y[0]-.2,z),.22,WHT)
    # 車寄せのひさしと看板
    l.box(-w*.86,w*.86,y+4.5,y+4.8,D-.2,D+7.4,(226,230,232),True,'tbnsew')
    for x in np.arange(-w*.8,w*.81,8.): l.cyl(x,D+6.6,.22,y+.12,y+4.5,STL,8,True)
    for x in np.arange(-w*.75,w*.76,W*.25): l.pane('n',x-2.2,x+2.2,y+.15,y+3.,D-.55,(150,186,200));l.box(x-2.6,x+2.6,y+3.1,y+3.8,D-.5,D-.3,c2,False);l.text(f'{int((x+w)/(W*.25))+1}番のりば' if 0 else '入口',x,y+3.45,D-.28,.5,WHT,'n')
    for x in np.arange(-w*.6,w*.61,12.): l.light(x,y+4.2,D+4,9,(9,8.6,7.6))
    l.box(-len(name)*1.35-1,len(name)*1.35+1,y+H+2.7,y+H+5.6,D*.5-.3,D*.5+.3,c2,False,'tbnsew');[l.text(name,0,y+H+4.45,D*.5+q,1.7,WHT,f) for q,f in((-.32,'s'),(.32,'n'))];[l.text(en,0,y+H+3.2,D*.5+q,.55,WHT,f) for q,f in((-.32,'s'),(.32,'n'))];[l.beam((x,y+H+.8,D*.5),(x,y+H+2.8,D*.5),.2,STL) for x in(-len(name),0,len(name))]
    for i in range(int(W/14)): x=-w+7+14*i;l.box(x-1.6,x+1.6,y+H+2.2,y+H+3.5,D*.72,D*.72+2.4,(196,198,198),False)
    for i,(gx,sx) in enumerate(gates):
        bridge_(l,gx,y,0.,-(nose-31.),sx=sx);l.box(gx-4.4,gx-2.6,y+5.6,y+7.4,-.5,-.3,YEL,False);l.text(str(i+1),gx-3.5,y+6.5,-.52,1.3,(30,30,32),'s')
def hangar(l,r,W,D,H,name,y=0.,c=(214,218,220),c2=BLU,open_=.55):
    """格納庫：正面 -z。扉は少し開いている"""
    w=W/2;pr=[(-w,H*.72),(-w*.62,H*.92),(0,H),(w*.62,H*.92),(w,H*.72)];l.box(-w-.6,w+.6,y-1.,y+.06,-1,D+.6,CONC)
    for s in(-1,1): l.box(min(s*w,s*(w-.3)),max(s*w,s*(w-.3)),y,y+H*.72,0,D,c);[l.box(min(s*w,s*(w+.18)),max(s*w,s*(w+.18)),y,y+H*.72,q-.15,q+.15,sh(c,.88),False,'new') for q in np.arange(.2,D+.1,D/10)];[l.pane('e' if s>0 else 'w',q,q+D/10-.8,y+H*.5,y+H*.62,s*(w+.03),GLA) for q in np.arange(.5,D-1,D/10)]
    for (a,p),(b,q) in zip(pr[:-1],pr[1:]):
        l.quad((a,y+p,-.8),(b,y+q,-.8),(b,y+q,D+.6),(a,y+p,D+.6),sh(c,1.06),(0,1,0),True);l.quad((a,y+p-.4,0),(b,y+q-.4,0),(b,y+q-.4,D),(a,y+p-.4,D),sh(c,.8),(0,-1,0))
        for z,s in((-.02,-1),(D+.02,1)): l.quad((a,y+H*.6,z),(b,y+H*.6,z),(b,y+q-.05,z),(a,y+p-.05,z),c2 if s<0 else c,(0,0,s),True)
    for q in np.arange(D*.1,D,D*.2):   # 小屋組
        for (a,p),(b,p2) in zip(pr[:-1],pr[1:]): l.beam((a,y+p-1.2,q),(b,y+p2-1.2,q),.16,STL);l.beam((a,y+p-1.2,q),(b,y+p2-.4,q),.1,STL)
    l.box(-w,w,y,y+H*.6,D-.3,D,c);n=6;dw=W*(1-open_)/2/3
    for s in(-1,1):
        for i in range(3): x=s*(w-dw*(i+.5));l.box(x-dw/2,x+dw/2,y+.05,y+H*.6,.15+.35*i,.4+.35*i,sh(c,.96-.05*i));[l.box(x-dw/2+.2,x+dw/2-.2,y+h,y+h+.12,.1+.35*i,.16+.35*i,sh(c,.8),False,'tbs') for h in np.arange(1.2,H*.6-.4,1.6)];l.pane('s',x-dw*.3,x+dw*.3,y+H*.38,y+H*.5,.13+.35*i,GLA)
    l.box(w-3.4,w+.0,y,y+.01,0,0,c,False);l.text(name,0,y+H*.76,-.1,H*.12,WHT,'s',mx=W*.8);[l.light(x,y+H*.62,D*.5,16,(8,8,7.4)) for x in(-w*.5,w*.5)]
    for x in(-w*.7,0,w*.7): l.box(x-1.2,x+1.2,y+H*.98-abs(x)/w*H*.1,y+H*1.04,D*.4,D*.4+2.4,(180,184,186),False)
def firestation(l,r,y=0.):
    l.box(-13,13,y-1,y+.05,-6,12.5,CONC);l.box(-12,12,y,y+6.2,0,12,(206,86,64));l.box(-12.2,12.2,y+5.4,y+6.4,-.3,12.3,WHT,False);[ (l.pane('s',x-2.,x+2.,y+.1,y+4.2,-.04,(196,200,202)),[l.pane('s',x-1.7,x+1.7,y+.6+k*1.1,y+1.2+k*1.1,-.06,GLA) for k in(1,2)]) for x in(-8.6,-3.4,1.8)];l.text('空港消防',-3,y+5.9,-.34,.7,RED,'s');l.box(6,11.6,y,y+13,3,8.6,(214,96,72));win(l,r,'s',6.4,11.2,y+7.5,y+9.,3,2);l.box(5.7,11.9,y+13,y+13.5,2.7,8.9,WHT,False)
    T=L();T.box(-1.4,1.4,.7,3.1,0,9,(204,44,40));T.pane('s',-1.2,1.2,1.7,2.7,-.03,(50,60,72));T.box(-1.42,1.42,1.2,1.5,.2,8.8,WHT,False,'ew');T.beam((0,3.5,1.2),(0,3.7,4.6),.24,STL);T.box(-1.,1.,3.1,3.4,5,8.6,GRY,False);wheels(T,[(s*1.25,q,.6) for s in(-1,1) for q in(1.7,5.6,7.4)]);put_(l,T,-8.6,y,-10.5,0)
def tank(l,x,z,R,H,y=0,c=(226,228,226),name=None):
    l.cyl(x,z,R,y,y+H,c,24,True);l.cyl(x,z,R+.12,y+H-.3,y+H,GRY,24);l.cyl(x,z,R*.98,y+H,y+H+.7,sh(c,1.02),24,r1=R*.15);[l.cyl(x,z,R+.03,y+H*k,y+H*k+.12,sh(c,.86),24,top=False) for k in(.33,.66)]
    P=pol(24,R+.05);[l.beam((x+a[0],y+H,z+a[1]),(x+a[0],y+H+1.1,z+a[1]),.05,STL) for a in P[::2]];[l.beam((x+a[0],y+H+1.05,z+a[1]),(x+b[0],y+H+1.05,z+b[1]),.05,STL) for a,b in zip(P[::2],P[2::2]+P[:1])]
    for i in range(14): a=-.3+i*.16;h=H*i/14;l.box(x+(R+.5)*math.cos(a)-.5,x+(R+.5)*math.cos(a)+.5,y+h,y+h+.08,z+(R+.5)*math.sin(a)-.4,z+(R+.5)*math.sin(a)+.4,STL,False)
def tankfarm(l,r,nx,nz,R,H,y=0.,name='燃料'):
    g=2*R+4;X=nx*g/2;Z=nz*g
    for i in range(nx):
        for j in range(nz): tank(l,-X+g*(i+.5),g*(j+.5),R,H,y)
    for a,b,c,d in((-X-1,X+1,-.6,-.3),(-X-1,X+1,Z+.3,Z+.6),(-X-1.3,-X-1,-.6,Z+.6),(X+1,X+1.3,-.6,Z+.6)): l.box(a,b,y-.3,y+1.,c,d,CONC)
    for j in range(nz): l.beam((-X-.5,y+.6,g*(j+.5)-R-1.2),(X+.5,y+.6,g*(j+.5)-R-1.2),.3,(196,170,60));[l.beam((-X+g*(i+.5),y+.6,g*(j+.5)-R-1.2),(-X+g*(i+.5),y+.6,g*(j+.5)-R+.1),.24,(196,170,60)) for i in range(nx)]
def radar(l,x,z,y=0,h=15.):
    for sx in(-1,1):
        for sz in(-1,1): l.beam((x+sx*2,y,z+sz*2),(x+sx*1.4,y+h,z+sz*1.4),.22,ORG if 0 else STL,True)
    for k in range(4): a,b=h*k/4,h*(k+1)/4;[ (l.beam((x-1.7,y+a,z+s*1.7),(x+1.7,y+b,z+s*1.7),.1,STL),l.beam((x+s*1.7,y+a,z-1.7),(x+s*1.7,y+b,z+1.7),.1,STL)) for s in(-1,1)]
    l.box(x-2.2,x+2.2,y+h,y+h+.2,z-2.2,z+2.2,GRY);l.cyl(x,z,.5,y+h+.2,y+h+1.6,WHT,8);S=8
    for i in range(S): a0=-3.6+7.2*i/S;a1=-3.6+7.2*(i+1)/S;f=lambda a:(a*a)*.09;l.quad((x+a0,y+h+1.4,z-1.1+f(a0)),(x+a1,y+h+1.4,z-1.1+f(a1)),(x+a1,y+h+3.8,z-.7+f(a1)),(x+a0,y+h+3.8,z-.7+f(a0)),(224,120,60),(0,.2,-1));l.quad((x+a0,y+h+1.4,z-1.05+f(a0)),(x+a1,y+h+1.4,z-1.05+f(a1)),(x+a1,y+h+3.8,z-.65+f(a1)),(x+a0,y+h+3.8,z-.65+f(a0)),(200,204,206),(0,-.2,1))
    l.light(x,y+h+4.2,z,10,(14,2,1))
def localizer(l,x,z,y=0,phi=0):
    T=L();[ (T.beam((a,0,0),(a,2.2,0),.08,ORG),T.beam((a,2.1,-1.4),(a,2.1,1.),.06,ORG),[T.beam((a-.4,2.1,q),(a+.4,2.1,q),.04,ORG) for q in(-1.2,-.5,.2,.8)]) for a in np.arange(-9,9.1,2.25)];put_(l,T,x,y,z,phi)
def carpark(l,r,nx,nz,y=0.,fill=.6,name='P'):
    """nx 台 × nz 列（1 列は背中合わせ 2 台）"""
    W=nx*2.7;Z=nz*17.;l.flat(-W/2-3,W/2+3,0,Z,y+.05,ASP,True)
    for j in range(nz):
        z=j*17.+3.2
        for i in range(nx+1): x=-W/2+i*2.7;l.flat(x-.06,x+.06,z,z+10.4,y+.07,WHT)
        l.flat(-W/2,W/2,z+5.14,z+5.26,y+.07,WHT)
        for i in range(nx):
            for q in(2.6,7.8):
                if r.random()<fill: car(l,r,-W/2+(i+.5)*2.7,z+q,y=y+.05)
        for x in(-W/2-.9,W/2+.9): l.box(x-.7,x+.7,y,y+.22,z,z+10.4,CONC,False);tree(l,r,x,z+2.5,y+.2,4.4);tree(l,r,x,z+8,y+.2,4.)
        lamp(l,0,z+5.2,y+.05,8.)
def busstop(l,x,z,y=0,t='連絡バス'):
    l.box(x-3,x+3,y+2.5,y+2.65,z,z+1.7,(210,214,216),False,'tbnsew');[l.beam((x+a,y,z+1.6),(x+a,y+2.5,z+1.6),.09,STL) for a in(-2.8,0,2.8)];l.box(x-2.9,x+2.9,y+.4,y+2.3,z+1.6,z+1.64,(170,196,206),False);l.box(x-2.,x+2.,y+.4,y+.5,z+1.,z+1.45,(150,110,76),False);l.beam((x+3.6,y,z+.2),(x+3.6,y+2.7,z+.2),.08,STL);l.cyl(x+3.6,z+.2,.42,y+2.4,y+2.44,(232,130,50),10);l.box(x+3.2,x+4.,y+1.5,y+2.5,z+.16,z+.24,WHT,False);l.text(t,x+3.6,y+2.1,z+.14,.2,(40,60,110),'s',mx=.7)
