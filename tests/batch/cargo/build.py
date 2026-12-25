# アドオン izu_cargo を組み立てる：置き場所（rail_spots / port_free）→ playlist.xml、公式のコンテナ 21 種
import json,os,re,shutil,numpy as np,collections
from xml.sax.saxutils import escape
D='/home/claude/cargo/izu_cargo/';shutil.rmtree(D,ignore_errors=True);os.makedirs(D)
SRC='/mnt/user-data/uploads/Stormworks/rom/data/missions/default_cargo/'
tile=lambda p:(2+int(p[0]//1000),3+int(p[1]//1000));cen=lambda k:np.array([(k[0]-2)*1000+500.,(k[1]-3)*1000+500.])
Z=collections.OrderedDict();SP={}
def zone(name,p,y,ax,half,tag,label=''): Z.setdefault((name,tile(p)),[]).append((p,y,ax,half,tag,label))
EN={'sumi':'SUMIDAGAWA','suit':'SUITA','yoky':'YOKOHAMA FREIGHT','ngyy':'NAGOYA FREIGHT','nhyoko':'PORT YOKOHAMA','nhngy':'PORT NAGOYA','nhshmz':'PORT SHIMIZU','nhkobe':'PORT KOBE','nhosaka':'PORT OSAKA'}
rs=json.load(open('rail_spots.json'))
for n in('sumi','suit','yoky','ngyy'):
    y=json.load(open(f'y_{n}.json'));o,u,e=map(np.array,(y['o'],y['u'],y['e']));P=np.array(rs[n]);a=(P-o)@u;big=y['L']>500
    want=np.array([122.+28*j for j in range(20)]) if big else np.arange(a.min(),a.max()+1,18.8);sel=[]
    for w in want:   # 列車の 1 両ごとに 1 個（28 m おき）。港の貨物駅は 1 つおき
        i=int(np.argmin(abs(a-w)))
        if i not in sel and abs(a[i]-w)<15: sel.append(i)
    SP[n]=[tuple(P[i]) for i in sel]
    for i in sel: zone(n,P[i],y['S']+1.,u,(1.5,1.5,3.875),f'izu_cargo=spawn,term={n}')
    c=o+u*((60+y['L']+10)/2)+e*17.;zone(n,c,y['S']+10,u,(36.,20.,(y['L']-50)/2),f'izu_cargo=area,term={n}')
pf=json.load(open('port_free.json'))
for n,r in pf.items():
    d,c,ax,Q=next(b for b in r['blocks'] if abs(np.dot(b[2],r['ax']))>.9);S=r['S'][0];SP[n]=[tuple(q) for q in Q]
    for q in Q: zone(n,np.array(q),S+1.,np.array(ax),(1.5,1.5,3.875),f'izu_cargo=spawn,term={n}')
    zone(n,np.array(c),S+10,np.array(ax),(75.,20.,75.),f'izu_cargo=area,term={n}')
A='dynamic_object_type="2" character_outfit_category="11" character_type="1"';cid=0;L=[]
for li,((n,k),zs) in enumerate(Z.items(),1):
    C=[]
    for p,y,ax,h,tag,_ in zs:
        cid+=1;q=np.array(p)-cen(k);X=(ax[1],-ax[0]);ax=np.array(ax)
        C.append(f'''					<c component_type="10" id="{cid}" cargo_zone_import_cargo_type="{tag}" {A} vehicle_file_store="1">
						<spawn_transform 00="{X[0]:.6f}" 02="{X[1]:.6f}" 20="{ax[0]:.6f}" 22="{ax[1]:.6f}" 30="{q[0]:.4f}" 31="{y:.4f}" 32="{q[1]:.4f}"/>
						<spawn_bounds>
							<min x="{-h[0]}" y="{-h[1]}" z="{-h[2]}"/>
							<max x="{h[0]}" y="{h[1]}" z="{h[2]}"/>
						</spawn_bounds>
						<graph_links/>
					</c>
''')
    L.append(f'			<l id="{li}" tile="data/tiles/arid_island_{k[0]}_{k[1]}.xml" name="{EN[n]}" is_env_mod="true" env_mod_spawn_num="1">\n				<components>\n{"".join(C)}				</components>\n			</l>\n')
s=open(SRC+'playlist.xml').read();li=len(L);nv=0
for l in re.findall(r'<l id="\d+" name="[^"]*" env_mod_spawn_num="1">.*?</l>',s,flags=re.S):
    if 'cargo_type=container,' not in l: continue
    v=re.search(r'vehicle_(\d+)\.xml',l)[1];p=re.search(r'probability=([\d.]+)',l)[1];li+=1;cid+=1;nv+=1
    l=re.sub(r'<l id="\d+"',f'<l id="{li}"',l,count=1);l=re.sub(r'<c component_type="3" id="\d+" name="[^"]*"',f'<c component_type="3" id="{cid}" name="izu_package={p}"',l,count=1);assert 'cargo_package' not in l
    L.append('			'+l+'\n');shutil.copy(SRC+f'vehicle_{v}.xml',D)
open(D+'playlist.xml','w').write(f'<?xml version="1.0" encoding="UTF-8"?>\n<playlist folder_path="data/missions/izu_cargo" file_store="4" name="izu Freight (containers)">\n	<locations location_id_counter="{li}" component_id_counter="{cid}">\n		<locations>\n{"".join(L)}		</locations>\n	</locations>\n</playlist>\n')
shutil.copy('src/script.lua',D+'script.lua');json.dump(SP,open('sel.json','w'))
print('駅ごとの数',{k:len(v) for k,v in SP.items()},'コンテナの種類',nv,'場所',li,'部品',cid,'容量',sum(os.path.getsize(D+f) for f in os.listdir(D))//1024,'KB')
