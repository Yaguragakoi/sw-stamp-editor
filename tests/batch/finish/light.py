# 線路のメッシュを軽くする：まっすぐな所のレールをつなぎ、見えない面（レールの底・頭の下）を省き、枕木を 26 → 18 三角形に。見た目の形は変えない
import sys,os,re,glob,collections;sys.path[:0]=['/home/claude/yk','/home/claude/models']
import numpy as np,geo,dem
O=sys.argv[1].rstrip('/');M='/home/claude/mod';TOL=.007;LMAX=16.
RA,HD,TP,SL,MD=(78,53,51),(77,79,78),(178,178,179),(79,71,71),(101,92,91);code=lambda C:C[:,0].astype(np.int64)*65536+C[:,1]*256+C[:,2];c1=lambda c:c[0]*65536+c[1]*256+c[2]
FC=[RA]*3+[HD,TP,HD]+[RA]*3;NF=len(FC);TPI=4;   # rail.js の railAlong と同じ並び（底と頭の下の 3 面は、もう作られていない）
PR=np.repeat([c1(c) for c in FC],2);PS=np.array([c1(SL)]*4+[c1(MD)]*2+[c1(SL)]*20);DROP=set()
def quads(T):
    """(2k,3,3) → 四角形 (k,4,3)：q0 q1 q2 q3"""
    a,b=T[::2],T[1::2];s1=(np.abs(a[:,1:2]-b).max(2)<1e-6).any(1);q1=np.where(s1[:,None],a[:,2],a[:,1]);q2=np.where(s1[:,None],a[:,1],a[:,2]);s2=np.abs(b[:,1]-q2).max(1)<1e-6;q3=np.where(s2[:,None],b[:,2],b[:,1]);return np.stack([a[:,0],q1,q2,q3],1),~s1
def tris(Q,flip):
    """裏表は元の三角形に合わせる"""
    a=np.where(flip[:,None,None],np.stack([Q[:,0],Q[:,1],Q[:,2]],1),np.stack([Q[:,0],Q[:,2],Q[:,1]],1));b=np.where(flip[:,None,None],np.stack([Q[:,0],Q[:,2],Q[:,3]],1),np.stack([Q[:,0],Q[:,3],Q[:,2]],1));return np.stack([a,b],1).reshape(-1,3,3)
