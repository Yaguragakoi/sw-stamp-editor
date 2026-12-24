# 作業台のそばに出現地点（marker_type 5＝マップから飛べる所）と、地図の名前（marker_type 13）を付ける。最後に 1 回。 python3 markers.py <out5>
import sys,os,re,glob,json,pickle,collections;O=sys.argv[1].rstrip('/');sys.path[:0]=['/home/claude/yk','/home/claude/shin','/home/claude/models'];sys.argv=['x']
import numpy as np
from ray import meshes;from dem import center
EN={'大宮':'Omiya','小山':'Oyama','宇都宮':'Utsunomiya','鹿沼':'Kanuma','日光':'Nikko','熊谷':'Kumagaya','高崎':'Takasaki','安中':'Annaka','軽井沢':'Karuizawa','小諸':'Komoro','屋代':'Yashiro','大宮新幹線':'Omiya','小山新幹線':'Oyama','宇都宮新幹線':'Utsunomiya','高崎新幹線':'Takasaki','軽井沢新幹線':'Karuizawa','上田新幹線':'Ueda','長野新幹線':'Nagano','大船':'Ofuna','鎌倉':'Kamakura','逗子':'Zushi','横須賀':'Yokosuka','久里浜':'Kurihama','熱海':'Atami','網代':'Ajiro','伊東':'Ito','伊豆高原':'Izu-Kogen','伊豆熱川':'Izu-Atagawa','伊豆稲取':'Izu-Inatori','河津':'Kawazu','伊豆急下田':'Shimoda','米原':'Maibara','岐阜':'Gifu','名古屋':'Nagoya','豊橋':'Toyohashi','浜松':'Hamamatsu','静岡':'Shizuoka','沼津':'Numazu','小田原':'Odawara','横浜':'Yokohama','東京':'Tokyo','大阪':'Osaka','京都':'Kyoto','塩尻':'Shiojiri','新宿':'Shinjuku','八王子':'Hachioji','大月':'Otsuki','甲府':'Kofu','韮崎':'Nirasaki','上諏訪':'Kami-Suwa','松本':'Matsumoto','長野':'Nagano','木曽福島':'Kiso-Fukushima','中津川':'Nakatsugawa','多治見':'Tajimi','東京新幹線':'Tokyo Shinkansen','新横浜':'Shin-Yokohama','小田原新幹線':'Odawara','静岡新幹線':'Shizuoka South','名古屋新幹線':'Nagoya West','京都新幹線':'Kyoto South','新大阪':'Shin-Osaka'}
IE={'横浜町田':'Yokohama-Machida','名古屋':'Nagoya IC','一宮':'Ichinomiya','京都南':'Kyoto-Minami','豊中':'Toyonaka','八王子':'Hachioji IC'}
MA={'浜名湖マリーナ':'Hamanako Marina','びわ湖マリーナ':'Lake Biwa Marina','逗子マリーナ':'Zushi Marina','下田マリーナ':'Shimoda Marina','伊勢湾マリーナ':'Ise Bay Marina','相模湾マリーナ':'Sagami Bay Marina','淡路マリーナ':'Awaji Marina','三河マリーナ':'Mikawa Bay Marina'}
SX=[(np.array([e['p'][0],e['p'][2]]),EN.get(e['name'],e['name'])) for e in json.load(open('/home/claude/coast2/exits.json'))+json.load(open('/home/claude/shin/exits_shin.json'))]
T='/home/claude/town/';PK={q['en']:q for q in pickle.load(open('/home/claude/road/park.pkl','rb'))};NAME=[]   # (点, 名前, 効く距離)
for q in pickle.load(open('/home/claude/road/park.pkl','rb')): NAME.append((np.asarray(q['b']),q['en'],25))
for n,c,ez,y in pickle.load(open(T+'mich2.pkl','rb')): NAME.append((np.asarray(c),'Roadside Station '+IE.get(n,n),45))
for c,ez,y in pickle.load(open(T+'rc.pkl','rb')): NAME.append((np.asarray(c),'Rent-a-Car '+min(SX,key=lambda s:np.hypot(*(s[0]-c)))[1],45))
for n,c,ez in pickle.load(open(T+'marina.pkl','rb')): NAME.append((np.asarray(c),MA.get(n,n),70))
for x,z,n,r in((2016,5203,'Kansai Airport',560),(9170,5000,'Chubu Centrair Airport',290),(23760,3700,'Haneda Airport',330),(15058,2155,'Shizuoka Airport',90),(15034,1905,'Launch Site',90),(20552,369,'Oshima Airport',60),(20465,276,'Oshima Port',60),(24053,5245,'Tokyo Rail Yard',90),(23330,4695,'Shinkansen Depot',90),(19481,1723,'Izu-Kogen Rail Yard',60),(13417,7308,'Nakatsugawa Rail Yard',90),(22650,2725,'Kurihama Rail Yard',70),(18515,12216,'Nagano Rail Yard',120),(18605,6605,'Kofu Rail Yard',160),(25857,9300,'Utsunomiya Rail Yard',120),(22054,8861,'Takasaki Rail Yard',120)): NAME.append((np.array([x,z],float),n,r))
F={re.search(r'(\d+_\d+)\.xml',f)[1]:f for b in('/home/claude/mod',O) for f in glob.glob(b+'/data/tiles/arid_island_*.xml')}
B=[];S5=[];L13=[];TX={}
LM_=(json.load(open('/home/claude/land2/marks.json'))+json.load(open('/home/claude/land2/marks_gyo.json'))+json.load(open('/home/claude/land2/marks_fr.json'))+json.load(open('/home/claude/land2/marks_by.json'))+json.load(open('/home/claude/land2/marks_aq.json'))+json.load(open('/home/claude/land2/marks_fp.json')))
for q in LM_: NAME.append((np.array([q[4],q[5]]),q[0],45));S5.append(np.array([q[1],q[3]]));L13.append((np.array([q[4],q[5]]),q[0]))
num=lambda b,k:float((re.search(r'\b'+k+r'="([^"]*)"',b) or [0,0])[1])
for k,f in F.items():
    s=re.sub(r'[\t ]*<markers id="swm_[^"]*"[\s\S]*?</markers>[\t ]*\r?\n?','',open(f,errors='replace').read());TX[k]=s;c=np.array(center(*map(int,k.split('_'))))
    for b in re.findall(r'<interactable [^>]*interact_type="2"[^>]*>([\s\S]*?)</interactable>',s): B.append((k,np.array([num(b,'30')+c[0],num(b,'31'),num(b,'32')+c[1]])))
    for a,b in re.findall(r'<markers ([^>]*)>([\s\S]*?)</markers>',s):
        p=np.array([num(b,'30')+c[0],num(b,'32')+c[1]])
        if 'marker_type="5"' in a: S5.append(p)
        if 'marker_type="13"' in a: L13.append((p,re.search(r'string_data="([^"]*)"',a)[1]))
