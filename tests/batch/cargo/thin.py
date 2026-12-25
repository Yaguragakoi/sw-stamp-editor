# 貨物駅の飾りのコンテナを間引いて作業場所を空ける（見た目と当たり）→ 出現場所を選び直す。 thin.py <out>
import sys;OUT=sys.argv[1].rstrip('/');sys.argv=['x'];sys.path[:0]=['/home/claude/cargo','/home/claude/trk']
import json,re,os,numpy as np,spots
from delcomp import rphys,wphys;import dem,geo
from dem import center
import collections
spots.O=OUT
CF={'sumi':dict(rng=(176,640),pat='sxf',row=17.6),'suit':dict(rng=(236,640),pat='sxf',row=17.6),'yoky':dict(rng=(127.5,345),keep=(272,345),pat='sxi',row=17.6),'ngyy':dict(rng=(134,312),keep=(244,312),pat='sxi',row=17.6)}
R={}
for n,c in CF.items():
    y=json.load(open(f'/home/claude/cargo/y_{n}.json'));o,u,e=map(np.array,(y['o'],y['u'],y['e']));S=y['S'];a0,a1=c['rng'];big=y['L']>500
    K=sorted({(2+int(p[0]//1000),3+int(p[1]//1000)) for q in np.arange(a0,a1,20) for d in(0,20) for p in[o+u*q+e*d]});tot=0
    # 作業台の看板（奥行きの範囲）はよける：作業台の位置から
    B=[]
    for k in K:
        s=open(f'{OUT}/data/tiles/arid_island_{k[0]}_{k[1]}.xml').read();q0=np.array(center(*k),float)
        for t in re.findall(r'file_name="meshes/workbench\.mesh"[^>]*>\s*<transform([^>]*)/>',s):
            m=dict(re.findall(r'(\d\d)="([^"]*)"',t));p=np.array([float(m['30']),float(m['32'])])+q0-o;a,d=p@u,p@e
            if a0-30<a<a1+30 and 0<d<35: B.append(a)
    B=np.array(B)
    if 'keep' in c:
        b0=[*(o+u*0),*(o+u*y['L']+e*30)];T,_,N=spots.topv.scene(OUT,min(b0[0],b0[2])-2,max(b0[0],b0[2])+2,min(b0[1],b0[3])-2,max(b0[1],b0[3])+2);q=T[:,:,[0,2]]-o;a=q@u;d=q@e;h=T[:,:,1]-S
        m=(d>14.5).all(1)&(d<20.4).all(1)&(h>.1).all(1)&(h<2.7).all(1);oc=np.zeros(4000,bool)
        for i,j in zip(a[m].min(1),a[m].max(1)): oc[int(max(0,i*10)):int(max(0,j*10))+1]=True
        q=[g for g in range(1500,3300) if not oc[g-2:g+3].any()];g=min(q,key=lambda g:abs(g/10-c['keep'][0]))/10;print(n,'残す境目',c['keep'][0],'→',g);c['keep']=(g,c['keep'][1])
    for k in K:
        s=open(f'{OUT}/data/tiles/arid_island_{k[0]}_{k[1]}.xml').read();q0=np.array([center(*k)[0],0,center(*k)[1]],float)
        for p in sorted(set(re.findall(r'file_name="(meshes/sw_land/[^"]*_'+c['pat']+r'[^"]*)"',s))):
            me=p.endswith('.mesh')
            if me: dem.M=OUT+'/';T,C=dem.load(p);T=np.asarray(T,float);C=np.asarray(C);C=(C[:,0] if C.ndim==3 else C)[:,:3]
            else: T=np.concatenate(rphys(OUT+'/'+p)).astype(float)
            W=T+q0;q=W[:,:,[0,2]]-o;a=q@u;d=q@e;h=W[:,:,1]-S
            m=(a>a0).all(1)&(a<a1).all(1)&(d>7.0).all(1)&(d<20.35).all(1)&(h>-.4).all(1)&(h<8.4).all(1)
            m&=(h.max(1)>.06)|((C.astype(int).sum(1)<240) if me else False)   # 平らなタイヤの底も
            if 'keep' in c: m&=~((a.mean(1)>c['keep'][0])&(d.min(1)>12))
            if len(B): m&=~(np.abs(a.mean(1)[:,None]-B[None])<4.5).any(1)
            if not m.any(): continue
            tot+=int(m.sum());os.unlink(OUT+'/'+p)
            if me: geo.write_mesh(T[~m],C[~m].astype(np.uint8),OUT+'/'+p)
            else: A=T[~m];wphys([A[i:i+20000] for i in range(0,len(A),20000)],OUT+'/'+p)
    w=lambda a,d:o+u*a+e*d;cn=np.array([w(0,0),w(y['L']+30,0),w(0,52),w(y['L']+30,52)]);b=(cn[:,0].min()-5,cn[:,0].max()+5,cn[:,1].min()-5,cn[:,1].max()+5)
    T,_,N=spots.topv.scene(OUT,*b);kk=np.array([not re.search('wire|_cat_',x) for x in N]);T=T[kk];F=spots.phys(*b);G=spots.L.Grid(T,(b[0],b[2],b[1],b[3]));GP=spots.L.Grid(F,(b[0],b[2],b[1],b[3]))
    want=[122.+28*j for j in range(20)] if big else np.arange(a0+6,c['keep'][0]-4,12.5);A=[];why=collections.Counter()
    for q in want:
        for dl in sorted(np.arange(-12,12.5,.5) if big else np.arange(-4,4.5,.5),key=abs):
            r=spots.ok(T,F,G,GP,w(q+dl,c['row']),u,S,A,gap=2.);why[r]+=1
            if not r: A.append(w(q+dl,c['row']));break
    R[n]=[list(map(float,p)) for p in A];print(n,'消した三角形',tot,'出現',len(A),dict(why))
json.dump(R,open('/home/claude/cargo/rail_spots2.json','w'))
