# 木の葉の底をふさぐ（下から見ると透けていた）。底の真ん中は幹の先まで下ろす。 treecap.py <out>
import sys,glob,re,os,struct,collections;sys.path[:0]=['/home/claude/yk','/home/claude/models'];O=sys.argv[1].rstrip('/')+'/';sys.argv=['x']
import dem,geo,numpy as np;from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components as cc;from scipy.spatial import cKDTree
dem.M=O;N=collections.Counter()
def comp(T):
    v,ix=np.unique(T.reshape(-1,3).round(2),axis=0,return_inverse=True);ix=ix.reshape(-1,3);n=len(v);_,l=cc(coo_matrix((np.ones(2*len(ix)),(np.r_[ix[:,0],ix[:,1]],np.r_[ix[:,1],ix[:,2]])),shape=(n,n)),directed=False);return v,ix,l
for p in sorted(glob.glob(O+'meshes/sw_*/*.mesh')):
    if re.search('/sw_(rails|roads|coast|shin|real|town|air)/',p): continue
    q=p[len(O):];T,C=dem.load(q);T=np.asarray(T,float);C=np.asarray(C);C=(C[:,0] if C.ndim==3 else C)[:,:3];c=C.astype(int)
    pk=(c[:,0]>195)&(c[:,1]<c[:,0]-12)&(c[:,2]<c[:,0]-4)&(c[:,2]>c[:,1]-6);g=((c[:,1]>c[:,0]+6)&(c[:,1]>c[:,2]+12))|((c[:,1]>c[:,0]+2)&(c[:,1]>c[:,2]+25))|pk;br=(c[:,0]>c[:,1]+8)&(c[:,1]>c[:,2]+8)&(c[:,0]<125)
    if not g.any() or not br.any(): continue
    v,ix,l=comp(T[br]);nn=l.max()+1;top=np.full(nn,-1e9);np.maximum.at(top,l,v[:,1]);w=np.bincount(l);cx=np.bincount(l,v[:,0])/w;cz=np.bincount(l,v[:,2])/w;lo=np.full(nn,1e9);np.minimum.at(lo,l,v[:,1]);ex=np.zeros(nn);np.maximum.at(ex,l,np.hypot(v[:,0]-cx[l],v[:,2]-cz[l]));k=(ex<.7)&(top-lo>.6);KT=cKDTree(np.c_[cx,cz][k]);tt=top[k]
    if not k.any(): continue
    G=np.where(g)[0];v,ix,l=comp(T[G]);n=len(v);e=np.concatenate([ix[:,[0,1]],ix[:,[1,2]],ix[:,[2,0]]]);b=~np.isin(e[:,0]*n+e[:,1],e[:,1]*n+e[:,0]);tr=np.tile(np.arange(len(ix)),3)[b];e=e[b];lt=l[ix[:,0]];nt=np.bincount(lt,minlength=l.max()+1);nT=[];nC=[]
    o=np.argsort(l[e[:,0]],kind='stable');e=e[o];tr=tr[o];L=l[e[:,0]];st=np.r_[0,np.where(np.diff(L))[0]+1,len(L)];my=np.bincount(lt,T[G][:,:,1].mean(1))/np.maximum(nt,1)
    for a,z in zip(st[:-1],st[1:]):
        if z-a<4 or z-a>14 or not 4<=nt[L[a]]<=30: continue
        E=e[a:z]
        if sorted(E[:,0])!=sorted(E[:,1]): continue
        P=v[E[:,0]];m=P.mean(0)
        if m[1]>my[L[a]] or np.hypot(P[:,0]-m[0],P[:,2]-m[2]).max()>6: continue
        d,i=KT.query(m[[0,2]])
        if d>1.: continue
        y=min(m[1],max(tt[i]-.08,m[1]-3.));cn=np.array([m[0],y,m[2]]);col=(c[G[tr[a:z]]].mean(0)*.72).astype(np.uint8);nT+=[(v[s],v[r],cn) for r,s in E];nC+=[col]*len(E);N[q.split('/')[1],'木']+=1
    if nT:
        n0=struct.unpack_from('<H',open(p,'rb').read(12),8)[0]
        try: geo.write_mesh(np.concatenate([T,np.array(nT)]),np.concatenate([C,np.array(nC)]).astype(np.uint8),'/tmp/tc.mesh')
        except AssertionError as x: print('入らない',q,n0,x);N[q.split('/')[1],'入らない']+=1;continue
        os.unlink(p);open(p,'wb').write(open('/tmp/tc.mesh','rb').read())
print(dict(N))
