# 継ぎ目を斜め上から撮る：look.py x,z[,名前] …
import sys;sys.path[:0]=['/home/claude/shin','/home/claude/road'];A=sys.argv[1:];sys.argv=['x']
from shots import make;import numpy as np;from shot import E,RO,RM,LO
L=[]
for i,a in enumerate(A):
    v=a.split(',');x,z=float(v[0]),float(v[1]);b=min(((np.hypot(*(p.l-[x,z]).T).min(),p) for p in [E]+RO+RM+[LO]),key=lambda t:t[0])[1];j=np.hypot(*(b.l-[x,z]).T).argmin();y=float(b.y[j]);r=float(v[2]) if len(v)>2 else 30;t=np.radians(float(v[3]) if len(v)>3 else 40)
    L.append((f'k{i}',(x+r*np.cos(t),y+r*.62,z+r*np.sin(t)),(x,y,z)))
make(L)
