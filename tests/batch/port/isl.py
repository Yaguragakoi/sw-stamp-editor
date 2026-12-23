# 空港の島を作る：羽田・中部・関空 → out_air（島の土台・護岸・舗装・ターミナル・格納庫・機体・車両・灯火）。python3 isl.py [名前…]
import sys,os,json,math,re;sys.path[:0]=['/home/claude/port','/home/claude/town','/home/claude/models','/home/claude/yk'];ONLY=sys.argv[1:];sys.argv=['x']
import numpy as np,geo,mapbox_earcut as EC;from ak import *;import ak
from kit import *;from shapely.geometry import Polygon,LineString,box as SB,Point,MultiPolygon;from shapely.ops import unary_union as UU;from shapely import affinity
from dem import center
OD='/home/claude/out_air';GRS=(98,126,72);TAR=(74,76,80);TX=(84,86,90);APR=(160,160,154);PAV=(176,172,162);YL=(232,196,60);WHT2=(232,232,228)
def polys(g): return [p for p in(g.geoms if hasattr(g,'geoms') else [g]) if p.geom_type=='Polygon' and p.area>.02]
def tris(p):
    R=[np.array(p.exterior.coords)[:-1]]+[np.array(r.coords)[:-1] for r in p.interiors];V=np.concatenate(R);e=np.cumsum([len(r) for r in R]).astype(np.uint32);t=EC.triangulate_float64(V[:,:2],e).reshape(-1,3);return V[t][...,:2]
def rect(a,b,c,d): return SB(min(a,b),min(c,d),max(a,b),max(c,d))
def path(P,w,r=0):
    g=LineString(P).buffer(w/2,cap_style=2,join_style=1);return g
