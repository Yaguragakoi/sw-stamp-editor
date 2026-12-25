import sys;sys.path[:0]=['/home/claude/insp','/home/claude/yk','/home/claude/models','/home/claude/fix'];sys.argv=['x']
import numpy as np,frgeo,fpgeo,json
for o,n in zip(frgeo.S+fpgeo.S,'sumi suit yoky ngyy'.split()):
    ex=np.array([o.u[1],-o.u[0]]);k=-(1. if ex@o.v>0 else -1.)
    print(n,o.name,'原点',o.o.round(1),'u',o.u.round(3),'コンテナの側',(ex*k).round(3),'床',round(o.Y-.3,2),'L',o.L,'gs',getattr(o,'gs',None))
    json.dump(dict(o=o.o.tolist(),u=o.u.tolist(),e=(ex*k).tolist(),S=o.Y-.3,L=o.L),open(f'y_{n}.json','w'))
