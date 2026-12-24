# 横浜の港の床のまわりにあった、昔の草のすりつけ（色 112,124,88）を取り除く。地形が床の高さまで来たので要らない。 fringe.py <out5>
import sys,os,re;sys.path[:0]=['/home/claude/yk','/home/claude/models','/home/claude/fix'];O=sys.argv[1].rstrip('/')+'/';sys.argv=['x']
import numpy as np,geo,dem
from scipy.spatial import cKDTree
import struct
def rphys(p):
    b=open(p,'rb').read();n=struct.unpack('<H',b[6:8])[0];q=8;L=[]
    for _ in range(n): m=struct.unpack('<H',b[q:q+2])[0];q+=2;L.append(np.frombuffer(b,'<f4',m*3,q).reshape(-1,3,3).copy());q+=m*12+2
    return L
def wphys(L,p):
    b=bytearray(b'phys')+struct.pack('<HH',2,len(L))
    for c in L: b+=struct.pack('<H',len(c)*3)+c.astype('<f4').tobytes()+struct.pack('<H',0)
    open(p,'wb').write(bytes(b))
for k in('24_6','25_6','24_7','25_7'):
    p=f'meshes/sw_port/arid_island_{k}_yoko_0.mesh';B=next(b for b in(O,'/home/claude/mod/') if os.path.exists(b+p));dem.M=B;T,C=dem.load(p);T=np.asarray(T,float);C=np.asarray(C);C=(C[:,0] if C.ndim==3 else C)[:,:3];x=np.abs(C.astype(int)-[112,124,88]).max(1)<4
    os.makedirs(O+'meshes/sw_port',exist_ok=True);R=T[x]
    if not len(R): print(k,'なし');continue
    q=p.replace('_0.mesh','_phys.phys');B=next(b for b in(O,'/home/claude/mod/') if os.path.exists(b+q));L=rphys(B+q);n0=sum(map(len,L));N=[]
    a,b,c=R[:,0],R[:,1],R[:,2];d=(b[:,2]-c[:,2])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,2]-c[:,2]);K=cKDTree(R.mean(1)[:,[0,2]])
    for t in L:
        m=t.mean(1);keep=np.ones(len(t),bool)
        for i,I in enumerate(K.query_ball_point(m[:,[0,2]],9.)):
            for j in I:
                if abs(d[j])<1e-6: continue
                l1=((b[j,2]-c[j,2])*(m[i,0]-c[j,0])+(c[j,0]-b[j,0])*(m[i,2]-c[j,2]))/d[j];l2=((c[j,2]-a[j,2])*(m[i,0]-c[j,0])+(a[j,0]-c[j,0])*(m[i,2]-c[j,2]))/d[j]
                if l1>-.01 and l2>-.01 and l1+l2<1.01 and abs(l1*a[j,1]+l2*b[j,1]+(1-l1-l2)*c[j,1]-m[i,1])<.12: keep[i]=False;break
        if keep.any(): N.append(t[keep])
    geo.write_mesh(T[~x],C[~x].astype(np.uint8),O+p);wphys(N,O+q);print(k,'見た目',int(x.sum()),'当たり',n0-sum(map(len,N)))
