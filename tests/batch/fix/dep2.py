# 東京：検車区の北側 2 線を本線に、車庫は両端で本線につなぐ。東京駅の外側 2 線も大宮方面へ。 → fix/dep2.json（relay.py が DEP=1 で読む）
import sys,os,json;os.environ['RT']='T';sys.path[:0]=['/home/claude/shin','/home/claude/yk'];sys.argv=['x']
import numpy as np;from sgen import at,ramp
d=np.array([.74310533,.66917446]);n=np.array([-d[1],d[0]]);O=np.array([23892.437,5126.834])
W=lambda s,v,y=4.:[*(O+d*s+n*v).round(4).tolist()[:1],y,(O+d*s+n*v).round(4).tolist()[1]]
n2=lambda s:-2.03-.01493*(s-190.3);n1=lambda s:n2(s)+5;n3=lambda s:-15.13-.0149*(s-297.8);n4=lambda s:-24.29-.015*(s-308.7);n0u=lambda s:-.55-.0148*(s-90.3);n0l=lambda s:n0u(s)-5
S=lambda s,a,b:(lambda u:2*u*u if u<.5 else 1-2*(1-u)**2)(min(1,max(0,(s-a)/(b-a))))
mix=lambda f,g,a,b:lambda s:f(s)+(g(s)-f(s))*S(s,a,b)
U=mix(n0u,n1,104,186);L=mix(n0l,n2,104,186)
def loop(f,R,end,dr=np.array([-.187,.982])):
    """直線 f から半径 R で曲がり、end を通る向き dr の直線へ"""
    dr=dr/np.hypot(*dr);t=np.array([1,-.01493]);t/=np.hypot(*t);p0=np.array([400.,f(400.)]);end=np.array(end,float)
    k=np.linalg.solve(np.array([t,-dr]).T,end-p0);C=p0+t*k[0];th=np.arccos(t@dr);T=R*np.tan(th/2);a=C-t*T;c=a+np.array([-t[1],t[0]])*R;q=[]
    for u in np.linspace(0,th,int(R*th/5)+1): v=a-c;q.append(c+np.array([v[0]*np.cos(u)-v[1]*np.sin(u),v[0]*np.sin(u)+v[1]*np.cos(u)]))
    print('曲線 始まり',a.round(1),'終わり',q[-1].round(1),'残り',round(float((end-q[-1])@dr),1));return a[0],q
ep_u=(598.6,133.95);ep_l=(606.2,121.15)
au,qu=loop(n1,96.,ep_u);al,ql=loop(n2,101.,ep_l)
line=lambda f,a,b,st=6.:[W(s,f(s)) for s in np.linspace(a,b,int(np.ceil((b-a)/st))+1)]
add=[dict(p=line(U,90.3,au-.01)+[W(*q) for q in qu[1:]]+[W(*ep_u)]),dict(p=line(L,90.3,al-.01)+[W(*q) for q in ql[1:]]+[W(*ep_l)])]
lead=mix(L,n3,108,196);l4=mix(lead,n4,122,214);e3=mix(n3,n2,418,496)
add+=[dict(p=line(lead,108,418)[:-1]+line(e3,418,496)),dict(p=line(l4,122,484.5)),dict(p=line(mix(n0u,n0l,50,100),50,100))]
# 新幹線：外側の 2 線を、駅の外で本線へ寄せる
for s in(1,-1):
    e=float(os.environ.get('E1' if s>0 else 'E2','140'));f=ramp(3,e,12.5*s,2.5*s);p=[]
    for q in [0.]+list(np.arange(4,e,5.))+[e,e+3]: x,z,y=at(q,f(q));p.append([x,y,z])
    add.append(dict(p=p[:-1],free0=1))
rm=[W(*q) for q in((300,n1(300)),(300,n2(300)),(300,n3(300)),(300,n4(300)))]
json.dump(dict(add=add,keep=[W(90.3,-.55),W(90.3,-5.55),W(*ep_u),W(*ep_l)],rm=rm),open('/home/claude/fix/dep2.json','w'));print([len(a['p']) for a in add])
