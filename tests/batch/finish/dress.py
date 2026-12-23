# 海岸の作り込み：岩場の岩・岸壁・松林・離岸堤（テトラポッド）・灯台。タイルごとの追加メッシュと、XML に差し込む行を作る
import sys,os,re,glob,pickle,math,json,collections
sys.path[:0]=['/home/claude/yk','/home/claude/models']
import numpy as np
from scipy.spatial import cKDTree
from dem import center
import dem,geo
from map1 import ll,R
OUT=sys.argv[1];S=pickle.load(open('/home/claude/yk/shore.pkl','rb'));[S.pop(k,None) for k in((18,12),(19,12),(19,11))]
rng=np.random.default_rng(7)
# ---- よける物 ----
rp=[]
import glob as g
for b in ('/home/claude/mod/','/home/claude/out4/'):
    for f in g.glob(b+'data/tiles/*.xml'):
        m=re.search(r'island_(\d+)_(\d+)\.xml',f)
        if not m: continue
        o=center(int(m[1]),int(m[2]));t=re.search(r'<train_tracks>([\s\S]*?)</train_tracks>',open(f).read())
        if t:
            P_={};L_=[]
            for e in re.finditer(r'<track\b([^>]*?)(/>|>([\s\S]*?)</track>)',t[1]):
                i=re.search(r'\bid="([^"]*)"',e[1])[1];b_=e[3] or '';k=lambda c:float((re.search(r'\b'+c+r'="([^"]*)"',b_) or [0,0])[1]);P_[i]=np.array((o[0]+k('30'),o[1]+k('32')));L_+=[(i,q) for q in re.findall(r'<link\b[^>]*id="([^"]*)"',b_)]
            rp+=list(P_.values())
            for i,q in L_:
                if q in P_:
                    for u in np.arange(0,1,3/max(3,np.hypot(*(P_[q]-P_[i])))): rp.append(P_[i]+(P_[q]-P_[i])*u)
rp=np.array(rp);
pp=[]
for f in [q for q in g.glob('/home/claude/mod/meshes/sw_port/*.mesh') if '_dep2_' not in q]:
    m=re.search(r'island_(\d+)_(\d+)_',f);t,_=dem.load('meshes/sw_port/'+os.path.basename(f));pp.append(t.reshape(-1,3)[:,[0,2]]+center(int(m[1]),int(m[2])))
pp=np.concatenate(pp);pp=np.unique(pp.round(-1),axis=0)
ob=[]
for f in g.glob('/home/claude/mod/data/tiles/*.xml')+g.glob('/home/claude/out4/data/tiles/*.xml'):
    m=re.search(r'island_(\d+)_(\d+)\.xml',f)
    if not m: continue
    o=center(int(m[1]),int(m[2]));s=re.sub(r'<train_tracks>[\s\S]*?</train_tracks>','',open(f).read())
    for e in re.findall(r'<transform([^>]*)/>',s):
        q=[re.search(r'\b'+c+r'="([^"]*)"',e) for c in ('30','32')]
        if any(q): ob.append((o[0]+float(q[0][1] if q[0] else 0),o[1]+float(q[1][1] if q[1] else 0)))
if os.path.exists('front_pts.npy') and 'front.py' not in sys.argv[0]: ob=np.concatenate([np.array(ob),np.load('front_pts.npy')])
if os.path.exists('/home/claude/road/extra.pkl'): ob=np.concatenate([np.array(ob),np.concatenate([np.array(v) for v in pickle.load(open('/home/claude/road/extra.pkl','rb'))[1].values()])])
if os.path.exists('/home/claude/town/pts.npy') and 'front.py' not in sys.argv[0]: ob=np.concatenate([np.array(ob),np.load('/home/claude/town/pts.npy')])
pp=np.concatenate([pp,np.argwhere(np.load('/home/claude/yk/pad.npy')[::2,::2])[:,::-1]*10.-1000])
KR,KP,KO=cKDTree(rp),cKDTree(pp),cKDTree(np.array(ob))
def free(p,r=10,q=26,o=20): return KR.query(p)[0]>r and KP.query(p)[0]>q and KO.query(p)[0]>o
# ---- 部品 ----
t_=(1+5**.5)/2;IV=np.array([(-1,t_,0),(1,t_,0),(-1,-t_,0),(1,-t_,0),(0,-1,t_),(0,1,t_),(0,-1,-t_),(0,1,-t_),(t_,0,-1),(t_,0,1),(-t_,0,-1),(-t_,0,1)])/math.hypot(1,t_)
IF=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
RC=[np.array(c) for c in ((98,86,72),(112,100,84),(88,80,70),(120,110,96))]
def rock(V,P,x,z,y,r,h):
    v=IV*rng.uniform(.72,1.18,(12,1));a=rng.uniform(0,6.28);c,s=math.cos(a),math.sin(a);k=np.array([r,h,r*rng.uniform(.6,1)]);v=v*k
    v=np.c_[v[:,0]*c-v[:,2]*s,v[:,1],v[:,0]*s+v[:,2]*c]+[x,y,z];col=RC[rng.integers(4)]
    for f in IF:
        q=v[list(f)];m=q.mean(0)
        if m[1]<y-h*.62 and m[1]<-1.2: continue
        w=np.clip((m[1]+.3)/1.2,.62,1);cc=tuple(int(u) for u in np.clip(col*w*rng.uniform(.94,1.06),0,255));V.tri(*q,cc,m-[x,y,z]);P.tri(*q,(100,)*3,m-[x,y,z])
