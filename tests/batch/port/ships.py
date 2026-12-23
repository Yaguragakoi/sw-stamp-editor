# 港にとめてある大型船（箱だった）を見つける
import sys,re,numpy as np,collections;sys.path[:0]=['/home/claude/yk','/home/claude/models'];import dem
from scipy.spatial import cKDTree;from scipy.sparse.csgraph import connected_components
from dem import center
PS=[((24,6),'24_6_yoko_0'),((24,6),'25_6_yoko_0'),((4,8),'4_8_osaka_0'),((5,8),'5_8_osaka_0'),((4,9),'4_9_osaka_0'),((5,9),'5_9_osaka_0'),((11,8),'11_9_ngy_0'),((12,8),'12_8_ngy_0'),((4,8),'4_8_kobe_0'),((11,8),'11_8_ngy_0'),((11,8),'11_8_ngy_1'),((19,6),'19_6_shmz_0')]
def col(co): co=np.asarray(co);return (co[:,0] if co.ndim==3 else co)[:,:3].astype(int)
def find():
    R=[]
    for k,p in PS:
        dem.M='/home/claude/mod/';import os
        if not os.path.exists(dem.M+f'meshes/sw_port/arid_island_{p}.mesh'): continue
        t,co=dem.load(f'meshes/sw_port/arid_island_{p}.mesh');t=np.asarray(t,float);co=col(co);c=center(*k);h=(np.abs(t[:,:,1].min(1)+1)<.05)&(t[:,:,1].max(1)>5)&(t[:,:,1].max(1)<14)
        if '-v' in sys.argv: print(p,collections.Counter(map(tuple,co[(co[:,2]>co[:,0]+18)&(t[:,:,1].min(1)<1.)])).most_common(4))
        if not h.any(): continue
        T=t[h];M=T.mean(1)[:,[0,2]];n,l=connected_components(cKDTree(M).sparse_distance_matrix(cKDTree(M),55))
        for i in range(n):
            v=T[l==i].reshape(-1,3);q=v[:,[0,2]]
            if np.ptp(q,0).max()<30: continue
            cc=collections.Counter(map(tuple,co[h][l==i])).most_common(1)[0][0]
            m=q.mean(0);u=np.linalg.svd(q-m)[2][0] if 0 else None;best=None
            for a in np.radians(np.arange(0,90,.5)): e=np.array([np.cos(a),np.sin(a)]);f=np.array([-e[1],e[0]]);A=np.ptp(q@e)*np.ptp(q@f);best=(A,a) if best is None or A<best[0]-1e-3 else best
            a=best[1];e=np.array([np.cos(a),np.sin(a)]);f=np.array([-e[1],e[0]]);e,f=(e,f) if np.ptp(q@e)>np.ptp(q@f) else (f,e);s=[(q@e).min(),(q@e).max()];w=[(q@f).min(),(q@f).max()];cen=e*np.mean(s)+f*np.mean(w)
            pr=T[l==i].mean(1)[:,[0,2]]@e;xs=v[np.abs(v[:,[0,2]]@e-s[1])<1.5][:,[0,2]]@f;xs0=v[np.abs(v[:,[0,2]]@e-s[0])<1.5][:,[0,2]]@f;bow=1 if np.ptp(xs)<np.ptp(xs0) else -1
            R.append(dict(col=[int(x) for x in cc],tile=k,mesh=p,c=(cen+c).tolist(),d=(e*bow).tolist(),L=float(s[1]-s[0]),W=float(w[1]-w[0]),y=[float(v[:,1].min()),float(v[:,1].max())]))
    return R
if __name__=='__main__':
    for r in find(): print({a:(np.round(b,2).tolist() if not isinstance(b,(str,tuple)) else b) for a,b in r.items()})
