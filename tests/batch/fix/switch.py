# 分岐の枝を早く開く（開き始めが浅いと、切り替えても同じほうへ行く：吹田・名古屋の南）。レールの見た目も一緒に動かす。 switch.py <out>（1 回だけ）
import sys,re,os,collections;sys.path[:0]=['/home/claude/insp','/home/claude/yk','/home/claude/models'];O=sys.argv[1].rstrip('/');sys.argv=['x']
import graph,geo,dem,numpy as np;from dem import center
from scipy.spatial import cKDTree;from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components as cc
N=graph.load(O);WANT=.5;XZ=[0,2]
def path(a,b,L):
    I=[a,b];s=np.hypot(*(N[b][0]-N[a][0])[XZ])
    while s<L:
        f=[x for x in N[I[-1]][1] if x!=I[-2]]
        if not f: break
        v=(N[I[-1]][0]-N[I[-2]][0])[XZ];c=max(f,key=lambda x:(N[x][0]-N[I[-1]][0])[XZ]@v/np.hypot(*(N[x][0]-N[I[-1]][0])[XZ]));w=(N[c][0]-N[I[-1]][0])[XZ]
        if w@v<=0 or c in I: break
        s+=np.hypot(*w);I.append(c)
    P=np.array([N[i][0][XZ] for i in I]);return I,P,np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]
at=lambda W,s:np.array([np.interp(s,W[2],W[1][:,m]) for m in(0,1)])
def foot(p,P):
    a=P[:-1];d=P[1:]-a;t=np.clip(((p-a)*d).sum(1)/(d*d).sum(1),0,1);q=a+d*t[:,None];return q[np.hypot(*(q-p).T).argmin()]
MV=collections.defaultdict(lambda:np.zeros(2));ZN=[];n=0
for k,(p,l) in N.items():
    if len(l)<3: continue
    u=[(N[a][0]-p)[XZ] for a in l];u=[x/np.hypot(*x) for x in u];pr=[(i,j) for i in range(len(l)) for j in range(i) if u[i]@u[j]>.7]
    for i,j in pr:
        A,B=path(k,l[i],60),path(k,l[j],60);g=np.hypot(*(at(A,8)-at(B,8)))
        if g>=.42: continue
        st=[q for q in range(len(l)) if q not in(i,j)]
        if not st: print('根元なし',k);continue
        S=path(k,l[st[0]],24);P=np.r_[S[1][::-1][:-1],[p[XZ]]];z0=p[XZ];a,b=at(S,20)-z0,at(S,10)-z0   # 根元側の曲がり具合を先へ延ばす
        D=np.hypot(*a);e=-a/D;nn=np.array([-e[1],e[0]]);sag=((b-a/2)@nn);# 弦の真ん中のふくらみ（10 m）
        t0=-(b)/np.hypot(*b);t0=t0+(t0-(-(a-b)/np.hypot(*(a-b))))*.5;t0/=np.hypot(*t0);m0=np.array([-t0[1],t0[0]]);u2=-(a-b)/np.hypot(*(a-b));u1=-b/np.hypot(*b);kp=(u2[0]*u1[1]-u2[1]*u1[0])/10.
        dv=[]
        for W in(A,B): q=at(W,20)-z0;dv.append(abs(q@m0-kp*200.))
        br=0 if dv[0]>dv[1] else 1;Bx=lambda W:any(len(N[x][1])==3 for x in W[0][1:])
        if abs(dv[0]-dv[1])<.12 and Bx(A)!=Bx(B): br=0 if Bx(A) else 1
        W,M=(A,B) if br==0 else (B,A);sg=None;add=WANT-g;end=W[2][-1];nx=[s for x,s in zip(W[0][1:],W[2][1:]) if len(N[x][1])==3];LF=min(30.,(nx[0]*.62 if nx else 44.));old=W[1].copy();ds=np.zeros((len(W[0]),2))
        o20=at(W,20)-foot(at(W,20),M[1]);dr=o20/np.hypot(*o20)
        for r,(x,s) in enumerate(zip(W[0],W[2])):
            if r==0 or s>=LF: continue
            q=N[x][0][XZ]-foot(N[x][0][XZ],M[1]);d=q/np.hypot(*q) if np.hypot(*q)>.05 and q@dr>0 else dr;z=np.clip((s-8)/(LF-8),0,1);ds[r]=d*add*(min(1,s/8))*(1-z*z*(3-2*z));MV[x]=MV[x]+ds[r]
        ZN.append((k,old,W[2],ds,M[1],LF));n+=1
print('直す分岐',n,'動かす節',len(MV),'最大',max(np.hypot(*v) for v in MV.values()).round(2))
F=collections.defaultdict(list)
for x,d in MV.items(): F[x[0]].append((x[1],d))
for t,L in F.items():
    f=f'{O}/data/tiles/arid_island_{t[0]}_{t[1]}.xml';x=open(f).read()
    for i,d in L:
        r=re.compile(r'(<track id="'+re.escape(i)+r'"[^>]*>\s*<transform[^>]*?30=")([^"]*)("[^>]*?32=")([^"]*)(")');assert len(r.findall(x))==1,(t,i);x=r.sub(lambda m:f'{m[1]}{float(m[2])+d[0]:.3f}{m[3]}{float(m[4])+d[1]:.3f}{m[5]}',x)
    os.unlink(f);open(f,'w').write(x)
