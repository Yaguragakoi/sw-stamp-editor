# 港の仕上げ：空いている岸壁の上に、倉庫・トレーラー・照明塔・フォークリフトなど。防波堤に消波ブロックと灯台。係船柱と防舷材。タグボート・漁船 → out_pt
import sys,os,re,json,math,pickle;sys.path[:0]=['/home/claude/road','/home/claude/port','/home/claude/town','/home/claude/models','/home/claude/yk'];sys.argv=['x']
import numpy as np;from scipy import ndimage as nd;from ak import *;import geo;from dem import center
OD='/home/claude/out_pt';r=np.random.default_rng(20)
CTC=[(190,70,60),(60,110,170),(70,140,90),(214,150,50),(200,200,196),(90,96,104),(40,60,110),(150,60,50)]
def tetra(l,x,y,z,R,rr):
    """消波ブロック（四本足）"""
    q=rr.normal(size=(3,3));q,_=np.linalg.qr(q);D=np.array([(1,1,1),(1,-1,-1),(-1,1,-1),(-1,-1,1)])/3**.5@q;c=sh((158,156,148),rr.uniform(.86,1.08));o=np.array([x,y,z])
    for d in D:
        u=np.cross(d,[0,1,0] if abs(d[1])<.9 else [1,0,0]);u/=np.linalg.norm(u);v=np.cross(d,u);n=5;A=[o+d*R*.1+(u*math.cos(k*2*math.pi/n)+v*math.sin(k*2*math.pi/n))*R*.36 for k in range(n)];B=[o+d*R+(u*math.cos(k*2*math.pi/n)+v*math.sin(k*2*math.pi/n))*R*.22 for k in range(n)]
        for k in range(n): j=(k+1)%n;l.quad(A[k],A[j],B[j],B[k],c,(A[k]+A[j])/2-o-d*R*.1);l.tri(o+d*R,B[k],B[j],sh(c,1.06),d)
def soko(l,rr,W,D,name,c):
    """倉庫：荷さばきの扉とひさし"""
    w=W/2;H=7.6;l.box(-w-.5,w+.5,-.6,.9,-2.2,D+.4,CONC);l.box(-w,w,.9,H,0,D,c);gable(l,-w,w,0,D,H,2.6,(120,132,140),c,.7,'x');n=max(3,int(W/7))
    for i in range(n): x=-w+W*(i+.5)/n;l.pane('s',x-1.7,x+1.7,1.,4.6,-.05,(200,204,204));[l.pane('s',x-1.7,x+1.7,1.+k*.6,1.06+k*.6,-.07,(160,166,168)) for k in range(1,6)];l.box(x-.35,x+.35,.2,.7,-2.35,-2.2,(34,34,36),False);l.text(str(i+1),x,5.3,-.06,.8,(60,70,84),'s')
    l.box(-w,w,4.8,5.,-3.4,0,(150,158,162),False,'tbnsew');[l.beam((x,5.,-3.2),(x,6.6,0),.08,STL) for x in np.linspace(-w+.5,w-.5,n+1)];l.text(name,0,6.6,-.08,1.1,(40,70,120),'s',mx=W*.7)
    for s in(-1,1): win(l,rr,'e' if s>0 else 'w',1.5,D-1.5,5.,6.3,s*w,5,w=.6)
    for i in range(4): l.box(-w+W*(i+.5)/4-.6,-w+W*(i+.5)/4+.6,H+2.1,H+3.1,D/2-.6,D/2+.6,(180,186,188),False)
