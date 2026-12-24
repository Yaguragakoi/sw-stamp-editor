# 皇居（堀・二重橋・櫓・宮殿）と、さいたまスーパーアリーナ（中に入れる）
import sys;sys.path[:0]=['/home/claude/trk'];from kit import *;import math
sys.path.insert(0,'/home/claude/town');_a=sys.argv;sys.argv=['x'];import importlib.util as IU
def mod(n,p): s=IU.spec_from_file_location(n,p);m=IU.module_from_spec(s);s.loader.exec_module(m);return m
_k=sys.modules.pop('kit');TK=mod('kit','/home/claude/town/kit.py');sys.modules['kit']=TK;LD=mod('land','/home/claude/town/land.py');sys.modules['kit']=_k;sys.argv=_a
from fix_ground import pad;import chk
O=sys.argv[1];rg=np.random.default_rng(77);V=geo.Soup();VP=geo.Soup();LT=[];B=Obj('sxe','sw_land','edo');GR=(150,150,140);ST=(150,148,138);ST2=(132,130,122);WL=(240,239,233);RF=(92,100,106);CU=(96,140,122);PV=(196,190,176);ASP=(78,80,84);WHT=(236,236,230)
# ============ 皇居
C=np.array([23842.,5425.]);X1,Z1,X0,Z0=60.,70.,46.,56.;YO=3.7;YI=5.7;K=(25,8)
rin=lambda q,a,b:(np.abs(q[:,0]-C[0])<=a)&(np.abs(q[:,1]-C[1])<=b)
clear(O,K,r'sw_town/.*x1|sw_forest',lambda q:rin(q,X1+9,Z1+9))
def ff(v):
    q=v[:,XZ];h=v[:,1];ax,az=np.abs(q[:,0]-C[0]),np.abs(q[:,1]-C[1]);isl=(ax<=X0-4)&(az<=Z0-4);mo=(ax<=X1+3.4)&(az<=Z1+3.4)&~isl;e=np.hypot(np.maximum(0,ax-X1-9),np.maximum(0,az-Z1-9));t=YO-.25;g=np.maximum(0,e)/2.2;n=np.clip(h,t-g,t+g);n=np.where(mo,-3.6,n);n=np.where(isl,YI-.2,n);return n,np.ones(len(v))
nf=lambda t:(lambda c,R:(np.abs(c[:,0]-C[0])<X1+20+R)&(np.abs(c[:,1]-C[1])<Z1+20+R)&~((np.abs(c[:,0]-C[0])<X0-10-R)&(np.abs(c[:,1]-C[1])<Z0-10-R)))(t.mean(1)[:,XZ],np.linalg.norm(t[:,:,XZ]-t.mean(1)[:,None][:,:,XZ],axis=2).max(1))
pad(O,K,ff,(C[0]-X1-24,C[0]+X1+24,C[1]-Z1-24,C[1]+Z1+24),None,mx=3.2,nf=nf)
l=TK.L();y0=YO;q=l.quad
def wall(x0,z0,x1,z1,nx,nz,top,c,bat=.8,b=-3.8,ext=1):
    """石垣：上の角 (x0,z0)-(x1,z1)、外向き (nx,nz)。下へ少し張り出す。段ごとに色を変える"""
    m=5
    for i in range(m):
        u,v=i/m,(i+1)/m;h0,h1=b+(top-b)*u,b+(top-b)*v;f0,f1=bat*(1-u)**1.6,bat*(1-v)**1.6;L_=max(abs(x1-x0),abs(z1-z0));dx,dz=np.sign(x1-x0)*ext,np.sign(z1-z0)*ext;n=max(1,int(L_/7))
        for j in range(n):
            s,t=j/n,(j+1)/n;P=lambda w,f,h:(x0+(x1-x0)*w+nx*f+dx*f*(2*w-1),h,z0+(z1-z0)*w+nz*f+dz*f*(2*w-1));k=.92+.14*((i*3+j*5)%4)/3;q(P(s,f0,h0),P(t,f0,h0),P(t,f1,h1),P(s,f1,h1),TK.sh(c,k),(nx,.1,nz),True)
