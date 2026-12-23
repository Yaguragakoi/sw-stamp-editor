import numpy as np,math
def pline(PI,step=4.):
    """折れ点(x,z,半径) → 等間隔の点。半径が入らない所は縮める"""
    P=[np.array(p[:2],float) for p in PI];n=len(P);R=[p[2] if len(p)>2 else 0 for p in PI];A=[0]*n;L=[np.hypot(*(P[i+1]-P[i])) for i in range(n-1)]
    for i in range(1,n-1): u=P[i]-P[i-1];v=P[i+1]-P[i];A[i]=abs(math.atan2(u[0]*v[1]-u[1]*v[0],u@v))
    T=[R[i]*math.tan(A[i]/2) for i in range(n)]
    for it in range(6):
        for i in range(n-1):
            s=T[i]+T[i+1]
            if s>L[i]*.985: k=L[i]*.985/s;T[i]*=k;T[i+1]*=k
    out=[P[0]]
    for i in range(1,n-1):
        if A[i]<1e-4: continue
        r=T[i]/math.tan(A[i]/2);u=(P[i]-P[i-1])/L[i-1];v=(P[i+1]-P[i])/L[i];s=1 if u[0]*v[1]-u[1]*v[0]>0 else -1;m=np.array([-u[1],u[0]])*s;a=P[i]-u*T[i];c=a+m*r;N=max(2,int(A[i]*r/2)+1)
        for k in range(N+1): t=A[i]*k/N;out.append(c-m*r*math.cos(t)+u*r*math.sin(t))
    out.append(P[-1]);O=np.array(out);O=O[np.r_[True,np.hypot(*np.diff(O,axis=0).T)>.01]];d=np.r_[0,np.cumsum(np.hypot(*np.diff(O,axis=0).T))];q=np.linspace(0,d[-1],max(2,int(round(d[-1]/step))+1));return np.c_[np.interp(q,d,O[:,0]),np.interp(q,d,O[:,1])]
