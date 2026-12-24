# 東京湾の岸を作り直す：地形の三角形を baygeo の線で切り、陸は平らな埋立地に、海は掘り下げる。 bayfront.py <入> <出>（出は入のハードリンクの写しでよい）
import sys,re,os,shutil;sys.path[:0]=['/home/claude/fix','/home/claude/yk','/home/claude/models','/home/claude/shin'];IN,OUT=[a.rstrip('/')+'/' for a in sys.argv[1:3]];sys.argv=['x']
import numpy as np,geo,shore,shapely;shore.OUT=IN;from baygeo import *;from shapely.prepared import prep
GRY=np.array([156,156,150]);GRN=np.array([118,128,76]);PU=unary_union(PORT);DU=unary_union(DECK);RB=R.boundary;OP=[Point(p) for p in OPEN];ss=lambda t:(lambda t:t*t*(3-2*t))(np.clip(t,0,1))
def yl(p,y):
    P=shapely.points(p);d=shapely.distance(LAND_EDGE,P);inp=shapely.distance(PU,P);dk=shapely.distance(DU,P);w=np.maximum(1-ss((d-9)/36),1-ss(inp/22));w=w*ss(shapely.distance(RB,P)/12);b=3.3+.2*(1-ss(dk/26))
    for o in OP: w=w*ss((shapely.distance(o,P)-8)/40)
    n=np.maximum(y,3.0*ss(shapely.distance(RB,P)/6)+np.minimum(y,3.0)*(1-ss(shapely.distance(RB,P)/6)));return n+(b-n)*w
def ys(p,y):
    P=shapely.points(p);w=ss(shapely.distance(RB,P)/22)
    for o in OP: w=w*ss((shapely.distance(o,P)-8)/40)
    return y+(np.minimum(y,-7.2)-y)*w
def tris(g):
    for q in getattr(g,'geoms',[g]):
        if q.geom_type!='Polygon' or q.area<1e-4: continue
        for t in shapely.constrained_delaunay_triangles(q).geoms: yield np.array(t.exterior.coords)[:3]
RL=R.difference(SW_).buffer(0);RS=R.intersection(SW_).buffer(0);shapely.prepare(RL);shapely.prepare(RS);shapely.prepare(R);RG=RL.intersection(GS).buffer(0);RN=RL.difference(GS).buffer(0);shapely.prepare(RG);shapely.prepare(RN);n=0
for X,Y in [(x,y) for x in range(24,28) for y in range(5,8)]:
    c=np.array([(X-2)*1000+500.,(Y-3)*1000+500.])
    if not R.intersects(box(*(c-500),*(c+500))): continue
    refs=shore.ref(X,Y);L=[shore.load(q) for q in refs];T=np.concatenate([t for t,_ in L]).astype(float);C=np.concatenate([k[:,0] if k.ndim==3 else k for _,k in L])[:,:3].astype(int)
    w=T[:,:,[0,2]]+c;G=shapely.polygons(np.concatenate([w,w[:,:1]],1));hit=shapely.intersects(R,G);up=np.abs((w[:,1,0]-w[:,0,0])*(w[:,2,1]-w[:,0,1])-(w[:,1,1]-w[:,0,1])*(w[:,2,0]-w[:,0,0]))>1e-3;NT=[];NC=[]
    for i in np.where(hit)[0]:
        if not up[i]:
            NT.append(None if G[i].distance(SW_)<60 else T[i]);NC.append(C[i])
            if NT[-1] is None: NT.pop();NC.pop()
            continue
        a,b,e=w[i];M=np.array([b-a,e-a]).T;y=T[i][:,1]
        def Hh(p): uv=np.linalg.solve(M,(p-a).T).T;return y[0]+uv[:,0]*(y[1]-y[0])+uv[:,1]*(y[2]-y[0])
        for kind,z in((0,G[i].difference(R)),(1,G[i].intersection(RG)),(3,G[i].intersection(RN)),(2,G[i].intersection(RS))):
            if z.is_empty: continue
            for t in tris(z):
                h=Hh(t);h=h if kind==0 else yl(t,h) if kind in(1,3) else ys(t,h);q=np.c_[t[:,0]-c[0],h,t[:,1]-c[1]]
                if np.cross(q[2]-q[0],q[1]-q[0])[1]<0: q=q[[0,2,1]]
                m=Point(t.mean(0));col=C[i]
                if kind in(1,3):
                    was=np.abs(C[i]-GRY).max()<12 or y.min()<2 or abs(C[i][0]-C[i][1])<8
                    if kind==1: col=GRY
                    elif was and h.mean()>1: col=GRN+((int(t[0,0]*7+t[0,1]*3)%7)-3)
                elif kind==2: col=np.array([128,132,120])
                NT.append(q);NC.append(col)
    if not NT: continue
    T=np.concatenate([T[~hit],np.array(NT)]);C=np.concatenate([C[~hit],np.array(NC)]);t=f'arid_island_{X}_{Y}';base=f'meshes/sw_roads/{t}_bf';fs=[];xf=next(q for q in(f'{b}data/tiles/{t}.xml' for b in(OUT,'/home/claude/mod/','/home/claude/rom/')) if os.path.exists(q)) if any(os.path.exists(f'{b}data/tiles/arid_island_{X}_{Y}.xml') for b in(OUT,'/home/claude/mod/','/home/claude/rom/')) else None;print('XML',xf);s=open(xf).read()
    for k,s0 in enumerate(range(0,len(T),21840)):
        p=base+(f'_{k}' if k else '')+'.mesh'
        if os.path.exists(OUT+p): os.remove(OUT+p)
        geo.write_mesh(T[s0:s0+21840],np.clip(C[s0:s0+21840],0,255).astype(np.uint8),OUT+p);fs.append(p)
    S=geo.Soup();S.P=list(T);S.C=[(0,0,0)]*len(T)
    if os.path.exists(OUT+base+'.phys'): os.remove(OUT+base+'.phys')
    geo.write_phys(S,OUT+base+'.phys');old=re.search(r'<mesh id="mesh0"[^>]*file_name="([^"]*)"',s)[1];phs=re.findall(r'file_name="(meshes/sw_(?:roads|real)/[^"]*\.phys)"',s);assert len(phs)==1,(t,phs)
    s=re.sub(r'[\t ]*<mesh id="mesh0_\d+"[^>]*>[\s\S]*?</mesh>[\t ]*\r?\n?','',s).replace(old,fs[0]).replace(phs[0],base+'.phys')
    if len(fs)>1: s=re.sub(r'(<mesh id="mesh0"[^>]*>[\s\S]*?</mesh>)',lambda m_:m_[1]+''.join(f'\n\t\t<mesh id="mesh0_{k}" file_name="{p}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,p in enumerate(fs[1:],1)),s,count=1)
    sh=next((b+old[:-5]+'_shadow.mesh' for b in(IN,'/home/claude/mod/') if os.path.exists(b+old[:-5]+'_shadow.mesh')),None)
    if sh: shutil.copyfile(sh,OUT+base+'_shadow.mesh')
    os.path.exists(OUT+f'data/tiles/{t}.xml') and os.remove(OUT+f'data/tiles/{t}.xml');open(f'{OUT}data/tiles/{t}.xml','w').write(s);print(X,Y,'触れた面',int(hit.sum()),'→',len(NT))
