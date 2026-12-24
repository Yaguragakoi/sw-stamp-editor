#!/usr/bin/env python3
# 分岐 1 か所だけの独立パッチ。必ず「写しの MOD」に使う。標準ライブラリだけで動く。
#   python swpatch.py check <パッチ.json> <写しの data/tiles>
#   python swpatch.py apply <パッチ.json> <写しの data/tiles>
#   python swpatch.py undo  <パッチ.json> <写しの data/tiles>
import sys,re,os,json,hashlib
def die(s): print('NG:',s);sys.exit(1)
if len(sys.argv)!=4 or sys.argv[1] not in('check','apply','undo'): die('使い方: check|apply|undo パッチ.json tilesフォルダ')
cmd,pj,D=sys.argv[1:];J=json.load(open(pj,encoding='utf-8'));f=os.path.join(D,J['tile']);bak=f+'.'+J['name']+'.swbak'
q=os.path.realpath(D).replace('\\','/').lower()
if '/mods/izu/' in q+'/' and '--' not in q: die('本番の mods/izu には当てません。写しを指定してください')
if not os.path.exists(f): die('タイルがない '+f)
sha=lambda b:hashlib.sha256(b).hexdigest();raw=open(f,'rb').read()
if cmd=='undo':
    if not os.path.exists(bak): die('控えがない '+bak)
    m=json.load(open(bak+'.json'))
    if sha(raw)!=m['after']: die('当てた後に別の変更が入っている。手で確かめてください')
    b=open(bak,'rb').read()
    if sha(b)!=m['before']: die('控えが壊れている')
    open(f,'wb').write(b);os.remove(bak);os.remove(bak+'.json');print('OK 戻した',sha(b));sys.exit()
if os.path.exists(bak): die('もう当ててある')
x=raw.decode('utf-8');rx=lambda i:re.compile(r'[ \t]*<track id="'+re.escape(i)+r'"[^>]*>.*?</track>[ \t]*\r?\n',re.S)
def read(i):
    m=rx(i).search(x)
    if not m: return None
    t=re.search(r'<transform([^>]*)',m[0])[1];g=lambda a:float((re.search(a+r'="([^"]*)"',t) or [0,'0'])[1]);return [g('30'),g('31'),g('32')],re.findall(r'<link id="([^"]*)"',m[0])
for i,b in J['before'].items():
    r=read(i)
    if r is None: die('節がない '+i)
    if max(abs(a-c) for a,c in zip(r[0],b['pos']))>.003: die(f'{i} の位置が違う {r[0]} / 予定 {b["pos"]}')
    if sorted(r[1])!=sorted(b['links']): die(f'{i} のつながりが違う {r[1]} / 予定 {b["links"]}')
if cmd=='check': print('OK 当てられる',J['point'],sha(raw));sys.exit()
gone=[i for i,a in J['after'].items() if a is None]
for i,a in J['after'].items():
    m=rx(i).search(x);s=m[0]
    if a is None: x=x.replace(s,'',1);continue
    old=read(i);new=[]
    for l in old[1]:      # いまの記述順のまま、消える節だけ先の節に置き換える
        if l in a['links']: new.append(l)
        else:
            c=[z for z in a['links'] if z not in old[1] and z not in new];new.append(c[0])
    it=iter(new);s2=re.sub(r'(<link id=")[^"]*(")',lambda z:z[1]+next(it)+z[2],s)
    if max(abs(u-v) for u,v in zip(a['pos'],J['before'][i]['pos']))>1e-9:
        for k,v in zip(('30','31','32'),a['pos']): s2=re.sub(r'(<transform[^>]*\b'+k+r'=")[^"]*(")',lambda z:z[1]+('%.5f'%v).rstrip('0')+z[2],s2,count=1)
    x=x.replace(s,s2,1)
L={m[1]:re.findall(r'<link id="([^"]*)"',m[2]) for m in re.finditer(r'<track id="([^"]*)"[^>]*>(.*?)</track>',x,re.S)}
bad=[(a,b) for a in L for b in L[a] if b not in L or a not in L[b]]
if bad: die('つながりが片側だけ '+str(bad[:3]))
b=x.encode('utf-8');open(bak,'wb').write(raw);json.dump(dict(before=sha(raw),after=sha(b)),open(bak+'.json','w'));open(f,'wb').write(b);print('OK 当てた',J['name'],J['point'],'消した節',gone,sha(b))
