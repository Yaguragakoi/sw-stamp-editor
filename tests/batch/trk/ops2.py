# 浅い分岐を開き直す：枝を、根元から 4.2° で 8 m まっすぐ出してから元の線へ戻す
import sys;sys.path[:0]=['/home/claude/trk'];from trk import *;from chk import chk
O=sys.argv[1];T=Trk(O);T.tag='b';rot=lambda v,a:np.array([v[0]*np.cos(a)-v[1]*np.sin(a),v[0]*np.sin(a)+v[1]*np.cos(a)]);dirn=lambda a,b:(lambda d:d/np.hypot(*d))((T.p[b]-T.p[a])[XZ])
def widen(n,m,L,deg=4.2):
    I,_=T.walk(n,m,L);J=I[1:-1];e=I[-1]
    if e[0]!=n[0] and e in T.tw: pass
    main=[x for x in T.nb(n) if x!=m];d0=dirn(n,m);mb=max(main,key=lambda x:dirn(n,x)@d0);w,_=T.walk(n,mb,12);d1=dirn(n,w[1]);es=T.p[e]
    W2,_=T.walk(n,mb,L);A=np.array([T.p[x] for x in W2]);q=A[np.argmin(np.linalg.norm(A-es,axis=1))];s=np.sign(d1[0]*(es-T.p[n])[2]-d1[1]*(es-T.p[n])[0])
    nxt=[x for x in T.nb(e) if x not in I and x!=T.tw.get(e) and x!=T.tw.get(I[-2])];te=dirn(e,nxt[0]);a=rot(d1,s*np.radians(deg));q8=T.p[n]+np.array([a[0],0,a[1]])*8;q8[1]=T.p[n][1]+(es[1]-T.p[n][1])*8/np.linalg.norm(es-T.p[n])
    P=np.r_[[T.p[n]],curve(q8,a,es,te,8.)];old=np.array([T.p[x] for x in I]);S=np.r_[0,np.cumsum(np.hypot(*np.diff(old[:,XZ],axis=0).T))];g=np.linspace(0,S[-1],60);og=np.stack([np.interp(g,S,old[:,i]) for i in(0,2)],1);S2=np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,XZ],axis=0).T))];g2=np.linspace(0,S2[-1],600);ng=np.stack([np.interp(g2,S2,P[:,i]) for i in(0,2)],1);dv=np.linalg.norm(og[:,None]-ng[None],axis=2).min(1).max()
    P[:,1]=np.interp(S2,S*S2[-1]/S[-1],old[:,1]);print(n,'→',e,'長さ',round(S[-1]),'ずれ最大',round(float(dv),2))
    if not J: T.unlink(n,e)
    else: T.remove(J)
    T.add(P,n,e,a,te)
N=lambda k,i:(k,f'swt1_{i}')
for k,i,j,L in(((20,15),26,104,60),((12,9),245,295,44),((12,9),131,186,48),((25,9),295,302,55),((25,9),253,254,55),((19,12),154,164,60),((15,10),77,93,43),((25,8),73,85,55)): widen(N(k,i),N(k,j),L)
print('順番',T.order());T.save()
