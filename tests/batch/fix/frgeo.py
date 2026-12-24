# 貨物ターミナル 2 か所の位置と線路：隅田川（東京・荒川のほとり）と吹田（大阪〜京都の間）。20 両×2 線を出せる
# 局所座標 (a,b)：a＝留置線に沿って出口から奥へ、b＝＋が梯子線の側、−がコンテナの側
import numpy as np,json,pickle
S=[]
class St: pass
def mk(name,en,J,t0,head,b_sign,R,s0,Y0,Y,L=672.,st=0.,a0=0.):
    """J＝本線の上の分岐点、t0＝そこでの向き、head＝留置線の向き、st＝まっすぐ進む長さ、R＝曲がりの半径"""
    o=St();o.name=name;o.en=en;J=np.array(J,float);t0=np.array(t0,float)/np.hypot(*t0);u=np.array(head,float)/np.hypot(*head);cr=t0[0]*u[1]-t0[1]*u[0];th=np.arcsin(abs(cr));sg=np.sign(cr);n=np.array([-t0[1],t0[0]])*sg
    P=[J+t0*q for q in np.arange(0,st,5.)]+[J+t0*st];c=P[-1]+n*R;m=max(3,int(R*th/4.5));v=P[-1]-c
    for k in range(1,m+1): f=th*k/m*sg;P.append(c+np.array([v[0]*np.cos(f)-v[1]*np.sin(f),v[0]*np.sin(f)+v[1]*np.cos(f)]))
    o.o=P[-1]+u*a0;o.u=u;o.v=np.array([-u[1],u[0]])*b_sign;o.Y=Y;o.L=L;d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];ease=lambda t:t*t*(3-2*t)
    yy=Y0+(Y-Y0)*ease(np.clip((d-8)/max(1,d[-1]-8),0,1));o.lead=[[p[0],y,p[1]] for p,y in zip(P,yy)];w=lambda a,b:(o.o+o.u*a+o.v*b);o.w=w
    def path(f,a,b): return [[w(q,f(q))[0],Y,w(q,f(q))[1]] for q in np.linspace(a,b,int((b-a)/5.5)+1)]
    sm=lambda q,a,b:(lambda x:2*x*x if x<.5 else 1-2*(1-x)**2)(min(1,max(0,(q-a)/(b-a))));o.B=[0.,6.6,14.2]
    o.tr=[dict(p=o.lead+path(lambda q:0.,0,L)[1:]),dict(p=path(lambda q:6.6*sm(q,4,54),4,L)),dict(p=path(lambda q:6.6+7.6*sm(q,58,112),58,L))]
    o.car=[122.+28*j for j in range(20)];S.append(o);return o
A_,G_=pickle.load(open('/tmp/A.pkl','rb'))
def at(p,y=None):   # 本線の折れ線の上で p にいちばん近い点と向き
    b=None
    for i in G_:
        if abs(A_[i,0]-p[0])>40 or abs(A_[i,2]-p[1])>40: continue
        for j in G_[i]:
            d=(A_[j]-A_[i])[[0,2]];L=np.hypot(*d)
            if L<.1: continue
            k=np.clip((np.array(p)-A_[i][[0,2]])@d/L/L,0,1);q=A_[i]+(A_[j]-A_[i])*k;e=np.hypot(*(q[[0,2]]-p))
            if b is None or e<b[0]-1e-6: b=(e,q,d/L)
    return b
e,q,t=at((24274.5,5462.0));t=t if t@[.753,.658]>0 else -t;print("分岐の向き",t);SU=mk("隅田川貨物ターミナル","Sumidagawa Freight Terminal",q[[0,2]],(.753,.658),(0,1),1,96.,0,q[1],4.0,st=88.)
e,q,t=at((4562,6665.3));t=t if t@[-1,0]>0 else -t;SI=mk('吹田貨物ターミナル','Suita Freight Terminal',q[[0,2]],t,(-1,0),-1,118.,0,q[1],5.0,st=4.)
SU.gs=130.;SI.gs=190.;SU.gate=(130.,-43.);SI.gate=(692.,-43.)
if __name__=='__main__':
    PW=np.load('/home/claude/yk/padw_1224a.npy');zz,xx=np.mgrid[:PW.shape[0],:PW.shape[1]];X=np.stack([xx*5.-997.5,zz*5.-997.5],-1)
    for o in S:
        q=X-o.o;a=q@o.u;b=q@o.v;PW|=(a>-12)&(a<716)&(b>np.where(a>o.gs-6,-58,-10))&(b<25)
    np.save('/home/claude/yk/padw.npy',PW)
    json.dump(dict(add=[t for o in S for t in o.tr],keep=[],rm=[],tiles=sorted({(2+int(p[0]//1000),3+int(p[2]//1000)) for o in S for t in o.tr for p in t['p']})),open('/home/claude/fix/fr.json','w'))
    json.dump([[[p[0],p[2]] for p in t['p']] for o in S for t in o.tr]+[[o.w(a,b).tolist() for a,b in((-10,-4),(690,-4),(690,-50),(40,-50),(-10,-20),(-10,-4))] for o in S],open('/tmp/fr_ln.json','w'))
    for o in S: print(o.name,'原点',o.o.round(1),'奥',o.w(690,0).round(1),'分岐',np.round(o.lead[0],1),np.round(o.lead[-1],1))
    print(json.load(open('/home/claude/fix/fr.json'))['tiles'])
