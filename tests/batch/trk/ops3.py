# 鳥飼（吹田の東）に新幹線の車両基地：本線の北側の線から分かれ、坂を下りて留置線 5 本
import sys;sys.path[:0]=['/home/claude/trk'];from trk import *;from chk import chk
O=sys.argv[1];DRY='--dry' in sys.argv;T=Trk(O);T.tag='c';K=(6,9);n=lambda i:(K,f'swt1_{i}');rot=lambda v,a:np.array([v[0]*np.cos(a)-v[1]*np.sin(a),v[0]*np.sin(a)+v[1]*np.cos(a)])
Ws,_=T.walk(n(17),n(90),900);q_=T.p[n(75)];a_=T.near((q_[0]-.438*5,q_[2]+.899*5),q_[1]);e_=T.near((T.p[n(32)][0],T.p[n(32)][2]),15);W1,_=T.walk(a_,max(T.nb(a_),key=lambda m:T.p[m][0]),400);W2,_=T.walk(a_,min(T.nb(a_),key=lambda m:T.p[m][0]),800);W=W1[::-1]+W2[1:];print('北の線',W[0],T.p[W[0]].round(1),W[-1],T.p[W[-1]].round(1));P=np.array([T.p[m] for m in W]);s=np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,XZ],axis=0).T))];sg=lambda q:np.interp(q,s,P[:,0]);
at=lambda q:np.array([np.interp(q,s,P[:,i]) for i in range(3)])
def nor(q): d=(at(q+9)-at(q-9))[XZ];d/=np.hypot(*d);return d,np.array([d[1],-d[0]])      # 進む向き（西）、右＝北
import json
i0=int(np.argmin(np.hypot(P[:,0]-4866,P[:,2]-6811)));S0=s[i0];print('分岐',W[i0],P[i0].round(1),'S0',round(S0,1))
# 横：0 → 13（路盤の外）→ 26（留置線 1）、縦：12.x → YD
V1,YD=15.,4.75;SP=5.5;LT=36.
def lat(q):  # 3.6° で出て、なめらかに V1 へ
    x=q-S0;a=.075;R=V1/a      # まっすぐ R まで。はじめ 12 m は弱く曲げず
    e=30.;return a*x if x<R-e else V1-(R+e-x)**2*a/4/e if x<R+e else V1
R0=at(S0)[1];g0,g1=S0+70,S0+70+262
def yy(q):
    if q<=g0: return at(q)[1]
    y0=at(g0)[1];D=y0-YD;L=g1-g0;c=50.;u=min(q-g0,L);g=D/(L-c);return y0-(g*u*u/2/c if u<c else g*(u-c/2) if u<L-c else D-g*(L-u)**2/2/c)
def pt(q,v,y=None): p=at(q);d,r=nor(q);return np.array([p[0]+r[0]*v,yy(q) if y is None else y,p[2]+r[1]*v])
Q0=S0+V1/.075+30+6;QL=max(Q0,g1)+4;NT=5;QE=QL+340;print('坂',round(g0),round(g1),'勾配‰',round((at(g0)[1]-YD)/(g1-g0-50)*1000),'留置のはじまり',round(QL),pt(QL,V1).round(1),'終わり',round(QE),pt(QE,V1).round(1))
# 車庫の区間は直線に：QL からの接線で伸ばす
B0=pt(QL,V1,YD);d0=(pt(QL+200,V1)-pt(QL,V1))[XZ];d0/=np.hypot(*d0);r0=np.array([d0[1],-d0[0]]);yd=lambda a,v:np.array([B0[0]+d0[0]*a+r0[0]*v,YD,B0[2]+d0[1]*a+r0[1]*v])
q=np.arange(S0,QL-30,8.);L0=np.array([pt(x,lat(x)) for x in q]);t=(L0[-1]-L0[-2])[XZ];L0=np.r_[L0,curve(L0[-1],t,yd(0,0),d0,8.)[1:]];LEN=QE-QL
json.dump(dict(B0=B0.tolist(),d0=d0.tolist(),r0=r0.tolist(),YD=YD,SP=SP,LT=LT,NT=NT,LEN=LEN,S0=S0,g0=g0,g1=g1,L0=L0.tolist()),open('/home/claude/trk/tori.json','w'))
sp=np.linalg.norm(np.diff(L0[:,XZ],axis=0),axis=1);h=np.unwrap(np.arctan2(*np.diff(L0[:,XZ],axis=0).T));print('折れ最大',np.degrees(np.abs(np.diff(h))).max().round(2),'はじめ',np.degrees(h[0]-np.arctan2(*nor(S0+4)[0])).round(2))
chk(O,L0,'出庫線');chk(O,[yd(0,0),yd(LEN,0)],'1番');chk(O,[yd(120,SP*4),yd(LEN,SP*4)],'5番')
if not DRY:
    a1=(L0[1]-L0[0])[XZ];ids=T.add(L0,W[i0],None,a1,d0);j=ids[-1];LEN1=LEN
    # 留置線：分岐器は 1 番線の上に 36 m ずつ離して並べ、それぞれ 7.2° で開いて平行に戻る（枝の先にまた枝は置かない）
    tip=j;a=0.
    ang=np.radians(9.)
    LAD=[]                         # 斜めの線（1 番線から 7° で出る）の上に 2〜5 番の分岐を並べる
    lad=lambda x:(12+x*np.cos(ang),x*np.sin(ang))
    j0=T.add([yd(0,0),yd(6,0),yd(12,0)],j,None,d0,d0)[-1];T.add([yd(a,0) for a in np.r_[np.arange(12,LEN,20.),LEN]],j0,None,d0,d0)
    td=d0*np.cos(ang)+r0*np.sin(ang);cur=j0;x=0.;xs=[SP*k/np.sin(ang) for k in range(1,NT)]   # 線 k に着く斜めの距離（45 m ごと）
    for k in range(1,NT):
        xe=xs[k-1]-9 if k<NT-1 else xs[k-1]-9;Pn=np.array([yd(*lad(v)) for v in np.linspace(x,xe,max(2,int((xe-x)/9)+1))]);t5=d0*np.cos(np.radians(5))+r0*np.sin(np.radians(5));Pn=curve(Pn[0],t5,Pn[-1],td,5.) if k==1 else Pn;cur=T.add(Pn,cur,None,t5 if k==1 else td,td)[-1];x=xe;print('線',k+1,'分岐',np.round(lad(xe),1))
        q0=yd(*lad(xe));e=yd(lad(xe)[0]+19,SP*k);t3=d0*np.cos(np.radians(5.5))+r0*np.sin(np.radians(5.5));c=curve(q0,t3 if k<NT-1 else td,e,d0,4.8);a_e=lad(xe)[0]+19;st=np.array([yd(v,SP*k) for v in np.r_[np.arange(a_e+15,LEN-5,20.),LEN]]);T.add(np.r_[c,st],cur,None,t3 if k<NT-1 else td,d0)
    print('順番',T.order());T.save()
