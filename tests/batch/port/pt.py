# 港の仕上げ：空いている岸壁の上に、倉庫・トレーラー・照明塔・フォークリフトなど。防波堤に消波ブロックと灯台。係船柱と防舷材。タグボート・漁船 → out_pt
import sys,os,re,json,math,pickle;sys.path[:0]=['/home/claude/road','/home/claude/port','/home/claude/town','/home/claude/models','/home/claude/yk'];SRC=sys.argv[1] if len(sys.argv)>1 else '/home/claude/out5';sys.argv=['x']
import numpy as np;from scipy import ndimage as nd;from ak import *;import geo;from ray import meshes;from dem import center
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
E_,IC,RO,RM,LO,AK=pickle.load(open('/home/claude/road/net.pkl','rb'));RP=np.concatenate([p.at(np.arange(0,p.L,3.)) for p in RO])
PORT=dict(yoko=((22900,3700),0.,[(24,6),(25,6)],700),osaka=((3110,5740),0.,[(4,8),(5,8),(5,9),(4,9)],420),kobe=((2380,6100),0.,[(4,8),(4,9)],420),ngy=((9760,5620),math.atan2(.825113,.564967),[(11,8),(11,9),(12,8),(12,9)],560),shmz=((17230,3210),0.,[(19,6)],300))
from fast import raster
V=L();LG={}
def scene(ks):
    A=[];B=[];ED=[]
    for k in ks:
        f=f'{SRC}/data/tiles/arid_island_{k[0]}_{k[1]}.xml'
        if not os.path.exists(f): continue
        s=open(f).read();c=center(*k);o=np.array([c[0],0,c[1]])
        for b in(SRC,'/home/claude/rom'):
            for p,t,_ in meshes(b,s,r'[^"]*?',B='/home/claude/mod/' if b==SRC else b+'/'):
                if 'forest' in p or 'sw_pt' in p: continue
                (A if 'sw_port' in p and b==SRC else B).append(np.asarray(t,float)+o)
        for m in re.finditer(r'<edit_area [^>]*>\s*<transform([^>]*)/>\s*<size x="([^"]*)" y="[^"]*" z="([^"]*)"',s):
            g=dict(re.findall(r'(\d\d)="([^"]*)"',m[1]));ED.append((float(g.get('30',0))+c[0],float(g.get('32',0))+c[1],max(float(m[2]),float(m[3]))/2+5))
        for m in re.finditer(r'workbench\.mesh"[^>]*>\s*<transform([^>]*)/>',s): g=dict(re.findall(r'(\d\d)="([^"]*)"',m[1]));ED.append((float(g.get('30',0))+c[0],float(g.get('32',0))+c[1],9.))
    return np.concatenate(A),np.concatenate(B+A),ED
