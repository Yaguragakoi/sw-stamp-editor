import sys;sys.path.insert(0,'/home/claude/yk')
import json,math,numpy as np
from design import *
class Line:
    def __init__(s,P,T,F,g,origin,name):
        s.l,s.d,s.g,s.y,s.F=show(P,T,F,g,name);s.o=np.array(origin,float);s.name=name;s.L=s.d[-1]
        t=np.gradient(s.l,axis=0);t/=np.hypot(*t.T)[:,None];s.t=t
    def at(s,q,off=0):
        """off>0 = left of travel direction"""
        x=np.interp(q,s.d,s.l[:,0]);z=np.interp(q,s.d,s.l[:,1]);tx=np.interp(q,s.d,s.t[:,0]);tz=np.interp(q,s.d,s.t[:,1]);h=math.hypot(tx,tz)
        return x-tz/h*off-s.o[0],z+tx/h*off-s.o[1],np.interp(q,s.d,s.y)
    def kap(s,c):
        a,b=[np.array([np.interp(q,s.d,s.t[:,k]) for k in (0,1)]) for q in (c-4,c+4)];return abs(a[0]*b[1]-a[1]*b[0])/8
    def s_of(s,x,z): return float(s.d[np.argmin(np.hypot(s.l[:,0]-x,s.l[:,1]-z))])
    def path(s,a,b,off=lambda q:0,wid=None,step=16,dense=(),ty='ground'):
        q=[a];
        while q[-1]<b-1e-6:
            c=q[-1];st=6 if any(u-1<=c<v-1 for u,v in dense) else (9 if s.kap(c)>1/220 or s.kap(c+12)>1/220 or s.kap(c-6)>1/220 else step)
            n=min(b,c+st)
            for u,v in dense:
                if c<u<n: n=u
            q.append(n)
        if len(q)>2 and q[-1]-q[-2]<4: q.pop(-2)
        o=[]
        for c in q:
            x,z,y=s.at(c,off(c));p=[round(x,2),round(z,2),round(y,2),ty]
            if wid: p.append([round(v,2) for v in wid(c)])
            o.append(p)
        return o
def ramp(a,b,h0,h1):
    """なめらかな S 字：放物線 2 本"""
    def f(q):
        u=min(1,max(0,(q-a)/(b-a)));v=2*u*u if u<.5 else 1-2*(1-u)**2;return h0+(h1-h0)*v
    return f
def comb(*rs):
    """区間ごとの S 字をつなぐ：[(a,b,h1),...] 初期値 rs[0]"""
    h0=rs[0];fs=[];h=h0
    for a,b,h1 in rs[1:]: fs.append((a,b,h,h1));h=h1
    def f(q):
        v=h0
        for a,b,p,r in fs:
            if q>=a: v=ramp(a,b,p,r)(q)
        return v
    f.dense=[(a,b) for a,b,_,_ in fs];return f
def yk():
    L=Line(YK,MI,YF,.02,(22500,3500),'yk');s=L.s_of;e=L.L
    of=(102,222);km=(s(22190.5,3468),);km=(km[0],km[0]+130);zu=(664,784);yo=(1010,1100);ku=(e-90,e)
    j=(52,94)
    U=comb(0,(j[0],j[1],-5),(of[1]+4,of[1]+54,-2.5),(km[0]-54,km[0]-4,-5),(km[1]+4,km[1]+64,-2.5),(yo[0]-54,yo[0]-4,-5),(yo[1]+6,yo[1]+48,0),(ku[0]-54,ku[0]-4,-5))
    D=comb(0,(j[0],j[1],5),(of[1]+4,of[1]+54,2.5),(km[0]-54,km[0]-4,5),(km[1]+4,km[1]+64,2.5),(yo[0]-54,yo[0]-4,5))
    K=comb(0,(ku[0]-54,ku[0]-4,5))
    Z3=comb(-2.5,(zu[0]-66,zu[0]-4,-12.5))
    S1=comb(0,(ku[0]-84,ku[0]-14,-10));S2=comb(-10,(ku[0]-30,ku[0]+12,-15))
    dend=yo[1]-13
    def wid(q):
        u=U(q);l=0;r=0
        if j[0]<=q<=yo[1]+6: l=D(q)-u
        if q>=ku[0]-54: l=max(l,K(q)-u)
        if zu[0]-66<=q<=zu[1]+4: r=u-Z3(q)
        if q>=ku[0]-84: r=max(r,u-(S1(q) if q<ku[0]-14 else -10))
        if q>=ku[0]-30: r=max(r,u-S2(q))
        # 端の段差をなくす
        return [l,r]
    ops=[]
    allw=sorted(set(U.dense+D.dense+Z3.dense+S1.dense+S2.dense+[(zu[1]+4,zu[1]+16),(yo[1]+6,yo[1]+18)]))
    w2=lambda q:[max(0,v) for v in wid(q)]
    T=lambda a,b,o,snap,note,**k:ops.append(dict(op='drawTrack',points=[p[:3]+['ground'] for p in L.path(a,b,o,dense=o.dense)],snap=snap,exact=True,terrain=False,note=note,**k))
    ops.append(dict(op='drawTrack',points=L.path(0,e,U,wid=w2,dense=allw),snap='start',note='U',tunnels=[],max=900))
    T(j[0],dend,D,'start','D');T(ku[0]-54,e,K,'start','K');T(zu[0]-66,zu[1],Z3,'start','Z3');T(ku[0]-84,e,S1,'start','S1');T(ku[0]-30,e,S2,'start','S2')
    return L,ops,dict(of=of,km=km,zu=zu,yo=yo,ku=ku,U=U,D=D,K=K,Z3=Z3,dend=dend)
