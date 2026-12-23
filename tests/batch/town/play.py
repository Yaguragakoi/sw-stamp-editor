# 遊ぶための設備：道の駅に車の作業台、湖・港にマリーナ（船の作業台）、淡路の折り返しに車の作業台
import sys,os,json,pickle
ODP=sys.argv[1]
s_=open('/home/claude/town/town.py').read();sys.argv=['town.py','/tmp/_no'];exec(s_[:s_.index("STP=[]")]);OD=ODP
import land
from dem import center
use(np.load('/home/claude/town/pts.npy'))
W=[]   # (世界の作業台 x,y,z,向き, 作業エリア x,y,z,向き, 種類)
def bench(c,ez,y,bl,al,typ,ay=None):
    """局所座標 bl=(x,z)・al=(x,z) から"""
    ez=np.asarray(ez,float);ex=np.array([ez[1],-ez[0]]);b=np.asarray(c)+ex*bl[0]+ez*bl[1];a=np.asarray(c)+ex*al[0]+ez*al[1];W.append((b,y,a,y if ay is None else ay,ez,typ))
# 道の駅
for n,c,ez,y in pickle.load(open('/home/claude/town/mich2.pkl','rb')): bench(c,ez,y+.08,(-.9,18.2),(-10.5,9.9),'car')
for c,ez,y in pickle.load(open('/home/claude/town/rc.pkl','rb')): bench(c,ez,y+.08,(5.2,19.2),(-4.3,10.1),'car')
for n,c,ez in pickle.load(open('/home/claude/town/marina.pkl','rb')): l=L();land.marina(l,rng,n);put(l,c,ez,0.);bench(c,ez,1.72,(-3,-1.5),(0,33),'boat',-3.)
# 高速の SA・PA と一般道の駐車場（road/pa.py）
for q in pickle.load(open('/home/claude/road/park.pkl','rb')): W.append((q['b'],q['by'],q['a'],q['ay'],np.asarray(q['ez'],float),'car'))
E1=E_.at(E_.L)
EDGE={}
INS={};os.system('rm -rf '+OD);os.makedirs(OD+'/meshes/sw_town')
for (X,Y),(V,P,LT) in V_.items():
    o=np.array(center(X,Y));t=f'arid_island_{X}_{Y}'
    for S_ in(V,P): S_.P=[p-[o[0],0,o[1]] for p in S_.P]
    fs=geo.write_meshes(V,f'{OD}/meshes/sw_town/{t}_y1');geo.write_phys(P,f'{OD}/meshes/sw_town/{t}_y1.phys')
    INS[t]=dict(meshes=[f'\t\t<mesh id="swy_y1_{k}" file_name="meshes/sw_town/{os.path.basename(f)}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,f in enumerate(fs)],physics_meshes=[f'\t\t<physics_mesh id="swy_y1_ph" file_name="meshes/sw_town/{t}_y1.phys">\n\t\t\t<transform/>\n\t\t</physics_mesh>'],lights_omni=[f'\t\t<light id="swy_lt{k}" radius="{r_}" is_render_halo="true">\n\t\t\t<transform 30="{x-o[0]:.3f}" 31="{y:.3f}" 32="{z-o[1]:.3f}"/>\n\t\t\t<color x="{c_[0]}" y="{c_[1]}" z="{c_[2]}"/>\n\t\t</light>' for k,(x,y,z,r_,c_) in enumerate(LT)])
SZ={'car':('3',(16.5,6,18.5)),'boat':('2',(22.5,20.5,57.25))}
for i,(b,by,a,ay,ez,typ) in enumerate(W):
    k=tile(a);o=np.array(center(*k));t=f'arid_island_{k[0]}_{k[1]}';D=INS.setdefault(t,{});g,s=SZ[typ];R=lambda f:f'00="{f*ez[1]:.6f}" 02="{-f*ez[0]:.6f}" 20="{f*ez[0]:.6f}" 22="{f*ez[1]:.6f}"';p=b-o;q=a-o;yb=by+.943   # 作業台の部品は原点が床から 0.94 m 上
    D.setdefault('meshes',[]).append(f'\t\t<mesh id="swy_b{i}" file_name="meshes/workbench.mesh">\n\t\t\t<transform {R(-1)} 30="{p[0]:.3f}" 31="{yb:.3f}" 32="{p[1]:.3f}"/>\n\t\t</mesh>')
    D.setdefault('physics_meshes',[]).append(f'\t\t<physics_mesh id="swy_b{i}_ph" file_name="meshes/workbench_phys.phys">\n\t\t\t<transform {R(-1)} 30="{p[0]:.3f}" 31="{yb:.3f}" 32="{p[1]:.3f}"/>\n\t\t</physics_mesh>')
    D.setdefault('edit_areas',[]).append(f'\t\t<edit_area id="swy_b{i}_edit" grid_size="{g}">\n\t\t\t<transform {R(-1)} 30="{q[0]:.3f}" 31="{ay+s[1]/2:.3f}" 32="{q[1]:.3f}"/>\n\t\t\t<size x="{s[0]}" y="{s[1]}" z="{s[2]}"/>\n\t\t</edit_area>')
    D.setdefault('interactables',[]).append(f'\t\t<interactable id="swy_b{i}_it" target_object_id="swy_b{i}_edit" label="Workbench" interact_type="2">\n\t\t\t<transform 30="{p[0]:.3f}" 31="{yb+.006:.3f}" 32="{p[1]:.3f}"/>\n\t\t\t<size x="2" y="1.9" z="2"/>\n\t\t</interactable>')
json.dump(INS,open(OD+'/insert_play.json','w'),ensure_ascii=False);print('作業台',len(W),'タイル',len(INS))
