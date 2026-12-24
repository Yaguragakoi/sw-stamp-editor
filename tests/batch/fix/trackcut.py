# 線路の幅に入り込んだ地形の三角形（細いものも）を切って、内側を路盤の下へ落とす。道路の壁・港の床は内側を消す。 trackcut.py <out>
#   先に insp/exact.py（/tmp/exact*.pkl）と、低い側の検査（/tmp/exlow*.pkl）を流しておく
import sys,re,os,struct,pickle,collections;sys.path[:0]=['/home/claude/yk','/home/claude/models'];O=sys.argv[1].rstrip('/')+'/';sys.argv=['x']
import numpy as np,dem,geo;from ray import tracks;from dem import center
exec(open('/home/claude/port/ngycut.py').read().split("X0,X1")[0].split("sys.argv=['x']\n",1)[1])
HW=2.15;SG=[]
for f in os.listdir(O+'data/tiles'):
    if re.match(r'arid_island_\d+_\d+\.xml$',f):
        k=tuple(map(int,re.findall(r'\d+',f)));o=np.array([center(*k)[0],0,center(*k)[1]])
        for a,b in tracks(open(O+'data/tiles/'+f).read()):
            if np.hypot(*(b-a)[[0,2]])>.1: SG.append((a+o,b+o))
SG=np.array(SG);S0=SG.min(1);S1=SG.max(1)
def clip(P,n,v):   # n·p<=v を残す
    o=[];d=[float(p@n)-v for p in P]
    for i in range(len(P)):
        a,b,da,db=P[i],P[(i+1)%len(P)],d[i],d[(i+1)%len(P)]
        if da<=0:o.append(a)
        if da*db<0:o.append(a+(b-a)*(da/(da-db)))
    return o
fan=lambda P:[np.array([P[0],P[i],P[i+1]]) for i in range(1,len(P)-1)]
def rel(p,w):
    k=(S0[:,0]<p[0]+3)&(S1[:,0]>p[0]-3)&(S0[:,2]<p[2]+3)&(S1[:,2]>p[2]-3)
    for a,b in SG[k]:
        d=b-a;L=np.hypot(d[0],d[2]);u=d[[0,2]]/L;v=(p-a)[[0,2]];al=v@u
        if -.1<al<L+.1 and abs(-v[0]*u[1]+v[1]*u[0])<w: yield p[1]-a[1]-al*d[1]/L
def low(p): return min([p[1]-h-.5 for h in rel(p,HW+.05) if -1.5<h<4.2],default=9e9)
def inside(p): return any(-1.5<h<4.2 for h in rel(p,HW-.03))
def cut(t,LO,drop):
    pc=[t];out_low=[];walls=[]
    lo,hi=t.min(0)-2.3,t.max(0)+2.3
    for a,b in SG[(S0[:,0]<hi[0])&(S1[:,0]>lo[0])&(S0[:,2]<hi[2])&(S1[:,2]>lo[2])]:
        d=b-a;L=np.hypot(d[0],d[2]);u=np.array([d[0]/L,0,d[2]/L]);n=np.array([-u[2],0,u[0]]);sl=d[1]/L;hf=lambda p:p[1]-a[1]-(p-a)@u*sl;new=[]
        for q in pc:
            P=list(q);o=[]
            for nn,v in((-u,-(a@u)+.03),(u,b@u+.03),(-n,-(a@n)+HW),(n,a@n+HW)):
                r=clip(P,-nn,-v)
                if len(r)>=3: o+=fan(r)
                P=clip(P,nn,v)
                if len(P)<3: break
            ar=0. if len(P)<3 else sum(np.linalg.norm(np.cross(x[1]-x[0],x[2]-x[0])) for x in fan(P))
            hh=[hf(p) for p in P] if len(P)>=3 else [-9]
            if len(P)<3 or max(hh)<LO or min(hh)>4.2: new.append(q);continue
            new+=[x for x in o if np.linalg.norm(np.cross(x[1]-x[0],x[2]-x[0]))>1e-7]
            if drop: continue
            W=[np.array([p[0],min(p[1],p[1]-hf(p)-.5,low(p)),p[2]]) for p in P];out_low+=fan(W)
            for i in range(len(P)):
                p,q_,w,x=P[i],P[(i+1)%len(P)],W[i],W[(i+1)%len(P)]
                if abs(abs((p-a)@n)-HW)<1e-3 and abs(abs((q_-a)@n)-HW)<1e-3 and not inside((p+q_)/2) and max(p[1]-w[1],q_[1]-x[1])>.02: walls+=[np.array([p,q_,x]),np.array([p,x,w]),np.array([q_,p,x]),np.array([p,w,x])]
        pc=new
    return [np.array([[q[0],min(q[1],low(q)) if max(rel(q,HW-.03),default=-9)>-.42 else q[1],q[2]] for q in t_]) for t_ in pc]+out_low+walls if not drop else pc
