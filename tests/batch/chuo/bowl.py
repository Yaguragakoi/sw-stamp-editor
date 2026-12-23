# 諏訪湖：湖面 y=0 まで掘り下げた盆地。北と東に鉄道と町のための段（y=31）を残す
from st import *
import shapely
from shapely.geometry import Polygon
from scipy.interpolate import splprep,splev
SW=[(138.055,36.060),(138.066,36.067),(138.082,36.069),(138.098,36.062),(138.111,36.050),(138.112,36.038),(138.098,36.030),(138.080,36.031),(138.066,36.038),(138.055,36.049)]
def sm(P,n=160):
    P=np.r_[P,P[:1]];t,_=splprep(P.T,s=0,per=1);return np.array(splev(np.linspace(0,1,n,endpoint=False),t)).T
P0=np.array([ll(*p) for p in SW]);CE=P0.mean(0);LK=Polygon(CE+(sm(P0)-CE)*1.18);shapely.prepare(LK);BD=LK.boundary;shapely.prepare(BD)
TY=31.
def bowl(p):
    p=np.asarray(p,float);P=shapely.points(p);d=shapely.distance(BD,P);e=np.where(shapely.contains(LK,P),-d,d);a=np.degrees(np.arctan2(p[:,1]-CE[1],p[:,0]-CE[0]))
    # 段の強さ：東南東(-50°)から北西(140°)まで
    w=np.clip((a+75)/25,0,1)*np.clip((165-a)/25,0,1)
    f=np.where(e<0,.9-np.minimum(3.9,-e/9),np.minimum(.9+e/9,.9+28/9)+np.maximum(0,e-28)/1.5);e1=28+(TY-4)*1.5;tw=94*w
    g=np.where(e>e1,TY+np.where(e<e1+tw,0,(e-e1-tw)/1.35),f);return g,e
if __name__=='__main__':
    print(CE,LK.area,LK.bounds)
    d=np.load('H.npz');H=d['H'].copy();zz,xx=np.mgrid[850:1010,1630:1790];g,e=bowl(np.c_[xx.ravel()*10+5.,zz.ravel()*10+5.]);H[850:1010,1630:1790]=np.fmin(H[850:1010,1630:1790],g.reshape(zz.shape));np.save('H2.npy',H)
    import ov as O;O.big=lambda:(H,0);O.ov(16500,17900,8700,10000,'b.png',w=15,dpi=60,step=100,lines=[(A(E),'m-'),(A(X),'c-')],pts={k:ll(*v) for D in(E,X) for k,v in D.items()},S=[])
