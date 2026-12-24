import sys,pickle;sys.path[:0]=['/home/claude/shin','/home/claude/road'];A=sys.argv[1:];sys.argv=['x']
from shots import make;import numpy as np
P=pickle.load(open('park.pkl','rb'));L=[]
for i,p in enumerate(P):
    if A and p['en'] not in A: continue
    a,ez=np.array(p['a']),p['ez'];t=np.array(p['s'])-np.array(p['b']);t/=np.hypot(*t);X=p['kind'][:3]=='exp';c=a+t*(26 if X else 12);r=95 if X else 40;e=c-ez*r*.75-t*r*.35;L.append((f'q{i}',(e[0],p['ay']+r*.62,e[1]),(c[0],p['ay'],c[1])))
make(L);print(*[l[0] for l in L])
