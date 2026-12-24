# 新しい線（swt1_x… の節）の下にバラストを敷く。いまの路盤が低い（頭から −.6 より下）ところだけ。 bed.py <out> <tag>
import sys;sys.path[:0]=['/home/claude/trk','/home/claude/insp'];from trk import *;from obj import Obj;import lib as L;from chk import tris
def bed(O,seg,tag,B=None,top=-.47,col=(136,132,126),w0=1.75,w1=2.35):
    B=B or Obj(tag,'sw_rails')
    for A,C in seg:
        d=(C-A)[[0,2]];l=np.hypot(*d);d/=l;n=np.array([-d[1],d[0]]);m=max(1,int(np.ceil(l/4)));Q=A+(C-A)*np.linspace(0,1,m+1)[:,None]
        for a,b in zip(Q[:-1],Q[1:]):
            c=(a+b)/2;k=(2+int(c[0]//1000),3+int(c[2]//1000));g=ground(O,k);h=g.tops(np.array([c[[0,2]]+n*v for v in(-1.7,-.9,0,.9,1.7)]),c[1]+.3)-c[1];h=h[np.isfinite(h)]
            if len(h) and h.min()>-.6: continue
            lo=max(-1.15,(h.min() if len(h) else -.8)-.06);P=lambda q,v,y:np.array([q[0]+n[0]*v,q[1]+y,q[2]+n[1]*v])
            B.quad(P(a,-w0,top),P(b,-w0,top),P(b,w0,top),P(a,w0,top),col,(0,1,0))
            for s in(-1,1): B.quad(P(a,s*w0,top),P(b,s*w0,top),P(b,s*w1,lo),P(a,s*w1,lo),tuple(int(x*.93) for x in col),(n[0]*s,.6,n[1]*s))
    return B
_g={}
def ground(O,k):
    if k not in _g: T,N=tris(O,k);import re;m=np.array([not re.search(r'tracks|poles|wire|sign|_lt|_tr',x) for x in N]);T=T[m];nn=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);T=T[np.abs(nn[:,1])>.5*np.linalg.norm(nn,axis=1)];c=center(*k);_g[k]=L.Grid(T,(c[0]-520,c[1]-520,c[0]+520,c[1]+520))
    return _g[k]
if __name__=='__main__':
    O,tag=sys.argv[1:3];T=Trk(O);seg=[(T.p[a],T.p[b]) for a,b in T.segs() if any(m[1].startswith('swt1_x'+tag) for m in(a,b))];print('区間',len(seg));bed(O,seg,'sxb'+tag).save(O)