def tetra(V,x,y,z,s):
    M=np.linalg.qr(rng.normal(size=(3,3)))[0];D=np.array([(1,1,1),(1,-1,-1),(-1,1,-1),(-1,-1,1)])/3**.5@M;g_=int(rng.integers(136,168));col=(g_,g_,g_-5)
    for d in D:
        u=np.cross(d,(0,1,0) if abs(d[1])<.9 else (1,0,0));u/=np.linalg.norm(u);v=np.cross(d,u);o=np.array([x,y,z])
        A=[o+(u*math.cos(k*math.pi*.4)+v*math.sin(k*math.pi*.4))*.42*s for k in range(5)];B=[o+d*1.25*s+(u*math.cos(k*math.pi*.4)+v*math.sin(k*math.pi*.4))*.27*s for k in range(5)]
        for k in range(5): n=A[k]+A[(k+1)%5]-2*o;V.quad(A[k],A[(k+1)%5],B[(k+1)%5],B[k],col,n)
        for k in range(1,4): V.tri(B[0],B[k],B[k+1],col,d)
def pine(V,x,z,y):
    h=rng.uniform(5,9);lean=rng.uniform(-.12,.12,2)*h;r=.16+h*.012;T=(96,78,60);top=np.array([x+lean[0],y+h*.62,z+lean[1]]);b=np.array([x,y-.3,z])
    A=[b+np.array([math.cos(k*2.094),0,math.sin(k*2.094)])*r*1.4 for k in range(3)];B=[top+np.array([math.cos(k*2.094),0,math.sin(k*2.094)])*r*.8 for k in range(3)]
    for k in range(3): V.quad(A[k],A[(k+1)%3],B[(k+1)%3],B[k],T,A[k]+A[(k+1)%3]-2*b)
    n=int(rng.integers(2,4))
    for i in range(n):
        c=b+(top-b)*(1+.32*i/ max(1,n-1)*1.0-.12)+np.r_[rng.uniform(-.7,.7),0,rng.uniform(-.7,.7)];R_=h*(.27-.05*i)*rng.uniform(.85,1.15);H_=h*.2;m=6;g_=rng.uniform(.88,1.1);col=tuple(int(q*g_) for q in (54,84,50));dk=tuple(int(q*g_) for q in (42,64,40));a0=rng.uniform(0,1)
        ring=[c+np.array([math.cos(a0+k*2*math.pi/m)*R_*rng.uniform(.8,1.15),-H_*.25,math.sin(a0+k*2*math.pi/m)*R_*rng.uniform(.8,1.15)]) for k in range(m)];ap=c+[0,H_*.75,0];lo=c-[0,H_*.4,0]
        for k in range(m):
            e=ring[(k+1)%m];w=ring[k]+e-2*c;V.tri(ring[k],e,ap,col,w+[0,H_*2,0]);V.tri(ring[k],e,lo,dk,(0,-1,0))
