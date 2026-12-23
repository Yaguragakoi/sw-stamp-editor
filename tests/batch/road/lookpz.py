import sys,json;sys.path[:0]=['/home/claude/shin','/home/claude/road'];A=sys.argv[1:];sys.argv=['x']
from shots import make;import numpy as np
P=json.load(open('plaza.json'));L=[];N=[]
for i,p in enumerate(P):
    if A and p['name'] not in A: continue
    c,o,d=[np.array(p[k]) for k in('c','o','d')];e=c+o*62+d*18;a=c+o*14;L.append((f'z{i}',(e[0],p['T']+52,e[1]),(a[0],p['T'],a[1])));N.append((i,p['name'],[round(x) for x in p['c']]))
make(L);print(*[f'z{k[0]}' for k in N]);print(N,file=sys.stderr)