BIG=[];H=collections.defaultdict(set)
for fn,ok in(('exact',lambda r:'sw_roads' in r[9] or('_h1' in r[9] and r[3]>.05) or 'ngy' in r[9]),('exact_ph',lambda r:'sw_roads' in r[9] or('_h1' in r[9] and r[3]>.05) or 'ngy' in r[9]),('exlow',lambda r:r[3]>-.395),('exlow_ph',lambda r:r[3]>-.395)):
    for r in pickle.load(open(f'/tmp/{fn}.pkl','rb')):
        if ok(r): H[r[9]].add(int(r[1]))
for p,J in sorted(H.items()):
    k=tuple(map(int,re.search(r'island_(\d+)_(\d+)',p).groups()));o=np.array([center(*k)[0],0,center(*k)[1]]);drop='sw_roads' not in p;LO=.0 if drop else -.42
    if not os.path.exists(O+p): print('out5 に無い',p);continue
    if p.endswith('.mesh'): dem.M=O;T,C=dem.load(p);T=np.asarray(T,float)+o;C=np.asarray(C);C=(C[:,0] if C.ndim==3 else C)[:,:3]
    else: T=np.concatenate(rphys(O+p)).astype(float)+o;C=np.zeros((len(T),3),np.uint8)
    keep=np.ones(len(T),bool);nt=[];nc=[]
    for j in J: r=cut(T[j],LO,drop);keep[j]=False;nt+=r;nc+=[C[j]]*len(r)
    T2=np.concatenate([T[keep],np.array(nt).reshape(-1,3,3)])-o;C2=np.concatenate([C[keep],np.array(nc).reshape(-1,3)]).astype(np.uint8)
    if p.endswith('.mesh'):
        try: geo.write_mesh(T2,C2,'/tmp/tk.mesh')
        except AssertionError as e:   # 頂点の上限：足した分は新しいファイルにできないので、内側を落とすだけにする
            q=p[:-5]+'_tk.mesh';geo.write_mesh(T[keep]-o,C[keep].astype(np.uint8),'/tmp/tk.mesh');os.unlink(O+p);open(O+p,'wb').write(open('/tmp/tk.mesh','rb').read())
            if os.path.exists(O+q): os.unlink(O+q)
            geo.write_mesh(np.array(nt).reshape(-1,3,3)-o,np.array(nc).reshape(-1,3).astype(np.uint8),O+q)
            xf=O+f'data/tiles/arid_island_{k[0]}_{k[1]}.xml';x=open(xf).read()
            if q not in x:
                m=re.search(r'\t\t<mesh id="([^"]*)" file_name="'+re.escape(p)+r'">.*?</mesh>\n',x,re.S);x=x.replace(m[0],m[0]+m[0].replace(f'id="{m[1]}"',f'id="{m[1]}_tk"').replace(p,q));os.unlink(xf);open(xf,'w').write(x)
            print(q[7:],len(J),'→',len(nt),'別のメッシュ');continue
        os.unlink(O+p);open(O+p,'wb').write(open('/tmp/tk.mesh','rb').read())
    else: os.unlink(O+p);wphys([T2[i:i+20000] for i in range(0,len(T2),20000)],O+p)
    print(p[7:],len(J),'→',len(nt),len(T),len(T2))