def lighthouse(V,P,x,z,y,h,LT):
    W=(238,238,234);D=(70,74,80)
    for S_ in (V,P):
        geo.cyl(S_,x,z,3.4,y-3,y+.5,(170,168,160),16);geo.cyl(S_,x,z,2.1,y+.5,y+h,W,16,r1=1.5);geo.cyl(S_,x,z,2.15,y+h,y+h+.35,(200,200,196),16,bottom=True)
    geo.cyl(V,x,z,1.05,y+h+.35,y+h+2.2,(196,220,226),10);geo.cyl(V,x,z,1.3,y+h+2.2,y+h+2.5,D,12,bottom=True);geo.cyl(V,x,z,1.3,y+h+2.5,y+h+3.5,(178,52,44),12,r1=.1);geo.cyl(V,x,z,.05,y+h+3.4,y+h+4.8,D,5)
    for k in range(12):
        a=k*math.pi/6;p=(x+2.05*math.cos(a),z+2.05*math.sin(a));b=(x+2.05*math.cos(a+math.pi/6),z+2.05*math.sin(a+math.pi/6))
        geo.beam(V,(p[0],y+h+.35,p[1]),(p[0],y+h+1.35,p[1]),.06,D)
        for q in (.85,1.35): geo.beam(V,(p[0],y+h+q,p[1]),(b[0],y+h+q,b[1]),.05,D)
        geo.cyl(V,x+1.07*math.cos(a),z+1.07*math.sin(a),.04,y+h+.35,y+h+2.2,D,4,top=False)
    for q in (.35,.6,.82): # 窓
        geo.obox(V,x,z-2.1+.6*q,.22,.06,y+h*q-.4,y+h*q+.4,0,(70,92,110))
    geo.obox(V,x,z-2.12,.5,.12,y+.5,y+2.7,0,(60,90,120))
    for S_ in (V,P): geo.obox(S_,x+6.2,z,2.6,2,y-3,y+3,0,W,(120,124,128))
    geo.obox(V,x+6.2,z,2.9,2.3,y+3,y+3.25,0,(120,124,128));geo.obox(V,x+6.2,z-2.03,.5,.05,y,y+2.1,0,(60,90,120))
    LT.append((x,y+h+1.3,z,14,(14,13,10)))
# ---- 灯台 ----
CAPE={'観音埼':(139.7450,35.2563,17),'剱埼':(139.6772,35.1407,15),'城ヶ島':(139.6113,35.1330,12),'石廊埼':(138.8453,34.6027,11),'爪木埼':(138.9880,34.6595,15),'門脇埼':(139.1385,34.8895,18),'御前埼':(138.2257,34.5958,18),'伊良湖岬':(137.0160,34.5793,13),'野島埼':(139.8880,34.9017,20),'洲埼':(139.7573,34.9753,14),'大王埼':(136.8997,34.2765,18),'安乗埼':(136.9100,34.3643,12),'友ヶ島':(135.0,34.28,12),'日ノ御埼':(135.0607,33.8810,16),'神島':(136.9857,34.5478,11)}
CP={n:np.array(ll(a,b)) for n,(a,b,h) in CAPE.items()}
# 離岸堤を置く砂浜（駅や港の近くの、遠州灘・駿河湾・湘南・伊豆）
BW=[];stat=collections.Counter();INS={};META=[]
def raster(T,C,px=2.5):
    n=int(1000/px);H=np.full((n,n),np.nan);K=np.zeros((n,n,3),np.uint8)
    lo=((T[:,:,[0,2]].min(1)+500)/px).astype(int).clip(0,n-1);hi=((T[:,:,[0,2]].max(1)+500)/px).astype(int).clip(0,n-1)
    for t,c,(i0,j0),(i1,j1) in zip(T,C,lo,hi):
        a,b,e=t;d=(b[2]-e[2])*(a[0]-e[0])+(e[0]-b[0])*(a[2]-e[2])
        if abs(d)<1e-6: continue
        X,Z=np.meshgrid(-500+(np.arange(i0,i1+1)+.5)*px,-500+(np.arange(j0,j1+1)+.5)*px);l1=((b[2]-e[2])*(X-e[0])+(e[0]-b[0])*(Z-e[2]))/d;l2=((e[2]-a[2])*(X-e[0])+(a[0]-e[0])*(Z-e[2]))/d;l3=1-l1-l2
        k=(l1>=-1e-6)&(l2>=-1e-6)&(l3>=-1e-6);y=l1*a[1]+l2*b[1]+l3*e[1];s=H[j0:j1+1,i0:i1+1];u=k&~(s>y);s[u]=y[u];K[j0:j1+1,i0:i1+1][u]=c
    return H,K
