# 道路の上・きわに架線柱を立てない印。影響するタイルも出す
import pickle,json,sys,numpy as np;sys.path[:0]=['/home/claude/shin']
from base import rails;from scipy.spatial import cKDTree
import shutil,os
f='/home/claude/shin/nopole.json';b='/home/claude/road/nopole0.json'
if not os.path.exists(b): shutil.copy(f,b)
TUB,PTS=pickle.load(open('/home/claude/road/extra.pkl','rb'));P=np.concatenate([np.array(v) for v in PTS.values()]);S=rails('/home/claude/out4/');m=np.concatenate([S[:,0]*(1-u)+S[:,1]*u for u in np.linspace(0,1,7)])[:,[0,2]]
d,_=cKDTree(m).query(P);Q=P[d<13];Q=np.unique(np.round(Q/1.5)*1.5,axis=0);j=json.load(open(b))+Q.round(1).tolist();json.dump(j,open(f,'w'));t=sorted({(2+int(x//1000),3+int(z//1000)) for x,z in Q});print(len(Q),' '.join(f'{x}_{y}' for x,y in t))