def fil(g,r): return g.buffer(r).buffer(-r)
class Air:
    def __init__(s,name,P0,ux,Y,seed=1): s.n=name;s.P0=np.array(P0,float);s.ux=np.array(ux,float);s.ux/=np.hypot(*s.ux);s.vx=np.array([-s.ux[1],s.ux[0]]);s.Y=Y;s.l=L();s.S=[];s.r=np.random.default_rng(seed);s.van=[];s.bench=[];s.hole=None
    def area(s,g,c,cell=0,jit=.02): s.S.append((g,c,cell,jit))
    def ground(s,outline):
        l=s.l;Y=s.Y;done=s.hole if s.hole is not None else Polygon();out=outline
        for g,c,cell,j in s.S[::-1]:
            q=g.intersection(out).difference(done);done=UU([done,g])
            for p in polys(q):
                if cell:
                    a0,b0,a1,b1=p.bounds;P=[]
                    for a in np.arange(math.floor(a0/cell)*cell,a1,cell):
                        for b in np.arange(math.floor(b0/cell)*cell,b1,cell): P+=polys(p.intersection(SB(a,b,a+cell,b+cell)))
                else: P=[p]
                for q_ in P:
                    k=s.r.uniform(1-j,1+j);co=sh(c,k)
                    for t in tris(q_): l.tri(*[(x,Y,z) for x,z in t],co,(0,1,0))
        sol=outline if s.hole is None else outline.difference(s.hole)
        for p in polys(sol):
            for t in tris(p): l.P.tri(*[(x,Y,z) for x,z in t],(0,0,0),(0,1,0))
    def wall(s,outline,skip=(),step=9.,rip=True,par=.85,low=-6.5):
        """護岸：胸壁・直立壁・根固めの石"""
        l=s.l;Y=s.Y
        for poly in polys(outline):
            c=np.array(poly.exterior.coords)[:-1]
            if poly.exterior.is_ccw: c=c[::-1]
            P=[]
            for a,b in zip(c,np.roll(c,-1,0)):
                D=np.hypot(*(b-a));n=max(1,int(D/step+.5));P+=[a+(b-a)*i/n for i in range(n)]
            P=np.array(P);t=np.roll(P,-1,0)-np.roll(P,1,0);t/=np.hypot(*t.T)[:,None];N=np.c_[-t[:,1],t[:,0]]   # 外向き
            if not poly.buffer(1).contains(Point(P[0]-N[0]*.5)): N=-N
            K=[any(g.contains(Point(p)) for g in skip) for p in P];r=s.r;J=r.uniform(-.7,.7,(len(P),4))
            for i in range(len(P)):
                j=(i+1)%len(P);a,b,na,nb=P[i],P[j],N[i],N[j];w=(na[0],0,na[1]);v=lambda p,n,o,y:(p[0]+n[0]*o,y,p[1]+n[1]*o);col=sh((150,150,144),r.uniform(.95,1.04))
                l.quad(v(a,na,0,Y+(0 if K[i] or K[j] else par)),v(b,nb,0,Y+(0 if K[i] or K[j] else par)),v(b,nb,.05,low),v(a,na,.05,low),col,w,True)
                if K[i] or K[j]: continue
                l.quad(v(a,na,0,Y+par),v(b,nb,0,Y+par),v(b,nb,-.45,Y+par),v(a,na,-.45,Y+par),(178,178,172),(0,1,0),True);l.quad(v(a,na,-.45,Y+par),v(b,nb,-.45,Y+par),v(b,nb,-.45,Y),v(a,na,-.45,Y),(160,160,154),(-w[0],0,-w[2]),True)
                if rip:
                    o=[.05,2.6,6.,9.5];y=[1.7,.9,-1.8,low]
                    for k in range(3): cc=sh((124,122,116),r.uniform(.82,1.12));A_=v(a,na,o[k]+(J[i,k] if k else 0),y[k]+J[i,k]*.35);B_=v(b,nb,o[k]+(J[j,k] if k else 0),y[k]+J[j,k]*.35);C_=v(b,nb,o[k+1]+J[j,k+1],y[k+1]+J[j,k+1]*.35);D_=v(a,na,o[k+1]+J[i,k+1],y[k+1]+J[i,k+1]*.35);l.tri(A_,B_,C_,cc,(w[0],1,w[2]));l.tri(A_,C_,D_,sh(cc,r.uniform(.9,1.1)),(w[0],1,w[2]));l.P.quad(A_,B_,C_,D_,cc,(w[0],1,w[2]))
    def piles(s,g,th=1.6,sp=15.,edge=None):
        """桟橋：床板と鋼管杭・筋かい"""
        l=s.l;Y=s.Y;a0,b0,a1,b1=g.bounds
        for p in polys(g if s.hole is None else g.difference(s.hole)):
            for t in tris(p): l.tri(*[(x,Y,z) for x,z in t],(156,156,150),(0,1,0));l.P.tri(*[(x,Y,z) for x,z in t],(0,0,0),(0,1,0))
        l.quad((a0,Y-th,b0),(a1,Y-th,b0),(a1,Y-th,b1),(a0,Y-th,b1),(120,120,116),(0,-1,0),True)
        for a,b,c,d,w in((a0,b0,a1,b0,(0,0,-1)),(a0,b1,a1,b1,(0,0,1)),(a0,b0,a0,b1,(-1,0,0)),(a1,b0,a1,b1,(1,0,0))): l.quad((a,Y-th,b),(c,Y-th,d),(c,Y+.35,d),(a,Y+.35,b),(172,172,166),w,True)
        U=np.linspace(a0+3,a1-3,max(2,int((a1-a0)/sp)+1));W=np.linspace(b0+4,b1-4,max(2,int((b1-b0)/sp)+1))
        for i,u in enumerate(U):
            for j,w in enumerate(W):
                l.cyl(u,w,.75,-13,Y-th,(92,98,106),8,True)
                e=i in(0,len(U)-1) or j==len(W)-1
                if e and j+1<len(W) and i in(0,len(U)-1): l.beam((u,Y-th-.3,w),(u,-3,W[j+1]),.35,(98,104,112));l.beam((u,-3,w),(u,Y-th-.3,W[j+1]),.35,(98,104,112));l.beam((u,1.1,w),(u,1.1,W[j+1]),.45,(110,116,124),True)
                if j==len(W)-1 and i+1<len(U): l.beam((u,Y-th-.3,w),(U[i+1],-3,w),.35,(98,104,112));l.beam((u,1.1,w),(U[i+1],1.1,w),.45,(110,116,124),True)
    def line(s,P,w=.35,c=YL,dash=None,dy=.045): line_(s.l,P,w,s.Y+dy,c,dash)
    def gtext(s,t,x,z,H,c=YL,phi=0.,dy=.05):
        g=ak.text(t)*H;co,sn=math.cos(phi),math.sin(phi)
        for q in g: s.l.tri(*[(x+a*co-b*sn,s.Y+dy,z+a*sn+b*co) for a,b in q],c,(0,1,0))
    def put(s,f,x,z,phi=0.): T=L();r=f(T);put_(s.l,T,x,s.Y,z,phi);return r
    def vanilla(s,f,x,z,phi=0.,y=0.): s.van.append((f,x,z,s.Y+y,phi))
    def applights(s,u,v0,v1,step=26.):
        """進入灯の列：海の中の細い桟橋"""
        l=s.l;Y=s.Y+.1;sg=1 if v1>v0 else -1;V=np.arange(v0+sg*4,v1,sg*step);l.box(u-.6,u+.6,Y-.25,Y,min(v0,V[-1]),max(v0,V[-1]),(168,170,168),True,'tbnsew')
        for f in(-.6,.6): l.beam((u+f,Y+1.,v0),(u+f,Y+1.,V[-1]),.05,STL)
        for i,v in enumerate(V):
            for q in(-1.,1.): l.beam((u+q,-13,v+q*.3),(u+q*.6,Y-.2,v),.45,(196,120,60) if i%2 else (214,214,210),True)
            w=4.2 if i!=2 else 11.;l.box(u-w,u+w,Y+.0,Y+.18,v-.2,v+.2,(214,120,50),False,'tbnsew')
            for q in np.linspace(-w+.3,w-.3,5 if i!=2 else 11): l.box(u+q-.16,u+q+.16,Y+.18,Y+.5,v-.16,v+.16,(255,250,225),False)
            for q in np.arange(1.5,step,2.6): l.beam((u-.6,Y,v-sg*q),(u-.6,Y+1.,v-sg*q),.05,STL)
            if i%2==0: l.light(u,Y+1.,v,9,(10,10,8))
    def edge(s,u0,u1,v0,v1,step=30.):
        for i,v in enumerate(np.arange(v0,v1+1,step)):
            for u in(u0,u1): edgelight(s.l,u,v,s.Y,(250,244,214),(6,6,5) if i%3==0 else False)
    def taxi(s,P,r=0): s.line(P,.35)
    def pontoon(s,u,v,phi):
        """船着き：岸からの斜路と浮き桟橋（天端 1.1 m）"""
        T=L();y0=0.;h=s.Y-1.1;T.quad((-1.6,0,0),(1.6,0,0),(1.6,-h,-17),(-1.6,-h,-17),(150,152,150),(0,1,-.1),True);T.quad((-1.6,-.3,0),(1.6,-.3,0),(1.6,-h-.3,-17),(-1.6,-h-.3,-17),(110,112,112),(0,-1,0))
        for q in(-1.6,1.6): T.beam((q,1.,0),(q,1.-h,-17),.07,STL);T.quad((q,0,0),(q,-h,-17),(q,-h-.3,-17),(q,-.3,0),(130,132,132),(q,0,0));[T.beam((q,-h*k/6,-17*k/6),(q,1-h*k/6,-17*k/6),.06,STL) for k in range(7)]
        T.box(-17,17,-h-1.6,-h,-22,-17,(168,166,158));T.box(-17.2,17.2,-h-.5,-h-.15,-22.2,-16.9,(40,42,46),False)
        for x in(-14,0,14):
            for z in(-22.6,): T.cyl(x,z,.42,-h-14,-h+2.4,(196,198,196),8,True);T.cyl(x,z,.44,-h+1.6,-h+2.45,(226,120,40),8)
        for x in np.arange(-15,16,5): T.box(x-.12,x+.12,-h,-h+.4,-21.6,-21.36,(50,52,56));T.beam((x-.35,-h+.36,-21.5),(x+.35,-h+.36,-21.5),.12,(50,52,56))
        T.light(0,-h+2.6,-19,10,(8,8,7));put_(s.l,T,u,s.Y,v,phi)
    def w(s,x,z): return s.P0+s.ux*x+s.vx*z
