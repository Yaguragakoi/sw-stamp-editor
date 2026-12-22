# 世界座標で視点を指定して撮る：shots.py [(name,(ex,ey,ez),(ax,ay,az)),...]
import sys,json;sys.path.insert(0,'/home/claude/shin')
from sgen import tile
from dem import center
import shore
HAVE=set(shore.tiles)
def make(L,out='/tmp/sv.json',nb=True,pre=[]):
    o=[];cur=None
    for n,e,a in L:
        c=tile((a[0],a[2]));c=c if c in HAVE else tile((e[0],e[2]));C=center(*c)
        if c!=cur:
            o.append(dict(op='openTile',name=f'arid_island_{c[0]}_{c[1]}',discard=True));N=set()
            for p in(e,a):
                k=tile((p[0],p[2]));N.add((k[0]-c[0],k[1]-c[1]))
            if nb:
                for dx in(-150,150):
                    for dz in(-150,150): k=tile((a[0]+dx,a[2]+dz));N.add((k[0]-c[0],k[1]-c[1]))
            N.discard((0,0));N={q for q in N if (q[0]+c[0],q[1]+c[1]) in HAVE}
            if N: o.append(dict(op='addNeighbor',tiles=[list(x) for x in N],opt=1))
            o+=pre+[dict(op='js',code="E.setMode('stamp');return 1")];cur=c
        o.append(dict(op='screenshot',name=n,view='p',x=.1,z=.1,eye=[e[0]-C[0],e[1],e[2]-C[1]],at=[a[0]-C[0],a[1],a[2]-C[1]],max=60))
    json.dump(o,open(out,'w'),default=float)
