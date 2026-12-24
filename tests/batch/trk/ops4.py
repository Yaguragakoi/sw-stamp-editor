# 大阪駅の北の抜けの修正と、大阪→神戸→姫路の在来線
import sys;sys.path[:0]=['/home/claude/trk'];from trk import *;from chk import chk;import json
from scipy.interpolate import CubicSpline;from scipy.ndimage import gaussian_filter1d as gf
O=sys.argv[1];DRY='--dry' in sys.argv;T=Trk(O);T.tag='d';rot=lambda v,a:np.array([v[0]*np.cos(a)-v[1]*np.sin(a),v[0]*np.sin(a)+v[1]*np.cos(a)]);dirn=lambda a,b:(lambda d:d/np.hypot(*d))((T.p[b]-T.p[a])[XZ])
# --- 大阪駅の北：京都へ向かう線を分岐につなぐ
a=((6,9),'swt1_151');b=T.l[a][0];h=((5,9),'swt1_102')
if not DRY:
    w=((5,9),f'swt1_x{T.uid()}');T.p[w]=T.p[b].copy();T.l[w]=[h];T.l[h].append(w);T.l[b].remove(a);del T.l[a],T.p[a];T.tw[w]=b;T.tw[b]=w;T.dx|={(5,9),(6,9)};print('大阪の北',[(m,T.p[m].round(1).tolist()) for m in T.nb(h)])
# --- 神戸・姫路
C=[(3650,6336,4.4),(3480,6336,3.9),(3313,6336,3.62),(3200,6336,3.8),(3060,6336,3.8),(2900,6339,3.8),(2740,6345,3.8),(2580,6349,3.8),(2420,6342,3.8),(2280,6329,3.8),(2160,6320,4.1),(2050,6303,4.6),(1960,6272,5.),(1870,6238,5.2),(1780,6225,5.2),(1690,6237,5.2),(1590,6286,4.8),(1480,6366,4.6),(1380,6465,4.8),(1305,6570,5.6),(1248,6690,6.6),(1206,6810,7.5),(1172,6915,7.6),(1138,7020,7.6),(1101,7134,7.6),(1070,7230,7.6)]
C=np.array(C,float);s=np.r_[0,np.cumsum(np.hypot(*np.diff(C[:,:2],axis=0).T))];sx,sz=CubicSpline(s,C[:,0]),CubicSpline(s,C[:,1]);t=np.arange(0,s[-1]+.1,1.);X=np.c_[sx(t),sz(t)]
X=np.c_[gf(X[:,0],16,mode='nearest'),gf(X[:,1],16,mode='nearest')];X[:30]=np.c_[sx(t),sz(t)][:30]*np.linspace(1,0,30)[:,None]+X[:30]*np.linspace(0,1,30)[:,None]
st0=np.argmin(np.abs(X[:,0]-3205));st1=np.argmin(np.abs(X[:,0]-3055));hm0=np.argmin(np.abs(X[:,1]-7012));   # 駅は直線に
def straight(i,j): X[i:j+1]=X[i]+(X[j]-X[i])*np.linspace(0,1,j-i+1)[:,None]
straight(st0,st1);straight(hm0,len(X)-1);X=np.c_[gf(X[:,0],5,mode='nearest'),gf(X[:,1],5,mode='nearest')]
S=np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))];Y=gf(np.interp(np.arange(0,S[-1]+1),S[np.linspace(0,len(S)-1,len(S)).astype(int)],np.interp(S,s*S[-1]/s[-1],C[:,2])),22,mode='nearest')
g=np.arange(0,S[-1],8.);M=np.c_[np.interp(g,S,X[:,0]),np.interp(g,np.arange(len(Y)),Y),np.interp(g,S,X[:,1])];d=np.gradient(M[:,XZ],axis=0);d/=np.hypot(*d.T)[:,None];r=np.c_[d[:,1],-d[:,0]]
th=np.unwrap(np.arctan2(d[:,1],d[:,0]));R=8/np.maximum(np.abs(np.diff(th)),1e-6);print('長さ',round(S[-1]),'最小半径',R.min().round(),M[int(R.argmin())].round(),'最急',np.abs(np.diff(M[:,1])/8*1000).max().round(1),'‰')
G=2.35;side=lambda k:M+np.c_[r[:,0],np.zeros(len(r)),r[:,1]]*k*G;Nn,Ss=side(1),side(-1)
# 京都側からの取り付け（右へ曲がる）。Nn＝北の線（大阪方面行きが京都側へ）、Ss＝南の線
B=[n for n in T.p if n[0]==(5,9) and T.p[n][1]<9 and 6240<T.p[n][2]<6480 and 3740<T.p[n][0]<3920];A=[n for n in T.p if n[0]==(6,9) and T.p[n][1]<9 and 6240<T.p[n][2]<6480 and 3740<T.p[n][0]<3930]
def leg(Ln,end,xs,name):
    a=min(Ln,key=lambda n:abs(T.p[n][0]-xs));nx=min(T.nb(a),key=lambda m:T.p[m][2]);d0=dirn(a,nx);t0=rot(d0,-np.radians(4.2));P=curve(T.p[a],t0,end,np.array([-1.,0.]),8.,k=1.03);h=np.unwrap(np.arctan2(*np.diff(P[:,XZ],axis=0).T));print(name,a,T.p[a].round(1),'最小半径',(8/np.abs(np.diff(h)).max()).round());return P,a,t0
