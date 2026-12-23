# 地形を細かく：線路・道路・名所のまわりの 20 m の三角形を割り、なめらかな曲面にのせる（out4_r1 を直接直す。pads.py の後）
import sys,re,os,json,shutil,pickle;os.environ['OUT4']='/home/claude/out4_r1/';sys.path[:0]=['/home/claude/fix','/home/claude/road','/home/claude/shin','/home/claude/yk','/home/claude/models']
import numpy as np,geo,shore
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from terrc import terr
import base as shb
OUT='/home/claude/out4_r1/';shore.OUT=OUT;R=float(os.environ.get('SR','170'));DRY='--dry' in sys.argv
NX,NZ=1451,711;S=np.full((NZ,NX),np.nan);TT={}
for X,Y in shore.tiles:
    refs=shore.ref(X,Y)
    if not refs: continue
    L_=[shore.load(q) for q in refs];T=np.concatenate([t for t,_ in L_]).astype(float);C=np.concatenate([k[:,0] if k.ndim==3 else k for _,k in L_])[:,:3].astype(int);TT[X,Y]=(refs,T,C)
    v=T[terr(C)].reshape(-1,3);gx=(v[:,0]+(X-2)*1000+500)/20;gz=(v[:,2]+(Y-3)*1000+500)/20;m=(np.abs(gx-gx.round())<.01)&(np.abs(gz-gz.round())<.01);i=gx[m].round().astype(int);j=gz[m].round().astype(int);k=(i>=0)&(j>=0)&(i<NX)&(j<NZ);S[j[k],i[k]]=v[m][k][:,1]