def tugboat(l,x,z,y=0,phi=0,c=(190,56,44),L_=18.):
    T=L();s=L_/18;S=[(-9,0,.25),(-7.6,2.0,.1),(-5,2.9,0),(3,3.05,0),(7.6,2.6,.1),(9,2.1,.15)];hy=2.0;W=(238,236,230)
    for(a,wa,ua),(b,wb,ub) in zip(S[:-1],S[1:]):
        for q in(-1,1): T.quad((q*wa,hy+ua*4,a),(q*wb,hy+ub*4,b),(q*wb*.82,-1.2,b),(q*wa*.82,-1.2,a),(40,44,60),(q,-.2,-.3),True);T.quad((q*wa,hy+ua*4,a),(q*wb,hy+ub*4,b),(q*wb*1.03,hy-.5+ub*4,b),(q*wa*1.03,hy-.5+ua*4,a),(30,30,32),(q,.1,-.2))
        T.quad((-wa,hy-.5,a),(wa,hy-.5,a),(wb,hy-.5,b),(-wb,hy-.5,b),(120,88,66),(0,1,0),True)
    T.quad((-2.1,hy+.5,9),(2.1,hy+.5,9),(1.7,-1.2,9),(-1.7,-1.2,9),(40,44,60),(0,0,1),True)
    T.box(-1.9,1.9,1.5,4.2,-3.6,3.4,W);T.box(-1.5,1.5,4.2,6.5,-3,.4,W);T.pane('s',-1.35,1.35,5.1,6.1,-3.04,(48,60,74));[T.pane(f,-2.8,.2,5.1,6.1,q,(48,60,74)) for f,q in(('e',1.54),('w',-1.54))];T.box(-1.7,1.7,6.5,6.68,-3.3,.7,c,False,'tbnsew');T.cyl(0,1.9,.55,4.2,6.9,c,10);T.cyl(0,1.9,.57,6.3,6.9,(40,40,44),10);T.beam((0,6.6,-1),(0,9.4,-1),.12,STL);T.beam((-.9,8.4,-1),(.9,8.4,-1),.08,STL);T.cyl(0,5.6,.5,1.5,2.4,(60,64,70),8);T.light(0,9.5,-1,8,(9,9,8))
    for a in np.arange(-6,7,2.2): [T.cyl(q*3.0,a,.42,.9,1.3,(26,26,28),6) for q in(-1,1)]
    put_(l,T,x,y,z,phi,s)
def fishboat(l,x,z,y=0,phi=0,c=(50,100,170)):
    T=L();S=[(-5.6,0,.7),(-4.2,.9,.45),(-1.5,1.4,.15),(3.5,1.45,0),(5.2,1.25,0)];W=(236,238,238)
    for(a,wa,ua),(b,wb,ub) in zip(S[:-1],S[1:]):
        for q in(-1,1): T.quad((q*wa,1.1+ua,a),(q*wb,1.1+ub,b),(q*wb*.7,-.6,b),(q*wa*.6,-.6,a),W,(q,-.2,-.3),True);T.quad((q*wa*1.01,1.12+ua,a),(q*wb*1.01,1.12+ub,b),(q*wb*1.01,.85+ub,b),(q*wa*1.01,.85+ua,a),c,(q,0,-.2))
        T.quad((-wa,.7+ua,a),(wa,.7+ua,a),(wb,.7+ub,b),(-wb,.7+ub,b),(96,140,150),(0,1,0),True)
    T.quad((-1.25,1.1,5.2),(1.25,1.1,5.2),(.9,-.6,5.2),(-.9,-.6,5.2),W,(0,0,1));T.box(-.9,.9,.7,2.7,.4,2.6,W);T.pane('s',-.75,.75,1.75,2.5,.36,(48,60,74));T.box(-1.05,1.05,2.7,2.82,.1,2.9,c,False,'tbnsew');T.beam((0,2.8,1.6),(0,4.8,1.6),.08,STL);[T.cyl(q,1.6,.14,3.6,3.95,(250,246,220),6) for q in(-.6,0,.6)];T.beam((-.8,3.6,1.6),(.8,3.6,1.6),.05,STL);T.box(-.5,.5,.7,1.1,3.4,4.3,(230,150,60),False);put_(l,T,x,y,z,phi)
def tou(l,x,z,y,h=9.5,c=(206,50,44)):
    """防波堤の灯台"""
    l.cyl(x,z,2.2,y-.2,y+.9,(214,212,204),12,True);l.cyl(x,z,1.35,y+.9,y+h,c,12,True,r1=.95);l.cyl(x,z,1.7,y+h,y+h+.25,(236,236,232),12);[l.beam((x+1.6*math.cos(a),y+h+.25,z+1.6*math.sin(a)),(x+1.6*math.cos(a),y+h+1.2,z+1.6*math.sin(a)),.06,c) for a in np.arange(8)*.785];l.cyl(x,z,.7,y+h+.25,y+h+1.6,(190,220,226),8);l.cyl(x,z,.95,y+h+1.6,y+h+2.4,c,10,r1=.1);l.box(x-.45,x+.45,y+.9,y+2.8,z-1.42,z-1.3,(236,236,232),False);l.light(x,y+h+1.1,z,26,(18,3,2) if c[0]>c[1]+40 else (3,16,6))
