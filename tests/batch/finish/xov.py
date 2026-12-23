# 折り返し用の渡り線を決める：左側通行。駅から外へ出る向きで、右の線路 → 左の線路へ渡る（着いた線路から折り返して左側へ出られる）
# python3 xov.py <out>  → /home/claude/yk/xov.json  {remove:[[p,q]], add:[[点...]]}
import sys,os,io,contextlib,json,pickle,re;os.environ['HL']='/home/claude/chuo/H5.npy';sys.path[:0]=['/home/claude/chuo','/home/claude/yk','/home/claude/shin']
OUT=sys.argv[1];sys.argv=['x']
with contextlib.redirect_stdout(io.StringIO()): from dp1 import *
from quality import graph,chains;import sgen as SG
A,G=graph(OUT);R=chains(A,G);NS=pickle.load(open('/home/claude/chuo/ns.pkl','rb'));EN,W_=pickle.load(open('/home/claude/chuo/lines.pkl','rb'));U,K,L=NS['U'],NS['K'],NS['L'];SH=SG.alls()
XZ=[0,2];REM=[]
OLD=[('新宿',(23381,5305)),('甲府',(18598,6629)),('長野',(18402,12091)),('日光',(25107,10665)),('長野新幹線',(18460,10950))]
def side(k):   # 渡り線らしい形：両端で本線（鎖のほかの 2 本を結ぶ向き）が平行で、横に 5 m ずれている（本線の一部を取りちがえない）
    o=[]
    for e,f in((k[0],k[1]),(k[-1],k[-2])):
        q=[x for x in G[e] if x!=f]
        if len(q)>2: q=min(((x,y) for x in q for y in q if x<y),key=lambda z:(A[z[0]]-A[e])[XZ]@(A[z[1]]-A[e])[XZ]/np.hypot(*(A[z[0]]-A[e])[XZ])/np.hypot(*(A[z[1]]-A[e])[XZ]))
        if len(q)!=2: return False
        v=(A[q[0]]-A[q[1]])[XZ];v/=np.hypot(*v);o.append(v)
        if (A[q[0]]-A[e])[XZ]@(A[q[1]]-A[e])[XZ]>0: return False   # ほかの 2 本が同じ側：鎖のほうが本線
    a,b=o;b=b if a@b>0 else -b;u=a+b;u/=np.hypot(*u);w=(A[k[-1]]-A[k[0]])[XZ];return 3.6<abs(u[0]*w[1]-u[1]*w[0])<6.5
