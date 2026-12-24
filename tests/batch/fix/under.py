# 床だけが宙に浮いた線路：下に地面を張り、橋げたと橋脚を付ける。 under.py <控えの名前> <出力フォルダ>（先に insp/under2.py <控えの名前>）
import sys,json,os;sys.path[:0]=['/home/claude/insp','/home/claude/yk','/home/claude/models','/home/claude/port','/home/claude/town'];O,OD=sys.argv[1:3];sys.argv=['x']
import numpy as np,lib as LB,geo;from kit import L;from pt_emit import emit;from scipy.spatial import cKDTree;import scipy.sparse as sp;from scipy.sparse.csgraph import connected_components as cc
R=[r for r in json.load(open('/tmp/under2.json')) if min(r[7],r[8])>-25 and not r[9]];P=np.array([r[:9] for r in R]);t=cKDTree(P[:,[0,2]]);pr=t.query_pairs(9.,output_type='ndarray');n,lab=cc(sp.csr_matrix((np.ones(len(pr)),(pr[:,0],pr[:,1])),shape=(len(P),)*2),False)
V=L();CO=(170,168,160);CO2=(148,146,140);nq=0
for c in range(n):
    Q=P[lab==c]
    if len(Q)<5: continue
    k=(2+int(Q[:,0].mean()//1000),3+int(Q[:,2].mean()//1000));T,C,K=LB.load(O,k);g=K<=1
    T=T[g];C=C[g];x0=np.floor(Q[:,0].min()/2)*2-24;z0=np.floor(Q[:,2].min()/2)*2-24;W=int((Q[:,0].max()+24-x0)//2);H=int((Q[:,2].max()+24-z0)//2);Kz=np.zeros(len(T),np.uint8)
    t2=T.copy();t2[:,:,1]*=-1;h,I,_=LB.rast(t2,C,Kz,x0,z0,2.,W,H)[:3];M=-np.asarray(h);I=np.asarray(I).astype(float);M=np.where(np.abs(M)>1e8,np.nan,M)
    zz,xx=np.mgrid[:H,:W];cx=x0+xx*2+1;cz=z0+zz*2+1;tq=cKDTree(Q[:,[0,2]]);d,i=tq.query(np.c_[cx.ravel(),cz.ravel()]);d=d.reshape(H,W);y=Q[i,1].reshape(H,W);hang=(d<9)&~(M<y-1.6);hang|=np.isnan(M)&(d<9);out=~hang&~np.isnan(M)
    if out.sum()<20: continue
    G=np.where(out,M,np.nanmedian(M[out]));K2=I.copy()
    for _ in range(600):   # まわりの高さと色をなめらかに張る
        for a in([G]+[K2[...,q] for q in range(3)]):
            s=np.pad(a,1,mode='edge');m=(s[:-2,1:-1]+s[2:,1:-1]+s[1:-1,:-2]+s[1:-1,2:])/4;a[hang]=m[hang]
    ed=np.zeros_like(hang)
    for a,b in((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)): ed|=np.roll(np.roll(hang,a,0),b,1)
    cell=hang|ed;S=np.where(hang,G,G-.12)
    vh=lambda j,i:np.mean([S[jj,ii] for jj in(j-1,j) for ii in(i-1,i) if 0<=jj<H and 0<=ii<W])
    for j,i_ in zip(*np.where(cell)):
        q=[(x0+(i_+a)*2,vh(j+b,i_+a),z0+(j+b)*2) for a,b in((0,0),(1,0),(1,1),(0,1))];V.quad(*q,tuple(int(v) for v in K2[j,i_]),(0,1,0),True);nq+=1
    # 橋げた：片側の線路の点だけを使い、左右のふちの間を箱にする
    B=Q[Q[:,5]<=Q[:,6]] if (Q[:,5]<Q[:,6]-1).any() else Q;ax=np.linalg.svd(B[:,[0,2]]-B[:,[0,2]].mean(0))[2][0];B=B[np.argsort(B[:,[0,2]]@ax)];tt=B[:,3:5]*np.sign(B[:,3:5]@ax)[:,None];sw=np.sign(B[:,3:5]@ax);nn=np.c_[-B[:,4],B[:,3]]
    a=np.median(B[:,5]);b=np.median(B[:,6]);p=B[:,[0,2]];p=np.vstack([p[0]-tt[0]*4,p,p[-1]+tt[-1]*4]);nn=np.vstack([nn[0],nn,nn[-1]]);y=np.r_[B[0,1],B[:,1],B[-1,1]];keep=[0]
    for q in range(1,len(p)):
        if np.hypot(*(p[q]-p[keep[-1]]))>5 or q==len(p)-1: keep.append(q)
    p=p[keep];nn=nn[keep];y=y[keep];E1=p+nn*(a+.25);E2=p-nn*(b+.25);yt=y+.12;yb=y-2.0;f=lambda e,h:(e[0],h,e[1])
    for q in range(len(p)-1):
        mid=(p[q]+p[q+1])/2
        for e,s in((E1,1),(E2,-1)): w=(nn[q]*s);V.quad(f(e[q],yt[q]),f(e[q+1],yt[q+1]),f(e[q+1],yb[q+1]),f(e[q],yb[q]),CO,(w[0],0,w[1]),True);e2=e-nn*s*.3;V.quad(f(e[q],yt[q]),f(e[q+1],yt[q+1]),f(e2[q+1],yt[q+1]),f(e2[q],yt[q]),CO,(0,1,0))
        V.quad(f(E1[q],yb[q]),f(E1[q+1],yb[q+1]),f(E2[q+1],yb[q+1]),f(E2[q],yb[q]),CO2,(0,-1,0),True)
    D=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];m=max(1,int(round(D[-1]/24)))
    for u in (np.arange(1,m)/m*D[-1] if m>1 else []):
        q=min(int(np.searchsorted(D,u)),len(p)-1);c_=(E1[q]+E2[q])/2;t_=np.array([nn[q][1],-nn[q][0]]);j=int((c_[1]-z0)//2);i_=int((c_[0]-x0)//2);gh=float(G[j,i_]);w_=(a+b)/2
        for hl,hw,y0,y1 in((.9,w_-.4,yb[q]-1.1,yb[q]),(.8,min(1.6,w_*.4),gh-2.5,yb[q]-1.1)):
            pp=[(c_+t_*s1*hl+nn[q]*s2*hw) for s1,s2 in((-1,-1),(1,-1),(1,1),(-1,1))]
            for r_ in range(4): A_,B_=pp[r_],pp[(r_+1)%4];m_=(A_+B_)/2-c_;V.quad(f(A_,y0),f(B_,y0),f(B_,y1),f(A_,y1),CO2,(m_[0],0,m_[1]),True)
    print('橋',np.round(Q[:,:3].mean(0)),'長さ',round(D[-1]),'ふち',a,b,'地面の升',int(cell.sum()),'地面',round(float(G[hang].min()),1),round(float(G[hang].max()),1))
emit(V,OD,'sw_shin','sxu','und',{})
