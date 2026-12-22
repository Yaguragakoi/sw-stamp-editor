import sys;sys.path.insert(0,'/home/claude/yk')
from map1 import *
def fillet(P,step=5):
    """P: [(x,z,R)] -> dense polyline, chainage"""
    out=[np.array(P[0][:2],float)];seg=[]
    A=[np.array(p[:2],float) for p in P]
    cur=A[0]
    for i in range(1,len(A)-1):
        u=A[i]-A[i-1];v=A[i+1]-A[i];lu=np.linalg.norm(u);lv=np.linalg.norm(v);u/=lu;v/=lv
        cr=u[0]*v[1]-u[1]*v[0];th=math.atan2(cr,u@v);R=P[i][2];t=R*math.tan(abs(th)/2)
        s=A[i]-u*t
        if (s-cur)@u< -1: print('  !! tangent overlap at',i,P[i],'short',round((s-cur)@u,1))
        n=np.array([-u[1],u[0]])*np.sign(th);c=s+n*R;L=R*abs(th);k=max(2,int(L/step));out.append(s)
        for j in range(1,k+1):
            a=th*j/k;w=s-c;out.append(c+np.array([w[0]*math.cos(a)-w[1]*math.sin(a),w[0]*math.sin(a)+w[1]*math.cos(a)]))
        cur=out[-1]
    out.append(A[-1]);out=np.array(out);d=np.r_[0,np.cumsum(np.hypot(*np.diff(out,axis=0).T))]
    k=d.searchsorted(np.arange(0,d[-1],step),'right')-1;q=np.arange(0,d[-1],step)
    X=np.interp(np.r_[q,d[-1]],d,out[:,0]);Z=np.interp(np.r_[q,d[-1]],d,out[:,1]);return np.c_[X,Z],np.r_[q,d[-1]]
class Ter:
    def __init__(s,npy,x0,z0,px=5): s.H=np.nan_to_num(np.load(npy),nan=-10);s.x0=x0;s.z0=z0;s.px=px
    def h(s,x,z):
        u=(np.asarray(x)-s.x0)/s.px-.5;v=(np.asarray(z)-s.z0)/s.px-.5;i=np.floor(u).astype(int);j=np.floor(v).astype(int);a=u-i;b=v-j;H=s.H
        return H[j,i]*(1-a)*(1-b)+H[j,i+1]*a*(1-b)+H[j+1,i]*(1-a)*b+H[j+1,i+1]*a*b
def profile(d,g,fix,gmax,smooth=200,base=1.0,lo=None):
    """fix:[(s0,s1,y)] level parts. least squares to ground+base clipped to grade."""
    from scipy.optimize import lsq_linear,minimize
    import scipy.sparse as sp,scipy.optimize as so
    n=len(d);t=np.maximum(g+base,3.5 if lo is None else lo)
    # LP: min |y-t| weighted  s.t. grade, curvature
    from scipy.optimize import linprog
    c=np.r_[np.zeros(n),np.ones(n)];rows=[];b=[]
    I=sp.eye(n);Aub=[sp.hstack([I,-I]),sp.hstack([-I,-I])];bub=[t,-t]
    dd=np.diff(d);D=sp.diags([-1/dd,1/dd],[0,1],shape=(n-1,n)).tocsr();Zr=sp.csr_matrix((n-1,n))
    Aub+= [sp.hstack([D,Zr]),sp.hstack([-D,Zr])];bub+=[np.full(n-1,gmax)]*2
    D2=(D[1:]-D[:-1]);Z2=sp.csr_matrix((n-2,n));cu=5/900.
    Aub+=[sp.hstack([D2,Z2]),sp.hstack([-D2,Z2])];bub+=[np.full(n-2,cu)]*2
    lb=np.full(2*n,-50.);ub=np.full(2*n,400.);lb[n:]=0
    for a,e,y in fix:
        k=(d>=a-.1)&(d<=e+.1);lb[:n][k]=ub[:n][k]=y
    r=linprog(c,A_ub=sp.vstack(Aub).tocsr(),b_ub=np.concatenate(bub),bounds=np.c_[lb,ub],method='highs')
    if r.status: print('LP',r.message);return t
    return r.x[:n]
