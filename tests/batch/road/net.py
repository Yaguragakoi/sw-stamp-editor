# 道路網の線形：東名・名神の本線と、各駅からの一般道。10 m の升目の最短経路 → 折れ点 → 曲線
import sys;sys.path[:0]=['/home/claude/shin','/home/claude/yk','/home/claude/road']
from pl import TM,MS,ll
from base import rails
import numpy as np,json,math,pickle,os,re,glob
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from skimage.graph import MCP_Geometric
import sgen as SG
H=np.load(os.environ.get('HL','/home/claude/road/H_lake.npy'));NZ,NX=H.shape
def idx(p): return int(np.clip(p[1]/10,0,NZ-1)),int(np.clip(p[0]/10,0,NX-1))
rv=np.load('/home/claude/shin/rivers.npz');KA=cKDTree(rv['A'])
zz,xx=np.mgrid[0:NZ,0:NX];C=np.c_[xx.ravel()*10+5,zz.ravel()*10+5]
dr_,ir=KA.query(C,distance_upper_bound=120);RIV=(dr_<np.r_[rv['W'],0][np.minimum(ir,len(rv['W']))]+14).reshape(NZ,NX)
NA=np.isnan(H);h=np.where(NA,-20,H);SEA=(h<.8)&~RIV&~NA
gy,gx=np.gradient(nd.gaussian_filter(h,1),10);SL=np.hypot(gx,gy)
S=rails(os.environ.get('OUT4','/home/claude/out4/'));mid=np.concatenate([S[:,0]*(1-u)+S[:,1]*u for u in np.linspace(0,1,7)])
ds,js=cKDTree(SG.l).query(mid[:,[0,2]]);SHIN=(ds<17)&(np.abs(mid[:,1]-SG.y[js])<1.5)
KC=cKDTree(mid[~SHIN][:,[0,2]]);KSn=cKDTree(SG.l)
def dist(K,r):
    d,i=K.query(C,distance_upper_bound=r);return np.minimum(d,r).reshape(NZ,NX),i.reshape(NZ,NX)
DC,_=dist(KC,40);DS,IS=dist(KSn,40)
SGH=np.r_[SG.y-SG.g,0][np.minimum(IS,len(SG.y))]   # 新幹線のレール − 地面
BL=np.zeros((NZ,NX),bool)
def fill(P,r=0):
    P=np.array(P)
    for p in P: j,i=idx(p);BL[max(0,j-r):j+r+1,max(0,i-r):i+r+1]=1
PZ={p['name']:p for p in json.load(open('/home/claude/road/plaza.json'))}
for p in PZ.values():
    c,d,o=map(np.array,(p['c'],p['d'],p['o']));a=26 if p['b']==46 else 21;fill([c+d*u+o*v for u in np.arange(-a,a+1,4) for v in np.arange(-10,24,4)]);fill([c+d*u+o*v for u in np.arange(-p['b'],p['b']+1,4) for v in np.arange(21,33,4)])
for z in SG.Z: fill([SG.at(q,v)[:2] for q in np.arange(z['a']-10,z['b']+11,5) for v in range(-20,21,5)]);fill([SG.at(q,v)[:2] for q in np.arange(z['za'],z['zb'],5) for v in range(-10,11,5)])
fill([SG.at(q,v)[:2] for q in np.arange(400,830,6) for v in range(-76,-22,6)])
# 港・空港・ホーム
import shore,dem
def port(out=os.environ.get('OUT4','/home/claude/out4/')):
    from ray import meshes
    for f in glob.glob(out+'data/tiles/*.xml')+[g for g in glob.glob('/home/claude/mod/data/tiles/*.xml') if not os.path.exists(out+'data/tiles/'+os.path.basename(g))]:
        m=re.search(r'island_(\d+)_(\d+)\.xml',f)
        if not m: continue
        s=open(f).read();M=meshes(out.rstrip('/'),s,'sw_port|sw_rails');ox,oz=(int(m[1])-2)*1000+500,(int(m[2])-3)*1000+500
        for p,t,c in M:
            if 'sw_rails' in p and '_swp' not in p: continue
            t=np.asarray(t,float)[:,:,[0,2]]+[ox,oz]
            for a in t:
                e=max(np.ptp(a[:,0]),np.ptp(a[:,1]));n=max(1,int(e/7))
                if n==1: fill(a[:1]);continue
                n=min(n,140);u,v=np.meshgrid(np.linspace(0,1,n+1),np.linspace(0,1,n+1));k=u+v<=1.0001;u,v=u[k],v[k];q=a[0]+np.outer(u,a[1]-a[0])+np.outer(v,a[2]-a[0]);j=np.clip((q[:,1]/10).astype(int),0,NZ-1);i=np.clip((q[:,0]/10).astype(int),0,NX-1);BL[j,i]=1
