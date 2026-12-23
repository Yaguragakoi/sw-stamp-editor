import sys,os,re;sys.path[:0]=['/home/claude/shin','/home/claude/yk','/home/claude/models']
import numpy as np,dem
from sgen import at
import depot as D
FL=D.YD-.35;_o=np.array(at(798.,0)[:2]);_a=(np.array(at(808.,0)[:2])-_o)/10;_b=(np.array(at(798.,10)[:2])-_o)/10
def w(q,v): return _o+_a*(q-798)+_b*v
_c=w(823.,-45.);pad=(*_c,10.5,19.5,float(np.arctan2(_a[1],_a[0])),FL-.3,16.,'cut')
def runway(X,Y):
    """滑走路の板の真下は 0.35 m 下げる（遠くでちらつくため）"""
    from ray import meshes;from scipy import ndimage as nd
    if (X,Y)==(28,7): O='/home/claude/rom';pat=r'mainland_assets';B='/home/claude/rom/'
    elif (X,Y)==(17,5): O='/home/claude/out5';pat=r'sw_port';B='/home/claude/out5/'
    else: return None
    s=next(open(f).read() for f in(f'/home/claude/{b}/data/tiles/arid_island_{X}_{Y}.xml' for b in('out4_r1','mod')) if os.path.exists(f));G=np.full((500,500),np.nan)
    for p,t,c in meshes(O,s,pat,B):
        t=np.asarray(t);n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);ny=np.abs(n[:,1])/(np.linalg.norm(n,axis=1)+1e-9);k=(ny>.97)&(t[:,:,1].max(1)<7.5)
        for q in t[k]:
            a=np.clip(((q.min(0)[[0,2]]+500)/2).astype(int),0,499);b=np.clip(((q.max(0)[[0,2]]+500)/2).astype(int),0,499);xx,zz=np.meshgrid(np.arange(a[0],b[0]+1)*2-499.,np.arange(a[1],b[1]+1)*2-499.);A,B_,C_=q[:,[0,2]];d=(B_[1]-C_[1])*(A[0]-C_[0])+(C_[0]-B_[0])*(A[1]-C_[1])
            if abs(d)<1e-6: continue
            l=((B_[1]-C_[1])*(xx-C_[0])+(C_[0]-B_[0])*(zz-C_[1]))/d;m=((C_[1]-A[1])*(xx-C_[0])+(A[0]-C_[0])*(zz-C_[1]))/d;i=(l>=0)&(m>=0)&(l+m<=1);S=G[a[1]:b[1]+1,a[0]:b[0]+1];h=l*q[0,1]+m*q[1,1]+(1-l-m)*q[2,1];S[i]=np.fmin(np.where(np.isnan(S[i]),1e9,S[i]),h[i])
    if np.isnan(G).all(): print('板なし',X,Y);return None
    k=~np.isnan(G);k=nd.binary_erosion(nd.binary_closing(k,iterations=2),iterations=2);print('滑走路の板',X,Y,int(k.sum()*4),'m²')
    F=np.where(k,np.nan_to_num(G,nan=1e9)-.35,1e9)
    return lambda v:F[np.clip(((v[:,2]+500)/2).astype(int),0,499),np.clip(((v[:,0]+500)/2).astype(int),0,499)]
