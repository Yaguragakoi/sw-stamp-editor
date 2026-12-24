import re,glob,numpy as np,sys
sys.path[:0]=['/home/claude/yk']
from dem import center
def load(O):
    N={}
    for f in glob.glob(O.rstrip('/')+'/data/tiles/arid_island_*_*.xml'):
        m=re.search(r'island_(\d+)_(\d+)\.xml',f)
        if not m: continue
        k=tuple(map(int,m.groups()));c=center(*k)
        for m in re.finditer(r'<track id="([^"]*)"([^>]*)>(.*?)</track>',open(f).read(),re.S):
            t=dict(re.findall(r'(\d\d)="([^"]*)"',re.search(r'<transform([^>]*)',m[3])[1]));N[k,m[1]]=[np.array([float(t.get('30',0))+c[0],float(t.get('31',0)),float(t.get('32',0))+c[1]]),[(k,q) for q in re.findall(r'<link id="([^"]*)"',m[3])]]
    return N
