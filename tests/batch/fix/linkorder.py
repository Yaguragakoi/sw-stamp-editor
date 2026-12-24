# 分岐の点の「つなぐ順番」：入ってくる側（根元）を 1 番目にする。 linkorder.py <out> [タイル:番号 …｜all]
import sys,re,os,collections;sys.path[:0]=['/home/claude/insp','/home/claude/yk'];import graph,numpy as np
O=sys.argv[1].rstrip('/');N=graph.load(O);TG=sys.argv[2:];W=collections.defaultdict(list)
for k,(p,l) in N.items():
    if len(l)!=3 or any(a not in N for a in l): continue
    if TG!=['all'] and f'{k[0][0]}_{k[0][1]}:{k[1][5:]}' not in TG: continue
    u=[(N[a][0]-p)[[0,2]] for a in l];u=[x/np.hypot(*x) for x in u];st=min(range(3),key=lambda i:sum(u[i]@u[j] for j in range(3) if j!=i))
    if st: W[k[0]].append((k[1],[l[st][1]]+[l[i][1] for i in range(3) if i!=st]))
for t,L in W.items():
    f=f'{O}/data/tiles/arid_island_{t[0]}_{t[1]}.xml';x=open(f).read()
    for i,o in L:
        m=re.search(r'<track id="'+re.escape(i)+r'"[^>]*>.*?<links>\n(.*?)\t+</links>',x,re.S);b=m[1];ls=re.findall(r'\t+<link id="[^"]*"\s*/>\n',b);assert len(ls)==3 and ''.join(ls)==b
        n=''.join(next(q for q in ls if f'"{a}"' in q) for a in o);x=x[:m.start(1)]+n+x[m.end(1):];print(t,i,o)
    os.unlink(f);open(f,'w').write(x)
