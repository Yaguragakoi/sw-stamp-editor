# 海ほたる・風の塔・久里浜と金谷のフェリー港・木更津の店 → out_aq
import sys;src=open('/home/claude/land2/by.py').read();src=src[:src.index('# ---- 岸壁')]+src[src.index('def bench('):src.index("Y=3.6;V.box(23283")];exec(src.replace('sxb_','sxo_'))
def fl(x0,x1,z0,z1,y,c=WH_): V.flat(x0,x1,z0,z1,y,c)
# ---- 海ほたる：船の形の島。上の床（y=13）が駐車場、下に船着き場
Y=13.;xa,xb,za,zb=24300.,24352.,3806.,3914.;xm=(xa+xb)/2
hull=[(xa,za+10),(xa+12,za-8),(xb-12,za-8),(xb,za+10),(xb,zb-14),(xm+8,zb+12),(xm-8,zb+12),(xa,zb-14)]
def pris(P,y0,y1,c,top=None,hit=True):
    cx=sum(p[0] for p in P)/len(P);cz=sum(p[1] for p in P)/len(P)
    for S_ in((V.V,V.P) if hit else (V.V,)):
        for i in range(len(P)):
            a,b=P[i],P[(i+1)%len(P)];S_.quad((a[0],y0,a[1]),(b[0],y0,b[1]),(b[0],y1,b[1]),(a[0],y1,a[1]),c,((a[0]+b[0])/2-cx,0,(a[1]+b[1])/2-cz));S_.tri((cx,y1,cz),(a[0],y1,a[1]),(b[0],y1,b[1]),top or c,(0,1,0))
ins=lambda P,k:[(xm+(x-xm)*(1-k),(za+zb)/2+(z-(za+zb)/2)*(1-k)) for x,z in P]
pris(ins(hull,-.16),-12,2.6,CO,(176,174,166));pris(hull,2.6,5.4,(214,216,214));pris(ins(hull,.03),5.4,8.6,(90,120,140));pris(hull,8.6,Y-.02,(236,238,236),AS)
for k in range(8):   # 側面の帯と窓の柱
    pass
def ring(P,y0,h,c,gap=None):
    n=len(P)
    for i in range(n):
        a,b=np.array(P[i]),np.array(P[(i+1)%n]);Lq=np.hypot(*(b-a));t=(b-a)/Lq;segs=[(0,Lq)]
        if gap and i==gap[0]: segs=[(0,gap[1]),(gap[2],Lq)]
        for u,v in segs:
            for q in(h*.55,h): V.beam((*(a+t*u),),(0,0),0,c) if 0 else V.beam(((a+t*u)[0],y0+q,(a+t*u)[1]),((a+t*v)[0],y0+q,(a+t*v)[1]),.08,c)
            for w_ in np.arange(u,v+.1,2.6): p=a+t*w_;V.box(p[0]-.05,p[0]+.05,y0,y0+h,p[1]-.05,p[1]+.05,c,False)
            m=a+t*(u+v)/2;V_=V.V.P;n0=len(V.V.P);ob(m,t,np.array([-t[1],t[0]]),(v-u)/2,.06,y0,y0+h,c);del V.V.P[n0:];del V.V.C[n0:]   # 当たりだけ
Zr=3862.   # 出入口の高さの位置
aL=np.array(hull[-1]);ln=zb-14-(za+10);ring(hull,Y-.02,1.1,(226,230,232),(1,8.8,19.2))
T=L();T.box(-17,17,0,4.4,0,14,(236,236,230));T.box(-18,18,4.4,4.9,-3,15,(60,130,170),True,'tbnsew');T.pane('s',-15,15,.2,3.6,-.05,(96,140,160));win(T,r,'n',-15,15,1,3.4,14,8,w=.7);T.box(-13,13,4.9,8.6,2,13,(240,240,236));win(T,r,'s',-12,12,5.8,7.8,2,7,w=.75);win(T,r,'n',-12,12,5.8,7.8,13,7,w=.75);T.box(-14,14,8.6,9.,1,14,(60,130,170),True,'tbnsew');T.text('海ほたる',0,3.95+3.0,1.94,1.5,(20,90,140),'s') if 0 else None;T.box(-6,6,9.,11.2,6.8,7.2,WH_,False);[T.text('海ほたる',0,10.1,q,1.7,(20,90,140),f) for q,f in((6.76,'s'),(7.24,'n'))]
put_(V,T,xm,Y,zb-19,0)
for x in(xm-15,xm+15): mast(V,x,za+6,Y,12.);
for i in range(12):
    x=xa+13+i*2.75;fl(x-.06,x+.06,3869,3879,Y+.02)
    if i<11:
        for s in(-1,1):
            if r.random()<.55: car(V,r,x+1.375,3874+s*2.5,'z',y=Y)
