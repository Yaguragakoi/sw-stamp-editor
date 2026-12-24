import sys,os,re;sys.path[:0]=['/home/claude/insp','/home/claude/yk','/home/claude/models']
import numpy as np;from ray import meshes;from dem import center
_G={}
def tris(O,k):
    if (O,k) not in _G:
        f=f'{O}/data/tiles/arid_island_{k[0]}_{k[1]}.xml';o=np.array([center(*k)[0],0,center(*k)[1]]);t_=[];n_=[]
        for p,t,c in meshes(O,open(f).read(),r'[^"]*'):
            if re.search('_shadow',p): continue
            t_.append(np.asarray(t,float)+o);n_+=[p.split('/')[-1]]*len(t)
        _G[O,k]=(np.concatenate(t_),np.array(n_))
    return _G[O,k]
def chk(O,P,name='',wide=2.3,skip='tracks_rl',step=6):
    """線路 P の下の地面（レールの頭から。−.46 が路盤）と、通り道の障害物"""
    import lib as L;P=np.array(P,float);s=np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,[0,2]],axis=0).T))];q=np.arange(0,s[-1],step);Q=np.stack([np.interp(q,s,P[:,a]) for a in range(3)],1);d=np.gradient(Q[:,[0,2]],axis=0);d/=np.hypot(*d.T)[:,None];n=np.c_[-d[:,1],d[:,0]];R=np.full((len(Q),5),np.nan);ob=[]
    for k in {(2+int(a//1000),3+int(b//1000)) for a,_,b in Q}:
        T,N=tris(O,k);lo,hi=Q[:,[0,2]].min(0)-6,Q[:,[0,2]].max(0)+6;m=(T[:,:,[0,2]].max(1)>lo).all(1)&(T[:,:,[0,2]].min(1)<hi).all(1);T,N=T[m],N[m]
        g=np.array([bool(re.search(r'_be|sw_real|_tu|_rk|_c1|_k1|^arid_island_\d+_\d+\.mesh',x)) for x in N]);G=L.Grid(T[g],(*(lo-60),*(hi+60)))
        for j,l in enumerate((-wide,-1.2,0,1.2,wide)): h=G.tops(Q[:,[0,2]]+n*l,Q[:,1]+6)-Q[:,1];m=np.isfinite(h)&(h>-200);R[m,j]=np.fmax(R[m,j],h[m])
        T2,N2=T[~g],N[~g];u=np.array([(i,j) for i in range(5) for j in range(5-i)])/4;v=np.einsum('kb,tbc->tkc',np.c_[1-u.sum(1),u],T2);from scipy.spatial import cKDTree;K=cKDTree(Q[:,[0,2]]);dd,i=K.query(v.reshape(-1,3)[:,[0,2]]);w=v.reshape(-1,3);h=w[:,1]-Q[i,1];la=np.abs(((w-Q[i])[:,[0,2]]*n[i]).sum(1));al=np.abs(((w-Q[i])[:,[0,2]]*d[i]).sum(1));m=(al<step*.6)&(la<2.)&(h>.05)&(h<4.9)
        for x,y,z in zip(np.repeat(N2,v.shape[1])[m],i[m],h[m]):
            if not re.search(skip+'|wire|_cat_',x): ob.append((x,int(q[y]),round(float(z),1)))
    print(name,'長さ',round(s[-1]),'地面',[(int(a),*(None if np.isnan(x) else round(float(x),1) for x in r)) for a,r in zip(q,R) if np.nanmax(np.abs(r+.46))>.12][:40]);import collections;print('   障害',collections.Counter((x,y//12*12) for x,y,_ in ob).most_common(14));return q,R
