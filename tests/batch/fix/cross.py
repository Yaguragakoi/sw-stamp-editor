# 踏切の上で、線路に道路の高欄が、道路に高架の縁石がかかっている所を取りのぞく（長野の国道19号の踏切）
import sys,re,os;O=sys.argv[1].rstrip('/')+'/';sys.path[:0]=['/home/claude/yk','/home/claude/models','/home/claude/shin','/home/claude/road'];sys.argv=['x']
import numpy as np,geo,dem;from scipy.spatial import cKDTree;import base as shb;from shot import E,RO,RM,LO
S=shb.rails(O);R=np.concatenate([S[:,0]*(1-u)+S[:,1]*u for u in np.linspace(0,1,13)])
A=[]
for p in [E]+RO+RM+[LO]:
    q=np.arange(0,p.L,.7);a=p.at(q);A.append(np.c_[a[:,0],p.h(q),a[:,1],np.full(len(q),float(p.W))])
A=np.concatenate(A);P0=(18216.,11870.);R=R[np.hypot(R[:,0]-P0[0],R[:,2]-P0[1])<45];A=A[np.hypot(A[:,0]-P0[0],A[:,2]-P0[1])<45];KR=cKDTree(R[:,[0,2]]);KA=cKDTree(A[:,[0,2]])
t='arid_island_20_14';o=np.array([18500.,0,11500.]);x=open(f'{O}data/tiles/{t}.xml').read()
for f in sorted(set(re.findall(r'file_name="(meshes/sw_(?:hw|roads|coast)/[^"]*\.(?:mesh|phys))"',x))):
    if not os.path.exists(O+f): continue
    if f.endswith('.mesh'): dem.M=O;T,K=dem.load(f);K=np.asarray(K);C=(K[:,0] if K.ndim==3 else K)[:,:3]
    else:
        import struct;b_=open(O+f,'rb').read();o_=8;T=[];ok=True
        for _ in range(struct.unpack_from('<H',b_,6)[0]):
            nv=struct.unpack_from('<H',b_,o_)[0];o_+=2;T.append(np.frombuffer(b_,'<f4',nv*3,o_).reshape(-1,3,3));o_+=nv*12;ni=struct.unpack_from('<H',b_,o_)[0];o_+=2+ni*2;ok&=ni==0
        assert ok and o_==len(b_),(f,ok,o_,len(b_));T=np.concatenate(T);C=None
    T=np.asarray(T,float);n=8;w=np.array([(i,j) for i in range(n+1) for j in range(n+1-i)])/n;B=np.c_[1-w.sum(1),w];Q=np.einsum('kb,tbc->tkc',B,T)+o;s=Q.shape[:2];q=Q.reshape(-1,3);m0=(np.hypot(q[:,0]-P0[0],q[:,2]-P0[1])<30).reshape(s).any(1)
    d,i=KR.query(q[:,[0,2]]);hR=q[:,1]-R[i,1];a=((d<1.55)&(hR>.45)&(hR<4.2)).reshape(s).any(1);d2,k=KA.query(q[:,[0,2]]);hA=q[:,1]-A[k,1];nz=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);nz=np.abs(nz[:,1])/(np.linalg.norm(nz,axis=1)+1e-9)
    a&=(nz<.3)|(hR.reshape(s).min(1)>.4)
    b=((d2<A[k,3]-.35)&(hA>.12)&(hA<3.)&(d>1.2)).reshape(s).any(1);z=m0&(a|b)
    if z.any():
        print(f,int(z.sum()),'線路の上',int((m0&a).sum()),'道路の上',int((m0&b).sum()),np.ptp(T[z].reshape(-1,3),0).round(1))
        if C is not None: geo.write_mesh(T[~z],C[~z].astype(np.uint8),O+f)
        else: V=geo.Soup();V.P=list(T[~z]);V.C=[(0,0,0)]*len(V.P);geo.write_phys(V,O+f)