def up(t): n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);return np.abs(n[:,1])/(np.linalg.norm(n,axis=1)+1e-9)
nb=0
for n,(c0,th,ks,R) in PORT.items():
    A,Bt,ED=scene(ks);co,si=math.cos(th),math.sin(th);loc=lambda p:np.stack([(p[...,0]-c0[0])*co+(p[...,-1]-c0[1])*si,-(p[...,0]-c0[0])*si+(p[...,-1]-c0[1])*co],-1);wo=lambda x,z:(c0[0]+x*co-z*si,c0[1]+x*si+z*co)
    N=2*R;k=(up(A)>.98)&(A[:,:,1].max(1)<5.2)&(A[:,:,1].min(1)>3.1);H=raster(np.concatenate([loc(A[k])+R,A[k][:,:,1:2]],-1),N);b=(Bt[:,:,1].max(1)>0)
    G=~np.isnan(H);Hb=nd.maximum_filter(np.nan_to_num(H,nan=-9),5)
    q=Bt;kk=(q[:,:,1].max(1)>3.6)&(q[:,:,1].min(1)<16);X=raster(np.concatenate([loc(q[kk])+R,q[kk][:,:,1:2]],-1),N,True);D0=float(np.nanmedian(H));occ=(np.nan_to_num(X,nan=-9)>np.nan_to_num(H,nan=99)+.4)
    # 陸（水面より上の物）
    land=~np.isnan(raster(np.concatenate([loc(q[b])+R,q[b][:,:,1:2]],-1),N,True)) if 1 else None
    zz,xx=np.mgrid[0:N,0:N]
    for ex,ez,er in ED: e=loc(np.array([ex,0,ez]))+R;occ|=(np.abs(xx-e[0])<er)&(np.abs(zz-e[1])<er)
    e=loc(RP)+R;m=(e>0).all(1)&(e<N-1).all(1);rm=np.zeros((N,N),bool);rm[e[m][:,1].astype(int),e[m][:,0].astype(int)]=True;rd=nd.binary_dilation(rm,iterations=8)
    quay=G&~nd.binary_erosion(G,iterations=1)&(nd.minimum_filter(land.astype(int),7)==0);free=G&~nd.binary_dilation(occ,iterations=2)&~rd&~nd.binary_dilation(quay,iterations=9)&nd.binary_erosion(G,iterations=3)
    flat=(nd.maximum_filter(np.nan_to_num(H,nan=-9),7)-nd.minimum_filter(np.nan_to_num(H,nan=-9),7))<.35;free&=flat
    P=[];put_n={}
    def place(w,d,f,cnt,gap=0,lab='',rot=True):
        global nb
        for _ in range(cnt):
            best=None
            for ro in((0,1) if rot else (0,)):
                a,b_=(w,d) if not ro else (d,w);F=nd.binary_erosion(free,structure=np.ones((int(b_)+1,int(a)+1)))
                for (px,pz,pn) in P:
                    if pn==lab and gap: F&=np.hypot(xx-px,zz-pz)>gap
                if not F.any(): continue
                sc=nd.distance_transform_cdt(free)+0*xx;sc=np.where(F,sc+r.random(F.shape)*3,1e9);j,i=np.unravel_index(sc.argmin(),sc.shape);best=(sc[j,i],i,j,ro) if best is None or sc[j,i]<best[0] else best
            if best is None: return
            _,i,j,ro=best;a,b_=(w,d) if not ro else (d,w);free[max(0,j-int(b_/2)-3):j+int(b_/2)+4,max(0,i-int(a/2)-3):i+int(a/2)+4]=False;P.append((i,j,lab));X_,Z_=wo(i-R+.5,j-R+.5);f(X_,Z_,float(H[j,i]),th+(math.pi/2 if ro else 0)+(math.pi if r.random()<.5 and lab!='s' else 0));put_n[lab]=put_n.get(lab,0)+1
    def at(g):
        def f(X_,Z_,y,ph): T=L();g(T);put_(V,T,X_,y,Z_,ph)
        return f
    place(4,4,lambda x,z,y,p:mast(V,x,z,y),7,75,'灯',False)
    place(44,24,at(lambda T:(lambda U:(soko(U,r,40,17,'第%d号上屋'%(put_n.get('s',0)+1),[(206,200,186),(190,198,202),(214,208,196)][int(r.integers(3))]),put_(T,U,0,0,-7.5)))(L())),2,0,'s')
    def trucks(T):
        for i in range(6):
            if r.random()<.85: truck(T,-9.5+i*3.8,-7.3,0,0,CAR[int(r.integers(7))],CTC[int(r.integers(8))] if r.random()<.8 else None,r.random()<.3)
        for i in range(7): T.flat(-11.5+i*3.8-.07,-11.5+i*3.8+.07,-8.5,8,.05,WHT)
    place(26,18,at(trucks),2,40,'t');place(18,9,at(lambda T:cstack(T,0,0,0,6)),4,24,'c');place(13,9,at(lambda T:jimusho(T,0,0,0)),1,0,'j');place(29,18,at(lambda T:carpark(T,r,8,1,0,.75) if 0 else (lambda U:(carpark(U,r,8,1,0,.75),put_(T,U,0,0,-8.6)))(L())),1,0,'p')
    place(9,13,lambda x,z,y,p:reach(V,x-3*math.cos(p+1.57)*0,z,y,p),2,50,'r');place(12,8,at(lambda T:(pallets(T,1.5,0,0),forklift(T,-4.4,-1.2,0,.4))),4,22,'f')
    # 係船柱・防舷材
    lb,nq=nd.label(quay,np.ones((3,3)));js,is_=np.where(quay);gx=nd.sobel(nd.gaussian_filter(G.astype(float),2),1);gz=nd.sobel(nd.gaussian_filter(G.astype(float),2),0);last=[]
    KE=[];cnt=0
    for j,i in zip(js,is_):
        if any(abs(i-a)+abs(j-b_)<13 for a,b_ in KE[-400:]): continue
        g=np.array([gx[j,i],gz[j,i]]);m_=np.hypot(*g)
        if m_<.3: continue
        g/=m_;KE.append((i,j));cnt+=1;y=float(np.nan_to_num(H[j,i],nan=D0));a=wo(i-R+.5+g[0]*1.1,j-R+.5+g[1]*1.1);gw=np.array([g[0]*co-g[1]*si,g[0]*si+g[1]*co]);V.cyl(a[0],a[1],.22,y,y+.42,(48,52,58),8,True);V.cyl(a[0],a[1],.36,y+.42,y+.56,(48,52,58),8)
        e=np.array(a)-gw*2.0;V.beam((e[0],y-.3,e[1]),(e[0],y-2.6,e[1]),.45,(30,30,32))
    print(n,'岸壁の高さ',round(D0,2),'置いた',put_n,'係船柱',cnt)
