# 中央東線＋篠ノ井線（EN）と中央西線（W）の最終形
from dp1 import *
YS=67.
JT=np.array([23922.9,5151.6]);dT=np.array([.763,.647]);dT/=np.hypot(*dT)      # 東京駅の先の分岐点（上下線の中心）と向き
PEN=[tuple(JT)]+[tuple(JT+dT*61)+(88,),(23926,5305,88),(23250,5305,400)]+PE[4:-2]+[(16700,9985,300),(16760,10215,300),(16945,10480,300)]+PN[3:]
JN=np.array([10357.4,6715.4]);dN=np.array([-.386,.923]);dN/=np.hypot(*dN);tN=(6880-JN[1])/dN[1]
def straightstart(l,v,n): return l
def flatscore(p,q,L=65):
    w=(p.d>q-L-8)&(p.d<q+L+8);x=p.l[w];n=p.n[w];v=np.array([hgt(x+n*o) for o in(-14,-7,0,7,14)]);th=np.unwrap(np.arctan2(p.t[w,1],p.t[w,0]));return float(np.ptp(v))+90*float(np.ptp(th))
def place(p,x,z,r=170,L=130.):
    q0=float(p.d[np.hypot(*(p.l-[x,z]).T).argmin()]);c=[(flatscore(p,q)+abs(q-q0)*.012,q) for q in np.arange(max(80,q0-r),min(p.L-75,q0+r+1),5)];s,q=min(c);return q-L/2,q+L/2,s
def build():
    l,rep=line(PEN);print('EN 縮めた',rep);p=ground(Path(l,'EN',5,'rail'));F=[];ST={}
    for n,x,z,r,y in(('新宿',23500,5305,60,None),('八王子',21750,5480,100,None),('大月',20190,5780,150,41.),('甲府',18540,6655,150,32.),('韮崎',18100,7120,130,48.5),('上諏訪',17293,9270,50,None),('塩尻',16730,10100,5,YS),('松本',16945,10440,120,None),('長野',18620,12300,30,None)):
        a,b,s=place(p,x,z,r);ST[n]=(a,b);F.append((a-(196 if n=='甲府' else 6),b+6,y));print(n,np.round(p.at((a+b)/2)),'平らさ',round(s,1))
    p.y,c=vdp(p.d,p.e,start=4.,flat=F+[(0,45,4.)]);p.y=uf(p.y,3,mode='nearest');p.ST=ST;p.tun=tunnels(p)
    # 西線：塩尻駅では EN の左 15 m。駅の北で EN に入る
    a,b=ST['塩尻'];t=p.at(b)-p.at(a);t/=np.hypot(*t);W0=p.at(a-6,15.);W1=p.at(b+6,15.);PWW=[tuple(W1),tuple(W0-t*34)+(240,),(16625,9860,200)]+PW[3:-2]+[tuple(JN+dN*tN)+(97,),tuple(JN)]
    l,rep=line(PWW);print('W 縮めた',rep);w=ground(Path(l,'W',5,'rail'));F=[(0,b-a+12,YS)];SW_={'塩尻W':(6,6+b-a)}
    for n,x,z,r in(('木曽福島',15120,8810,260),('中津川',13580,7360,150),('多治見',11850,7024,150)):
        q0,q1,s=place(w,x,z,r);SW_[n]=(q0,q1);F.append((q0-6,q1+(184 if n=='中津川' else 6),None));print(n,np.round(w.at((q0+q1)/2)),'平らさ',round(s,1))
    w.y,c=vdp(w.d,w.e,start=YS,end=4.,flat=F+[(w.L-60,w.L,4.)]);w.y=uf(w.y,3,mode='nearest');w.ST=SW_;w.tun=tunnels(w)
    for q in(p,w): print(q.name,round(q.L),'駅の高さ',{k:(round(float(q.h((a+b)/2)),1),round(float(np.median(q.g[(q.d>a)&(q.d<b)])),1)) for k,(a,b) in q.ST.items()},'\n トンネル',[(round(a),round(b-a),round(c)) for a,b,c in q.tun],'高架最大',(q.y-q.g).max().round(1),'勾配',np.abs(np.gradient(q.y,q.d)).max().round(4),'最小R',round(1/np.abs(np.gradient(np.unwrap(np.arctan2(q.t[:,1],q.t[:,0])),q.d)).max()))
    return p,w
if __name__=='__main__':
    p,w=build();pickle.dump((p,w),open('lines.pkl','wb'));show([(q,[(a,b,0) for a,b in q.ST.values()]) for q in(p,w)],'p.png')
    print('湖の岸から上諏訪',end=' ');from bowl import *
    a,b=p.ST['上諏訪'];q=np.arange(a-300,b+700,50);print(np.c_[q,bowl(p.at(q))[1],p.h(q)].round().tolist())
