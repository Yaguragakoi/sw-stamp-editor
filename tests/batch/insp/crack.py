# すき間さがし：地形の縁（1 枚の三角形しか使っていない辺）で段差があり、横から見て抜けている所。タイルの境も見る
from lib import *;import collections,json
from concurrent.futures import ProcessPoolExecutor
OUT=sys.argv[1]
def one(k):
    x0,z0=(k[0]-2)*1000.,(k[1]-3)*1000.;Ts=[];Ks=[]
    T0,C0,K0=load(OUT,k)
    if not len(T0): return k,[]
    for dx in(-1,0,1):
        for dz in(-1,0,1):
            t,c,kk=(T0,C0,K0) if dx==dz==0 else load(OUT,(k[0]+dx,k[1]+dz))
            if not len(t): continue
            if dx or dz: m=(t[:,:,0].max(1)>x0-12)&(t[:,:,0].min(1)<x0+1012)&(t[:,:,2].max(1)>z0-12)&(t[:,:,2].min(1)<z0+1012);t,kk=t[m],kk[m]
            m=(kk!=9)&(kk!=7);Ts.append(t[m]);Ks.append(kk[m])
    T=np.concatenate(Ts);K=np.concatenate(Ks);g=Grid(T,(x0-14,z0-14,x0+1014,z0+1014))
    Cc=C0.astype(int);gr=((Cc[:,1]>Cc[:,0]+5)&(Cc[:,1]>Cc[:,2]+8))|(Cc[:,0]>=Cc[:,2]+14)|(np.abs(Cc-[116,118,102]).max(1)<=9);nv=np.cross(T0[:,1]-T0[:,0],T0[:,2]-T0[:,0]);nv=np.abs(nv[:,1])/(np.linalg.norm(nv,axis=1)+1e-9);sel_=(K0<2)&gr&(nv>.2);M=T0[sel_].astype(float);MC=np.concatenate([C0[sel_]]*3);q=np.round(M*200).astype(np.int64);e=np.concatenate([np.stack([q[:,a],q[:,b]],1) for a,b in((0,1),(1,2),(2,0))]);R=np.concatenate([np.stack([M[:,a],M[:,b]],1) for a,b in((0,1),(1,2),(2,0))])
    sw=(e[:,0]>e[:,1])[:,0]&(e[:,0,0]!=e[:,1,0])|((e[:,0,0]==e[:,1,0])&((e[:,0,2]>e[:,1,2])|((e[:,0,2]==e[:,1,2])&(e[:,0,1]>e[:,1,1]))));e[sw]=e[sw][:,::-1]
    v=e.reshape(len(e),6);u,ix,cn=np.unique(v,axis=0,return_index=True,return_counts=True);B=R[ix[cn==1]];BC=MC[ix[cn==1]];l=np.hypot(*(B[:,1]-B[:,0])[:,[0,2]].T);B=B[l>.12];BC=BC[l>.12];l=l[l>.12]
    # 0.8 m おきに点を取る
    P=[];N=[];XQ=[]
    for (a,b),L_,c_ in zip(B,l,BC):
        n=max(1,int(L_/1.));u_=(np.arange(n)+.5)/n;P.append(a+(b-a)*u_[:,None]);d=(b-a)[[0,2]]/L_;XQ.append(np.tile(np.r_[(b-a)/n,c_],(n,1)));N.append(np.repeat([[-d[1],d[0]]],n,0))
    if not P: return k,[]
    P=np.concatenate(P);N=np.concatenate(N);XQ=np.concatenate(XQ);e_=.12;Y=P[:,1]+.6
    hA=g.tops(P[:,[0,2]]+N*e_);hB=g.tops(P[:,[0,2]]-N*e_)   # いちばん上の面
    # 地形だけの面も
    lo=np.minimum(hA,hB);hi=np.maximum(hA,hB);cand=(hi-lo>.22)&(hi>-2.2)&(np.abs(hi-P[:,1])<1.2);i=np.where(cand)[0]
    if not len(i): return k,[]
    P,N,lo,hi,XQ=P[i],N[i],lo[i],hi[i],XQ[i];sd=np.where(hA[i]>hB[i],-1.,1.)[:,None]*N;lo2=np.maximum(lo,hi-6);r=[]
    op=np.zeros(len(i),int)
    for f in(.25,.5,.8):
        y=lo2+(hi-lo2)*f;a=np.c_[P[:,0]+sd[:,0]*.35,y,P[:,2]+sd[:,1]*.35];b=np.c_[P[:,0]-sd[:,0]*.6,y,P[:,2]-sd[:,1]*.6];op+=1-g.segs(a,b)
    o=(op>=2)
    return k,np.c_[P[o],lo[o],hi[o],sd[o],XQ[o]].tolist()
if __name__=='__main__':
    A={}
    with ProcessPoolExecutor(2) as ex:
        for k,r in ex.map(one,tiles(OUT)):
            if r: A[f'{k[0]}_{k[1]}']=r
    json.dump(A,open('/tmp/crack.json','w'));P=np.concatenate([np.array(v) for v in A.values()]);print('点',len(P))
    from scipy.cluster.hierarchy import fcluster
    from scipy.spatial import cKDTree
    import scipy.sparse as sp;from scipy.sparse.csgraph import connected_components as cc
    t=cKDTree(P[:,[0,2]]);pr=t.query_pairs(4.,output_type='ndarray');n,lab=cc(sp.csr_matrix((np.ones(len(pr)),(pr[:,0],pr[:,1])),shape=(len(P),)*2),False);Q=[]
    for i in range(n): m=lab==i;d=P[m,4]-P[m,3];Q.append((float(np.minimum(d,6).sum()),int(m.sum()),float(d.max()),P[m][:,:3].mean(0).round(1).tolist()))
    Q.sort(reverse=True);json.dump(Q,open('/tmp/crack_c.json','w'));print('かたまり',n,'1 m² 以上',sum(q[0]>1 for q in Q),'5 m² 以上',sum(q[0]>5 for q in Q))
    for q in [] : print([round(q[0]),q[1],round(q[2],1)],q[3],(2+int(q[3][0]//1000),3+int(q[3][2]//1000)))
