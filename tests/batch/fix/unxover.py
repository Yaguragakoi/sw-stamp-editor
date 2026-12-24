# 三叉路に重なった渡り線を外す（線路のデータと、レール・枕木の見た目）。 unxover.py <out>
import sys,re,os,collections;sys.path[:0]=['/home/claude/insp','/home/claude/yk','/home/claude/models'];O=sys.argv[1].rstrip('/');sys.argv=['x']
import graph,geo,dem,numpy as np;from dem import center
from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components as cc
N=graph.load(O);TG=[((25,8),'swt1_40',(25,8),'swt1_284'),((20,15),'swt1_207',(20,15),'swt1_264')]   # 東京の三叉路の渡り線、長野の折り返す行き止まり;RL=np.array([.75,.76,.83,.84,.85,.86,.89,.9,.95,.96,.99,1.,1.02,1.1]);XZ=[0,2]
def chain(k,a,L=400):
    I=[k,a];s=0
    while len(N[I[-1]][1])==2 and s<L: f=[x for x in N[I[-1]][1] if x!=I[-2]][0];s+=np.linalg.norm(N[f][0]-N[I[-1]][0]);I.append(f)
    return I
def sect(P,w):
    e=np.full(len(w),9.)
    for r in range(len(P)):
        a=P[max(0,r-1)];b=P[min(len(P)-1,r+1)];u=(b-a)/np.hypot(*(b-a));q=w-P[r];al=np.abs(q@u);la=np.abs(-q[:,0]*u[1]+q[:,1]*u[0]);e=np.minimum(e,np.where(al<.12,np.abs(la[:,None]-RL).min(1)+al,9.))
    return e
def dist(P,w):
    a=P[:-1];d=P[1:]-a;t=np.clip(((w[:,None]-a)*d).sum(2)/(d*d).sum(1),0,1);return np.linalg.norm(w[:,None]-a-d*t[...,None],axis=2).min(1)
for t0,i0,t1,i1 in TG:
    A,B=(t0,i0),(t1,i1)
    if A not in N or B not in N or not any(chain(A,a)[-1]==B for a in N[A][1]): print('もう無い',A);continue
    DE=len(N[B][1])==1;C=next(c for c in(chain(A,a) for a in N[A][1]) if c[-1]==B);mid=C[1:] if DE else C[1:-1];P=np.array([N[c][0][XZ] for c in C]);print('外す節',len(mid),'長さ',np.hypot(*np.diff(P,axis=0).T).sum().round(1))
    OT=[]
    for J in((A,) if DE else (A,B)):
        for a in N[J][1]:
            if a not in C: c=chain(J,a,420);OT.append(np.array([N[x][0][XZ] for x in c]))
    for t in{c[0] for c in C}:
        f=f'{O}/data/tiles/arid_island_{t[0]}_{t[1]}.xml';x=open(f).read();o=np.array(center(*t));gone={c[1] for c in mid if c[0]==t}
        for g in gone:
            x,n=re.subn(r'\t\t<track id="'+re.escape(g)+r'"[^>]*>.*?</track>\n','',x,flags=re.S);assert n==1,g;x=re.sub(r'\t+<link id="'+re.escape(g)+r'"\s*/>\n','',x)
        os.unlink(f);open(f,'w').write(x)
        for p in sorted(set(re.findall(r'file_name="(meshes/sw_rails/[^"]*tracks_rl_\d+\.mesh)"',x))):
            dem.M=O+'/';T,Cc=dem.load(p);T=np.asarray(T,float);Cc=np.asarray(Cc);Cc=(Cc[:,0] if Cc.ndim==3 else Cc)[:,:3];w=T[:,:,[0,2]]+o;m=np.where(np.hypot(*(w.mean(1)-P.mean(0)).T)<np.hypot(*(P-P.mean(0)).T).max()+4)[0]
            if not len(m): continue
            ci=Cc[m].astype(int);st=(ci[:,0]>70)&(np.abs(ci-[79,71,71]).max(1)>3)&(np.abs(ci-[101,92,91]).max(1)>3)&(np.abs(ci-[98,96,92]).max(1)>3);v=w[m].reshape(-1,2);e=sect(P[1:-1] if 0 else P,v);eo=np.min([sect(q,v) for q in OT],0);ends=np.minimum(np.hypot(*(v-P[0]).T),np.hypot(*(v-P[-1]).T))<1.4
            me=((e<.06)&(e<eo-.004)).reshape(-1,3);ok=(me|(ends&(e<.06)).reshape(-1,3)).all(1)&me.any(1)&st;dp=dist(P,v).reshape(-1,3).max(1);dq=np.min([dist(q,v) for q in OT],0).reshape(-1,3).min(1);ok|=st&(dp<1.25)&(dq>1.2);rm=ok.copy()
            wd=np.where(~st&(np.abs(ci-[98,96,92]).max(1)>3))[0];vw=T[m[wd]];uq,ix=np.unique(vw.reshape(-1,3).round(2),axis=0,return_inverse=True);ix=ix.reshape(-1,3);n,lb=cc(coo_matrix((np.ones(2*len(ix)),(np.r_[ix[:,0],ix[:,1]],np.r_[ix[:,1],ix[:,2]])),shape=(len(uq),)*2),directed=False);cn=np.bincount(lb);c0=np.stack([np.bincount(lb,uq[:,a])/cn for a in(0,2)],1)+o;g=(dist(P,c0)<.05)&(np.min([dist(q,c0) for q in OT],0)>.09);rm[wd[g[lb[ix[:,0]]]]]=True
            if rm.any(): k=np.ones(len(T),bool);k[m[rm]]=False;geo.write_mesh(T[k],Cc[k].astype(np.uint8),'/tmp/ux.mesh');os.unlink(O+'/'+p);open(O+'/'+p,'wb').write(open('/tmp/ux.mesh','rb').read());print(p[-14:],'レール',int(ok.sum()),'枕木',int(g.sum()))
