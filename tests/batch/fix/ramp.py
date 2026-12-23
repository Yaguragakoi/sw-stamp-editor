# 道路を車の幅で走って、路面の段（12 cm 以上の急な上がり下がり）をさがし、低い側にゆるいスロープを置く → out_ramp
import sys,os,json,collections;O=sys.argv[1].rstrip('/');DRY='--dry' in sys.argv;sys.path[:0]=['/home/claude/yk','/home/claude/models','/home/claude/shin','/home/claude/road','/home/claude/insp'];sys.argv=['x']
import numpy as np,geo;from lib import load,Grid;from shot import E,RO,RM,LO;from dem import center
_g={}
def grid(k):
    if k not in _g:
        if len(_g)>12: _g.pop(next(iter(_g)))
        o=center(*k);T=[]
        for i in(-1,0,1):
            for j in(-1,0,1):
                t,_,K=load(O,(k[0]+i,k[1]+j))
                if len(t): m=~np.isin(K,(7,9))&(t[:,:,0].max(1)>o[0]-502)&(t[:,:,0].min(1)<o[0]+502)&(t[:,:,2].max(1)>o[1]-502)&(t[:,:,2].min(1)<o[1]+502);T.append(t[m])
        T=np.concatenate(T) if T else np.zeros((0,3,3),np.float32);_g[k]=(Grid(T,(o[0]-500,o[1]-500,o[0]+500,o[1]+500)) if len(T) else None)
    return _g[k]
def H(P,y):
    r=np.full(len(P),np.nan);K=np.c_[2+np.floor(P[:,0]/1000),3+np.floor(P[:,1]/1000)].astype(int)
    for k in {tuple(q) for q in K}:
        m=(K==k).all(1);g=grid(k)
        if g is not None: h=g.tops(P[m],y[m]+1.1);r[m]=np.where(h>-1e8,h,np.nan)
    return r
R=[];ST=.4
for p in RO+[LO]:
    q=np.arange(-6,p.L-.2,ST);qq=np.clip(q,0,p.L);ex=q-qq;t0=p.at(min(.5,p.L))-p.at(0);t1=p.at(p.L)-p.at(p.L-.5);t0/=np.hypot(*t0);t1/=np.hypot(*t1);V=np.array([-2.,2.]) if p.W>3 else np.array([0.])
    Z=[]
    for v in V: a=p.at(qq,v)+np.where((ex<0)[:,None],t0,t1)*ex[:,None];Z.append(H(a,p.h(qq)))
    Z=np.array(Z);D=np.diff(Z,axis=1)
    for v,z,d in zip(V,Z,D):
        i=0
        while i<len(d):
            if abs(d[i])>.12 and abs(d[i])<.9:
                s=d[i];j=i
                while j+1<len(d) and np.sign(d[j+1])==np.sign(s) and abs(d[j+1])>.06: j+=1;s+=d[j]
                b0=z[max(0,i-4):i+1];b1=z[j+1:j+6];s=float(np.nanmedian(b1)-np.nanmedian(b0)) if len(b1)>2 and len(b0)>2 else 0.;a=p.at(np.clip(q[i],0,p.L),v)
                if .11<abs(s)<1.2: R.append((p.name,round(float(q[i]),1),float(v),round(float(s),2),[round(float(a[0]),1),round(float(z[i]),2),round(float(a[1]),1)],round((j-i+1)*ST,1)));i=j
            i+=1
R.sort(key=lambda r:-abs(r[3]));print(len(R))
for r in (R[:90] if DRY else []): print(r)
json.dump(R,open('/tmp/ramp.json','w'))
RD={p.name:p for p in RO+[LO]};G=collections.defaultdict(list)
for r in R:
    if r[1]>=2 and abs(r[3])>.2: G[r[0]].append(r)
S={}
for n,L in G.items():
    p=RD[n];sg=np.sign(L[0][3]);q0=min(r[1] for r in L) if sg>0 else min(r[1] for r in L);q1=max(r[1]+r[5] for r in L);vs=np.linspace(-(p.W-.3),p.W-.3,7);s=max(abs(r[3]) for r in L);Ln=max(3.,s*9)
    a,b=(q0-Ln,q1+.3) if sg>0 else (q0-.3,q1+Ln)
    def hh(q):
        P=np.array([p.at(q,v) for v in vs]);return P,H(P,np.full(len(vs),float(p.h(q))))
    Pa,Ha=hh(a);Pb,Hb=hh(b);ok=np.isfinite(Ha)&np.isfinite(Hb)&(np.abs(Ha-np.nanmedian(Ha))<.25)&(np.abs(Hb-np.nanmedian(Hb))<.25);print('スロープ',n,round(a,1),round(b,1),np.round(Ha,2),np.round(Hb,2))
    Ha=np.where(ok,Ha,np.nanmedian(Ha[ok]));Hb=np.where(ok,Hb,np.nanmedian(Hb[ok]));N=max(2,int((b-a)/1.));Q=np.linspace(a,b,N+1);Z=[];X=[]
    for q in Q: u=(q-a)/(b-a);X.append([p.at(q,v) for v in vs]);Z.append(Ha*(1-u)+Hb*u+.02)
    c=p.at((a+b)/2);k=(2+int(c[0]//1000),3+int(c[1]//1000));o=center(*k);V=S.setdefault(k,geo.Soup());w=lambda i,j,d=0:(X[i][j][0]-o[0],Z[i][j]-d,X[i][j][1]-o[1])
    for i in range(N):
        for j in range(len(vs)-1): V.quad(w(i,j),w(i+1,j),w(i+1,j+1),w(i,j+1),(74,76,80),(0,1,0))
        for j,sd in((0,-1),(len(vs)-1,1)): nn=np.array(X[i][j])-np.array(X[i][3]);V.quad(w(i,j),w(i+1,j),w(i+1,j,1.),w(i,j,1.),(112,110,106),(nn[0],0,nn[1]))
od='/home/claude/out_ramp';os.system('rm -rf '+od);os.makedirs(od+'/meshes/sw_coast');INS={}
for k,V in S.items(): t=f'arid_island_{k[0]}_{k[1]}';geo.write_meshes(V,f'{od}/meshes/sw_coast/{t}_r1');geo.write_phys(V,f'{od}/meshes/sw_coast/{t}_r1.phys');INS[t]=dict(meshes=[f'\t\t<mesh id="sxr_0" file_name="meshes/sw_coast/{t}_r1_0.mesh">\n\t\t\t<transform/>\n\t\t</mesh>'],physics_meshes=[f'\t\t<physics_mesh id="sxr_ph" file_name="meshes/sw_coast/{t}_r1.phys">\n\t\t\t<transform/>\n\t\t</physics_mesh>'])
json.dump(INS,open(od+'/insert_ramp.json','w'));print(len(S),'か所のタイル')
