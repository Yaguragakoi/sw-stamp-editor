# 新幹線の車両基地：線路ごとに編成を並べて出せる作業台（1 番線 8 両、2・3 番線 6 両、4・5 番線 5 両）と、番号の看板。東京の検車区にも番号を付ける → out_yard
import sys,os,json,re;sys.path[:0]=['/home/claude/shin','/home/claude/yk','/home/claude/models','/home/claude/town'];sys.argv=['x']
import numpy as np,geo,depot as D,glyphs as GL;from sgen import at;from dem import center
Y=D.YD;FL=Y-.35;NC=[8,6,6,5,5];Q1=798.;P=28.;od='/home/claude/out_yard';os.system('rm -rf '+od);os.makedirs(od+'/meshes/sw_shin');INS={}
CON=(172,172,166);TOP=(186,184,176);BLUE=(24,72,150);WH=(238,238,234);STL=(120,126,132);YEL=(232,200,60);GRN=(28,110,70)
TX_=True
class F:   # 局所座標 (a,h,b)：a＝線路に沿う、b＝横
    def __init__(s,o,ta,tb,k): s.o=np.array(o,float);s.ta=np.array(ta);s.tb=np.array(tb);s.k=k;s.V=geo.Soup();s.H=geo.Soup();c=center(*k);s.c=np.array([c[0],0,c[1]])
    def w(s,a,h,b): p=s.o+s.ta*a+s.tb*b;return np.array([p[0],h,p[1]])-s.c
    def put(s,L,hit):
        for t,c in zip(L.P,L.C):
            q=np.array([s.w(*v) for v in t])
            if np.linalg.det(np.array([s.ta,s.tb]))<0: q=q[[0,2,1]]
            for S in((s.V,s.H) if hit else (s.V,)): S.P.append(q);S.C.append(c)
    def box(s,a0,a1,b0,b1,h0,h1,c,hit=True,top=None,faces='tnsew'): L=geo.Soup();geo.box(L,a0,a1,h0,h1,b0,b1,c,faces,top);s.put(L,hit)
    def text(s,t,a,h,b,H,c,sg,mx):
        """a の向き（sg=±1）を向いた字。中心 (a,h,b)"""
        g=np.asarray(GL.text(t))*H;w=np.ptp(g[:,:,0]);g=g*min(1,mx/w);n=np.array([s.ta[0]*sg,0,s.ta[1]*sg]);r=np.array([-n[2],0,n[0]]) if TX_ else np.array([n[2],0,-n[0]]);p=s.w(a,h,b)
        for q in g: s.V.tri(*[p+r*x+np.array([0,y,0]) for x,y in q],c,n)
def emit(f,ex):
    t=f'arid_island_{f.k[0]}_{f.k[1]}';fs=geo.write_meshes(f.V,f'{od}/meshes/sw_shin/{t}_y1');I=dict(meshes=[f'\t\t<mesh id="sxy_{i}" file_name="meshes/sw_shin/{os.path.basename(q)}">\n\t\t\t<transform/>\n\t\t</mesh>' for i,q in enumerate(fs)],physics_meshes=[])
    if f.H.P: geo.write_phys(f.H,f'{od}/meshes/sw_shin/{t}_y1.phys');I['physics_meshes'].append(f'\t\t<physics_mesh id="sxy_ph" file_name="meshes/sw_shin/{t}_y1.phys">\n\t\t\t<transform/>\n\t\t</physics_mesh>')
    for k,v in ex.items(): I[k]=I.get(k,[])+v
    INS[t]=I
# ---- 新幹線
k=(25,7);o=at(Q1,0)[:2];o1=at(Q1+10,0)[:2];ta=np.array([o1[0]-o[0],o1[1]-o[1]])/10;ov=at(Q1,10)[:2];tb=np.array([ov[0]-o[0],ov[1]-o[1]])/10
f=F(np.array(o)-ta*Q1,ta,tb,k);q0,q1=815.6,827.2;vl,vr=-61.2,-28.6
f.box(q0,q1,vl,vr,FL-2.2,FL,CON,top=TOP);f.box(q0,q0+.25,vl,vr,FL,FL+.02,YEL,False,faces='t')
for a,b,c,d in((q0,q1,vl,vl+.12),(q0,q1,vr-.12,vr)):   # 両わきの柵（後ろは開けて道路から歩いて入れる）
    for h in(.55,1.05): f.box(a,b,c,d,FL+h-.04,FL+h+.04,STL,False)
    for x in np.arange(a+.1,b,2.3): f.box(x-.05,x+.05,c,d,FL,FL+1.09,STL,False)
    f.box(a,b,c,d,FL,FL+1.1,STL,True)
