# ホームの縁：線路に沿って並べ、線路からの横の距離の出入りを見る。 edge.py <out> [駅の x z]
import sys,re,os;sys.path[:0]=['/home/claude/yk','/home/claude/models'];O=sys.argv[1].rstrip('/')+'/';A=sys.argv[2:];sys.argv=['x']
import numpy as np,dem,json
from dem import center
from scipy.spatial import cKDTree
z=np.load('/tmp/env.npz');Q,D,W=z['Q'],z['D'],z['W'];K=cKDTree(Q[:,[0,2]]);E=json.load(open('/home/claude/coast2/exits.json'));dem.M=O;R=[]
import glob
for f in sorted(glob.glob(O+'meshes/sw_rails/*_swp*_0.mesh')):
    k=tuple(map(int,re.search(r'island_(\d+)_(\d+)',f).groups()));T,C=dem.load(f[len(O):]);v=np.unique((np.asarray(T,float).reshape(-1,3)+[center(*k)[0],0,center(*k)[1]]).round(3),axis=0)
    d,i=K.query(v[:,[0,2]]);h=v[:,1]-Q[i,1];m=(d<2.7)&(h>.5)&(h<1.5)
    if not m.any(): continue
    v,d,i=v[m],d[m],i[m];of=((v-Q[i])[:,[0,2]]*np.c_[-D[i][:,1],D[i][:,0]]).sum(1);al=np.abs(((v-Q[i])[:,[0,2]]*D[i]).sum(1))
    c=v.mean(0);u=np.linalg.svd(v[:,[0,2]]-c[[0,2]])[2][0];s=(v[:,[0,2]]-c[[0,2]])@u;e=min(E,key=lambda e:np.hypot(e['p'][0]-c[0],e['p'][2]-c[2]))
    for t in range(2):
        g=np.where((np.sign((v[:,[0,2]]-c[[0,2]])@[-u[1],u[0]])>0)==bool(t))[0]
        if len(g)<4: continue
        o=g[np.argsort(s[g])];ss,q=np.unique(s[o].round(1),return_inverse=True);dd=np.array([d[o][q==a].min() for a in range(len(ss))]);
        R.append((e['name'],os.path.basename(f)[12:-7],ss,dd,v[o[0]].round(0),v[o[-1]].round(0)))
B=[]
for n,f,ss,dd,a,b in R:
    if len(dd)<4: continue
    for nm,x,y,p in(('始',dd[0],dd[1:5].min(),a),('終',dd[-1],dd[-5:-1].min(),b)): B.append((round(float(y-x),2),round(float(x),2),round(float(y),2),n,f,nm,p.tolist()))
    if A and n==A[0]: print(n,f,[(float(x),round(float(y),2)) for x,y in zip(ss,dd)][:12],'…',[(float(x),round(float(y),2)) for x,y in zip(ss,dd)][-8:])
B.sort(key=lambda b:-b[0]);print('端の出っ張り 5 cm 超',sum(b[0]>.05 for b in B),'/',len(B));[print(b) for b in B[:25]]
