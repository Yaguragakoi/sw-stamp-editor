# 書き出し結果の検査：穴・線路のつながり・勾配・曲線・ファイル参照
import dem,sys,os,re,glob,struct,math,numpy as np,collections
out,box=sys.argv[1],list(map(int,sys.argv[2:6]))
A=dem.dem(*box,px=2)[0]
B0='/home/claude/mod/';res=glob.glob(out+'/data/tiles/*.xml')
ref=dem.terr_ref;load=dem.load
def tr(X,Y):
    f=f'{out}/data/tiles/arid_island_{X}_{Y}.xml'
    if os.path.exists(f): return [x for x in re.findall(r'file_name="(meshes/sw_r(?:eal|oads)/[^"]*\.mesh)"',open(f).read()) if '_shadow' not in x]
    return ref(X,Y)
def ld(p):
    if os.path.exists(out+'/'+p): dem.M=out+'/'
    r=load(p);dem.M=B0;return r
dem.terr_ref,dem.load=tr,ld
B=dem.dem(*box,px=2)[0]
new=np.isnan(B)&~np.isnan(A);print('新しい穴の画素(2m):',new.sum())
j,i=np.where(new);print([(int(box[0]+a*2),int(box[2]+b*2)) for a,b in list(zip(i,j))[:12]])
G=collections.defaultdict(set);P={}
for f in glob.glob(B0+'data/tiles/*.xml')+[x for x in res if not os.path.exists(B0+'data/tiles/'+os.path.basename(x))]:
    n=os.path.basename(f)
    if os.path.exists(f'{out}/data/tiles/{n}'): f=f'{out}/data/tiles/{n}'
    m=re.search(r'arid_island_(\d+)_(\d+)\.xml',n)
    if not m: continue
    ox,oz=dem.center(int(m[1]),int(m[2]));s=open(f).read()
    if f.startswith(out):
        miss=[x for x in re.findall(r'file_name="([^"]+)"',s) if x.startswith('meshes/sw_') and not os.path.exists(B0+x) and not os.path.exists(out+'/'+x)]
        big=[(x,struct.unpack_from('<H',open((out+'/' if os.path.exists(out+'/'+x) else B0)+x,'rb').read(),8)[0]) for x in re.findall(r'file_name="(meshes/sw_roads[^"]+\.mesh)"',s)]
        print(n,'参照切れ',miss,big,'edit_area',s.count('<edit_area '))
    t=re.search(r'<train_tracks>([\s\S]*?)</train_tracks>',s)
    if not t: continue
    for e in re.finditer(r'<track\b([^>]*?)(/>|>([\s\S]*?)</track>)',t[1]):
        q=re.search(r'\bid="([^"]*)"',e[1])[1];b=e[3] or '';g=lambda k:float((re.search(r'\b'+k+r'="([^"]*)"',b) or [0,0])[1])
        k=(n,q);P[k]=np.array([ox+g('30'),g('31'),oz+g('32')])
        for x in re.findall(r'<link\b[^>]*id="([^"]*)"',b): G[k].add((n,x))
bad=[(a,b) for a in G for b in G[a] if b not in P or a not in G[b]];print('片方向・行き先なしリンク',len(bad),bad[:4])
# タイル境界：0.5 m 以内の点を同じとみなす
cell=collections.defaultdict(list)
for k,p in P.items(): cell[(round(p[0]),round(p[2]))].append(k)
par={k:k for k in P}
def f(a):
    while par[a]!=a: par[a]=par[par[a]];a=par[a]
    return a
for a in G:
    for b in G[a]:
        if b in P: par[f(a)]=f(b)
for k,p in P.items():
    for dx in(-1,0,1):
        for dz in(-1,0,1):
            for q in cell[(round(p[0])+dx,round(p[2])+dz)]:
                if q[0]!=k[0] and np.linalg.norm(P[q]-p)<.6: par[f(k)]=f(q)
c=collections.Counter(f(k) for k in P);print('線路の連結成分（上位）',c.most_common(6))
I=lambda p:box[0]<p[0]<box[1] and box[2]<p[2]<box[3]
gr=[];cv=[];deg=collections.Counter()
for a in G:
    if a not in P or not I(P[a]): continue
    deg[len(G[a])]+=1
    for b in G[a]:
        if b in P:
            d=P[b]-P[a];h=math.hypot(d[0],d[2]);
            if h>.5: gr.append((abs(d[1])/h,tuple(P[a].round())))
    if len(G[a])==2:
        u,v=[P[x] for x in G[a] if x in P][:2] if all(x in P for x in G[a]) else (None,None)
        if u is not None:
            d1=P[a]-u;d2=v-P[a];l1=math.hypot(d1[0],d1[2]);l2=math.hypot(d2[0],d2[2])
            if min(l1,l2)>1:
                th=abs(math.atan2(d1[0]*d2[2]-d1[2]*d2[0],d1[0]*d2[0]+d1[2]*d2[2]));
                if th>1e-3: cv.append(((l1+l2)/2/th,tuple(P[a].round()),round(math.degrees(th),1)))
print('接続数',dict(deg),'最大勾配',sorted(gr)[-3:],'最小半径',sorted(cv)[:6])
for r,_,_ in []: pass
print('行き止まり',[tuple(P[a].round()) for a in G if a in P and I(P[a]) and len(G[a])==1][:20])
