import sys;sys.path[:0]=['/home/claude/shin','/home/claude/yk','/home/claude/models']
import pickle,json,math,numpy as np
from dem import center
l,d,g,y,Z,dr,yr=pickle.load(open('/home/claude/shin/sroute.pkl','rb'))
t=np.gradient(l,axis=0);t/=np.hypot(*t.T)[:,None]
kap=np.abs(np.gradient(np.unwrap(np.arctan2(t[:,1],t[:,0])),d))
END=float(d[-1])
def at(q,off=0):
    x,z=np.interp(q,d,l[:,0]),np.interp(q,d,l[:,1]);a,b=np.interp(q,d,t[:,0]),np.interp(q,d,t[:,1]);h=math.hypot(a,b);return x-b/h*off,z+a/h*off,float(np.interp(q,d,y))
def pts(a,b,off,o,st=26,dense=None,ty='ground'):
    q=[a]
    while q[-1]<b-1e-6:
        c=q[-1];s=st if np.interp(c+8,d,kap)<1/900 else 14
        if dense and any(u-1<=c<v-1 for u,v in dense): s=8
        n=min(b,c+s)
        for u,v in dense or []:
            if c<u<n:n=u
        q.append(n)
    if len(q)>2 and q[-1]-q[-2]<5:q.pop(-2)
    r=[]
    for c in q: x,z,h=at(c,off(c) if callable(off) else off);r.append([round(x-o[0],2),round(z-o[1],2),round(h-.5,2),ty])
    return r
tile=lambda p:(2+int(p[0]//1000),3+int(p[1]//1000))
def tiles(a,b,pad=60):
    s=set()
    for q in np.arange(a,b+1,20):
        for o in(-pad,0,pad): s.add(tile(at(q,o)))
    return s
def ramp(a,b,h0,h1):
    def f(q): u=min(1,max(0,(q-a)/(b-a)));v=2*u*u if u<.5 else 1-2*(1-u)**2;return h0+(h1-h0)*v
    return f
def tracks(z):
    """駅の 4 本：(名前, 始点, 終点, 横ずれの関数, 細かくする所)"""
    a,b=z['a'],z['b']
    if z['n']=='東京': R=[(b+2,b+74)];T=[('m1',a-12,z['zb'],2.5,[]),('m2',a-12,z['zb'],-2.5,[])];O=12.5;return T+[('p1',a-12,b+74,ramp(b+2,b+74,12.5,2.5),R),('p2',a-12,b+74,ramp(b+2,b+74,-12.5,-2.5),R)]
    if z['n']=='新大阪': return [('m1',z['za'],b+12,2.5,[]),('m2',z['za'],b+12,-2.5,[]),('p1',a-74,b+12,ramp(a-74,a-2,2.5,12.5),[(a-74,a-2)]),('p2',a-74,b+12,ramp(a-74,a-2,-2.5,-12.5),[(a-74,a-2)])]
    def lp(s): return lambda q:ramp(a-62,a-2,2.5*s,7.5*s)(q) if q<(a+b)/2 else ramp(b+2,b+62,7.5*s,2.5*s)(q)
    R=[(a-62,a-2),(b+2,b+62)]
    return [('m1',z['za'],z['zb'],2.5,[]),('m2',z['za'],z['zb'],-2.5,[]),('p1',a-62,b+62,lp(1),R),('p2',a-62,b+62,lp(-1),R)]
DG=y-g
def cuts(c,e,n):
    # 区切りは高架の上に置く（トンネルや切り通しの中で区切ると、坑口が残る）
    b=[c];T=np.linspace(c,e,n+1)[1:-1]
    for t0 in T:
        best=None
        for q in np.arange(max(b[-1]+250,t0-420),min(e-250,t0+420),10):
            for w in(90,60,40):
                m=(d>q-w)&(d<q+w);v=DG[m]
                if v.min()>4 and v.max()<16: s=abs(q-t0)+(90-w)*8;best=min(best,(s,q)) if best else (s,q);break
        if best is None: print('区切りなし',t0);continue
        b.append(best[1])
    return b+[e]
def jobs():
    """順番どおりの仕事：('plain',a,b) と ('st',z)"""
    J=[];c=0.
    for z in Z:
        if z['za']>c+1:
            n=math.ceil((z['za']-c)/850);e=cuts(c,z['za'],n);J+=[('plain',float(u),float(v)) for u,v in zip(e[:-1],e[1:])]
        J.append(('st',z));c=z['zb']
    return J
def ops(J):
    o=[]
    for j in J:
        a,b=(j[1],j[2]) if j[0]=='plain' else (j[1]['za'],j[1]['zb']);T=sorted(tiles(a-30,b+30));c=tile(at((a+b)/2));C=center(*c)
        o+=[dict(op='openTile',name=f'arid_island_{c[0]}_{c[1]}',discard=True)]+([dict(op='addNeighbor',tiles=[[x-c[0],y_-c[1]] for x,y_ in T if (x,y_)!=c])] if len(T)>1 else [])
        if j[0]=='plain':
            o.append(dict(op='drawTrack',points=pts(a,b,0,C),snap='none',double=5,allowConflict=True,autoBridge=3,note=f'{a:.0f}-{b:.0f}',max=420))
        else:
            z=j[1]
            for n,u,v,f,R in tracks(z): 
                p=[q[:3]+['ground'] for q in pts(u,v,f,C,dense=R)];m=n[0]=='m';ends='ends' if n[0]=='p' and z['n'] not in('東京','新大阪') else 'start' if z['n']!='東京' or False else 'none'
                if z['n']=='東京': ends='none' if m else 'ends'
                o.append(dict(op='drawTrack',points=p,snap=ends,exact=True,terrain=False,allowConflict=True,autoBridge=99,note=z['n']+n,max=300))
        for u,k in ((305,1),(385,-1),(END-395,1),(END-475,-1)):
            if j[0]=='plain' and a+4<=u and u+66<=b: o.append(dict(op='drawTrack',points=[q[:3]+['ground'] for q in pts(u,u+62,ramp(u,u+62,2.5*k,-2.5*k),C,dense=[(u,u+62)])],snap='ends',exact=True,terrain=False,allowConflict=True,note='渡り線',max=300))
        o.append(dict(op='save',to='mod',max=120))
    return o
