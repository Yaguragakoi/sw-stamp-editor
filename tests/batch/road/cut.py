# 道路が通るように地形を整える：切り通し（のり面つき）と、トンネルの中・坑口の前の土を取る。邪魔な橋脚も道路の空間だけ切る
import sys;sys.path[:0]=['/home/claude/road','/home/claude/models']
_a=sys.argv[:];sys.argv=['x']
from fin import *
import geo,collections,shutil
from cutlib import subtract,clip
E,IC,RO,RM,LO,AK=pickle.load(open('/home/claude/road/net.pkl','rb'));ALL=[E]+RO+RM+[LO]
OUT='/home/claude/out4/';SAVE='/home/claude/out4_r1'
if os.path.exists(SAVE): shutil.rmtree('/home/claude/out4');shutil.copytree(SAVE,'/home/claude/out4')   # 何度でもやり直せるように
else: shutil.copytree('/home/claude/out4',SAVE)
shore.OUT=OUT
def wid(p,q):
    if p.kind=='exp': return 4+5*np.clip(np.minimum(np.asarray(q),1e9 if '中央' not in p.name else p.L-np.asarray(q))/45,0,1)
    if p.kind=='ramp': return np.interp(q,p.d,p.w)
    return np.full(np.shape(q),float(p.W))
P=[];Y=[];Wd=[];TB=[]
for p in ALL:
    q=np.arange(0,p.L,1.5);t=np.zeros(len(q),bool)
    for a,b,_ in p.tun: t|=(q>a+1)&(q<b-1);TB.append((p,max(0,a-1.5),min(p.L,b+1.5)))
    P.append(p.at(q[~t]));Y.append(p.h(q[~t]));Wd.append(wid(p,q[~t]))
if os.path.exists('/home/claude/road/parksel.pkl'):   # 駐車場の敷地も平らに
    for i,q0,sd,kind,*_ in pickle.load(open('/home/claude/road/parksel.pkl','rb')):
        p=ALL[i];L_,D_,tp_=(40.,24.,14.) if kind=='exp' else (24.,20.,4.);w0=9. if kind=='exp' else float(p.W);U_,V_=np.meshgrid(np.arange(-L_-tp_,L_+tp_+.1,2.),np.arange(w0-3,w0+D_+.1,2.));U_=U_.ravel();V_=V_.ravel();k_=V_<=w0+1+np.clip((L_+tp_-np.abs(U_))/tp_,0,1)*np.where(np.abs(U_)<=L_+.1,D_,5.);U_=U_[k_];V_=V_[k_];P.append(p.at(q0+U_,sd*V_));Y.append(p.h(q0+U_));Wd.append(np.full(len(U_),1.5))
P=np.concatenate(P);Y=np.concatenate(Y);Wd=np.concatenate(Wd);TR=cKDTree(P);SL=1.15
def field(x):
    d,i=TR.query(x,k=14,distance_upper_bound=120);ok=~np.isinf(d);i=np.minimum(i,len(P)-1);e=np.where(ok,d,1e9)-Wd[i]-.9;return (Y[i]-.12+np.maximum(0,e)/SL).min(1),e.min(1)
def above(Q,c):
    """三角形のどこかが道の面より高いか（約 2 m おきに見る）"""
    L=np.linalg.norm(Q-np.roll(Q,1,1),axis=2).max(1);N=np.clip(np.ceil(L/2.2).astype(int),1,40);o=np.zeros(len(Q),bool)
    for n in np.unique(N):
        k=np.where(N==n)[0];i,j=[v.ravel() for v in np.mgrid[0:n+1,0:n+1]];z=i+j<=n;u,v=i[z]/n,j[z]/n
        for s0 in range(0,len(k),4000):
            q=Q[k[s0:s0+4000]];p=q[:,0][:,None]+(q[:,1]-q[:,0])[:,None]*u[None,:,None]+(q[:,2]-q[:,0])[:,None]*v[None,:,None];o[k[s0:s0+4000]]=(p[:,:,1]>field(p.reshape(-1,3)[:,[0,2]]+c)[0].reshape(p.shape[:2])+.02).any(1)
    return o
def terr(C): return ((C[:,1]>C[:,0]+5)&(C[:,1]>C[:,2]+8))|((C[:,0]>=C[:,2]+16)&(C[:,0]<205))|(np.abs(C-[104,102,98]).max(1)<=2)
# トンネルの箱
BX=collections.defaultdict(list)
for p,a,b in TB:
    n=max(1,int(np.ceil((b-a)/5)));Q=np.linspace(a,b,n+1)
    for q0,q1 in zip(Q[:-1],Q[1:]):
        A=np.insert(p.at(q0),1,p.h(q0));B=np.insert(p.at(q1),1,p.h(q1));BX[tuple(np.floor((A+B)[[0,2]]/2000).astype(int))].append((A,B,float(wid(p,(q0+q1)/2))+.75))
