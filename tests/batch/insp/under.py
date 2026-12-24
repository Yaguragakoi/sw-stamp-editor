# 線路や道の床の下に、地面が無い所（床だけが宙に浮いて、下が素通し）をさがす。 under.py <out（控えの名前）> [出力 json]
import sys,json;sys.path[:0]=['/home/claude/insp','/home/claude/yk','/home/claude/models'];O=sys.argv[1]
import numpy as np,lib as L;from scipy import ndimage as nd
R=[]
for X,Y in L.tiles(O):
    T,C,K=L.load(O,(X,Y));x0=(X-2)*1000.;z0=(Y-3)*1000.;g=K<=1
    if not g.any(): continue
    T=T[g].copy();C=C[g];K=K[g];n=500;T[:,:,1]*=-1;M=-np.asarray(L.rast(T,C,K,x0,z0,2.,n,n)[0]);M=np.where(M>1e8,np.nan,M)   # いちばん下の面
    # まわり 9 m の低いほうの地面と比べる
    f=np.nan_to_num(M,nan=99.);lo=nd.percentile_filter(f,18,size=11);h=(f-lo>3.)&(f<98)
    # がけではなく「床」：となりの升との段が急に 2.5 m 以上あるふちが、両側にある
    a=np.abs(np.diff(f,axis=0,prepend=f[:1]))>2.2;b=np.abs(np.diff(f,axis=1,prepend=f[:,:1]))>2.2;e=a|b|np.roll(a,-1,0)|np.roll(b,-1,1);h=nd.binary_opening(h|(e&h),iterations=1);lab,k=nd.label(h)
    for i,s in enumerate(nd.find_objects(lab),1):
        m=lab[s]==i;A=int(m.sum())*4
        if A<80: continue
        ee=(e[s]&(m&~nd.binary_erosion(m))).sum()/max(1,(m&~nd.binary_erosion(m)).sum())
        if ee<.45: continue
        j,q=np.where(lab==i);R.append((A,round(x0+q.mean()*2),round(z0+j.mean()*2),X,Y,round(float(np.median(f[lab==i])),1),round(float(np.median(lo[lab==i])),1),round(float(ee),2)))
R.sort(reverse=True);print('床だけの所',len(R),'合計 m2',sum(r[0] for r in R))
for r in R[:70]: print(r)
if len(sys.argv)>2: json.dump(R,open(sys.argv[2],'w'))
