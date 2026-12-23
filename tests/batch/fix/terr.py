# 一級河川の延長：下流は海面の高さのまま奥へ、谷が高くなったら浅い瀬（川原と流れ）で上流へ
import sys,re,os,json,collections,pickle,shutil;sys.path[:0]=['/home/claude/shin','/home/claude/yk','/home/claude/models']
import numpy as np,geo,shore
from scipy import ndimage as nd
from scipy.spatial import cKDTree,ConvexHull

OUT='/home/claude/out4_r1/';shore.OUT=OUT;SAVE='/home/claude/out4_r1o'
os.chdir('/home/claude/fix')
RT=pickle.load(open('route1.pkl','rb'))
if not os.path.exists('rivers0.npz'): shutil.copy('/home/claude/shin/rivers.npz','rivers0.npz')
R0=np.load('rivers0.npz');A0,B0,W0=R0['A'],R0['B'],R0['W'];H=np.load('H.npy');NZ,NX=H.shape;DH=np.load('D.npz')
def hh(p): j=np.clip((p[:,1]/10).astype(int),0,NZ-1);i=np.clip((p[:,0]/10).astype(int),0,NX-1);return H[j,i]
brk=np.r_[0,np.where(np.hypot(*np.diff(A0,axis=0).T)>20)[0]+1,len(A0)];LN={}
for n,(P,w) in RT.items():
    P=np.asarray(P,float);e=None
    for _ in range(6):   # こぶを越えて深い切り通しになる所の手前で終える
        z_=np.nan_to_num(hh(P));z_=nd.gaussian_filter1d(z_,1.5);fm=np.minimum.accumulate(z_[::-1])[::-1];b_=np.where(z_-fm>17)[0]
        if not len(b_): break
        k_=b_[0]
        while k_>4 and z_[k_]-fm[k_]>3: k_-=1
        P=P[:k_+1];print(n,'手前で終える',len(P)*11)
    for a,b in zip(brk[:-1],brk[1:]):
        if np.hypot(*(A0[b-1]-P[0]))<25: e=(a,b)
    if e: P=np.r_[A0[max(e[0],e[1]-40):e[1]-14:3],P[2:]]
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];s=np.arange(0,d[-1],6.);l=np.c_[np.interp(s,d,P[:,0]),np.interp(s,d,P[:,1])]
    g=lambda v:nd.gaussian_filter1d(v,5,mode='nearest');m=np.c_[g(l[:,0]),g(l[:,1])];k=np.clip(np.minimum(np.arange(len(l)),np.arange(len(l))[::-1])/8,0,1)[:,None];l=l*(1-k)+m*k
    t=np.gradient(l,axis=0);t/=np.hypot(*t.T)[:,None];nn=np.c_[-t[:,1],t[:,0]];q=np.arange(len(l))*6.;l=l+nn*(np.sin(q/61.+len(n))*4.5*k[:,0]*np.clip((q-160)/60,0,1))[:,None]
    G=np.nanmax([hh(l+nn*v) for v in(-w*.3,0,w*.3)],0);G=np.nan_to_num(G,nan=8.);Gm=np.nan_to_num(np.nanmin([hh(l+nn*v) for v in(-w*.3,0,w*.3)],0),nan=8.);Gs=nd.gaussian_filter1d(G,2)
    i0=27 if e else 0;up=np.where((Gs>10.)&(np.arange(len(l))>i0+3))[0];c=len(l) if not len(up) else up[0]
    st=np.minimum.accumulate((nd.minimum_filter1d(Gm,5)-2.6)[::-1])[::-1];st=np.maximum(nd.gaussian_filter1d(st,3),-2.7)
    b=np.full(len(l),-2.7);ww=np.full(len(l),w/2.);u=np.clip((np.arange(len(l))-c)/14,0,1);b=b*(1-u)+st*u;ww=ww*(1-u)+(w*.2+2.2)*u;mode=(u>0).astype(float)
    # 段々の堰（瀬の区間）
    if c<len(l): z=b.copy();q2=np.floor((z+2.7)/1.6)*1.6-2.7;b=np.where(u>0,np.where(np.abs(np.gradient(z))>.35,z*.3+q2*.7,z),z)
    E=np.isnan(hh(l+t*25)) if len(l) else [0]
    if not E[-1]: m=min(16,len(l)//4);v=np.arange(1,m+1)/m;b[-m:]=b[-m:]*(1-v)+np.maximum(b[-m:],Gm[-m:]-.2)*v;ww[-m:]*=1-.6*v
    LN[n]=(l,b,ww,mode);SV=globals().setdefault('SV',{});SV[n]=l;print(n,'長さ',len(l)*6,'海面のまま',c*6,'端の川床',b[-1].round(1),'最大の切り込み',(G-b).max().round(1))
A=np.concatenate([v[0] for v in LN.values()]);B=np.concatenate([v[1] for v in LN.values()]);WW=np.concatenate([v[2] for v in LN.values()]);MD=np.concatenate([v[3] for v in LN.values()]);SLP=np.concatenate([np.abs(np.gradient(v[1]))/6 for v in LN.values()]);TR=cKDTree(A);SL=1.7
AA,BA,WA=np.r_[A0,A],np.r_[B0,B],np.r_[W0,WW];MA=np.r_[np.where(B0>-1.5,1.,0.),MD];SA=np.r_[np.zeros(len(B0)),SLP];TA=cKDTree(AA)
_FA=[(cKDTree(a_),b_,w_,o_,r_) for a_,b_,w_,o_,r_ in((A0[:4757],B0[:4757],W0[:4757],0,420),(A0[4757:],B0[4757:],W0[4757:],4757,420),(A,B,WW,len(A0),420))]
def fieldA(p):   # 前の 2 回の掘り方とまったく同じ式で、線ごとに求めて低いほうを取る（ちがう式だと境に段がつく）
    y0=np.full(len(p),1e9);e0=y0.copy();i0=np.zeros(len(p),int);d0=y0.copy()
    for t_,b_,w_,o_,r_ in _FA:
        d,i=t_.query(p,k=4,distance_upper_bound=r_);d=np.where(np.isinf(d),1e9,d);i=np.minimum(i,len(b_)-1);e=d-w_[i];y=(b_[i]+np.maximum(0,e)/SL).min(1);e=e.min(1);c=y<y0;y0=np.where(c,y,y0);e0=np.minimum(e0,e);c=d[:,0]<d0;d0=np.where(c,d[:,0],d0);i0=np.where(c,i[:,0]+o_,i0)
    return y0,e0,i0
def fam(C,v): v=np.array(v,float);k=C.sum(1)/v.sum();return (k>.93)&(k<1.07)&(np.abs(C-v*k[:,None]).max(1)<=2.6)
ROCK=lambda C:np.abs(C-[113,105,93]).max(1)<=9
def field(p):
    d,i=TR.query(p,k=4,distance_upper_bound=120);d=np.where(np.isinf(d),1e9,d);i=np.minimum(i,len(A)-1);e=d-WW[i];y=B[i]+np.maximum(0,e)/SL;return y.min(1),e.min(1),i[:,0]
def terr(C): return ROCK(C)|fam(C,(84,122,134))|fam(C,(190,204,206))|fam(C,(172,168,154))|((C[:,1]>C[:,0]+5)&(C[:,1]>C[:,2]+8))|((C[:,0]>C[:,2]+20))|(np.abs(C-[104,102,98]).max(1)<=2)|(np.abs(C-[116,118,102]).max(1)<=9)
if __name__=='__main__':
    if '--dry' in sys.argv: raise SystemExit
    if not os.path.exists(SAVE): shutil.copytree(OUT[:-1],SAVE)
    else: shutil.rmtree(OUT[:-1]);shutil.copytree(SAVE,OUT[:-1])
    import sgen as SG
    KS=cKDTree(SG.l);st=collections.Counter()
    np.savez('/home/claude/shin/rivers.npz',A=AA,B=BA,W=WA)
    X_BROWN=cKDTree(np.load('B.npy'));
    from base import rails as _rl;_S=_rl('/home/claude/out4_r1o/');_S=np.concatenate([_S[:,0]*(1-u)+_S[:,1]*u for u in(0,.34,.67,1.)]);TRK=cKDTree(_S[:,[0,2]]);TRKY=_S[:,1]
    sys.path.insert(0,'/home/claude/insp');from lib import load as _ld,Grid as _G   # 25_7 と 25_8 の境（z=5000）の 3 m の段：北側をなだらかに下げる
    _q=np.arange(23000.,24000.1,2.);_h=[]
    for _k,_z in(((25,7),4999.6),((25,8),5000.4)):
        _T,_C,_K=_ld('/home/claude/out4_r1o',_k);_m=(_K<2)&terr(_C.astype(int));_h.append(_G(_T[_m],(22990,4900,24010,5100)).tops(np.c_[_q,np.full(len(_q),_z)]))
    SEAM=np.where((_h[1]-_h[0]>.05)&(_h[1]-_h[0]<6),_h[0]-_h[1],0.);print('境の段',SEAM.min().round(1))
    V=geo.Soup();npr=0
    for X,Y in shore.tiles:
        ox,oz=(X-2)*1000+500.,(Y-3)*1000+500.;c=np.array([ox,oz])
        brn=False;dhk=f'{X}_{Y}';hasD=dhk in DH.files
        if not hasD and not len(TA.query_ball_point(c,780)) and X_BROWN.query(c)[0]>900: continue
        refs=shore.ref(X,Y);L_=[shore.load(q) for q in refs];T=np.concatenate([t for t,_ in L_]).astype(float);C=np.concatenate([k[:,0] if k.ndim==3 else k for _,k in L_])[:,:3].astype(int);w=lambda v:v.reshape(-1,3)[:,[0,2]]+c
        full='sw_real' in refs[0];g=terr(C);rk=ROCK(C)
        if hasD:   # 四角い崖と細い海 → 陸続き
            q=T.reshape(-1,3).copy();u=np.clip((q[:,[0,2]]+500)/20,0,49.99999);i_=u.astype(int);f_=u-i_;D_=DH[dhk];v=lambda a,b:D_[i_[:,1]+b,i_[:,0]+a]
            dh=(v(0,0)*(1-f_[:,0])*(1-f_[:,1])+v(1,0)*f_[:,0]*(1-f_[:,1])+v(0,1)*(1-f_[:,0])*f_[:,1]+v(1,1)*f_[:,0]*f_[:,1]).reshape(-1,3);T[:,:,1]+=dh
            k=dh.max(1)>1.2;nz=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);nz=np.abs(nz[:,1])/(np.linalg.norm(nz,axis=1)+1e-9);cy=T[:,:,1].mean(1);R_=np.random.default_rng(X*77+Y);j_=R_.uniform(.96,1.04,len(T))[:,None];zz_=R_.uniform(-6,6,len(T))
            for m_,v_ in((k&(cy>30+zz_),(62,86,50)),(k&(cy<=30+zz_),(97,121,66)),(k&(cy<7+zz_/3),(118,130,77)),(k&(nz<.70)&(cy>9),(113,105,93)),(k&(cy<.35),(196,180,140))): C[m_]=np.clip(np.array(v_)*j_[m_],0,255)
        if (X,Y)==(25,8):
            q=T.reshape(-1,3);T[:,:,1]+=(np.interp(q[:,0]+c[0],_q,SEAM)*np.clip(1-(q[:,2]+c[1]-5000)/70,0,1)**1.5).reshape(-1,3)*g[:,None];hasD=True
        if X_BROWN is not None:
            d_=X_BROWN.query(T.mean(1)[:,[0,2]]+c)[0];k=(d_<330)&(np.abs(C-[126,106,82]).max(1)<=14)&(T[:,:,1].mean(1)>2.5)
            if k.any(): nz=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);nz=np.abs(nz[:,1])/(np.linalg.norm(nz,axis=1)+1e-9);j_=np.random.default_rng(X*7+Y).uniform(.96,1.04,len(T))[:,None];C[k]=np.where((nz<.66)[k][:,None],(113,105,93),(62,86,50))*j_[k];brn=True
            else: brn=False
        m=T.mean(1)[:,[0,2]]+c;r=np.linalg.norm(T-T.mean(1,keepdims=True),axis=2).max(1);bed=np.abs(C-[104,102,98]).max(1)<=2;kd=KS.query(m)[0];g&=~(bed&(kd<13));yc_,ec_,_=fieldA(m);near=g&((ec_<r+46)|(yc_-r/SL-.5<T[:,:,1].max(1)))
        if not near.any() and not hasD and not brn: continue
        # 高架の橋脚を川底まで
        nn=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);v=np.abs(nn[:,1])/(np.linalg.norm(nn,axis=1)+1e-9);k=(~g)&(v<.05)&(np.ptp(T[:,:,1],1)>2.2)&(np.abs(C[:,0]-C[:,2])<16)&(np.hypot(np.ptp(T[:,:,0],1),np.ptp(T[:,:,2],1))<4.5)&(kd<8);f,e,_=field(m);k&=f<T[:,:,1].min(1)+1.5
        P_=T[k];pm=m[k];pc=C[k];left=np.ones(len(P_),bool)
        while left.any():
            i=np.where(left)[0][0];q=left&(np.hypot(*(pm-pm[i]).T)<2.6);left&=~q;Q=np.unique((P_[q].reshape(-1,3)[:,[0,2]]+c).round(3),axis=0)
            if len(Q)<3: continue
            try: h=Q[ConvexHull(Q).vertices]
            except Exception: continue
            geo.prism(V,[tuple(z) for z in h],float(field(pm[i][None])[0][0])-3,float(P_[q][:,:,1].min())+.6,tuple(int(x) for x in np.median(pc[q],axis=0)),top=False);npr+=1
        keep,kc=T[~near],C[~near];wk,wc,wf=T[near],C[near],(rk|full)[near];done=[];dc=[];df=[]
        for it in range(10):
            p,q=wk,wk[:,[1,2,0]];Ln=np.hypot(p[:,:,0]-q[:,:,0],p[:,:,2]-q[:,:,2]);M=(p+q)/2;dd=TA.query((M[:,:,[0,2]]+c).round(2).reshape(-1,2))[0].reshape(-1,3);sp=(Ln>6.5)&(dd-Ln/2<58);n=sp.any(1);done.append(wk[~n]);dc.append(wc[~n]);df.append(wf[~n])
            if not n.any(): break
            wk,wc,wf,sp,M,Ln=wk[n],wc[n],wf[n],sp[n],M[n],Ln[n];kk=np.where(sp,Ln.round(3),-1).argmax(1);i=np.arange(len(wk));p0,p1,p2,q=wk[i,kk],wk[i,(kk+1)%3],wk[i,(kk+2)%3],M[i,kk];wk=np.concatenate([np.stack([p0,q,p2],1),np.stack([q,p1,p2],1)]);wc=np.concatenate([wc,wc]);wf=np.concatenate([wf,wf])
        else: done.append(wk);dc.append(wc);df.append(wf)
        D,DC,DF=np.concatenate(done),np.concatenate(dc),np.concatenate(df);q_=w(D);fa_,ea_,_=fieldA(q_);dk_,ik_=TRK.query(q_);yk_=TRKY[ik_]-D.reshape(-1,3)[:,1];emb=(dk_<17)&(yk_>-.6)&(yk_<3.);f=np.where(np.repeat(DF,3)|~emb,fa_,field(q_)[0]).reshape(-1,3) if len(D) else np.zeros((0,3));y=D[:,:,1].copy();D[:,:,1]=np.minimum(y,f);ch=(y-D[:,:,1]).max(1)>.05
        if not ch.any() and not hasD and not brn: continue
        cm=D.mean(1)[:,[0,2]]+c;_,e,i=fieldA(cm);cy=D[:,:,1].mean(1);md=MA[i]>0;G_=np.random.default_rng(X*100+Y).uniform(.95,1.05,len(D))[:,None];col=DC.copy();wat=md&(e<-1.2);grv=md&(e>=-1.2)&(e<2.6);wh=md&(e<0)&(SA[i]>.10)
        for k,v_ in ((ch&~md&(cy<.25),(116,118,102)),(ch&~md&(cy>=.25)&(cy<1.7),(158,154,122)),(ch&~md&(cy>=1.7),(104,128,72)),(ch&md&(e>=2.6),(98,122,70)),(ch&grv,(172,168,154)),(ch&wat,(84,122,134)),(ch&wh,(190,204,206))): col[k]=np.clip(np.array(v_)*G_[k],0,255)
        T2,C2=np.concatenate([keep,D]),np.concatenate([kc,col]);base=f'meshes/sw_roads/arid_island_{X}_{Y}_rv3';fs=[]
        for k,s0 in enumerate(range(0,len(T2),21840)): p=base+(f'_{k}' if k else '')+'.mesh';geo.write_mesh(T2[s0:s0+21840],C2[s0:s0+21840].astype(np.uint8),OUT+p);fs.append(p)
        SS=geo.Soup();SS.P=list(T2);SS.C=[(0,0,0)]*len(T2);geo.write_phys(SS,OUT+base+'.phys')
        xf=next(q for q in(f'{b0}data/tiles/arid_island_{X}_{Y}.xml' for b0 in(OUT,'/home/claude/mod/','/home/claude/rom/')) if os.path.exists(q));s=open(xf).read();s=re.sub(r'[\t ]*<mesh id="mesh0_\d+"[^>]*>[\s\S]*?</mesh>[\t ]*\r?\n?','',s).replace(refs[0],fs[0])
        if len(fs)>1: s=re.sub(r'(<mesh id="mesh0"[^>]*>[\s\S]*?</mesh>)',lambda m_:m_[1]+''.join(f'\n\t\t<mesh id="mesh0_{k}" file_name="{p}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,p in enumerate(fs[1:],1)),s,count=1)
        s,k=re.subn(r'file_name="meshes/sw_(?:roads|real)/[^"]*\.phys"',f'file_name="{base}.phys"',s);assert k==1,(X,Y,k);open(f'{OUT}data/tiles/arid_island_{X}_{Y}.xml','w').write(s);sh=next((b+refs[0][:-5]+'_shadow.mesh' for b in(OUT,'/home/claude/mod/') if os.path.exists(b+refs[0][:-5]+'_shadow.mesh')),None)
        if sh: shutil.copy(sh,OUT+base+'_shadow.mesh')
        print(X,Y,'三角形',len(T),'→',len(T2),'変えた',int(ch.sum()));st['n']+=1
        st['崖を直した']+=int(hasD);TOUCH=globals().setdefault('TOUCH',[]);TOUCH.append((X,Y))
    json.dump(TOUCH,open('touch.json','w'))
    od='/home/claude/out_riv2';os.system('rm -rf '+od);os.makedirs(od+'/meshes/sw_shin');INS={};S={}
    for t,c_ in zip(V.P,V.C): k=(2+int(t[:,0].mean()//1000),3+int(t[:,2].mean()//1000));q=S.setdefault(k,geo.Soup());q.P.append(t-[(k[0]-2)*1000+500.,0,(k[1]-3)*1000+500.]);q.C.append(c_)
    for (X,Y),q in S.items():
        t=f'arid_island_{X}_{Y}';fs=geo.write_meshes(q,f'{od}/meshes/sw_shin/{t}_g2');geo.write_phys(q,f'{od}/meshes/sw_shin/{t}_g2.phys');INS[t]=dict(meshes=[f'\t\t<mesh id="swu_g2_{k}" file_name="meshes/sw_shin/{os.path.basename(f)}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,f in enumerate(fs)],physics_meshes=[f'\t\t<physics_mesh id="swu_g2_ph" file_name="meshes/sw_shin/{t}_g2.phys">\n\t\t\t<transform/>\n\t\t</physics_mesh>'])
    json.dump(INS,open(od+'/insert_riv.json','w'));print('橋脚',npr,dict(st))