def term(a,u,v,sg,W,name,en,G,c2,liv,D=20.,gse=True):
    """ターミナルと駐機場。sg=+1：正面が -u（滑走路側）、-1：正面が +u"""
    phi=-math.pi/2*sg;T=L();r=a.r;terminal(T,r,W,D,name,en,0.,[(g,3.) for g in G],c2=c2,nose=45.2)
    for i,g in enumerate(G):
        jet(T,g,-9.,0.,1.,liv[i%len(liv)],-1)
        if gse:
            fueltruck(T,g-9.5,-33,0,0.35);tug(T,g+7.,-17,0,2.6 if i%2 else .3,2);pushback(T,g,-6.6,0,math.pi)
            T.box(g+3.2,g+4.6,.5,1.,-40,-34,(230,196,70),False);T.quad((g+2.0,2.9,-37.6),(g+2.0,2.9,-36.8),(g+4.6,.95,-36.8),(g+4.6,.95,-37.6),(70,74,80),(0,1,0))
        for q in(-.5,.5): T.box(g+q*36-.08,g+q*36+.08,.04,.05,-46,-3,(214,60,50),False,'t')
    put_(a.l,T,u,a.Y,v,phi);w=(lambda x,z:(u+sg*z,v-sg*x))
    for i,g in enumerate(G):   # 導入線・スポット番号
        a.line([w(g,-60),w(g,-9.5)],.35);a.line([w(g-1.5,-9.),w(g+1.5,-9.)],.35);n=str(i+1) if sg>0 else str(i+11);x,z=w(g+3.2,-52);a.gtext(n,x,z,3.4,YL,phi+math.pi*0)
LV=[((36,92,168),(226,230,234)),((190,40,44),(236,236,234)),((36,140,96),(230,234,230)),((236,150,40),(40,60,110)),((90,60,140),(228,226,236)),((30,150,190),(236,238,238))]
def road_marks(a,P,W=9.): 
    a.line(P,.16,WHT2,(4,4))
def haneda():
    a=Air('hnd',(23958.1,3800.3),(-.8660254,.5),4.98,3);l=a.l;r=a.r;O=fil(Polygon([(-75,-72),(175,-72),(400,58),(400,350),(355,395),(-75,395)]).buffer(-6,join_style=1).buffer(6,join_style=1),0);PL=SB(-75,395,75,500);a.hole=PLATE
    core(a,O,PL,395,two=True)
    # 西側：第 1 ターミナル
    term(a,293,185,-1,150,'東京国際空港','TERMINAL 1',[-60,-20,20,60],(170,44,48),LV[1:]+LV[:1]);a.line([(362,70),(362,330)],.35)
    a.put(lambda T:tankfarm(T,r,2,2,7,9),345,72,0);a.put(lambda T:hangar(T,r,60,26,12,'国際貨物',c2=(60,84,120),open_=.5),322,322,math.pi/2)
    for i in range(3): a.put(lambda T:truck(T,0,0,c=CAR[(i*2)%7],box=[(190,70,60),(60,110,170),(70,140,90)][i]),282,300+i*16,math.pi/2)
    radar(l,383,352,a.Y);a.pontoon(400,150,-math.pi/2+math.pi);l_=a.put(lambda T:office(T,r,9,20),240,318,math.pi)
    a.ground(O);a.wall(O,[SB(392,143,404,157),SB(131,-80,149,-64)]+[SB(-80,390,80,400)]);a.piles(PL.difference(SB(0,0,1,1)));return a
