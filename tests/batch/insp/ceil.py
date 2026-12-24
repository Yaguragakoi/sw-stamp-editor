# 線路の上の天井の低い所。 ceil.py <out（控えの名前）> → 高さの順（架線・電柱は除く。当たりの無い線は別）
import sys,json;sys.path[:0]=['/home/claude/insp','/home/claude/yk','/home/claude/models'];O=sys.argv[1];sys.argv=['x']
import numpy as np,re,os;from ray import meshes,tracks;from dem import center;from collections import defaultdict;import lib as L
R=[];B=np.arange(3.,9.01,.25)
for k in L.tiles(O):
    f=next((b+f'/data/tiles/arid_island_{k[0]}_{k[1]}.xml' for b in(O,'/home/claude/mod') if os.path.exists(b+f'/data/tiles/arid_island_{k[0]}_{k[1]}.xml')),None)
    if not f: continue
    s=open(f).read()
    if '<track ' not in s: continue
    o=np.array([center(*k)[0],0,center(*k)[1]]);S=[]
    for a,b in tracks(s):
        d=b-a;l=np.hypot(d[0],d[2])
        for u in np.arange(1,l,3.): p=a+d*u/l+o;S.append((*p,-d[2]/l,d[0]/l))
    if not S: continue
    S=np.array(S);T=[];P=[]
    for p,t,c in meshes(O,s,r'[^"]*'):
        if re.search('_wire|poles|forest|_cat_|tracks_|shadow',p): continue
        T.append(np.asarray(t,float)+o);P+=[p[-20:]]*len(t)
    T=np.concatenate(T).astype(np.float32);P=np.array(P);T2=T.copy();T2[:,:,1]*=-1;b=((k[0]-2)*1000-50,(k[1]-3)*1000-50,(k[0]-1)*1000+50,(k[1]-2)*1000+50);G=L.Grid(T2,b)
    for v in(-1.4,0,1.4):
        q=S[:,[0,2]]+S[:,3:5]*v;h=-G.tops(q,-(S[:,1]+2.));c=h-S[:,1]
        for i in np.where(c<8)[0]: R.append((round(float(c[i]),2),v,*S[i,:3].round(1).tolist(),k))
print('天井あり',len(R));H=np.array([r[0] for r in R]);print('高さの分布',dict(zip(*np.unique(np.floor(H*2)/2,return_counts=True))))
D=defaultdict(list)
for r in R: D[round(r[2]/60),round(r[4]/60)].append(r)
for r in sorted((min(v) for v in D.values()))[:45]: print(r)
