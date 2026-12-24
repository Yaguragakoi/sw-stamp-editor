# 線路のトンネルの天井を上げる（電気機関車のパンタグラフや屋根の角が当たらないように）。仕上げの out を直接直す。1 回だけかける。 tun.py <out> [上げる高さ]
import sys,re,os,shutil;sys.path[:0]=['/home/claude/yk','/home/claude/models','/home/claude/shin'];OUT=sys.argv[1].rstrip('/')+'/';UP=float(sys.argv[2]) if len(sys.argv)>2 else 1.4;sys.argv=['x']
import numpy as np,geo,shore;shore.OUT=OUT;from ray import tracks;from dem import center;from scipy.spatial import cKDTree
IN=(152,150,142);LAMP=(255,238,190);FC=((212,209,200),(140,138,132),(120,118,112),(118,116,110),(160,158,150));F={}
xml=lambda X,Y:next((q for q in(f'{b}data/tiles/arid_island_{X}_{Y}.xml' for b in(OUT,'/home/claude/mod/')) if os.path.exists(q)),None)
def rails(X,Y):
    f=xml(X,Y)
    if not f: return np.zeros((0,3))
    if (X,Y) not in F:
        c=center(X,Y);o=np.array([c[0],0,c[1]]);P=[]
        for a,b in tracks(open(f).read()): n=max(1,int(np.hypot(*(b-a)[[0,2]])/1.5));P+=[a+(b-a)*i/n+o for i in range(n+1)]
        F[X,Y]=np.array(P) if P else np.zeros((0,3))
    return F[X,Y]
nt=0
for X,Y in shore.tiles:
    refs=shore.ref(X,Y)
    if not refs or not xml(X,Y): continue
    L=[shore.load(q) for q in refs];T=np.concatenate([t for t,_ in L]).astype(float);C=np.concatenate([k[:,0] if k.ndim==3 else k for _,k in L])[:,:3].astype(int);is_=lambda c:np.abs(C-c).max(1)<4
    a=is_(IN)
    if a.sum()<12: continue
    P=np.concatenate([rails(X+i,Y+j) for i in(-1,0,1) for j in(-1,0,1)])
    if not len(P): continue
    c=center(X,Y);K=cKDTree(P[:,[0,2]]);v=T.reshape(-1,3);w=v[:,[0,2]]+[c[0],c[1]]
    def hr(i):   # いちばん近い線路からの高さと横の距離（高さの合う線路）
        d,j=K.query(w[i],k=8,distance_upper_bound=10);h=np.where(np.isfinite(d),v[i,1][:,None]-P[np.minimum(j,len(P)-1),1],99);ok=np.isfinite(d)&(h>-2.)&(h<9.8);d=np.where(ok,d,99);q=d.argmin(1);r=np.arange(len(i));return h[r,q],d[r,q]
    vi=np.repeat(a|is_(LAMP),3);i=np.where(vi)[0];h,d=hr(i);ar=np.where((d<8.5),np.clip((h-1.5)/.6,0,1),0.);dy=np.zeros(len(v));dy[i]=ar*UP;up=i[ar>.5]
    if not len(up): continue
    KU=cKDTree(v[up]);f=np.zeros(len(T),bool)
    for q in FC: f|=is_(q)
    j=np.where(np.repeat(f,3))[0];e,_=KU.query(v[j]);h,d=hr(j);m=((e<.95)&(h>1.7))|((h>5.9)&(d<8.6)&(e<3.5));dy[j[m]]=UP
    KH=cKDTree(v[up][:,[0,2]]);tj=np.where(np.repeat(~(f|a|is_(LAMP)),3))[0];e2,_=KH.query(v[tj][:,[0,2]],distance_upper_bound=2.6);tj=tj[np.isfinite(e2)]   # 天井のすぐ上の地面：新しい天井より上へ
    if len(tj): h,d=hr(tj);q=(d<7.6)&(h>4.8)&(h<8.7);dy[tj[q]]=8.7-h[q]
    v0=v.copy();v[:,1]+=dy;T=v.reshape(-1,3,3);nt+=1;t=f'arid_island_{X}_{Y}';base=f'meshes/sw_roads/{t}_tu';fs=[];s=open(xml(X,Y)).read();os.makedirs(OUT+'meshes/sw_roads',exist_ok=True)
    for k,s0 in enumerate(range(0,len(T),21840)): p=base+(f'_{k}' if k else '')+'.mesh';geo.write_mesh(T[s0:s0+21840],np.clip(C[s0:s0+21840],0,255).astype(np.uint8),OUT+p);fs.append(p)
    S=geo.Soup();S.P=list(T);S.C=[(0,0,0)]*len(T);geo.write_phys(S,OUT+base+'.phys');old=re.search(r'<mesh id="mesh0"[^>]*file_name="([^"]*)"',s)[1];phs=re.findall(r'file_name="(meshes/sw_(?:roads|real)/[^"]*\.phys)"',s);assert len(phs)==1,(t,phs)
    s=re.sub(r'[\t ]*<mesh id="mesh0_\d+"[^>]*>[\s\S]*?</mesh>[\t ]*\r?\n?','',s).replace(old,fs[0]).replace(phs[0],base+'.phys')
    if len(fs)>1: s=re.sub(r'(<mesh id="mesh0"[^>]*>[\s\S]*?</mesh>)',lambda m_:m_[1]+''.join(f'\n\t\t<mesh id="mesh0_{k}" file_name="{p}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,p in enumerate(fs[1:],1)),s,count=1)
    sh=next((b+old[:-5]+'_shadow.mesh' for b in(OUT,'/home/claude/mod/') if os.path.exists(b+old[:-5]+'_shadow.mesh')),None)
    if sh: shutil.copyfile(sh,OUT+base+'_shadow.mesh')
    g=OUT+f'data/tiles/{t}.xml';os.path.exists(g) and os.remove(g);open(g,'w').write(s);print(X,Y,'上げた点',int((dy>0).sum()),flush=True)
print('天井を上げたタイル',nt)
