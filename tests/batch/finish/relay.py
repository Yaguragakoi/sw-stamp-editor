# 全線の線路をなめらかに引き直す：点を最小二乗で整え、曲線は細かく打ち直し、メッシュ・当たり・XML を作り直す。 python3 relay.py <out> [--dry]
import sys,os,re,glob,json,subprocess,collections;sys.path[:0]=['/home/claude/yk','/home/claude/shin','/home/claude/models']
import numpy as np,geo,scipy.sparse as sp;from scipy.sparse.linalg import spsolve,splu
from quality import graph,chains;from dem import center
out=sys.argv[1].rstrip('/');DRY='--dry' in sys.argv
A,G=graph(out)
if os.environ.get('XOV'):   # 折り返しの渡り線：xov.py が決めた所に足す。向きが逆の古いものは外す
    x_=json.load(open('/home/claude/yk/xov.json'));A=list(A);nr=0
    for a,b,m in x_['remove']:
        k=min((c for c in chains(np.array(A),G) if 35<sum(np.hypot(*(A[j]-A[i])[[0,2]]) for i,j in zip(c[:-1],c[1:]))<75),key=lambda c:min(np.abs(A[c[0]]-a).sum()+np.abs(A[c[-1]]-b).sum(),np.abs(A[c[0]]-b).sum()+np.abs(A[c[-1]]-a).sum())+np.abs(A[c[len(c)//2]]-m).sum())
        d_=min(np.abs(A[k[0]]-a).sum()+np.abs(A[k[-1]]-b).sum(),np.abs(A[k[0]]-b).sum()+np.abs(A[k[-1]]-a).sum())
        if d_<4: nr+=1;[(G[i].discard(j),G[j].discard(i)) for i,j in zip(k[:-1],k[1:])]
        else: print('外せない',a,d_)
    def onto(p,t):   # 線路の上の点：近くの点、なければ区間を分けて新しい点
        Q=np.array(A);c=[i for i in G if abs(Q[i,0]-p[0])<30 and abs(Q[i,2]-p[2])<30 and abs(Q[i,1]-p[1])<1.2];best=None
        for i in c:
            for j in G[i]:
                if j<i and j in c: continue
                d=(A[j]-A[i])[[0,2]];L2=d@d
                if L2<1e-6 or abs(d@t)/np.sqrt(L2)<.97: continue
                u=float(np.clip((np.array([p[0],p[2]])-A[i][[0,2]])@d/L2,0,1));e=np.hypot(*(A[i][[0,2]]+d*u-[p[0],p[2]]))
                if best is None or e<best[0]: best=(e,i,j,u,np.sqrt(L2))
        e,i,j,u,l=best;assert e<.6,(p,e)
        if u*l<2.5: return i
        if (1-u)*l<2.5: return j
        n_=len(A);A.append(A[i]+(A[j]-A[i])*u);G[i].discard(j);G[j].discard(i);G[n_]={i,j};G[i].add(n_);G[j].add(n_);return n_
    for x in x_['add']:
        P=[np.array(q,float) for q in x['p']];t0=(P[1]-P[0])[[0,2]];t0/=np.hypot(*t0);t1=(P[-1]-P[-2])[[0,2]];t1/=np.hypot(*t1);a=onto(P[0],t0);b=onto(P[-1],t1);last=a
        for q in P[1:-1]: n_=len(A);A.append(q);G[n_]=set();G[last].add(n_);G[n_].add(last);last=n_
        G[last].add(b);G[b].add(last)
    A=np.array(A);G={k:v for k,v in G.items() if v};print('渡り線：外した',nr,'足した',len(x_['add']))
DEP=os.environ.get('DEP')
if DEP:   # 一部だけ引き直す（fix/dep2.json）。まわりの線路は動かさない
    J_=json.load(open(os.environ.get('DJ','/home/claude/fix/dep2.json')));DT_={tuple(q) for q in J_.get('tiles',[(25,8),(26,8)])};A=list(A)
    def near_(p): Q=np.array(A);i=min(G,key=lambda i:np.abs(Q[i]-p).sum());assert np.abs(Q[i]-p).sum()<1.6,(p,Q[i]);return i
    kp={near_(p) for p in J_['keep']};dead=set()
    for p in J_['rm']:   # その線の点を、残す点に当たるまで両側へ消す
        Q=np.array(A);t=[(float(np.hypot(*(Q[i]+(Q[j]-Q[i])*np.clip(((np.array(p)-Q[i])[[0,2]]@(Q[j]-Q[i])[[0,2]])/max(1e-9,(Q[j]-Q[i])[[0,2]]@(Q[j]-Q[i])[[0,2]]),0,1)-p)[[0,2]])),i,j) for i in G for j in G[i] if i<j and np.hypot(*(Q[i]-p)[[0,2]])<40]
        e,i,j=min(t);assert e<3,(p,e);st_=[i,j]
        while st_:
            i=st_.pop()
            if i in kp or i in dead: continue
            dead.add(i);st_+=[j for j in G[i]]
    for i in dead:
        for j in list(G[i]): G[j].discard(i)
        G.pop(i)
    G={k:v for k,v in G.items() if v or k in kp};print('外した点',len(dead));ED=[]
    def onto(p,t):
        Q=np.array(A);best=None
        for i in G:
            if abs(Q[i,0]-p[0])>30 or abs(Q[i,2]-p[2])>30 or abs(Q[i,1]-p[1])>1.2: continue
            if np.abs(Q[i]-p).sum()<.6 and (best is None or best[3] is not None): best=(0,i,i,None,1)
            for j in G[i]:
                d=(Q[j]-Q[i])[[0,2]];L2=d@d
                if L2<1e-6 or abs(d@t)/np.sqrt(L2)<.95: continue
                u=float(np.clip((np.array([p[0],p[2]])-Q[i][[0,2]])@d/L2,0,1));e=np.hypot(*(Q[i][[0,2]]+d*u-[p[0],p[2]]))
                if best is None or (best[3] is not None and e<best[0]): best=(e,i,j,u,np.sqrt(L2))
        e,i,j,u,l=best;assert e<.8,(p,e)
        if u is None or u*l<1.6: return i
        if (1-u)*l<1.6: return j
        n_=len(A);A.append(Q[i]+(Q[j]-Q[i])*u);G[i].discard(j);G[j].discard(i);G[n_]={i,j};G[i].add(n_);G[j].add(n_);return n_
    for x in J_['add']:
        P=[np.array(q,float) for q in x['p']];ED+=P;t0=(P[1]-P[0])[[0,2]];t0/=np.hypot(*t0);t1=(P[-1]-P[-2])[[0,2]];t1/=np.hypot(*t1);a=onto(P[0],t0);last=a
        try: b=onto(P[-1],t1)
        except (AssertionError,TypeError): b=None
        for q in P[1:-1]+([P[-1]] if b is None else []): n_=len(A);A.append(q);G[n_]={last};G[last].add(n_);last=n_
        if b is not None: G[last].add(b);G[b].add(last)
        print('足した',P[0].round(1),'→',P[-1].round(1),'つないだ' if b is not None else '終点')
    A=np.array(A);ED=np.array(ED)
_A=list(A)
for q in np.array([[19497.8,16.,13000.],[19502.2,16.,13000.]]):   # メインランドの橋まで、最後の数 m をつなぐ
    e=[i for i in G if len(G[i])==1 and .5<np.abs(_A[i]-q).sum()<9 and abs(_A[i][0]-q[0])<.8] if min(np.abs(_A[i]-q).sum() for i in G)>.3 else []
    if e: i=min(e,key=lambda i:np.abs(_A[i]-q).sum());n_=len(_A);_A.append(q);G[i].add(n_);G[n_]={i};print('橋の端までつないだ',np.round(_A[i],1))
A=np.array(_A)
R=chains(A,G);H=4.
def undup(R):   # 同じ 2 つの分岐のあいだに、ほぼ同じ線路が二重にある所：片方を捨てる
    K=collections.defaultdict(list);out_=[]
    for c in R:
        L_=np.hypot(*np.diff(A[c][:,[0,2]],axis=0).T).sum();k=tuple(sorted((c[0],c[-1])))
        if L_<16 and c[0]!=c[-1]:
            q=[x for x in K[k] if abs(np.hypot(*np.diff(A[x][:,[0,2]],axis=0).T).sum()-L_)<.6]
            if q: print('二重の線路を外した',A[c[0]].round(1),round(L_,1));continue
            K[k].append(c)
        out_.append(c)
    return out_
R=undup(R)
seen={k for c in R for k in c};rest=[k for k in G if k not in seen]
if rest: print('輪になった線路の点',len(rest))
# 1) 4 m おきに打ち直した未知数
X=[];CH=[];J={}
def node(k):
    if k not in J: J[k]=len(X);X.append(A[k])
    return J[k]
for c in R:
    p=A[c];d=np.r_[0,np.cumsum(np.hypot(*np.diff(p[:,[0,2]],axis=0).T))]
    keep=np.r_[True,np.diff(d)>.05];keep[-1]=True;p=p[keep];d=d[keep]
    if d[-1]<.5: continue
    n=max(1,int(round(d[-1]/H)));q=np.linspace(0,d[-1],n+1);I=[node(c[0])]
    for x in q[1:-1]: I.append(len(X));X.append(np.array([np.interp(x,d,p[:,k]) for k in range(3)]))
    I.append(node(c[-1]));CH.append(I)
X=np.array(X);n=len(X)
if DEP:
    from scipy.spatial import cKDTree as _K
    _far=_K(ED).query(X)[0]>14
# 2) つながりの列：分岐はまっすぐ抜ける組をつなぐ
SEQ=[list(c) for c in CH];ends=collections.defaultdict(list)
for i,c in enumerate(CH): ends[c[0]].append(c);ends[c[-1]].append(c[::-1])
for s,E in ends.items():
    for i in range(len(E)):
        for j in range(i+1,len(E)):
            a,b=E[i],E[j];ka=min(4,len(a)-1);kb=min(4,len(b)-1);u=(X[a[ka]]-X[s])[[0,2]];v=(X[b[kb]]-X[s])[[0,2]];co=-u@v/(np.hypot(*u)*np.hypot(*v)+1e-9)
            if co>np.cos(np.radians(14)): SEQ.append(a[:4][::-1]+b[1:4])
rows=[]
for q in SEQ:
    for i in range(len(q)-3): rows.append(q[i:i+4])
rows=np.array(rows);m=len(rows);D=sp.csr_matrix((np.tile([-1.,3,-3,1],m),(np.repeat(np.arange(m),4),rows.ravel())),shape=(m,n))
def solve(lam,W): a=1/(2*np.pi*H/lam)**6;return splu((sp.diags(W)+a*D.T@D).tocsc())
W=np.ones(n)
if DEP: W[_far]=1e7
PIN=np.array([[19497.8,16.,13000.],[19502.2,16.,13000.]])   # メインランドの橋の線路の端：動かさない
_pi=[int(np.argmin(np.abs(X-q).sum(1))) for q in PIN];_pi=[i for i,q in zip(_pi,PIN) if np.abs(X[i]-q).sum()<1.2]
for i,q in zip(_pi,PIN): X[i]=q
W[_pi]=1e7;S=solve(46.,W);Y=np.c_[S.solve(W*X[:,0]),X[:,1],S.solve(W*X[:,2])];S=solve(60.,W);Y[:,1]=S.solve(W*X[:,1]);print('固定した点',len(_pi))
for it in range(6):   # まだ急な所は、そのまわりだけ動ける幅を広げて解き直す
    K_=np.zeros(n)
    for q in SEQ:
        q=np.array(q);p=Y[q][:,[0,2]]
        if len(q)<3: continue
        d_=np.diff(p,axis=0);L_=np.maximum(np.hypot(*d_.T),.5);t_=np.unwrap(np.arctan2(d_[:,1],d_[:,0]));K_[q[1:-1]]=np.maximum(K_[q[1:-1]],np.abs(np.diff(t_))/((L_[1:]+L_[:-1])/2))
    b=np.where(K_>1/52)[0]
    if not len(b): break
    from scipy.spatial import cKDTree
    d_,_=cKDTree(X[b][:,[0,2]]).query(X[:,[0,2]]);W=np.minimum(W,np.where(d_<26,W*.25,W));W[_pi]=1e7;S=solve(46.,W);Y[:,0]=S.solve(W*X[:,0]);Y[:,2]=S.solve(W*X[:,2])
mv=np.hypot(*(Y-X)[:,[0,2]].T);print('点',n,'動いた量 中央',np.median(mv).round(3),'95%',np.quantile(mv,.95).round(2),'最大',mv.max().round(2),'高さ最大',np.abs(Y-X)[:,1].max().round(2))
for k in np.argsort(-mv)[:400:40]: print('  ',X[k].round(),mv[k].round(2))
# 3) 曲がりに合わせて点を選ぶ（1 区間の向きの変化 2.6 度、長さ 20 m まで）
def pick(c):
    p=Y[c];d=np.r_[0,np.cumsum(np.hypot(*np.diff(p[:,[0,2]],axis=0).T))];t=np.gradient(p[:,[0,2]],axis=0) if len(p)>1 else None;th=np.unwrap(np.arctan2(t[:,1],t[:,0]));I=[0]
    while I[-1]<len(c)-1:
        i=I[-1];j=i+1
        while j+1<len(c) and d[j+1]-d[i]<=20.5 and abs(th[j+1]-th[i])<.045 and np.abs(p[i:j+2,1]-np.interp(d[i:j+2],[d[i],d[j+1]],[p[i,1],p[j+1,1]])).max()<.02: j+=1
        I.append(j)
    if len(I)>2 and I[-1]-I[-2]<2 and I[-2]-I[-3]>2: I[-2]-=1
    return [c[i] for i in I]
P2=[pick(c) for c in CH]
if DEP: Y[_far]=X[_far]
# 検査
bad=0;wm=0;Y[_pi]=X[_pi]
for c in P2:
    p=Y[c];d=np.diff(p,axis=0);L=np.hypot(d[:,0],d[:,2]);t=np.unwrap(np.arctan2(d[:,2],d[:,0]))
    if len(t)>1: k=np.abs(np.diff(t))/((L[1:]+L[:-1])/2);bad+=int((k>1/60).sum())
print('折れ点',sum(map(len,P2)),'半径 60 m 未満',bad)
if DRY: sys.exit()
# 4) タイルに分ける（境で切る。境の点は両側のタイルに同じ座標で置く）
T=collections.defaultdict(lambda:dict(P=[],L=collections.defaultdict(set),lines=[],ix={}))
key=lambda p:(2+int(p[0]//1000),3+int(p[2]//1000))
def add(t,p,jid=None):
    d=T[t];k=('j',jid) if jid is not None else tuple(p.round(3))
    if k not in d['ix']: d['ix'][k]=len(d['P']);d['P'].append(p)
    return d['ix'][k]
for c in P2:
    p=[Y[i] for i in c];ids=[J_ if (J_:=i) in ends else None for i in c];cur=None;line=[]
    seq=[(p[0],ids[0])]
    for a,b,ib in zip(p[:-1],p[1:],ids[1:]):
        us=[]
        for ax in(0,2):
            lo,hi=sorted((a[ax],b[ax]))
            for g in np.arange(np.ceil(lo/1000)*1000,hi+1e-9,1000):
                if lo+.02<g<hi-.02: us.append((g-a[ax])/(b[ax]-a[ax]))
        for u in sorted(us): seq.append((a+(b-a)*u,'cut'))
        seq.append((b,ib))
    # 境で分ける
    part=[seq[0]];parts=[]
    for s_ in seq[1:]:
        part.append(s_)
        if s_[1]=='cut': parts.append(part);part=[s_]
    parts.append(part)
    for q in parts:
        if len(q)<2 or np.hypot(*(q[-1][0]-q[0][0])[[0,2]])<.03: continue
        t=key(np.mean([x[0] for x in q],axis=0));I=[add(t,x[0],x[1] if x[1] not in(None,'cut') else None) for x in q];d=T[t]
        for i,j in zip(I[:-1],I[1:]):
            if i!=j: d['L'][i].add(j);d['L'][j].add(i)
        o=center(*t);d['lines'].append([[round(float(x[0][0]-o[0]),3),round(float(x[0][1]),3),round(float(x[0][2]-o[1]),3)] for x in q])
# 5) メッシュ
if DEP:
    TS=set(DT_);T={k:v for k,v in T.items() if k in TS}
    old={}   # 境の点は、となりのタイルにある点とぴったり同じ場所に
    for f in glob.glob(out+'/data/tiles/*.xml'):
        m_=re.search(r'_(\d+)_(\d+)\.xml',f);k_=(int(m_[1]),int(m_[2]))
        if k_ in TS or min(max(abs(k_[0]-q[0]),abs(k_[1]-q[1])) for q in TS)>1.1: continue
        o_=center(*k_);old[k_]=[(o_[0]+float(re.search(r'30="([^"]*)"',e)[1]) if '30=' in e else o_[0],float((re.search(r'31="([^"]*)"',e) or [0,0])[1]),o_[1]+(float(re.search(r'32="([^"]*)"',e)[1]) if '32=' in e else 0)) for e in re.findall(r'<track [^>]*>\s*<transform([^>]*)/>',open(f).read())]
    OP=np.array([p for v in old.values() for p in v]);ns=0
    for k_,d_ in T.items():
        o_=center(*k_)
        for i_,p_ in enumerate(d_['P']):
            if min(p_[0]%1000,1000-p_[0]%1000,p_[2]%1000,1000-p_[2]%1000)<.02:
                e_=np.abs(OP-p_).sum(1)
                if e_.min()<.4: d_['P'][i_]=OP[e_.argmin()].copy();ns+=1
    print('境でそろえた点',ns)
for f in glob.glob(out+'/meshes/sw_rails/*_tracks_rl_[0-9]*.*'):
    if not DEP or tuple(map(int,re.search(r'_(\d+)_(\d+)_tracks',f).groups())) in DT_: os.remove(f)   # 前に作った分を残さない
os.makedirs('/tmp/rl',exist_ok=True);json.dump({f'{t[0]}_{t[1]}':d['lines'] for t,d in T.items()},open('/tmp/rl.json','w'));print(subprocess.run(['node','--max-old-space-size=5000','/home/claude/yk/relay.mjs','/tmp/rl.json','/tmp/rl'],capture_output=True,text=True).stdout[:160])
F={os.path.basename(f):f for b in('/home/claude/mod',out) for f in glob.glob(b+'/data/tiles/*.xml')};n3=0
for t in sorted(set(T)|{tuple(map(int,re.search(r'_(\d+)_(\d+)\.xml',f).groups())) for f in F if '<track ' in open(F[f],errors='replace').read()}):
    if DEP and t not in TS: continue
    nm=f'arid_island_{t[0]}_{t[1]}';fn=nm+'.xml'
    src=F.get(fn) or f'/home/claude/rom/data/tiles/{fn}';s=open(src).read()
    s=re.sub(r'[\t ]*<(mesh|physics_mesh) id="[^"]*" file_name="meshes/sw_rails/[^"]*?(?:tracks_|_swt\d+)[^"]*"[^>]*>[\s\S]*?</\1>[\t ]*\r?\n?','',s)
    d=T.get(t);xml='';M='';PH=''
    if d:
        o=center(*t);k=f'{t[0]}_{t[1]}';v=np.fromfile(f'/tmp/rl/{k}.v','<f4').reshape(-1,3,3);c=np.fromfile(f'/tmp/rl/{k}.c','<f4').reshape(-1,3,3)[:,0].astype(np.uint8);ph=np.fromfile(f'/tmp/rl/{k}.p','<f4').reshape(-1,3,3);n3+=len(v)
        for i,p in enumerate(d['P']): xml+=f'\t\t<track id="swt1_{i}">\n\t\t\t<transform 30="{p[0]-o[0]:.6g}" 31="{p[1]:.6g}" 32="{p[2]-o[1]:.6g}"/>\n\t\t\t<links>\n'+''.join(f'\t\t\t\t<link id="swt1_{j}"/>\n' for j in sorted(d['L'][i]))+'\t\t\t</links>\n\t\t</track>\n'
        for i,s0 in enumerate(range(0,len(v),21840)): f=f'meshes/sw_rails/{nm}_tracks_rl_{i}.mesh';geo.write_mesh(v[s0:s0+21840].astype(float),c[s0:s0+21840],out+'/'+f);M+=f'\t\t<mesh id="swtm_rl_{i}" file_name="{f}">\n\t\t\t<transform/>\n\t\t</mesh>\n'
        Q=geo.Soup();Q.P=list(ph.astype(float));Q.C=[(0,0,0)]*len(ph);f=f'meshes/sw_rails/{nm}_tracks_rl_0.phys';geo.write_phys(Q,out+'/'+f);PH=f'\t\t<physics_mesh id="swtm_rl_phys_0" file_name="{f}">\n\t\t\t<transform/>\n\t\t</physics_mesh>\n'
    s=re.sub(r'<train_tracks\s*/>|<train_tracks>[\s\S]*?</train_tracks>',lambda _:'<train_tracks>\n'+xml+'\t</train_tracks>' if xml else '<train_tracks/>',s,count=1)
    if M: s=s.replace('\t</meshes>',M+'\t</meshes>',1);s=s.replace('\t</physics_meshes>',PH+'\t</physics_meshes>',1);assert M in s and PH in s,t
    open(f'{out}/data/tiles/{fn}','w').write(s)
print('線路の三角形',n3,'タイル',len(T))
