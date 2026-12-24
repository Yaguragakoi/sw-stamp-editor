# 線路の通り道（幅 ±HW、高さ LO〜HI）に少しでも入る三角形を、点ではなく切り取りで厳密に探す。細い三角形も見落とさない。 exact.py <out> [phys]
import sys,re,os,struct;sys.path[:0]=['/home/claude/insp','/home/claude/yk','/home/claude/models'];O=sys.argv[1].rstrip('/')+'/';PH='phys' in sys.argv;sys.argv=['x']
import numpy as np,dem,collections;from ray import tracks;from dem import center
HW,LO,HI=1.6,-.40,.02
def clip(P):
    for ax,s,v in((1,1,HW),(1,-1,-HW),(2,1,HI),(2,-1,LO),(0,-1,0.),(0,1,LL)):
        o=[]
        for a,b in zip(P,P[1:]+P[:1]):
            da,db=s*(a[ax]-v),s*(b[ax]-v)
            if da<=0:o.append(a)
            if da*db<0:o.append(a+(b-a)*(da/(da-db)))
        P=o
        if len(P)<3: return None
    return np.array(P)
files=[f for f in sorted(os.listdir(O+'data/tiles')) if re.match(r'arid_island_\d+_\d+\.xml$',f)];SG=[]
for f in files:
    k=tuple(map(int,re.findall(r'\d+',f)));o=np.array([center(*k)[0],0,center(*k)[1]])
    for a,b in tracks(open(O+'data/tiles/'+f).read()):
        if np.hypot(*(b-a)[[0,2]])>.1: SG.append((a+o,b+o))
SG=np.array(SG);M=SG.mean(1)[:,[0,2]];R=[]
SK=re.compile(r'wire|_cat_|tracks_|_shadow|poles' if not PH else r'tracks_')
for f in files:
    k=tuple(map(int,re.findall(r'\d+',f)));c=center(*k);o=np.array([c[0],0,c[1]]);s=open(O+'data/tiles/'+f).read();G=SG[(np.abs(M-c)<620).all(1)]
    if not len(G): continue
    for p,tr in re.findall(r'file_name="(meshes/sw_[^"]*\.'+('phys' if PH else 'mesh')+r')"[^>]*>\s*<transform([^>]*)/>',s):
        g=next((x for x in(O,'/home/claude/mod/') if os.path.exists(x+p)),None)
        if g is None or SK.search(p) or not re.search('sw_(roads|real|coast)',p): continue
        t=dict(re.findall(r'(\d\d)="([^"]*)"',tr));off=np.array([float(t.get(q,0)) for q in('30','31','32')])
        if p.endswith('.mesh'): dem.M=g;T,C=dem.load(p);T=np.asarray(T,float);C=np.asarray(C);C=(C[:,0] if C.ndim==3 else C)[:,:3]
        else:
            b=open(g+p,'rb').read();q=8;L=[]
            for _ in range(struct.unpack_from('<H',b,6)[0]): m=struct.unpack_from('<H',b,q)[0];q+=2;L.append(np.frombuffer(b,'<f4',m*3,q).reshape(-1,3,3));q+=m*12+2
            if not L: continue
            T=np.concatenate(L).astype(float);C=np.zeros((len(T),3),int)
        T=T+off+o;lo=T.min(1);hi=T.max(1);S0=np.minimum(G[:,0],G[:,1]);S1=np.maximum(G[:,0],G[:,1])
        # 格子で候補をしぼる
        cell=20.;D=collections.defaultdict(list)
        near=(lo[:,0]<S1[:,0].max()+2)&(hi[:,0]>S0[:,0].min()-2);I=np.where(near)[0];big=(hi-lo)[:,[0,2]].max(1)>60
        a0=np.floor(lo[:,[0,2]]/cell).astype(int);a1=np.floor(hi[:,[0,2]]/cell).astype(int);occ=set()
        for a,b in zip(np.floor((S0[:,[0,2]]-2)/cell).astype(int),np.floor((S1[:,[0,2]]+2)/cell).astype(int)): occ|={(x,z) for x in range(a[0],b[0]+1) for z in range(a[1],b[1]+1)}
        oa=np.array(sorted(occ));mn=oa.min(0);gr=np.zeros(oa.max(0)-mn+1,bool);gr[tuple((oa-mn).T)]=True;ii=np.pad(gr.cumsum(0).cumsum(1),((1,0),(1,0)))
        u0=np.clip(a0-mn,0,np.array(gr.shape));u1=np.clip(a1-mn+1,0,np.array(gr.shape));u1=np.maximum(u0,u1);cnt=ii[u1[:,0],u1[:,1]]-ii[u0[:,0],u1[:,1]]-ii[u1[:,0],u0[:,1]]+ii[u0[:,0],u0[:,1]]
        for i in np.where(cnt>0)[0]:
            for x in range(a0[i,0],a1[i,0]+1):
                for z in range(a0[i,1],a1[i,1]+1): D[x,z].append(i)
        for a,b,sa,sb in zip(G[:,0],G[:,1],S0,S1):
            J=set()
            for x in range(int((sa[0]-2)//cell),int((sb[0]+2)//cell)+1):
                for z in range(int((sa[2]-2)//cell),int((sb[2]+2)//cell)+1): J.update(D.get((x,z),()))
            if not J: continue
            J=np.fromiter(J,int);d=b-a;LL=np.hypot(d[0],d[2]);u=d[[0,2]]/LL;v=T[J]-a;al=v[:,:,0]*u[0]+v[:,:,2]*u[1];la=-v[:,:,0]*u[1]+v[:,:,2]*u[0];h=v[:,:,1]-al*d[1]/LL
            m=(al.max(1)>0)&(al.min(1)<LL)&(la.max(1)>-HW)&(la.min(1)<HW)&(h.max(1)>LO)&(h.min(1)<HI)
            for j in np.where(m)[0]:
                P=clip(list(np.stack([al[j],la[j],h[j]],1)))
                if P is not None: R.append((p.split('/')[1]+' '+re.sub(r'.*island_\d+_\d+_','',p),J[j],round(float(P[:,2].min()),2),round(float(P[:,2].max()),2),round(float(np.abs(P[:,1]).min()),2),*(a+d*.5).round(0).astype(int).tolist(),tuple(int(e) for e in C[J[j]]),p))
import pickle;pickle.dump(R,open('/tmp/exlow%s.pkl'%('_ph' if PH else ''),'wb'))
G=collections.defaultdict(list)
for r in R: G[r[0],round(r[5]/40),round(r[7]/40)].append(r)
print('当たり' if PH else '見た目','入る三角形',len({(r[9],r[1]) for r in R}),'所',len(G))
for (n,_,_),v in sorted(G.items(),key=lambda x:-max(r[3] for r in x[1])): print(n,len({r[1] for r in v}),'高さ',min(r[2] for r in v),max(r[3] for r in v),'中心から',min(r[4] for r in v),v[0][5:8],v[0][8])
