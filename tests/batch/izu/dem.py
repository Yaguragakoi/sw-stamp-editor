import struct,re,os,glob,numpy as np
M='/home/claude/mod/'
def center(X,Y): return (X-2)*1000+500,(Y-3)*1000+500
def terr_ref(X,Y):
    f=f'{M}data/tiles/arid_island_{X}_{Y}.xml'
    if os.path.exists(f):
        r=[x for x in re.findall(r'file_name="(meshes/sw_r(?:eal|oads)/[^"]*\.mesh)"',open(f).read()) if '_shadow' not in x]
        if r: return r
    p=f'meshes/sw_real/arid_island_{X}_{Y}.mesh'
    return [p] if os.path.exists(M+p) else []
def load(p):
    b=open(M+p,'rb').read();nv=struct.unpack_from('<H',b,8)[0];a=np.frombuffer(b,np.uint8,nv*28,14).reshape(nv,28)
    pos=a[:,:12].copy().view('<f4').astype(float);col=a[:,12:15];o=14+nv*28;ni=struct.unpack_from('<I',b,o)[0];idx=np.frombuffer(b,'<u2',ni,o+4)
    return pos[idx].reshape(-1,3,3),col[idx].reshape(-1,3,3)
def dem(x0,x1,z0,z1,px=5):
    nx,nz=int((x1-x0)/px),int((z1-z0)/px);H=np.full((nz,nx),np.nan);C=np.zeros((nz,nx,3),np.uint8)
    for X in range(2+int(x0//1000),3+int((x1-1)//1000)):
        for Y in range(3+int(z0//1000),4+int((z1-1)//1000)):
            for p in terr_ref(X,Y):
                T,K=load(p);ox,oz=center(X,Y);T=T+[ox,0,oz]
                m=(T[:,:,0].max(1)>x0)&(T[:,:,0].min(1)<x1)&(T[:,:,2].max(1)>z0)&(T[:,:,2].min(1)<z1)
                for t,c in zip(T[m],K[m].mean(1)):
                    i0=max(0,int((t[:,0].min()-x0)/px));i1=min(nx-1,int((t[:,0].max()-x0)/px));j0=max(0,int((t[:,2].min()-z0)/px));j1=min(nz-1,int((t[:,2].max()-z0)/px))
                    if i1<i0 or j1<j0: continue
                    a,b,cc=t;d=(b[2]-cc[2])*(a[0]-cc[0])+(cc[0]-b[0])*(a[2]-cc[2])
                    if abs(d)<1e-6: continue
                    XX,ZZ=np.meshgrid(x0+(np.arange(i0,i1+1)+.5)*px,z0+(np.arange(j0,j1+1)+.5)*px)
                    l1=((b[2]-cc[2])*(XX-cc[0])+(cc[0]-b[0])*(ZZ-cc[2]))/d;l2=((cc[2]-a[2])*(XX-cc[0])+(a[0]-cc[0])*(ZZ-cc[2]))/d;l3=1-l1-l2
                    k=(l1>=-1e-6)&(l2>=-1e-6)&(l3>=-1e-6);y=l1*a[1]+l2*b[1]+l3*cc[1];S=H[j0:j1+1,i0:i1+1];u=k&~(S>y);S[u]=y[u];C[j0:j1+1,i0:i1+1][u]=c
    return H,C
def rails():
    out={}
    for f in glob.glob(M+'data/tiles/*.xml'):
        m=re.search(r'arid_island_(\d+)_(\d+)\.xml',f)
        if not m: continue
        ox,oz=center(int(m[1]),int(m[2]));s=open(f).read();t=re.search(r'<train_tracks>([\s\S]*?)</train_tracks>',s)
        if not t: continue
        P={};Lk=[]
        for e in re.finditer(r'<track\b([^>]*?)(/>|>([\s\S]*?)</track>)',t[1]):
            i=re.search(r'\bid="([^"]*)"',e[1])[1];b=e[3] or '';g=lambda k:float((re.search(r'\b'+k+r'="([^"]*)"',b) or [0,0])[1])
            P[i]=(ox+g('30'),g('31'),oz+g('32'));Lk+=[(i,x) for x in re.findall(r'<link\b[^>]*id="([^"]*)"',b)]
        out[f'{m[1]}_{m[2]}']=(P,Lk,s)
    return out