bad=np.isnan(S);idx=nd.distance_transform_edt(bad,return_distances=False,return_indices=True);SF=nd.spline_filter(S[tuple(idx)],order=3)
S0=S[tuple(idx)];REL=nd.maximum_filter(S0,size=3)-nd.minimum_filter(S0,size=3);PW=np.load('/home/claude/yk/padw.npy')
def rel(p): return nd.map_coordinates(REL,[p[:,1]/20,p[:,0]/20],order=1,mode='nearest')
def pw(p): i=np.clip(((p+1000)/5).astype(int),0,None);return PW[np.minimum(i[:,1],PW.shape[0]-1),np.minimum(i[:,0],PW.shape[1]-1)]
def sm(p): return nd.map_coordinates(SF,[p[:,1]/20,p[:,0]/20],order=3,prefilter=False,mode='nearest')
rail=shb.rails(OUT);rp=np.concatenate([rail[:,0]*(1-u)+rail[:,1]*u for u in(0,.34,.67,1.)])[:,[0,2]];KR=cKDTree(rp)
import fin;E,IC,RO,RM,LO,AK=pickle.load(open('/home/claude/road/net.pkl','rb'));rd=np.concatenate([p.at(np.arange(0,p.L,6.)) for p in [E]+RO+RM+[LO]]);st=np.array([s['p'] for s in json.load(open('/home/claude/land2/site.json'))]);KC=cKDTree(np.concatenate([rp[::2],rd]+[st+[a,b] for a in(-60,0,60) for b in(-60,0,60)]))
riv=np.load('/home/claude/shin/rivers.npz');KA=cKDTree(riv['A']);RW=riv['W'];TO=[];n0=n1=0
for (X,Y),(refs,T,C) in TT.items():
    if (X,Y) in((28,7),(17,5)): continue
    c=np.array([(X-2)*1000+500.,(Y-3)*1000+500.])
    if KC.query(c)[0]>720+R: continue
    w=lambda t:t.reshape(-1,3)[:,[0,2]]+c
    g=terr(C)&(np.ptp(T[:,:,1],1)<60);keep,kc=T[~g],C[~g];wk,wc=T[g],C[g];D=[];DC=[]
    # 地形どうしで共有していない縁（道路・石積み・となりのタイルとの境）は、割っても高さを動かさない（動かすとすき間があく）
    _q=np.round(wk*50).astype(np.int64);_a=_q;_b=_q[:,[1,2,0]];_sw=(_a[...,0]>_b[...,0])|((_a[...,0]==_b[...,0])&((_a[...,2]>_b[...,2])|((_a[...,2]==_b[...,2])&(_a[...,1]>_b[...,1]))));_k=np.concatenate([np.where(_sw[...,None],_b,_a),np.where(_sw[...,None],_a,_b)],-1).reshape(-1,6);_,_iv,_ct=np.unique(_k,axis=0,return_inverse=True,return_counts=True);bf=(_ct[_iv.reshape(-1)]!=2).reshape(-1,3)
    for it in range(5):
        p,q=wk,wk[:,[1,2,0]];Ln=np.hypot(p[:,:,0]-q[:,:,0],p[:,:,2]-q[:,:,2]);M=(p+q)/2;f=(M[:,:,[0,2]]+c).round(2).reshape(-1,2);dc=KC.query(f)[0];dr=KR.query(f)[0];da,ia=KA.query(f)
        ok=(dc<R)&(dr>15)&(da-RW[ia]>4)&(M[:,:,1].reshape(-1)>.6)
        ok&=(np.minimum(p[:,:,1],q[:,:,1]).reshape(-1)>.3);sp=(Ln>14.5)&ok.reshape(-1,3);n=sp.any(1);D.append(wk[~n]);DC.append(wc[~n])
        if not n.any(): wk=wk[:0];wc=wc[:0];break
        a=(p[:,:,[0,2]]+c).reshape(-1,2).round(2);b=(q[:,:,[0,2]]+c).reshape(-1,2).round(2);sa,sb,s_=sm(a),sm(b),sm(f)
        good=(np.abs(sa-p[:,:,1].reshape(-1))<.6)&(np.abs(sb-q[:,:,1].reshape(-1))<.6);bu=np.where(good,np.clip(s_-(sa+sb)/2,-2.2,2.2),0)*np.clip((dr-15)/14,0,1)*np.clip((rel(f)-.8)/2,0,1)*~pw(f)*~bf.reshape(-1);M[:,:,1]+=bu.reshape(-1,3)
        wk,wc,sp,M,Ln,bf=wk[n],wc[n],sp[n],M[n],Ln[n],bf[n];kk=np.where(sp,Ln.round(3),-1).argmax(1);i=np.arange(len(wk));p0,p1,p2,q=wk[i,kk],wk[i,(kk+1)%3],wk[i,(kk+2)%3],M[i,kk];wk=np.concatenate([np.stack([p0,q,p2],1),np.stack([q,p1,p2],1)]);b0,b1,b2=bf[i,kk],bf[i,(kk+1)%3],bf[i,(kk+2)%3];z_=np.zeros(len(b0),bool);bf=np.concatenate([np.stack([b0,z_,b2],1),np.stack([b0,b1,z_],1)]);wc=np.concatenate([wc,wc])
    D.append(wk);DC.append(wc);D=np.concatenate(D);DC=np.concatenate(DC)
    if len(D)==g.sum(): continue
    # 色：細かくなった面に、ゆるいむらと急な面の土色を足す
    r=np.random.default_rng(X*131+Y);L_=np.hypot(D[:,0,0]-D[:,1,0],D[:,0,2]-D[:,1,2]);DC=np.clip(DC*r.uniform(.965,1.035,len(D))[:,None],0,255)
    T2=np.concatenate([keep,D]);C2=np.concatenate([kc,DC]);n0+=len(T);n1+=len(T2);TO.append([X,Y])
    if DRY: continue
    t=f'arid_island_{X}_{Y}';xf=next(q for q in(f'{b0}data/tiles/{t}.xml' for b0 in(OUT,'/home/claude/mod/','/home/claude/rom/')) if os.path.exists(q));s=open(xf).read();base=f'meshes/sw_roads/{t}_rv5';fs=[]
    for k,s0 in enumerate(range(0,len(T2),21840)): p=base+(f'_{k}' if k else '')+'.mesh';geo.write_mesh(T2[s0:s0+21840],C2[s0:s0+21840].astype(np.uint8),OUT+p);fs.append(p)
    SS=geo.Soup();SS.P=list(T2);SS.C=[(0,0,0)]*len(T2);geo.write_phys(SS,OUT+base+'.phys')
    s=re.sub(r'[\t ]*<mesh id="mesh0_\d+"[^>]*>[\s\S]*?</mesh>[\t ]*\r?\n?','',s).replace(refs[0],fs[0])
    if len(fs)>1: s=re.sub(r'(<mesh id="mesh0"[^>]*>[\s\S]*?</mesh>)',lambda m_:m_[1]+''.join(f'\n\t\t<mesh id="mesh0_{k}" file_name="{p}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,p in enumerate(fs[1:],1)),s,count=1)
    s,k=re.subn(r'file_name="meshes/sw_(?:roads|real)/[^"]*\.phys"',f'file_name="{base}.phys"',s);assert k==1,(X,Y,k);open(f'{OUT}data/tiles/{t}.xml','w').write(s)
    sh=next((b+refs[0][:-5]+'_shadow.mesh' for b in(OUT,'/home/claude/mod/') if os.path.exists(b+refs[0][:-5]+'_shadow.mesh')),None)
    if sh: shutil.copy(sh,OUT+base+'_shadow.mesh')
json.dump(TO,open('/home/claude/fix/touch_sm.json','w'));print('細かくした',len(TO),'三角形',n0,'→',n1)
