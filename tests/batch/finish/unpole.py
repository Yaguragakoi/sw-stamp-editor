# 道路の上に残った架線柱を取り除く（柱ごと・門ごと）
import sys,os,re,glob;sys.path[:0]=['/home/claude/yk','/home/claude/models','/home/claude/road','/home/claude/shin']
O=sys.argv[1].rstrip('/');sys.argv=['x']
import numpy as np,geo,dem
from shot import E,RO,RM,LO
from dem import center
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
P=[];Y=[];W=[]
for p in [E]+RO+RM+[LO]: q=np.arange(0,p.L,1.);P.append(p.at(q));Y.append(p.h(q));W.append(np.full(len(q),float(p.W)))
P,Y,W=map(np.concatenate,(P,Y,W));K=cKDTree(P);n=0
for f in glob.glob(O+'/meshes/sw_rails/*poles*.mesh'):
    m=re.search(r'island_(\d+)_(\d+)_',f);o=np.array(center(int(m[1]),int(m[2])));dem.M=O+'/';T,C=dem.load(os.path.relpath(f,O));T=np.asarray(T,float);C=np.asarray(C);C=C[:,0] if C.ndim==3 else C
    v=T.reshape(-1,3);d,i=K.query(v[:,[0,2]]+o,distance_upper_bound=12);ok=~np.isinf(d);i=np.minimum(i,len(P)-1);hit=ok&(d<W[i]+.1)&(v[:,1]>Y[i]-.8)&(v[:,1]<Y[i]+4.3)
    # 長い柱は途中の点でも見る（足もとと頭だけだと素通しになる）
    tall=np.where(np.ptp(T[:,:,1],1)>2.)[0]
    if len(tall):
        t=T[tall];U=np.linspace(0,1,9);q=np.concatenate([t[:,a_][:,None]*(1-U)[None,:,None]+t[:,b_][:,None]*U[None,:,None] for a_,b_ in((0,1),(1,2),(2,0))],1);qq=q.reshape(-1,3);d2,i2=K.query(qq[:,[0,2]]+o,distance_upper_bound=12);k2=~np.isinf(d2);i2=np.minimum(i2,len(P)-1);h2=(k2&(d2<W[i2]+.1)&(qq[:,1]>Y[i2]-.8)&(qq[:,1]<Y[i2]+4.3)).reshape(len(tall),-1).any(1);hit=hit.reshape(-1,3);hit[tall[h2]]=True;hit=hit.reshape(-1)
    if not hit.any(): continue
    _,k=np.unique(v.round(2),axis=0,return_inverse=True);k=k.reshape(-1,3);N=k.max()+1;g=connected_components(coo_matrix((np.ones(len(k)*2),(np.r_[k[:,0],k[:,1]],np.r_[k[:,1],k[:,2]])),shape=(N,N)),directed=False)[1];gt=g[k[:,0]];bad=set(g[k.reshape(-1)[hit]])
    # 当たる部品と、同じ場所（水平 7 m 以内・上の方）でつながる梁・腕も一緒に
    B=np.isin(gt,list(bad));c=T[B].mean((1))[:,[0,2]];Kc=cKDTree(c);rm=B.copy()
    for z in np.unique(gt):
        if z in bad: continue
        q=T[gt==z];ext=np.ptp(q.reshape(-1,3),axis=0)
        if max(ext[0],ext[2])<16 and Kc.query(q.mean((0,1))[[0,2]])[0]<6 and q[:,:,1].max()>Y[i].min(): rm|=gt==z
    geo.write_mesh(T[~rm],C[~rm][:,:3].astype(np.uint8),f);n+=1;print(m[1],m[2],'消した三角形',int(rm.sum()),'部品',len(bad))
print('柱を直したファイル',n)
