# 塩尻の手前：西線の切り通しの端の壁が中央線の線路をふさぐので、車両の通る箱だけ抜く
import sys,io,contextlib;sys.path[:0]=['/home/claude/chuo','/home/claude/yk','/home/claude/models']
with contextlib.redirect_stdout(io.StringIO()): from lines import *
from ray import *;from cutlib import subtract,clip;import geo
P,W=pickle.load(open('/home/claude/chuo/lines.pkl','rb'));a,b=P.ST['塩尻'];out=sys.argv[1].rstrip('/');t='arid_island_18_12';o=np.array([16500.,0,9500.]);f=f'{out}/data/tiles/{t}.xml';s=open(f).read();M=meshes(out,s,'sw_roads')
T=np.concatenate([np.asarray(m[1],float) for m in M]);C=np.concatenate([(np.asarray(m[2])[:,0] if np.asarray(m[2]).ndim==3 else np.asarray(m[2]))[:,:3] for m in M]).astype(int)
q0,q1=a-56,a-44;A=np.insert(P.at(q0),1,P.h(q0))-o;B=np.insert(P.at(q1),1,P.h(q1))-o;d=B-A;l=np.linalg.norm(d);u=d/l;N=np.array([-u[2],0,u[0]])/np.hypot(u[0],u[2]);U=np.cross(u,N);U=U if U[1]>0 else -U
PL=[(u,u@A),(-u,-(u@A)-l),(N,N@A-4.6),(-N,-(N@A)-4.6),(U,U@A+.05),(-U,-(U@A)-5.6)]
nn=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);v=np.abs(nn[:,1])/(np.linalg.norm(nn,axis=1)+1e-9);c=(np.abs(C-[104,102,98]).max(1)<4)|((C[:,1]>C[:,0]+5)&(C[:,1]>C[:,2]+8))|(C[:,0]>C[:,2]+22);k=np.ones(len(T),bool);NT=[];NC=[];mn=np.minimum(A,B)-6;mx=np.maximum(A,B)+6
for i in np.where(c&(v<.75)&(T.min(1)<=mx).all(1)&(T.max(1)>=mn).all(1))[0]:
    ins=[T[i][0],T[i][1],T[i][2]]
    for p in PL:
        ins=clip(ins,*p,1)
        if len(ins)<3: break
    if len(ins)<3: continue
    k[i]=0
    for r in subtract(T[i],PL) or []:
        for j in range(1,len(r)-1): NT.append(np.array([r[0],r[j],r[j+1]]));NC.append(C[i])
T=np.concatenate([T[k]]+([np.array(NT)] if NT else []));C=np.concatenate([C[k]]+([np.array(NC)] if NC else []));print('抜いた三角形',(~k).sum())
if (~k).any():
    base=f'meshes/sw_roads/{t}_rw{len(glob.glob(out+"/meshes/sw_roads/"+t+"_rw*.phys"))}';fs=[]
    for j,s0 in enumerate(range(0,len(T),21840)): p=base+(f'_{j}' if j else '')+'.mesh';geo.write_mesh(T[s0:s0+21840],C[s0:s0+21840].astype(np.uint8),out+'/'+p);fs.append(p)
    S_=geo.Soup();S_.P=list(T);S_.C=[(0,0,0)]*len(T);geo.write_phys(S_,out+'/'+base+'.phys');s=re.sub(r'[\t ]*<mesh id="mesh0_\d+"[^>]*>[\s\S]*?</mesh>[\t ]*\r?\n?','',s).replace(M[0][0],fs[0])
    if len(fs)>1: s=re.sub(r'(<mesh id="mesh0"[^>]*>[\s\S]*?</mesh>)',lambda m_:m_[1]+''.join(f'\n\t\t<mesh id="mesh0_{j}" file_name="{p}">\n\t\t\t<transform/>\n\t\t</mesh>' for j,p in enumerate(fs[1:],1)),s,count=1)
    s,n=re.subn(r'file_name="meshes/sw_(?:roads|real)/[^"]*\.phys"',f'file_name="{base}.phys"',s);assert n==1;open(f,'w').write(s)
