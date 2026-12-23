# メッシュを斜めから描いて一覧に。python3 cat.py out.png mesh1 mesh2 …（rom/meshes からの名前、または絶対パス）
import sys;sys.path.insert(0,'/home/claude/insp');a=sys.argv;sys.argv=['x']
import numpy as np,cv2;from lib import rast;import dem,os
def draw(T,C,yaw=35,pitch=30,S=420):
    T=np.asarray(T,float);n=np.cross(T[:,2]-T[:,0],T[:,1]-T[:,0]);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9;sh=np.clip(.62+.38*(n@np.array([.45,.75,.48])),.25,1.05);y,p=np.radians(yaw),np.radians(90-pitch)
    R=np.array([[np.cos(y),0,np.sin(y)],[0,1,0],[-np.sin(y),0,np.cos(y)]]);P=np.array([[1,0,0],[0,np.cos(p),np.sin(p)],[0,-np.sin(p),np.cos(p)]]);Q=T@R.T@P.T
    q=Q.reshape(-1,3);mn,mx=q.min(0),q.max(0);px=max(mx[0]-mn[0],mx[2]-mn[2])/(S*.94);h,I,k=rast(Q.astype(np.float32),np.clip(np.asarray(C)[:,:3]*sh[:,None],0,255).astype(np.uint8),np.zeros(len(Q),np.uint8),(mn[0]+mx[0])/2-S*px/2,(mn[2]+mx[2])/2-S*px/2,px,S,S);I=I.copy();I[h<-1e8]=(225,232,240);return I[:,::-1].copy()
def load(p):
    dem.M='/home/claude/rom/';T,C=dem.load(p if p.startswith('/') else 'meshes/'+p);C=np.asarray(C);return np.asarray(T,float),(C[:,0] if C.ndim==3 else C)[:,:3]
if __name__=='__main__':
    L=[]
    for m in a[2:]:
        try: T,C=load(m)
        except Exception as e: print(m,e);continue
        q=T.reshape(-1,3);I=draw(T,C);s=f'{os.path.basename(m)[:-5]}';b=f'{q[:,0].min():.0f}..{q[:,0].max():.0f} y{q[:,1].min():.1f}..{q[:,1].max():.1f} z{q[:,2].min():.0f}..{q[:,2].max():.0f} {len(T)}'
        cv2.putText(I,s,(6,16),0,.48,(0,0,160),1,16);cv2.putText(I,b,(6,34),0,.42,(60,0,0),1,16);L.append(I)
    c=5
    while len(L)%c: L.append(np.full_like(L[0],255))
    cv2.imwrite(a[1],np.vstack([np.hstack(L[i:i+c]) for i in range(0,len(L),c)]))
