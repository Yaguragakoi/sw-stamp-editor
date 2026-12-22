# 静岡空港：標準の滑走路（1164 m）の配置と標示を手本に、約 660 m の滑走路を自作。格納庫・作業台の位置はそのまま
import sys,re,math;sys.path[:0]=['/home/claude/models'];from geo import *
OUT=sys.argv[1] if len(sys.argv)>1 else '/home/claude/out4'
A=(58,58,58);B=(52,52,53);W=(226,226,222);Y=(222,176,40);Z0,Z1=-245,415;X0,X1=66,108   # 滑走路の幅 42
S=Soup();P=Soup();t=.05;m=.10
def slab(poly,col=A): prism(S,poly,-3,t,col);prism(P,poly,-3,t,col)
def mk(x0,x1,z0,z1,c=W,y=m): S.quad((x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1),c,(0,1,0))
def line(a,b,w=.5,c=W,y=m):
    a,b=np.array(a,float),np.array(b,float);d=(b-a)/np.hypot(*(b-a));n=np.array([-d[1],d[0]])*w/2;q=[(p[0],y,p[1]) for p in(a+n,b+n,b-n,a-n)];S.quad(*q,c,(0,1,0))
# 本体（辺を共有する四角・多角形に分け、重ならないようにする）
T0,T1=138,162                                   # 平行誘導路
AP=62                                           # エプロンの半幅
slab([(X0,Z0),(X1,Z0),(X1,Z1),(X0,Z1)])
slab([(X1,-AP-26),(X1+8,-AP-10),(X1+18,-AP-2),(T0,-AP),(272,-AP),(272,AP),(T0,AP),(X1+18,AP+2),(X1+8,AP+10),(X1,AP+26)])
for s,e in((-1,Z0),(1,Z1)):
    q=[(T0,s*AP),(T1,s*AP),(T1,e-s*8),(T1-8,e),(X1,e),(X1,e-s*30),(T0-8,e-s*30),(T0,e-s*38)];slab(q)
    line((T0+12,s*AP),(T0+12,e-s*26),.6,Y);line((T0+12,e-s*26),(T0+1,e-s*15),.6,Y);line((T0+1,e-s*15),(X1+2,e-s*15),.6,Y)
    for k in(0,1.6): line((X1+12+k,e-s*2),(X1+12+k,e-s*28),.7,W if k else Y)
    line((T0+1,s*AP),(T1-1,s*AP),.8)
# 滑走路の標示
c=(X0+X1)/2
for x in(X0+3,X1-3): mk(x-.4,x+.4,Z0+22,Z1-22)
for s,e in((1,Z0),(-1,Z1)):
    z=lambda a:e+s*a
    def r(x0,x1,a,b,c_=W): mk(x0,x1,min(z(a),z(b)),max(z(a),z(b)),c_)
    r(X0+2.6,X1-2.6,21,22.4)
    for k in range(6):
        for g in(-1,1): x=c+g*(2.6+k*2.5);r(x-.75,x+.75,26,46)      # 末端標識
    for g in(-1,1): r(c+g*7.5-2.6,c+g*7.5+2.6,112,134)              # 目標点
    for a,n in((82,2),(158,1)):
        for k in range(n):
            for g in(-1,1): x=c+g*(6+k*3);r(x-.8,x+.8,a,a+16)
    for g in(-1,1): line((c+g*9,z(4)),(c,z(17)),.9,Y)               # 過走帯の山形
    # 番号 12 / 30（7 セグ風の太字）
    SEG={'1':'bc','2':'abged','3':'abgcd','0':'abcdef'}
    for i,ch in enumerate('12' if s>0 else '30'):
        ox=(i-.5)*7.5
        def sg(u0,u1,a,b): x=[c+s*(ox+u) for u in(u0,u1)];r(min(x),max(x),a,b)
        for q in SEG[ch]: sg(*{'a':(-2.3,2.3,65.6,67),'g':(-2.3,2.3,59.3,60.7),'d':(-2.3,2.3,53,54.4),'b':(1.1,2.3,60,67),'c':(1.1,2.3,53,60),'f':(-2.3,-1.1,60,67),'e':(-2.3,-1.1,53,60)}[q])
z=Z0+76
while z<Z1-78: mk(c-.45,c+.45,z,z+12);z+=22
# エプロン：誘導線・駐機位置・縁
line((X1+4,0),(190,0),.6,Y);line((T0+12,-AP),(T0+12,AP),.6,Y)
for g in(-1,1):
    line((T0+12,g*44),(214,g*44),.5,Y);mk(213,214.4,g*44-4,g*44+4,W)
    line((168,g*(AP-1.5)),(270,g*(AP-1.5)),.5)
    for x in(180,232): line((x,g*33),(x,g*55),.35)
