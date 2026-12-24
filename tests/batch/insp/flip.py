# 裏返った面（上から見えない地形・道）をさがす。 flip.py <out（控えの名前）>
import sys;sys.path[:0]=['/home/claude/insp','/home/claude/yk','/home/claude/models'];O=sys.argv[1]
import numpy as np,lib as L;from scipy import ndimage as nd
R=[]
for X,Y in L.tiles(O):
    T,C,K=L.load(O,(X,Y));x0=(X-2)*1000.;z0=(Y-3)*1000.;g=K<=1
    if not g.any(): continue
    T=T[g];C=C[g];K=K[g];u=np.cross(T[:,2]-T[:,0],T[:,1]-T[:,0])[:,1]   # ＋が上向き
    f=np.zeros((500,500),bool)
    H=np.asarray(L.rast(T[u>0],C[u>0],K[u>0],x0,z0,2.,500,500)[0]);D=np.asarray(L.rast(T[u<0],C[u<0],K[u<0],x0,z0,2.,500,500)[0]) if (u<0).any() else np.full((500,500),-1e9);b=(D>-1e8)&(H<-1e8);lab,k=nd.label(b)
    for i,s in enumerate(nd.find_objects(lab),1):
        m=lab[s]==i;a=int(m.sum())*4
        if a>=60: j,q=np.where(lab==i);R.append((a,round(x0+q.mean()*2),round(z0+j.mean()*2),X,Y,(s[1].stop-s[1].start)*2,(s[0].stop-s[0].start)*2,round(float(D[s][m].mean()),1)))
R.sort(reverse=True);print('裏返り',len(R),'合計 m2',sum(r[0] for r in R))
for r in R[:50]: print(r)