PB,b0,tb=leg(B,Nn[0],3866,'北の線');PA,a0,ta=leg(A,Ss[0],3873,'南の線');chk(O,PB,'取り付け北');chk(O,PA,'取り付け南')
# 大阪駅からの連絡線（単線、左へ曲がる）：南の線の手前で合流
c0=min([n for n in T.p if n[0]==(5,9) and T.deg(n)==2 and T.p[n][1]<9 and 3700<T.p[n][0]<3760 and 6205<T.p[n][2]<6236 and n[1] in('swt1_111','swt1_112','swt1_113','swt1_114','swt1_115')],key=lambda n:abs(T.p[n][2]-6212)) if True else None
nx=max(T.nb(c0),key=lambda m:T.p[m][2]);t0=rot(dirn(c0,nx),np.radians(4.2));je=int(np.argmin(np.abs(Nn[:,0]-3545)));E=Nn[je]
from math import cos,sin,pi
def arc(p,t,Rr,ang,n):   # 左へ Rr で ang まで
    a0=np.arctan2(t[1],t[0]);c=np.array([p[0]-Rr*np.sin(a0),p[2]+Rr*np.cos(a0)]);return [np.array([c[0]+Rr*sin(a0+u),0,c[1]-Rr*cos(a0+u)]) for u in np.linspace(0,ang,n+1)]
q8=T.p[c0]+np.array([t0[0],0,t0[1]])*10;a_=np.arctan2(t0[1],t0[0]);Rr=92.;tg=pi+np.radians(9)-a_;Ar=arc(q8,t0,Rr,tg,22);p1=Ar[-1];t1=np.array([cos(pi+np.radians(9)),sin(pi+np.radians(9))]);te=rot(d[je],np.radians(4.2) if E[2]<p1[2] else -np.radians(4.2));PC=np.r_[[T.p[c0]],np.array(Ar),curve(p1,t1,E,te,8.)[1:]];L=np.r_[0,np.cumsum(np.hypot(*np.diff(PC[:,XZ],axis=0).T))];PC[:,1]=np.interp(L,[0,30,L[-1]-20,L[-1]],[T.p[c0][1],T.p[c0][1],E[1],E[1]])
h=np.unwrap(np.arctan2(*np.diff(PC[:,XZ],axis=0).T));print('連絡線',c0,T.p[c0].round(1),'→',E.round(1),'弧の終わり',p1.round(1),'長さ',L[-1].round(),'半径',Rr);chk(O,PC,'連絡線')
# 渡り線：神戸の東（両方向）と、姫路の手前
i_=lambda x:int(np.argmin(np.abs(M[:,0]-x)));ih=lambda z:int(np.argmin(np.abs(M[:,2]-z)));XO=[(i_(3410),1),(i_(2960),-1),(ih(6880),1),(ih(6938),-1)]
json.dump(dict(M=M.tolist(),N=Nn.tolist(),S=Ss.tolist(),PA=PA.tolist(),PB=PB.tolist(),PC=PC.tolist(),r=r.tolist(),d=d.tolist()),open('/home/claude/trk/kobe.json','w'))
if DRY: sys.exit()
iB=T.add(np.r_[PB,Nn[1:je+1]],b0,None,tb,d[je]);jn=iB[-1];iN=T.add(Nn[je:],jn,None,d[je],d[-1]);iA=T.add(np.r_[PA,Ss[1:]],a0,None,ta,d[-1]);T.add(PC,c0,jn,t0,te)
al=[n for n in T.p if n[1].startswith('swt1_xd')];pick=lambda q:min(al,key=lambda n:np.linalg.norm(T.p[n]-q))
def sing(n): return n in T.tw
for i,s_ in XO:
    p,q=(Nn,Ss) if s_>0 else (Ss,Nn);j=i+6
    while sing(pick(p[i])) or sing(pick(q[j])) or T.deg(pick(p[i]))!=2 or T.deg(pick(q[j]))!=2: i+=1;j+=1
    x,y=pick(p[i]),pick(q[j]);sg=np.sign(d[i][0]*(T.p[y]-T.p[x])[2]-d[i][1]*(T.p[y]-T.p[x])[0]);u=rot(d[i],sg*np.radians(3.9));v=rot(d[j],sg*np.radians(3.9));T.add(curve(T.p[x],u,T.p[y],v,6.),x,y,u,v);print('渡り線',T.p[x].round(1),T.p[y].round(1))
print('順番',T.order());T.save()