for s in(-1,1):
    wall(-X0,s*Z0,X0,s*Z0,0,s,YI,ST);wall(s*X0,-Z0,s*X0,Z0,s,0,YI,ST)                      # 島の石垣
    wall(-X1,s*Z1,X1,s*Z1,0,-s,YO,ST2,.4,ext=-1);wall(s*X1,-Z1,s*X1,Z1,-s,0,YO,ST2,.4,ext=-1)            # 外側
# 外の遊歩道（車も走れる）と島の縁
def ring(a,b,c,d,y,col,skirt=None):   # 内 (a,b) 外 (c,d)
    for z0,z1 in((b,d),(-d,-b)): q((-c,y,z0),(c,y,z0),(c,y,z1),(-c,y,z1),col,(0,1,0),True)
    for x0,x1 in((a,c),(-c,-a)): q((x0,y,-b),(x1,y,-b),(x1,y,b),(x0,y,b),col,(0,1,0),True)
    if skirt:
        for s in(-1,1): q((-c,y-skirt,s*d),(c,y-skirt,s*d),(c,y,s*d),(-c,y,s*d),TK.sh(col,.9),(0,0,s),True);q((s*c,y-skirt,-d),(s*c,y-skirt,d),(s*c,y,d),(s*c,y,-d),TK.sh(col,.9),(s,0,0),True)
ring(X1,Z1,X1+7.4,Z1+7.4,YO,(158,156,150),1.4);ring(X0-5.5,Z0-5.5,X0,Z0,YI,(122,134,88))
for x in(-1,1):   # 堀ばたの手すりの石柱と街路樹・ベンチ
    for z in np.arange(-Z1+4,Z1,8.): l.box(x*(X1+.5)-.18,x*(X1+.5)+.18,YO,YO+.75,z-.18,z+.18,(206,204,196),True)
    for z in np.arange(-Z1+8,Z1-4,16.): TK.tree(l,rg,x*(X1+6.4),z,YO,5.4,(214,196,120) if x>0 else (120,146,72))
for z in(-1,1):
    for x in np.arange(-X1+4,X1,8.):
        if not(z<0 and(-19<x<-3 or 11<x<21)): l.box(x-.18,x+.18,YO,YO+.75,z*(Z1+.5)-.18,z*(Z1+.5)+.18,(206,204,196),True)
    for x in np.arange(-X1+8,X1-4,16.): TK.tree(l,rg,x,z*(Z1+6.4),YO,5.4,(120,146,72))
# 正門石橋（二つのアーチ）と、鉄の橋。南がわ
def bridge(cx,w,iron):
    n=20;Zs=np.linspace(-Z1-1.2,-Z0+1.4,n+1);H=lambda z:YO+(YI-YO)*(z+Z1)/(Z1-Z0)+1.1*max(0,1-((z+(Z1+Z0)/2)/((Z1-Z0)/2+1.3))**2);col=(206,202,190) if not iron else (92,120,108)
    def und(z):
        if iron: return H(z)-1.-.5*abs(z+(Z1+Z0)/2)/7
        c=-(Z1+Z0)/2;d=min(abs(z-(c-3.3)),abs(z-(c+3.3)));return max(-3.6,.4+math.sqrt(max(0,2.75**2-d*d))*.98) if d<2.75 else -3.6
    fine=np.linspace(-Z1-1.2,-Z0+1.4,61)
    for a,b in zip(Zs[:-1],Zs[1:]): q((cx-w/2,H(a),a),(cx+w/2,H(a),a),(cx+w/2,H(b),b),(cx-w/2,H(b),b),PV,(0,1,0),True)
    for a,b in zip(fine[:-1],fine[1:]):
        for s in(-1,1): q((cx+s*w/2,und(a),a),(cx+s*w/2,und(b),b),(cx+s*w/2,H(b),b),(cx+s*w/2,H(a),a),col,(s,0,0),True)
        q((cx-w/2,und(a),a),(cx+w/2,und(a),a),(cx+w/2,und(b),b),(cx-w/2,und(b),b),TK.sh(col,.7),(0,-1,.01),False)
    for s in(-1,1):
        x=cx+s*(w/2-.2)
        for a,b in zip(Zs[:-1],Zs[1:]): l.beam((x,H(a)+1.05,a),(x,H(b)+1.05,b),.24 if not iron else .12,col,True);l.beam((x,H(a)+.15,a),(x,H(b)+.15,b),.16,col)
        for z in Zs[::2 if not iron else 1]: l.beam((x,H(z),z),(x,H(z)+1.05,z),.2 if not iron else .1,col)
        for z in(Zs[0]+.4,Zs[-1]-.4): l.box(x-.32,x+.32,H(z),H(z)+1.7,z-.32,z+.32,col,True);l.cyl(x,z,.26,H(z)+1.7,H(z)+2.35,(250,244,214),8);
    l.light(cx,H(Zs[0])+2.4,Zs[0],10,(9,8,5));l.light(cx,H(Zs[-1])+2.4,Zs[-1],10,(9,8,5))
