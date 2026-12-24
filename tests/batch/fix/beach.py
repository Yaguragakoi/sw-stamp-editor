# 砂浜の先の海底を急に深くして、浅瀬が海を埋めて見えないようにする。海に散らばる小さな砂の盛り上がりは沈め、島らしい大きさのものは岩と緑の島にする（仕上げの out5 を直接直す。1 回だけかける）
import sys,re,os,shutil;sys.path[:0]=['/home/claude/yk','/home/claude/models','/home/claude/shin','/home/claude/insp'];OUT=sys.argv[1].rstrip('/')+'/';NAME=sys.argv[2];sys.argv=['x']   # NAME＝検査の控えに使う名前（out5 への新しい別名）
import numpy as np,geo,shore,lib as L;shore.OUT=OUT;from scipy import ndimage as nd
PX=5.;TL=shore.tiles;X0=min((x-2)*1000 for x,_ in TL)-200;Z0=min((y-3)*1000 for _,y in TL)-200;W=int((max((x-1)*1000 for x,_ in TL)+200-X0)/PX);HH=int((max((y-2)*1000 for _,y in TL)+200-Z0)/PX)
G=np.full((HH,W),-30.,np.float32);D={};OV=[]
for X,Y in TL:
    r=shore.ref(X,Y)
    if not r: continue
    q=[shore.load(p) for p in r];T=np.concatenate([t for t,_ in q]).astype(float);C=np.concatenate([k[:,0] if k.ndim==3 else k for _,k in q])[:,:3];c=np.array([(X-2)*1000+500.,(Y-3)*1000+500.])
    D[X,Y]=(r,T,C,c)
    w=T+[c[0],0,c[1]];ix=int(((X-2)*1000-X0)/PX);iz=int(((Y-3)*1000-Z0)/PX);n=int(1000/PX);h=np.asarray(L.rast(w.astype(np.float32),C.astype(np.uint8),np.zeros(len(T),np.uint8),(X-2)*1000.,(Y-3)*1000.,PX,n,n)[0])
    h=np.where(h<-1e8,-30,h);G[iz:iz+n,ix:ix+n]=np.maximum(G[iz:iz+n,ix:ix+n],h)
np.save('/tmp/bG.npy',G)
def samp(A,x,z): return nd.map_coordinates(A,[(z-Z0)/PX-.5,(x-X0)/PX-.5],order=1,mode='nearest')
# 置き物（岸壁・橋脚・港など）の根もと：埋まっている端の高さより下へは海底を下げない
K0=np.full(G.shape,-99.,np.float32);TOP=np.zeros(G.shape,bool)
for X,Y in D:
    T,C,K=L.load(NAME,(X,Y),True);k=K>1
    if not k.any(): continue
    v=T[k].reshape(-1,3);v=v[v[:,1]<.6]
    if not len(v): continue
    h=samp(G,v[:,0],v[:,2]);iz=((v[:,2]-Z0)/PX).astype(int).clip(0,HH-1);ix=((v[:,0]-X0)/PX).astype(int).clip(0,W-1);TOP[iz,ix]=True;b=(v[:,1]<h-.03)&(v[:,1]>h-25)&(h<.5);np.maximum.at(K0,(iz[b],ix[b]),v[b,1]+.15)
