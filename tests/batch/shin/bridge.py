# 掘った川の上の既存線に橋を架ける
import sys;sys.path.insert(0,'/home/claude/shin')
from base import *
import geo,json,collections
from scipy.spatial import cKDTree
sys.argv=['x','/home/claude/out4_r1']
import stn
r=np.load('rivers.npz');A,W=r['A'],r['W'];LP_='/home/claude/lake/pts.npy'
if os.path.exists(LP_): A=np.concatenate([A,np.load(LP_)])   # 浜名湖
KA=cKDTree(A);S=rails('/home/claude/out4_r1/')
stn.shore.OUT='/home/claude/out4_r1/';H4=stn.ht;HM2={}
def H2(x,z):
    k=stn.tile((x,z))
    if k not in HM2:
        stn.shore.OUT='/home/claude/out2/';HM2[k]=stn.raster(np.concatenate([stn.shore.load(q)[0] for q in stn.shore.ref(*k)])+np.array([500.,0,500.]));stn.shore.OUT='/home/claude/out4_r1/'
    v=HM2[k][min(499,int((z%1000)/2)),min(499,int((x%1000)/2))];return -5 if np.isnan(v) else float(v)
# 新しい地形は、新幹線を引いている途中でも変わらない川だけを読む（carve の出力の写し）
sys.path.insert(0,'/home/claude/insp');import lib as IL
_GC={};_IN={}
def deck(p,N):
    k=stn.tile((p[0],p[2]))
    if k not in _GC:
        T,C,K=IL.load('/home/claude/out4_r1',k);C=C.astype(int);m=(K!=7)&~(((C[:,1]>C[:,0]+5)&(C[:,1]>C[:,2]+8))|((C[:,0]>=C[:,2]+16)&(C[:,0]<215)));T=T[m];C=C[m]
        o=center(*k);_IN[k]=IL.Grid(T,(o[0]-500,o[1]-500,o[0]+500,o[1]+500)) if len(T) else None;_GC[k]=1
        for z in RI:
            f=f'/home/claude/{z}/insert_{z[4:7]}.json'
    g=_IN[k]
    if g is None: return False
    q=np.array([(p+N*v)[[0,2]] for v in(-1.2,0,1.2)]);h=g.tops(q,p[1]+.3);return int((h>p[1]-2.3).sum())>=2
RI=[]
import sgen as SGN
_KS=cKDTree(SGN.ALLL)
def SGY(p):
    d_,i_=_KS.query([p[0],p[2]]);return SGN.ALLY[i_] if d_<18 else -99.
SEG=[];nod=collections.defaultdict(list)
for a,b in S:
    m=(a+b)/2
    if KA.query([m[0],m[2]])[0]>110: continue
    l=np.hypot(b[0]-a[0],b[2]-a[2])
    if l<.05: continue
    t=(b-a)/l;N=np.array([-t[2],0,t[0]]);n=max(1,int(np.ceil(l/2)));ok=[]
    for i in range(n):
        p=a+(b-a)*(i+.5)/n;lo=min(H4(*(p+N*v)[[0,2]]) for v in(-2.2,0,2.2));hi=H2(p[0],p[2]);ok.append(lo<p[1]-.95 and (hi-lo>.4 or (hi<p[1]-.95 and KA.query([p[0],p[2]])[0]<60)) and not deck(p,N) and not any(abs(p[1]-SGY(p))<1.2 for _ in(0,)))
    for i in range(n):
        if ok[i] or (i and ok[i-1]) or (i<n-1 and ok[i+1]): SEG.append((a+(b-a)*i/n,a+(b-a)*(i+1)/n,t,N,ok[i]))
if os.path.exists(LP_):   # 湖のそばで、水の上でない切れ端は橋にしない
    KLK=cKDTree(np.load(LP_));C=np.array([(s[0]+s[1])/2 for s in SEG]);par=list(range(len(SEG)))
    def fd(a):
        while par[a]!=a: a=par[a]
        return a
    for i_,j_ in cKDTree(C).query_pairs(6.5): par[fd(i_)]=fd(j_)
    wet=collections.defaultdict(bool)
    for i_,c_ in enumerate(C): wet[fd(i_)]|=(H4(c_[0],c_[2])<.3 and H2(c_[0],c_[2])>-4.5) or KLK.query(c_[[0,2]])[0]>70
    SEG=[s_ for i_,s_ in enumerate(SEG) if wet[fd(i_)]]
C=np.array([(s[0]+s[1])/2 for s in SEG]);np.save('/tmp/brgC.npy',C);print('橋の長さ',sum(np.hypot(*(s[1]-s[0])[[0,2]]) for s in SEG))
# 端：つながる区間が無い側
E=np.array([s[k] for s in SEG for k in(0,1)]);KE=cKDTree(E)
V=collections.defaultdict(lambda:(geo.Soup(),geo.Soup()))
GR=(96,124,112);GD=(74,98,90);BL=(134,126,118);CN=(166,166,160)
def put(p,f):
    L=geo.Soup();f(L);v,h=V[stn.tile((p[0],p[2]))];v.add(L);h.add(L)
