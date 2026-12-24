# 門形の架線柱の片足を外へずらす：stretch(O,k,mesh名の正規表現,残す足(x,z),動かす足(x,z),距離)
import sys;sys.path[:0]=['/home/claude/trk'];from trk import *
def stretch(O,k,rx,A,B,D):
    x=open(f'{O}/data/tiles/arid_island_{k[0]}_{k[1]}.xml').read();o=np.array([center(*k)[0],0,center(*k)[1]]);A=np.array(A,float);B=np.array(B,float);u=B-A;L=np.hypot(*u);u/=L
    for p in sorted(set(re.findall(r'file_name="(meshes/[^"]*)"',x))):
        if not re.search(rx,p) or not p.endswith('.mesh'): continue
        dem.M=O+'/';T,C=dem.load(p);T=np.asarray(T,float);C=np.asarray(C);C=(C[:,0] if C.ndim==3 else C)[:,:3];w=(T+o)[:,:,[0,2]]-A;t=w@u;s=np.abs(w@np.array([-u[1],u[0]]));near=((s<1.2)&(t>-1.5)&(t<L+2.5)).all(1);m=near[:,None]&(t>L-.9)
        if m.any(): T[:,:,0]+=m*u[0]*D;T[:,:,2]+=m*u[1]*D;os.unlink(O+'/'+p);geo.write_mesh(T,C.astype(np.uint8),O+'/'+p);print('  柱',p[-20:],int(m.sum()))
if __name__=='__main__': a=sys.argv;f=list(map(float,a[5:10]));stretch(a[1],(int(a[2]),int(a[3])),a[4],f[:2],f[2:4],f[4])