_G={}
def tri(k):
    if k not in _G:
        x,z=map(int,k.split('_'));o=np.array([center(x,z)[0],0,center(x,z)[1]]);R=[np.asarray(t,float)+o for p,t,c in meshes(O,TX[k],r'[^"]*') if '_tracks_' not in p and 'poles' not in p and 'forest' not in p];_G.clear();_G[k]=np.concatenate(R)
    return _G[k]
def floor(k,p):
    """p の近くの三角形から、足もとの高さと、体が当たらないか"""
    A=tri(k);m=(A[:,:,0].min(1)<p[0]+3)&(A[:,:,0].max(1)>p[0]-3)&(A[:,:,2].min(1)<p[2]+3)&(A[:,:,2].max(1)>p[2]-3);A=A[m];best=None
    def hs(x,z):
        a,b,e=A[:,0],A[:,1],A[:,2];d=(b[:,2]-e[:,2])*(a[:,0]-e[:,0])+(e[:,0]-b[:,0])*(a[:,2]-e[:,2]);ok=np.abs(d)>1e-6
        with np.errstate(all='ignore'): l1=((b[:,2]-e[:,2])*(x-e[:,0])+(e[:,0]-b[:,0])*(z-e[:,2]))/d;l2=((e[:,2]-a[:,2])*(x-e[:,0])+(a[:,0]-e[:,0])*(z-e[:,2]))/d
        i=ok&(l1>=-1e-4)&(l2>=-1e-4)&(l1+l2<=1.0001);return l1[i]*a[i,1]+l2[i]*b[i,1]+(1-l1[i]-l2[i])*e[i,1]
    for r in(2.2,3.2,4.5):
        for t in np.arange(8)*.7854:
            x,z=p[0]+r*np.cos(t),p[2]+r*np.sin(t);H=[hs(x+u*.45,z+v*.45) for u,v in((0,0),(1,0),(-1,0),(0,1),(0,-1))];fl=[h[(h<p[1]+.5)&(h>p[1]-2.2)] for h in H]
            if any(len(f_)==0 for f_ in fl): continue
            y=[f_.max() for f_ in fl];bad=any(((h>y0+.25)&(h<y0+2.1)).any() for h,y0 in zip(H,y))
            if bad or np.ptp(y)>.2: continue
            c=abs(y[0]-(p[1]-1.))*3+r*.2
            if best is None or c<best[0]: best=(c,np.array([x,y[0],z]))
    return best and best[1]
