# 地形の高さを面に合わせる：pad(O, 関数 f(x,z)→(目標の高さ, 重み 0..1), 範囲, 色, 上げる/下げる)
import sys,re,os,struct;sys.path[:0]=['/home/claude/yk','/home/claude/models'];_a=sys.argv;sys.argv=['x']
import numpy as np,geo,dem;from dem import center;sys.argv=_a
exec(open('/home/claude/port/ngycut.py').read().split("X0,X1")[0].split("sys.argv=['x']\n",1)[1])
def sub(T,C,near,mx):
    out=[];oc=[];st=T;sc=C
    for _ in range(14):
        e=np.linalg.norm(st[:,[1,2,0]]-st,axis=2);k=near(st)&(e.max(1)>mx);out.append(st[~k]);oc.append(sc[~k]);st=st[k];sc=sc[k]
        if not len(st): break
        j=e[k].argmax(1);r=np.arange(len(st));a,b,c=st[r,j],st[r,(j+1)%3],st[r,(j+2)%3];m=(a+b)/2;st=np.concatenate([np.stack([a,m,c],1),np.stack([m,b,c],1)]);sc=np.concatenate([sc,sc])
    return np.concatenate(out+[st]),np.concatenate(oc+[sc])
def terr(O,k): return sorted(set(re.findall(r'file_name="(meshes/sw_(?:roads|real)/[^"]*)"',open(f'{O}/data/tiles/arid_island_{k[0]}_{k[1]}.xml').read())))
def pad(O,k,f,box,col=None,mx=8.,colw=.98,nf=None,cf=None):
    """box=(x0,x1,z0,z1)。f(頂点 (n,3))→(高さ,重み)。重みが colw 以上の三角形は col に塗る"""
    o=np.array([center(*k)[0],0,center(*k)[1]]);x0,x1,z0,z1=box;big=[]
    for p in terr(O,k):
        q=O+'/'+p if os.path.exists(O+'/'+p) else '/home/claude/mod/'+p
        if not os.path.exists(q): continue
        me=p.endswith('.mesh')
        if me: dem.M=q[:-len(p)];T,C=dem.load(p);T=np.asarray(T,float)+o;C=np.asarray(C);C=(C[:,0] if C.ndim==3 else C)[:,:3]
        else: L=rphys(q);T=np.concatenate(L).astype(float)+o;C=np.zeros((len(T),3),np.uint8)
        near=lambda t:(t[:,:,0].max(1)>x0)&(t[:,:,0].min(1)<x1)&(t[:,:,2].max(1)>z0)&(t[:,:,2].min(1)<z1);g=near(T)
        if not g.any(): continue
        n0=len(T);t,c=sub(T[g],C[g],nf or near,mx);v=t.reshape(-1,3);h,w=f(v);v[:,1]+=(h-v[:,1])*w;t=v.reshape(-1,3,3)
        if col is not None: m=(w.reshape(-1,3)>=colw).all(1);c=c.copy();c[m]=(np.array(col)*np.random.default_rng(1).uniform(.97,1.03,(int(m.sum()),1))).astype(np.uint8)
        if cf is not None and me: c=cf(t,c.copy())
        A,B=T[~g]-o,C[~g]
        if me:
            os.makedirs(os.path.dirname(O+'/'+p),exist_ok=True)
            try: geo.write_mesh(np.concatenate([A,t-o]),np.concatenate([B,c]).astype(np.uint8),'/tmp/pad.mesh');parts=[(p,open('/tmp/pad.mesh','rb').read())]
            except AssertionError:
                parts=[]
                if len(A): geo.write_mesh(A,B.astype(np.uint8),'/tmp/pad.mesh');parts.append((p,open('/tmp/pad.mesh','rb').read()))
                xf=f'{O}/data/tiles/arid_island_{k[0]}_{k[1]}.xml';x=open(xf).read()
                for i in range(0,len(t),20000):
                    n=0
                    while True:
                        q2=f'{p[:-5]}_pd{n}.mesh'
                        if q2 not in x and not any(q2==a for a,_ in parts): break
                        n+=1
                    geo.write_mesh(t[i:i+20000]-o,c[i:i+20000].astype(np.uint8),'/tmp/pad.mesh');parts.append((q2,open('/tmp/pad.mesh','rb').read()));m=re.search(r'\t\t<mesh id="([^"]*)" file_name="'+re.escape(p)+r'">.*?</mesh>\n',x,re.S);x=x.replace(m[0],m[0]+m[0].replace(f'id="{m[1]}"',f'id="{m[1]}_pd{n}"').replace(p,q2))
                os.unlink(xf);open(xf,'w').write(x)
            for a,b in parts:
                if os.path.exists(O+'/'+a): os.unlink(O+'/'+a)
                open(O+'/'+a,'wb').write(b)
        else:
            T2=np.concatenate([A,t-o])
            if os.path.exists(O+'/'+p): os.unlink(O+'/'+p)
            wphys([T2[i:i+20000] for i in range(0,len(T2),20000)],O+'/'+p)
        print('  地面',p[-22:],n0,'→',len(A)+len(t))
