# 軽くしたあとの線路が、元と同じ見た目か：横から光線を当てて比べる（面の抜けを見つける）
import sys;sys.path[:0]=['/home/claude/coast2','/home/claude/yk','/home/claude/models','/home/claude/insp'];a=sys.argv;sys.argv=['x','/tmp/none']
import glob,os,re,dem,numpy as np;import light as LT;from lib import Grid
A0=a[1].rstrip('/');bad=0
def L(o,g):
    T=[];C=[]
    x=open(f"{o}/data/tiles/arid_{re.search(r'island_[0-9]+_[0-9]+',g)[0]}.xml").read()
    for f in sorted(glob.glob(f'{o}/meshes/sw_rails/{g}_[0-9]*.mesh')):
        if os.path.basename(f) in x: dem.M=o+'/';t,c=dem.load(os.path.relpath(f,o));T.append(np.asarray(t,float));c=np.asarray(c);C.append((c[:,0] if c.ndim==3 else c)[:,:3].astype(np.uint8))
    return np.concatenate(T),np.concatenate(C)
G=sorted({re.match(r'(.*_tracks_[0-9a-z]+)_\d+\.mesh$',os.path.basename(f))[1] for f in glob.glob(A0+'/meshes/sw_rails/*_tracks_rl_*.mesh')})
rng=np.random.default_rng(0)
for g in G[::int(a[3]) if len(a)>3 else 1]:
    T,C=L(A0,g)
    if len(a)>2 and a[2]!='-': U,_=L(a[2],g)
    else: U,D,nr,ns=LT.light(T,C)
    b=(-520,-520,520,520);g0,g1=Grid(T,b),Grid(U,b)
    # 元の面それぞれの真ん中を、表側のすぐ外から貫く
    i=rng.choice(len(T),min(4000,len(T)),False);t=T[i];n=np.cross(t[:,2]-t[:,0],t[:,1]-t[:,0]);l=np.linalg.norm(n,axis=1);k=l>1e-5;t,n,l=t[k],n[k],l[k];n/=l[:,None];w=rng.dirichlet((2,2,2),len(t));p=(t*w[:,:,None]).sum(1)
    h0=g0.segs(p+n*.012,p-n*.012);h1=g1.segs(p+n*.012,p-n*.012);m=(h0>0)&(h1==0);bad+=m.sum();print(g,len(T),'→',len(U),'抜け',int(m.sum()),'/',int((h0>0).sum()))
print('抜けの合計',bad)