f='/home/claude/road/block.npy'
PORT=np.zeros_like(BL)
if os.path.exists(f): PORT=np.load(f)
else:
    k=BL.copy();BL[:]=0;port();PORT=BL.copy();np.save(f,PORT);BL[:]=k
BL|=nd.binary_dilation(PORT,iterations=1)
# 分岐器のそばは道を通さない（踏切と分岐が重ならないように）
_en=np.round(np.concatenate([S[:,0],S[:,1]])[:,[0,2]],2);_u,_c=np.unique(_en,axis=0,return_counts=True)
for p in _u[_c>=3]: j,i=idx(p);BL[j-2:j+3,i-2:i+3]=1
edge=nd.distance_transform_edt(~NA)*10
land=nd.distance_transform_edt(h<.8)*10   # 海の升から陸までの距離
def cost(kind,road=None):
    e=kind=='exp';c=1+(SL/(.09 if e else .3))**1.4*1.3+np.clip(h,0,200)/(45 if e else 90)
    c=np.where(RIV,3.,c);c=np.where(SEA,np.where(land<(70 if e else 35),9. if e else 4.5,-1),c)
    r1,r2=(18,40) if e else (13,24)
    c=np.where(DC<r2,c+3,c);c=np.where(DC<r1,c+(22 if e else 16),c)
    free=(SGH<-9);und=SGH>7.4
    c=np.where((DS<r2)&~free,c+2.5,c);c=np.where((DS<14)&~free,c+np.where(und,9,40),c)
    c=np.where(BL,-1,c);c=np.where(NA|(edge<(32 if e else 16)),-1,c);return c
def seg(c,a,B):
    """a から B（升目の集まり）まで"""
    m=MCP_Geometric(c);cc,_=m.find_costs([idx(a)] if not isinstance(a,list) else [idx(q) for q in a],[tuple(b) for b in B] if len(B)<400 else None)
    B=np.array(B);v=cc[B[:,0],B[:,1]];k=v.argmin()
    if not np.isfinite(v[k]): raise Exception('道がない')
    return [(i*10+5.,j*10+5.) for j,i in m.traceback(tuple(B[k]))],float(v[k])