def light(T,C):
    n=len(T);k=code(C.astype(np.int64));mR=np.ones(n,bool);mS=np.ones(n,bool)
    for j,v in enumerate(PR): mR[:n-j]&=k[j:]==v;mR[n-j:]=0
    for j,v in enumerate(PS): mS[:n-j]&=k[j:]==v;mS[n-j:]=0
    OT=[];OC=[];i=0;keep=np.ones(n,bool);seg=[];slp=[];run=[]
    while i<n:
        if mR[i]:
            a=i
            while i<n and mR[i]: i+=2*NF
            i=min(i,n);run.append((a,(i-a)//(2*NF)))
        elif mS[i]: slp.append(i);i+=26
        else: i+=1
    FCa=np.array(FC,np.uint8);use=[f for f in range(NF) if f not in DROP]
    for a,m in run:
        Q,fl=quads(T[a:a+2*NF*m]);Q=Q.reshape(m,NF,4,3);fl=fl.reshape(m,NF)
        # つながりの確かめ
        ok=np.abs(Q[:-1,TPI,1]-Q[1:,TPI,0]).max(1)<1e-4 if m>1 else np.ones(0,bool);p=np.concatenate([Q[:,TPI,0]*.5+Q[:,TPI,3]*.5,Q[-1:,TPI,1]*.5+Q[-1:,TPI,2]*.5]);v=0;keep[a:a+2*NF*m]=0
        while v<m:
            w=v+1;hi=min(m,v+40)
            while w<hi and ok[w-1]:
                d=p[w+1]-p[v];L=np.linalg.norm(d)
                if L>LMAX or L<1e-6: break
                r=p[v+1:w+1]-p[v];e=np.linalg.norm(np.cross(r,d/L),axis=1).max()
                if e>TOL: break
                w+=1
            q=np.stack([Q[v,use,0],Q[w-1,use,1],Q[w-1,use,2],Q[v,use,3]],1);OT.append(tris(q,fl[v,use]));OC.append(np.repeat(FCa[use],2,0));v=w
    if slp:
        s=np.array(slp);idx=s[:,None]+np.arange(26);t=T[idx];keep[idx.ravel()]=0
        Q,f=quads(t[:,:10].reshape(-1,3,3));Q=Q.reshape(-1,5,4,3);f=f.reshape(-1,5);B,fb=quads(t[:,10:14].reshape(-1,3,3));B=B.reshape(-1,2,4,3);fb=fb.reshape(-1,2)
        q0=np.stack([Q[:,0,0],Q[:,0,1],Q[:,1,2],Q[:,1,3]],1);q2=np.stack([Q[:,3,0],Q[:,3,1],Q[:,4,2],Q[:,4,3]],1);col=lambda c,n_:np.tile(np.array(c,np.uint8),(n_,1))
        for q,ff,c in((q0,f[:,0],SL),(Q[:,2],f[:,2],MD),(q2,f[:,4],SL),(B[:,0],fb[:,0],SL),(B[:,1],fb[:,1],SL)): r=tris(q,ff);OT.append(r);OC.append(col(c,len(r)))
        # 前後の面（扇形 4 枚）：もとの扇形 6 枚の頂点から
        for g0 in(14,20):
            F_=t[:,g0:g0+6];o=F_[:,0,0]
            def other(tri,ref,want_new):  # tri=(I,z,L) か (I,L,z)
                pass
            ref=[Q[:,0,0],Q[:,1,3],Q[:,3,0],Q[:,4,3]] if g0==14 else [Q[:,0,1],Q[:,1,2],Q[:,3,1],Q[:,4,2]];end=None
            last=F_[:,5];d=np.linalg.norm(last[:,1:]-ref[3][:,None],axis=2);end=np.where((d[:,0]>d[:,1])[:,None],last[:,1],last[:,2]);nr=np.cross(F_[:,0,2]-F_[:,0,0],F_[:,0,1]-F_[:,0,0]);poly=ref+[end]
            for u,v_ in zip(poly[:-1],poly[1:]):
                r=np.stack([o,u,v_],1);n2=np.cross(r[:,2]-r[:,0],r[:,1]-r[:,0]);bad=(n2*nr).sum(1)<0;r[bad]=r[bad][:,[0,2,1]];OT.append(r);OC.append(col(SL,len(r)))
    A=np.concatenate([T[keep]]+OT);D=np.concatenate([C[keep]]+OC);return A,D,len(run),len(slp)
if __name__=='__main__':
    mk=O+'/_light_done'
    if os.path.exists(mk): sys.exit('もう軽くしてある')   # 2 回かけると形が崩れる
    open(mk,'w').write('1')
    tot=[0,0];G=collections.defaultdict(list)
    for f in glob.glob(O+'/meshes/sw_rails/*_tracks_*.mesh'): m=re.match(r'(.*_tracks_[0-9a-z]+)_(\d+)\.mesh$',os.path.basename(f));G[m[1]].append(int(m[2]))
    G={}   # 線路はエディタ（rail.js）が作る時点で軽くしてある。ここで二重に軽くすると、レールの側面を取りちがえて消してしまう
    for g,ks in sorted(G.items()):
        if f'{g}_' not in open(f"{O}/data/tiles/arid_{re.search(r'island_[0-9]+_[0-9]+',g)[0]}.xml").read(): continue   # もう使っていない線路
        _x=open(f"{O}/data/tiles/arid_{re.search(r'island_[0-9]+_[0-9]+',g)[0]}.xml").read();ks=sorted(k for k in ks if f'{g}_{k}.mesh' in _x);T=[];C=[];dem.M=O+'/'
        for k in ks: t,c=dem.load(f'meshes/sw_rails/{g}_{k}.mesh');c=np.asarray(c);T.append(np.asarray(t,float));C.append((c[:,0] if c.ndim==3 else c)[:,:3].astype(np.uint8))
        T=np.concatenate(T);C=np.concatenate(C);A,D,nr,ns=light(T,C);tot[0]+=len(T);tot[1]+=len(A)
        tile=re.search(r'island_\d+_\d+',g)[0];xf=f'{O}/data/tiles/arid_{tile}.xml';s=open(xf).read();N=(len(A)-1)//21840+1
        assert N<=len(ks),(g,N,len(ks))
        for k in range(N): geo.write_mesh(A[k*21840:(k+1)*21840],D[k*21840:(k+1)*21840],f'{O}/meshes/sw_rails/{g}_{k}.mesh')
        for k in ks[N:]: s,q=re.subn(r'[\t ]*<mesh [^>]*file_name="meshes/sw_rails/'+re.escape(f'{g}_{k}')+r'\.mesh"[^>]*>[\s\S]*?</mesh>[\t ]*\r?\n?','',s);assert q==1,(g,k,q);os.remove(f'{O}/meshes/sw_rails/{g}_{k}.mesh')
        open(xf,'w').write(s)
    print('線路の三角形',tot[0],'→',tot[1])
    # 架線柱：細い部材の小口（1 辺 7 cm 以下の面）は見えないので省く
    a0=a1=0
    for f in glob.glob(O+'/meshes/sw_rails/*poles*.mesh'):
        dem.M=O+'/';T,C=dem.load(os.path.relpath(f,O));T=np.asarray(T,float);C=np.asarray(C);C=(C[:,0] if C.ndim==3 else C)[:,:3].astype(np.uint8);L=np.linalg.norm(T-np.roll(T,1,1),axis=2).max(1);k=L>.115;a0+=len(T);a1+=int(k.sum())
        if not k.all() and k.any(): geo.write_mesh(T[k],C[k],f)
    print('架線柱の三角形',a0,'→',a1)