def core(a,O,PL,vs,two,road=(140,-75)):
    """滑走路・誘導路・第 2 ターミナル・整備地区（羽田と中部で共通）"""
    l=a.l;r=a.r;ring=O.buffer(-9,join_style=1).difference(O.buffer(-15,join_style=1)).difference(SB(-80,-90,30,520)).difference(SB(108,vs-30,182,vs-4))
    tw=fil(UU([rect(84,106,-50,vs-45),rect(12,90,-20,0),rect(12,90,196,216),rect(12,90,vs-65,vs-45),rect(55,90,18,152)]),14)
    ap=UU([rect(105,185,62,vs-8)]+([rect(293,376,100,262),rect(318,376,60,346)] if two else []));ld=rect(185,293,-6,vs-70) if two else rect(185,300,-6,vs-20)
    R1=([(143.6,-26.6),(140.3,-16.8),(141.5,-4),(150,8),(170,14.5)] if two else [(47,-83),(50,-74),(58,-65),(72,-62),(150,-62),(168,-50),(180,10)])+[(208,18),(219,34),(219,290),(257,290),(257,30),(219,30)];rd=UU([path(R1,9.5),path([(257,34),(219,34)],9.5),ring,path([(257,290),(257,305),(275,312),(300,360)] if two else [(257,290),(257,vs-20)],9)])
    a.area(O,GRS,22,.05);a.area(ap,APR,24,.025);a.area(tw,TAR,30,.02);a.area(ld,PAV,18,.02);a.area(rd,TX)
    if two is False: pass
    # 誘導路の線
    vt=vs-55
    a.line([(95,-46),(95,vs-48)])
    for v in(-10,206,vt):
        a.line([(-11,v),(95,v)]);[a.line([(q,v-9),(q,v+9)],.3) for q in(24.,24.8)];[a.line([(q,v-9),(q,v+9)],.3,YL,(1,1)) for q in(25.6,26.4)]
        for sg in(-1,1): a.line(arc_((95-20,v+sg*20),20,0 if 1 else 0,-sg*90,7));twysign(l,'A',32,v+sg*13,a.Y,math.pi/2);twysign(l,'16-34' if a.n=='hnd' else '18-36',27,v+sg*13,a.Y,math.pi/2,True)
        for q in(40,56,72): edgelight(l,q,v-10.8,a.Y);edgelight(l,q,v+10.8,a.Y)
    a.line([(95,85),(60,85)]);a.line([(118,70),(118,vs-12)],.35);[a.line([(q,v),(118,v)],.35) for q,v in((95,75),(95,270))]
    for v in range(-40,int(vs)-50,24): edgelight(l,83.2,v,a.Y) if not any(abs(v-q)<16 for q in(-10,206,vt)) and not 14<v<156 else 0;edgelight(l,106.6,v,a.Y) if v<58 else 0
    for u in(83.9,106.1): a.line([(u,-48),(u,vs-47)],.15) if u>100 else 0
    for v in(110,150,190,230,270): a.line([(131,v-17),(131,v+17)],.2,(214,60,50))
    a.line([(127.5,66),(127.5,vs-90)],.15,WHT2);a.line([(134.5,66),(134.5,vs-90)],.15,WHT2);a.line([(131,66),(131,vs-90)],.12,WHT2,(2,3))
    term(a,185,185,1,150,'羽田空港' if a.n=='hnd' else '中部国際空港','TERMINAL 2' if two else 'CENTRAIR',[-60,-20,20,60],(48,96,150) if two else (30,120,130),LV)
    # 陸側：車寄せ・駐車場・植え込み
    road_marks(a,R1[:-4]+[(219,286)]);road_marks(a,[(257,286),(257,36)])
    for v in(90,205) : a.put(lambda T:carpark(T,r,30,1,0,.62),230.5,v+20,-math.pi/2)
    for v in np.arange(40,62,7): tree(l,r,238,v,a.Y,5.5)
    for v in(66,155,160,268,274,280): [tree(l,r,u,v,a.Y,r.uniform(4,5.6)) for u in(231,238,245)]
    for i,v in enumerate((120,150,205,240)): busstop_=a.put(lambda T:bus(T,0,0,c=[(230,120,50),(40,120,170),(60,150,90),(200,50,60)][i]),216.6,v,0. if 1 else 0)
    [a.put(lambda T:busstop(T,0,0),212.5,v,math.pi/2) for v in(112,142,232)]
    for v in np.arange(50,290,30): lamp(l,226.4,v,a.Y,8.5);lamp(l,250.4,v+12,a.Y,8.5)
    # 整備地区・消防・燃料
    a.put(lambda T:hangar(T,r,46,40,17,'第一格納庫'),132,vs-83,-math.pi/2);a.put(lambda T:hangar(T,r,46,40,17,'第二格納庫',c2=(40,120,120)),132,vs-33,-math.pi/2)
    a.bench.append((151.6,vs-83,157,vs-104.2,0.,(36.5,10,35),'4'));a.put(lambda T:firestation(T,r),118,34,-math.pi/2)
    for i,(u,v) in enumerate(((112,vs-28),(112,vs-12))): a.put(lambda T:cessna(T,0,0,c=[RED,BLU][i]),u,v,-1.2)
    a.put(lambda T:heli_(T,0,0),64,vs-150,.6) if 0 else None
    # 滑走路まわり
    for v,sg in((20,0),): pass
    papi(l,-46,70,a.Y,math.pi);papi(l,-46,345,a.Y,0.);windsock(l,-58,120,a.Y);windsock(l,40,290,a.Y);localizer(l,-11,-62,a.Y,0);a.edge(-39.5,16.5,-12,12 if 0 else 12) if 0 else None
    for i,v in enumerate(np.arange(-10,430,33)): edgelight(l,-39.2,v,a.Y,(250,244,214),(6,6,5) if i%3==0 else False);edgelight(l,15.6,v,a.Y,(250,244,214)) if not any(abs(v-q)<13 for q in(-10,206,vt)) and not 10<v<160 else 0
    a.applights(-11,-72 if two else -85,-172 if two else -132);a.applights(-11,500,622)
    for v in(75,125,175,225,275): a.vanilla('floodlight',180.5,v+8 if 0 else v-(185-185),math.pi/2) if v not in(125,175,225) else None
    fence(l,(184,60),(184,106),a.Y);fence(l,(184,264),(184,vs-108),a.Y);fence(l,(150,58),(184,58),a.Y);fence(l,(108,58),(136,58),a.Y);[fence(l,p,q,a.Y) for p,q in((((110,8),(110,57)),))]
