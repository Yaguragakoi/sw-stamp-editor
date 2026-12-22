# 全部の駅に駅名・小物、全線に架線。グループごとに開いて保存する
import json,sys,re,glob,subprocess
sys.path.insert(0,'/home/claude/yk')
from map1 import ll
from dem import center
O=(240,120,20);Y=(20,92,170);I=(200,60,60);Z=(0,150,190)
W={'大阪':(3617,6014),'京都':(5137,7125),'米原':(8113,8080),'岐阜':(10271,7888),'名古屋':(10419,6475),'豊橋':(11862,3621),'浜松':(13275,2799),'静岡':(16607,3275),'沼津':(18828,3272),'熱海':(19770,2971),'小田原':(20455,3657),'横浜':(22753,4069),'東京':(23758,4988),'大船':(22222,3660),'鎌倉':(22188,3400),'逗子':(22340,3237),'横須賀':(22580,3030),'久里浜':(22675,2735),'網代':(19632,2695),'伊東':(19600,2220),'伊豆高原':(19512,1755),'伊豆熱川':(19208,1455),'伊豆稲取':(18995,1280),'河津':(18820,1250),'伊豆急下田':(18455,905)}
K=dict(大阪='おおさか',京都='きょうと',米原='まいばら',岐阜='ぎふ',名古屋='なごや',豊橋='とよはし',浜松='はままつ',静岡='しずおか',沼津='ぬまづ',熱海='あたみ',小田原='おだわら',横浜='よこはま',東京='とうきょう',大船='おおふな',鎌倉='かまくら',逗子='ずし',横須賀='よこすか',久里浜='くりはま',網代='あじろ',伊東='いとう',伊豆高原='いずこうげん',伊豆熱川='いずあたがわ',伊豆稲取='いずいなとり',河津='かわづ',伊豆急下田='いずきゅうしもだ')
LN=[(O,['大阪','京都','米原','岐阜','名古屋','豊橋','浜松','静岡','沼津','熱海','小田原','横浜','東京']),(Y,['横浜','大船','鎌倉','逗子','横須賀','久里浜']),(O,['熱海','網代','伊東']),(Z,['伊東','伊豆高原','伊豆熱川','伊豆稲取','河津','伊豆急下田'])]
SHOW={'伊豆熱川':'伊豆熱川','伊豆急下田':'伊豆急下田'}
ST=[]
for n,(x,z) in W.items():
    nb=[];col=None
    for c,l in LN:
        if n in l:
            i=l.index(n)
            if col is None or (l[0]!=n and c in(Y,)): col=c
            nb+=[l[j] for j in (i-1,i+1) if 0<=j<len(l)]
    if n=='横浜': nb=['小田原','東京'];col=O
    if n=='熱海': nb=['沼津','小田原'];col=O
    if n=='伊東': col=Z
    ST.append(dict(name=n,kana=K[n],x=x,z=z,color=col,nb=[dict(n=q,x=W[q][0],z=W[q][1]) for q in nb]))
JS='''
const ST=%s,T0=E.state.tile.name.match(/_(\\d+)_(\\d+)$/),OX=(+T0[1]-2)*1000+500,OZ=(+T0[2]-3)*1000+500;let log=[];
for(const s of ST){const near=E.state.platforms.map((p,i)=>[p,i]).filter(([p])=>{const m=p.L[Math.floor(p.L.length/2)];return Math.hypot(m[0]+OX-s.x,m[2]+OZ-s.z)<130});if(!near.length)continue;
 for(const [p,pi] of near){const a=p.L[0],b=p.L.at(-1),dx=b[0]-a[0],dz=b[2]-a[2];const st={name:s.name,kana:s.kana,color:s.color};
  for(const q of s.nb){const d=(q.x-s.x)*dx+(q.z-s.z)*dz;st[d<0?'prev':'next']=q.n}
  p.st=st;
  let len=0;for(let i=1;i<p.L.length;i++)len+=Math.hypot(p.L[i][0]-p.L[i-1][0],p.L[i][2]-p.L[i-1][2]);
  const seam=!!p.pair;const second=seam&&!p.parts.some(q=>q.kind==='roof');
  p.parts=p.parts.filter(q=>!['vending','trash','led','clock'].includes(q.kind));
  if(!second){const bl=[];for(const q of p.parts){if(q.kind==='stairs')bl.push([q.s-14,q.s+14]);else if(q.kind==='concourse')bl.push([q.s-2,q.s+q.len+2]);else if(q.kind==='bridge')bl.push([q.s-12,q.s+5]);else if(q.kind==='house')bl.push([q.s-5,q.s+5]);else if(q.kind==='bench'||q.kind==='sign')bl.push([q.s-1.4,q.s+1.4]);else if(q.kind==='lamp')bl.push([q.s-.3,q.s+.3])}
   const post=[];for(let k=.5;k<len;k+=6)post.push(k);
   const put=(kind,s0,h,po)=>{for(let k=0;k<60;k++)for(const g of [1,-1]){const s=s0+g*k*.5;if(s-h<4||s+h>len-4)continue;if(bl.some(([u,v])=>s+h>u&&s-h<v))continue;if(po&&post.some(u=>s+h>u-.25&&s-h<u+.25))continue;p.parts.push({kind,s:+s.toFixed(1),seam});bl.push([s-h,s+h]);return}log.push(s.name+':'+kind+' 置けず')};
   put('vending',len*.3,1.15,true);put('trash',len*.3+4,.85,true);put('led',len*.4,.3,true);put('led',len*.72,.3,true);put('clock',len*.55,.3,true);if(len>90)put('vending',len*.8,1.15,true)}
 }
 for(const [p] of near)E.writePlatform(p);log.push(s.name+' '+near.length);
}
return log.join(' / ')'''%json.dumps(ST,ensure_ascii=False)
def ops(base,nb,extra=[]):
    return [dict(op='openTile',name=f'arid_island_{base}')]+([dict(op='addNeighbor',tiles=nb)] if nb else [])+[dict(op='js',code='await new Promise(r=>setTimeout(r,2500));return E.state.platforms.length',note='待ち')]+[dict(op='js',code=JS,note='駅名',max=500),dict(op='setPoles',newTracks=True,solid=False)]+extra+[dict(op='save',to='mod',max=200)]
G=[('24_6',[[0,-1]]),('21_5',[[0,-1],[-1,-1],[-1,-2]])]
R=sorted(re.search(r'island_(\d+_\d+)\.xml',f)[1] for f in glob.glob('/home/claude/mod/data/tiles/*.xml') if '<track ' in open(f).read())
G+=[(t,None) for t in R if t not in('24_6','21_5')]
if __name__=='__main__':
    sel=sys.argv[1:]
    o=[]
    for b,n in G:
        if not sel or b in sel: o+=ops(b,n)
    for q in o:
        if q['op']=='openTile': q['discard']=True
    json.dump(o,open('/tmp/fin.json','w'));print(len(o),len(G))
