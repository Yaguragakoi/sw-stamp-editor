# 横浜の港：岸壁・山下ふ頭の倉庫・ベイブリッジ・大黒ふ頭（PA・完成車の置き場・自動車船）・照明 → out_by
import sys,os,json,math,pickle;os.environ['OUT4']='/home/claude/out4_r1/';sys.path[:0]=['/home/claude/port','/home/claude/land2','/home/claude/town','/home/claude/models','/home/claude/yk','/home/claude/fix','/home/claude/road'];sys.argv=['x'];NET=os.environ.get('NET','/home/claude/road/net.pkl')
import numpy as np,io,contextlib
cwd=os.getcwd();os.chdir('/home/claude/road')
with contextlib.redirect_stdout(io.StringIO()): import fin
RO={r.name:r for r in pickle.load(open(NET,'rb'))[2]};os.chdir(cwd)
from ptkit import *;from kit import *;import ptkit,ak,ship2;from dem import center;from pt_emit import emit;from baygeo import *;from shapely.geometry import LineString as LS
r=np.random.default_rng(31);ptkit.r=r;ak.r=r;V=L();CO=(172,170,162);CO2=(150,148,142);YL=(230,196,60);WH_=(238,238,234);ST=(120,126,132);BK=(30,30,32);AS=(84,86,92);NV=(26,58,110);EX={};MK=[];nb=0
def ob(c,t,n,hl,hw,y0,y1,col,hit=True,top=None):   # 向きつきの箱（t＝長さの向き）
    P=[(c[0]+t[0]*a*hl+n[0]*b*hw,c[1]+t[1]*a*hl+n[1]*b*hw) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]
    for S_ in((V.V,V.P) if hit else (V.V,)):
        S_.quad(*[(x,y1,z) for x,z in P],top or col,(0,1,0))
        for i in range(4): (x0,z0),(x1,z1)=P[i],P[(i+1)%4];m=((x0+x1)/2-c[0],0,(z0+z1)/2-c[1]);S_.quad((x0,y0,z0),(x1,y0,z1),(x1,y1,z1),(x0,y1,z0),col,m)
# ---- 岸壁
from scipy.spatial import cKDTree;KRO=cKDTree(np.concatenate([o.at(np.arange(0,o.L,1.)) for o in RO.values()]))
DB=unary_union(DECK).buffer(2.5);INL=unary_union([box(22680,3560,23340,4060),box(23530,3980,24000,4345)]+[ISL[1].buffer(5),box(23340,2584,23410,2652)]);nw=0
for g in getattr(QUAY,'geoms',[QUAY]):
    q=list(g.coords)
    for a,b in zip(q[:-1],q[1:]):
        a,b=np.array(a),np.array(b);Lq=np.hypot(*(b-a))
        if Lq<.6: continue
        t=(b-a)/Lq;n=np.array([-t[1],t[0]]);m=(a+b)/2
        if SEA.contains(Point(m+n*1.5)): n=-n   # n＝陸の側
        N=max(1,int(round(Lq/(40 if INL.contains(Point(m)) else 10))))
        for i in range(N):
            p,s=a+(b-a)*i/N,a+(b-a)*(i+1)/N;c=(p+s)/2;h=Lq/N/2;hid=DB.contains(Point(c));ind=INL.contains(Point(c));nw+=1
            if hid: ob(c+n*.75,t,n,h+.4,.7,-9.5,3.44,CO2);continue
            ob(c+n*.7,t,n,h+.05,.75,-9.5,3.12,CO2);ob(c+n*.75,t,n,h+.05,.85,3.12,3.44,CO,True,(186,184,176))
            if ind:
                ob(c+n*.12,t,n,h,.13,3.44,3.47,YL,False)
                for u in np.arange(-h+4,h-1,8.): ob(c+t*u-n*.22,t,n,.35,.22,.2,2.7,BK,False)
                for u in np.arange(-h+8,h-1,16.): d=c+t*u+n*.95;V.cyl(d[0],d[1],.2,3.44,3.84,(48,52,58),8,True);V.cyl(d[0],d[1],.32,3.84,3.98,(48,52,58),8)
            elif KRO.query(np.array([p,c,s])+n*1.2)[0].min()>6.4: ob(c+n*1.2,t,n,h+.05,.18,3.44,4.3,CO)   # 房総側などは低い波返し
        if INL.contains(Point(m)) and Lq>70 and not DB.contains(Point(m)):
            for u in np.arange(30,Lq-15,75.): d=a+t*u+n*6;lamp(V,d[0],d[1],3.32,8.,False)
