# 諏訪湖：湖面 y=0 まで掘り下げた盆地。北と東に鉄道と町のための段（y=31）を残す
from st import *
import shapely
from shapely.geometry import Polygon
from scipy.interpolate import splprep,splev
SW=[(138.055,36.060),(138.066,36.067),(138.082,36.069),(138.098,36.062),(138.111,36.050),(138.112,36.038),(138.098,36.030),(138.080,36.031),(138.066,36.038),(138.055,36.049)]
def sm(P,n=160):
    P=np.r_[P,P[:1]];t,_=splprep(P.T,s=0,per=1);return np.array(splev(np.linspace(0,1,n,endpoint=False),t)).T
P0=np.array([ll(*p) for p in SW]);CE=P0.mean(0);LK=Polygon(CE+(sm(P0)-CE)*.98);shapely.prepare(LK);BD=LK.boundary;shapely.prepare(BD)
TY=31.
LY=77.2   # 湖の底（この上に水の色の板を敷く）
def bowl(p):
    """もとの地形のまま、湖面だけ浅く凹ませる"""
    p=np.asarray(p,float);P=shapely.points(p);d=shapely.distance(BD,P);e=np.where(shapely.contains(LK,P),-d,d);return np.where(e<0,LY,LY+e/2.4),e
if __name__=='__main__':
    print(CE,LK.area,LK.bounds)
    d=np.load('H.npz');H=d['H'].copy();zz,xx=np.mgrid[850:1010,1630:1790];g,e=bowl(np.c_[xx.ravel()*10+5.,zz.ravel()*10+5.]);H[850:1010,1630:1790]=np.fmin(H[850:1010,1630:1790],g.reshape(zz.shape));np.save('H2.npy',H)
    import ov as O;O.big=lambda:(H,0);O.ov(16500,17900,8700,10000,'b.png',w=15,dpi=60,step=100,lines=[(A(E),'m-'),(A(X),'c-')],pts={k:ll(*v) for D in(E,X) for k,v in D.items()},S=[])
