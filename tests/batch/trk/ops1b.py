# 名古屋港の帰りの渡り線と、東京車庫の入口（複線どうしの合流：左の線は左へ、右の線は右へ。左の線は右の線を平面で横切る）
import sys;sys.path[:0]=['/home/claude/trk'];s_=open('/home/claude/trk/ops1.py').read();exec(s_[:s_.index('# 2. 東京車庫の入口')].replace("sys.argv[1]","sys.argv[1]"))
import json
k,k2=(25,8),(26,8);n=lambda k,i:(k,f'swt1_{i}')
def tr(a,b,L): W,_=T.walk(a,b,L);return W
Cw=tr(n(k,104),n(k,282),40)
def full(a,b,L):   # 三叉の節を通り抜けて、まっすぐな方へ
    W=[a,b];s=0
    while s<L:
        nb=[m for m in T.nb(W[-1]) if m not in W and m!=T.tw.get(W[-2])]
        if not nb: break
        d=dirn(W[-2],W[-1]);m=max(nb,key=lambda m:dirn(W[-1],m)@d);s+=np.hypot(*(T.p[m]-T.p[W[-1]])[XZ]);W.append(m)
    return W
rm=[n(k,i) for i in range(597,607) if i not in(598,599)];rm=[m for m in rm if m in T.p]+[n(k2,i) for i in range(114,121)]+[n(k2,i) for i in range(219,227)];rm=[m for m in rm if m in T.p]
C=full(n(k,104),n(k,282),40);C=[n(k,104),n(k,282),n(k,283),n(k,284),n(k,596),n(k,598),n(k,599)];
A=[n(k,i) for i in(106,40,39,38,37,36,35,34)]
def cut(W,d):
    dd=np.r_[0,np.cumsum([np.hypot(*(T.p[b]-T.p[a])[XZ]) for a,b in zip(W,W[1:])])];i=int(np.searchsorted(dd,d))
    if abs(dd[i]-d)<1.: return W[i],dirn(W[i],W[i+1])
    return T.split(W[i-1],W[i],(d-dd[i-1])/(dd[i]-dd[i-1])),dirn(W[i-1],W[i])
def path(S,d0,e,nx,kick=3.6):
    te=dirn(e,nx);a=rot(d0,-np.radians(kick));q=T.p[S]+np.array([a[0],0,a[1]])*8;return np.r_[[T.p[S]],curve(q,rot(a,-np.radians(.3)),T.p[e],te,4.)],a,te
SC,dc=cut(C,38.);SA,da=cut(A,42.);e4,e3=n(k2,218),n(k2,113)
print('外した',T.remove(rm) if not DRY else len(rm));P4,a4,t4=path(SC,dc,e4,n(k2,217));P3,a3,t3=path(SA,da,e3,n(k2,112))
D=lambda P,Q:np.array([min(np.hypot(*(p-a-(b-a)*np.clip((p-a)[XZ]@(b-a)[XZ]/((b-a)[XZ]@(b-a)[XZ]),0,1))[XZ]) for a,b in zip(Q[:-1],Q[1:])) for p in P])
Cl=np.array([T.p[m] for m in C]+[T.p[n(k2,i)] for i in(86,85,84,83)]);sg=lambda P,Q:[(int(p[0]),round(float(v),1)) for p,v in zip(P[::3],D(P,Q)[::3])]
kk=lambda P:np.degrees(np.abs(np.diff(np.unwrap(np.arctan2(*np.diff(P[:,XZ],axis=0).T))))).max().round(2)
print('SA',SA,T.p[SA].round(1),'SC',SC,T.p[SC].round(1),'折れ',kk(P3),kk(P4));print('L3–C',sg(P3,Cl));print('L3–L4',sg(P3,P4));print('L4–C',sg(P4,Cl))
json.dump(dict(P3=P3.tolist(),P4=P4.tolist()),open('/home/claude/trk/tokyo.json','w'))
if DRY: sys.exit()
i4=T.add(P4,SC,e4,a4,t4);i3=T.add(P3,SA,e3,a3,t3)
# --- 節を間引く：最初の節は 8 m、あとは 8 m おき。平面の交差から 7 m 以内には置かない（レールの形はそのまま）
def drop(m):
    a,b=T.l[m];T.l[a][T.l[a].index(m)]=b;T.l[b][T.l[b].index(m)]=a;del T.l[m],T.p[m];T.dx.add(m[0])
def near_line(p,Q): return D(np.array([p]),Q)[0]
def thin(S,P,e,cross=None):
    st=min((m for m in T.nb(S)),key=lambda m:near_line(T.p[m],P)+(0 if m[1].startswith('swt1_x') else 9));W=[S,st];s=np.hypot(*(T.p[st]-T.p[S])[XZ]);last=0;R=[]
    while W[-1]!=e:
        m=W[-1];nx=[q for q in T.nb(m) if q not in W and q!=T.tw.get(W[-2])];assert len(nx)==1,(m,nx)
        keep=m in T.tw or (s-last>=7.8 and not(cross is not None and abs(s-cross)<7.))
        if keep: last=s;R.append(round(float(s),1))
        l=np.hypot(*(T.p[nx[0]]-T.p[m])[XZ])
        if not keep: drop(m);W.pop()
        W.append(nx[0]);s+=l
    return R
sP=lambda P:np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,XZ],axis=0).T))]
i0=int(np.argmin(np.where(P3[:,0]>23970,D(P3,Cl),9)));cr=float(sP(P3)[i0]);q=P3[i0];print('交差',q.round(1),'分岐から',round(cr,1))
print('L3 の節',thin(SA,P3,e3,cr));print('L4 の節',thin(SC,P4,e4))
m=n(k,598);a,b=T.l[m];keep=T.p[m].copy();L_=lambda q:np.hypot(*(T.p[q]-keep)[XZ]);x1=T.split(a,m,1-7.5/L_(a));x2=T.split(m,b,7.5/L_(b)) if L_(b)>9 else b;dv=D(np.array([keep]),np.array([T.p[x1],T.p[x2]]))[0];drop(m);print('598 を前後に分けた',T.p[x1].round(1),T.p[x2].round(1),'線のずれ',round(float(dv),3))
for m in(n(k,283),n(k,38)):
    if m in T.l and len(T.l[m])==2:
        a,b=T.l[m];dv=D(np.array([T.p[m]]),np.array([T.p[a],T.p[b]]))[0];print('本線の節を外す',m[1],'線のずれ',round(float(dv),3))
        if dv<.13: drop(m)
print('順番',T.order());T.save()
