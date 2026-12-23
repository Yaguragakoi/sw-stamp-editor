import sys;sys.path[:0]=['/home/claude/yk'];a=sys.argv;sys.argv=['x']
from quality import graph;import numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
import cv2
out,x0,x1,z0,z1,f=a[1],*map(float,a[2:6]),a[6]
A,G=graph(out);T=cv2.imread('/tmp/top.png')[...,::-1];h=T.shape[0]
fig=plt.figure(figsize=(18,18*(z1-z0)/(x1-x0)+.3));ax=fig.add_axes([.03,.03,.96,.96]);ax.imshow(T[h-int(z1/2):h-int(z0/2),int(x0/2):int(x1/2)],extent=(x0,x1,z0,z1),alpha=.6)
for i,k in G.items():
    p=A[i]
    if not(x0<p[0]<x1 and z0<p[2]<z1): continue
    for j in k:
        if i<j: ax.plot([p[0],A[j][0]],[p[2],A[j][2]],c=plt.cm.jet(min(1,(p[1])/14)),lw=1.1)
    if len(k)>2: ax.plot(p[0],p[2],'wo',ms=4,mec='k')
    if len(k)==1: ax.plot(p[0],p[2],'rs',ms=5);ax.text(p[0],p[2],f'{p[0]:.0f},{p[1]:.1f},{p[2]:.0f}',fontsize=7)
ax.set_xlim(x0,x1);ax.set_ylim(z0,z1);ax.grid(alpha=.3);fig.savefig(f,dpi=70)
