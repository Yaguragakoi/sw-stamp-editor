# 車両の通り道（幅 ±1.65 m・高さ 0.5〜4.3 m）に入りこんでいる形をさがす。となりのタイルのメッシュと、当たり判定（.phys）も見る。 sweep.py <out> [i n]
import sys,re,os,glob,numpy as np;sys.path[:0]=['/home/claude/insp','/home/claude/yk','/home/claude/models']
from ray import meshes,tracks,xform;from dem import center
import dem,json
O=sys.argv[1].rstrip('/');I=int(sys.argv[2]) if len(sys.argv)>2 else 0;N=int(sys.argv[3]) if len(sys.argv)>3 else 1
F={};
for b in('/home/claude/rom','/home/claude/mod',O):
    for f in glob.glob(b+'/data/tiles/arid_island_*.xml'):
        m=re.search(r'island_(\d+)_(\d+)\.xml',f)
        if m: F[int(m[1]),int(m[2])]=f
SK=re.compile(r'sw_forest|_wire|_cat_|sw_real'+('|_poles' if os.environ.get('SHINK') else ''));C={}
def rphys(p):
    import struct
    b=open(p,'rb').read();n=struct.unpack('<H',b[6:8])[0];q=8;L=[]
    for _ in range(n):
        m=struct.unpack('<H',b[q:q+2])[0];q+=2;L.append(np.frombuffer(b,'<f4',m*3,q).reshape(-1,3,3));q+=m*12+2
    return np.concatenate(L) if L else np.zeros((0,3,3))
def tri(k):
    if os.environ.get('PH'):   # 当たり判定そのもの
        if k in C: return C[k]
        if k not in F: C[k]=None;return
        s=open(F[k]).read();o=np.array([center(*k)[0],0,center(*k)[1]]);T=[];P=[]
        for p,e in re.findall(r'<physics_mesh [^>]*file_name="(meshes/[^"]*\.phys)"[^>]*>\s*<transform([^>]*)/>',s):
            f=next((b+'/'+p for b in(O,'/home/claude/mod','/home/claude/rom') if os.path.exists(b+'/'+p)),None)
            if not f: continue
            t=rphys(f).astype(float)
            if '"' in e: M=xform(e);t=t@M[:3,:3]+M[3,:3]
            T.append((t+o).astype(np.float32));P+=[p]*len(t)
        if len(C)>40: C.pop(next(iter(C)))
        C[k]=(np.concatenate(T),np.zeros((len(P),3),np.uint8),np.array(P)) if T else None;return C[k]
    if k in C: return C[k]
    if k not in F: C[k]=None;return
    s=open(F[k]).read();o=np.array([center(*k)[0],0,center(*k)[1]]);T=[];K=[];P=[]
    for b,B in((O,'/home/claude/mod/'),('/home/claude/rom','/home/claude/rom/')):
        for p,t,c in meshes(b,s,r'[^"]*?',B=B):
            if SK.search(p) or(b!=O and 'sw_' in p): continue
            t=np.asarray(t,float)+o;c=np.asarray(c);c=c[:,0] if c.ndim==3 else c;T.append(t.astype(np.float32));K.append(c[:,:3].astype(np.uint8));P+=[p]*len(t)
    if len(C)>40: C.pop(next(iter(C)))
    C[k]=(np.concatenate(T),np.concatenate(K),np.array(P)) if T else None;return C[k]
