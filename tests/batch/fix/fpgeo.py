# 港の貨物線 2 か所：横浜港（瑞穂の岸壁の裏）と名古屋港。東京方面から来た列車が、そのまま頭から入れる向き。 → fix/fp.json
import numpy as np,json,pickle;import frgeo as F
def turn(P,d,ang,R):   # ang>0＝左へ曲がる
    s=np.sign(ang);th=np.radians(abs(ang));n=np.array([-d[1],d[0]])*s;c=P[-1]+n*R;v=P[-1]-c
    for k in range(1,max(3,int(R*th/4.5))+1):
        f=th*k/max(3,int(R*th/4.5))*s;P.append(c+np.array([v[0]*np.cos(f)-v[1]*np.sin(f),v[0]*np.sin(f)+v[1]*np.cos(f)]))
    f=th*s;return np.array([d[0]*np.cos(f)-d[1]*np.sin(f),d[0]*np.sin(f)+d[1]*np.cos(f)])
def go(P,d,L):
    for q in np.arange(5,L+.1,5.): P.append(P[-1]+d*5.)
def mk(name,en,p,hint,steps,b_sign,Y,L):
    e,q,t=F.at(p);t=t if t@hint>0 else -t;o=F.St();o.name=name;o.en=en;P=[q[[0,2]]];d=t/np.hypot(*t)
    for s in steps:
        if s[0]=='go': go(P,d,s[1])
        else: h=np.array(s[1],float);a=np.degrees(np.arctan2(d[0]*h[1]-d[1]*h[0],d@h));a=a+360*(s[3] if len(s)>3 else 0);turn(P,d,a,s[2]);d=h
    o.u=d;o.o=P[-1];o.v=np.array([-d[1],d[0]])*b_sign;o.Y=Y;o.L=L;D=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];z=np.clip((D-8)/(D[-1]-8),0,1);yy=q[1]+(Y-q[1])*z*z*(3-2*z);o.lead=[[a[0],y,a[1]] for a,y in zip(P,yy)];w=o.w=lambda a,b:(o.o+o.u*a+o.v*b)
    sm=lambda q,a,b:(lambda x:2*x*x if x<.5 else 1-2*(1-x)**2)(min(1,max(0,(q-a)/(b-a))));path=lambda f,a,b:[[w(q,f(q))[0],Y,w(q,f(q))[1]] for q in np.linspace(a,b,int((b-a)/5.5)+1)];o.B=[0.,6.6,14.2]
    o.tr=[dict(p=o.lead+path(lambda q:0.,0,L)[1:]),dict(p=path(lambda q:6.6*sm(q,4,54),4,L)),dict(p=path(lambda q:6.6+7.6*sm(q,58,112),58,L))];return o
YK=mk('横浜港貨物駅','Yokohama Port Freight',(23020,4188.6),np.array([-.85,-.53]),[('turn',(1.,0.),75.)],1,4.0,356.)
NG=mk('名古屋港貨物駅','Nagoya Port Freight',(10477,5903),np.array([.1,1.]),[('turn',(0.,-1.),75.,1),('go',115.),('turn',(-1.,0.),75.)],1,4.55,322.)
S=[YK,NG]
if __name__=='__main__':
    json.dump(dict(add=[t for o in S for t in o.tr],keep=[],rm=[],tiles=sorted({(2+int(p[0]//1000),3+int(p[2]//1000)) for o in S for t in o.tr for p in t['p']})),open('/home/claude/fix/fp.json','w'))
    json.dump([[[p[0],p[2]] for p in t['p']] for o in S for t in o.tr],open('/tmp/fp_ln.json','w'));PW=np.load('/home/claude/yk/padw_1224c.npy');zz,xx=np.mgrid[:PW.shape[0],:PW.shape[1]];X=np.stack([xx*5.-997.5,zz*5.-997.5],-1)
    for o in S: q=X-o.o;a=q@o.u;b=q@o.v;PW|=(a>-6)&(a<o.L+30)&(b>-50)&(b<22);print(o.name,o.o.round(1),o.w(o.L,0).round(1),'分岐',np.round(o.lead[0],1))
    np.save('/home/claude/yk/padw.npy',PW);print(json.load(open('/home/claude/fix/fp.json'))['tiles'])