def planes(A,B,W,lo,hi,ext):
    d=B-A;l=np.linalg.norm(d);t=d/l;N=np.array([-d[2],0,d[0]])/np.hypot(d[0],d[2]);U=np.cross(t,N);U=U if U[1]>0 else -U
    return [(t,t@A-ext),(-t,-(t@A)-l-ext),(N,N@A-W),(-N,-(N@A)-W),(U,U@A+lo),(-U,-(U@A)-hi)]
def boxcut(T,C,g,A,B,W,lo,hi,ext=.3):
    PL=planes(A,B,W,lo,hi,ext);mn=np.minimum(A,B)-[W+1,1-lo,W+1];mx=np.maximum(A,B)+[W+1,hi+1,W+1];m=np.where((T.min(1)<=mx).all(1)&(T.max(1)>=mn).all(1)&g)[0];k=np.ones(len(T),bool);NT=[];NC=[]
    for i in m:
        ins=[T[i][0],T[i][1],T[i][2]]
        for q in PL:
            ins=clip(ins,*q,1)
            if len(ins)<3: break
        if len(ins)<3: continue
        k[i]=0
        for r in subtract(T[i],PL) or []:
            for j in range(1,len(r)-1):
                q=np.array([r[0],r[j],r[j+1]])
                if np.linalg.norm(np.cross(q[1]-q[0],q[2]-q[0]))>1e-4: NT.append(q);NC.append(C[i])
    if k.all(): return T,C,g
    return (np.concatenate([T[k]]+([np.array(NT)] if NT else [])),np.concatenate([C[k]]+([np.array(NC)] if NC else [])),np.concatenate([g[k],np.ones(len(NT),bool)]))