bridge(-11,8.,False);bridge(16,5.4,True)
def yag(x,z,w,d,n,fh=3.6): return LD.keep(l,x-w/2,x+w/2,z-d/2,z+d/2,YI,n,WL,RF,fh)
def gatehouse(x,z,w):   # 櫓門
    for s in(-1,1): l.box(x+s*w/2-(.0 if s>0 else 3.4),x+s*w/2+(3.4 if s>0 else .0),YI,YI+4.6,z-2.6,z+2.6,ST,True);l.box(x+s*(w/2-.3)-.3,x+s*(w/2-.3)+.3,YI,YI+4.6,z-2.2,z-1.6,(84,66,50),True)
    l.box(x-w/2-3.4,x+w/2+3.4,YI+4.6,YI+7.8,z-2.8,z+2.8,WL,True,'tbnsew');TK.gable(l,x-w/2-3.4,x+w/2+3.4,z-2.8,z+2.8,YI+7.8,2.1,RF,WL,.9)
    for a in np.arange(x-w/2-2,x+w/2+2.6,2.1): l.pane('s',a-.35,a+.35,YI+5.7,YI+6.9,z-2.84,(56,52,50))
gatehouse(-11,-Z0+6.5,7.4);gatehouse(16,-Z0+6.5,5.4)
yag(-34,-Z0+7.5,9,8,2);yag(X0-7,-Z0+7.5,8,8,3,3.3);yag(-X0+7,Z0-7.5,8,8,2);yag(X0-7,Z0-8,8,8,2)
def dob(x0,x1,z0,z1):
    l.box(x0,x1,YI,YI+2.3,z0,z1,WL,True);l.box(x0-.3,x1+.3,YI+2.3,YI+2.65,z0-.3,z1+.3,RF,False)
for a,b in((-29,-18.6),(-3.4,9.6),(22.4,34.8)): dob(a,b,-Z0+3.,-Z0+3.4)
for s in(-1,1): dob(s*(X0-3.2)-.2,s*(X0-3.2)+.2,-Z0+12,Z0-12)
dob(-X0+12,X0-12,Z0-3.4,Z0-3.)
# 庭（砂利の広場）と道
fl=lambda x0,x1,z0,z1,c,h=.03:l.flat(x0,x1,z0,z1,YI+h,c,True)
fl(-26,28,-22,2,(206,200,184));fl(-14.4,-7.6,-Z0,-22,PV,.04);fl(13.6,18.4,-Z0,-22,PV,.04);fl(-34,-28,-30,40,PV,.04);fl(-34,34,34,40,PV,.04)
for x,z in((-30,-26),): fl(-34,-14,-30,-24,PV,.045)
# 宮殿：長い正殿、低い緑青の大屋根、両わきに棟、回廊
def hall(x0,x1,z0,z1,h,rh,o=2.4):
    l.box(x0-1.4,x1+1.4,YI-.2,YI+.9,z0-1.4,z1+1.4,(196,192,182),True);l.box(x0,x1,YI+.9,YI+h,z0+1.2,z1,(226,218,200),True)
    for a in np.linspace(x0+.4,x1-.4,max(3,int((x1-x0)/3.4))): l.box(a-.22,a+.22,YI+.9,YI+h,z0-.1,z0+.34,(116,88,64),True)
    for a in np.linspace(x0+1.2,x1-3,max(2,int((x1-x0)/3.4))): l.pane('s',a,a+2.1,YI+1.5,YI+h-.9,z0+1.16,(88,104,112))
    TK.hip(l,x0,x1,z0-1.,z1+.6,YI+h,rh,CU,o);l.box((x0+x1)/2-(x1-x0)*.24,(x0+x1)/2+(x1-x0)*.24,YI+h+rh-.35,YI+h+rh+.25,(z0+z1)/2-.45,(z0+z1)/2+.25,TK.sh(CU,.8),False)
