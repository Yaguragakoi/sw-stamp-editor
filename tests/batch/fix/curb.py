import sys,os,glob,re;os.environ['RT']='T';sys.path[:0]=['/home/claude/shin','/home/claude/yk','/home/claude/models'];sys.argv=['x']
from sgen import *
from scipy.spatial import cKDTree
import geo,dem
o4='/home/claude/out4_r1/';qs=np.arange(0,200,.25);C=np.array([at(q)[:2] for q in qs]);N=np.array([at(q,1)[:2] for q in qs])-C;TT=cKDTree(C);o=np.array([23500.,0,5500.]);n=0
s=open(o4+'data/tiles/arid_island_25_8.xml').read()
for f in set(re.findall(r'file_name="(meshes/sw_roads/[^"]*\.mesh)"',s)):
    dem.M=o4;T,K=dem.load(f);T=np.asarray(T,float);K=np.asarray(K);k3=(K[:,0] if K.ndim==3 else K)[:,:3];W=T+o;p=W.reshape(-1,3)[:,[0,2]];e,i=TT.query(p);v=((p-C[i])*N[i]).sum(1).reshape(-1,3);q=qs[i].reshape(-1,3);h=(W[:,:,1].reshape(-1)-np.interp(qs[i],d,y)).reshape(-1,3)
    m=(e.reshape(-1,3).max(1)<6)&(np.abs(v).min(1)>4.4)&(np.abs(v).max(1)<5.8)&(h.max(1)>-.34)&(h.max(1)<.1)&(q.max(1)<137)&(q.max(1)>6)&(np.abs(k3.astype(int)-[168,168,162]).max(1)<4)
    if m.any(): n+=m.sum();print(f,m.sum(),'q',q[m].min(),q[m].max());geo.write_mesh(T[~m],k3[~m].astype(np.uint8),o4+f)
print('外した縁石',n)