import sgen as SG
KSS=cKDTree(SG.l);KRL=cKDTree(mid[:,[0,2]]);st=collections.Counter()
for X,Z_ in shore.tiles:
    c=np.array([(X-2)*1000+500.,(Z_-3)*1000+500.]);k0=(X-2,Z_-3)
    if not len(TR.query_ball_point(c,730)) and not any((k0[0]+i,k0[1]+j) in BX for i in(-1,0,1) for j in(-1,0,1)): continue
    refs=shore.ref(X,Z_);L_=[shore.load(q) for q in refs];T=np.concatenate([t for t,_ in L_]).astype(float);C=np.concatenate([k[:,0] if k.ndim==3 else k for _,k in L_])[:,:3].astype(int);n0=len(T);w=lambda v:v.reshape(-1,3)[:,[0,2]]+c
    g=terr(C);m=T.mean(1)[:,[0,2]]+c;r=np.linalg.norm(T-T.mean(1,keepdims=True),axis=2).max(1);bed=np.abs(C-[104,102,98]).max(1)<=2;g&=~(bed&(KRL.query(m)[0]<5))
    f,_=field(m);near=g&(TR.query(m)[0]<r+85)
    # 細かく割るのは、実際に道より高い三角形のそばだけ
    tall=np.zeros(len(T),bool)
    if near.any(): tall[np.where(near)[0]]=above(T[near],c)
    ch_=0
    if tall.any():
        keep,kc=T[~tall],C[~tall];kg=g[~tall];wk,wc=T[tall],C[tall];done=[];dc=[]
        for it in range(12):
            p,q=wk,wk[:,[1,2,0]];Ln=np.hypot(p[:,:,0]-q[:,:,0],p[:,:,2]-q[:,:,2]);M=(p+q)/2;dd=TR.query((M[:,:,[0,2]]+c).round(2).reshape(-1,2))[0].reshape(-1,3);sp=(Ln>3.2)&(dd-Ln/2<16);sp|=(Ln>7)&(dd-Ln/2<30);sp|=(Ln>13)&(dd-Ln/2<85);n=sp.any(1);n[n]=above(wk[n],c);done.append(wk[~n]);dc.append(wc[~n])
            if not n.any(): break
            wk,wc,sp,M,Ln=wk[n],wc[n],sp[n],M[n],Ln[n];kk=np.where(sp,Ln.round(3),-1).argmax(1);i=np.arange(len(wk));p0,p1,p2,q=wk[i,kk],wk[i,(kk+1)%3],wk[i,(kk+2)%3],M[i,kk];wk=np.concatenate([np.stack([p0,q,p2],1),np.stack([q,p1,p2],1)]);wc=np.concatenate([wc,wc])
        else: done.append(wk);dc.append(wc)
        D,DC=np.concatenate(done),np.concatenate(dc);f,e=field(w(D));f=f.reshape(-1,3);y=D[:,:,1].copy();D[:,:,1]=np.minimum(y,f);dy=(y-D[:,:,1]).max(1);ch=dy>.05
        if ch.any(): G_=np.random.default_rng(X*100+Z_).uniform(.95,1.05,len(D))[:,None];nn=np.cross(D[:,1]-D[:,0],D[:,2]-D[:,0]);stp=np.abs(nn[:,1])/(np.linalg.norm(nn,axis=1)+1e-9)<.82;k=ch&stp&(dy>4);DC[k]=np.clip(np.array((138,128,104))*G_[k],0,255);k=ch&~(stp&(dy>4));DC[k]=np.clip(np.array((106,130,76))*G_[k],0,255)
        ch_=int(ch.sum());T,C,g=np.concatenate([keep,D]),np.concatenate([kc,DC]),np.concatenate([kg,np.ones(len(D),bool)])
    n1=len(T);nb=0
    for i in range(-1,1):
        pass
    for kx in range(k0[0]-1,k0[0]+2):
        for kz in range(k0[1]-1,k0[1]+2):
            for A,B,W in BX.get((kx,kz),[]):
                A2,B2=A-[c[0],0,c[1]],B-[c[0],0,c[1]]
                if min(A2[0],B2[0])>512 or max(A2[0],B2[0])<-512 or min(A2[2],B2[2])>512 or max(A2[2],B2[2])<-512: continue
                T2,C2,g2=boxcut(T,C,g,A2,B2,W+.15,-.45,6.05)
                if len(T2)!=len(T) or T2 is not T: nb+=1
                T,C,g=T2,C2,g2
    # 橋脚・灰色の構造物が道路の空間に入っている所
    gr=(~g)&(np.abs(C[:,0]-C[:,2])<18);m=T.mean(1);d,i=TR.query(m[:,[0,2]]+c);cand=gr&(d<Wd[i]+3)&(T[:,:,1].max(1)>Y[i]+.1)&(T[:,:,1].min(1)<Y[i]+4.6)&(KRL.query(m[:,[0,2]]+c)[0]<6);npi=0
    if cand.any():
        nn=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);ve=np.abs(nn[:,1])/(np.linalg.norm(nn,axis=1)+1e-9)<.1;cand&=ve&(np.ptp(T[:,:,1],1)>2.);npi=int(cand.sum())
        if npi: print('  橋脚が道に入る',X,Z_,npi,np.unique((m[cand][:,[0,2]]+c).round(-1),axis=0)[:4].tolist());T,C=T[~cand],C[~cand]
    if not ch_ and not nb and not npi: continue
    base=f'meshes/sw_roads/arid_island_{X}_{Z_}_rk1';fs=[]
    for k,s0 in enumerate(range(0,len(T),21840)): p=base+(f'_{k}' if k else '')+'.mesh';geo.write_mesh(T[s0:s0+21840],C[s0:s0+21840].astype(np.uint8),OUT+p);fs.append(p)
    SS=geo.Soup();SS.P=list(T);SS.C=[(0,0,0)]*len(T);geo.write_phys(SS,OUT+base+'.phys')
    xf=next(q for q in(f'{b0}data/tiles/arid_island_{X}_{Z_}.xml' for b0 in(OUT,'/home/claude/mod/','/home/claude/rom/')) if os.path.exists(q));s=open(xf).read();s=re.sub(r'[\t ]*<mesh id="mesh0_\d+"[^>]*>[\s\S]*?</mesh>[\t ]*\r?\n?','',s).replace(refs[0],fs[0])
    if len(fs)>1: s=re.sub(r'(<mesh id="mesh0"[^>]*>[\s\S]*?</mesh>)',lambda m_:m_[1]+''.join(f'\n\t\t<mesh id="mesh0_{k}" file_name="{p}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,p in enumerate(fs[1:],1)),s,count=1)
    s,k=re.subn(r'file_name="meshes/sw_(?:roads|real)/[^"]*\.phys"',f'file_name="{base}.phys"',s);assert k==1,(X,Z_,k);open(f'{OUT}data/tiles/arid_island_{X}_{Z_}.xml','w').write(s)
    print(X,Z_,'三角形',n0,'→',len(T),'切り通し',ch_,'トンネル箱',nb,flush=True)