INS=collections.defaultdict(list);n5=n13=0;miss=[];REP=[]
for k,p in sorted(B,key=lambda b:b[0]):
    q=p[[0,2]];nm=next((n for c,n,r in sorted(NAME,key=lambda t:np.hypot(*(t[0]-q))) if np.hypot(*(c-q))<r),None);near=[t for t in L13 if np.hypot(*(t[0]-q))<330];nm=nm or (near[0][1] if near else None)
    if nm is None: nm='Workbench '+min(SX,key=lambda s:np.hypot(*(s[0]-q)))[1]
    if not any(np.hypot(*(s-q))<70 for s in S5):
        pk=PK.get(nm);f=np.array([pk['s'][0],pk['sy'],pk['s'][1]]) if pk is not None and np.hypot(*(np.asarray(pk['b'])-q))<6 else floor(k,p)
        if f is None: f=p+[0,.95,0];miss.append((k,nm,'作業台の真上に置いた'))   # 建物がゲーム標準の部品で床が分からない所
        kk=k;c=np.array(center(*map(int,k.split('_'))));S5.append(f[[0,2]]);INS[k].append(f'\t\t<markers id="swm_s{n5}" marker_type="5" icon="1">\n\t\t\t<transform 30="{f[0]-c[0]:.3f}" 31="{f[1]+.25:.3f}" 32="{f[2]-c[1]:.3f}"/>\n\t\t</markers>');n5+=1;REP.append((nm,*f.round(1)))
    if not any(np.hypot(*(t[0]-q))<(330 if t[1].startswith('Port') else 120) and (t[1]==nm or t[1].startswith('Port')) for t in L13):
        c=np.array(center(*map(int,k.split('_'))));L13.append((q,nm));INS[k].append(f'\t\t<markers id="swm_n{n13}" marker_type="13" string_data="{nm}" icon="1">\n\t\t\t<transform 30="{q[0]-c[0]:.3f}" 31="{p[1]+14:.3f}" 32="{q[1]-c[1]:.3f}"/>\n\t\t</markers>');n13+=1
for i,(n,x,y,z,cx,cz) in enumerate((json.load(open('/home/claude/land2/marks.json'))+json.load(open('/home/claude/land2/marks_gyo.json'))+json.load(open('/home/claude/land2/marks_fr.json'))+json.load(open('/home/claude/land2/marks_by.json'))+json.load(open('/home/claude/land2/marks_aq.json'))+json.load(open('/home/claude/land2/marks_fp.json')))):   # 名所（land2/lm.py）
    k=f'{2+int(x//1000)}_{3+int(z//1000)}';c=np.array(center(*map(int,k.split('_'))))
    if k not in TX: print('名所のタイルが無い',n,k);continue
    INS[k].append(f'\t\t<markers id="swm_ls{i}" marker_type="5" icon="1">\n\t\t\t<transform 30="{x-c[0]:.3f}" 31="{y+.25:.3f}" 32="{z-c[1]:.3f}"/>\n\t\t</markers>');INS[k].append(f'\t\t<markers id="swm_ln{i}" marker_type="13" string_data="{n}" icon="1">\n\t\t\t<transform 30="{x-c[0]:.3f}" 31="{y+14:.3f}" 32="{z-c[1]:.3f}"/>\n\t\t</markers>')
for k in TX:
    L=INS.get(k);f=f'{O}/data/tiles/arid_island_{k}.xml'
    if not L: continue
    s=TX[k];t='\n'.join(L)
    if re.search(r'<tile_markers\s*/>',s): s=re.sub(r'<tile_markers\s*/>',lambda m:f'<tile_markers>\n{t}\n\t</tile_markers>',s,count=1)
    else: assert '</tile_markers>' in s,k;i=s.rindex('</tile_markers>');j=s.rindex('\n',0,i)+1;s=s[:j]+t+'\n'+s[j:]
    open(f,'w').write(s)
print('作業台',len(B),'出現地点を足した',n5,'名前',n13,'だめ',miss);json.dump(REP,open('/home/claude/town/markers.json','w'),ensure_ascii=False)
