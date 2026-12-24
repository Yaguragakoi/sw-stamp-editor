# 貨物ターミナル（隅田川・吹田）：コンテナホーム・門形クレーン・荷役機械・倉庫・事務所・門・20 両×2 線の作業台 → out_fr
import sys,os,json,math;sys.path[:0]=['/home/claude/port','/home/claude/land2','/home/claude/town','/home/claude/models','/home/claude/yk','/home/claude/fix'];sys.argv=['x']
import numpy as np,frgeo;from ptkit import *;from kit import *;from dem import center;from pt_emit import emit
CC=(176,174,166);AS=(98,100,104);YL=(230,196,60);WH_=(236,236,230);NV=(26,58,110);RD_=(206,64,48);ST=(120,126,132);JR=(122,52,74);CLR=[JR,JR,JR,JR,(70,110,160),(196,196,190),(60,120,96),(200,120,50)]
C40=[(40,60,110),(150,60,50),(70,130,90),(190,150,60),(196,196,192),(90,96,104),(30,110,130)]
def cont(l,x,z,y,L_,c,hit=True):
    """コンテナ（長さは z 方向）：両わきに扉、角の金具"""
    h=2.5 if L_<8 else 2.6;l.box(x-1.22,x+1.22,y,y+h,z-L_/2,z+L_/2,c,hit,'tnsew',sh(c,1.12))
    for s in(-1,1):
        f='e' if s>0 else 'w'
        if L_<4: l.pane(f,z-1.45,z-.05,y+.18,y+h-.18,x+s*1.235,sh(c,.86));l.pane(f,z+.05,z+1.45,y+.18,y+h-.18,x+s*1.235,sh(c,.86));l.pane(f,z-1.2,z-.5,y+1.5,y+2.0,x+s*1.25,WH_)
        else:
            for q in np.arange(z-L_/2+.5,z+L_/2-.4,1.25): l.pane(f,q,q+.6,y+.2,y+h-.2,x+s*1.235,sh(c,.86))
    l.pane('n',x-.95,x+.95,y+.2,y+h-.2,z+L_/2+.015,sh(c,.9));l.pane('s',x-.95,x+.95,y+.2,y+h-.2,z-L_/2-.015,sh(c,.9))
def crane(l,x0,x1,z,H=11.4,c=(226,150,40)):
    """門形クレーン：脚は x0・x1、桁は x 方向"""
    for x in(x0,x1):
        l.box(x-.5,x+.5,.35,1.2,z-5.2,z+5.2,c);[l.cyl(x,z+q,.34,0,.6,(50,50,54),8) for q in(-4.4,-3.2,3.2,4.4)]
        for s in(-1,1): l.beam((x,1.2,z+s*4.2),(x,H,z+s*1.7),.62,c,True)
        l.beam((x,H*.55,z-3.0),(x,H*.55,z+3.0),.34,c)
    for s in(-1.7,1.7): l.box(min(x0,x1)-2.4,max(x0,x1)+2.4,H,H+1.3,z+s-.4,z+s+.4,c)
    for x in(min(x0,x1)-2.2,max(x0,x1)+2.2): l.box(x-.25,x+.25,H+.1,H+1.1,z-1.7,z+1.7,c,False)
    xm=(x0*.35+x1*.65);l.box(xm-1.5,xm+1.5,H+1.3,H+2.6,z-2.1,z+2.1,(210,214,216));l.box(xm+1.7,xm+3.5,H-2.6,H-.3,z-.9,z+.9,(230,232,230));l.pane('w',z-.8,z+.8,H-2.2,H-.8,xm+1.68,(50,64,80));l.pane('e',z-.8,z+.8,H-2.2,H-.8,xm+3.52,(50,64,80))
    [l.beam((xm+a,H,z+b),(xm+a*.8,5.2,z+b*1.6),.06,(60,60,62)) for a in(-.8,.8) for b in(-1.2,1.2)];l.box(xm-1.1,xm+1.1,4.8,5.2,z-3,z+3,YL,False,'tbnsew')
    for i in range(5): l.box(x1-.52,x1+.52,.36+0*i,1.19,z-5.22+i*2.3,z-4.4+i*2.3,(40,40,42),False,'ew')
