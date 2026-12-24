# ホームの縁の「く」の字を数える：縁に沿った辺のうち、線路に対して 1:12 より急に近づく所。 edge2.py <out>
import sys,re,glob;sys.path[:0]=['/home/claude/yk','/home/claude/models'];O=sys.argv[1].rstrip('/')+'/';sys.argv=['x']
import numpy as np,dem,json
from dem import center
from scipy.spatial import cKDTree
z=np.load('/tmp/env.npz');Q,D,W=z['Q'],z['D'],z['W'];K=cKDTree(Q[:,[0,2]]);E=json.load(open('/home/claude/coast2/exits.json'));dem.M=O;B=[];lo=9;G=[]
for f in sorted(glob.glob(O+'meshes/sw_rails/*_swp*_*.mesh')):
    k=tuple(map(int,re.search(r'island_(\d+)_(\d+)',f).groups()));T,C=dem.load(f[len(O):]);T=np.asarray(T,float)+[center(*k)[0],0,center(*k)[1]]
    e=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]);L=np.hypot(*(e[:,1]-e[:,0])[:,[0,2]].T);e=e[(L>1.)&(np.abs(e[:,1,1]-e[:,0,1])<.05)];d0,i0=K.query(e[:,0][:,[0,2]]);d1,i1=K.query(e[:,1][:,[0,2]]);h=e[:,0,1]-Q[i0,1];m=(d0<2.45)&(d1<2.45)&(h>.75)&(h<1.4)
    e,d0,d1,i0,i1=e[m],d0[m],d1[m],i0[m],i1[m];v=(e[:,1]-e[:,0])[:,[0,2]];l=np.hypot(*v.T);al=np.abs((v*D[i0]).sum(1))/np.maximum(l,.1);m=al>.9;sl=(np.abs(d1-d0)/l)[m];c=e[m].mean(1)
    if len(sl): lo=min(lo,d0[m].min(),d1[m].min())
    for j in np.where(sl>1/12)[0]: G.append((round(float(sl[j]),2),round(float(d0[m][j]),2),round(float(d1[m][j]),2),c[j].round(0).tolist(),f[-24:]))
    mids=e[m].mean(1);dm,im=K.query(mids[:,[0,2]]);sd=(((mids-Q[im])[:,[0,2]]*np.c_[-D[im][:,1],D[im][:,0]]).sum(1)>0).astype(int)
    if len(mids): B.append((dm-np.minimum(W[im,sd],2.05)).min())
print('縁の最小',round(float(lo),2),'急な所',len(G),'辺の真ん中の余裕の最小',round(float(min(B)),2))
G.sort(reverse=True)
for g in G[:14]: print(g,min(E,key=lambda e:np.hypot(e['p'][0]-g[3][0],e['p'][2]-g[3][2]))['name'])
