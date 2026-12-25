import os,re,random,math,lupa.lua53 as lupa,json
from lupa.lua53 import LuaRuntime
s=open('izu_cargo/playlist.xml').read();ZN=[];LOC=[];LN=[];CID=[]
TX=1234.;TZ=-777.   # 世界のずれ（ゲームではタイルごとに置かれる）
for l in re.findall(r'<l id=.*?</l>',s,re.S):
    t=re.search(r'arid_island_(\d+)_(\d+)',l);cs=[]
    for c in re.findall(r'<c .*?</c>',l,re.S):
        q=dict(re.findall(r'(\d\d)="([^"]*)"',re.search('<spawn_transform[^>]*>',c)[0]));f=lambda k,d=0.:float(q.get(k,d));M=[f('00',1),0,f('02'),0,0,1,0,0,f('20'),0,f('22',1),0,f('30'),f('31'),f('32'),1]
        if t:
            X,Y=int(t[1]),int(t[2]);M[12]+=(X-2)*1000+500+TX;M[14]+=(Y-3)*1000+500+TZ;h=[float(v) for v in re.search(r'<max x="([^"]*)" y="([^"]*)" z="([^"]*)"',c).groups()]
            ZN.append((re.search('cargo_zone_import_cargo_type="([^"]*)"',c)[1].split(','),M,[2*v for v in h]))
        else: cs.append((re.search(r' name="([^"]*)"',c)[1].split(','),M,re.search('display_name="([^"]*)"',c)[1]))
    LOC.append(cs);CID.append([re.search(r' id="(\d+)"',c)[1] for c in re.findall(r'<c .*?</c>',l,re.S)]);LN.append(re.search(r'<l id="\d+".*? name="([^"]*)"',l)[1])
def run(seed,hist=None,world=True):
    random.seed(seed);L=LuaRuntime(unpack_returned_tuples=True);W=dict(v={},nid=100,money=0.,rp=0,notes=[],say=[],labels={},desp=[]);T=L.table_from
    def tab(x): return T([tab(i) for i in x]) if isinstance(x,(list,tuple)) else x
    g=L.globals();mat=lambda M:T(M)
    def mul(a,b): A=[a[i+1] for i in range(16)];B=[b[i+1] for i in range(16)];return mat([sum(B[r*4+k]*A[k*4+c] for k in range(4)) for r in range(4) for c in range(4)])
    g.matrix=T(dict(position=lambda m:(m[13],m[14],m[15]),multiply=mul))
    g.property=T(dict(slider=lambda *a:a[4] if world else None))
    zs=T([T(dict(tags=T(t),transform=mat(M),size=T(dict(x=h[0],y=h[1],z=h[2])),name='')) for t,M,h in ZN])
    def spawn(m,ad,l,c,par):
        if not os.path.exists(f'izu_cargo/vehicle_{CID[l][c]}.xml'): W['bad']=W.get('bad',0)+1;return T(dict(vehicle_ids=T([0]),display_name='x',id=0)),True
        W['nid']+=1;i=W['nid'];W['v'][i]=[m[k+1] for k in range(16)];return T(dict(vehicle_ids=T([i]),display_name=LOC[l][c][2],id=i)),True
    def clear(m,*a): return all(math.dist((v[12],v[14]),(m[13],m[15]))>3 for v in W['v'].values())
    def area(m,t,sx,sy,sz):
        d=[m[13]-t[13],m[14]-t[14],m[15]-t[15]];r=[sum(d[k]*t[4*a+k+1] for k in range(3)) for a in range(3)];return abs(r[0])<=sx/2 and abs(r[1])<=sy/2 and abs(r[2])<=sz/2
    def setc(m,r): W['money']=m;W['rp']=r
    def desp(i,inst): W['v'].pop(int(i),None);W['desp'].append(int(i));L.globals().onVehicleDespawn(i,-1)
    g.server=T(dict(getAddonIndex=lambda *a:0,getAddonData=lambda i:T(dict(location_count=len(LOC))),getLocationData=lambda a,l:T(dict(component_count=len(LOC[l]) )),
        getLocationComponentData=lambda a,l,c:T(dict(type='vehicle',tags=T(LOC[l][c][0]),transform=mat(LOC[l][c][1]))),getZones=lambda *a:zs,getLocationIndex=lambda a,n:(LN.index(n),True) if n in LN else (-1,False),spawnAddonVehicle=lambda m,a,c:(0,False),getMapID=lambda:random.randint(1,9**9),spawnAddonComponent=spawn,isLocationClear=clear,
        isInTransformArea=area,getVehiclePos=lambda i:(mat(W['v'][int(i)]),True) if int(i) in W['v'] else (mat([0]*16),False),setCurrency=setc,getCurrency=lambda:W['money'],getResearchPoints=lambda:W['rp'],despawnVehicle=desp,
        notify=lambda p,t,m,k:W['notes'].append((t,m)),announce=lambda n,m,p:W['say'].append(m),setVehicleTooltip=lambda i,t:W.__setitem__('tip',t),removeMapID=lambda p,i:None,addMapLabel=lambda p,i,k,t,x,z:W['labels'].__setitem__(t.split('\n')[0],(t,x,z))))
    L.execute(open('izu_cargo/script.lua').read());
    if hist: L.execute('g_savedata='+hist)
    g.onCreate(world);return L,W
