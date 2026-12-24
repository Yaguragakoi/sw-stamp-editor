# 漁港の中と出入口を浚渫：海底を -4.2 m まで下げる（仕上げの out5 を直接直す。何度かけてもよい）
import sys,re,os,json,shutil;sys.path[:0]=['/home/claude/yk','/home/claude/models','/home/claude/shin'];OUT=sys.argv[1].rstrip('/')+'/';sys.argv=['x']
import numpy as np,geo,shore;shore.OUT=OUT
G=json.load(open('/home/claude/land2/gyo.json'));M={q[0].split(' ')[0]:q for q in json.load(open('/home/claude/land2/marks_gyo.json'))};H=[]
for n,en,(x,z,g) in G: g=np.array(g)/np.hypot(*g);c=np.array(M[en][4:6])-g*8;H.append((n,c,g,np.array([g[1],-g[0]])))
for X,Y in shore.tiles:
    c=np.array([(X-2)*1000+500.,(Y-3)*1000+500.]);Q=[h for h in H if (np.abs(h[1]-c)<720).all()];KU=(X,Y)==(24,5)   # 久里浜のフェリー
    if not Q and not KU: continue
    refs=shore.ref(X,Y)
    if not refs: continue
    L=[shore.load(q) for q in refs];T=np.concatenate([t for t,_ in L]).astype(float);C=np.concatenate([k[:,0] if k.ndim==3 else k for _,k in L])[:,:3];v=T.reshape(-1,3);w=v[:,[0,2]]+c;y0=v[:,1].copy()
    for n,o,g,e in Q:
        a=(w-o)@e;b=(w-o)@g;d=np.hypot(np.maximum(np.abs(a+8)-62,0),np.maximum(np.maximum(15-b,b-150),0));lim=-4.2+np.maximum(0,d)*.22;k=(b>12)&(v[:,1]<2.2)&(d<30);v[k,1]=np.minimum(v[k,1],lim[k])
    if KU: d=np.hypot(np.maximum(np.abs(w[:,0]-22890)-46,0),np.maximum(np.abs(w[:,1]-2650)-75,0));k=(d<30)&(v[:,1]<2.5)&(w[:,0]>22838);v[k,1]=np.minimum(v[k,1],(-6.+d*.25)[k])
    ch=np.abs(v[:,1]-y0).reshape(-1,3).max(1)>.02
    if not ch.any(): continue
    T=v.reshape(-1,3,3);t=f'arid_island_{X}_{Y}';base=f'meshes/sw_roads/{t}_dg';fs=[];xf=next(q for q in(f'{b}data/tiles/{t}.xml' for b in(OUT,'/home/claude/mod/')) if os.path.exists(q));s=open(xf).read()
    for k,s0 in enumerate(range(0,len(T),21840)): p=base+(f'_{k}' if k else '')+'.mesh';geo.write_mesh(T[s0:s0+21840],C[s0:s0+21840].astype(np.uint8),OUT+p);fs.append(p)
    S=geo.Soup();S.P=list(T);S.C=[(0,0,0)]*len(T);geo.write_phys(S,OUT+base+'.phys')
    old=re.search(r'<mesh id="mesh0"[^>]*file_name="([^"]*)"',s)[1];phs=re.findall(r'file_name="(meshes/sw_(?:roads|real)/[^"]*\.phys)"',s);assert len(phs)==1,(t,phs,refs)
    s=re.sub(r'[\t ]*<mesh id="mesh0_\d+"[^>]*>[\s\S]*?</mesh>[\t ]*\r?\n?','',s).replace(old,fs[0]).replace(phs[0],base+'.phys')
    if len(fs)>1: s=re.sub(r'(<mesh id="mesh0"[^>]*>[\s\S]*?</mesh>)',lambda m_:m_[1]+''.join(f'\n\t\t<mesh id="mesh0_{k}" file_name="{p}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,p in enumerate(fs[1:],1)),s,count=1)
    sh=next((b+old[:-5]+'_shadow.mesh' for b in(OUT,'/home/claude/mod/') if os.path.exists(b+old[:-5]+'_shadow.mesh')),None)
    if sh and sh!=OUT+base+'_shadow.mesh': shutil.copy(sh,OUT+base+'_shadow.mesh')
    open(f'{OUT}data/tiles/{t}.xml','w').write(s);print(t,refs[:2],len(refs),'下げた面',int(ch.sum()))