# ---- 山下ふ頭：倉庫と荷
for i,(x,W) in enumerate(((22926,44),(22988,56))): T=L();ptkit.soko(T,r,W,13,f'山下ふ頭{i+1}号',(206,200,186) if i else (196,206,212));put_(V,T,x,3.42,3773.5,0)
for x in(22914,22960,23012): pallets(V,x,3766.,3.32)
for x in(22940,23004): forklift(V,x,3763,3.32,r.uniform(0,6))
for x in(22999,23015): cstack(V,x,3727,3.32,4)
for x in(22900,22912): truck(V,x,3724,3.32,0,(60,110,180),(200,90,60),True)
# ---- 湾岸線の照明とベイブリッジ
p=RO['首都高速湾岸線'];qa,qb=p.tw;H=lambda q:float(p.h(q));P3=lambda q,v,z=0.:(p.at(q,v)[0],H(q)+z,p.at(q,v)[1])
def fr(q): t=np.array([np.interp(q,p.d,p.t[:,0]),np.interp(q,p.d,p.t[:,1])]);t/=np.hypot(*t);return t,np.array([-t[1],t[0]])
for i,q in enumerate(np.arange(60,p.L-60,44.)):
    if min(abs(q-qa),abs(q-qb))<7 or abs(q-849)<14: continue
    s=1 if i%2 else -1;V.beam(P3(q,s*4.75,.2),P3(q,s*4.75,7.6),.16,ST);V.beam(P3(q,s*4.75,7.5),P3(q,s*2.9,7.8),.12,ST);b=P3(q,s*3.1,7.7);V.box(b[0]-.4,b[0]+.4,b[1],b[1]+.14,b[2]-.25,b[2]+.25,(250,240,205),False,'tbnsew');V.light(b[0],b[1]-.5,b[2],14,(10,8,4.6))
BW=(236,238,238)
for q in(qa,qb):
    t,n=fr(q);c=p.at(q);y=H(q);ob(c,t,n,5.5,11.,-12,2.6,CO,True,(186,184,176));ob(c,t,n,6.3,11.8,-.6,.9,BK,False)
    for s in(1,-1):
        A=[p.at(q)+n*s*8.6,p.at(q)+n*s*6.6,p.at(q)+n*s*6.6,p.at(q)+n*s*3.4];Y=[2.6,y-1.,y+22.,y+44.]
        for a,b,y0,y1 in zip(A[:-1],A[1:],Y[:-1],Y[1:]):
            V.beam((a[0],y0-.3,a[1]),(b[0],y1+.3,b[1]),2.1,BW,True)
        V.light(A[3][0],y+46,A[3][1],16,(16,2,1))
    for z,w in((-3.4,6.9),(21.5,6.6),(43.4,3.4)): a,b=c+n*w,c-n*w;V.beam((a[0],y+z,a[1]),(b[0],y+z,b[1]),1.7,BW,True,1.9)
for q,sg in((qa,-1),(qb,1)):
    n0=fr(q)[1]
    for s in(1,-1):
        for k in range(1,9):
            z=22+k*2.4;v=6.6-(z-22)/22*3.2;c=p.at(q)+n0*s*v;top=(c[0],H(q)+z,c[1])
            V.beam(top,P3(q-sg*k*13.,s*4.95,.6),.17,(214,218,220))
            if k<=5: V.beam(top,P3(q+sg*k*6.,s*4.95,.6),.17,(214,218,220))
u=np.linspace(qa-34,qb+34,int((qb-qa+68)/7)+1)
for k,(a,b) in enumerate(zip(u[:-1],u[1:])):
    for s in(1,-1):
        V.beam(P3(a,s*4.2,-4.2),P3(b,s*4.2,-4.2),.42,BW,True);V.beam(P3(a,s*4.2,-1.3),P3(b,s*4.2,-1.3),.36,BW);V.beam(P3(a,s*4.2,-4.2 if k%2 else -1.3),P3(b,s*4.2,-1.3 if k%2 else -4.2),.3,BW)
    V.beam(P3(a,4.2,-4.2),P3(a,-4.2,-4.2),.28,BW)
for q in(qa-52,qb+44):   # 側径間の端の橋脚
    t,n=fr(q);c=p.at(q);G0=-9. if SEA.contains(Point(c)) else 2.5
    ob(c,t,n,1.2,4.3,H(q)-5.4,H(q)-1.3,CO);[ob(c+n*s*2.9,t,n,1.1,1.,G0,H(q)-5.4,CO) for s in(1,-1)]