hall(-18,20,5,19,6.4,5.2);hall(-26,-20.5,-14,14,4.6,2.4,1.4);hall(22.5,28,-14,14,4.6,2.4,1.4);hall(-12,14,23.5,31,4.8,3.,1.6)
for a in(-7,0,8): q((a-2,YI+.92,3.2),(a+2,YI+.92,3.2),(a+2,YI+.03,1.),(a-2,YI+.03,1.),(210,206,196),(0,1,-.4),True)
for x,z in((-19,-19),(21,-19),(-19,-3),(21,-3)): l.cyl(x,z,.5,YI,YI+1.2,(150,148,140),8,True);l.box(x-.5,x+.5,YI+1.2,YI+1.9,z-.5,z+.5,(168,166,158),True);TK.hip(l,x-.5,x+.5,z-.5,z+.5,YI+1.9,.5,(140,138,132),.3);l.light(x,YI+1.6,z,9,(9,7,4))
# 天守台と池
LD.ishigaki(l,-25,-11,43,52,4.6,c=ST,y=YI) if 'y' in LD.ishigaki.__code__.co_varnames else None
# 木立ち：広場・建物・道を避ける
box_=[(-27,29,-23,33),(-15.5,-6,-Z0,-20),(12.5,19.5,-Z0,-20),(-35,-27,-31,41),(-35,35,33,41),(-35,-13,-31,-23),(-26.5,-9.5,41.5,53.5),(-40,-28,-Z0,-42),(33,X0,-Z0,-42),(-X0,-33,42,Z0),(33,X0,42,Z0),(-20,-2,-Z0,-42),(9,24,-Z0,-42)]
P_=[]
for _ in range(1500):
    p=rg.uniform([-X0+5.4,-Z0+5.4],[X0-5.4,Z0-5.4])
    if any(a-1<p[0]<b+1 and c-1<p[1]<d+1 for a,b,c,d in box_) or any(np.hypot(*(p-o))<4.6 for o in P_): continue
    P_.append(p);(TK.pinecone if rg.random()<.55 else TK.tree)(l,rg,p[0],p[1],YI,rg.uniform(5,8.4))
print('木',len(P_));l.box(-24.6,-20.4,YO+.6,YO+2.,-Z1-7.2,-Z1-7.,(110,82,58),True);l.text('皇居',-22.5,YO+1.,-Z1-7.24,.9,WHT);l.place(C,(0,1),0,V,VP,LT);marker(B,np.array([C[0]-11,YO+.05,C[1]-Z1-4]),'Imperial Palace',1)
# 街からの道（z=5430 の通りの続き）
e=np.array([[23743.,5430.]]);he=float(ground_at(O,e,9)[0]);n=8;xs=np.linspace(23742.5,C[0]-X1-7.2,n+1);hs=np.interp(xs,[xs[0],xs[-1]],[he+.03,YO+.02])
for i in range(n):
    B.quad(*[np.array([x,h,z]) for x,h,z in((xs[i],hs[i],5426.8),(xs[i+1],hs[i+1],5426.8),(xs[i+1],hs[i+1],5433.2),(xs[i],hs[i],5433.2))],ASP,(0,1,0))
    for s in(-1,1): z=5430+s*3.2;B.quad(*[np.array(p) for p in((xs[i],hs[i],z),(xs[i+1],hs[i+1],z),(xs[i+1],hs[i+1]-.9,z+s*1.4),(xs[i],hs[i]-.9,z+s*1.4))],(150,148,138),(0,1,s))
