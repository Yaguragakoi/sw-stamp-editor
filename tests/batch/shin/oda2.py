# 小田原：旧線（sroute0）の高架と線路を外し、新線（sroute）を敷く仕事を作る
import sys,re,os,json;sys.path[:0]=['/home/claude/yk','/home/claude/shin','/home/claude/models'];O='/home/claude/out4_od'
import numpy as np,pickle,glob,geo,dem;from dem import center;from scipy.spatial import cKDTree
import sgen as S
l,d,g,y,*_=pickle.load(open('/home/claude/shin/sroute0.pkl','rb'));T=cKDTree(l);C=np.array(center(22,6),float);A,B=3706.,4266.
f=O+'/data/tiles/arid_island_22_6.xml';s=open(f).read()
VC={(168,168,162),(142,142,136),(104,102,99)};dem.M=O+'/';AL=[]
for p in re.findall(r'file_name="(meshes/sw_roads/arid_island_22_6_rv2(?:_\d+)?\.mesh)"',s)+[]:
    t,c=dem.load(p);t=np.asarray(t,float);c=np.asarray(c);c0=c[:,0] if c.ndim==3 else c;r,i=T.query(t.mean(1)[:,[0,2]]+C);q=d[i]
    k=(r<9)&(q>A)&(q<B)&np.array([tuple(int(v) for v in x[:3]) in VC for x in c0]);print(p,len(t),'外す',k.sum());AL.append(t[~k])
    if k.any(): geo.write_mesh(t[~k],c0[~k],O+'/'+p)
Q=geo.Soup();Q.P=list(np.concatenate(AL));Q.C=[(0,0,0)]*len(Q.P);geo.write_phys(Q,O+'/meshes/sw_roads/arid_island_22_6_rv2.phys')
# 線路の点：窓の中の新幹線を外す
m=re.search(r'<train_tracks>([\s\S]*?)</train_tracks>',s);b=m[1];E=re.findall(r'<track\b[^>]*id="([^"]*)"[^>]*>([\s\S]*?)</track>',b);kill=set()
for i,x in E:
    v=[float((re.search(r'\b'+k+r'="([^"]*)"',x) or [0,0])[1]) for k in('30','31','32')];r,j=T.query([v[0]+C[0],v[2]+C[1]])
    if r<3.6 and abs(v[1]-y[j])<1.2 and A<d[j]<B: kill.add(i)
b=re.sub(r'[\t ]*<track\b[^>]*id="([^"]*)"[^>]*>[\s\S]*?</track>\s*?\n?',lambda k:'' if k[1] in kill else k[0],b)
for i in kill: b=b.replace(f'<link id="{i}"/>','')
s=s[:m.start(1)]+b+s[m.end(1):]
# 旧線のメッシュは relay が作り直すので外す
s=re.sub(r'[\t ]*<(mesh|physics_mesh) id="swtm_(?:mxykklfx|mxyklr41)[^"]*"[\s\S]*?</\1>[\t ]*\r?\n?','',s);open(f,'w').write(s);print('点を外した',len(kill))
z=next(k for k in S.Z if k['n']=='小田原');qa=float(np.interp(0,[0,1],[0,1]));near=lambda p:float(S.d[np.argmin(np.hypot(*(S.l-p).T))])
QA=near(l[np.searchsorted(d,A)])+4;QB=near(l[np.searchsorted(d,B)])-4;print(QA,z['za'],z['zb'],QB)
J=[('plain',QA,float(z['za'])),('st',z),('plain',float(z['zb']),QB)];o=[]
for j in J: o+=[k for k in S.ops([j])]
json.dump(o,open('/tmp/oda.json','w'),ensure_ascii=False,default=float)