ser='''function(t) local function f(v) if type(v)=="table" then local o="{" for k,x in pairs(v) do o=o.."["..(type(k)=="string" and string.format("%q",k) or k).."]="..f(x).."," end return o.."}" elseif type(v)=="string" then return string.format("%q",v) else return tostring(v) end end return f(t) end'''
if __name__=='__main__':
    L,W=run(1);g=L.globals();tick=lambda n:[g.onTick(1) for _ in range(n)]
    print('駅',list(g.order.values()),'種類',len(g.types));tick(60*60);P=dict(g.g_savedata.packages.items());print('1 分後の数',len(P));
    import collections;print(collections.Counter(p['from'] for p in P.values()));D=collections.Counter((p['from'],p.to) for p in P.values());print(D.most_common(9));print('報酬',sorted(int(p.pay) for p in P.values())[::8],'距離 km',sorted(round(p.d/1000,1) for p in P.values())[::8]);assert all(p.d>=1000 for p in P.values())
    # 隅田川のコンテナを、それぞれの行き先まで運ぶ
    def carry(p,sec):
        i=int(p.id);v=W['v'][i];q=g.terms[p.to].zone.t;x0,z0=v[12],v[14];n=60*sec
        return i,x0,z0,q[13],q[15],q[14]-9
    keys=[k for k,p in P.items() if p['from']=='sumi'];m0=W['money'];J=[(P[k],carry(P[k],400)) for k in keys]
    # 途中で相手の駅を走り抜けても到着にならない
    p,(i,x0,z0,x1,z1,y1)=J[0]
    for s in range(200): W['v'][i][12]=x1-100+s*1.;W['v'][i][14]=z1;W['v'][i][13]=y1;tick(3)
    print('走り抜け：届いた数',g.g_savedata.stats.count);assert g.g_savedata.stats.count==0
    for p,(i,x0,z0,x1,z1,y1) in J:
        W['v'][i][12]=x1;W['v'][i][14]=z1;W['v'][i][13]=y1
    g.onVehicleLoad(J[0][1][0]);tick(300);print('通知',W['notes'][:3],W['notes'][-1]);print('お金',W['money'],'研究点',W['rp'],'届いた数',g.g_savedata.stats.count,'/',len(J));assert g.g_savedata.stats.count==len(J)
    tick(60*60);print('補充の後',len(dict(g.g_savedata.packages.items())))
    g.onCustomCommand('',0,True,True,'?cargo',None);print(*W['say'],sep='\n');W['say'].clear();g.onCustomCommand('',0,True,True,'?cargo','jp');g.onCustomCommand('',0,True,True,'?cargo','stats');print(W['say']);print(list(W['labels'].values())[-1])
    # 保存して読み直し
    h=L.eval(ser)(g.g_savedata);L2,W2=run(2,h,False);W2['v']=W['v'];W2['nid']=W['nid'];g2=L2.globals();n=len(dict(g2.g_savedata.packages.items()));[g2.onTick(1) for _ in range(3000)];print('読み直し',n,'→',len(dict(g2.g_savedata.packages.items())),'車両',len(W2['v']),'地図',len(W2['labels']))
    assert len(dict(g2.g_savedata.packages.items()))==len(W2['v'])
    # 2 時間放置（誰も近くにいない）
    [g2.onTick(400) for _ in range(6000)];print('放置の後',len(dict(g2.g_savedata.packages.items())),len(W2['v']),'入れ替え',len(W2['desp']))
    g2.onCustomCommand('',0,True,True,'?cargo','reset');print(W2['say'],len(W2['v']))