# ターミナル：小さな平屋＋2 階、茶畑の緑の帯。エプロンの外（滑走路の東側）
C=(206,204,196);G=(86,128,62);GL=(64,92,112);TX=(176,190);TZ=(74,128)
def solid(x0,x1,y0,y1,z0,z1,col,top=None): box(S,x0,x1,y0,y1,z0,z1,col,'tnsew',top);box(P,x0,x1,y0,y1,z0,z1,col,'tnsew')
solid(168,200,-3,.35,64,138,(150,150,146));solid(178,194,.35,6.2,76,126,C,(150,152,152));solid(182,192,6.2,9.2,88,114,C,(160,162,160))
for y0,y1,x,z0,z1 in((1.6,4.2,177.94,78,124),(6.9,8.5,181.94,89,113)): box(S,x,x+.05,y0,y1,z0,z1,GL,'w')
box(S,177.5,178,4.9,5.7,75.5,126.5,G,'tbnsw');box(S,181.5,182,8.6,9.3,87.5,114.5,G,'tbnsw')
for k in range(9): box(S,177.85,177.95,1.6,4.2,82+k*4.6,82.4+k*4.6,C,'wns')
solid(171,177.5,3.2,3.5,96,106,(176,178,178))
for a in(97,105): cyl(S,172,a,.18,.35,3.2,(150,150,150),6,top=False)
# 茶畑のうね（ターミナルの横）
for k in range(7):
    x=206+k*4.2;zc=(76,132)
    pr=[(-1.1,0),(-.95,.65),(-.45,1.),(.45,1.),(.95,.65),(1.1,0)]
    for (u,v),(u2,v2) in zip(pr[:-1],pr[1:]): S.quad((x+u,v-.1,zc[0]),(x+u2,v2-.1,zc[0]),(x+u2,v2-.1,zc[1]),(x+u,v-.1,zc[1]),(78+int(v*14),122+int(v*12),54),((u+u2),1,0))
    for z_,s in((zc[0],-1),(zc[1],1)):
        for a,b in zip(pr[1:-1],pr[2:]): S.tri((x+pr[0][0],-.1,z_),(x+a[0],a[1]-.1,z_),(x+b[0],b[1]-.1,z_),(74,112,52),(0,0,s))
# 管制塔
solid(204,210,-3,14,56+6+12-8,56+6+12-2,(214,212,204)) if False else None
cyl(S,199,146,2.6,-3,15,(214,212,204),10);cyl(P,199,146,2.6,-3,20,(0,0,0),10);cyl(S,199,146,3.4,15,16.2,(150,152,150),10,r1=4.4,bottom=True);cyl(S,199,146,4.1,16.2,19,GL,10,top=False,r1=4.6);cyl(S,199,146,5,19,19.7,G,10,bottom=True);cyl(S,199,146,.12,19.7,23,(200,60,50),5)
# 吹き流し
cyl(S,120,-150,.14,-1,6,(200,200,196),6);beam(S,(120,5.7,-150),(120,5.1,-147.4),.75,(224,96,40));beam(S,(120,5.1,-147.4),(120,4.7,-146),.45,W)
# 灯火の台
for z in range(Z0+30,Z1-20,30):
    for x in(X0-1.2,X1+1.2):
        if x>X1 and (abs(z)<AP+28 or z<Z0+34 or z>Z1-34): continue
        box(S,x-.18,x+.18,-.4,.45,z-.18,z+.18,(236,236,210),'tnsew')
import os;d='meshes/sw_port/arid_island_17_5_szo';os.makedirs(OUT+'/meshes/sw_port',exist_ok=True)
F=write_meshes(S,OUT+'/'+d);write_phys(P,OUT+'/'+d+'_phys.phys');print(S.ntri(),P.ntri(),F)
f=OUT+'/data/tiles/arid_island_17_5.xml';s=open(f).read()
s=s.replace('meshes/mainland_assets/mainland_runway.mesh',d+'_0.mesh').replace('meshes/mainland_assets/mainland_runway_phys.phys',d+'_phys.phys')
# 滑走路の灯り 16 灯を新しい両端へ
O=np.array([-372.300777,-139.634421]);M=np.array([[-.199368,-.979925],[.979925,-.199368]])
for k in range(16):
    i=19+k;a=30*(k%8);lz=(Z0+30+a if k<8 else Z1-30-a);w=np.array([c,lz])@M+O
    def fx(m): e=re.sub(r'\b30="[^"]*"',f'30="{w[0]:.4f}"',m[0]);return re.sub(r'\b32="[^"]*"',f'32="{w[1]:.4f}"',e)
    s,n=re.subn(rf'<light id="omni{i}"[^>]*>\s*<transform[^>]*/>',fx,s);assert n==1,i
open(f,'w').write(s)