HM={}
for (X,Y),(seg,T,C) in S.items(): HM[X,Y]=raster(T,C)
def ht(p):
    X,Y=2+int(p[0]//1000),3+int(p[1]//1000)
    if (X,Y) not in HM: return None,None
    H,K=HM[X,Y];i=int((p[0]%1000)/2.5);j=int((p[1]%1000)/2.5);v=H[j,i];return (None if np.isnan(v) else v),K[j,i]
sandp=[]
for (X,Y),(seg,T,C) in S.items():
    o=np.array(center(X,Y))
    for a,b,n,c,sl,_ in seg:
        if c[0] in (196,176): sandp.append(np.r_[(a+b)/2+o,n])
sandp=np.array(sandp);KS=cKDTree(sandp[:,:2]);used=[]
for q in sandp[rng.permutation(len(sandp))]:
    p,n=q[:2],q[2:];
    if len(used)>=16: break
    if KP.query(p)[0]<650 or any(np.hypot(*(p-u))<1500 for u in used): continue
    d=KR.query(p)[0]
    if d>3500: continue
    I=KS.query_ball_point(p,110);m=sandp[I]
    if len(I)<7 or (m[:,2:]@n).mean()<.93: continue
    t=np.array([-n[1],n[0]])
    ok=True;L=[]
    for k in (-1,0,1):
        c=p+t*62*k-n*42;h,_=ht(c)
        if h is None or not -7<h<-.4 or any((ht(c+t*e)[0] or 0)>-.3 for e in (-22,22)) : ok=False
        L.append((c,t,h))
    if ok: used.append(p);BW+=L
print('離岸堤',len(BW),[tuple(u.round().astype(int)) for u in used][:40])
for (X,Y),(seg,T,C) in S.items():
    o=np.array(center(X,Y));V,P=geo.Soup(),geo.Soup();NP=geo.Soup();LT=[]
    # 頂点の法線（岸壁）
    wl=[s for s in seg if tuple(int(q) for q in s[3])==(112,112,108)];N=collections.defaultdict(lambda:np.zeros(2))
    key=lambda p:tuple(np.round(p,1))
    for a,b,n,c,sl,_ in wl:
        L=np.hypot(*(b-a));N[key(a)]+=n*L;N[key(b)]+=n*L
    run=0
    for a,b,n,c,sl,_ in wl:
        if not (free(a+o,9,14,8) and free(b+o,9,14,8)): continue
        tan=math.sqrt(max(1e-6,1-sl*sl))/sl;w=min(14,3.45/max(tan,.2)+.6);G=(158,158,152);top=3.42
        q=[]
        for p in (a,b): m=N[key(p)];m=m/max(np.hypot(*m),1e-6);m=m if m@n>.4 else n;q.append(p+m*w)
        A,B=(lambda p,y:(p[0],y,p[1])),None;nn=(-n[0],0,-n[1])
        for S_ in (V,P): S_.quad(A(a,top),A(b,top),A(q[1],top),A(q[0],top),G,(0,1,0));S_.quad(A(a,-4),A(b,-4),A(b,top),A(a,top),(128,128,123),nn)
        # 天端の角の黄線・縁石
        e=[p+(r-p)/w*.5 for p,r in zip((a,b),q)];V.quad(A(a,top+.03),A(b,top+.03),A(e[1],top+.03),A(e[0],top+.03),(206,176,60),(0,1,0))
        L=np.hypot(*(b-a));u=(b-a)/L
        while run<L:
            p=a+u*run-n*.18;ph=math.atan2(u[1],u[0]);geo.obox(V,p[0],p[1],.28,.2,.6,3.1,ph,(34,35,38))
            if int(rng.integers(2)): p=a+u*run+n*1.1;geo.cyl(V,p[0],p[1],.2,top,top+.5,(60,62,66),8);geo.cyl(V,p[0],p[1],.3,top+.42,top+.58,(60,62,66),8,bottom=True)
            run+=9
        run-=L;stat['岸壁 m']+=L
    # 岩場
    for a,b,n,c,sl,hy in seg:
        if c[0]!=98: continue
        L=np.hypot(*(b-a));k=rng.poisson(L/5.2)
        for _ in range(k):
            p=a+(b-a)*rng.uniform()-n*rng.normal(.4,2.4)
            if not free(p+o,11,24,14): continue
            r=float(np.clip(rng.lognormal(.42,.55),.7,4.6));h=r*rng.uniform(.6,1.05);y,_k=ht(p+o);y=-.6 if y is None else y
            rock(V,P,p[0],p[1],max(-1.2,y)+h*.3,r,h);stat['岩']+=1
        if rng.random()<L/260: # 沖の岩
            p=(a+b)/2-n*rng.uniform(12,26);y,_k=ht(p+o)
            if y is not None and -9<y<-.8 and free(p+o,25,120,40): r=rng.uniform(2.5,5.5);rock(V,P,p[0],p[1],-.4,r,r*rng.uniform(.6,1.1));stat['沖の岩']+=1
    # 松林
    for a,b,n,c,sl,hy in seg:
        if c[0] not in (196,176): continue
        L=np.hypot(*(b-a))
        for _ in range(rng.poisson(L/5)):
            p=a+(b-a)*rng.uniform()+n*rng.uniform(34,78);w=p+o
            # まばらな所と密な所
            if math.sin(w[0]/170)+math.sin(w[1]/140+1)+math.sin((w[0]+w[1])/60)<.55: continue
            y,col=ht(w)
            if y is None or y<1.2 or not (int(col[1])>int(col[0]) and int(col[1])>int(col[2])) or not free(w,11,30,22): continue
            pine(V,p[0],p[1],y);stat['松']+=1
    for c,t,h in BW:
        if not (abs(c[0]-o[0])<=500 and abs(c[1]-o[1])<=500): continue
        ph=math.atan2(t[1],t[0]);l=c-o
        for S_ in (V,P): geo.obox(S_,l[0],l[1],18,1.6,h-1,.5,ph,(120,118,112))
        for i in range(23):
            for z,y,s in ((-2.1,-.2,1.15),(2.1,-.2,1.15),(0,1.0,1.15)):
                q=l+t*(-18.5+i*1.68+rng.uniform(-.2,.2))+np.array([-t[1],t[0]])*(z+rng.uniform(-.25,.25));tetra(V,q[0],y+rng.uniform(-.2,.2),q[1],s)
        geo.obox(P,l[0],l[1],19.5,3,-1.5,.6,ph,(100,)*3);geo.obox(P,l[0],l[1],19,1.2,.6,1.8,ph,(100,)*3)
    for n,p in CP.items():
        if 2+int(p[0]//1000)==X and 3+int(p[1]//1000)==Y:
            best=None
            for r in np.arange(0,60,4):
                for a in np.arange(0,6.28,.35):
                    q=p+r*np.array([math.cos(a),math.sin(a)]);h=ht(q)[0]
                    if h and h>1.6 and all((ht(q+np.array(d))[0] or -9)>1 for d in ((5,0),(9,0),(-4,0),(0,4),(0,-4))) and free(q,16,30,25):
                        sc=r-h*1.2
                        if best is None or sc<best[0]: best=(sc,q,h)
            if best: q,h=best[1]-o,best[2];lighthouse(V,P,q[0],q[1],h,CAPE[n][2],LT);stat['灯台 '+n]+=1
            else: print('灯台を置けない',n)
    if not V.P: continue
    os.makedirs(OUT+'/meshes/sw_coast',exist_ok=True);t=f'arid_island_{X}_{Y}';fs=geo.write_meshes(V,f'{OUT}/meshes/sw_coast/{t}_c1');ph=geo.write_phys(P,f'{OUT}/meshes/sw_coast/{t}_c1.phys')
    INS[t]=dict(meshes=[f'\t\t<mesh id="swq_c1_{k}" file_name="meshes/sw_coast/{os.path.basename(f)}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,f in enumerate(fs)],
      physics_meshes=[f'\t\t<physics_mesh id="swq_c1_ph" file_name="meshes/sw_coast/{t}_c1.phys">\n\t\t\t<transform/>\n\t\t</physics_mesh>'] if ph else [],
      lights_omni=[f'\t\t<light id="swq_lt{k}" radius="{r}" is_render_halo="true">\n\t\t\t<transform 30="{x:.3f}" 31="{y:.3f}" 32="{z:.3f}"/>\n\t\t\t<color x="{c[0]}" y="{c[1]}" z="{c[2]}"/>\n\t\t</light>' for k,(x,y,z,r,c) in enumerate(LT)])
    stat['三角形']+=V.ntri();stat['当たり三角形']+=P.ntri();META.append((V.ntri(),t))
json.dump(INS,open(OUT+'/insert_coast.json','w'),ensure_ascii=False);print(dict(stat));print(sorted(META)[-5:],len(INS))