fl(xa+13,xa+13+11*2.75,3873.94,3874.06,Y+.02)
for x in(xa+15.5,xb-12.):
    z=3826.;[fl(*q,Y+.02,YL) for q in((x-8.4,x+8.4,z-9.4,z-9.2),(x-8.4,x+8.4,z+9.2,z+9.4),(x-8.4,x-8.2,z-9.4,z+9.4),(x+8.2,x+8.4,z-9.4,z+9.4))];bench((x,z+13.),(0,1),(x,z),(16.5,6,18.5),Y+.02,Y)
MK.append(['Umihotaru Parking Area',xm,Y+.02,3845.,xm,3845.])
# 船着き場（東側）：浮き桟橋と階段
V.box(xb+2.5,xb+14,-9,1.3,3850,3856,CO,True);V.box(xb+14,xb+18,-9,1.3,3822,3884,CO,True,'tnsew',(186,184,176));[V.box(xb+18,xb+18.3,.1,1.1,z-.35,z+.35,BK,False) for z in range(3826,3884,8)]
for i in range(20): V.box(xb+3.,xb+5.,1.3+i*.58,1.3+(i+1)*.585,3856+i*.8,3856.8+i*.8,(170,174,178)) if 0 else None
V.quad((xb+3.2,1.3,3852),(xb+5.4,1.3,3852),(xb+5.4,2.62,3848),(xb+3.2,2.62,3848),(180,184,186),(0,1,0),True)
k_='sxo';MK.append(['Umihotaru Pier',xb+16,1.32,3853.,xb+16,3853.])
def dock(b,ta,e,yb):   # 船の作業台（大きな編集範囲）
    global nb
    nb+=1;k=(2+int(b[0]//1000),3+int(b[1]//1000));assert k==(2+int(e[0]//1000),3+int(e[1]//1000));o=center(*k);I=EX.setdefault(f'arid_island_{k[0]}_{k[1]}',{});X_=-np.array(ta,float);Z_=np.array([-X_[1],X_[0]]);T0=f'<transform 00="{X_[0]:.6f}" 02="{X_[1]:.6f}" 20="{Z_[0]:.6f}" 22="{Z_[1]:.6f}" 30="{b[0]-o[0]:.4f}" 31="{yb+.943:.4f}" 32="{b[1]-o[1]:.4f}"/>'
    I.setdefault('meshes',[]).append(f'\t\t<mesh id="sxo_{nb}_bench" file_name="meshes/workbench.mesh">\n\t\t\t{T0}\n\t\t</mesh>');I.setdefault('physics_meshes',[]).append(f'\t\t<physics_mesh id="sxo_{nb}_benchphys" file_name="meshes/workbench_phys.phys">\n\t\t\t{T0}\n\t\t</physics_mesh>')
    I.setdefault('edit_areas',[]).append(f'\t\t<edit_area id="sxo_{nb}_edit" grid_size="2">\n\t\t\t<transform 30="{e[0]-o[0]:.3f}" 31="7.25" 32="{e[1]-o[1]:.3f}"/>\n\t\t\t<size x="22.5" y="20.5" z="57.25"/>\n\t\t</edit_area>')
    I.setdefault('interactables',[]).append(f'\t\t<interactable id="sxo_{nb}_interact" target_object_id="sxo_{nb}_edit" label="Workbench" interact_type="2">\n\t\t\t<transform 30="{b[0]-o[0]:.4f}" 31="{yb+.943:.4f}" 32="{b[1]-o[1]:.4f}"/>\n\t\t\t<size x="2" y="1.9" z="2"/>\n\t\t</interactable>')
dock((xb+15.3,3858.),(-1,0),(xb+32,3853.),1.3)
# ---- 風の塔
wx,wz=24372.,4012.;V.cyl(wx,wz,17,-14,3.,CO,20,True);V.cyl(wx,wz,17.2,1.4,2.1,(214,60,50),20)
for dx,h,rr in((-6.5,40,5.2),(6.5,30,4.2)):
    V.cyl(wx+dx,wz,rr,3,h,(238,240,240),14,True,r1=rr*.8)
    for q in np.arange(9,h-4,8): V.cyl(wx+dx,wz,rr*(1-.2*(q-3)/(h-3))+.06,q,q+1.6,(50,120,180),14)
    V.cyl(wx+dx,wz,rr*.8,h,h+.4,(60,70,80),14);V.light(wx+dx,h+2,wz,14,(16,2,1))
# ---- フェリー港
def ferryport(name,en,ox,oz,sx,YQ,ship):
    """sx＝海の向き（x の符号）。岸壁の線が x=ox。可動橋は (ox, oz)"""
    X=lambda a:ox+sx*a;B=lambda a0,a1,y0,y1,z0,z1,c,hit=True,f='tnsew',top=None:V.box(min(X(a0),X(a1)),max(X(a0),X(a1)),y0,y1,z0,z1,c,hit,f,top)
    B(-46,0,-9 if ship is None else 2.2,YQ,oz-34,oz+36.5,(150,152,150),True,'tnsew',AS)
    if ship is None: B(-.3,.2,-9,YQ+.04,oz-34,oz+34,CO)
    F=lambda a0,a1,z0,z1,c=WH_:V.flat(min(X(a0),X(a1)),max(X(a0),X(a1)),z0,z1,YQ+.03,c)
    F(-1.,-.75,oz-33,oz-4.6,YL);F(-1.,-.75,oz+4.6,oz+33,YL)
    for i in range(5): F(-30,-8,oz-9.06-i*3.4,oz-8.94-i*3.4)   # 乗船待ちの列
    for i in range(4):
        for a in(-27,-20,-13):
            if r.random()<.5: car(V,r,X(a),oz-10.7-i*3.4,'x',y=YQ)
    # 可動橋（車が船へ乗り入れる斜路）
    for S_ in(V.V,V.P):
        S_.quad((X(-.1),YQ+.02,oz-3.8),(X(-.1),YQ+.02,oz+3.8),(X(13),1.5,oz+3.8),(X(13),1.5,oz-3.8),(120,124,128),(0,1,0));S_.quad((X(-.1),YQ-.6,oz-3.8),(X(-.1),YQ-.6,oz+3.8),(X(13),.9,oz+3.8),(X(13),.9,oz-3.8),ST,(0,-1,0))
    for z in(oz-3.9,oz+3.9): V.beam((X(0),YQ+1.,z),(X(13),2.5,z),.16,YL,True);V.beam((X(0),YQ-.2,z),(X(13),1.2,z),.5,ST)
    for z in(oz-5.6,oz+5.6): V.box(X(9)-.7,X(9)+.7,-9,YQ+7,z-.7,z+.7,CO);V.beam((X(9),YQ+6.4,z),(X(12.4),1.6,z*.7+oz*.3),.12,(60,62,66))
    V.beam((X(9),YQ+7.3,oz-6),(X(9),YQ+7.3,oz+6),.9,(210,214,216),True)
    for z in(oz-13,oz+13): V.cyl(X(16),z,1.5,-10,2.6,CO,12,True);V.cyl(X(16),z,1.55,1.2,2.2,(230,196,60),12)   # 船を受ける杭
    T=L();T.box(-13,13,0,4.2,0,10,(236,234,226));T.box(-13.6,13.6,4.2,4.7,-2.6,10.4,(40,100,150),True,'tbnsew');T.pane('s',-11,11,.2,3.4,-.05,(96,140,160));win(T,r,'n',-11,11,1,3.2,10,6,w=.7);T.box(-9,9,4.7,7.8,2,9,(236,234,226));win(T,r,'s',-8.4,8.4,5.4,7,2,5,w=.7);T.box(-9.4,9.4,7.8,8.2,1.4,9.6,(40,100,150),True,'tbnsew');T.box(-7.5,7.5,8.2,10.2,5,5.3,WH_,False);[T.text(name,0,9.2,q,1.35,(20,70,130),f,mx=14) for q,f in((4.96,'s'),(5.34,'n'))]
    put_(V,T,X(-33),YQ,oz+18,0)
    b=(X(-3.2),oz+13.);dock((X(-1.6),oz+30.5),(-sx,0),(X(13.5),oz+44.5 if ship else oz-49.),YQ) if 0 else None
    dock((X(-1.8),oz-31.),(-sx,0),(X(14.),oz-46.),YQ);cxz=(X(-19),oz-22) if 0 else None
    bench((X(-43.4),oz+9.),(0,1),(X(-34.),oz-22.) if 0 else (X(-36),oz-1.5+0),(16.5,6,18.5),YQ+.02,YQ) if 0 else None
    for a,z in((-40,oz-30),(-40,oz+30),(-4,oz+30)): mast(V,X(a),z,YQ,14.)
    MK.append([en,X(-14),YQ+.02,oz+10.,X(-14),oz+10.])
    if ship: T=L();ship2.ferry(T,r,ship,17.,(30,80,150));put_(V,T,X(10.6),0,oz+34+ship/2-4,0)
ferryport('金谷港 フェリーのりば','Kanaya Ferry Terminal',23398.,2618.,-1,3.42,96.)
ferryport('久里浜港 フェリーのりば','Kurihama Ferry Terminal',KU[0],KU[1],1,3.42,None) if (KU:=(22842.,2684.)) else None
# ---- 木更津：道ぞいのアウトレット
import kit;Y=3.55;x0,x1,z0,z1=24392.,24540.,3466.,3532.;V.box(x0,x1,1.2,Y,z0,z1,AS,True)
for i,x in enumerate(np.arange(x0+14,x1-10,17.)):
    T=L();c=[(226,206,170),(206,150,120),(236,228,206),(170,190,200)][i%4];h=5.6+(i%3)*1.1;T.box(-7.6,7.6,0,h,0,14,c);T.box(-8,8,h,h+.5,-.4,14.4,sh(c,.8),True,'tbnsew');T.pane('s',-6.4,6.4,.2,3.1,-.05,(90,120,136));T.box(-7,7,3.3,3.6,-2.2,0,[(180,60,56),(50,110,160),(70,130,90)][i%3],False,'tbnsew');win(T,r,'n',-6,6,1.2,2.6,14,4,w=.6);put_(V,T,x,Y,z0+16,math.pi)
T=L();T.box(-.5,.5,0,13,-.5,.5,(236,236,230));T.box(-7,7,9,12.6,-.3,.3,(180,60,56));[T.text('木更津アウトレット',0,10.8,q,1.5,WH_,f,mx=13) for q,f in((-.34,'s'),(.34,'n'))];put_(V,T,x0+8,Y,z1-4,0)
for i in range(40):
    x=x0+22+i*2.75
    if x>x1-26: break
    fl(x-.06,x+.06,3506,3516,Y+.03)
    for s in(-1,1):
        if r.random()<.45: car(V,r,x+1.375,3511+s*2.5,'z',y=Y)
x,z=x1-11,3512.;[fl(*q,Y+.03,YL) for q in((x-8.4,x+8.4,z-9.4,z-9.2),(x-8.4,x+8.4,z+9.2,z+9.4),(x-8.4,x-8.2,z-9.4,z+9.4),(x+8.2,x+8.4,z-9.4,z+9.4))];bench((x-10.,z),(-1,0),(x,z),(16.5,6,18.5),Y+.02,Y);MK.append(['Kisarazu Outlet',x-13.,Y+.02,z,x-13.,z])
for a in(x0+12,x0+62,x0+112): mast(V,a,z1-6,Y,12.)
json.dump(MK,open('/home/claude/land2/marks_aq.json','w'));emit(V,'/home/claude/out_aq','sw_land','sxo','aq',EX);print('作業台',nb)
