import sys,pickle;sys.path[:0]=['/home/claude/shin','/home/claude/road'];A=sys.argv[1:];sys.argv=['x']
from shots import make;import numpy as np
P=pickle.load(open('park.pkl','rb'));L=[]
for i,p in enumerate(P):
    if A and str(i) not in A: continue
    a,ez=p['a'],p['ez'];ex=np.array([ez[1],-ez[0]]);e=a-ez*42-ex*30;c=a-ex*8;L.append((f'p{i}',(e[0],p['ay']+30,e[1]),(c[0],p['ay'],c[1])))
make(L)