f.V.P=f.V.P;S0=len(f.V.P)
# 後ろのスロープ：地面まで
for h in(0,): L=geo.Soup();L.quad((q1,FL,vl),(q1,FL,vr),(q1+2.6,FL-.75,vr),(q1+2.6,FL-.75,vl),CON,(0,1,0));f.put(L,True)
f.box(q0+.35,q0+.6,vl+.3,vr-.3,FL+4.35,FL+5.5,BLUE,False);f.box(q0+.36,q0+.59,vl+.3,vr-.3,FL+4.35,FL+5.5,BLUE,True,faces='e')
for v in(vl+.5,-50.,-39.,vr-.5): f.box(q0+.36,q0+.6,v-.12,v+.12,FL,FL+4.4,STL)
f.text('新幹線 車両基地',q0+.62,FL+4.93,(vl+vr)/2,.85,WH,1,20)
X=dict(edit_areas=[],interactables=[],physics_meshes=[]);M=[];u=ta;n=0
for i,nc in enumerate(NC):
    v=D.V0-D.SP*i;ac=3 if i==0 else 2;vc=v+(1.6 if i==0 else 0)
    f.box(q0+.4,q0+.56,vc-1.5,vc+1.5,FL+3.1,FL+3.9,WH,False);f.text(f'{i+1}番線 {nc}両',q0+.57,FL+3.5,vc,.5,BLUE,1,2.8)
    for j in range(nc):
        r,s_=divmod(j,ac);bq=818.3+r*2.9;bv=vc+(s_-(ac-1)/2)*2.65;n+=1;id_=100+2*n
        qa=Q1-P*j;p=np.array(at(qa,v)[:2]);cc=center(*k);a=p-[cc[0],cc[1]];kt=(2+int(p[0]//1000),3+int(p[1]//1000));assert kt==k,(kt,qa,v)
        X['edit_areas'].append(f'\t\t<edit_area id="sxy_{id_}_edit" grid_size="7">\n\t\t\t<transform 00="{u[1]:.6f}" 02="{-u[0]:.6f}" 20="{u[0]:.6f}" 22="{u[1]:.6f}" 30="{a[0]:.4f}" 31="{Y+3:.3f}" 32="{a[1]:.4f}"/>\n\t\t\t<size x="5" y="6" z="25"/>\n\t\t</edit_area>')
        b=f.w(bq,FL+.943,bv);x0=np.array([u[1],-u[0]]);X_=(-u if x0@tb>0 else u);Z_=np.array([-X_[1],X_[0]]);m=f'00="{X_[0]:.6f}" 02="{X_[1]:.6f}" 20="{Z_[0]:.6f}" 22="{Z_[1]:.6f}" 30="{b[0]:.4f}" 31="{b[1]:.4f}" 32="{b[2]:.4f}"'
        M.append(f'\t\t<mesh id="sxy_{id_-1}_bench" file_name="meshes/workbench.mesh">\n\t\t\t<transform {m}/>\n\t\t</mesh>');X['physics_meshes'].append(f'\t\t<physics_mesh id="sxy_{id_-1}_benchphys" file_name="meshes/workbench_phys.phys">\n\t\t\t<transform {m}/>\n\t\t</physics_mesh>')
        X['interactables'].append(f'\t\t<interactable id="sxy_{id_-1}_interact" target_object_id="sxy_{id_}_edit" label="Workbench" interact_type="2">\n\t\t\t<transform 30="{b[0]:.4f}" 31="{b[1]:.4f}" 32="{b[2]:.4f}"/>\n\t\t\t<size x="1.9" y="1.9" z="1.9"/>\n\t\t</interactable>')
        # 番号札（作業台の後ろの細い柱）
        f.box(bq-1.02,bq-.95,bv-.04,bv+.04,FL,FL+2.2,STL,False);f.box(bq-1.0,bq-.94,bv-.62,bv+.62,FL+2.05,FL+2.5,BLUE,False);f.text(f'{i+1}-{j+1}',bq-.93,FL+2.275,bv,.34,WH,1,1.1)
        # 線路わきの号車札
        if i==0: c=v+2.35;f.box(qa-.05,qa+.05,c-.02,c+.02,Y-.4,Y+.9,STL,False);f.box(qa-.45,qa+.45,c-.03,c+.03,Y+.55,Y+.95,WH,False)
X['meshes']=M;emit(f,X)
# ---- 東京の検車区：番号札だけ（作業台の手前 6 台＝南の線、奥 6 台＝北の線）
k=(26,8);s=open('/home/claude/out4_r1/data/tiles/arid_island_26_8.xml').read();cc=center(*k);g=lambda i,kind:{q:float(w) for q,w in re.findall(r'(\d\d)="([^"]*)"',re.search(rf'id="swe{i}_{kind}"[^>]*>\s*<transform ([^>]*)/>',s)[1])}
d=np.array([.74310533,.66917446]);u=d-.0149*np.array([-d[1],d[0]]);u/=np.hypot(*u);A=[(i,g(i,'bench'),g(i+1,'edit')) for i in range(1,24,2)];f=F([0,0],u,[-u[1],u[0]],k)
for i,b,e in A:
    row=0 if i<13 else 1;num=(i-1)//2%6+1;p=np.array([b['30']+cc[0],b['32']+cc[1]]);z=np.array([b.get('20',0),b.get('22',1)]);h=b['31']-.943;q=p-z*1.02   # z＝正面
    f2=F(q,z,[z[1],-z[0]],k);f2.box(-.04,.03,-.04,.04,h,h+2.2,STL,False);f2.box(-.03,.03,-.62,.62,h+2.05,h+2.5,GRN,False);f2.text(f'{row+1}-{num}',.04,h+2.275,0,.34,WH,1,1.1);f.V.P+=f2.V.P;f.V.C+=f2.V.C
emit(f,{});json.dump(INS,open(od+'/insert_yard.json','w'),ensure_ascii=False)
print('新幹線の作業台',n,'三角形',{k:len(v['meshes']) for k,v in INS.items()})