def chubu():
    a=Air('cbu',(9345.0,5120.6),(-.948324,.317305),4.98,5);l=a.l;r=a.r;O=Polygon([(-75,-85),(335,-85),(335,395),(-75,395)]).buffer(-55).buffer(55,quad_segs=7);PL=SB(-75,395,75,500);O=UU([O,SB(-75,330,75,395)]);a.hole=PLATE
    core(a,O,PL,395,two=False,road=(66,-85))
    # 中央広場（T の字の縦）と、展示場・ホテル・船着き
    T=L();W=30;T.box(-12,12,0,8.6,0,16,GLA);[T.box(x-.08,x+.08,0,8.6,-.1,16.1,WHT,False,'nsew') for x in np.arange(-12,12.1,2)];T.box(-13.4,13.4,8.6,9.2,-.5,17.5,(228,232,234),True,'tbnsew');T.box(-6,6,9.2,10.6,3,12,(206,210,212),False);T.text('アクセスプラザ',0,9.9,17.56 if 0 else 12.05,1.1,(30,120,130),'n');put_(l,T,263.5,a.Y,185,-math.pi/2)
    l.box(212,264,a.Y+5.2,a.Y+8.,182.5,187.5,(214,218,220),True,'tbns');[l.pane(f,214,262,a.Y+6,a.Y+7.4,q,GLA) for f,q in(('s',182.44),('n',187.56))];[l.box(u-.4,u+.4,a.Y,a.Y+5.2,184.6,185.4,CONC) for u in(227,250)]
    a.put(lambda T:hangar(T,r,70,34,13,'空港島展示場',c=(222,226,228),c2=(30,120,130),open_=.4),272,60,-math.pi/2);a.put(lambda T:office(T,r,10,22),282,140,-math.pi/2);a.put(lambda T:office(T,r,7,18),282,228,-math.pi/2);a.put(lambda T:tankfarm(T,r,2,2,6,8),292,268,0)
    a.put(lambda T:carpark(T,r,24,1,0,.5),266,340,-math.pi/2);radar(l,310,40,a.Y,13.);a.pontoon(335,185,math.pi/2)
    for i in range(26): t=i/26*6.283;p=(300+r.uniform(-14,14),r.uniform(-60,0));tree(l,r,*p,a.Y,r.uniform(4,7))
    a.ground(O);a.wall(O,[SB(327,178,339,192),SB(37,-94,56,-76),SB(-80,390,80,400)]);a.piles(PL);return a
def longwing(l,x0,x1,D,y=0.,n=12,flip=False):
    """翼の形の長い搭乗棟。断面は飛行機の翼、端へ行くほど低い"""
    S=[(-3.4,7.6),(-1.,9.3),(3.,10.6),(8.,11.1),(D-5,10.2),(D+1.5,7.9)];X=np.linspace(x0,x1,n+1);k=lambda x:(1-.42*((abs(x)-abs(x0 if abs(x0)<abs(x1) else x1))/abs(x1-x0))**1.6);b=lambda t,h:y+h*t
    l.box(x0,x1,y-.6,y+.12,-1,D+3,CONC);l.box(x0,x1,y+.12,y+3.6,1,D-1,(190,192,192));l.box(x0,x1,y+3.6,y+4.,-.2,D,(210,214,216))
    for a,c in zip(X[:-1],X[1:]):
        ka,kc=k(a),k(c)
        for (z0,h0),(z1,h1) in zip(S[:-1],S[1:]):
            l.quad((a,b(ka,h0),z0),(c,b(kc,h0),z0),(c,b(kc,h1),z1),(a,b(ka,h1),z1),(224,228,230),(0,1,0),True);l.quad((a,b(ka,h0)-.4,z0),(c,b(kc,h0)-.4,z0),(c,b(kc,h1)-.4,z1),(a,b(ka,h1)-.4,z1),(188,192,196),(0,-1,0))
        for z,h,s in((S[0][0],S[0][1],-1),(S[-1][0],S[-1][1],1)): l.quad((a,b(ka,h)-.4,z),(c,b(kc,h)-.4,z),(c,b(kc,h),z),(a,b(ka,h),z),(120,150,170),(0,0,s))
        for z,h,s in((.4,9.9,-1),(D-.4,8.4,1)):
            l.quad((a,y+4,z),(c,y+4,z),(c,b(kc,h)-.45,z),(a,b(ka,h)-.45,z),GLA,(0,0,s),True);m=6
            for i in range(m): x=a+(c-a)*i/m;l.box(x-.06,x+.06,y+4,b(k(x),h)-.45,min(z,z+s*.12),max(z,z+s*.12),(226,230,232),False,'nsew')
            l.box(a,c,y+5.3,y+5.42,min(z,z+s*.1),max(z,z+s*.1),(226,230,232),False,'tbns')
        l.beam((a,y+4,-.1),(a,b(ka,8.7)-.4,-2.2),.18,WHT);l.box(a-.25,a+.25,y+.1,y+3.6,-.1,.4,(210,214,216),False,'nsew');[l.pane('s',a+(c-a)*q-1.1,a+(c-a)*q+1.1,y+.2,y+3.1,.95,(108,114,120)) for q in(.25,.5,.75)]
    for x,s in((x0,-1),(x1,1)):
        kk=k(x);Q=[(x,y+4,.4)]+[(x,b(kk,h)-.42,min(max(z,.4),D-.4)) for z,h in S]+[(x,y+4,D-.4)]
        for i in range(1,len(Q)-1): l.tri(Q[0],Q[i],Q[i+1],GLA,(s*np.sign(x1-x0),0,0) if 0 else ((1 if x==max(x0,x1) else -1),0,0))