print('街の道の高さ',he)
# ============ さいたまスーパーアリーナ
C2=np.array([23712.,6692.]);K2=(25,9);Hx,Hz=58.,58.
clear(O,K2,r'sw_town/.*x1|sw_forest',lambda q:(np.abs(q[:,0]-C2[0])<Hx+3)&(np.abs(q[:,1]-C2[1])<Hz+3))
g=ground_at(O,np.array([[x,z] for x in np.linspace(-Hx,Hx,9)+C2[0] for z in np.linspace(-Hz,Hz,9)+C2[1]]),40,skip='tracks|poles|wire|_w1|x1');GY=round(float(np.nanmedian(g)),2)+.1;print('アリーナの地面',np.nanmin(g),np.nanmax(g),GY)
def f2(v): q=v[:,XZ];e=np.hypot(np.maximum(0,np.abs(q[:,0]-C2[0])-Hx-1),np.maximum(0,np.abs(q[:,1]-C2[1])-Hz-1));t=GY-.3;return np.where(e<=0,t,np.clip(v[:,1],t-e/2,t+e/2)),np.ones(len(v))
nf2=lambda t:(lambda c,R:(np.abs(np.maximum(np.abs(c[:,0]-C2[0])-Hx,np.abs(c[:,1]-C2[1])-Hz))<9+R))(t.mean(1)[:,XZ],np.linalg.norm(t[:,:,XZ]-t.mean(1)[:,None][:,:,XZ],axis=2).max(1))
pad(O,K2,f2,(C2[0]-Hx-16,C2[0]+Hx+16,C2[1]-Hz-16,C2[1]+Hz+16),None,mx=5.,nf=nf2)
l=TK.L();q=l.quad;l.box(-Hx,Hx,-1.4,0,-Hz,Hz,(190,188,180),True)
for x in np.arange(-Hx+8,Hx,16): l.flat(x-.12,x+.12,-Hz,Hz,.012,(168,166,158))
AZ=10.;RX,RZ=44.,37.;N=40
def pl(i,k=1.):   # 角の丸い四角
    a=2*math.pi*i/N;c,s=math.cos(a),math.sin(a);p=.62;return RX*k*math.copysign(abs(c)**p,c),AZ+RZ*k*math.copysign(abs(s)**p,s)
top=lambda z:17.+11.*((z-(AZ-RZ))/(2*RZ))**.8      # 後ろへ高くなる屋根
door=lambda x,z:(z<AZ-RZ+1.5 and abs(x)<13) or (z>AZ+RZ-1.5 and abs(x)<7)
SIL=(206,210,214);SI2=(182,188,194);GL_=(74,104,124)
for i in range(N):
    (x0,z0),(x1,z1)=pl(i),pl(i+1);w=(x0+x1,0,z0+z1-2*AZ);mx,mz=(x0+x1)/2,(z0+z1)/2;d=door(mx,mz);lo=5.2 if d else 0
    q((x0,lo,z0),(x1,lo,z1),(x1*1.0,9.5,z1),(x0,9.5,z0),GL_ if not i%2 else (88,118,138),w,True);q((x0,9.5,z0),(x1,9.5,z1),(x1*1.03,top(z1),AZ+(z1-AZ)*1.03),(x0*1.03,top(z0),AZ+(z0-AZ)*1.03),SIL if i%2 else SI2,w,True)
    q((x0*.985,lo,AZ+(z0-AZ)*.985),(x1*.985,lo,AZ+(z1-AZ)*.985),(x1*.985,top(z1)-.4,AZ+(z1-AZ)*.985),(x0*.985,top(z0)-.4,AZ+(z0-AZ)*.985),(92,96,104),(-w[0],0,-w[2]),True)
    q((x0*1.05,8.9,AZ+(z0-AZ)*1.05),(x1*1.05,8.9,AZ+(z1-AZ)*1.05),(x1,9.6,z1),(x0,9.6,z0),(226,228,228),(w[0],30,w[2]))
    l.beam((x0*1.005,0 if not door(x0,z0) else 5.2,AZ+(z0-AZ)*1.005),(x0*1.035,top(z0),AZ+(z0-AZ)*1.035),.45,(226,228,230),False)
