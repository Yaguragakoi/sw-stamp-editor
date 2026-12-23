OUT='/home/claude/out4/';shore.OUT=OUT
def terr(C): return ((C[:,1]>C[:,0]+5)&(C[:,1]>C[:,2]+8))|((C[:,0]>C[:,2]+20))|(np.abs(C-[104,102,98]).max(1)<=2)
def carve(field,tiles,tag,emax,edge,color):
    for X,Y in tiles:
        ox,oz=(X-2)*1000+500.,(Y-3)*1000+500.;c=np.array([ox,oz]);COFF[0]=c;refs=shore.ref(X,Y);L_=[shore.load(q) for q in refs];T=np.concatenate([t for t,_ in L_]).astype(float);C=np.concatenate([k[:,0] if k.ndim==3 else k for _,k in L_])[:,:3].astype(int);w=lambda v:v.reshape(-1,3)[:,[0,2]]+c
        g=np.ones(len(T),bool);m=T.mean(1)[:,[0,2]]+c;r=np.linalg.norm(T-T.mean(1,keepdims=True),axis=2).max(1);f,e=field(m);near=g&(e<emax+r)
        if not near.any(): continue
        keep,kc=T[~near],C[~near];wk,wc=T[near],C[near];done=[];dc=[]
        for it in range(10):
            p,q=wk,wk[:,[1,2,0]];Ln=np.hypot(p[:,:,0]-q[:,:,0],p[:,:,2]-q[:,:,2]);M=(p+q)/2;f,e=field((M[:,:,[0,2]]+c).round(2).reshape(-1,2));sp=(Ln>edge)&((e<emax)&(f<M[:,:,1].reshape(-1)+6)).reshape(-1,3);n=sp.any(1);done.append(wk[~n]);dc.append(wc[~n])
            if not n.any(): break
            wk,wc,sp,M,Ln=wk[n],wc[n],sp[n],M[n],Ln[n];k=np.where(sp,Ln.round(3),-1).argmax(1);i=np.arange(len(wk));p0,p1,p2,q=wk[i,k],wk[i,(k+1)%3],wk[i,(k+2)%3],M[i,k];wk=np.concatenate([np.stack([p0,q,p2],1),np.stack([q,p1,p2],1)]);wc=np.concatenate([wc,wc])
        else: done.append(wk);dc.append(wc)
        D,DC=np.concatenate(done),np.concatenate(dc);f=field(w(D))[0].reshape(-1,3);y0=D[:,:,1].copy();D[:,:,1]=np.minimum(y0,f);ch=(y0-D[:,:,1]).max(1)>.05;nn=np.cross(D[:,1]-D[:,0],D[:,2]-D[:,0]);st=np.abs(nn[:,1])/(np.linalg.norm(nn,axis=1)+1e-9);col=color(D,DC,ch,st,np.random.default_rng(X*100+Y))
        T2,C2=np.concatenate([keep,D]),np.concatenate([kc,col]);base=f'meshes/sw_roads/arid_island_{X}_{Y}_{tag}';fs=[];os.makedirs(OUT+'meshes/sw_roads',exist_ok=True)
        for k,s0 in enumerate(range(0,len(T2),21840)): p=base+(f'_{k}' if k else '')+'.mesh';geo.write_mesh(T2[s0:s0+21840],C2[s0:s0+21840].astype(np.uint8),OUT+p);fs.append(p)
        SS=geo.Soup();SS.P=list(T2);SS.C=[(0,0,0)]*len(T2);geo.write_phys(SS,OUT+base+'.phys')
        xf=next(q for q in(f'{b0}data/tiles/arid_island_{X}_{Y}.xml' for b0 in(OUT,'/home/claude/mod/','/home/claude/rom/')) if os.path.exists(q));s=open(xf).read();s=re.sub(r'[\t ]*<mesh id="mesh0_\d+"[^>]*>[\s\S]*?</mesh>[\t ]*\r?\n?','',s).replace(refs[0],fs[0])
        if len(fs)>1: s=re.sub(r'(<mesh id="mesh0"[^>]*>[\s\S]*?</mesh>)',lambda m_:m_[1]+''.join(f'\n\t\t<mesh id="mesh0_{k}" file_name="{p}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,p in enumerate(fs[1:],1)),s,count=1)
        s,k=re.subn(r'file_name="meshes/sw_(?:roads|real)/[^"]*\.phys"',f'file_name="{base}.phys"',s);assert k==1;open(f'{OUT}data/tiles/arid_island_{X}_{Y}.xml','w').write(s);print(X,Y,'三角形',len(T),'→',len(T2),'変えた',int(ch.sum()),'最低',D[:,:,1].min().round(1))