def office(l,x0,x1,z0,z1,name,fr):
    """3 階建ての事務所。fr＝正面の向き"""
    W=(226,226,218)
    for k in range(3): l.box(x0,x1,-.4 if k==0 else k*3.3,(k+1)*3.3,z0,z1,W);l.box(x0-.06,x1+.06,(k+1)*3.3-.3,(k+1)*3.3,z0-.06,z1+.06,(150,160,170),False,'nsew')
    for k in range(3):
        for f,a,b,p in(('e',z0,z1,x1),('w',z0,z1,x0),('n',x0,x1,z1),('s',x0,x1,z0)): win(l,r,f,a+.8,b-.8,k*3.3+1.0,k*3.3+2.5,p,max(2,int((b-a)/3)),w=.7)
    l.box(x0-.25,x1+.25,9.9,10.6,z0-.25,z1+.25,(206,206,200),True);l.box((x0+x1)/2-2,(x0+x1)/2+2,10.6,13.2,(z0+z1)/2-2.5,(z0+z1)/2+2.5,(214,216,214));[l.box(x0+1.5+i*2.4,x0+3.1+i*2.4,10.6,11.6,z0+1,z0+2.4,(190,194,194),False) for i in range(3)]
    px=x1+.3 if fr=='e' else x0-.3;s=1 if fr=='e' else -1;zm=(z0+z1)/2;l.box(min(px,px+s*2.4),max(px,px+s*2.4),2.9,3.15,zm-3,zm+3,NV,True,'tbnsew');[l.beam((px+s*2.2,0,zm+q),(px+s*2.2,2.9,zm+q),.16,ST) for q in(-2.7,2.7)];l.pane(fr,zm-1.5,zm+1.5,.05,2.4,px-s*.24,(70,96,116))
    for f,p in(('e',x1+.3),('w',x0-.3)): l.box(p-.1,p+.1,10.7,12.3,z0+1,z1-1,WH_,False);l.text(name,p+(.12 if f=='e' else -.12),11.5,zm,1.05,NV,f,mx=z1-z0-3)
