# 一級河川：地形を押し下げて水面を出し、在来線が渡る所は橋にする
import sys;sys.path.insert(0,'/home/claude/shin')
from rivers import *
import shutil,json,collections,geo,dem
from scipy.spatial import cKDTree
IN='/home/claude/out2/';OUT='/home/claude/base/'
H,K=big();S=rails()
W=lambda *p:[tuple(q) for q in p]
R={}
for n,(w,p) in RV.items(): R[n]=[w,[np.array(ll(*q)) for q in p]]
del R['狩野川']   # 山と駅に近すぎるので見送り
# 駅をよけて引き直す
def shift(n,near,r,d):
    for i,q in enumerate(R[n][1]):
        k=max(0,1-np.hypot(*(q-near))/r);q+=np.array(d)*k
R['淀川'][1]=[R['淀川'][1][0],np.array((3330.,6010.)),np.array((3560.,6250.)),np.array((3780.,6285.))]+R['淀川'][1][3:]
shift('桂川',np.array((5010,7090)),700,(-85,30));shift('長良川',np.array((10170,7980)),900,(-90,30));shift('豊川',np.array((11788,3750)),600,(-15,75))
sea=np.argwhere(H<-.6);ST=cKDTree(sea[:,::-1]*10+5.)
LN={}
for n,(w,P) in R.items():
    if n not in('桂川','宇治川'):
        d,i=ST.query(P[0])
        if d>5: q=sea[i][::-1]*10+5.;u=(q-P[0])/max(1,np.hypot(*(q-P[0])));P=[q+u*70]+P
        else: P=[P[0]+(P[0]-P[1])/np.hypot(*(P[0]-P[1]))*70]+P
    l=spl(P,6);h=np.array([H[int(z//10),int(x//10)] if 0<=z<17000 and 0<=x<29000 else np.nan for x,z in l])
    e=len(l)
    for k in range(len(l)):
        if np.isnan(h[k]) or (h[k]>9.5 and k>20 and n!='淀川'): e=k;break
    if e<25: print('短い',n,e);
    l=l[:e];nan=(e<len(h) and np.isnan(h[e])) or n=='淀川';b=np.full(e,-2.7);ww=np.full(e,w/2.)
    if not nan:  # 上流の端：浅く細くして終える
        m=min(24,e//3);t=np.arange(m)/m;b[-m:]=-2.7+(np.nan_to_num(h[e-1])+2.2)*t**1.6;ww[-m:]=w/2*(1-.6*t)
    LN[n]=(l,b,ww);print(n,'長さ',e*6,'端の高さ',round(float(np.nan_to_num(h[e-1])),1),'地図の端まで' if nan else '')
A=np.concatenate([v[0] for v in LN.values()]);B=np.concatenate([v[1] for v in LN.values()]);WW=np.concatenate([v[2] for v in LN.values()]);TR=cKDTree(A)
SL=1.7
def field(p):
    """p:(n,2) → 目標の高さの上限（川の外は inf）と、川の中心からの距離−半幅"""
    d,i=TR.query(p,k=4,distance_upper_bound=90);d=np.where(np.isinf(d),1e9,d);i=np.minimum(i,len(A)-1)
    # 折れ線への距離を、近い 4 点の円で近似（点の間隔 6 m）
    e=np.maximum(0,d-WW[i]);y=B[i]+e/SL;return y.min(1),(d-WW[i]).min(1)
if __name__=='__main__':
    if os.path.exists(OUT): shutil.rmtree(OUT)
    shutil.copytree(IN,OUT);shore.OUT=OUT;st=collections.Counter()
    np.savez('rivers.npz',A=A,B=B,W=WW)
    pp=np.load('/home/claude/coast2/front_pts.npy')
    for X,Y in shore.tiles:
        ox,oz=center(X,Y);c=np.array([ox,oz],float)
        if not len(TR.query_ball_point(c,760)): continue
        T=[];C=[];refs=shore.ref(X,Y)
        for q in refs: t,k=shore.load(q);T.append(t.copy());C.append(k[:,0].copy())
        T=np.concatenate(T);C=np.concatenate(C);w=lambda v:v.reshape(-1,3)[:,[0,2]]+c
        f,_=field(w(T));hit=(f.reshape(-1,3)<T[:,:,1]).any(1)
        m=T.mean(1)[:,[0,2]]+c;r=np.linalg.norm(T-T.mean(1,keepdims=True),axis=2).max(1);near=TR.query(m)[0]<r+48
        if not near.any(): continue
        # 川のそばの三角形を、辺ごとの決まり（長さと川への近さ）で割る → となり同士でそろう
        keep=T[~near];kc=C[~near];wk=T[near];wc=C[near];done=[];dc=[]
        for it in range(9):
            a=wk[:,[0,1,2]];b=wk[:,[1,2,0]];L=np.hypot(a[:,:,0]-b[:,:,0],a[:,:,2]-b[:,:,2]);M=(a+b)/2
            dd=TR.query((M[:,:,[0,2]]+c).round(2).reshape(-1,2))[0].reshape(-1,3);sp=(L>8)&(dd-L/2<44)
            n=sp.any(1);done.append(wk[~n]);dc.append(wc[~n])
            if not n.any(): break
            wk,wc,sp,M,L=wk[n],wc[n],sp[n],M[n],L[n];k=np.where(sp,L.round(3),-1).argmax(1);i=np.arange(len(wk));p0=wk[i,k];p1=wk[i,(k+1)%3];p2=wk[i,(k+2)%3];q=M[i,k]
            wk=np.concatenate([np.stack([p0,q,p2],1),np.stack([q,p1,p2],1)]);wc=np.concatenate([wc,wc])
        else: done.append(wk);dc.append(wc)
        D=np.concatenate(done);DC=np.concatenate(dc);f,e=field(w(D));f=f.reshape(-1,3);y=D[:,:,1].copy();D[:,:,1]=np.minimum(y,f);ch=(y-D[:,:,1]).max(1)>.05
        cy=D[:,:,1].mean(1);cut=(y-D[:,:,1]).max(1);col=DC.copy()
        rng=np.random.default_rng(X*100+Y);g=rng.uniform(.95,1.05,len(D))
        lowm=ch&(cy<.25);bank=ch&~lowm&(cy<1.7);col[lowm]=np.clip(np.array((116,118,102))*g[lowm,None],0,255);col[bank]=np.clip(np.array((146,146,108))*g[bank,None],0,255);hi=ch&~lowm&~bank;col[hi]=np.clip(np.array((104,128,72))*g[hi,None],0,255)
        if not ch.any(): continue
        T2=np.concatenate([keep,D]);C2=np.concatenate([kc,col]);st['面積']+=float(0);st['tiles']+=1
        # 書き出し
        base=f'meshes/sw_roads/arid_island_{X}_{Y}_rv1';os.makedirs(OUT+'meshes/sw_roads',exist_ok=True);fs=[]
        for k,s0 in enumerate(range(0,len(T2),21840)): p=base+(f'_{k}' if k else '')+'.mesh';geo.write_mesh(T2[s0:s0+21840],C2[s0:s0+21840].astype(np.uint8),OUT+p);fs.append(p)
        SS=geo.Soup();SS.P=list(T2);SS.C=[(0,0,0)]*len(T2);geo.write_phys(SS,OUT+base+'.phys')
        for b0 in (OUT,'/home/claude/mod/','/home/claude/rom/'):
            xf=f'{b0}data/tiles/arid_island_{X}_{Y}.xml'
            if os.path.exists(xf): break
        s=open(xf).read();old=refs[0];s=re.sub(r'[\t ]*<mesh id="mesh0_\d+"[^>]*>[\s\S]*?</mesh>[\t ]*\r?\n?','',s)
        assert s.count(old)==1,(X,Y,old,s.count(old))
        s=s.replace(old,fs[0]);s=s.replace(re.sub(r'\.mesh$','.phys',old),base+'.phys')
        if len(fs)>1: s=re.sub(r'(<mesh id="mesh0"[^>]*>[\s\S]*?</mesh>)',lambda m_:m_[1]+''.join(f'\n\t\t<mesh id="mesh0_{k}" file_name="{p}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,p in enumerate(fs[1:],1)),s,count=1)
        assert base+'.phys' in s
        open(f'{OUT}data/tiles/arid_island_{X}_{Y}.xml','w').write(s)
        for p in refs:
            if os.path.exists(OUT+p): os.remove(OUT+p);ph=OUT+p[:-5]+'.phys';os.path.exists(ph) and os.remove(ph)
        sh=IN+refs[0][:-5]+'_shadow.mesh'
        if os.path.exists(sh): shutil.copy(sh,OUT+base+'_shadow.mesh')
        st['tri']+=len(T2);q=D[lowm];st['水面 m2']+=int(np.abs((q[:,1,0]-q[:,0,0])*(q[:,2,2]-q[:,0,2])-(q[:,1,2]-q[:,0,2])*(q[:,2,0]-q[:,0,0])).sum()/2)
    print(dict(st))