# ---- 防波堤：消波ブロックと灯台
BW=[((23090,3375),(23530,3375),(0,-1),3.),((2712,5432),(2712,6010),(-1,0),3.),((2341,5801),(2705,5801),(0,-1),3.),((17490,3000),(17490,3400),(1,0),3.),((9313,5520),(9690,6060),(-.82,.57),3.)]
for a,b,n_,y in BW:
    a,b,n_=np.array(a,float),np.array(b,float),np.array(n_,float);D=np.hypot(*(b-a));u=(b-a)/D;n_=np.array([-u[1],u[0]])*np.sign(np.array([-u[1],u[0]])@n_)
    for q in np.arange(5,D-4,3.1):
        for k,(o,h) in enumerate(((8.2,1.3),(10.8,-.2))):
            p=a+u*(q+(1.5 if k else 0)+r.uniform(-.4,.4))+n_*(o+r.uniform(-.3,.3));tetra(V,p[0],h+r.uniform(-.25,.25),p[1],2.15,r)
        pass
    for s0 in np.arange(0,D-20,60): p,q=a+u*(s0+2),a+u*min(s0+62,D-2);[V.P.quad((p[0]+n_[0]*o0,h0,p[1]+n_[1]*o0),(q[0]+n_[0]*o0,h0,q[1]+n_[1]*o0),(q[0]+n_[0]*o1,h1,q[1]+n_[1]*o1),(p[0]+n_[0]*o1,h1,p[1]+n_[1]*o1),(0,0,0),(n_[0],1,n_[1])) for o0,h0,o1,h1 in((6.5,2.8,9.6,2.2),(9.6,2.2,13.4,-2.6))]
json.dump([[list(map(float,a)),list(map(float,b))] for a,b,_,_ in BW],open('/tmp/bw.json','w'))
# ---- つないである船
for f,x,z,p in((tugboat,22985,3548,1.57),(tugboat,23160,3700,0),(fishboat,23157,3640,0),(fishboat,23157,3660,.1),(fishboat,23157,3980 if 0 else 3620,0),(tugboat,2135 if 0 else 2162,6120,3.14),(fishboat,2162,6150,0),(fishboat,2162,6170,0),(tugboat,2985,5780,0),(tugboat,2985,5815,0),(fishboat,17348,3330,1.57 if 0 else 0),(fishboat,17338,3345,0),(tugboat,17345,3310,0),(fishboat,17190,3068,1.57)): f(V,x,z,0.,p)
def emit():
    os.system('rm -rf '+OD);os.makedirs(OD+'/meshes/sw_pt');INS={};S={}
    for w,D in((0,V.V),(1,V.P)):
        for t,c in zip(D.P,D.C):
            t=np.asarray(t,float);m=t.mean(0);k=(2+int(m[0]//1000),3+int(m[2]//1000));q=S.setdefault((k,w),geo.Soup());o=center(*k);q.P.append(t-[o[0],0,o[1]]);q.C.append(c)
    for (k,w),q in S.items():
        t=f'arid_island_{k[0]}_{k[1]}';I=INS.setdefault(t,{})
        if w: geo.write_phys(q,f'{OD}/meshes/sw_pt/{t}_p.phys');I['physics_meshes']=[f'\t\t<physics_mesh id="sxp_ph" file_name="meshes/sw_pt/{t}_p.phys">\n\t\t\t<transform/>\n\t\t</physics_mesh>']
        else: I['meshes']=[f'\t\t<mesh id="sxp_{i}" file_name="meshes/sw_pt/{os.path.basename(f)}">\n\t\t\t<transform/>\n\t\t</mesh>' for i,f in enumerate(geo.write_meshes(q,f'{OD}/meshes/sw_pt/{t}_p'))]
    for i,(x,y,z,rr,c) in enumerate(V.LT): k=(2+int(x//1000),3+int(z//1000));o=center(*k);INS.setdefault(f'arid_island_{k[0]}_{k[1]}',{}).setdefault('lights_omni',[]).append(f'\t\t<light id="sxp_l{i}" radius="{rr}" is_render_halo="true">\n\t\t\t<transform 30="{x-o[0]:.3f}" 31="{y:.3f}" 32="{z-o[1]:.3f}"/>\n\t\t\t<color x="{c[0]}" y="{c[1]}" z="{c[2]}"/>\n\t\t</light>')
    json.dump(INS,open(OD+'/insert_pt.json','w'),ensure_ascii=False);print('三角形',len(V.V.P),'当たり',len(V.P.P),'灯',len(V.LT),sorted(INS))
for x,z,t,nm in(('名港通',None,0,'名古屋港'),('大阪港通',None,0,'大阪港'),('本牧通り',None,0,'横浜港'),('本牧ふ頭線',None,0,'本牧ふ頭')):
    p=next(q for q in RO if q.name==x);e=0. if x=='大阪港通' else p.L;s=1 if e==0 else -1;a=np.ravel(p.at(np.array([e+s*4.])));b=np.ravel(p.at(np.array([e+s*8.])));d=(b-a)/np.hypot(*(b-a))
    if x=='名港通': e_=np.ravel(p.at(np.array([p.L])));u_=-d;n_=np.array([-u_[1],u_[0]])*4;q_=e_+u_*26;V.quad((e_[0]-n_[0],4.63,e_[1]-n_[1]),(e_[0]+n_[0],4.63,e_[1]+n_[1]),(q_[0]+n_[0],4.66,q_[1]+n_[1]),(q_[0]-n_[0],4.66,q_[1]-n_[1]),(84,86,90),(0,1,0),True)   # 舗装の続き
    gate(V,a[0],a[1],float(p.h(np.array([e+s*4.]))[0]),math.atan2(-d[0],d[1]),nm)
emit()
