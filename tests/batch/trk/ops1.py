import sys;sys.path[:0]=['/home/claude/trk'];from trk import *;from chk import chk
O=sys.argv[1];DRY='--dry' in sys.argv;T=Trk(O);T.tag='a';rot=lambda v,a:np.array([v[0]*np.cos(a)-v[1]*np.sin(a),v[0]*np.sin(a)+v[1]*np.cos(a)]);dirn=lambda a,b:(lambda d:d/np.hypot(*d))((T.p[b]-T.p[a])[XZ])
def xover(a,anext,q2,deg=3.8,step=6.):   # a から（anext の向きへ）、となりの線路の節 q2 へ渡る
    d1=dirn(a,anext);t2=T.p[q2];s=np.sign(d1[0]*(t2-T.p[a])[2]-d1[1]*(t2-T.p[a])[0]);nb=T.nb(q2);d2=max((dirn(q2,m) for m in nb),key=lambda v:v@d1);P=curve(T.p[a],rot(d1,s*np.radians(deg)),t2,rot(d2,s*np.radians(deg)),step);return P,rot(d1,s*np.radians(deg)),rot(d2,s*np.radians(deg))
def go(n,P,a,b,ta,tb):
    chk(O,P,n)
    if not DRY: T.add(P,a,b,ta,tb)
# 1. 名古屋港の貨物の帰り（南向き、西の線路 → 東の線路）
J=T.near((10477,5903),4,3);W,_=T.walk(J,min(T.nb(J),key=lambda m:T.p[m][2]),260);Zs=[T.p[n][2] for n in W];a=min(W[1:],key=lambda n:abs(T.p[n][2]-5852));i=W.index(a);E=T.near((10474,5800),4);E=min([n for n in T.p if abs(T.p[n][1]-T.p[a][1])<1 and abs(T.p[n][2]-(T.p[a][2]-50))<9 and 2<abs(T.p[n][0]-np.interp(T.p[n][2],[T.p[m][2] for m in W][::-1],[T.p[m][0] for m in W][::-1]))<9],key=lambda n:abs(T.p[n][2]-(T.p[a][2]-50)));print('名古屋',a,T.p[a].round(1),E,T.p[E].round(1),'三叉から',round(float(T.p[J][2]-T.p[a][2])));go('名古屋の渡り',*(lambda r:(r[0],a,E,r[1],r[2]))(xover(a,W[i+1],E)))
# 2. 東京車庫の入口：三つ又をほどく（本線からの分岐を手前へ、2 つめまで 40 m）
k,k2=(25,8),(26,8);n=lambda k,i:(k,f'swt1_{i}');Cw,_=T.walk(n(k,104),min((m for m in T.nb(n(k,104))),key=lambda m:np.hypot(*(T.p[m]-T.p[n(k,596)])[XZ])),400);dd=np.r_[0,np.cumsum([np.hypot(*(T.p[b]-T.p[a])[XZ]) for a,b in zip(Cw,Cw[1:])])];print('C',[(m[1][5:],round(float(d))) for m,d in zip(Cw,dd)][:12])
i_=next(i for i,d in enumerate(dd) if d>=35);S=T.split(Cw[i_-1],Cw[i_],(35-dd[i_-1])/(dd[i_]-dd[i_-1]));Cw.insert(i_,S);dd=np.insert(dd,i_,35.);iS=i_;pt=lambda d:np.array([np.interp(d,dd2,[T.p[m][a] for m in Cw2]) for a in range(3)]);I,_=T.walk(n(k,596),n(k,598),200);Cw2=Cw[:Cw.index(n(k,596))+1]+I[1:];dd2=np.r_[0,np.cumsum([np.hypot(*(T.p[b]-T.p[a])[XZ]) for a,b in zip(Cw2,Cw2[1:])])]
d1=dd[iS]+35.5;t1=(pt(d1+3)-pt(d1-3))[XZ];t1/=np.hypot(*t1);q1=pt(d1)+np.array([t1[1],0,-t1[0]])*2.0;tS=dirn(S,Cw[iS+1]);a1=rot(tS,-np.radians(3.8));t1=rot(t1,-np.radians(1.));P1=curve(T.p[S],a1,q1,t1,6.);e3,e4=n(k2,115),n(k2,222);P3=curve(q1,t1,T.p[e3],dirn(e3,n(k2,114)),6.);a4=rot(t1,-np.radians(4.));q8=q1+np.array([a4[0],0,a4[1]])*8;P4=np.r_[[q1],curve(q8,a4,T.p[e4],dirn(e4,n(k2,221)),6.)]
print('S',S,T.p[S].round(1),'104 から',round(float(dd[iS])),'q1',q1.round(1));rm=[n(k,i) for i in(597,601,600,602,603,604,605,606)]+[n(k2,i) for i in range(116,120)]+[n(k2,i) for i in range(223,226)]
if not DRY: print('外した',T.remove(rm))
chk(O,P1,'入口');chk(O,P3,'L3');chk(O,P4,'L4')
if not DRY: ids=T.add(P1,S,None,a1,t1);j=ids[-1];T.add(P3,j,e3,t1,None);T.add(P4,j,e4,a4,None)
# 3. 東京の三叉路の先に渡り線（A→C、北東向き）
A=[n(k2,i) for i in range(184,150,-1) if n(k2,i) in T.p];C=[n(k2,i) for i in range(86,40,-1) if n(k2,i) in T.p];a=min(A,key=lambda m:abs(T.p[m][0]-24102));q=T.p[a]+np.array([dirn(a,A[A.index(a)+1])[0],0,dirn(a,A[A.index(a)+1])[1]])*56;b=min(C,key=lambda m:np.hypot(*(T.p[m]-q)[XZ]));go('東京の渡り',*(lambda r:(r[0],a,b,r[1],r[2]))(xover(a,A[A.index(a)+1],b)))
if not DRY: print('順番',T.order());T.save()

# 長さほぼ 0 のつなぎ（境目のすぐ横の節）をまとめる：動かすのは 0.5 m 未満

# girder：新しい線に近い鉄橋の桁の上縁を、レールより下へ下げる
exec(open('/home/claude/port/ngycut.py').read().split("X0,X1")[0].split("sys.argv=['x']\n",1)[1])
from scipy.spatial import cKDTree
if not DRY:
    Kg=cKDTree(np.concatenate([np.linspace(a,b,12)[:,XZ] for Q in(P3,P4) for a,b in zip(Q[:-1],Q[1:])]));o=np.array([center(*k2)[0],0,center(*k2)[1]])
    for q in('arid_island_26_8_b1_0.mesh','arid_island_26_8_b1.phys'):
        x=T.xml(k2);p=re.search(r'file_name="(meshes/[^"]*'+q+')"',x)[1]
        if q.endswith('mesh'): dem.M=O+'/';t_,c_=dem.load(p);t_=np.asarray(t_,float);c_=np.asarray(c_);c_=(c_[:,0] if c_.ndim==3 else c_)[:,:3]
        else: t_=np.concatenate(rphys(O+'/'+p)).astype(float)
        v=t_.reshape(-1,3);w=v+o;m=(Kg.query(w[:,XZ])[0]<2.1)&(w[:,1]>3.55)&(w[:,1]<5.);v[m,1]=3.55;os.unlink(O+'/'+p);print('桁',int(m.sum()))
        if q.endswith('mesh'): geo.write_mesh(t_,c_.astype(np.uint8),O+'/'+p)
        else: wphys([t_[i:i+20000] for i in range(0,len(t_),20000)],O+'/'+p)