def kansai():
    a=Air('kix',(1403.6,5381.7),(.087156,-.996195),5.9,9);l=a.l;r=a.r;a.hole=SB(.3,.3,274.9,1163.3);O=UU([SB(-26,-40,285,1204),SB(270,190,502,1110)]).buffer(-5,join_style=2).buffer(5,quad_segs=2);Y=a.Y
    ring=O.buffer(-8).difference(O.buffer(-14));ap=rect(276,402,214,1086);C=690
    a.area(O,GRS,24,.05);a.area(ap,APR,24,.025);a.area(rect(402,486,330,1060),PAV,18,.02);tw=fil(UU([rect(290,312,214,1086)]),8);a.area(tw,TAR,30,.02)
    R1=[(476,708.5),(440,708.5)];rd=UU([ring,path(R1,9.5),path([(438,372),(438,1020),(476,1020),(476,372),(438,372)],9.5)]);a.area(rd,TX);road_marks(a,[(438,376),(438,1016)]);road_marks(a,[(476,376),(476,1016)])
    # 滑走路の板の上に渡す誘導路（舗装の続きの帯）
    for v in(262,300 if 0 else 900):
        y=6.03;l.quad((112,y,v-11),(276,y,v-11),(276,y,v+11),(112,y,v+11),TAR,(0,1,0),True)
        for q,s in((v-11,-1),(v+11,1)): l.quad((112,y,q),(276,y,q),(276,5.9,q+s*.8),(112,5.9,q+s*.8),TAR,(0,1,s*.3))
        l.quad((276,y,v-11),(276,y,v+11),(277.5,Y,v+11),(277.5,Y,v-11),TAR,(0,1,0));a.line([(112,v),(301,v)],.35,YL,dy=.18);[edgelight(l,q,v+s*12.4,Y) for q in range(125,276,25) for s in(-1,1)]
    a.line([(301,220),(301,1080)]);a.line([(330,226),(330,1076)]);[a.line([(301,v),(330,v)]) for v in(262,480,900)]
    for v in range(222,1084,24): edgelight(l,289.2,v,Y);edgelight(l,312.8,v,Y)
    # 中央棟と両翼
    T=L();G=[-60,-20,20,60];terminal(T,r,150,22,'関西国際空港','KANSAI INTERNATIONAL',0.,[(g,3.) for g in G],c2=(40,110,170),nose=45.2);longwing(T,75.6,296,17);W2=L();longwing(W2,-75.6,-296,17);T.V.add(W2.V);T.P.add(W2.P)
    GW=[-270,-228,-186,-144,-102]+G+[102,144,186,228,270]
    for g in GW:
        if abs(g)>75: bridge_(T,g,0.,0.,-14.2,sx=3.,h=4.1)
    for i,g in enumerate(GW):
        T.box(g-4.3,g-2.7,5.0,6.6,-3.9 if abs(g)>75 else -.6,-3.7 if abs(g)>75 else -.4,YEL,False)
        if i not in(1,9,12): jet(T,g,-9.,0.,1.,LV[(i*5+2)%6],-1);fueltruck(T,g-9.5,-33,0,.35) if i%2 else tug(T,g+7,-17,0,.3,3);pushback(T,g,-6.6,0,math.pi)
        for q in(-.5,.5): T.box(g+q*36-.08,g+q*36+.08,.04,.05,-46,-3,(214,60,50),False,'t')
    put_(l,T,402,Y,C,-math.pi/2)
    for i,g in enumerate(GW): a.line([(330,C-g),(392.5,C-g)]);a.gtext(str(i+1),352,C-g-3.2,3.4,YL,-math.pi/2)
    for v in(420,520,600,760,860,950): a.put(lambda T:carpark(T,r,24,1,0,.55),447.5,v,-math.pi/2)
    for i,v in enumerate((560,620,660,740,790,840)): a.put(lambda T:bus(T,0,0,c=[(230,120,50),(40,120,170),(60,150,90),(200,50,60)][i%4]),435.4,v)
    for v in np.arange(390,1010,30): lamp(l,444.8,v,Y,8.5);tree(l,r,470,v+9,Y,5.);tree(l,r,470,v-7,Y,4.4)
    a.put(lambda T:office(T,r,16,26),484,600 if 0 else 640,-math.pi/2) if 0 else None
    a.put(lambda T:hangar(T,r,56,44,19,'整備格納庫'),340,1050,-math.pi/2);a.put(lambda T:hangar(T,r,56,44,19,'貨物上屋',c2=(170,60,50)),340,1050-62,-math.pi/2) if 0 else None
    a.bench.append((361.5,1050,367,1027,0.,(36.5,10,35),'4'));a.put(lambda T:tankfarm(T,r,3,2,8,11),420,240,0);a.put(lambda T:firestation(T,r),330,240,-math.pi/2);radar(l,470,230,Y,16.);a.put(lambda T:tankfarm(T,r,2,1,6,8),470,1062,0) if 0 else None
    # 管制塔（自作：細い塔と八角の管制室）
    T=L();T.box(-7,7,0,6,-7,7,(210,212,210));T.cyl(0,0,3.,6,46,(222,224,222),12,True,r1=2.3);[T.cyl(0,0,3.06-.018*h,h,h+.35,(170,176,180),12,top=False) for h in range(12,46,8)];T.cyl(0,0,2.4,46,49,(206,210,212),8,True,r1=5.2);T.cyl(0,0,5.2,49,50,(206,210,212),8,True);T.cyl(0,0,4.7,50,53.2,GLA,8,True,r1=5.5);T.cyl(0,0,5.9,53.2,54.2,(206,210,212),8,True);[T.beam((4.7*math.cos(q),50,4.7*math.sin(q)),(5.5*math.cos(q),53.2,5.5*math.sin(q)),.2,WHT) for q in np.arange(8)*math.pi/4];T.beam((0,54.2,0),(0,61,0),.22,RED);T.light(0,61.4,0,22,(18,2,1));win(T,r,'s',-6,6,1.5,3.6,-7,5);put_(l,T,455,Y,320,0)
    for v in range(240,1080,60): a.vanilla('floodlight',399,v if v<380 or v>1000 else v,math.pi/2) if (v<385 or v>995) else None
    papi(l,-12,150,Y,-math.pi/2);windsock(l,-14,580,Y);a.pontoon(502,470,math.pi/2);fence(l,(403,214),(403,392),Y);fence(l,(403,988),(403,1080),Y)
    a.ground(O);a.wall(O,[SB(494,463,508,477),SB(494,700,508,716)]);return a
