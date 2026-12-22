import sys,pickle,json;sys.path[:0]=['/home/claude/shin','/home/claude/road']
import numpy as np;sys.argv=sys.argv[:1]+sys.argv[1:]
from shots import make
class U(pickle.Unpickler):
    def find_class(s,m,n): return P if n=='Path' else super().find_class(m,n)
class P:
    def at(s,q,v=0.):
        q=np.asarray(q,float);n=np.stack([np.interp(q,s.d,s.n[:,k]) for k in(0,1)],-1);n=n/np.hypot(n[...,0],n[...,1])[...,None];p=np.stack([np.interp(q,s.d,s.l[:,k]) for k in(0,1)],-1);return p+n*np.asarray(v)[...,None]
    def h(s,q): return np.interp(q,s.d,s.y)
E,IC,RO,RM,LO,AK=U(open('/home/claude/road/net.pkl','rb')).load()
def cam(p,q,v,up,q2,v2=0,up2=0): a=p.at(q,v);b=p.at(q2,v2);return (float(a[0]),float(p.h(q)+up),float(a[1])),(float(b[0]),float(p.h(q2)+up2),float(b[1]))
