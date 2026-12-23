# PA を運転席くらいの高さから見る： 入口・場内・作業台・出口
import sys,pickle;sys.path[:0]=['/home/claude/shin','/home/claude/road'];A=sys.argv[1:];sys.argv=['x']
from shots import make;import numpy as np
P=pickle.load(open('park.pkl','rb'));L=[]
for i,p in enumerate(P):
    if A and p['en'] not in A: continue
    a,ez=np.array(p['a']),p['ez'];y=p['ay'];b=np.array(p['b']);s=np.array(p['s']);u=np.array([-ez[1],ez[0]])
    t=(s-b)/np.hypot(*(s-b));X=p['kind'][:3]=='exp';R=100 if X else 40
    L.append((f'g{i}a',(b[0]+t[0]*14,p['by']+3,b[1]+t[1]*14),(b[0],p['by']+.8,b[1])))
    L.append((f'g{i}b',(a[0]-ez[0]*R-t[0]*6,y+5,a[1]-ez[1]*R-t[1]*6),(a[0],y,a[1])))
    L.append((f'g{i}c',(a[0]+ez[0]*R-t[0]*6,y+5,a[1]+ez[1]*R-t[1]*6),(a[0],y,a[1])))
make(L);print(*[l[0] for l in L])
