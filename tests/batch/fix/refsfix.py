# 仕掛けの参照を直す：(1) 複製で名前だけ変わった部品の target* に同じ印を付ける (2) タイルをまたいだ部品を 1 つのタイルに集める。 refsfix.py <out>
import re,os,sys;sys.path.insert(0,'/home/claude/insp');import refs
O=sys.argv[1].rstrip('/')+'/data/tiles/';P=lambda n:O+n+'.xml'
def save(n,s):
    if open(P(n)).read()!=s: os.unlink(P(n));open(P(n),'w').write(s);print('書いた',n)
def move(a,b,pick):   # a の部品を b へ。pick(id)→bool
    s=open(P(a)).read();t=open(P(b)).read();ox=lambda n:[int(v)*1000 for v in n.split('_')[-2:]];d=[p-q for p,q in zip(ox(a),ox(b))];cnt=0;sec=None;out=[];mv={};buf=None
    for l in s.split('\n'):
        m=re.match(r'\t<(\w+)>$',l)
        if m: sec=m[1]
        m=re.match(r'\t\t<(\w+) id="([^"]*)"',l)
        if buf is None and m and pick(m[2]): buf=[m[1]];
        if buf is not None:
            if '<transform' in l:
                for k,q in(('30',d[0]),('32',d[1])):
                    if q: l=re.sub(rf' {k}="([^"]*)"',lambda m:f' {k}="{float(m[1])+q:.6f}"',l) if f' {k}="' in l else l.replace('/>',f' {k}="{q}"/>')
            buf.append(l)
            if l==f'\t\t</{buf[0]}>' or (len(buf)==2 and l.endswith('/>')): mv.setdefault(sec,[]).extend(buf[1:]);buf=None;cnt+=1
        else: out.append(l)
    assert buf is None
    for k,L in mv.items():
        x='\n'.join(L)
        if f'\t</{k}>' in t: t=t.replace(f'\t</{k}>',x+f'\n\t</{k}>',1)
        else: assert f'\t<{k}/>' in t,k;t=t.replace(f'\t<{k}/>',f'\t<{k}>\n{x}\n\t</{k}>',1)
    s='\n'.join(out);s=re.sub(r'\t<(\w+)>\n\t</\1>',r'\t<\1/>',s);save(a,s);save(b,t);print(a,'→',b,cnt,{k:sum(l.startswith('\t\t<') for l in L) for k,L in mv.items()})
def kix(i): return i.endswith('_kix') and not re.match(r'runway|sxa_|sale_sign|tile_marker',i)
if 'door_07_kix' in open(P('arid_island_3_8')).read(): move('arid_island_3_8','arid_island_4_8',kix)
if 'id="dock_edit_nhosaka_p2"' in open(P('arid_island_4_8')).read(): move('arid_island_4_8','arid_island_5_8',lambda i:i=='dock_edit_nhosaka_p2')
I,R=refs.scan(refs.tiles(sys.argv[1].rstrip('/')))
for n in sorted({r[0] for r in R}):
    s=open(P(n)).read();c=0
    def f(m):
        global c
        a=m[0];i=re.search(r'\sid="([^"]*)"',a)
        if not i: return a
        def g(q):
            global c
            v=q[2]
            if v in I[n]: return q[0]
            p=i[1].split('_')
            for k in range(1,min(4,len(p))):
                w=v+'_'+'_'.join(p[-k:])
                if w in I[n]: c+=1;return f'{q[1]}="{w}"'
            return q[0]
        return re.sub(r'\b(target\w*)="([^"]+)"',g,a)
    c=0;s=re.sub(r'<logic\b[^>]*>',f,s);print(n,'直した参照',c);save(n,s)
