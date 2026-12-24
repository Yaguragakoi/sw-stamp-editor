# 分岐の形の一覧：根元・左右の最初の区間の長さ・開き角・相手の枝までの距離。swgeo.py <out> [k:id …]
import sys;sys.path[:0]=['/home/claude/trk'];from trk import *
def pl(T,n,m,L=60):
    w,_=T.walk(n,m,L,stop=False);P=[T.p[n]]
    for q in w[1:]:
        if np.linalg.norm(T.p[q]-P[-1])>.3: P.append(T.p[q])
    return np.array(P)
def at(P,s): d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];return np.array([np.interp(s,d,P[:,i]) for i in range(3)])
def dist(q,P):
    b=9e9
    for a,c in zip(P[:-1],P[1:]): e=(c-a)[XZ];t=np.clip((q-a)[XZ]@e/(e@e),0,1);b=min(b,np.hypot(*((q-a)[XZ]-e*t)))
    return b
def geo_(T,n):
    N=T.nb(n);D={m:pl(T,n,m) for m in N};u=[(at(D[m],6.)-T.p[n])[XZ] for m in N];u=[x/np.hypot(*x) for x in u];st=min(range(3),key=lambda i:sum(u[i]@u[j] for j in range(3) if j!=i));B=[m for i,m in enumerate(N) if i!=st];f=-u[st];side=lambda m:f[0]*(at(D[m],25)-T.p[n])[2]-f[1]*(at(D[m],25)-T.p[n])[0];B.sort(key=side,reverse=True);l,r=B  # 左＝進行方向に向かって左
    Pl,Pr=D[l],D[r];a=(Pl[1]-Pl[0])[XZ];b=(Pr[1]-Pr[0])[XZ];s=(T.p[n]-T.p[N[st]])[XZ];ang=lambda x,y:np.degrees(np.arctan2(x[0]*y[1]-x[1]*y[0],x@y))
    return dict(n=n,stem=N[st],L=l,R=r,ll=np.hypot(*a),lr=np.hypot(*b),n2=np.hypot(*(Pl[1]-Pr[1])[XZ]),open=abs(ang(a,b)),aL=ang(s,a),aR=ang(s,b),l2r=dist(Pl[1],Pr),r2l=dist(Pr[1],Pl),o8=dist(at(Pl,8),Pr),o4=dist(at(Pl,4),Pr),o15=dist(at(Pl,15),Pr),order=[{N[st]:'S',l:'L',r:'R'}[m] for m in N])
def show(g): return f"{g['n'][0][0]}_{g['n'][0][1]}:{g['n'][1][5:]:>5} 順{''.join(g['order'])} L→{g['L'][1][5:]:>4} {g['ll']:5.2f}m R→{g['R'][1][5:]:>4} {g['lr']:5.2f}m 2点目間{g['n2']:5.2f} 開き{g['open']:5.2f}° 幹→L{g['aL']:+5.2f} 幹→R{g['aR']:+5.2f} L2→R{g['l2r']:.3f} R2→L{g['r2l']:.3f} 開き4/8/15m {g['o4']:.2f}/{g['o8']:.2f}/{g['o15']:.2f}"
if __name__=='__main__':
    T=Trk(sys.argv[1])
    A=sys.argv[2:]
    S=[((int(a.split('_')[0]),int(a.split('_')[1].split(':')[0])),'swt1_'+a.split(':')[1]) for a in A] or [n for n in T.l if len(T.l[n])==3]
    for n in S: print(show(geo_(T,n)))
