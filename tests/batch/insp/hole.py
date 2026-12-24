# 真上から見て、地形も床も無い所（穴）をさがす。 hole.py <out（控えの名前）> → 面積順
import sys;sys.path[:0]=['/home/claude/insp','/home/claude/yk','/home/claude/models'];O=sys.argv[1]
import numpy as np,lib as L;from scipy import ndimage as nd
R=[]
for X,Y in L.tiles(O):
    T,C,K=L.load(O,(X,Y));x0=(X-2)*1000.;z0=(Y-3)*1000.;g=K<=1
    if not g.any(): continue
    n=500;hh=lambda m:np.asarray(L.rast(T[m],C[m],K[m],x0,z0,2.,n,n)[0]);G=hh(g);A=hh(np.ones(len(T),bool))
    bad=(A<-1e8);lab,k=nd.label(bad)
    if not k: continue
    for i,s in enumerate(nd.find_objects(lab),1):
        a=int((lab[s]==i).sum())*4
        if a<40: continue
        j,q=np.where(lab==i);R.append((a,round(x0+q.mean()*2),round(z0+j.mean()*2),X,Y,(s[1].stop-s[1].start)*2,(s[0].stop-s[0].start)*2))
R.sort(reverse=True);print('穴',len(R),'合計 m2',sum(r[0] for r in R))
for r in R[:60]: print(r)
