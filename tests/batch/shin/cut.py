# 線路をふさぐ地形（坑口をふさぐ壁・こぶ）を、車両の通る箱の形に切り取る。当たり判定も作り直す
import sys;sys.path[:0]=['/home/claude/yk','/home/claude/models']
from ray import *;import geo,struct
from scipy.spatial import cKDTree
out=sys.argv[1].rstrip('/')
def G_(C): return ((C[:,1]>C[:,0]+5)&(C[:,1]>C[:,2]+8))|((C[:,0]>C[:,2]+25)&(C[:,0]<185))   # 地形の色だけ（トンネルの内張り・床版は切らない）
def clip(poly,n,c,keep):
    r=[];D=[float(np.dot(n,p)-c)*keep for p in poly]
    for i in range(len(poly)):
        a,b,x,y=poly[i],poly[(i+1)%len(poly)],D[i],D[(i+1)%len(poly)]
        if x>=0: r.append(a)
        if (x>0 and y<0) or (x<0 and y>0): r.append(a+(b-a)*x/(x-y))
    return r
def subtract(t,PL):
    res=[];cur=[t[0],t[1],t[2]]
    for n,c in PL:   # 内側：n・p−c ≥ 0
        o=clip(cur,n,c,-1);cur=clip(cur,n,c,1)
        if len(o)>=3: res.append(o)
        if len(cur)<3: return None if len(res)==0 else res
    return res
F={os.path.basename(f):f for f in glob.glob(out+'/data/tiles/*.xml')}
for n in sorted(F):
    s=open(F[n]).read()
    if '<track ' not in s: continue
    M=meshes(out,s,'sw_roads|sw_real')
    if not M: continue
    SEG=tracks(s);T=np.concatenate([m[1] for m in M]).astype(float);C=np.concatenate([m[2] for m in M]);C=C[:,0] if C.ndim==3 else C;C=C[:,:3].astype(int);tot=0
    # 内張り（152,150,142）が外を向いている所は裏返す（中から天井が見えない）
    P_=np.concatenate([np.array([a+(b-a)*u for a,b in SEG]) for u in np.linspace(0,1,9)]);d_,i_=cKDTree(P_[:,[0,2]]).query(T.mean(1)[:,[0,2]]);Nn=np.cross(T[:,2]-T[:,0],T[:,1]-T[:,0])
    fl=(np.abs(C-[152,150,142]).max(1)<=1)&(d_<7)&((Nn*(P_[i_]+[0,2.2,0]-T.mean(1))).sum(1)<0);T[fl]=T[fl][:,[0,2,1]];nf=int(fl.sum())
    for it in range(3):
        green=G_(C);H=[h for h in hits(SEG,T) if green[h[0]]]
        if not H: break
        hp=np.array([h[1] for h in H]);wall={h[0] for h in H};keep=np.ones(len(T),bool);NT=[];NC=[]
        near=[(a,b) for a,b in SEG if np.hypot(*(b-a)[[0,2]])>.2 and np.min(np.hypot(hp[:,0]-(a[0]+b[0])/2,hp[:,2]-(a[2]+b[2])/2))<np.hypot(*(b-a)[[0,2]])/2+5]
        for a,b in near:
            d=b-a;l=np.linalg.norm(d);t=d/l;N=np.array([-d[2],0,d[0]])/np.hypot(d[0],d[2]);U=np.cross(t,N);U=U if U[1]>0 else -U;W=2.75;q_=hp-a;al=(q_@t)[(np.abs(q_@N)<8)&(q_@t>-6)&(q_@t<l+6)]
            if not len(al): continue
            t0_,t1_=max(-.05,al.min()-1.3),min(l+.05,al.max()+1.3)
            if t1_<=t0_: continue
            PL=[(t,t@a+t0_),(-t,-(t@a)-t1_),(N,N@a-W),(-N,-(N@a)-W),(U,U@a-.35),(-U,-(U@a)-5.4)]
            mn=np.minimum(a,b)-[3,.6,3];mx=np.maximum(a,b)+[3,6,3];A=np.concatenate([T[keep]]+([np.array(NT)] if NT else []));AC=np.concatenate([C[keep]]+([np.array(NC)] if NC else []));g=G_(AC)
            m=np.where((A.min(1)<=mx).all(1)&(A.max(1)>=mn).all(1)&g)[0];k=np.ones(len(A),bool);NT=[];NC=[]
            for i in m:
                r=subtract(A[i],PL)
                full=r is not None and len(r)==0
                if r is None: r=[]
                inside=[A[i][0],A[i][1],A[i][2]]
                for q in PL:
                    inside=clip(inside,*q,1)
                    if len(inside)<3: break
                if len(inside)<3: continue
                k[i]=False;tot+=1
                for p in r:
                    for j in range(1,len(p)-1):
                        q=np.array([p[0],p[j],p[j+1]])
                        if np.linalg.norm(np.cross(q[1]-q[0],q[2]-q[0]))>1e-4: NT.append(q);NC.append(AC[i])
            T=np.concatenate([A[k]]+([np.array(NT)] if NT else []));C=np.concatenate([AC[k]]+([np.array(NC)] if NC else []));keep=np.ones(len(T),bool);NT=[];NC=[]
    if not tot and not nf: continue
    base=re.sub(r'\.mesh$','',M[0][0]);base=re.sub(r'_[a-z0-9]+$','',base)+'_rcut'+str(len(glob.glob(out+'/'+re.sub(r'_[a-z0-9]+$','',base)+'_rcut*.phys')));fs=[]
    base=f"meshes/sw_roads/{n[:-4]}_r"+base.split('_r')[-1]
    os.makedirs(out+'/meshes/sw_roads',exist_ok=True)
    for q,t0 in enumerate(range(0,len(T),21840)): f=base+(f'_{q}' if q else '')+'.mesh';geo.write_mesh(T[t0:t0+21840],C[t0:t0+21840].astype(np.uint8),out+'/'+f);fs.append(f)
    S_=geo.Soup();S_.P=list(T);S_.C=[(0,0,0)]*len(T);geo.write_phys(S_,out+'/'+base+'.phys')
    s=re.sub(r'[\t ]*<mesh id="mesh0_\d+"[^>]*>[\s\S]*?</mesh>[\t ]*\r?\n?','',s);s=s.replace(M[0][0],fs[0])
    if len(fs)>1: s=re.sub(r'(<mesh id="mesh0"[^>]*>[\s\S]*?</mesh>)',lambda m_:m_[1]+''.join(f'\n\t\t<mesh id="mesh0_{k}" file_name="{p}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,p in enumerate(fs[1:],1)),s,count=1)
    s,k=re.subn(r'file_name="meshes/sw_(?:roads|real)/[^"]*\.phys"',f'file_name="{base}.phys"',s);assert k==1,(n,k)
    open(F[n],'w').write(s);print(n,'切った三角形',tot,'裏返し',nf,'残り',len([h for h in hits(SEG,T)]),fs)