# 屋根：ゆるい丸みの大屋根。上と下の 2 枚
ks=[1.04,.8,.55,.28,0.];hh=lambda k:4.6*(1-(k/1.04)**2)
for a,b in zip(ks[:-1],ks[1:]):
    for i in range(N):
        P=lambda j,k,o=0.:(lambda p:(p[0],top(min(AZ+RZ,max(AZ-RZ,p[1])))+hh(k)+o,p[1]))(pl(j,k));f_=.97+.05*(i%2);q(P(i,a),P(i+1,a),P(i+1,b),P(i,b),TK.sh((226,230,232),f_),(0,1,0),True);q(P(i,a,-.5),P(i+1,a,-.5),P(i+1,b,-.5),P(i,b,-.5),(70,74,82),(0,-1,0),False)
# 大きなアーチのトラス 2 本
for zc in(AZ-13,AZ+15):
    n=18;pt=lambda t,o:((-1+2*t)*RX*.93,top(zc)+1.2+math.sin(math.pi*t)**.8*(11+o),zc)
    for i in range(n):
        a,b=i/n,(i+1)/n;l.beam(pt(a,0),pt(b,0),.8,WHT,False);l.beam(pt(a,-3.),pt(b,-3.),.5,WHT,False);l.beam(pt(a,0 if i%2 else -3.),pt(b,-3. if i%2 else 0),.25,(206,210,212),False)
# 中：フロア、客席、ステージ、大型スクリーン
fl=lambda x0,x1,z0,z1,c,h:l.flat(x0,x1,z0,z1,h,c,True)
fl(-20,20,AZ-20,AZ+14,(176,140,100),.05)
for x in(-20,20): l.flat(x-.1,x+.1,AZ-20,AZ+14,.07,WHT)
for k0,k1,h0,h1,c in((.60,.95,1.2,9.4,(70,96,150)),):
    for i in range(N):
        mx,mz=pl(i+.5)
        if door(mx,mz) or mz>AZ+RZ*.72 and abs(mx)<26: continue
        m=9
        for j in range(m):
            a,b=k0+(k1-k0)*j/m,k0+(k1-k0)*(j+1)/m;h=h0+(h1-h0)*(j+1)/m;hb=h0+(h1-h0)*j/m if j else 0
            u0,u1,v0,v1=pl(i,a),pl(i+1,a),pl(i+1,b),pl(i,b);w=(-(u0[0]+u1[0]),0,-(u0[1]+u1[1]-2*AZ));q((u0[0],hb,u0[1]),(u1[0],hb,u1[1]),(u1[0],h,u1[1]),(u0[0],h,u0[1]),(150,152,156),w,True);q((u0[0],h,u0[1]),(u1[0],h,u1[1]),(v0[0],h,v0[1]),(v1[0],h,v1[1]),c if j%3 else (196,70,60),(0,1,0),True)
        for ii,s in((i,-1),(i+1,1)):   # 通路の横の壁
            nx=pl(i-.5) if s<0 else pl(i+1.5)
            if door(*nx) or (nx[1]>AZ+RZ*.72 and abs(nx[0])<26): a,b=pl(ii,k0),pl(ii,k1);q((a[0],0,a[1]),(b[0],0,b[1]),(b[0],h1,b[1]),(a[0],h0,a[1]),(120,122,128),(nx[0]-pl(ii)[0],0,nx[1]-pl(ii)[1]),True)