def shizuoka():
    """静岡：滑走路の南に、小さめのターミナルと駐機場・駐車場（茶畑つき）"""
    a=Air('szo',(15236,2175),(-.196,-.981),5.12,12);l=a.l;r=a.r;O=SB(1,0,104,196).buffer(-3).buffer(3,quad_segs=2);a.area(O,GRS,20,.05);a.area(SB(1,10,50,140),APR,20,.03);a.area(SB(50,10,100,140),PAV,18,.03);a.area(path([(80,14),(80,136)],9),TX);road_marks(a,[(80,14),(80,136)])
    term(a,54,72,1,72,'静岡空港','FUJISAN SHIZUOKA',[-18,20],(60,130,80),LV[2:]+LV[:2]);a.line([(6,20),(6,130)]);a.line([(6,52),(-6,52)]);a.line([(6,92),(-6,92)])
    a.put(lambda T:hangar(T,r,28,24,11,'小型機',c2=(60,130,80)),24,158,-math.pi/2);a.area(SB(1,140,26,176),APR,20,.03);[a.put(lambda T:cessna(T,0,0,c=[RED,BLU,YEL][i]),8,146+i*12,-1.4) for i in range(3)];a.put(lambda T:carpark(T,r,16,1,0,.6),86,46,-math.pi/2);a.put(lambda T:carpark(T,r,16,1,0,.6),86,100,-math.pi/2)
    a.bench.append((36,158,41,144.6,0.,(16.5,6,18.5),'3'))
    for i in range(6): u=62+i*6.;l.box(u-1.5,u+1.5,a.Y-.2,a.Y+1.,146,192,(74,122,62),False);[l.box(u-1.6,u+1.6,a.Y+.95,a.Y+1.06,v,v+.5,(96,146,74),False,'t') for v in np.arange(146,192,1.6)]
    a.put(lambda T:bus(T,0,0,c=(60,150,90)),76.5,60);a.put(lambda T:busstop(T,0,0),73,64,math.pi/2);windsock(l,4,182,a.Y);radar(l,54,184,a.Y,11.);[lamp(l,75,v,a.Y,7.5) for v in(24,54,90,120)];fence(l,(50,10),(50,34),a.Y);fence(l,(50,110),(50,140),a.Y);a.vanilla('floodlight',47,14,math.pi/2);a.vanilla('floodlight',47,134,math.pi/2);a.ground(O);a.wall(O,(),step=20,rip=False,par=0.,low=2.4);return a
from ray import xform
def plate():
    import dem;dem.M='/home/claude/rom/';t,c=dem.load('meshes/island_24_runway.mesh');t=np.asarray(t,float);n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);A=np.linalg.norm(n,axis=1)
    k=(np.abs(n[:,1])/(A+1e-9)>.97)&(t[:,:,1].max(1)<.6)&(t[:,:,1].min(1)>-.6);return UU([Polygon(q[:,[0,2]]).buffer(.02) for q in t[k] if Polygon(q[:,[0,2]]).area>1e-4]).buffer(-.25)
