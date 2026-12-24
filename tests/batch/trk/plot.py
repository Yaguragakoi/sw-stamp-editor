# plot.py out.png x0 x1 z0 z1 …（複数枠）
import sys,pickle,numpy as np;import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
G=pickle.load(open('/tmp/G.pkl','rb'));o=sys.argv[1];B=np.array(sys.argv[2:],float).reshape(-1,4);n=len(B);c=min(n,3);r=-(-n//c);f,ax=plt.subplots(r,c,figsize=(9*c,8.6*r),squeeze=False)
from matplotlib.collections import LineCollection
S=[];C=[]
for k,(p,l) in G.items():
    for m in l:
        if m in G and k<m: S.append([(p[0],p[2]),(G[m][0][0],G[m][0][2])]);C.append(p[1])
S=np.array(S);C=np.array(C)
for a,b in zip(ax.ravel(),B):
    m=((S[:,:,0]>b[0]-20)&(S[:,:,0]<b[1]+20)&(S[:,:,1]>b[2]-20)&(S[:,:,1]<b[3]+20)).any(1);a.add_collection(LineCollection(S[m],array=C[m],cmap='turbo',lw=1.4))
    for k,(p,l) in G.items():
        if b[0]<p[0]<b[1] and b[2]<p[2]<b[3] and len(l)!=2: a.plot(p[0],p[2],'ro' if len(l)==3 else 'kx',ms=4);a.text(p[0],p[2],f'{k[0][0]}_{k[0][1]}:{k[1][5:]} ({p[1]:.0f})',fontsize=8,color='r' if len(l)==3 else 'k',clip_on=True)
    a.set_xlim(b[0],b[1]);a.set_ylim(b[2],b[3]);a.set_aspect('equal');a.grid(alpha=.35)
plt.tight_layout();plt.savefig(o,dpi=62)