for n,c in OLD:   # 向きが逆の古い渡り線
    b=None
    for k in R:
        p=A[k][:,XZ];l=np.hypot(*np.diff(p,axis=0).T).sum();m=p[len(p)//2]
        if (40 if n=='甲府' else 50)<l<72 and len(G[k[0]])>2 and len(G[k[-1]])>2 and np.hypot(*(m-c))<150 and side(k): b=min(b,(np.hypot(*(m-c)),k)) if b else (np.hypot(*(m-c)),k)
    print('外す',n,b and (A[b[1][0]].round(1).tolist(),A[b[1][-1]].round(1).tolist()))
    if b: REM.append([A[b[1][0]].tolist(),A[b[1][-1]].tolist(),A[b[1][len(b[1])//2]].tolist()]);k=b[1];[ (G[i].discard(j),G[j].discard(i)) for i,j in zip(k[:-1],k[1:])]
E_=[(i,j) for i,v in G.items() for j in v if i<j]
def dens(): return np.concatenate([A[i]+(A[j]-A[i])*np.linspace(0,1,max(2,int(np.hypot(*(A[j]-A[i])[XZ]))+1))[:,None] for i,j in E_])
DP_=dens();ADD=[]
src=open('finish.py').read() if 0 else open('/home/claude/yk/finish.py').read();W={};exec(src[src.index('W={'):src.index('K=dict(')].replace('W=','W=',1))
def walk(i,j,Lm):
    r=[i,j];d=0
    while d<Lm:
        p,q=r[-2],r[-1];t=(A[q]-A[p])[XZ];t/=max(np.hypot(*t),1e-6);c=[(((A[k]-A[q])[XZ]@t)/max(np.hypot(*(A[k]-A[q])[XZ]),1e-6),k) for k in G[q] if k!=p]
        if not c or max(c)[0]<.5: break
        k=max(c)[1];d+=np.hypot(*(A[k]-A[q])[XZ]);r.append(k)
    return r
def line(p,y):   # 折れ線 → 1 m おき
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];k=np.r_[True,np.diff(d)>.02];s=np.arange(0,d[-1],1.);q=np.c_[np.interp(s,d[k],p[k,0]),np.interp(s,d[k],p[k,1])]
    t=np.gradient(nd.gaussian_filter1d(q,5,axis=0,mode='nearest'),axis=0);t/=np.hypot(*t.T)[:,None];return s,q,t,np.interp(s,d[k],y[k])
def put(name,p,y,design,s0,lim,LN=62.):
    global DP_
    s,q,t,yy=line(p,y);T=cKDTree(q);d,i=T.query(DP_[:,XZ]);m=(d<9)&(np.abs(DP_[:,1]-yy[i])<1.);w=DP_[m][:,XZ]-q[i[m]];S=s[i[m]]+(w*t[i[m]]).sum(1);V=t[i[m]][:,0]*w[:,1]-t[i[m]][:,1]*w[:,0]
    if design: vc=0.
    else:
        z=(S>s0+40)&(S<s0+lim);vc=2.5 if (np.abs(V[z]-5)<.5).sum()>(np.abs(V[z]+5)<.5).sum() else -2.5
    th=np.unwrap(np.arctan2(t[:,1],t[:,0]));kp=np.abs(nd.gaussian_filter1d(np.gradient(th),6));best=None
    for a in np.arange(s0,min(s0+lim,s[-1]-LN-12),4.):
        z=(S>a-10)&(S<a+LN+10);v=V[z]-vc;ss=S[z];z2=np.abs(v)<7;v,ss=v[z2],ss[z2]
        l=np.abs(v-2.5)<.45;r=np.abs(v+2.5)<.45
        z=(S>a-24)&(S<a+LN+24);v_=V[z]-vc;v_=v_[np.abs(v_)<7]
        if (np.minimum(np.abs(v_-2.5),np.abs(v_+2.5))>.45).any(): continue
        if any(min(q[int(min(c,len(q)-1))][k]%1000,1000-q[int(min(c,len(q)-1))][k]%1000)<14 for c in(a,a+LN) for k in(0,1)): continue   # タイルの境のすぐそばにポイントを置かない
        if (~(l|r)).any(): continue
        if not all(((np.abs(ss-c)<2.2)&g).any() for c in np.arange(a-6,a+LN+7,3.) for g in(l,r)): continue
        R_=1/max(kp[int(a):int(a+LN)].max(),1e-5)
        if R_<190: continue
        c=(a-s0)+max(0,600-R_)*.45
        if best is None or c<best[0]: best=(c,a,R_)
    if best is None: print('×',name,'場所がない');return False
    a=best[1];o=[]
    for c in np.r_[0,np.linspace(14,LN-14,6),LN]:
        u=c/LN;f=2*u*u if u<.5 else 1-2*(1-u)**2;v=vc-2.5+5*f;j=min(int(round(a+c)),len(s)-1);x=q[j]+np.array([-t[j][1],t[j][0]])*v;o.append([float(x[0]),None,float(x[1])])
    # 高さは近くの線路から
    KT=cKDTree(DP_[m][:,XZ]);hh=[float(DP_[m][KT.query([z[0],z[2]])[1],1]) for z in o]
    for z,h in zip(o,hh): z[1]=h
    ADD.append(dict(n=name,p=o));print('○',name,'駅の中心から',round(a),'m',np.round([o[0][0],o[0][2]]).tolist(),'R',round(best[2]));O=np.array(o);DP_=np.concatenate([DP_]+[O[i]+(O[i+1]-O[i])*np.linspace(0,1,8)[:,None] for i in range(len(O)-1)]);return True
def des(name,l,y,d,q,sg,off,lim=700):
    k=(d>=q-1) if sg>0 else (d<=q+1);p,h=l[k],y[k]
    if sg<0: p,h=p[::-1],h[::-1]
    return put(name,p,h,True,off,lim)
def tok(name,toward,off=150,lim=700,c=None):
    c=np.array(c if c is not None else W[name],float);t=np.array(toward if not isinstance(toward,str) else W[toward],float)-c
    N=[i for i in G if np.hypot(*(A[i][XZ]-c))<14];i0=min(N,key=lambda i:np.hypot(*(A[i][XZ]-c)))
    v=[(((A[k]-A[i0])[XZ]@t)/np.hypot(*(A[k]-A[i0])[XZ]),k) for k in G[i0]];r=walk(i0,max(v)[1],lim+off+120)
    return put(f'東海道 {name}→{toward if isinstance(toward,str) else ""}',A[r][:,XZ],A[r][:,1],False,off,lim)
for n,ts in(('大阪',['京都']),('京都',['大阪','米原']),('米原',['京都','岐阜']),('名古屋',['豊橋']),('浜松',['豊橋','静岡']),('静岡',['浜松','沼津']),('沼津',['静岡','熱海']),('熱海',['沼津','小田原']),('小田原',['熱海','横浜']),('横浜',['大船','東京']),('東京',['横浜'])):
    for t in ts: tok(n,t,40 if n=='熱海' else 150,1100 if n in('名古屋','東京') else 800)
# 名古屋→岐阜：岐阜から名古屋へたどった線を裏返して使う（名古屋を出てまっすぐ進むと諏訪方面に入るため）
c_=np.array(W['岐阜'],float);t_=np.array(W['名古屋'],float)-c_;i0=min(G,key=lambda i:np.hypot(*(A[i][XZ]-c_)));r=walk(i0,max((((A[k]-A[i0])[XZ]@t_)/np.hypot(*(A[k]-A[i0])[XZ]),k) for k in G[i0])[1],2600);j=int(np.argmin([np.hypot(*(A[i][XZ]-W['名古屋'])) for i in r]));r=r[:j+1][::-1]
put('東海道 名古屋→岐阜',A[r][:,XZ],A[r][:,1],False,300,1000)
mid=lambda p,n:sum(p.ST[n])/2
for p,n,ss in((EN,'新宿',(-1,1)),(EN,'八王子',(-1,1)),(EN,'甲府',(-1,1)),(EN,'上諏訪',(-1,1)),(EN,'塩尻',(-1,)),(EN,'松本',(1,)),(EN,'長野',(-1,)),(W_,'中津川',(-1,1)),(W_,'塩尻W',(1,)),(U,'大宮',(-1,1)),(U,'小山',(-1,1)),(U,'宇都宮',(-1,1)),(U,'日光',(-1,)),(K,'高崎',(-1,1)),(K,'軽井沢',(-1,1))):
    for sg in ss: des(f'{n}{"→" if sg>0 else "←"}',p.l,p.y,p.d,mid(p,n),sg,86,900 if n in('長野','松本','塩尻','塩尻W') else 600)
des('名古屋→諏訪',W_.l,W_.y,W_.d,W_.L,-1,40,900);des('長野→メインランド',L.l,L.y,L.d,0,1,6,900);des('東京→宇都宮線',U.l,U.y,U.d,0,1,56,900);des('東京→中央線',EN.l,EN.y,EN.d,0,1,40,460)
for ri,z_,ss in [(0,z,(-1,1)) for z in SH[0][3] if z['n'] in('静岡','名古屋','京都')]+[(1,z,ss) for z,ss in((SH[1][3][0],(-1,1)),(SH[1][3][1],(-1,1)))]+[(2,z,(-1,1)) for z in SH[2][3][:2]]+[(2,SH[2][3][-1],(-1,))]:
    l,d,y=SH[ri][:3];
    for sg in ss: des(f'新幹線 {z_["n"]}{"→" if sg>0 else "←"}',l,y,d,(z_['a']+z_['b'])/2,sg,150,1500 if z_['n']=='長野' else 900)
des('新幹線 東京→大宮',SH[1][0],SH[1][2],SH[1][1],0,1,10,900)
json.dump(dict(remove=REM,add=ADD),open('/home/claude/yk/xov.json','w'),ensure_ascii=False);print('足す',len(ADD),'外す',len(REM))