PLATE=plate()
def emit(A):
    os.system('rm -rf '+OD);os.makedirs(OD+'/meshes/sw_air');V_={};P_={};INS={};tot=0
    for a in A:
        R=np.array([[a.ux[0],0,a.ux[1]],[0,1,0],[a.vx[0],0,a.vx[1]]]);o=np.array([a.P0[0],0,a.P0[1]])
        for S,D in((a.l.V,V_),(a.l.P,P_)):
            T=np.array(S.P)@R+o;C=S.C;m=T.mean(1);kx=2+(m[:,0]//1000).astype(int);kz=3+(m[:,2]//1000).astype(int)
            for i in range(len(T)): q=D.setdefault((kx[i],kz[i]),geo.Soup());q.P.append(T[i]);q.C.append(C[i])
        tot+=len(a.l.V.P);print(a.n,'三角形',len(a.l.V.P),'当たり',len(a.l.P.P),'灯',len(a.l.LT),'世界の端',(np.array(a.l.V.P)@R+o).reshape(-1,3)[:,[0,2]].min(0).round(),(np.array(a.l.V.P)@R+o).reshape(-1,3)[:,[0,2]].max(0).round())
        th=math.atan2(a.ux[1],a.ux[0])
        def tf(p,y,phi,oo): c,s=math.cos(th+phi),math.sin(th+phi);return f'<transform 00="{c:.6f}" 02="{s:.6f}" 20="{-s:.6f}" 22="{c:.6f}" 30="{p[0]-oo[0]:.3f}" 31="{y:.3f}" 32="{p[1]-oo[1]:.3f}"/>'
        def D_(p): k=(2+int(p[0]//1000),3+int(p[1]//1000));return INS.setdefault(f'arid_island_{k[0]}_{k[1]}',{}),center(*k)
        for i,(f,x,z,y,phi) in enumerate(a.van): p=a.w(x,z);D,oo=D_(p);D.setdefault('meshes',[]).append(f'\t\t<mesh id="sxa_{a.n}_v{i}" file_name="meshes/{f}.mesh">\n\t\t\t{tf(p,y,phi,oo)}\n\t\t</mesh>')
        for i,(x,y,z,rr,c) in enumerate(a.l.LT): p=a.w(x,z);D,oo=D_(p);D.setdefault('lights_omni',[]).append(f'\t\t<light id="sxa_{a.n}_l{i}" radius="{rr}" is_render_halo="true">\n\t\t\t<transform 30="{p[0]-oo[0]:.3f}" 31="{y:.3f}" 32="{p[1]-oo[1]:.3f}"/>\n\t\t\t<color x="{c[0]}" y="{c[1]}" z="{c[2]}"/>\n\t\t</light>')
        for i,(ex,ez,bx,bz,phi,s,g) in enumerate(a.bench):   # 作業エリアと作業台（同じタイルに置く）
            q=a.w(ex,ez);b=a.w(bx,bz);D,oo=D_(q);yb=a.Y+.06+.943;t=tf(b,yb,phi,oo)
            D.setdefault('meshes',[]).append(f'\t\t<mesh id="sxa_{a.n}_b{i}" file_name="meshes/workbench.mesh">\n\t\t\t{t}\n\t\t</mesh>');D.setdefault('physics_meshes',[]).append(f'\t\t<physics_mesh id="sxa_{a.n}_b{i}_ph" file_name="meshes/workbench_phys.phys">\n\t\t\t{t}\n\t\t</physics_mesh>')
            D.setdefault('edit_areas',[]).append(f'\t\t<edit_area id="sxa_{a.n}_b{i}_edit" grid_size="{g}">\n\t\t\t{tf(q,a.Y+.08+s[1]/2,phi+math.pi/2,oo)}\n\t\t\t<size x="{s[0]}" y="{s[1]}" z="{s[2]}"/>\n\t\t</edit_area>')
            D.setdefault('interactables',[]).append(f'\t\t<interactable id="sxa_{a.n}_b{i}_it" target_object_id="sxa_{a.n}_b{i}_edit" label="Workbench" interact_type="2">\n\t\t\t<transform 30="{b[0]-oo[0]:.3f}" 31="{yb:.3f}" 32="{b[1]-oo[1]:.3f}"/>\n\t\t\t<size x="2" y="1.9" z="2"/>\n\t\t</interactable>')
    for k,S in V_.items():
        t=f'arid_island_{k[0]}_{k[1]}';o=np.array([center(*k)[0],0,center(*k)[1]]);S.P=[p-o for p in S.P];fs=geo.write_meshes(S,f'{OD}/meshes/sw_air/{t}_a1');D=INS.setdefault(t,{});D.setdefault('meshes',[]).extend(f'\t\t<mesh id="sxa_a1_{i}" file_name="meshes/sw_air/{os.path.basename(f)}">\n\t\t\t<transform/>\n\t\t</mesh>' for i,f in enumerate(fs))
    for k,S in P_.items():
        t=f'arid_island_{k[0]}_{k[1]}';o=np.array([center(*k)[0],0,center(*k)[1]]);S.P=[p-o for p in S.P];geo.write_phys(S,f'{OD}/meshes/sw_air/{t}_a1.phys');INS.setdefault(t,{}).setdefault('physics_meshes',[]).append(f'\t\t<physics_mesh id="sxa_a1_ph" file_name="meshes/sw_air/{t}_a1.phys">\n\t\t\t<transform/>\n\t\t</physics_mesh>')
    json.dump(INS,open(OD+'/insert_air.json','w'),ensure_ascii=False);print('タイル',sorted(INS),'三角形',tot)
if __name__=='__main__':
    F_=dict(hnd=haneda,cbu=chubu,kix=kansai,szo=shizuoka);emit([F_[n]() for n in(ONLY or F_)])
