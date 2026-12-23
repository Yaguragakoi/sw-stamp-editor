import numpy as np
def raster(T,N,mx=False):
    """T:(n,3,3) x,z（升目の座標）,y → N×N（いちばん高い面。mx=True は縦の面も線で塗る）"""
    G=np.full((N,N),np.nan);lo=T[:,:,:2].min(1);hi=T[:,:,:2].max(1);k=(hi>=0).all(1)&(lo<N).all(1)
    for t,a,b in zip(T[k],lo[k],hi[k]):
        i0,j0=np.maximum(np.floor(a).astype(int),0);i1,j1=np.minimum(np.floor(b).astype(int),N-1);A,B,C=t[:,:2];d=(B[1]-C[1])*(A[0]-C[0])+(C[0]-B[0])*(A[1]-C[1]);S=G[j0:j1+1,i0:i1+1]
        if abs(d)<.3 or (i1-i0<2 and j1-j0<2):
            if mx:
                m=max(1,int(max(b-a)*1.5))
                for u in np.linspace(0,1,m+1):
                    for P,Q in((t[0],t[1]),(t[1],t[2]),(t[2],t[0])): q=P+(Q-P)*u;i,j=int(q[0]),int(q[1]);(0<=i<N and 0<=j<N) and G.__setitem__((j,i),np.fmax(G[j,i],t[:,2].max()))
            continue
        xx,zz=np.meshgrid(np.arange(i0,i1+1)+.5,np.arange(j0,j1+1)+.5);l=((B[1]-C[1])*(xx-C[0])+(C[0]-B[0])*(zz-C[1]))/d;m=((C[1]-A[1])*(xx-C[0])+(A[0]-C[0])*(zz-C[1]))/d;i=(l>=-1e-6)&(m>=-1e-6)&(l+m<=1+1e-6);h=l*t[0,2]+m*t[1,2]+(1-l-m)*t[2,2];S[i]=np.fmax(S[i],h[i])
    return G