def izu():
    L=Line(IT,IZ,IF,.032,(19500,2500),'it');s=L.s_of;e=L.L
    m=lambda a,b,l:((a+b)/2-l/2,(a+b)/2+l/2)
    st={'aj':m(s(19632,2740),s(19632,2650),70),'ito':m(s(19600,2275),s(19600,2165),80),'ko':m(s(19570,1775),s(19455,1735),80),'at':m(s(19230,1489),s(19185,1421),70),'in':m(s(19050,1291),s(18940,1270),70),'kz':m(s(18850,1255),s(18790,1246),60),'sh':(e-70,e)}
    H={'aj':2.5,'ito':5,'ko':5,'in':2.5,'sh':5};R={2.5:38,5:52}
    seqA=[0];loops=[]
    for k in ('aj','ito','ko','in','sh'):
        h=H[k];r=42 if k=='sh' else R[h];a,b=st[k];seqA.append((a-r-4,a-4,h));lp=[0,(a-r-4,a-4,-h)];x1=b
        if k!='sh': seqA.append((b+4,b+r+4,0));lp.append((b+4,b+r+4,0));x1=b+r+4
        loops.append((k,a-r-4,x1,comb(*lp)))
    A=comb(*seqA);k0=st['ko'][0]+4;k1=st['ko'][1]+20;KS=comb(5,(k0,k0+44,10));kd=[(k0,k0+44),(k1,k1+14)]
    def wid(q):
        r=0
        for k,a,b,o in loops:
            if a<=q<=b: r=A(q)-o(q)
        return [max(0,KS(q)-A(q)) if k0-2<=q<=k1 else 0,max(0,r)]
    fix=[dict(op='platformPart',platform=0,end=0,kind='ext10') for _ in range(3)]+[dict(op='js',note='熱海 1 番ホームを東へ 30 m',code='''
      const p=E.state.platforms[0],cut=110;let s=0,L=[p.L[0]];for(let i=1;i<p.L.length;i++){const a=p.L[i-1],b=p.L[i],d=Math.hypot(b[0]-a[0],b[2]-a[2]);if(s+d>=cut){const u=(cut-s)/d;L.push(a.map((v,k)=>+(v+(b[k]-v)*u).toFixed(3)));break;}s+=d;L.push(b);}
      p.L=L;p.parts=p.parts.filter(q=>q.s==null||q.s<cut-1);for(const s of [12])for(const k of ['lamp','bench'])p.parts.push({kind:k,s:s+(k==='bench'?8:0),seam:false});E.writePlatform(p);return JSON.stringify([L[0],L.at(-1)])''')]
    ops=fix+[dict(op='drawTrack',points=L.path(0,e,A,wid=wid,dense=sorted(set(A.dense+kd))),snap='start',exact=True,note='main',allowConflict=True,autoBridge=6,max=900)]
    for k,a,b,o in loops: ops.append(dict(op='drawTrack',points=[p[:3]+['ground'] for p in L.path(a,b,o,dense=o.dense)],snap='start' if k=='sh' else 'ends',terrain=False,exact=True,allowConflict=True,note='loop '+k))
    ops.append(dict(op='drawTrack',points=[p[:3]+['ground'] for p in L.path(k0,k1,KS,dense=KS.dense)],snap='start',exact=True,terrain=False,allowConflict=True,note='留置 ko'))
    return L,ops,dict(st=st,H=H,A=A,loops=loops,ks=(k0,k1))
SHOT=lambda n,L,q,size,view='p':dict(op='screenshot',name=n,view=view,x=round(L.at(q)[0],1),z=round(L.at(q)[1],1),size=size,max=80)
class St:
    """ホーム番号を数えながら駅の部品を並べる"""
    def __init__(s,L,n0=0): s.L=L;s.n=n0;s.ops=[]
    def plat(s,a,b,off,w=3.3,note=''):
        P=[s.L.at(q,off)[:2] for q in (a,b)];s.ops.append(dict(op='placePlatform',points=[[round(x,2),round(z,2)] for x,z in P],width=w,note=note,max=200));s.n+=1;return s.n-1
    def part(s,p,kind,at=0,seam=False,**k): s.ops.append(dict(op='platformPart',platform=p,kind=kind,s=at,seam=seam,max=170,**k))
    def furnish(s,p,l,seam,avoid=(),signs=(),step=20,roof=True):
        if roof: s.part(p,'roofAll',0,seam)
        k=0;q=8
        while q<l-5:
            if not any(a-3<=q<=b+3 for a,b in avoid): s.part(p,'lamp',round(q,1),seam)
            m=q+step/2
            if m<l-5 and not any(a-3<=m<=b+3 for a,b in avoid): s.part(p,'bench',round(m,1),seam)
            q+=step
        for g in signs: s.part(p,'sign',g)
    def island(s,a,b,o1,o2,stair,note,exits=('exitFar','exitOut'),conc=True):
        """o1 側に 1 枚目、背中合わせに 2 枚目"""
        sg=1 if o2>o1 else -1;p=s.plat(a,b,o1+sg*3.35,note=note);s.part(p,'opposite');s.n+=1
        if stair:
            s.part(p,'stairs',stair,True)
            if conc: s.part(p,'concourse',stair)
            for e in exits: s.part(p,e)
        l=b-a;av=[(stair-13,stair+13)] if stair else [];s.furnish(p,l,True,av,());
        for g in (22,l-22): s.part(p,'sign',g);s.part(p+1,'sign',g)
        return p
    def side(s,a,b,o,sg,house,note,entrance=False):
        """線路 o の sg 側（+1 左）に片面ホーム"""
        p=s.plat(a,b,o+sg*3.35,note=note);l=b-a
        if house: s.part(p,'entrance' if entrance else 'house',house)
        s.furnish(p,l,False,[(house-5,house+5)] if house else [],(l*.25,l*.8));return p