KEEP=nd.maximum_filter(K0,size=9)
land=G>.05;lab,n=nd.label(land,np.ones((3,3)));ar=np.bincount(lab.ravel())*PX*PX;mx=nd.maximum(G,lab,np.arange(n+1));ob=nd.maximum(nd.maximum_filter(TOP,5).astype(int),lab,np.arange(n+1))
sink=np.array([i>0 and ar[i]<2500 and mx[i]<3.5 and not ob[i] for i in range(n+1)]);isl=np.array([i>0 and 2500<=ar[i]<45000 and mx[i]<5 and not ob[i] for i in range(n+1)])
print('陸のかたまり',n,'沈める小さな砂山',int(sink.sum()),'島にする',int(isl.sum()));S_=sink[lab];I_=isl[lab];FL_=nd.binary_fill_holes(I_)&~I_;I_=I_|FL_;G[FL_]=.8
for i in np.where(isl)[0]: z,x=nd.center_of_mass(lab==i);print('  島',round(x*PX+X0),round(z*PX+Z0),round(ar[i]),round(float(mx[i]),1))
land2=(land|FL_)&~S_;dist=nd.distance_transform_edt(~land2)*PX;sd=nd.distance_transform_edt(~S_)*PX;ins=np.where(I_,nd.distance_transform_edt(I_)*PX,0.);In=nd.maximum_filter(I_,5)
tot=0
for (X,Y),(refs,T,C,c) in D.items():
    v=T.reshape(-1,3);w=v[:,[0,2]]+c;y0=v[:,1].copy();y=y0.copy()
    if y.min()>.3: continue
    d=samp(dist.astype(np.float32),w[:,0],w[:,1]);lim=-(.35+np.maximum(d-2.5,0)*.24);lim=np.maximum(lim,-7.5);kp=samp(KEEP,w[:,0],w[:,1]);kp=np.where(kp>-60,kp,-99);k=(y<-.02);y[k]=np.minimum(y[k],np.maximum(lim,kp)[k])
    s_=samp(sd.astype(np.float32),w[:,0],w[:,1]);k=(s_<14)&(y0<3.6)&(d>12);y[k]=np.minimum(y[k],np.maximum(lim,kp)[k])
    fl_=samp(FL_.astype(np.float32),w[:,0],w[:,1])>.35;y0=np.where(fl_,np.maximum(y0,.8),y0);y=np.where(fl_,np.maximum(y,.8),y)
    m=(samp(I_.astype(np.float32),w[:,0],w[:,1])>.35)&(y0>.05);e=samp(ins.astype(np.float32),w[:,0],w[:,1]);y[m]+=np.minimum(np.maximum(e[m]-6,0)*.42,11)*(.8+.4*np.abs(np.sin(w[m,0]*.071+w[m,1]*.053)))
    v[:,1]=y;ch=(np.abs(y-y0)+fl_*1.).reshape(-1,3).max(1)>.03
    if not ch.any(): continue
    T=v.reshape(-1,3,3);mt=m.reshape(-1,3).any(1)&(T[:,:,1].mean(1)>1.6);C=C.copy()
    if mt.any():
        nn=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);sl=np.abs(nn[:,1])/(np.linalg.norm(nn,axis=1)+1e-9);C[mt&(sl>=.86)]=(82,118,62);C[mt&(sl<.86)]=(122,108,84)
    tot+=int(ch.sum());t=f'arid_island_{X}_{Y}';base=f'meshes/sw_roads/{t}_be';fs=[];xf=next((q for q in(f'{b}data/tiles/{t}.xml' for b in(OUT,'/home/claude/mod/')) if os.path.exists(q)),None)
    if not xf: print('タイル無し',t);continue
    s=open(xf).read()
    if refs[0] not in s: print('飛ばす',t,refs[0]);continue
    old=re.search(r'<mesh id="mesh0"[^>]*file_name="([^"]*)"',s);phs=re.findall(r'file_name="(meshes/sw_(?:roads|real)/[^"]*\.phys)"',s)
    if not old or len(phs)!=1: print('飛ばす',t,phs,refs[:2]);continue
    old=old[1]
    for k,s0 in enumerate(range(0,len(T),21840)): p=base+(f'_{k}' if k else '')+'.mesh';os.makedirs(OUT+'meshes/sw_roads',exist_ok=True);geo.write_mesh(T[s0:s0+21840],C[s0:s0+21840].astype(np.uint8),OUT+p);fs.append(p)
    S=geo.Soup();S.P=list(T);S.C=[(0,0,0)]*len(T);geo.write_phys(S,OUT+base+'.phys')
    s=re.sub(r'[\t ]*<mesh id="mesh0_\d+"[^>]*>[\s\S]*?</mesh>[\t ]*\r?\n?','',s).replace(old,fs[0]).replace(phs[0],base+'.phys')
    if len(fs)>1: s=re.sub(r'(<mesh id="mesh0"[^>]*>[\s\S]*?</mesh>)',lambda m_:m_[1]+''.join(f'\n\t\t<mesh id="mesh0_{k}" file_name="{p}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,p in enumerate(fs[1:],1)),s,count=1)
    sh=next((b+old[:-5]+'_shadow.mesh' for b in(OUT,'/home/claude/mod/') if os.path.exists(b+old[:-5]+'_shadow.mesh')),None)
    if sh: shutil.copy(sh,OUT+base+'_shadow.mesh')
    open(f'{OUT}data/tiles/{t}.xml','w').write(s)
print('下げた面',tot)