def mast(l,x,z,y,h=22.):
    l.box(x-.8,x+.8,y-.2,y+.8,z-.8,z+.8,CONC);l.cyl(x,z,.36,y+.8,y+h,(196,200,204),8,True,r1=.2);l.cyl(x,z,1.5,y+h-.2,y+h+.1,DGR,10);[l.box(x+1.5*math.cos(a)-.35,x+1.5*math.cos(a)+.35,y+h-.6,y+h-.2,z+1.5*math.sin(a)-.35,z+1.5*math.sin(a)+.35,(250,246,220),False,'bnsew') for a in np.arange(6)*1.047];l.light(x,y+h-1.2,z,30,(11,10.4,9))
def reach(l,x,z,y,phi):
    T=L();T.box(-1.6,1.6,.8,2.2,0,7.4,(226,96,40));T.box(-.9,.9,2.2,3.9,3.2,5.0,(236,236,232));T.pane('s',-.75,.75,2.5,3.6,3.16,(48,60,74));wheels(T,[(q*1.6,a,.85) for q in(-1,1) for a in(1.2,6.2)]);T.beam((0,3.2,6.6),(0,7.2,-3.6),.7,(226,96,40));T.box(-3,3,6.2,6.6,-4.6,-3,(60,64,70));T.box(-3.05,3.05,3.6,6.15,-5.0,-2.6,CTC[int(r.integers(8))]);geo.box(T.P,-1.6,1.6,.4,3.6,0,7.4,GRY);put_(l,T,x,y,z,phi)
def pallets(l,x,z,y):
    for i in range(3):
        for j in range(2):
            h=int(r.integers(1,4))
            for k in range(h): l.box(x-3.4+i*2.6,x-1.6+i*2.6,y+k*1.2,y+k*1.2+.14,z-2+j*2.6,z-.3+j*2.6,(150,112,76),k==0);l.box(x-3.3+i*2.6,x-1.7+i*2.6,y+k*1.2+.14,y+k*1.2+1.14,z-1.95+j*2.6,z-.35+j*2.6,[(190,164,120),(206,206,200),(110,150,180)][(i+j)%3],k==0)
def cstack(l,x,z,y,n=4):
    for i in range(n):
        for k in range(int(r.integers(1,4))): c=CTC[int(r.integers(8))];a=x-n*1.35+i*2.7;l.box(a,a+2.44,y+k*2.62,y+k*2.62+2.59,z-3.05,z+3.05,c);[l.box(a+q*.4+.15,a+q*.4+.3,y+k*2.62+.2,y+k*2.62+2.4,z-3.08,z+3.08,sh(c,.85),False,'ns') for q in range(6)]
def jimusho(l,x,z,y):
    for k in range(2): l.box(x-5,x+5,y+k*2.8,y+k*2.8+2.7,z-2.4,z+2.4,(222,224,220));win(l,r,'s',x-4.6,x+4.6,y+k*2.8+1.,y+k*2.8+2.1,z-2.4,4,w=.6);win(l,r,'n',x-4.6,x+4.6,y+k*2.8+1.,y+k*2.8+2.1,z+2.4,4,w=.6)
    l.box(x-5.2,x+5.2,y+5.5,y+5.65,z-2.6,z+2.6,(90,120,150),False,'tbnsew');[l.box(x+5.+i*.32,x+5.32+i*.32,y+2.6-i*.34,y+2.75-i*.34,z-2.2,z-1.2,STL) for i in range(8)];l.text('港湾事務所',x,y+5.05,z-2.45,.5,(40,60,110),'s')
def gate(l,x,z,y,phi,name):
    """出入口：門形の屋根と詰所（道の幅は空ける）"""
    T=L()
    for q in(-7.4,7.4): T.box(q-.35,q+.35,0,5.8,-.35,.35,(210,214,216))
    T.box(-8.4,8.4,5.8,7.2,-1.6,1.6,(226,230,232),True,'tbnsew');[T.text(name,0,6.5,q,.9,(30,70,130),f) for q,f in((-1.63,'s'),(1.63,'n'))]
    for q in(-6.2,6.2): T.box(q-.9,q+.9,0,2.6,-1.5,1.5,(236,236,232));T.pane('s',q-.7,q+.7,1.1,2.2,-1.53,GLA);T.pane('w' if q>0 else 'e',-1.2,1.2,1.1,2.2,q-(.93 if q>0 else -.93),GLA)
    [T.box(q-.06,q+.06,0,1.1,-2.2,-2.08,YEL,False) for q in(-4.9,4.9)];[T.box(min(q*4.9,q*.6),max(q*4.9,q*.6),1.0,1.12,-2.2,-2.1,(236,80,60),False) if 0 else None for q in(-1,1)];T.light(0,5.4,0,9,(9,8.6,7.6));put_(l,T,x,y,z,phi)