# 見た目：枝のレールだけを、つながりで見分けて動かす
TL=collections.defaultdict(list)
for z in ZN:
    q=z[1]
    for a in{(2+int((v[0]+e)//1000),3+int((v[1]+g)//1000)) for v in q for e in(-3,3) for g in(-3,3)}: TL[a].append(z)
def prof(P,s,p):   # 点→(道のり, 横)
    a=P[:-1];d=P[1:]-a;L=np.hypot(*d.T);t=np.clip(((p[:,None]-a)*d).sum(2)/(L*L),0,1);q=a+d*t[...,None];e=np.hypot(*(np.moveaxis(p[:,None]-q,-1,0)));i=e.argmin(1);r=np.arange(len(p));w=p-q[r,i];lat=-w[:,0]*d[i,1]/L[i]+w[:,1]*d[i,0]/L[i];return s[i]+t[r,i]*L[i],lat
RL=np.array([.75,.76,.83,.84,.85,.86,.89,.9,.95,.96,.99,1.,1.02,1.1]);SL_=[0]
mn=0
for t,Z in TL.items():
    o=np.array(center(*t));f=f'{O}/data/tiles/arid_island_{t[0]}_{t[1]}.xml'
    if not os.path.exists(f): continue
    for p in sorted(set(re.findall(r'file_name="(meshes/sw_rails/[^"]*tracks_rl_\d+\.mesh)"',open(f).read()))):
        if not os.path.exists(O+'/'+p): continue
        dem.M=O+'/';T,C=dem.load(p);T=np.asarray(T,float);C=np.asarray(C);C=(C[:,0] if C.ndim==3 else C)[:,:3];ch=0
        for k,P,s,ds,M,LF in Z:
            c=P.mean(0);m=np.where(np.hypot(*(T[:,:,[0,2]].mean(1)+o-c).T)<LF+30)[0]
            if not len(m): continue
            v=T[m].reshape(-1,3);w=v[:,[0,2]]+o;vv=v.copy();cc_=np.repeat(C[m].astype(int),3,0);steel=(cc_[:,0]>70)&(np.abs(cc_-[79,71,71]).max(1)>3)&(np.abs(cc_-[101,92,91]).max(1)>3)&(np.abs(cc_-[98,96,92]).max(1)>3)
            def sect(P,w):   # 節の断面に乗っているか：いちばん合う節と、合い具合
                e=np.full(len(w),9.);b=np.zeros(len(w),int)
                for r in range(len(P)):
                    a=P[max(0,r-1)];c1=P[min(len(P)-1,r+1)];u=(c1-a)/np.hypot(*(c1-a));q=w-P[r];al=np.abs(q@u);la=np.abs(-q[:,0]*u[1]+q[:,1]*u[0]);x=np.where((al<.12),np.minimum(np.abs(la[:,None]-RL).min(1)+al,9),9.);k_=x<e;e[k_]=x[k_];b[k_]=r
                return e,b
            nb=np.where(np.hypot(*ds.T)>.004)[0]
            if not len(nb): continue
            eB,bB=sect(P,w);eM,_=sect(M,w);g=steel&(eB<.06)&(eB<eM-.004)&(np.hypot(*ds[bB].T)>.004);vv[g,0]+=ds[bB[g],0];vv[g,2]+=ds[bB[g],1];ch+=int(g.sum())
            wd=np.where(~steel.reshape(-1,3).any(1)&(np.abs(cc_.reshape(-1,3,3)[:,0]-[98,96,92]).max(1)>3))[0]   # 枕木：箱ごと
            if len(wd):
                vw=v.reshape(-1,3,3)[wd];uq,ix=np.unique(vw.reshape(-1,3).round(2),axis=0,return_inverse=True);ix=ix.reshape(-1,3);nn_,lb=cc(coo_matrix((np.ones(2*len(ix)),(np.r_[ix[:,0],ix[:,1]],np.r_[ix[:,1],ix[:,2]])),shape=(len(uq),)*2),directed=False);lt=lb[ix[:,0]];mn_=np.full((nn_,2),1e9);mx_=-mn_;np.minimum.at(mn_,lb,uq[:,[0,2]]);np.maximum.at(mx_,lb,uq[:,[0,2]]);cn=np.bincount(lb);c0=np.stack([np.bincount(lb,uq[:,a])/cn for a in(0,2)],1);ok=(np.hypot(*(mx_-mn_).T)<4.);sB,lB=prof(P,s,c0+o);_,lM=prof(M,np.r_[0,np.cumsum(np.hypot(*np.diff(M,axis=0).T))],c0+o);ok&=(np.abs(lB)<.05)&(np.abs(lM)>np.abs(lB)+.04)&(sB>0)&(sB<LF);dx=np.stack([np.interp(sB,s,ds[:,a]) for a in(0,1)],1);vq=vv.reshape(-1,3,3)
                h=ok[lt];q=wd[h];vq[q,:,0]+=dx[lt[h],0][:,None];vq[q,:,2]+=dx[lt[h],1][:,None];vv=vq.reshape(-1,3);SL_[0]+=int(ok.sum())
            T[m]=vv.reshape(-1,3,3)
        if ch: geo.write_mesh(T,C.astype(np.uint8),'/tmp/sw.mesh');os.unlink(O+'/'+p);open(O+'/'+p,'wb').write(open('/tmp/sw.mesh','rb').read());mn+=ch
print('動かしたレールの点',mn,'枕木',SL_[0])