V=L();MK=[];EX={};nb=0
def T0(X_,Z_,p,y): return f'<transform 00="{X_[0]:.6f}" 02="{X_[1]:.6f}" 20="{Z_[0]:.6f}" 22="{Z_[1]:.6f}" 30="{p[0]:.4f}" 31="{y:.4f}" 32="{p[1]:.4f}"/>'
def bench(o,at,ta,edit,size,grid,Xe,ye):
    """at＝作業台の場所、ta＝人が立つ側"""
    global nb
    nb+=1;k=(2+int(at[0]//1000),3+int(at[1]//1000));k2=(2+int(edit[0]//1000),3+int(edit[1]//1000));assert k==k2,(k,k2);c=center(*k);c=np.array([c[0],c[1]]);I=EX.setdefault(f'arid_island_{k[0]}_{k[1]}',{});X_=-np.array(ta);Z_=np.array([-X_[1],X_[0]]);p=np.array(at)-c;e=np.array(edit)-c;yb=o.S+.943;t=T0(X_,Z_,p,yb)
    I.setdefault('meshes',[]).append(f'\t\t<mesh id="sxf_{nb}_bench" file_name="meshes/workbench.mesh">\n\t\t\t{t}\n\t\t</mesh>');I.setdefault('physics_meshes',[]).append(f'\t\t<physics_mesh id="sxf_{nb}_benchphys" file_name="meshes/workbench_phys.phys">\n\t\t\t{t}\n\t\t</physics_mesh>')
    Ze=np.array([-Xe[1],Xe[0]]);I.setdefault('edit_areas',[]).append(f'\t\t<edit_area id="sxf_{nb}_edit" grid_size="{grid}">\n\t\t\t{T0(Xe,Ze,e,ye)}\n\t\t\t<size x="{size[0]}" y="{size[1]}" z="{size[2]}"/>\n\t\t</edit_area>')
    I.setdefault('interactables',[]).append(f'\t\t<interactable id="sxf_{nb}_interact" target_object_id="sxf_{nb}_edit" label="Workbench" interact_type="2">\n\t\t\t<transform 30="{p[0]:.4f}" 31="{yb:.4f}" 32="{p[1]:.4f}"/>\n\t\t\t<size x="1.9" y="1.9" z="1.9"/>\n\t\t</interactable>')
for io,o in enumerate(frgeo.S):
    o.S=o.Y-.30;l=L();r=np.random.default_rng(70+io);import ak,ptkit,kit;ptkit.r=r;ak.r=r
    ex=np.array([o.u[1],-o.u[0]]);sb=1. if ex@o.v>0 else -1.;k=-sb   # x＝sb·b。コンテナの側＝k の向き
    X=lambda d:k*d
    def bx(d0,d1,y0,y1,z0,z1,c,hit=True,f='tnsew',top=None): l.box(min(X(d0),X(d1)),max(X(d0),X(d1)),y0,y1,z0,z1,c,hit,f,top)
    def fl(d0,d1,z0,z1,y,c): l.flat(min(X(d0),X(d1)),max(X(d0),X(d1)),z0,z1,y,c)
    g0,g1=o.gs,694.;out='e' if k>0 else 'w';inn='w' if k>0 else 'e'
    # 荷役ホーム（線路と同じ高さの舗装）。広い面は 40 m ごとに分ける
    zz=np.linspace(g0,g1,int((g1-g0)/40)+1)
    for a,b in zip(zz[:-1],zz[1:]): bx(3.4,33.,-1.0,0,a,b,sh(CC,r.uniform(.985,1.015)),True,'tnsew');bx(33.,50.4,-1.0,0,a,b,sh(AS,r.uniform(.98,1.02)),True,'tnsew')
    fl(4.0,4.25,g0+1,664,.02,YL);fl(32.9,33.15,g0+1,g1-1,.02,YL);fl(49.6,49.8,g0+1,g1-1,.02,WH_)
    for z in np.arange(g0+14,g1-8,12.): fl(42.9,43.1,z,z+5,.02,WH_)
    for z in np.arange(g0+20,650,28.): fl(5.,13.4,z-.08,z+.08,.02,WH_)
    # コンテナ：線路ぎわの 12 ft 列、奥の 2 列と 40 ft の山。車の作業台・倉庫・事務所の所は空ける
    tz=g0+58;cut=next(a for a in np.arange(200,660,.5) if int(o.w(a,0)[0]//1000)!=int(o.w(100,0)[0]//1000) or int(o.w(a,0)[1]//1000)!=int(o.w(100,0)[1]//1000));am=cut-19.;zc=[g0+110,am-70];free=lambda z:not any(abs(z-q)<9 for q in zc) and not am-9<z<am+22
    for z in np.arange(tz,560,4.1):
        if not free(z): continue
        n=int((z-tz)//41)
        if n%4!=3 and r.random()<.86:
            for h in range(1+(r.random()<.42)): cont(l,X(9.3),z,h*2.52,3.72,CLR[int(r.integers(8))])
        if n%4!=1 and r.random()<.9:
            for h in range(1+int(r.integers(0,2))): cont(l,X(11.95),z,h*2.52,3.72,CLR[int(r.integers(8))])
    for z in np.arange(tz+4,552,13.2):
        if not free(z+0.) or not free(z+5) or not free(z-5): continue
        for j in range(3):
            for h in range(int(r.integers(0,4))): 
                if r.random()<.55: cont(l,X(21.6+j*2.75),z,h*2.62,12.1,C40[int(r.integers(7))])
                else: [cont(l,X(21.6+j*2.75),z+q,h*2.62,6.0,C40[int(r.integers(7))]) for q in(-3.05,3.05)]
    for q in zc:   # 門形クレーンとレール
        crane(l,X(6.2),X(30.6),q)
    for d in(6.2,30.6): fl(d-.09,d+.09,g0+60,556,.03,(96,86,80))
    # 荷役機械・トラック
    for q in(g0+84,g0+212,g0+296,g0+392): 
        if q<550 and free(q): reach(l,X(17.2),q,0,0 if r.random()<.5 else math.pi)
    for q in(g0+100,g0+178,g0+262,g0+352): 
        if q<550 and free(q): forklift(l,X(15.8),q,0,r.uniform(0,6))
    for i,q in enumerate((g0+72,g0+168,g0+286,g0+400)):
        if q<540: truck(l,X(36.4),q,0,0,[(60,110,180),(200,70,60),(230,230,226),(40,120,90)][i],C40[i+1],i%2==1)
    # 倉庫（正面＝車の通路の側）、パレット
    T=L();ptkit.soko(T,r,58,13,o.name[:-6]+'貨物倉庫',(214,212,200));put_(l,T,X(27.6),0,602,-math.pi/2 if k>0 else math.pi/2);[pallets(l,X(32.),q,0) for q in(577,627)] if 0 else None
    pallets(l,X(8.4),578,0);pallets(l,X(8.4),600,0);pallets(l,X(8.4),626,0)
    # 事務所と駐車
    office(l,min(X(12),X(23)),max(X(12),X(23)),646,670,o.name,out)
    for i in range(6): fl(25.2,30.4,646+i*3.,646.1+i*3.,.02,WH_)
    for i in(0,2,3): car(l,r,X(27.8),647.5+i*3.,'x',0.)
    # 照明塔・柵
    for z in np.linspace(g0+20,g1-34,6): mast(l,X(32.2) if abs(z-602)>36 else X(35.),z,0,20.)
    fence(l,(X(50.6),g0),(X(50.6),g1),0,2.2,step=5.2);fence(l,(-X(19.),20),(-X(19.),g1),-.3,2.2,step=5.2);fence(l,(X(3.8),g0),(X(38.4),g0),0,2.2,step=5.) ;fence(l,(X(3.8),g1),(X(38.4),g1),0,2.2,step=5.)
    if o.gate[0]>400: fence(l,(X(38.4),g0),(X(50.6),g0),0,2.2,step=5.)
    else: fence(l,(X(38.4),g1),(X(50.6),g1),0,2.2,step=5.)
    gate(l,X(43.),o.gate[0]+(7 if o.gate[0]<400 else -7),0,0,o.name)
    # 車止め
    for b in o.B:
        x=sb*b
        for z in(o.L-1.1,): l.box(x-1.25,x+1.25,-.2,1.7,z-.2,z+.9,RD_);l.box(x-1.27,x+1.27,.75,1.1,z-.22,z-.19,(236,236,232),False,'s');l.box(x-1.0,x+1.0,1.0,1.3,z-.75,z-.2,(52,58,66),False)
    # 作業台：編集範囲と同じタイルに置く必要があるので、手前の車（1〜）は中ほど、奥の車は線路の終わりに置く
    n1=sum(ca<cut-1 for ca in o.car);print('  タイルの境',cut,'手前',n1,'両 奥',20-n1,'両')
    def deck(z0,xs,js,main):
        w0,w1=min(xs)-6.2,max(xs)+6.2;rows=(len(js)+3)//4;ze=z0+rows*3.05+2.6
        if main: q_=X(3.4);d0,d1=(w0,q_) if k>0 else (q_,w1);l.box(d0,d1,-1.2,0,z0-1.6,g1,CC,True,'tnsew',(186,184,176))
        l.flat(w0,w1,z0-1.6,z0-1.35,.02,YL);xm=(w0+w1)/2;H_=4.4
        l.box(w0+.4,w1-.4,H_,H_+1.3,z0-.75,z0-.5,NV,True);l.text(f'{o.name} {js[0]+1}-{js[-1]+1}号車',xm,H_+.65,z0-.48,.95,WH_,'n',mx=w1-w0-2);l.text(o.name,xm,H_+.65,z0-.77,.95,WH_,'s',mx=w1-w0-2);[l.beam((x,0,z0-.6),(x,H_,z0-.6),.26,ST,True) for x in np.linspace(w0+.6,w1-.6,3)]
        for t,(x0,bt) in enumerate(zip(xs,(0.,6.6))):
            l.box(x0-3.,x0+3.,3.3,4.05,z0-.62,z0-.5,WH_,False);l.text(f'{t+1}番線',x0,3.68,z0-.48,.55,NV,'n',mx=5.4)
            for i,j in enumerate(js):
                rw,cl=divmod(i,4);z=z0+1.6+rw*3.05;x=x0-(cl-1.5)*2.55
                bench(o,o.o+ex*x+o.u*z,o.u,o.w(o.car[j],bt),(5,6,25),7,ex,o.Y+3);l.box(x-.04,x+.04,0,2.2,z-1.02,z-.95,ST,False);l.box(x-.62,x+.62,2.05,2.5,z-1.0,z-.94,[NV,(28,110,70)][t],False);l.text(f'{t+1}-{j+1}',x,2.275,z-.93,.34,WH_,'n',mx=1.1)
        sp=o.o+ex*xm+o.u*(z0+3.05+.05);MK.append([o.en if main else o.en.replace('Terminal',f'Cars 1-{n1}'),float(sp[0]),o.S+.02,float(sp[1]),float(sp[0]),float(sp[1])]);l.light(xm,H_+.2,z0+4,14,(9,8.6,7.6))
    deck(676.,[sb*-1.4,sb*11.4],list(range(n1,20)),True);deck(am,[X(10.8),X(22.6)],list(range(n1)),False)
    for ca,j in zip(o.car,range(20)):   # 号車札（線路の間に、低く）
        x=sb*-2.95;l.box(x-.03,x+.03,-.3,.62,ca-.03,ca+.03,ST,False);l.box(x-.04,x+.04,.3,.66,ca-.36,ca+.36,WH_,False);[l.text(str(j+1),x+q,.48,ca,.3,NV,f) for q,f in((.05,'e'),(-.05,'w'))]
    # トラックの作業台
    zt=g0+30;tx=X(22.);l.box(tx-9,tx+9,0,.03,zt-10,zt+10,(104,106,110),False,'t');[l.flat(*q,.05,YL) for q in((tx-8.6,tx+8.6,zt-9.6,zt-9.4),(tx-8.6,tx+8.6,zt+9.4,zt+9.6),(tx-8.6,tx-8.4,zt-9.6,zt+9.6),(tx+8.4,tx+8.6,zt-9.6,zt+9.6))]
    xb=X(10.4);bench(o,o.o+ex*xb+o.u*zt,ex*-k,o.o+ex*tx+o.u*zt,(16.5,6,18.5),3,ex,o.S+3.05)
    l.place(o.o,o.u,o.S,V.V,V.P,V.LT);print(o.name,'面',len(l.V.P),'当たり',len(l.P.P))
json.dump(MK,open('/home/claude/land2/marks_fr.json','w'),ensure_ascii=False);emit(V,'/home/claude/out_fr','sw_land','sxf','fr',EX);print('作業台',nb)
