# 港の貨物駅（横浜港・名古屋港）：荷役ホーム・コンテナ・門形クレーン・上屋・車止め・トラックの作業台 → out_fp
import sys;src=open('/home/claude/land2/fr.py').read();src=src[:src.index('for io,o in enumerate(frgeo.S):')].replace('sxf_','sxi_');exec(src)
import fpgeo
for io,o in enumerate(fpgeo.S):
    o.S=o.Y-.30;l=L();r=np.random.default_rng(170+io);import ak,ptkit,kit;ptkit.r=r;ak.r=r
    ex=np.array([o.u[1],-o.u[0]]);sb=1. if ex@o.v>0 else -1.;k=-sb;X=lambda d:k*d
    def bx(d0,d1,y0,y1,z0,z1,c,hit=True,f='tnsew',top=None): l.box(min(X(d0),X(d1)),max(X(d0),X(d1)),y0,y1,z0,z1,c,hit,f,top)
    def fl(d0,d1,z0,z1,y,c): l.flat(min(X(d0),X(d1)),max(X(d0),X(d1)),z0,z1,y,c)
    Lz=o.L;yk=io==0;g0,g1=(96.,Lz+16) if yk else (100.,Lz+6);D1=23.4 if yk else 30.;D2=23.4 if yk else 40.
    if yk:   # 横浜：瑞穂の床（z=4026）の手前までと、その先は岸壁まで
        bx(3.4,D1,-1.,0,g0,g1,CC,True);q0=o.o[0];a0=23331-q0;bx(D1,61.6,-1.,0,a0,g1,CC,True);fl(60.0,60.2,a0+1,g1-1,.02,YL)
    else:
        bx(3.4,D1,-1.,0,g0,g1,CC,True);bx(D1,D2,-1.,0,g0,g1,AS,True);fl(D1-.1,D1+.1,g0+1,g1-1,.02,YL)
    fl(4.0,4.25,g0+1,Lz-6,.02,YL)
    zt=g0+22;tx=X(13.4 if yk else 16.);free=lambda z:z>zt+16
    cr=[g0+92,g0+190] if yk else [g0+80]
    for z in np.arange(zt+18,Lz-26,4.1):
        if min(abs(z-q) for q in cr)<7: continue
        if r.random()<.82:
            for h in range(1+(r.random()<.4)): cont(l,X(8.6),z,h*2.52,3.72,CLR[int(r.integers(8))])
    for z in np.arange(zt+24,Lz-30,13.2):
        if min(abs(z-q) for q in cr)<10: continue
        for j in range(2):
            for h in range(int(r.integers(0,4))): cont(l,X(16.2+j*2.75),z,h*2.62,12.1,C40[int(r.integers(7))])
    for q in cr: crane(l,X(6.0),X(21.6),q,10.6,(60,110,170) if yk else (200,70,56))
    if yk:   # 岸壁の側
        for z in np.arange(a0+12,g1-10,13.2):
            for j in range(3):
                for h in range(int(r.integers(0,3))): cont(l,X(36+j*2.75),z,h*2.62,12.1,C40[int(r.integers(7))])
        reach(l,X(48),a0+30,0,0);truck(l,X(28.5),a0+26,0,0,(230,230,226),(60,110,170));forklift(l,X(52),a0+60,0,1.);mast(l,X(56),a0+48,0,18.)
    else:
        T=L();ptkit.soko(T,r,46,12,'稲永上屋',(210,206,192));put_(l,T,X(28.),0,Lz-32,-math.pi/2 if k>0 else math.pi/2) if 0 else None
        reach(l,X(25.5),g0+60,0,math.pi);truck(l,X(35),g0+70,0,0,(200,70,60),(196,196,190));truck(l,X(35),g0+130,0,math.pi,(60,110,180),(70,130,90),True);forklift(l,X(24),g0+110,0,2.)
    for z in np.linspace(g0+14,g1-24,3): mast(l,X(22.6 if yk else 29.),z,0,18.)
    for b in o.B:
        x=sb*b;z=Lz-1.1;l.box(x-1.25,x+1.25,-.2,1.7,z-.2,z+.9,RD_);l.box(x-1.27,x+1.27,.75,1.1,z-.22,z-.19,(236,236,232),False,'s');l.box(x-1.0,x+1.0,1.0,1.3,z-.75,z-.2,(52,58,66),False)
    w0,w1=sorted((sb*18.,X(3.4)));l.box(w0,w1,-1.,0,Lz+1.2,g1,CC,True);xm=(sb*7.);l.box(xm-9,xm+9,3.9,5.2,Lz+3.,Lz+3.25,NV,True);[l.beam((xm+q,0,Lz+3.1),(xm+q,3.9,Lz+3.1),.26,ST,True) for q in(-8.6,8.6)];[l.text(o.name,xm,4.55,Lz+q,.95,WH_,f,mx=15) for q,f in((2.97,'s'),(3.28,'n'))]
    l.box(tx-9,tx+9,0,.03,zt-10,zt+10,(104,106,110),False,'t');[l.flat(*q,.05,YL) for q in((tx-8.6,tx+8.6,zt-9.6,zt-9.4),(tx-8.6,tx+8.6,zt+9.4,zt+9.6),(tx-8.6,tx-8.4,zt-9.6,zt+9.6),(tx+8.4,tx+8.6,zt-9.6,zt+9.6))]
    b_=o.o+ex*tx+o.u*(zt+11.);bench(o,b_,o.u,o.o+ex*tx+o.u*zt,(16.5,6,18.5),3,ex,o.S+3.05)
    sp=o.o+ex*tx+o.u*(zt+14.5);MK.append([o.en,float(sp[0]),o.S+.02,float(sp[1]),float(sp[0]),float(sp[1])]);l.place(o.o,o.u,o.S,V.V,V.P,V.LT);print(o.name,len(l.V.P))
json.dump(MK,open('/home/claude/land2/marks_fp.json','w'),ensure_ascii=False);emit(V,'/home/claude/out_fp','sw_land','sxi','fp',EX);print('作業台',nb)
