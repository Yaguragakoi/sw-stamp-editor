# 仕上がった out5 の線路を直接足し引きする道具。レール・枕木は既存の区間から写した見本で敷く。
#  T=Trk(O); T.near((x,z),y) → 節; T.remove([節…]); T.add(P, a=節|None, b=節|None); T.save()
import sys,re,os,collections,pickle;sys.path[:0]=['/home/claude/yk','/home/claude/models'];_a=sys.argv;sys.argv=['x']
import numpy as np,geo,dem;from dem import center;sys.argv=_a
from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components as cc
XZ=[0,2]
def isrow(c): c=c.astype(int);return (c[:,0]>70)&(np.abs(c-[79,71,71]).max(1)>3)&(np.abs(c-[101,92,91]).max(1)>3)&(np.abs(c-[98,96,92]).max(1)>3)
def local(P0,P1,v): d=P1-P0;l=np.hypot(*d[XZ]);u=d[XZ]/l;w=v-P0;al=w[...,0]*u[0]+w[...,2]*u[1];la=-w[...,0]*u[1]+w[...,2]*u[0];return np.stack([al/l,la,w[...,1]-al/l*d[1]],-1)
def comps(y,r=2):
    uq,ix=np.unique(y.reshape(-1,3).round(r),axis=0,return_inverse=True);ix=ix.reshape(-1,3);k,lb=cc(coo_matrix((np.ones(2*len(ix)),(np.r_[ix[:,0],ix[:,1]],np.r_[ix[:,1],ix[:,2]])),shape=(len(uq),)*2),directed=False);return uq,ix,k,lb