l.box(-17,17,0,1.5,AZ+17,AZ+29,(52,52,58),True);l.box(-15,15,3.2,12.4,AZ+29.2,AZ+29.6,(24,28,40),True);l.pane('s',-14.4,14.4,3.8,11.8,AZ+29.16,(74,134,196));l.text('SAITAMA',0,6.6,AZ+29.1,2.6,WHT,'s')
q((-3,1.5,AZ+17),(3,1.5,AZ+17),(3,.05,AZ+13),(-3,.05,AZ+13),(90,90,96),(0,1,-.4),True)
for x in(-12,-4,4,12): l.beam((x,13.6,AZ+14),(x,13.6,AZ+26),.3,(60,62,68));[l.box(x-.3,x+.3,12.8,13.4,z-.3,z+.3,(250,240,200),False) for z in(AZ+15,AZ+20,AZ+25)]
for x,z,c in((-10,AZ+20,(10,3,8)),(10,AZ+20,(3,6,12)),(0,AZ-4,(9,9,9)),(-18,AZ-14,(7,7,8)),(18,AZ-14,(7,7,8))): l.light(x,12.6,z,30,c)
# 正面：ひさしと看板
l.box(-15,15,5.2,5.7,AZ-RZ-5.6,AZ-RZ+1.4,(214,216,218),True,'tbnsew');[l.box(x-.25,x+.25,0,5.2,AZ-RZ-5.2,AZ-RZ-4.7,(214,216,218),True) for x in(-14.4,-5,5,14.4)]
l.box(-20,20,11.4,14.4,AZ-RZ-1.3,AZ-RZ-1.,(36,52,84),False);l.text('さいたまスーパーアリーナ',0,12.1,AZ-RZ-1.34,1.9,WHT,'s',mx=37)
# けやき広場：正面の左右に木を格子に植える
for x in np.arange(-50,51,9.):
    for z in(-51,-42.5,-34):
        if abs(x)<11: continue
        if abs(x)<46 and z>-36: continue
        l.box(x-1.3,x+1.3,0,.42,z-1.3,z+1.3,(168,164,152),True);TK.tree(l,rg,x,z,.4,7.4,(112,142,70))
for x in(-8,8):
    for z in(-54,-44,-34): l.beam((x,0,z),(x,6.2,z),.18,(120,126,132));l.box(x-.4,x+.4,6.1,6.4,z-.4,z+.4,(250,246,224),False)
l.light(0,6,-46,16,(9,9,8));l.place(C2,(0,1),GY,V,VP,LT);marker(B,np.array([C2[0],GY+.05,C2[1]-47]),'Saitama Super Arena',2)
# 南の通りから広場へ
a=np.array([23642.,6614.]);ha=float(ground_at(O,np.array([[23642.,6612.]]),12)[0]);pts=[(23642,6613,ha+.03),(23642,6624,(ha+GY)/2+.03),(23644.5,6634,GY+.02),(23650,6641,GY+.02),(23657,6643,GY+.02)];P=np.array([(x,y,z) for x,z,y in pts],float);dd=np.gradient(P[:,XZ],axis=0);dd/=np.hypot(*dd.T)[:,None];nn=np.c_[-dd[:,1],np.zeros(5),dd[:,0]]
for i in range(4):
    B.quad(P[i]-nn[i]*3.3,P[i+1]-nn[i+1]*3.3,P[i+1]+nn[i+1]*3.3,P[i]+nn[i]*3.3,ASP,(0,1,0))
    for s in(-1,1): B.quad(P[i]+nn[i]*3.3*s,P[i+1]+nn[i+1]*3.3*s,P[i+1]+nn[i+1]*4.4*s-[0,.8,0],P[i]+nn[i]*4.4*s-[0,.8,0],(150,148,138),(nn[i][0]*s,2,nn[i][2]*s))
print('アリーナへの道',ha,GY)
B.tris(V.P,V.C,False,True);B.tris(VP.P,[(0,0,0)]*len(VP.P),True,False)
for i,(x,y,z,rr,c) in enumerate(LT): lamp(B,(x,y,z),i,c,rr)
B.save(O)