WW=float(os.environ.get("SW","1.6"));W=[-WW,-WW*.6,0,WW*.6,WW];Hh=[float(v) for v in os.environ.get('SHH','.55,1.,1.8,2.8,3.8,4.25').split(',')]
G={}
ks=sorted(k for k in F if '<track ' in open(F[k]).read())
for k in ks[I::N]:
    o=np.array([center(*k)[0],0,center(*k)[1]]);S=[(np.array(a)+o,np.array(b)+o) for a,b in tracks(open(F[k]).read())]
    if os.environ.get('SHINK'):   # 新幹線の線路だけ
        import shgeo;S=[q for q in S if shgeo.on((q[0]+q[1])/2)]
    if not S: continue
    A=np.array([s[0] for s in S]);B=np.array([s[1] for s in S]);lo=np.minimum(A,B).min(0)-3;hi=np.maximum(A,B).max(0)+3;T=[];K=[];P=[]
    for dx in(-1,0,1):
        for dz in(-1,0,1):
            r=tri((k[0]+dx,k[1]+dz))
            if r is None: continue
            m=((r[0].max(1)>lo)&(r[0].min(1)<hi+[0,5,0])).all(1);T.append(r[0][m]);K.append(r[1][m]);P.append(r[2][m])
    T=np.concatenate(T);K=np.concatenate(K);P=np.concatenate(P);tl=T.min(1);th=T.max(1)
    # 50 m の升で絞る
    cell={}
    for i,(a,b) in enumerate(zip((tl[:,[0,2]]//40).astype(int),(th[:,[0,2]]//40).astype(int))):
        for u in range(a[0],b[0]+1):
            for v in range(a[1],b[1]+1): cell.setdefault((u,v),[]).append(i)
    for a,b in S:
        d=b-a;l=np.hypot(d[0],d[2])
        if l<.2: continue
        q0=(np.minimum(a,b)[[0,2]]-2)//40;q1=(np.maximum(a,b)[[0,2]]+2)//40;ix=set()
        for u in range(int(q0[0]),int(q1[0])+1):
            for v in range(int(q0[1]),int(q1[1])+1): ix.update(cell.get((u,v),()))
        if not ix: continue
        ix=np.fromiter(ix,int);n=np.array([-d[2],0,d[0]])/l;mn=np.minimum(a,b)-[1.7,-.5,1.7];mx=np.maximum(a,b)+[1.7,4.3,1.7];ix=ix[((tl[ix]<=mx)&(th[ix]>=mn)).all(1)]
        if not len(ix): continue
        t=T[ix].astype(float)
        # 進む向きの線と、横切る向き・上下の線（柱が線の間に入っても見つかるように）
        R=[(a+n*w+[0,h,0],d) for w in W for h in Hh];ns=max(1,int(l/1.5))
        R+=[(a+d*(j+.5)/ns-n*WW+[0,h,0],n*WW*2) for j in range(ns) for h in [q+.15 for q in Hh[:-1]]]
        e1=t[:,1]-t[:,0];e2=t[:,2]-t[:,0];bad=np.zeros(len(t),bool)
        for q,D in R:
            p=np.cross(D,e2);dt=(e1*p).sum(1);s=q-t[:,0]
            with np.errstate(all='ignore'): u=(s*p).sum(1)/dt;c=np.cross(s,e1);v=(D*c).sum(1)/dt;w=(e2*c).sum(1)/dt
            bad|=(np.abs(dt)>1e-9)&(u>=0)&(v>=0)&(u+v<=1)&(w>=0)&(w<=1)
        for i in np.where(bad)[0]:
            g_=[(u,v) for u in np.linspace(0,1,13) for v in np.linspace(0,1,13) if u+v<=1.001];pt=np.array([t[i][0]*(1-u-v)+t[i][1]*u+t[i][2]*v for u,v in g_]);z_=(pt-a)@d/(l*l)*1.;yy=pt[:,1]-(a[1]+(b[1]-a[1])*np.clip(z_,0,1));k_=(z_>-.02)&(z_<1.02)&(yy>.5)&(yy<4.3);off=float(np.abs((pt-a)@n)[k_].min()) if k_.any() else 9.;G.setdefault((round((a[0]+b[0])/2/10),round((a[2]+b[2])/2/10)),[]).append((os.path.basename(P[ix[i]])[-26:],tuple(int(x) for x in K[ix[i]]),(a+b)[0]/2,(a+b)[1]/2,(a+b)[2]/2,off))
import collections
json.dump([[g[0][2:5],len(g),round(min(x[5] for x in g),2),collections.Counter((x[0],x[1]) for x in g).most_common(3)] for g in G.values()],open(f'/tmp/sweep_{I}.json','w'))
print('当たる所',len(G))