class Trk:
    def __init__(s,O):
        s.O=O.rstrip('/');s.X={};s.p={};s.l={};s.GM={};s.new=collections.defaultdict(list);s.dx=set();s.dm=set();s.nid=0
        for f in os.listdir(s.O+'/data/tiles'):
            m=re.match(r'arid_island_(\d+)_(\d+)\.xml$',f)
            if not m: continue
            k=(int(m[1]),int(m[2]));x=open(f'{s.O}/data/tiles/{f}').read();c=center(*k)
            for m in re.finditer(r'<track id="([^"]*)"[^>]*>(.*?)</track>',x,re.S):
                t=dict(re.findall(r'(\d\d)="([^"]*)"',re.search(r'<transform([^>]*)',m[2])[1]));n=(k,m[1]);s.p[n]=np.array([float(t.get('30',0))+c[0],float(t.get('31',0)),float(t.get('32',0))+c[1]]);s.l[n]=[(k,q) for q in re.findall(r'<link id="([^"]*)"',m[2])]
        B=collections.defaultdict(list)
        for n,p in s.p.items():
            if len(s.l[n])==1: B[tuple(np.round(p[XZ]).astype(int))].append(n)
        s.tw={}
        for n,p in s.p.items():   # タイルの境目の相手
            if len(s.l[n])!=1: continue
            q=np.round(p[XZ]).astype(int);z=[m for a in(-1,0,1) for b in(-1,0,1) for m in B.get((q[0]+a,q[1]+b),[]) if m[0]!=n[0] and np.linalg.norm(s.p[m]-p)<.6]
            if z: s.tw[n]=min(z,key=lambda m:np.linalg.norm(s.p[m]-p))
        s.tpl=pickle.load(open('/home/claude/trk/tpl.pkl','rb')) if os.path.exists('/home/claude/trk/tpl.pkl') else None
    def nb(s,n):   # つながる先（境目をまたぐ）
        r=list(s.l[n])
        if n in s.tw: r+=[m for m in s.l[s.tw[n]]]
        return r
    def deg(s,n): return len(s.nb(n))
    def near(s,q,y=None,deg=None): c=[n for n in s.p if abs(s.p[n][0]-q[0])<60 and abs(s.p[n][2]-q[1])<60 and (y is None or abs(s.p[n][1]-y)<2.5) and (deg is None or len(s.l[n])==deg)];return min(c,key=lambda n:np.hypot(s.p[n][0]-q[0],s.p[n][2]-q[1]))
    def walk(s,a,b,L=1e9,stop=True):   # a→b の向きに、分岐・行き止まりまで
        I=[a,b];d=np.linalg.norm(s.p[b]-s.p[a])
        while d<L:
            f=[m for m in s.nb(I[-1]) if m!=I[-2] and m!=s.tw.get(I[-2]) and not (I[-2] in s.tw and s.tw[I[-2]]==m)]
            if not f or (len(f)>1 and stop): break
            v=s.p[I[-1]]-s.p[I[-2]];n=max(f,key=lambda m:(s.p[m]-s.p[I[-1]])@v/(np.linalg.norm(s.p[m]-s.p[I[-1]])+1e-9))
            if n in I: break
            d+=np.linalg.norm(s.p[n]-s.p[I[-1]]);I.append(n)
        return I,d
    def mesh(s,k):
        if k not in s.GM:
            x=s.xml(k);G={};dem.M=s.O+'/'
            for p in sorted(set(re.findall(r'file_name="(meshes/sw_rails/[^"]*tracks_rl_\d+\.mesh)"',x))):
                if os.path.exists(s.O+'/'+p): t,c=dem.load(p);c=np.asarray(c);G[p]=[np.asarray(t,float)+[center(*k)[0],0,center(*k)[1]],(c[:,0] if c.ndim==3 else c)[:,:3]]
            s.GM[k]=G
        return s.GM[k]
    def xml(s,k):
        if k not in s.X: s.X[k]=open(f'{s.O}/data/tiles/arid_island_{k[0]}_{k[1]}.xml').read()
        return s.X[k]
    def segs(s,skip=()): return [(a,b) for a in s.l for b in s.l[a] if a<b and a not in skip and b not in skip]
    def remove(s,ns):   # 節と、その前後のレール・枕木を消す
        gone=set(ns);sg=[(a,b) for a in gone for b in s.l[a]];sg={tuple(sorted(z)) for z in sg};K={z[0][0] for z in sg};Pa=np.array([s.p[a][XZ] for a,b in sg]);Pb=np.array([s.p[b][XZ] for a,b in sg]);ym=np.mean([s.p[a][1] for a,b in sg]);lo=np.minimum(Pa,Pb).min(0)-3;hi=np.maximum(Pa,Pb).max(0)+3
        ot=[z for z in s.segs(gone) if (np.minimum(s.p[z[0]],s.p[z[1]])[XZ]<hi+3).all() and (np.maximum(s.p[z[0]],s.p[z[1]])[XZ]>lo-3).all() and tuple(sorted(z)) not in sg];Oa=np.array([s.p[a][XZ] for a,b in ot]).reshape(-1,2);Ob=np.array([s.p[b][XZ] for a,b in ot]).reshape(-1,2)
        def ds(A,B,w):
            r=np.full(len(w),99.)
            for a,b in zip(A,B): d=b-a;t=np.clip((w-a)@d/(d@d),0,1);r=np.minimum(r,np.hypot(*(w-a-t[:,None]*d).T))
            return r
        nr=ns_=0
        for k in K:
            for p,g in s.mesh(k).items():
                t,c=g;ct=t.mean(1);m=np.where((ct[:,XZ]>lo).all(1)&(ct[:,XZ]<hi).all(1)&(np.abs(ct[:,1]-ym)<8))[0]
                if not len(m): continue
                v=t[m].reshape(-1,3)[:,XZ];d=ds(Pa,Pb,v).reshape(-1,3);e=ds(Oa,Ob,v).reshape(-1,3);r=isrow(c[m]);rm=r&(np.abs(d-.93)<.22).all(1)&~(np.abs(e-.93)<.2).all(1);nr+=int(rm.sum());q=np.where(~r)[0]
                if len(q):
                    uq,ix,n,lb=comps(t[m][q]);cn=np.bincount(lb);cp=np.stack([np.bincount(lb,uq[:,z])/cn for z in(0,2)],1);z=(ds(Pa,Pb,cp)<.12)&(ds(Oa,Ob,cp)>.2);rm[q[z[lb[ix[:,0]]]]]=True;ns_+=int(z.sum())
                if rm.any(): z=np.ones(len(t),bool);z[m[rm]]=False;s.GM[k][p]=[t[z],c[z]];s.dm.add((k,p))
        for n in gone:
            for b in s.l[n]:
                if b in s.l and n in s.l[b]: s.l[b].remove(n);s.dx.add(b[0])
            s.dx.add(n[0]);del s.l[n],s.p[n];s.tw={a:b for a,b in s.tw.items() if a!=n and b!=n}
        return nr,ns_
    def split(s,a,b,f):   # 節 a–b の間（割合 f）に節を足す。レールはそのまま
        w=(a[0],f'swt1_x{s.uid()}');s.p[w]=s.p[a]+(s.p[b]-s.p[a])*f;s.l[w]=[a,b];s.l[a][s.l[a].index(b)]=w;s.l[b][s.l[b].index(a)]=w;s.dx.add(a[0]);return w
    def unlink(s,a,b):   # 節は残して、a–b のつながりとレールだけ外す：真ん中に仮の節を入れて消す
        m=(a[0],f'tmp{len(s.p)}');s.p[m]=(s.p[a]+s.p[b])/2;s.l[m]=[a,b];s.l[a][s.l[a].index(b)]=m;s.l[b][s.l[b].index(a)]=m;return s.remove([m])
    def add(s,P,a=None,b=None,ta=None,tb=None,node=True):   # P：点の列（両端を含む）。a,b：つなぐ節
        P=np.array(P,float);Q=[P[0]]
        for u,v in zip(P[:-1],P[1:]):   # タイルの境目で切る
            t=[]
            for ax in(0,2):
                g=np.arange(np.ceil(min(u[ax],v[ax])/1000)*1000,max(u[ax],v[ax])+1e-9,1000.)
                t+=[(z-u[ax])/(v[ax]-u[ax]) for z in g if abs(v[ax]-u[ax])>1e-9]
            for z in sorted(t):
                if .02<z<.98: Q.append(u+(v-u)*z)
            Q.append(v)
        P=np.array(Q);tl=lambda q:(2+int(q[0]//1000),3+int(q[2]//1000));n=len(P);T=[]
        for i in range(n): d=P[min(n-1,i+1)]-P[max(0,i-1)];d=d[XZ];T.append(d/np.hypot(*d))
        if ta is not None: T[0]=np.array(ta)/np.hypot(*ta)
        if tb is not None: T[-1]=np.array(tb)/np.hypot(*tb)
        prev=None;first=None;ids=[]
        for i in range(n-1):
            k=tl((P[i]+P[i+1])/2)
            if i==0 and a is not None and len(s.l[a])>1: k=a[0]      # 途中の節から分かれるときは、その節のタイルに置く（境目の相手は行き止まりどうしだけ）
            if i==n-2 and b is not None and len(s.l[b])>1 and n>2: k=b[0]
            def mk(j):
                w=(k,f'swt1_x{s.uid()}');s.p[w]=P[j].copy();s.l[w]=[];s.dx.add(k);return w
            if i==0: u=a if a is not None else mk(0)
            elif prev[0]!=k: u=mk(i);s.tw[prev]=u;s.tw[u]=prev
            else: u=prev
            if i==0 and u[0]!=k: w=mk(0);s.tw[u]=w;s.tw[w]=u;u=w
            v=b if (i==n-2 and b is not None and b[0]==k) else mk(i+1)
            if i==n-2 and b is not None and b[0]!=k: s.tw[v]=b;s.tw[b]=v
            s.l[u].append(v);s.l[v].append(u);s.dx|={u[0],v[0]};ids+=[u,v];prev=v;s.sweep(k,P[i],P[i+1],T[i],T[i+1])
        return ids
    def uid(s): s.nid+=1;return f'{s.tag}{s.nid}'
    tag='a'
    def sweep(s,k,A,B,ua,ub):
        z,c=s.tpl['rail'];e=z[...,0]>.5;u=np.where(e[...,None],ub,ua);q=np.where(e[...,None],B,A).copy();q[...,0]+=-u[...,1]*z[...,1];q[...,2]+=u[...,0]*z[...,1];q[...,1]+=z[...,2];s.new[k].append((q,c));l=np.hypot(*(B-A)[XZ]);u=(B-A)[XZ]/l;n=max(1,int(round(l)))
        for i in range(n):
            f=(i+.5)/n;o=A+(B-A)*f;y,c=s.tpl['slp'][(i*7+int(o[0]*3))%len(s.tpl['slp'])];sl=(B-A)[1]/l;q=np.empty(y.shape);q[...,0]=o[0]+u[0]*y[...,0]-u[1]*y[...,1];q[...,2]=o[2]+u[1]*y[...,0]+u[0]*y[...,1];q[...,1]=o[1]+y[...,2]+sl*y[...,0];s.new[k].append((q,c))
    def order(s):   # 根元を 1 番目に
        n=0
        for a in s.l:
            if len(s.l[a])==3 and a[0] in s.dx and any('swt1_x' in m[1] for m in s.l[a]+[a]):
                u=[(s.p[b]-s.p[a])[XZ] for b in s.l[a]];u=[x/np.hypot(*x) for x in u];st=min(range(3),key=lambda i:sum(u[i]@u[j] for j in range(3) if j!=i))
                if st: x=s.l[a].pop(st);s.l[a].insert(0,x);n+=1
        return n
    def save(s):
        for k,L in s.new.items():
            t=np.concatenate([q for q,_ in L])-[center(*k)[0],0,center(*k)[1]];c=np.concatenate([c for _,c in L]).astype(np.uint8);x=s.xml(k);i=90
            for a in range(0,len(t),20000):
                while f'tracks_rl_{i}.mesh' in x or os.path.exists(f'{s.O}/meshes/sw_rails/arid_island_{k[0]}_{k[1]}_tracks_rl_{i}.mesh'): i+=1
                p=f'meshes/sw_rails/arid_island_{k[0]}_{k[1]}_tracks_rl_{i}.mesh';geo.write_mesh(t[a:a+20000],c[a:a+20000],s.O+'/'+p);e=f'\t\t<mesh id="swtm_rl_{i}" file_name="{p}">\n\t\t\t<transform/>\n\t\t</mesh>\n';x=x.replace('\t</meshes>',e+'\t</meshes>',1);i+=1
            s.X[k]=x;s.dx.add(k)
        for k,p in s.dm: t,c=s.GM[k][p];geo.write_mesh(t-[center(*k)[0],0,center(*k)[1]],c.astype(np.uint8),'/tmp/trk.mesh');os.unlink(s.O+'/'+p);open(s.O+'/'+p,'wb').write(open('/tmp/trk.mesh','rb').read())
        for k in s.dx:
            x=s.xml(k);c=center(*k);b='';
            for n in s.l:
                if n[0]==k: q=s.p[n];b+=f'\t\t<track id="{n[1]}">\n\t\t\t<transform 30="{q[0]-c[0]:.4f}" 31="{q[1]:.4f}" 32="{q[2]-c[1]:.4f}"/>\n\t\t\t<links>\n'+''.join(f'\t\t\t\t<link id="{m[1]}"/>\n' for m in s.l[n])+'\t\t\t</links>\n\t\t</track>\n'
            b='\t<train_tracks>\n'+b+'\t</train_tracks>' if b else '\t<train_tracks/>';x,z=re.subn(r'\t<train_tracks>.*?\t</train_tracks>|\t<train_tracks/>',lambda m:b,x,count=1,flags=re.S);assert z==1,k;f=f'{s.O}/data/tiles/arid_island_{k[0]}_{k[1]}.xml'
            if os.path.exists(f): os.unlink(f)
            open(f,'w').write(x)
        bad=[(n,m) for n in s.l for m in s.l[n] if m not in s.l or n not in s.l[m]];assert not bad,bad[:4];print('保存：タイル',len(s.dx),'新しい網',len(s.new),'直した網',len(s.dm))
def curve(a,ta,b,tb,step=8.,k=1.):   # 両端の向きに合う曲線
    a,b=np.array(a,float),np.array(b,float);D=np.linalg.norm(b-a);ta=np.array([ta[0],0,ta[1]])/np.hypot(*ta)*D*k;tb=np.array([tb[0],0,tb[1]])/np.hypot(*tb)*D*k;n=max(3,int(round(D/step)));t=np.linspace(0,1,n+1)[:,None];return (2*t**3-3*t**2+1)*a+(t**3-2*t**2+t)*ta+(-2*t**3+3*t**2)*b+(t**3-t**2)*tb
