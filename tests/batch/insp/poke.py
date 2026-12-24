# 空港・港の床から地形が突き出ている所を探す（2 m の格子で、床の高さ＜地形の高さ）。 poke.py <out> [air|port]
import sys;sys.path[:0]=['/home/claude/yk','/home/claude/models']
import dem,numpy as np,re,glob,os
from scipy import ndimage as nd
O=sys.argv[1].rstrip('/')+'/';K=sys.argv[2] if len(sys.argv)>2 else 'air';S=2.
def load(p):
    B=next((x for x in(O,'/home/claude/mod/') if os.path.exists(x+p)),None)
    if not B: return None
    dem.M=B;T,C=dem.load(p);C=np.asarray(C);return np.asarray(T,float),(C[:,0] if C.ndim==3 else C)[:,:3]
def rast(H,T,x0,z0,hi=True):
    for t in T:
        a=t[:,[0,2]];l=np.ceil((a.min(0)-[x0,z0])/S).astype(int);h=np.floor((a.max(0)-[x0,z0])/S).astype(int);l=np.maximum(l,0);h=np.minimum(h,[H.shape[1]-1,H.shape[0]-1])
        if (h<l).any(): continue
        X,Z=np.meshgrid(x0+np.arange(l[0],h[0]+1)*S,z0+np.arange(l[1],h[1]+1)*S);d=(a[1]-a[0])[0]*(a[2]-a[0])[1]-(a[2]-a[0])[0]*(a[1]-a[0])[1]
        if abs(d)<1e-6: continue
        u=((X-a[0,0])*(a[2]-a[0])[1]-(Z-a[0,1])*(a[2]-a[0])[0])/d;v=((Z-a[0,1])*(a[1]-a[0])[0]-(X-a[0,0])*(a[1]-a[0])[1])/d;k=(u>=-1e-4)&(v>=-1e-4)&(u+v<=1.0001);y=t[0,1]+u*(t[1,1]-t[0,1])+v*(t[2,1]-t[0,1]);w=H[l[1]:h[1]+1,l[0]:h[0]+1];w[k]=np.fmax(w[k],y[k])
if __name__=='__main__':
    X0,Z0=0.,0.;F=np.full((8000//2+1,28000//2+1),np.nan,'f4');G=F.copy()
    tl={}
    for f in glob.glob(O+'data/tiles/arid_island_*_*.xml'):
        n=os.path.basename(f)[:-4]
        if n.endswith('_instances'): continue
        a,b=map(int,n.split('_')[-2:]);c=np.array([(a-2)*1000+500,0,(b-3)*1000+500.]);ms=re.findall(r'<mesh [^>]*file_name="(meshes/sw_[^"]*)"',open(f).read())
        fl=[m for m in ms if '/sw_'+K in m];tl[n]=(c,[m for m in ms if '_be' in m or '/sw_real/' in m])
        for m in fl:
            q=load(m)
            if q is None: continue
            T,C=q;nn=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);A=np.linalg.norm(nn,axis=1);k=(np.abs(nn[:,1])>.985*A)&(A>12)&(T[:,:,1].max(1)<8);rast(F,T[k]+c,X0,Z0)
    z=np.where(np.isfinite(F).any(1))[0];
    for n,(c,ms) in tl.items():
        i0=int((c[0]-520)/S),int((c[2]-520)/S);sub=F[max(0,i0[1]):i0[1]+520,max(0,i0[0]):i0[0]+520]
        if not sub.size or not np.isfinite(sub).any(): continue
        for m in ms:
            q=load(m)
            if q: rast(G,q[0]+c,X0,Z0)
    bad=(G>F+.02);L,k=nd.label(bad,np.ones((3,3)));R=[]
    for i,s in enumerate(nd.find_objects(L)):
        m=L[s]==i+1
        if m.sum()>=3: R.append((int(m.sum()*4),round(X0+s[1].start*2),round(X0+s[1].stop*2),round(Z0+s[0].start*2),round(Z0+s[0].stop*2),round(float((G-F)[s][m].max()),2),round(float(F[s][m].min()),2)))
    R.sort(reverse=True);print(len(R),'m2, x0,x1,z0,z1, 最大の突き出し, 床');[print(r) for r in R[:40]]
