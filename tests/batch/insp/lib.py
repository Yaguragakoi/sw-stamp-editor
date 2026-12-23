import sys,os,re,glob;sys.path[:0]=['/home/claude/yk','/home/claude/shin','/home/claude/models'];_a=sys.argv;sys.argv=['x']
import numpy as np,ctypes as ct
from ray import meshes;from dem import center;import shore
sys.argv=_a
L=ct.CDLL('/home/claude/insp/c.so');L.mk.restype=ct.c_void_p;L.mk.argtypes=[ct.c_void_p,ct.c_int]+[ct.c_double]*5;L.fr.argtypes=[ct.c_void_p];L.tops.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_void_p];L.segs.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_void_p]
L.rast.argtypes=[ct.c_void_p]*3+[ct.c_int]+[ct.c_double]*3+[ct.c_int]*2+[ct.c_void_p]*3
KN=['real','roads','coast','hw','front','port','shin','rails','town','forest','air','ship','pt','land','land2'];CD='/tmp/insp_'
def load(out,k,force=False):
    """そのタイルの三角形（世界座標）、色、種類。0,1＝地形"""
    c=CD+os.path.basename(out.rstrip('/'))+f'/{k[0]}_{k[1]}.npz'
    if os.path.exists(c) and not force: d=np.load(c);return d['T'],d['C'],d['K']
    f=next((b+f'/data/tiles/arid_island_{k[0]}_{k[1]}.xml' for b in(out,'/home/claude/mod','/home/claude/rom') if os.path.exists(b+f'/data/tiles/arid_island_{k[0]}_{k[1]}.xml')),None);T=[];C=[];K=[];o=np.array([(k[0]-2)*1000+500.,0,(k[1]-3)*1000+500.])
    if f:
        for p,t,c_ in meshes(out.rstrip('/'),open(f,errors='replace').read(),r'sw_\w+'):
            if '_shadow' in p: continue
            c_=np.asarray(c_);c_=(c_[:,0] if c_.ndim==3 else c_)[:,:3];T.append((np.asarray(t,float)+o).astype(np.float32));C.append(c_.astype(np.uint8));K.append(np.full(len(t),KN.index(p.split('/')[1][3:]),np.uint8))
    r=(np.concatenate(T),np.concatenate(C),np.concatenate(K)) if T else (np.zeros((0,3,3),np.float32),np.zeros((0,3),np.uint8),np.zeros(0,np.uint8))
    os.makedirs(os.path.dirname(c),exist_ok=True);t_=c[:-4]+f'.{os.getpid()}.npz';np.savez(t_,T=r[0],C=r[1],K=r[2]);os.replace(t_,c);return r
P_=lambda a:a.ctypes.data_as(ct.c_void_p)
class Grid:
    def __init__(s,T,b,cell=2.):
        s.T=np.ascontiguousarray(T,np.float32);s.g=L.mk(P_(s.T),len(s.T),b[0],b[1],b[2],b[3],cell)
    def tops(s,P,ymax=1e9): P=np.c_[P,np.broadcast_to(ymax,len(P))].astype(float);P=np.ascontiguousarray(P);o=np.empty(len(P));L.tops(s.g,P_(P),len(P),P_(o));return o
    def segs(s,A,B): P=np.ascontiguousarray(np.c_[A,B],float);o=np.empty(len(P),np.int32);L.segs(s.g,P_(P),len(P),P_(o));return o
    def __del__(s): L.fr(s.g)
def rast(T,C,K,x0,z0,px,W,H):
    h=np.full((H,W),-1e9,np.float32);I=np.zeros((H,W,3),np.uint8);k=np.full((H,W),255,np.uint8);T=np.ascontiguousarray(T,np.float32);C=np.ascontiguousarray(C,np.uint8);K=np.ascontiguousarray(K,np.uint8);L.rast(P_(T),P_(C),P_(K),len(T),x0,z0,px,W,H,P_(h),P_(I),P_(k));return h,I,k
def tiles(out): return sorted({tuple(map(int,re.search(r'island_(\d+)_(\d+)\.xml',f).groups())) for b in(out,'/home/claude/mod','/home/claude/rom') for f in glob.glob(b+'/data/tiles/arid_island_*.xml')})
