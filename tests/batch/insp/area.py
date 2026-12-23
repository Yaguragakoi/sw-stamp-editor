# 作業エリアの箱の中に、物（当たりのある形）が入りこんでいないか： area.py <out> <idの頭…>
import sys,re,glob,numpy as np;sys.path[:0]=['/home/claude/yk','/home/claude/models']
from ray import meshes,xform
O=sys.argv[1];P=tuple(sys.argv[2:])
for f in sorted(glob.glob(O+'/data/tiles/*.xml')):
    s=open(f).read();E=[(m[1],xform(m[2]),np.array([float(v) for v in m.groups()[2:]])) for m in re.finditer(r'<edit_area id="([^"]*)"[^>]*>\s*<transform([^>]*)/>\s*<size x="([^"]*)" y="([^"]*)" z="([^"]*)"',s) if m[1].startswith(P)]
    if not E: continue
    M=[(p,np.asarray(t,float)) for p,t,_ in meshes(O,s,r'[^"]*') if 'forest' not in p]
    for n,X,z in E:
        R=X[:3,:3];c=X[3,:3];h=z/2-[.3,.35,.3];bad=[]
        for p,t in M:
            q=(t-c)@R.T;a=q.min(1);b=q.max(1);k=((a<h)&(b>-h)).all(1)
            if not k.any(): continue
            q=q[k];S=np.concatenate([q@0+0,]) if 0 else None;g=[(u,v) for u in np.linspace(0,1,9) for v in np.linspace(0,1,9) if u+v<=1.001];pt=np.concatenate([q[:,0]*(1-u-v)+q[:,1]*u+q[:,2]*v for u,v in g]);w=(np.abs(pt)<h).all(1)
            if w.any(): bad.append((p.split('/')[-1][-22:],int(w.sum()),(pt[w].min(0)).round(1).tolist(),(pt[w].max(0)).round(1).tolist()))
        print(f[-10:-4],n,'OK' if not bad else bad)