# ---- 大黒ふ頭
def bench(at,ta,edit,size,y,yb):
    global nb
    nb+=1;k=(2+int(at[0]//1000),3+int(at[1]//1000));assert k==(2+int(edit[0]//1000),3+int(edit[1]//1000));c=np.array(center(*k));I=EX.setdefault(f'arid_island_{k[0]}_{k[1]}',{});X_=-np.array(ta,float);Z_=np.array([-X_[1],X_[0]]);q=np.array(at)-c;e=np.array(edit)-c
    T0=lambda X_,Z_,p_,h:f'<transform 00="{X_[0]:.6f}" 02="{X_[1]:.6f}" 20="{Z_[0]:.6f}" 22="{Z_[1]:.6f}" 30="{p_[0]:.4f}" 31="{h:.4f}" 32="{p_[1]:.4f}"/>';t=T0(X_,Z_,q,yb+.943)
    I.setdefault('meshes',[]).append(f'\t\t<mesh id="sxb_{nb}_bench" file_name="meshes/workbench.mesh">\n\t\t\t{t}\n\t\t</mesh>');I.setdefault('physics_meshes',[]).append(f'\t\t<physics_mesh id="sxb_{nb}_benchphys" file_name="meshes/workbench_phys.phys">\n\t\t\t{t}\n\t\t</physics_mesh>')
    I.setdefault('edit_areas',[]).append(f'\t\t<edit_area id="sxb_{nb}_edit" grid_size="3">\n\t\t\t{T0((1.,0.),(0.,1.),e,y+size[1]/2)}\n\t\t\t<size x="{size[0]}" y="{size[1]}" z="{size[2]}"/>\n\t\t</edit_area>')
    I.setdefault('interactables',[]).append(f'\t\t<interactable id="sxb_{nb}_interact" target_object_id="sxb_{nb}_edit" label="Workbench" interact_type="2">\n\t\t\t<transform 30="{q[0]:.4f}" 31="{yb+.943:.4f}" 32="{q[1]:.4f}"/>\n\t\t\t<size x="1.9" y="1.9" z="1.9"/>\n\t\t</interactable>')
Y=3.6;V.box(23283,23333,2.4,Y,3574,3694,AS,True,'tnsew');V.box(23287,23329,Y,Y+.14,3667,3690,(186,182,172),True,'tnsew')
fl=lambda x0,x1,z0,z1,c=WH_,y=Y+.02:V.flat(x0,x1,z0,z1,y,c)
T=L();T.box(-15,15,-.2,4.4,0,11,(232,230,222));T.box(-15.4,15.4,4.4,5.0,-3.2,11.4,(70,110,150),True,'tbnsew');win(T,r,'n',-13,13,1.1,3.2,11,8,w=.6);T.pane('s',-9,9,.1,3.4,-.05,(90,120,140));[T.box(x-.12,x+.12,0,4.4,-3.0,-2.76,ST) for x in(-14,-7,0,7,14)];T.box(-6,6,5.0,8.2,3,9,(226,224,216));T.text('大黒PA',0,6.7,2.94,1.7,NV,'s');T.text('大黒PA',0,6.7,9.06,1.7,NV,'n')
for i in range(6): T.box(9.6+i*.95,10.4+i*.95,0,1.9,-1.1,-.3,[(200,50,46),(40,90,170),(236,236,236)][i%3])
put_(V,T,23308,Y+.14,3676,0)
for x in(23290,23326): tree(V,r,x,3669.5,Y+.14,5.)
for row,z in enumerate((3626,3645,)):   # 駐車ます（背中合わせ）
    for i in range(14): x=23290+i*2.75;fl(x-.06,x+.06,z-5,z+5)
    fl(23290,23325.8,z-.06,z+.06)
    for i in range(13):
        for s in(-1,1):
            if r.random()<.5: car(V,r,23291.4+i*2.75,z+s*2.5,'z',y=Y)
for x,z,d in((23301,3657,1),(23315,3657,1),(23301,3613,-1),(23315,3613,-1)): fl(x-2,x+1,z-.12,z+.12);V.V.tri((x+d*2.2,Y+.02,z),(x+d*.8,Y+.02,z-.6),(x+d*.8,Y+.02,z+.6),WH_,(0,1,0))
for i,x in enumerate((23297.5,23319.)):   # 車の作業台
    z=3587.5;[fl(*q,YL) for q in((x-8.4,x+8.4,z-9.4,z-9.2),(x-8.4,x+8.4,z+9.2,z+9.4),(x-8.4,x-8.2,z-9.4,z+9.4),(x+8.2,x+8.4,z-9.4,z+9.4))];bench((x,3600.5),(0,1),(x,z),(16.5,6,18.5),Y+.02,Y)
MK.append(['Daikoku Parking Area',23308.3,Y+.02,3603.5,23308.3,3603.5])
for x,z in((23286.5,3650),(23330,3620),(23308,3664)): mast(V,x,z,Y,15.)
# 完成車の置き場と自動車船、倉庫
V.box(23238,23335,2.4,3.5,3718.5,3739,(120,122,122),True,'tnsew')
for j,z in enumerate((3722.5,3728.6,3734.7)):
    for i in range(33):
        if r.random()<.86: car(V,r,23241.5+i*2.8,z,'z',y=3.5)
for i,x in enumerate((23256,23302)): T=L();ptkit.soko(T,r,38,13,f'大黒{"AB"[i]}上屋',(210,214,214));put_(V,T,x,3.42,3510.5,math.pi)
for x in(23246,23290,23320): pallets(V,x,3518,3.32)
T=L();ship2.pcc(T,r,118.,17.,(40,110,120)) if hasattr(ship2,'pcc') else None;print('船',len(T.V.P));put_(V,T,23386.5,0,3622,0)
json.dump(MK,open('/home/claude/land2/marks_by.json','w'));emit(V,'/home/claude/out_by','sw_land','sxb','by',EX);print('岸壁',nw,'作業台',nb)
