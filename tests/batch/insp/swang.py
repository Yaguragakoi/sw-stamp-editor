# 分岐の開き（8 m 先の離れ）と、線路の折れ。 swang.py <out>
import sys;sys.path[:0]=['/home/claude/insp'];import graph,numpy as np
N=graph.load(sys.argv[1]);G=[];K=[]
def w(k,a,L):
    q,r=k,a;P=[N[k][0],N[r][0]];s=np.hypot(*(P[1]-P[0])[[0,2]])
    while s<L:
        f=[x for x in N[r][1] if x!=q]
        if not f: break
        v=N[r][0]-N[q][0];f=max(f,key=lambda x:(N[x][0]-N[r][0])@v/np.linalg.norm(N[x][0]-N[r][0]));q,r=r,f;P.append(N[r][0]);s+=np.hypot(*(P[-1]-P[-2])[[0,2]])
    P=np.array(P)[:,[0,2]];S=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];return np.array([np.interp(L,S,P[:,m]) for m in(0,1)])
for k,(p,l) in N.items():
    assert np.isfinite(p).all(),k
    u=[(N[a][0]-p)[[0,2]] for a in l];u=[x/np.hypot(*x) for x in u]
    for i in range(len(l)):
        for j in range(i):
            if u[i]@u[j]>.7: G.append((np.hypot(*(w(k,l[i],8)-w(k,l[j],8))),k,p.round(0).tolist()))
            else: K.append((180-np.degrees(np.arccos(np.clip(u[i]@u[j],-1,1))),k,p.round(0).tolist()))
g=np.array([x[0] for x in G]);print('分岐',len(g),'8m先',np.percentile(g,[0,2,10,50]).round(2));[print(' 浅い',round(x[0],2),x[1:]) for x in sorted(G,key=lambda x:x[0])[:8] if x[0]<.4]
q=np.array([x[0] for x in K]);print('折れ',np.percentile(q,[50,99,99.9,100]).round(1),[(round(x[0],1),x[1],x[2]) for x in sorted(K,key=lambda x:-x[0])[:6]])