import ctypes
_L=ctypes.CDLL('/home/claude/road/gd.so');_HG=np.clip(nd.gaussian_filter(np.where(h<.8,1.5,h),.7),0,None).astype(np.float32)
def segg(c,a,B,g0=.075):
    c=np.ascontiguousarray(c,np.float32);T=np.array([j*NX+i for j,i in B],np.int32);D=np.empty(NZ*NX);P=np.empty(NZ*NX,np.int32);j,i=idx(a);p=lambda x,t:x.ctypes.data_as(ctypes.POINTER(t))
    e=_L.gd(p(c,ctypes.c_float),p(_HG,ctypes.c_float),NZ,NX,int(j*NX+i),p(T,ctypes.c_int),len(T),ctypes.c_double(g0),p(D,ctypes.c_double),p(P,ctypes.c_int))
    if e<0: raise Exception('道がない')
    v=D[e];o=[]
    while e>=0: o.append(((e%NX)*10+5.,(e//NX)*10+5.));e=P[e]
    return o[::-1],float(v)
_P=ctypes.CDLL('/home/claude/road/hp.so')
def hseg(c,p,th,T,g0=.07,R=24.,turn=.35,margin=700.):
    """向き付きの探索。T:[(x,z,角 or None)]。戻り：(点の列 x,z、終わりの角、費用、選んだ T の番号)"""
    c=np.ascontiguousarray(c,np.float32);T=np.array([(t[0],t[1],99. if t[2] is None else t[2]) for t in T],float);A=np.r_[T[:,:2],[p]];x0,z0=np.maximum(0,A.min(0)-margin);x1,z1=np.minimum([NX*10-1,NZ*10-1],A.max(0)+margin);nw,nh=int((x1-x0)/6)+1,int((z1-z0)/6)+1;o=np.empty(3*20000);k=ctypes.c_double();ti=ctypes.c_int();q=lambda x,t:x.ctypes.data_as(ctypes.POINTER(t));D=ctypes.c_double
    n=_P.hs(q(c,ctypes.c_float),q(_HG,ctypes.c_float),NZ,NX,D(x0),D(z0),nw,nh,D(p[0]),D(p[1]),D(th),q(T,D),len(T),D(g0),D(R),D(turn),q(o,D),20000,ctypes.byref(k),ctypes.byref(ti))
    if n<1: raise Exception('道がない')
    o=o[:3*n].reshape(-1,3);return o[:,:2].copy(),float(o[-1,2]),k.value,ti.value
def snap(p,c,r=25):
    j,i=idx(p);best=None
    for dj in range(-r,r+1):
        for di in range(-r,r+1):
            a,b=j+dj,i+di
            if 0<=a<NZ and 0<=b<NX and c[a,b]>0: s=math.hypot(dj,di)+c[a,b]*.7;best=min(best,(s,a,b)) if best else (s,a,b)
    return (best[2]*10+5.,best[1]*10+5.) if best else None
def dp(P,tol):
    P=np.array(P)
    def f(a,b):
        if b<=a+1: return []
        d=P[b]-P[a];L=np.hypot(*d) or 1;e=np.abs((P[a+1:b,0]-P[a,0])*d[1]-(P[a+1:b,1]-P[a,1])*d[0])/L;k=e.argmax()
        return f(a,a+1+k)+[a+1+k]+f(a+1+k,b) if e[k]>tol else []
    return P[[0]+f(0,len(P)-1)+[len(P)-1]]
def curve(P,Rm,step=5.):
    """折れ点に、入るだけ大きな円弧（上限 Rm）を入れる"""
    P=[np.array(p,float) for p in P];Q=[P[0]]
    for p in P[1:-1]:
        if np.hypot(*(p-Q[-1]))>1e-6: Q.append(p)
    Q.append(P[-1]);P=Q;T=[0.]*len(P);R=[0.]*len(P);A=[0.]*len(P)
    for i in range(1,len(P)-1):
        u=P[i]-P[i-1];v=P[i+1]-P[i];A[i]=abs(math.atan2(u[0]*v[1]-u[1]*v[0],u@v))
    L=[np.hypot(*(P[i+1]-P[i])) for i in range(len(P)-1)];w=[math.tan(a/2) for a in A]
    for i in range(1,len(P)-1):
        if A[i]<1e-3: continue
        l1=L[i-1]*(1 if i==1 else w[i]/(w[i]+w[i-1]+1e-9)*.98 if w[i-1]>0 else .98);l2=L[i]*(1 if i==len(P)-2 else w[i]/(w[i]+w[i+1]+1e-9)*.98 if w[i+1]>0 else .98)
        T[i]=min(l1,l2,Rm*w[i]);R[i]=T[i]/w[i]
    out=[P[0]]
    for i in range(1,len(P)-1):
        if T[i]==0: out.append(P[i]);continue
        u=(P[i]-P[i-1])/L[i-1];v=(P[i+1]-P[i])/L[i];a=P[i]-u*T[i];s=1 if u[0]*v[1]-u[1]*v[0]>0 else -1;n=np.array([-u[1],u[0]])*s;c=a+n*R[i];m=max(2,int(math.ceil(A[i]*R[i]/step)))
        for k in range(m+1): t=A[i]*k/m;out.append(c-n*R[i]*math.cos(t)+u*R[i]*math.sin(t))
    out.append(P[-1]);O=np.array(out);O=O[np.r_[True,np.hypot(*np.diff(O,axis=0).T)>.01]];d=np.r_[0,np.cumsum(np.hypot(*np.diff(O,axis=0).T))];q=np.linspace(0,d[-1],max(2,int(round(d[-1]/step))+1))
    return np.c_[np.interp(q,d,O[:,0]),np.interp(q,d,O[:,1])],[r for r in R if r>0]
def expway():
    c=cost('exp');W=[ll(*TM[k]) for k in TM]+[ll(*MS[k]) for k in MS]
    skip={'東名川崎','秦野中井','御殿場','裾野','富士川','由比','日本坂','焼津','牧之原','磐田','浜松','三ヶ日','東名三好','春日井','彦根','大津','京都東','吹田','海老名','岡崎','豊田','袋井'}
    N=[k for k in list(TM)+list(MS)];pts=[(n,snap(w,c)) for n,w in zip(N,W) if n not in skip]
    P=[]
    for (n,a),(m,b) in zip(pts,pts[1:]):
        try: q,v=seg(c,a,[idx(b)])
        except Exception as e: print(n,m,e);continue
        P+=q if not P else q[1:]
    return P,pts
if __name__=='__main__':
    P,pts=expway();I=dp(P,22.);l,R=curve(I,700.);print('長さ',len(l)*5,'折れ点',len(I),'最小半径',sorted(round(r) for r in R)[:12]);pickle.dump((P,I,l,pts),open('exp0.pkl','wb'))
    import ov as O;K=0;O.big=lambda:(H,0)
    q={n+'I':p for n,p in pts if p}
    for f,b in (('a',(18000,24500,2300,5500)),('b',(11000,18500,2300,5000)),('c',(3300,12000,5400,9000))): O.ov(*b,f'{f}.png',w=26,dpi=62,step=500,lines=[(np.array(P),'y-'),(l,'m-')],pts=q)
