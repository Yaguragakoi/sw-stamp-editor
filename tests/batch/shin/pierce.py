# 架線柱（縦の部材）が、ホーム・上屋・フェンス・建物・木・橋に刺さっていないか
import sys;sys.path.insert(0,'/home/claude/yk')
from ray import *;import collections
out=sys.argv[1]
def legs(T):
    # 縦長の三角形の縦の辺を集める
    L={}
    for t in T:
        for i in range(3):
            a,b=t[i],t[(i+1)%3]
            if np.hypot(a[0]-b[0],a[2]-b[2])<.02 and abs(a[1]-b[1])>2.5: L[tuple(np.round([a[0],a[2]],2))]=(min(a[1],b[1]),max(a[1],b[1]))
    return L
F={os.path.basename(f):f for f in glob.glob(out+'/data/tiles/*.xml')};TOT=collections.Counter();BAD=[]
for n in sorted(F):
    s=open(F[n]).read()
    if 'swc_pole_' not in s: continue
    I=re.findall(r'<mesh id="([^"]*)" file_name="(meshes/sw_(?:rails|shin|roads|front|coast|forest|port|town|hw)/[^"]*\.mesh)"[^>]*>\s*<transform([^>]*)/>',s);A=[];B=[];lab=[]
    for i,p,e in I:
        dem.M=out+'/' if os.path.exists(out+'/'+p) else '/home/claude/mod/';t,cc=dem.load(p);t=t.astype(float);t=t@xform(e)[:3,:3]+xform(e)[3,:3] if '"' in e else t;cc=(cc[:,0] if cc.ndim==3 else cc)[:,:3].astype(int)
        if 'sw_roads' in p: t=t[(np.abs(cc[:,0]-cc[:,2])<16)&(cc[:,1]<cc[:,0]+5)]
        if i.startswith('swc_pole_'): A.append(t)
        elif i.startswith('swr_rail'): continue
        else: B.append(t);lab+=[i[:3]+('_plat' if '_plat' in i else '')]*len(t)
    if not A or not B: continue
    S_=np.array(tracks(s));RP_=np.concatenate([S_[:,0]+(S_[:,1]-S_[:,0])*u for u in np.linspace(0,1,6)])
    L=legs(np.concatenate(A));T=np.concatenate(B);lab=np.array(lab);lo,hi=T.min(1),T.max(1);G={}
    for (x,z),(y0,y1) in L.items():
        m=np.where((lo[:,0]<=x)&(hi[:,0]>=x)&(lo[:,2]<=z)&(hi[:,2]>=z)&(hi[:,1]>y0+.1)&(lo[:,1]<y1))[0]
        for i in m:
            a,b,c=T[i];D=(b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
            if abs(D)<1e-7: continue
            u=((b[2]-c[2])*(x-c[0])+(c[0]-b[0])*(z-c[2]))/D;v=((c[2]-a[2])*(x-c[0])+(a[0]-c[0])*(z-c[2]))/D
            if u<-1e-6 or v<-1e-6 or u+v>1+1e-6: continue
            y=u*a[1]+v*b[1]+(1-u-v)*c[1]
            ry=RP_[np.hypot(RP_[:,0]-x,RP_[:,2]-z).argmin(),1]
            if y0+.5<y<y1 and y>ry-.2: G.setdefault((lab[i],round(x),round(z)),[]).append(round(y-y1,1))
    BAD+=[(n[12:-4],k[0],k[1],k[2],max(v)) for k,v in G.items()]
    for k,v in G.items(): TOT[k[0]]+=1
    if G: print(n[12:-4],[(k,sorted(set(v))[:4]) for k,v in list(G.items())[:7]],len(G))
print(TOT)

import json;json.dump([(a,str(b),c,d,float(e)) for a,b,c,d,e in BAD],open('/tmp/bad.json','w'))
