# 東北・長野新幹線：ns.pkl → shin/sroute_T.pkl, sroute_N.pkl
import sys,io,contextlib,os;os.environ['HL']='/home/claude/chuo/H5.npy';sys.path[:0]=['/home/claude/chuo','/home/claude/shin']
with contextlib.redirect_stdout(io.StringIO()): from dp1 import *
o=pickle.load(open('/home/claude/chuo/ns.pkl','rb'));T,N=o['T'],o['N']
def mid(n,q,**k): return dict(n=n,a=q-80.,b=q+80.,za=q-150.,zb=q+150.,**k)
def end(n,L): return dict(n=n,a=L-195.,b=L-15.,za=L-285.,zb=L,end=True)
def side(q): # N 上の点 q が T からどれだけ左にあるか
    x=N.at(q);j=np.hypot(*(T.l-x).T).argmin();t=T.t[j];return float(t[0]*(x-T.l[j])[1]-t[1]*(x-T.l[j])[0]),float(T.d[j]+t@(x-T.l[j]))
Q=np.arange(0,260,2.);S=np.array([side(q) for q in Q]);k=np.argmax(S[:,0]>11.2);s0=float(Q[k]);zb=float(S[k,1]);print('分かれ終わり N',s0,'T',zb,'大宮',T.ST['大宮'],'高さ',N.h(s0),T.h(zb))
q0=T.ST['大宮'];u=q0+146.;tab={v:([],[]) for v in(2.5,-2.5)}
for v in tab:
    for q in np.arange(0,s0+.1,3.):
        x=N.at(q,v);j=np.hypot(*(T.l-x).T).argmin();t=T.t[j];tab[v][0].append(float(T.d[j]+t@(x-T.l[j])));tab[v][1].append(float(t[0]*(x-T.l[j])[1]-t[1]*(x-T.l[j])[0]))

def nodes(us,st):
    r=[us]
    while r[-1]<zb-1e-6: r.append(min(zb,r[-1]+st))
    return np.array(r)
sgn=[]
import subprocess
for du in np.arange(0,9,.5):   # 本線の点と、分かれる線路の点が重ならない始まりをさがす（重なると、つながった分岐になってしまう）
    ub=q0+146.+du;nb=nodes(ub,8.);vb=np.interp(nb,*tab[-2.5]);j=np.interp(2.5,vb,nb);sgn.append((float(np.abs(nb-j).min()),float(ub)))
u=max(sgn)[1];print('分岐の始まり',u-q0,max(sgn));Qb=np.arange(u,zb+.1,3.);Qb[-1]=zb;Vb={v:np.interp(Qb,*tab[v]) for v in tab}
for v in Vb: Vb[v][0]=v
z=mid('大宮',q0);z['zb']=zb;z['br']=(u,zb,Qb,Vb);print({v:Vb[v][[0,10,20,-1]].round(2) for v in Vb})
Z=[z,mid('小山',T.ST['小山']),end('宇都宮',T.L)]
def dump(f,p,s,Z):
    k=p.d>s+1;l=np.r_[[p.at(s)],p.l[k]] if s>0 else p.l;d=np.r_[s,p.d[k]]-s if s>0 else p.d;g=np.interp(d+s,p.d,p.g);y=np.interp(d+s,p.d,p.y)
    for z in Z:
        for c in('a','b','za','zb'): z[c]=float(z[c]-s)
        z['y']=float(np.interp((z['a']+z['b'])/2,d,y));m=(d>z['za'])&(d<z['zb']);print(f,z['n'],round(z['za']),round(z['zb']),'高さ',round(z['y'],1),'zone の高低差',np.ptp(y[m]).round(2),'地面',g[m].min().round(1),g[m].max().round(1))
    w=np.full(len(d),99.);pickle.dump((l,d,g,y,Z,w,w*0),open(f'/home/claude/shin/sroute_{f}.pkl','wb'))
dump('T',T,0.,Z);dump('N',N,s0,[mid(n,N.ST[n]) for n in('高崎','軽井沢','上田')]+[end('長野',N.L)])
