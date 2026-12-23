# 平面図：plan.py x0 x1 z0 z1 out
import sys;x0,x1,z0,z1=map(float,sys.argv[1:5]);o=sys.argv[5];sys.argv=['x']
sys.path[:0]=['/home/claude/yk','/home/claude/shin'];import numpy as np,json,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from shot import E,RO,RM;from quality import graph;import sgen as S
import os;H=np.load('H_lake.npy');A,G=graph(os.environ.get('O4','/home/claude/out4'))
w=14;f,a=plt.subplots(figsize=(w,w*(z1-z0)/(x1-x0)));a.imshow(H[int(z0/10):int(z1/10),int(x0/10):int(x1/10)],origin='lower',extent=(x0,x1,z0,z1),cmap='terrain',vmin=-5,vmax=60,alpha=.6)
for p in [E]+RM: a.plot(*p.l.T,'m-',lw=2 if p.kind=='exp' else 1)
for p in RO: a.plot(*p.l.T,'k-',lw=1.4);j=len(p.l)//2;x0<p.l[j,0]<x1 and z0<p.l[j,1]<z1 and a.text(*p.l[j],p.name,fontsize=7,family='Noto Sans CJK JP')
for i,k in G.items():
    for j in k:
        if i<j and x0-20<A[i,0]<x1+20 and z0-20<A[i,2]<z1+20: a.plot([A[i,0],A[j,0]],[A[i,2],A[j,2]],'r-',lw=.8)
a.plot(*S.l.T,'b--',lw=.8)
for p in json.load(open('plaza.json')):
    c,d,v=[np.array(p[k]) for k in('c','d','o')];q=np.array([c+d*s*p['b']+v*t for s,t in((-1,0),(1,0),(1,33),(-1,33),(-1,0))]);a.plot(*q.T,'g-')
a.set_xlim(x0,x1);a.set_ylim(z0,z1);a.set_xticks(np.arange(x0,x1+1,50));a.set_yticks(np.arange(z0,z1+1,50));a.tick_params(labelsize=7);a.grid(alpha=.3);plt.tight_layout();plt.savefig(o,dpi=75)
