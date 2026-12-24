# 当たりのある物が、カーブの張り出しまで入れた車体の幅に入っていないか。 envhit.py <out>
import sys,os,re;sys.path[:0]=['/home/claude/insp','/home/claude/yk','/home/claude/models'];O=sys.argv[1].rstrip('/');sys.argv=['x']
import numpy as np,struct,collections;from dem import center;from scipy.spatial import cKDTree
z=np.load('/tmp/env.npz');Q,D,W=z['Q'],z['D'],np.minimum(z['W'],2.2);R=[]
for f in sorted(os.listdir(O+'/data/tiles')):
    m=re.match(r'arid_island_(\d+)_(\d+)\.xml$',f)
    if not m: continue
    c=center(int(m[1]),int(m[2]));k=(np.abs(Q[:,[0,2]]-c)<530).all(1)
    if not k.any(): continue
    q,d,w=Q[k],D[k],W[k];K=cKDTree(q[:,[0,2]])
    for p in set(re.findall(r'file_name="(meshes/sw_[^"]*\.phys)"',open(O+'/data/tiles/'+f).read())):
        g=next((b+p for b in(O+'/','/home/claude/mod/') if os.path.exists(b+p)),None)
        if not g or re.search('_be|sw_real|_tu|tracks_|_rk',p): continue
        b=open(g,'rb').read();o=8;T=[]
        for _ in range(struct.unpack_from('<H',b,6)[0]): n=struct.unpack_from('<H',b,o)[0];o+=2;T.append(np.frombuffer(b,'<f4',n*3,o).reshape(-1,3,3));o+=n*12+2+0*2
        if not T: continue
        T=np.concatenate(T).astype(float)+[c[0],0,c[1]];r=np.linalg.norm(T-T.mean(1)[:,None],axis=2).max(1);T=T[K.query(T.mean(1)[:,[0,2]])[0]<r+2.3]
        if not len(T): continue
        N=14;u=np.array([(i,j) for i in range(N+1) for j in range(N+1-i)])/N;P=np.einsum('kb,tbc->tkc',np.c_[1-u.sum(1),u],T).reshape(-1,3);e,i=K.query(P[:,[0,2]]);h=P[:,1]-q[i,1];of=((P-q[i])[:,[0,2]]*np.c_[-d[i][:,1],d[i][:,0]]).sum(1);lim=w[i,(of>0).astype(int)]
        x=(e<lim+.02)&(h>.35)&(h<3.7)&(np.abs(of)>e-.15)
        for j in np.where(x)[0]: R.append((round(float(lim[j]-e[j]),2),re.sub(r'.*_\d+_\d+_','',p),*q[i[j]].round(0).astype(int).tolist()))
G=collections.defaultdict(list)
for r in R: G[r[1],round(r[2]/40),round(r[4]/40)].append(r)
print('張り出しで当たる所',len(G));[print(max(v),len(v)) for v in sorted(G.values(),key=lambda v:-max(v)[0])[:50]]