def bar(L,a,b,N,v0,v1,y0,y1,c,top=None,ends=(0,0)):
    P=lambda p,v,y:p+N*v+np.array([0,y,0]);t=(b-a)
    L.quad(P(a,v0,y1),P(b,v0,y1),P(b,v1,y1),P(a,v1,y1),top or c,(0,1,0));L.quad(P(a,v0,y0),P(b,v0,y0),P(b,v1,y0),P(a,v1,y0),c,(0,-1,0))
    L.quad(P(a,v0,y0),P(b,v0,y0),P(b,v0,y1),P(a,v0,y1),c,-N);L.quad(P(a,v1,y0),P(b,v1,y0),P(b,v1,y1),P(a,v1,y1),c,N)
    if ends[0]: L.quad(P(a,v0,y0),P(a,v1,y0),P(a,v1,y1),P(a,v0,y1),c,-t)
    if ends[1]: L.quad(P(b,v0,y0),P(b,v1,y0),P(b,v1,y1),P(b,v0,y1),c,t)
KM=cKDTree(C);ends=[]
for i,(a,b,t,N,ok) in enumerate(SEG):
    e=[len(KE.query_ball_point(q,.05))<2 for q in(a,b)]
    nb=[C[j] for j in KM.query_ball_point(C[i],7.5) if j!=i];lat=[float(np.dot(q-C[i],N)) for q in nb if abs(np.dot(q-C[i],t))<1.6]
    def f(L):
        bar(L,a,b,N,-2.5,2.5,-1.05,-.52,CN,BL,e)
        for s in(1,-1):
            near=any(.15<s*q<6.5 for q in lat)   # 隣の線がある側は桁を低く
            v=sorted((s*2.3,s*2.52));bar(L,a,b,N,*v,-1.75,-.45 if near else .35,GR,None,e)
            if not near:
                v=sorted((s*2.2,s*2.6));bar(L,a,b,N,*v,.35,.47,GD,None,e);bar(L,a,b,N,*v,-1.85,-1.75,GD,None,e)
        if i%2==0 and True:
            m=(a+b)/2
            for s in(1,-1):
                if not any(.15<s*q<6.5 for q in lat): bar(L,m-t*.06,m+t*.06,N,*sorted((s*2.52,s*2.62)),-1.7,.35,GD,None,(1,1))
    put(C[i],f)
    for q,k in zip((a,b),e):
        if k: ends.append((q,t,N))
def pier(p,t,N,g,w=2.0,th=.55):
    def f(L): bar(L,p-t*th,p+t*th,N,-w,w,min(g-1.8,p[1]-3)-p[1],-1.8,CN,None,(1,1));bar(L,p-t*(th+.2),p+t*(th+.2),N,-w-.35,w+.35,-2.15,-1.8,CN,None,(1,1))
    put(p,f)
for q,t,N in ends: pier(q,t,N,H4(q[0],q[2])-.5,2.5,.6)
P=[(q,n) for q,_,n in ends];np_=0
for i,(a,b,t,N,ok) in enumerate(SEG):
    p=C[i];g=H4(p[0],p[2])
    if g>p[1]-3: continue
    o=[q for q,_ in P if np.hypot(*(q-p)[[0,2]])<30]
    al=[abs(np.dot(q-p,t)) for q in o if abs(np.dot(q-p,N))>1.5 and abs(np.dot(q-p,N))<8];sm=[abs(np.dot(q-p,t)) for q in o if abs(np.dot(q-p,N))<=1.5]
    if sm and min(sm)<11: continue
    if (al and min(al)<1.05) or (not (al and min(al)<16) and (not sm or min(sm)>=15.5)): pier(p,t,N,g);P.append((p,N));np_+=1
print('区間',len(SEG),'橋脚',np_,'端',len(ends))
od='/home/claude/out_brg';os.system('rm -rf '+od);os.makedirs(od+'/meshes/sw_shin');INS={}
for (X,Y),(v,h) in V.items():
    o=center(X,Y);t=f'arid_island_{X}_{Y}';v.P=[p-[o[0],0,o[1]] for p in v.P];h.P=[p-[o[0],0,o[1]] for p in h.P]
    fs=geo.write_meshes(v,f'{od}/meshes/sw_shin/{t}_b1');geo.write_phys(h,f'{od}/meshes/sw_shin/{t}_b1.phys')
    INS[t]=dict(meshes=[f'\t\t<mesh id="swb_b1_{k}" file_name="meshes/sw_shin/{os.path.basename(f)}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,f in enumerate(fs)],physics_meshes=[f'\t\t<physics_mesh id="swb_b1_ph" file_name="meshes/sw_shin/{t}_b1.phys">\n\t\t\t<transform/>\n\t\t</physics_mesh>'])
json.dump(INS,open(od+'/insert_brg.json','w'),ensure_ascii=False);print(len(INS),'タイル')
np.save('/home/claude/shin/bridge_c.npy',C)
if '--dbg' in sys.argv or os.environ.get('DBG'):
    for i_,s_ in enumerate(SEG):
        c_=C[i_]
        if 12380<c_[0]<12640 and 2850<c_[2]<3150: print(c_.round(1),round(H4(c_[0],c_[2]),2),round(H2(c_[0],c_[2]),2),round(float(KLK.query(c_[[0,2]])[0]),1))
