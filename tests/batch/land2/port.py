# 小さな漁港：市場・防波堤・赤灯台・船の作業台 → out_gyo（場所は gyofind.py が海岸線からさがす）
import sys,os,json,math;sys.path[:0]=['/home/claude/port','/home/claude/land2','/home/claude/town','/home/claude/models','/home/claude/yk'];sys.argv=['x']
import numpy as np;from ptkit import *;import land;from kit import *;from dem import center;from pt_emit import emit
H=np.load('/home/claude/fix/H2.npy');QY=1.9
def port(l,r,name,h):
    """x 横、z＝沖へ。z=0 が海岸線。h(x,z)＝もとの地面の高さ"""
    l.box(-46,46,-9,QY,-10,16,(172,170,162));l.box(-46.2,46.2,QY-.35,QY+.02,15.9,16.2,(228,186,64),True,'tnsew')
    # 陸へのすりつけ
    X=np.linspace(-46,46,17);Zs=[-10,-14,-19,-25,-32];hm=lambda a,b:max(h(a+u,b+v) for u in(-4,0,4) for v in(-4,0,4))
    Yg=[[QY if k==0 else max(QY*(1-k/4)+max(.6,h(a,-32))*k/4+.05,hm(a,z)+.08) if k<4 else max(.5,h(a,z))-.1 for a in X] for k,z in enumerate(Zs)]
    for k in range(4):
        for i in range(16): P=lambda kk,ii:(X[ii],Yg[kk][ii],Zs[kk]);l.quad(P(k,i),P(k,i+1),P(k+1,i+1),P(k+1,i),sh((158,156,150),1+.02*((i+k)%2)),(0,1,0),True)
    for s,ii in((-1,0),(1,16)):
        for k in range(4): l.quad((X[ii],Yg[k][ii],Zs[k]),(X[ii],Yg[k+1][ii],Zs[k+1]),(X[ii],-4,Zs[k+1]),(X[ii],-4,Zs[k]),(150,148,142),(s,0,0),True)
    # 防波堤：右から沖へ、折れて港をかこむ（左が口）
    for x0,x1,z0,z1 in((40,46,16,92),(-14,46,86,92)): l.box(x0,x1,-9,QY+1.1,z0,z1,(178,176,168));l.box(x1-1.2 if x1-x0<10 else x0,x1,QY+1.1,QY+2.4,(z0 if x1-x0<10 else z1-1.2),z1,(186,184,176))
    for i in range(24): tetra(l,49.6+r.uniform(-.5,.5),r.uniform(-.2,1.6),18+i*3.2,2.1,r)
    for i in range(20): tetra(l,-12+i*3.2,r.uniform(-.2,1.6),95.4+r.uniform(-.5,.5),2.1,r)
    tou(l,-11,89,QY+1.1,9.,(206,50,44));l.box(-46,-42,-9,QY+.6,16,52,(178,176,168));tou(l,-44,49.6,QY+.6,7.,(240,240,236))
    # 市場・漁協・氷の塔
    T=L();land.fishmarket(T,r,name);put_(l,T,14,QY-.02,14.6,math.pi,.78);T=L();T.box(-6,6,0,6.2,0,7,(226,224,214));win(T,r,'s',-5.4,5.4,1.,2.4,0,5);win(T,r,'s',-5.4,5.4,4.,5.4,0,5);T.box(-6.2,6.2,6.2,6.5,-.3,7.3,(90,130,160),False,'tbnsew');T.text('漁協',0,3.2,-.06,.9,(30,70,130),'s');put_(l,T,-12,QY,7.2,math.pi)
    l.box(-2.4,1.6,QY,QY+9,-7.6,-3.6,(210,216,220));l.text('氷',-.4,QY+7.4,-3.54,1.8,(40,100,170),'n');l.beam((-.4,QY+6,-3.6),(-.4,QY+3.2,8),.5,(180,186,190))
    # つないだ船・干した網・漁具
    for i,x in enumerate((4,11.5,19,26.5,34)): fishboat(l,x,20.4 if i%2 else 21.2,0,math.pi+.02*i,[(50,100,170),(196,60,52),(50,130,110)][i%3])
    for z in(34,46,58): fishboat(l,37.6,z,0,0,(50,100,170) if z!=46 else (196,60,52))
    for i in range(3): x=36+i*3.;[l.beam((x,QY,z),(x,QY+2.2,z),.1,(130,110,90)) for z in(-6,-1)];l.quad((x,QY+2.1,-6),(x,QY+2.1,-1),(x+.5,QY+.4,-1),(x+.5,QY+.4,-6),(60,120,140),(1,.3,0));l.quad((x,QY+2.1,-6),(x,QY+2.1,-1),(x-.5,QY+.4,-1),(x-.5,QY+.4,-6),(60,120,140),(-1,.3,0))
    for i in range(16): l.cyl(-40+(i%8)*.95,-7+(i//8)*1.,.42,QY,QY+.8,[(240,150,50),(220,70,60),(70,130,190)][i%3],8,i%8 in(0,7))
    pallets(l,-30,-5.5,QY);forklift(l,-24,-6,QY,.6);[truck(l,-20+i*3.6,-25+17,QY,0) if 0 else None for i in range(2)];car(l,r,30,-7,y=QY,kei=True);car(l,r,27.4,-7,y=QY,kei=True)
    for x in(-38,-8,22,44): lamp(l,x,13.6 if x<40 else 10,QY,6.5,False)
    for x in np.arange(-44,46,7.5): l.cyl(x,15.2,.2,QY,QY+.4,(48,52,58),8,True);l.cyl(x,15.2,.32,QY+.4,QY+.54,(48,52,58),8);l.beam((x+3,QY-.2,16.35),(x+3,-.6,16.35),.42,(30,30,32))
    l.quad((-41,QY,16),(-37,QY,16),(-37,-2.6,27),(-41,-2.6,27),(150,150,144),(0,1,.3),True)   # 船揚げ場の斜路
G=json.load(open('/home/claude/land2/gyo.json'));V=L();EX={};MK=[]
for i,(n,en,(x,z,g)) in enumerate(G):
    l=L();r=np.random.default_rng(700+i);g=np.array(g);g/=np.hypot(*g);ez=g;ex=np.array([ez[1],-ez[0]]);p=np.array([x,z]);w=lambda a,b:p+ex*a+ez*b
    def h(a,b): q=w(a,b);v=H[int(q[1]/10),int(q[0]/10)];return float(v) if np.isfinite(v) else 1.
    for t in range(0,30,3):
        p=np.array([x,z])+ez*t
        if max(h(a,b) for a in range(-46,47,6) for b in range(-10,17,4))<QY-.15: break
    print(n,'沖へ',t,end=' ');port(l,r,n+'漁港',h);put_(V,l,p[0],0,p[1],math.atan2(-ez[0],ez[1]));nm=en+' Fishing Port'
    b=w(-24,13.2);e=w(-24,50);k=(2+int(e[0]//1000),3+int(e[1]//1000));o=center(*k);I=EX.setdefault(f'arid_island_{k[0]}_{k[1]}',{});R=lambda X_:f'00="{X_[0]:.6f}" 02="{X_[1]:.6f}" 20="{-X_[1]:.6f}" 22="{X_[0]:.6f}"'
    Xb=-ex;t=f'<transform {R(Xb)} 30="{b[0]-o[0]:.3f}" 31="{QY+.943:.3f}" 32="{b[1]-o[1]:.3f}"/>'   # 正面は陸の側
    I.setdefault('meshes',[]).append(f'\t\t<mesh id="sxg_b{i}" file_name="meshes/workbench.mesh">\n\t\t\t{t}\n\t\t</mesh>');I.setdefault('physics_meshes',[]).append(f'\t\t<physics_mesh id="sxg_b{i}_ph" file_name="meshes/workbench_phys.phys">\n\t\t\t{t}\n\t\t</physics_mesh>')
    I.setdefault('edit_areas',[]).append(f'\t\t<edit_area id="sxg_b{i}_edit" grid_size="2">\n\t\t\t<transform {R(ex)} 30="{e[0]-o[0]:.3f}" 31="{-3+10.25:.3f}" 32="{e[1]-o[1]:.3f}"/>\n\t\t\t<size x="22.5" y="20.5" z="57.25"/>\n\t\t</edit_area>')
    I.setdefault('interactables',[]).append(f'\t\t<interactable id="sxg_b{i}_it" target_object_id="sxg_b{i}_edit" label="Workbench" interact_type="2">\n\t\t\t<transform 30="{b[0]-o[0]:.3f}" 31="{QY+.95:.3f}" 32="{b[1]-o[1]:.3f}"/>\n\t\t\t<size x="2" y="1.9" z="2"/>\n\t\t</interactable>')
    s=w(-24,9);c=w(0,8);MK.append([nm,float(s[0]),QY+.03,float(s[1]),float(c[0]),float(c[1])]);print(n,k,len(l.V.P),len(l.P.P))
json.dump(MK,open('/home/claude/land2/marks_gyo.json','w'));emit(V,'/home/claude/out_gyo','sw_land2','sxg','gyo',EX)
