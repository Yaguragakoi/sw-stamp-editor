# 道路のメッシュ：路面・区画線・高欄・橋脚・法面・トンネル・IC・踏切・明石海峡大橋・淡路のループ
from fin import *
import geo,collections
from dem import center
E,IC,RO,RM,LO,AK=pickle.load(open('net.pkl','rb'));ALL=[E]+RO+RM+[LO];XP=[E,RM[0]]
class _GL(dict):
    def __missing__(s,k):
        if '_m' not in _GL.__dict__:
            import importlib.util as u;sp=u.spec_from_file_location('gl_','/home/claude/town/glyphs.py');M=u.module_from_spec(sp);sp.loader.exec_module(M);_GL._m=M
        s[k]=_GL._m.text(k);return s[k]
GL2=_GL({k:np.array(v).reshape(-1,3,2) for k,v in json.load(open('glyph2.json')).items()})
AS=(74,76,80);AS2=(82,83,86);WHT=(236,236,230);YEL=(226,190,70);CON=(176,174,168);CON2=(150,149,144);GRS=(112,134,84);STEEL=(150,156,162);GRN=(18,104,70);BRG=(92,128,122)
class Soup2:
    def __init__(s): s.V=[];s.VC=[];s.P=[];s.L=[]
    def tri(s,a,b,c,col,want,vis=True,hit=False):
        t=np.array([a,b,c],float);n=np.cross(t[2]-t[0],t[1]-t[0]);w=n@np.asarray(want,float)
        if n@n<1e-10: return
        if w<0: t=t[[0,2,1]]
        if vis: s.V.append(t);s.VC.append(col)
        if hit: s.P.append(t)
    def q(s,a,b,c,d,col,want,vis=True,hit=False): s.tri(a,b,c,col,want,vis,hit);s.tri(a,c,d,col,want,vis,hit)
    def box(s,c,ax,az,hx,hz,y0,y1,col,hit=True,top=None,vis=True):
        """c:(x,z) 中心、ax・az:水平の単位ベクトル"""
        P=lambda i,j,y:(c[0]+ax[0]*hx*i+az[0]*hz*j,y,c[1]+ax[1]*hx*i+az[1]*hz*j)
        for i in(1,-1): s.q(P(i,-1,y0),P(i,1,y0),P(i,1,y1),P(i,-1,y1),col,(ax[0]*i,0,ax[1]*i),vis,hit);s.q(P(-1,i,y0),P(1,i,y0),P(1,i,y1),P(-1,i,y1),col,(az[0]*i,0,az[1]*i),vis,hit)
        s.q(P(-1,-1,y1),P(1,-1,y1),P(1,1,y1),P(-1,1,y1),top or col,(0,1,0),vis,hit);s.q(P(-1,-1,y0),P(1,-1,y0),P(1,1,y0),P(-1,1,y0),col,(0,-1,0),vis,hit)
    def beam(s,a,b,w,col,hit=False,h=None):
        S=geo.Soup();geo.beam(S,a,b,w,col,h)
        for t in S.P: s.V.append(np.array(t));s.VC.append(col);hit and s.P.append(np.array(t))
    def text(s,t,p,n,H,col,mx=1e9):
        g=GL2[t];W=np.ptp(g[:,:,0])*H;k=min(1,mx/W);n=np.asarray(n,float);r=np.array([-n[2],0,n[0]]);c=(g[:,:,0].min()+g[:,:,0].max())/2
        for t3 in g: s.tri(*[np.asarray(p)+r*(a-c)*H*k+[0,b*H,0] for a,b in t3],col,n)
S_=Soup2()
MR=cKDTree(mid[:,[0,2]])
def width(p,q):
    if p.kind=='exp': return 4+5*np.clip(np.minimum(np.asarray(q),1e9 if '中央' not in p.name else p.L-np.asarray(q))/45,0,1)
    if p.kind=='ramp': return np.interp(q,p.d,p.w)
    return np.full(np.shape(q),float(p.W))
def pick(p,mx=12.):
    """直線はあらく、曲線はこまかく"""
    I=[0];th=np.unwrap(np.arctan2(p.t[:,1],p.t[:,0]));n=len(p.d);k=1
    keep=set()
    for a,b in [(g[0]-g[2],g[0]+g[2]) for g in p.gap]+[(a-3,b+3) for a,b,*_ in p.xr]+[(a,b) for a,b,_ in p.tun]:
        for q in(a,b): keep.add(int(np.clip(np.searchsorted(p.d,q),0,n-1)))
    for j in JO.get(id(p),[]):
        for u in np.arange(0,34,4.): keep.add(int(np.clip(np.searchsorted(p.d,p.L-u if j['e'] else u),0,n-1)))
    while I[-1]<n-1:
        i=I[-1];j=i+1
        while j+1<n and j not in keep and p.d[j+1]-p.d[i]<=mx and abs(th[j+1]-th[i])<.05 and np.abs(p.y[i:j+2]-np.interp(p.d[i:j+2],[p.d[i],p.d[j+1]],[p.y[i],p.y[j+1]])).max()<.03: j+=1
        I.append(j)
    return I
# ---- 継ぎ目：枝道の端を、つなぐ相手の路面の縁でぴったり切り、高さと傾きを合わせる ----
JO={}
def ss_(x): x=min(1.,max(0.,x));return x*x*(3-2*x)
class Host:
    def __init__(s,o): s.o=o;s.q=np.arange(0,o.L,.25);s.P=o.at(s.q);s.N=o.at(s.q,1.)-s.P;s.T=cKDTree(s.P)
    def pr(s,a): i=int(s.T.query(a)[1]);dq=(a-s.P[i])@np.array([s.N[i][1],-s.N[i][0]]);return float(np.clip(s.q[i]+dq,0,s.o.L)),float((a-s.P[i])@s.N[i])
_H={}
def host(o):
    if id(o) not in _H: _H[id(o)]=Host(o)
    return _H[id(o)]
def prep_joints():
    for p in RO+RM:
        L_=[]
        if p.kind=='ramp': r=next((r for r in RO if r.ic==p.ic),None);L_=[(r,1)] if r else []
        else: L_=([(p.join[0],1)] if getattr(p,'join',None) else [])+([(p.join0[0],0)] if getattr(p,'join0',None) else [])
        for o,e in L_:
            h=host(o);W=float(p.w[-1]) if p.kind=='ramp' else p.W;f=lambda k:p.L-k if e else k;sd=1 if h.pr(p.at(f(16.)))[1]>0 else -1;V=np.linspace(-W,W,7);C=[]
            for v in V:
                c=0.
                for k in np.arange(0,30,.1):
                    if h.pr(p.at(f(k),v))[1]*sd>=o.W-.3: c=k;break
                C.append(f(c))
            JO.setdefault(id(p),[]).append(dict(h=h,o=o,e=e,sd=sd,V=V,C=np.array(C),W=W));q0,q1=sorted(h.pr(p.at(C[k],V[k]))[0] for k in(0,-1));rf=6.5
            o.gap.append(((q0+q1)/2,sd,(q1-q0)/2+rf+.5));o.__dict__.setdefault('open',[]).append((q0-rf*.75,q1+rf*.75,sd))
def P3(p,q,v,dy=0.):
    J=JO.get(id(p))
    if J:
        for j in J:
            c=float(np.interp(v,j['V'],j['C']));q=min(q,c) if j['e'] else max(q,c)
        a=p.at(q,v);y=float(p.h(q))
        for j in J:
            if abs(q-(p.L if j['e'] else 0))>40: continue
            qh,l=j['h'].pr(a);w=1-ss_(max(0.,l*j['sd']-j['o'].W)/18.)
            if w>0: y=y*(1-w)+w*float(j['o'].h(qh))
        return np.array([a[0],y+dy,a[1]])
    a=p.at(q,v);return np.array([a[0],float(p.h(q))+dy,a[1]])
def corners():
    """継ぎ目の角を丸め、停止線を引く"""
    n=0
    for p in RO+RM:
        for j in JO.get(id(p),[]):
            o,h,sd,W=j['o'],j['h'],j['sd'],j['W'];ins=-1 if j['e'] else 1
            for v in(-W,W):
                c=float(np.interp(v,j['V'],j['C']));C=P3(p,c,v);qc,_=h.pr(C[[0,2]]);q_,_=h.pr(p.at(c,0.));s=1 if qc>q_ else -1;rf=min(6.5,(o.L-qc-1 if s>0 else qc-1))
                if rf<2: continue
                A=p.at(c+ins*rf,v);B=o.at(qc+s*rf,sd*(o.W-.12));T=np.linspace(0,1,7);X=[(1-t)**2*A+2*t*(1-t)*C[[0,2]]+t*t*B for t in T]
                if MR.query(np.array(X))[0].min()<3.2: continue
                Y=[]
                for t,x in zip(T,X):
                    qh,l=h.pr(x);w=1-ss_(max(0.,l*sd-o.W)/18.);qp=c+ins*rf*(1-t)**2;Y.append(float(p.h(qp))*(1-w)+w*float(o.h(qh)))
                X=[np.array([x[0],y,x[1]]) for x,y in zip(X,Y)];g=[min(float(G(x[[0,2]])[0]),x[1])-.7 for x in X];n+=1
                for a,b,ga,gb in zip(X[:-1],X[1:],g[:-1],g[1:]):
                    S_.tri(C,a,b,AS,(0,1,0),hit=True);w_=(a+b)/2-C;S_.q(a,b,(b[0],gb,b[2]),(a[0],ga,a[2]),CON2,(w_[0],0,w_[2]),hit=True)
                for a,b in zip(X[:-1],X[1:]):   # 角の白線
                    ua,ub=[(C-k)/max(np.hypot(*(C-k)[[0,2]]),.3) for k in(a,b)];l=lambda k,u,e:np.array([k[0]+u[0]*e,k[1]+.035,k[2]+u[2]*e]);S_.q(l(a,ua,.48),l(b,ub,.48),l(b,ub,.62),l(a,ua,.62),WHT,(0,1,0))
            # 停止線：相手の道へ出ていく側の車線
            if p.kind=='ramp' and p.sd*p.di>0: continue
            q0=float(j['C'].min() if j['e'] else j['C'].max())+ins*2.2;v0,v1=((.2,W-.6) if j['e'] else (-W+.6,-.2)) if p.kind!='ramp' else (-W+.7,W-.7)
            S_.q(P3(p,q0-.2,v0,.036),P3(p,q0+.2,v0,.036),P3(p,q0+.2,v1,.036),P3(p,q0-.2,v1,.036),WHT,(0,1,0))
    print('角',n)
EXs=[e for e in json.load(open('/home/claude/coast2/exits.json'))+json.load(open('/home/claude/shin/exits_shin.json'))]
def yards(r):
    """広場のない駅：駅舎の口から道の端までを小さな駅前広場にする"""
    if r.name=='小牧JCT連絡路': return
    r.yd=[0.,0.]
    for e_,Y in((0,r.y0),(-1,getattr(r,'y1',None))):
        if Y is None: continue
        e=min(EXs,key=lambda e:np.hypot(e['p'][0]-r.l[e_][0],e['p'][2]-r.l[e_][1]));p=np.array([e['p'][0],e['p'][2]]);D_=np.hypot(*(p-r.l[e_]))
        if D_>6.5 or abs(e['p'][1]-Y)>.6: continue
        o=np.array(e['o']);o=o/np.hypot(*o);d=np.array([o[1],-o[0]]);dep=13. if r.L>60 else 7.;W=lambda u,v:p+d*u+o*v;U=[]
        for sg in(-1,1):   # 横へ広げられる幅
            best=5.
            for u in np.arange(5.,13.1,.5):
                q=np.array([W(sg*u,v) for v in np.linspace(1.2,dep,5)])
                if G(q).max()>Y+.05 or MR.query(q)[0].min()<4.6 or any(inother(r,x,Y) for x in q): break
                best=u
            U.append(best)
        u0,u1=-U[0],U[1];K=[W(u0,-.4),W(u1,-.4),W(u1,dep),W(u0,dep)];V3=lambda a,h=0.:(a[0],Y+h,a[1]);y_=-.012
        r.yd[0 if e_==0 else 1]=dep-4.2;OUT_.append((r,p,o,d,dep,u0,u1,Y))
        S_.q(V3(W(u0,2.6),y_),V3(W(u1,2.6),y_),V3(W(u1,dep),y_),V3(W(u0,dep),y_),AS,(0,1,0),hit=True)
        S_.q(V3(W(u0,-.4),.0),V3(W(u1,-.4),.0),V3(W(u1,2.6),.0),V3(W(u0,2.6),.0),(168,166,158),(0,1,0),hit=True)
        for a,b,n in((K[0],K[1],-o),(K[1],K[2],d),(K[2],K[3],o),(K[3],K[0],-d)):
            for f0,f1 in((0,.5),(.5,1)):
                x,y=a+(b-a)*f0,a+(b-a)*f1;g=[min(float(G(z)[0]),Y)-.8 for z in(x,y)];S_.q(V3(x),V3(y),(y[0],g[1],y[1]),(x[0],g[0],x[1]),CON2,(n[0],0,n[1]),hit=True)
        for sg,ue in((-1,u0),(1,u1)):   # 両わき：低い縁石、花壇、街灯
            if abs(ue)<6.4: continue
            
            for v_ in np.arange(2.8,dep-.3,.75):
                c=W(ue-sg*.25,v_)
                if np.hypot(*(r.l-c).T).min()>r.W+1.1: S_.box(c,o,d,.375,.2,Y-.1,Y+.3,CON,top=(196,194,188))
            c=W(ue-sg*1.6,1.1);S_.box(c,d,o,1.0,.55,Y,Y+.5,(140,112,92),top=(96,124,70))
            c=W(ue-sg*.5,2.);S_.box(c,d,o,.07,.07,Y,Y+4.8,(96,100,106),False);S_.box(W(ue-sg*.9,2.),d,o,.5,.12,Y+4.8,Y+4.95,(70,74,80),False);S_.L.append((c[0],Y+4.6,c[1],9,(7,6.6,5.4)))
        if u1>8:   # バス停
            c=W(u1-3.2,2.2);S_.box(c,d,o,.05,.05,Y,Y+2.4,(120,124,130),False);S_.box(c,d,o,.32,.05,Y+1.9,Y+2.5,(40,110,190),False)
        YARD.append((e['name'],round(u0,1),round(u1,1),dep))
YARD=[];OUT_=[]
def yardedge():   # 外側の縁石（道の口はあける）
    for r,p,o,d,dep,u0,u1,Y in OUT_:
        for u in np.arange(u0,u1-.4,.75):
            c=p+d*(u+.375)+o*(dep-.2)
            if np.hypot(*(r.l-c).T).min()<r.W+1.1: continue
            S_.box(c,d,o,.375,.2,Y-.1,Y+.3,CON,top=(196,194,188))
def deadend(p,q,sg):
    """行き止まり：車止めと赤白の板"""
    i=int(np.clip(np.searchsorted(p.d,q),1,len(p.d)-1));t=p.t[i]*sg;n=np.array([-t[1],t[0]]);y=float(p.h(q));c=p.at(q)-t*.6
    S_.box(c,t,n,.25,p.W,y-.4,y+.8,CON,top=(196,194,188));a=p.at(q,-p.W);b=p.at(q,p.W);g=min(float(G(np.array([a,b,p.at(q)])).min()),y)-1.;S_.q((a[0],y,a[1]),(b[0],y,b[1]),(b[0],g,b[1]),(a[0],g,a[1]),CON2,(t[0],0,t[1]),hit=True)
    for k in range(8): v=-p.W+p.W/8*(2*k+1);S_.box(c-t*.0+n*v,t,n,.3,p.W/8,y+.85,y+1.25,(206,56,44) if k%2 else (238,238,234),False)
    for v in(-p.W*.6,p.W*.6): S_.box(c+n*v,t,n,.08,.08,y+.8,y+1.3,STEEL,False);S_.L.append((*np.insert(c+n*v,1,y+1.5),4,(12,2,1)))
PTS=collections.defaultdict(list);TUB=[]
def others(p): return [(o,cKDTree(o.at(np.arange(0,o.L,2.)))) for o in ALL if o is not p]
def line(p,a,b,v,w,col,dash=None,dy=.035):
    q=a
    while q<b-.2:
        e=min(b,q+(dash[0] if dash else 6.));
        for u0,u1 in ((q,e),) if e-q<6.1 else ((q,(q+e)/2),((q+e)/2,e)): S_.q(P3(p,u0,v-w/2,dy),P3(p,u1,v-w/2,dy),P3(p,u1,v+w/2,dy),P3(p,u0,v+w/2,dy),col,(0,1,0))
        q=e+(dash[1] if dash else 0)
_AP=np.concatenate([np.c_[o.at(np.arange(0,o.L,1.)),o.h(np.arange(0,o.L,1.)),np.full(len(np.arange(0,o.L,1.)),float(o.W)),np.full(len(np.arange(0,o.L,1.)),i)] for i,o in enumerate(ALL)]);_AK=cKDTree(_AP[:,:2])
def inother(p,c,y):
    """別の道の路面の中か（そこに高欄や壁を立てない）"""
    me=next(i for i,o in enumerate(ALL) if o is p)
    for i in _AK.query_ball_point(c,9.):
        q=_AP[i]
        if q[4]!=me and np.hypot(*(q[:2]-c))<q[3]-.15 and abs(q[2]-y)<2.8: return True
    return False
def edge(p,a,b,s):
    u=a
    for c,sd,h in sorted(p.gap):
        if sd!=s or c+h<a or c-h>b: continue
        line(p,u,max(u,c-h),s*8.05,.2,WHT);line(p,max(u,c-h),c+h,s*8.05,.4,WHT,(3.5,3.5));u=max(u,c+h)
    line(p,u,b,s*8.05,.2,WHT)
def ribbon(p):
    I=pick(p);K=p.kind;d=p.d;y=p.y;SU=[(a,b) for a,b in SPAN] if p is ALL[0] else list(getattr(p,'noq',[]))
    w=width(p,d);g=p.gc;tunnel=lambda q:any(a-.5<=q<=b+.5 for a,b,_ in p.tun);cross=lambda q:any(a-3.2<=q<=b+3.2 for a,b,*_ in p.xr)
    Th={'exp':1.5,'loc':1.0,'ramp':1.0,'loop':1.1}[K];el=[]
    for i,j in zip(I[:-1],I[1:]):
        qm=(d[i]+d[j])/2;gm=min(g[i:j+1].min(),float(G(p.at(qm))[0]));wm=float(width(p,qm));gs=min(float(G(p.at(qm,wm))[0]),float(G(p.at(qm,-wm))[0]));el.append(bool((y[i]+y[j])/2-gm>3.3 and (y[i]+y[j])/2-max(gs,gm)>2.4) and not tunnel(qm) and not cross(qm))
    for k in range(1,len(el)-1):
        if el[k-1]==el[k+1]!=el[k] and not cross((d[I[k]]+d[I[k+1]])/2) and not tunnel((d[I[k]]+d[I[k+1]])/2): el[k]=el[k-1]
    prev={1:False,-1:False}
    def gap(q,s): return any(abs(q-c)<h and sd==s for c,sd,h in p.gap)
    def bar(i,j,s,q,wi,wj,cap):
        a,b=d[i],d[j];h=.85 if K=='exp' else .8;t=.3;A=lambda qq,ww,o,z:P3(p,qq,s*(ww-o),z);n=p.n[i]*s;n3=(n[0],0,n[1])
        S_.q(A(a,wi,t,0),A(b,wj,t,0),A(b,wj,t,h),A(a,wi,t,h),CON,(-n[0],0,-n[1]),hit=True);S_.q(A(a,wi,0,-.3),A(b,wj,0,-.3),A(b,wj,0,h),A(a,wi,0,h),CON,n3,hit=True);S_.q(A(a,wi,0,h),A(b,wj,0,h),A(b,wj,t,h),A(a,wi,t,h),(196,194,188),(0,1,0),hit=True)
        for qq,ww,sg,c in((a,wi,-1,cap[0]),(b,wj,1,cap[1])):
            if c: tt=p.t[i]*sg;S_.q(A(qq,ww,0,-.1),A(qq,ww,t,-.1),A(qq,ww,t,h),A(qq,ww,0,h),CON,(tt[0],0,tt[1]),hit=True)
    B={}
    for s in(1,-1):
        for k,(i,j) in enumerate(zip(I[:-1],I[1:])):
            qm=(d[i]+d[j])/2;wm=float(width(p,qm));ge=float(G(p.at(qm,s*(wm+.6)))[0]);hh=float(p.h(qm))-ge;on=False
            if K=='exp': on=not gap(qm,s) and qm>25
            elif K=='loc': on=(el[k] or hh>2.0) and not gap(qm,s) and not cross(qm) and max(6,getattr(p,'yd',(0,0))[0])<qm<p.L-getattr(p,'yd',(0,0))[1]+.01 and not (p.end is not None and qm>p.L-4)
            elif K=='loop': on=8<qm<p.L-8
            else:
                inner=s==(-p.sd if True else 0)
                # ランプの内側（本線の側）：v の小さい側
                E=XP[p.xi];m=cKDTree(E.l[::1]);a_=p.at(qm);near=E.l[m.query(a_)[1]];sv=1 if (p.at(qm,1.)-a_)@(near-a_)>0 else -1
                sep=float(np.interp(qm,d,p.sep));on=(s!=sv or sep>1.0) and qm<p.L-9 and not (s==sv and qm<30)
            if tunnel(qm): on=False
            if on and K=='loc' and getattr(p,'yd',None) and any(p_[0] is p and p_[5]-.2<(p.at(qm,s*wm)-p_[1])@p_[3]<p_[6]+.2 and -.5<(p.at(qm,s*wm)-p_[1])@p_[2]<p_[4]-.3 for p_ in OUT_): on=False   # 小さな駅前広場の中
            if K=='loc' and p.join and qm>p.L-width(p.join[0],0)-1.2: on=False
            if K=='loc' and getattr(p,'join0',None) and qm<width(p.join0[0],0)+1.2: on=False   # つなぐ相手の路面の中
            if on and K in('loc','loop') and any(inother(p,p.at(u_,s*(float(width(p,u_))-.15)),float(p.h(u_))) for u_ in(d[i],qm,d[j])): on=False
            B[s,k]=on
    for k,(i,j) in enumerate(zip(I[:-1],I[1:])):
        a,b=d[i],d[j];wi,wj=float(w[i]),float(w[j]);qm=(a+b)/2;R=lambda q,v,z=0.:P3(p,q,v,z);sus=any(u<qm<v for u,v in SU)
        PTS[p.name]+=[p.at(qm,v) for v in np.arange(-wi,wi+.1,2.)]
        S_.q(R(a,-wi),R(b,-wj),R(b,wj),R(a,wi),AS2 if el[k] and K!='loc' else AS,(0,1,0),hit=True)
        ey=el[k]
        if ey:
            S_.q(R(a,-wi+.3,-Th),R(b,-wj+.3,-Th),R(b,wj-.3,-Th),R(a,wi-.3,-Th),CON2 if not sus else BRG,(0,-1,0),hit=True)
        for s in(1,-1):
            n=p.n[i]*s;n3=(n[0],0,n[1])
            if ey: S_.q(R(a,s*wi,.0),R(b,s*wj,.0),R(b,s*(wj-.3),-Th),R(a,s*(wi-.3),-Th),CON if not sus else BRG,(n[0],-.1,n[1]),hit=True)
            elif not(K=='loc' and (p.join and qm>p.L-5. or getattr(p,'join0',None) and qm<5. or inother(p,p.at(qm,s*wi),float(p.h(qm))))):
                ga,gb=[float(G(p.at(q,s*(ww+.3)))[0]) for q,ww in((a,wi),(b,wj))];ya,yb=float(p.h(a)),float(p.h(b));hh=max(ya-ga,yb-gb);gp=gap(qm,s)
                rl=MR.query(p.at(qm,s*(wi+2)))[0]<5.5 or cross(qm)
                if tunnel(qm): S_.q(R(a,s*wi),R(b,s*wj),R(b,s*wj,-.6),R(a,s*wi,-.6),CON2,n3);
                elif rl and hh<2.2: S_.q(R(a,s*wi),R(b,s*wj),R(b,s*wj,-.45),R(a,s*wi,-.45),CON2,n3,hit=True)
                elif .3<hh<=2.4 and not gp:
                    o=[1.5*max(.3,ya-ga)+.3,1.5*max(.3,yb-gb)+.3];pa,pb=p.at(a,s*(wi+o[0])),p.at(b,s*(wj+o[1]));g2=[float(G(pa)[0]),float(G(pb)[0])]
                    if max(ya-g2[0],yb-g2[1])<4.2: S_.q(R(a,s*wi,-.02),R(b,s*wj,-.02),(pb[0],min(g2[1]-.25,yb),pb[1]),(pa[0],min(g2[0]-.25,ya),pa[1]),GRS,(n[0],1.2,n[1]),hit=True)
                    else: S_.q(R(a,s*wi),R(b,s*wj),(R(b,s*wj)[0],gb-.8,R(b,s*wj)[2]),(R(a,s*wi)[0],ga-.8,R(a,s*wi)[2]),CON2,n3,hit=True)
                else: S_.q(R(a,s*wi),R(b,s*wj),(R(b,s*wj)[0],min(gb,yb)-.7,R(b,s*wj)[2]),(R(a,s*wi)[0],min(ga,ya)-.7,R(a,s*wi)[2]),CON2,n3,hit=True)
            if B[s,k]: bar(i,j,s,qm,wi,wj,(k==0 or not B[s,k-1],k==len(I)-2 or not B[s,k+1]))
        # 高架の端のふた
        for kk,q,sg,ww in((k-1,a,-1,wi),(k+1,b,1,wj)):
            if ey and (kk<0 or kk>=len(el) or not el[kk]): t=p.t[i]*sg;S_.q(R(q,-ww,0),R(q,ww,0),R(q,ww-.3,-Th),R(q,-ww+.3,-Th),CON2,(t[0],0,t[1]),hit=True);gg=min(float(G(p.at(q))[0]),float(p.h(q)));S_.q(R(q,-ww,0),R(q,ww,0),(R(q,ww)[0],gg-1,R(q,ww)[2]),(R(q,-ww)[0],gg-1,R(q,-ww)[2]),CON2,(-t[0],0,-t[1]),hit=False);S_.q(R(q,-ww,-Th),R(q,ww,-Th),(R(q,ww)[0],gg-1,R(q,ww)[2]),(R(q,-ww)[0],gg-1,R(q,-ww)[2]),CON2,(t[0],0,t[1]),hit=True)
        if K=='exp' and 60<qm<p.L-(60 if '中央' in p.name else 10):
            for s in(1,-1): t=p.n[i]*s;S_.q(R(a,s*.3),R(b,s*.3),R(b,s*.12,.85),R(a,s*.12,.85),CON,(t[0],.2,t[1]),hit=True)
            S_.q(R(a,-.12,.85),R(b,-.12,.85),R(b,.12,.85),R(a,.12,.85),(196,194,188),(0,1,0),hit=True)
    # 区画線
    if K=='exp':
        for s in(1,-1): _z=48 if '中央' in p.name else 0;edge(p,48,p.L-_z,s);line(p,58,p.L-6-_z,s*.75,.18,WHT);line(p,60,p.L-6-_z,s*4.4,.16,WHT,(6,9))
        for s in(1,-1): line(p,2,46,s*3.4,.2,WHT)
    elif K=='loc':
        X=[(a-3.4,b+3.4) for a,b,*_ in p.xr];yd=getattr(p,'yd',(0,0));cuts=sorted([yd[0]]+[q for x in X for q in x]+[p.L-max(4.5,yd[1])]);
        for a,b in zip(cuts[::2],cuts[1::2]):
            for s in(1,-1):
                u=a
                for g0,g1,_ in sorted(g for g in getattr(p,'open',[]) if g[2]==s and g[1]>a and g[0]<b): line(p,u,max(u,g0),s*3.45,.14,WHT);u=max(u,g1)
                line(p,u,b,s*3.45,.14,WHT)
            line(p,a+3,b-3,0,.14,WHT,(5,5))
        for a,b,yy in p.xr:   # 踏切：停止線・警標
            for q,sg in((a-3.6,-1),(b+3.6,1)):
                if not 2<q<p.L-2: continue
                S_.q(P3(p,q-.22,-3.4 if sg<0 else 0.1,.035),P3(p,q+.22,-3.4 if sg<0 else .1,.035),P3(p,q+.22,-.1 if sg<0 else 3.4,.035),P3(p,q-.22,-.1 if sg<0 else 3.4,.035),WHT,(0,1,0))
                if MR.query(p.at(q+sg*-1.,(1 if sg<0 else -1)*4.75))[0]<2.7: continue   # 斜めの踏切で線路に近すぎる所には立てない
                s=1 if sg<0 else -1;c=P3(p,q+sg*-1.,s*4.75);t=p.t[np.searchsorted(d,q)-1];nn=p.n[np.searchsorted(d,q)-1];g0=float(G(c[[0,2]])[0]);c[1]=max(c[1],g0)
                S_.box(c[[0,2]],t,nn,.08,.08,min(g0,c[1])-.6,c[1]+3.4,(60,62,66),True)
                for u,col in((.9,(228,196,60)),(-.9,(228,196,60))): S_.beam(c+[nn[0]*-.55,2.9-u*.35,nn[1]*-.55],c+[nn[0]*.55,2.9+u*.35,nn[1]*.55],.16,col)
                for z in(2.0,): 
                    for o in(-.35,.35): S_.box(c[[0,2]]+nn*o+t*sg*.1,t,nn,.08,.16,c[1]+z,c[1]+z+.32,(180,40,36),False)
                for z in range(5): S_.beam(c+[-nn[0]*0,1.0+z*.0,0]*np.array([1,1,1])+np.array([-nn[0]*0,z*.9,0]),c+np.array([0,1.0+(z+1)*.9,0]),.09,(228,196,60) if z%2 else (40,42,46))
    elif K=='ramp':
        for s in(1,-1): line(p,34,p.L-1,s*2.1,.16,WHT)
    else:
        for s in(1,-1): line(p,1,p.L-1,s*3.7,.18,WHT)
    # 橋脚
    O=others(p);q=None;run=[]
    for k,(i,j) in enumerate(zip(I[:-1],I[1:])):
        if el[k]: run.append((d[i],d[j]))
    M=[]
    for a,b in run:
        if M and abs(M[-1][1]-a)<.01: M[-1][1]=b
        else: M.append([a,b])
    def okp(q):
        if any(u-1<q<v+1 for u,v in SU): return False
        for v in((-4.4,4.4) if K=='exp' else (0,)):
            c=p.at(q,v)
            if MR.query(c)[0]<4.6: return False
            for o,T in O:
                e,ix=T.query(c)
                if e<width(o,min(o.L,ix*2.))+1.6 and float(o.h(ix*2.))<float(p.h(q))-2.5: return False
        return True
    for a,b in M:
        n=max(1,round((b-a)/26));last=None
        for m in range(n+1):
            q0=np.clip(a+(b-a)*m/n,a+1.2,b-1.2)
            q=next((q0+u for u in(0,2,-2,4,-4,6,-6,8,-8,10,-10,12,-12) if a<q0+u<b and okp(q0+u)),None)
            if q is None or (last is not None and q-last<9): continue
            last=q;t=np.array([np.interp(q,d,p.t[:,0]),np.interp(q,d,p.t[:,1])]);t/=np.hypot(*t);nn=np.array([-t[1],t[0]]);yy=float(p.h(q))-Th;c=p.at(q);ww=float(width(p,q));bh=min(1.3,max(.5,(yy-float(G(c)[0]))*.25))
            if yy-float(G(c)[0])<1.2: continue
            S_.box(c,t,nn,.75,ww-.6,yy-bh,yy,CON2)
            for v in((-4.4,4.4) if K=='exp' else (0,)): cc=p.at(q,v);S_.box(cc,t,nn,.8,.9 if K=='exp' else .85,float(G(cc)[0])-1.8,yy-bh,CON2)
    # トンネル
    for a,b,dep in p.tun:
        a,b=max(0,a-1.5),min(p.L,b+1.5);n=max(2,int((b-a)/6)+1);Q=np.linspace(a,b,n);wt=lambda q:float(width(p,q))+.75
        pf=lambda q,o,z:[P3(p,q,s*v,h) for s,v,h in ((-1,wt(q)+o,-.5),(-1,wt(q)+o,4.3+z*.4),(-1,wt(q)-1.7+o*.5,6.0+z),(1,wt(q)-1.7+o*.5,6.0+z),(1,wt(q)+o,4.3+z*.4),(1,wt(q)+o,-.5))]
        for q0,q1 in zip(Q[:-1],Q[1:]):
            A,Bb=pf(q0,0,0),pf(q1,0,0);A2,B2=pf(q0,.4,.4),pf(q1,.4,.4);c=(P3(p,q0,0,2.5)+P3(p,q1,0,2.5))/2;TUB.append((p,q0,q1))
            for s in(1,-1): S_.q(P3(p,q0,s*(wt(q0)-.8),-.03),P3(p,q1,s*(wt(q1)-.8),-.03),P3(p,q1,s*(wt(q1)+.2),-.03),P3(p,q0,s*(wt(q0)+.2),-.03),(150,148,142),(0,1,0),hit=True)   # 路肩（壁とのすき間）
            for k in range(5):
                m=(A[k]+Bb[k+1])/2;S_.q(A[k],Bb[k],Bb[k+1],A[k+1],((172,170,162),(158,156,148),(146,144,137),(158,156,148),(172,170,162))[k],c-m,hit=True);S_.q(A2[k],B2[k],B2[k+1],A2[k+1],CON2,m-c,hit=True)
        for u in np.arange(a+6,b-3,14.):
            for v in((-.45*wt(u),.45*wt(u)) if K=='exp' else (0,)): x0,x1=P3(p,u-1.4,v,5.93),P3(p,u+1.4,v,5.93);nn=(P3(p,u,v+.22,0)-P3(p,u,v,0));S_.q(x0-nn,x1-nn,x1+nn,x0+nn,(255,246,214),(0,-1,0))
        for q,sg in((a,-1),(b,1)):    # 坑口
            if q<1 or q>p.L-1: continue
            t=np.array([np.interp(q,d,p.t[:,0]),np.interp(q,d,p.t[:,1])])*sg;t3=np.array([t[0],0,t[1]]);J=pf(q,0,0);W2=wt(q)+1.5;gl=min(float(G(p.at(q,v))[0]) for v in(-W2,W2))-float(p.h(q))-1.
            O2=[P3(p,q,-W2,min(-.5,gl)),P3(p,q,-W2,7.4),P3(p,q,-wt(q)+1.7,7.4),P3(p,q,wt(q)-1.7,7.4),P3(p,q,W2,7.4),P3(p,q,W2,min(-.5,gl))]
            for off,want in((0,t3),(-1.1,-t3)):
                D=t3*off
                for k in range(5): S_.q(J[k]+D,J[k+1]+D,O2[k+1]+D,O2[k]+D,(186,184,176),want,hit=True)
            for k in range(5): c=P3(p,q,0,2.5);S_.q(O2[k],O2[k+1],O2[k+1]-t3*1.1,O2[k]-t3*1.1,(170,168,160),(O2[k]+O2[k+1])/2-c,hit=True)
# ---- 明石海峡大橋 ----
mid_=(AK[0]+AK[1])/2;TW=(mid_-150,mid_+150);AN=(TW[0]-112,TW[1]+112);SPAN=[AN]
def bridge():
    p=E;H=lambda q:float(p.h(q));top=46.;V=9.9;sag=lambda q:H(q)+4.2+(top-4.2)*((q-mid_)/150)**2 if TW[0]<=q<=TW[1] else None
    def cab(q):
        if TW[0]<=q<=TW[1]: return sag(q)
        a,b=(AN[0],TW[0]) if q<mid_ else (AN[1],TW[1]);u=(q-a)/(b-a);y0=H(a)+1.2;y1=H(b)+top;return y0+(y1-y0)*u-14*u*(1-u)
    Q=np.unique(np.r_[np.linspace(AN[0],TW[0],12),np.linspace(*TW,31),np.linspace(TW[1],AN[1],12)])
    for s in(1,-1):
        for a,b in zip(Q[:-1],Q[1:]): A=p.at(a,s*V);B=p.at(b,s*V);S_.beam((A[0],cab(a),A[1]),(B[0],cab(b),B[1]),.55,(196,204,200))
        for q in Q[1:-1]:
            if min(abs(q-TW[0]),abs(q-TW[1]))<2: continue
            A=p.at(q,s*V);S_.beam((A[0],H(q)-.6,A[1]),(A[0],cab(q),A[1]),.13,(206,212,208))
    # 補剛トラス
    N=int((AN[1]-AN[0])/8);U=np.linspace(*AN,N+1)
    for k,(a,b) in enumerate(zip(U[:-1],U[1:])):
        for s in(1,-1):
            A0,B0=p.at(a,s*9.2),p.at(b,s*9.2);f=lambda P,q,z:(P[0],H(q)+z,P[1]);S_.beam(f(A0,a,-5.),f(B0,b,-5.),.5,BRG,True);S_.beam(f(A0,a,-1.7),f(B0,b,-1.7),.45,BRG);S_.beam(f(A0,a,-5.),f(A0,a,-1.6),.32,BRG)
            S_.beam(f(A0,a,-5. if k%2 else -1.7),f(B0,b,-1.7 if k%2 else -5.),.32,BRG)
        a1,a2=p.at(a,9.2),p.at(a,-9.2);S_.beam((a1[0],H(a)-5.,a1[1]),(a2[0],H(a)-5.,a2[1]),.35,BRG)
        b2=p.at(b,-9.2 if k%2 else 9.2);a3=a1 if k%2 else a2;S_.beam((a3[0],H(a)-5.,a3[1]),(b2[0],H(b)-5.,b2[1]),.28,BRG)
    for q in TW:   # 主塔
        t=np.array([np.interp(q,p.d,p.t[:,0]),np.interp(q,p.d,p.t[:,1])]);n=np.array([-t[1],t[0]]);y=H(q);c=p.at(q);S_.box(c,t,n,6.5,15.5,-14,2.6,CON,top=(190,188,182))
        for s in(1,-1): cc=p.at(q,s*11.4);S_.box(cc,t,n,1.7,1.35,2.6,y+top+1.6,BRG);S_.box(cc,t,n,1.9,1.5,y+top+1.6,y+top+2.6,(110,146,140));S_.L.append((cc[0],y+top+4.,cc[1],16,(16,2,1)))
        for z0,z1 in((-22 if y>25 else -y+4,-7.5),(9.5,21),(22.5,33.5),(35,44.5)):
            for s in(1,-1): A,B=p.at(q,s*10.6),p.at(q,-s*10.6);S_.beam((A[0],y+z0,A[1]),(B[0],y+z1,B[1]),1.1,BRG)
        for z in(-6.6,8.6,21.7,34.2,45.2): A,B=p.at(q,10.6),p.at(q,-10.6);S_.beam((A[0],y+z,A[1]),(B[0],y+z,B[1]),1.3,BRG,False,1.5)
    for q,sg in((AN[0],-1),(AN[1],1)):   # アンカレイジ
        t=np.array([np.interp(q,p.d,p.t[:,0]),np.interp(q,p.d,p.t[:,1])]);n=np.array([-t[1],t[0]]);y=H(q)
        for s in(1,-1): cc=p.at(q+sg*5,s*11.6);S_.box(cc,t,n,9.,2.4,float(G(cc)[0])-3-(8 if G(cc)[0]<0 else 0),y+2.2,CON,top=(192,190,184))
        cc=p.at(q+sg*5);S_.box(cc,t,n,9.,9.3,float(G(cc)[0])-6,y-5.4,CON)
def sign(p,q,v0,v1,face,lines,y0=5.6,board=(7.4,2.7),post=True):
    """face=±1：+q へ進む車から見えるなら −1"""
    t=np.array([np.interp(q,p.d,p.t[:,0]),np.interp(q,p.d,p.t[:,1])]);n=np.array([-t[1],t[0]]);y=float(p.h(q));vm=(v0+v1)/2;f=t*face
    if post and min(MR.query(p.at(q,v))[0] for v in(v0,v1,vm))<4: return
    for v in((v0,v1) if post else ()): c=p.at(q,v);S_.box(c,t,n,.18,.18,min(y,float(G(c)[0]))-.8 if y-G(c)[0]<3 else y-.8,y+y0+board[1]+.1,STEEL)
    if post:
        for z in(y0+.3,y0+board[1]-.2): a,b=p.at(q,v0),p.at(q,v1);S_.beam((a[0],y+z,a[1]),(b[0],y+z,b[1]),.18,STEEL)
    c=p.at(q,vm)+f*.32;S_.box(c,t,n,.08,board[0]/2,y+y0,y+y0+board[1],GRN,False);c2=c+f*.1
    k=len(lines);
    for i,tx in enumerate(lines): hh=board[1]/k;S_.text(tx,(c2[0],y+y0+board[1]-hh*(i+.5),c2[1]),(f[0],0,f[1]),hh*.62,WHT,board[0]*.9)
def toll(r,name,road):
    q=next((r.L-x for x in(118,124,130,112,138,146,155,165,176,190) if r.L-x>14 and MR.query(r.at(r.L-x))[0]>15 and not any(a-8<r.L-x<b+8 for a,b,_ in r.tun)),r.L-118.);t=np.array([np.interp(q,r.d,r.t[:,0]),np.interp(q,r.d,r.t[:,1])]);n=np.array([-t[1],t[0]]);y=float(r.h(q));c=r.at(q)
    for s in(1,-1):
        cc=r.at(q,s*5.4);g=float(G(cc)[0]);S_.box(cc,t,n,3.4,1.1,min(g,y)-1.2,y+.18,(196,194,188));S_.box(cc,t,n,1.3,.75,y+.18,y+2.5,(226,228,226));S_.box(cc,t,n,1.32,.77,y+1.2,y+2.0,(92,122,142),False)
        for u in(-2.6,2.6): S_.box(r.at(q+u,s*5.4),t,n,.18,.18,y+.18,y+5.,STEEL)
        S_.L.append((*np.insert(r.at(q,s*2.),1,y+4.6),11,(9,8.6,7)))
    S_.box(c,t,n,3.8,7.4,y+5.,y+5.5,(210,214,216),top=(120,130,140));
    for f in(1,-1): cc=c+t*f*3.82;S_.box(cc,t,n,.06,5.2,y+5.55,y+7.1,GRN,False);x=cc+t*f*.1;S_.text(name,(*np.insert(x+n*(2.4*(1 if f<0 else 1)),1,y+6.3),),(t[0]*f,0,t[1]*f),1.0,WHT,4.4);S_.text('料金所',(*np.insert(x-n*2.4,1,y+6.3),),(t[0]*f,0,t[1]*f),.9,WHT,4.2)
def wheel(c):
    """淡路の観覧車（ループの真ん中）"""
    g=float(G(c)[0]);y=g+19.;u=np.array([.6,.8]);w=np.array([-.8,.6]);R=16.;C=lambda a,s,r=R:np.array([c[0]+u[0]*r*math.cos(a)+w[0]*s,y+r*math.sin(a),c[1]+u[1]*r*math.cos(a)+w[1]*s]);n=20;col=[(206,72,62),(230,160,50),(240,214,80),(90,164,96),(70,130,190),(140,100,170)]
    for s in(1.1,-1.1):
        for k in range(n): a,b=2*math.pi*k/n,2*math.pi*(k+1)/n;S_.beam(C(a,s),C(b,s),.28,(232,234,234));S_.beam(C(a,s*.4,1.),C(a,s),.12,(214,218,220))
        for sg in(1,-1): S_.beam((c[0]+u[0]*8*sg+w[0]*s*2.6,g-1,c[1]+u[1]*8*sg+w[1]*s*2.6),(c[0]+w[0]*s*1.7,y,c[1]+w[1]*s*1.7),.7,(224,228,230),True)
    S_.beam(C(0,2.2,0),C(0,-2.2,0),1.3,(200,206,210))
    for k in range(n): a=2*math.pi*k/n;q=C(a,0);S_.box(q[[0,2]],u,w,.75,.75,q[1]-2.1,q[1]-.4,col[k%6],False,top=(240,240,240))
    S_.box(c,u,w,13,5.5,g-2,g+.35,(182,180,172))
if __name__=='__main__':
    prep_joints()
    for r in RO: yards(r)
    exec(open('/home/claude/road/pa.py').read(),globals());parks();pickle.dump(PARK,open('/home/claude/road/park.pkl','wb'))
    for p in ALL: ribbon(p)
    yardedge()
    corners()
    for r in RO:
        if r.ic and not getattr(r,'join',None) and not any(o is not r and min(np.hypot(*(o.l[k]-r.l[-1])) for k in(0,-1))<7 for o in RO): deadend(r,r.L,1)
    bridge();wheel(LO.c)
    nm={'岐阜羽島':'一宮'}
    for c in IC:
        r=c['road']
        if r is None: continue
        N=nm.get(c['n'],c['n']);E=XP[c['x']];w=E.at(c['q'])[0];rd='中央道' if c['x'] else '東名高速' if w>10800 else '名神高速' if w>3600 else '山陽道';c['N']=N
        toll(r,N,rd);sign(E,c['q']-292*c['sc'],.0,10.2,-1,[N,'出口']);sign(E,c['q']+292*c['sc'],-10.2,0.,1,[N,'出口'])
        q=r.L-205
        if q>20: sign(r,q,3.4,7.4,-1,[rd,N],2.2,(4.,2.2))
    E=XP[0];sign(XP[1],90,0,10.2,-1,['中央自動車道'],5.6,(7.4,2.));sign(E,AN[0]-160,0.,10.2,-1,['明石海峡大橋']);sign(E,90,0,10.2,-1,['東名高速'],5.6,(7.4,2.));
    print('小さな駅前',YARD)
    V=np.array(S_.V);C=np.array(S_.VC,np.uint8);P=np.array(S_.P);print('三角形',len(V),'当たり',len(P),'範囲',V.min((0,1)).round(),V.max((0,1)).round(),np.isfinite(V).all())
    pickle.dump(([(p.name,a,b) for p,a,b in TUB],dict(PTS)),open('extra.pkl','wb'))
    od='/home/claude/out_road';os.system('rm -rf '+od);os.makedirs(od+'/meshes/sw_hw');INS={}
    tl=lambda T:np.floor(T.mean(1)[:,[0,2]]/1000).astype(int)
    kv,kp=tl(V),tl(P);TI={(x,y) for x,y in shore.tiles};L=collections.defaultdict(list)
    for x,yy,z,rad,col in S_.L: L[int(x//1000),int(z//1000)].append((x,yy,z,rad,col))
    for k in sorted({tuple(q) for q in np.r_[kv,kp]}):
        X,Y=k[0]+2,k[1]+3;t=f'arid_island_{X}_{Y}'
        if (X,Y) not in TI: print('タイルなし',X,Y,(kv==k).all(1).sum());
        o=np.array([k[0]*1000+500.,0,k[1]*1000+500.]);v=V[(kv==k).all(1)]-o;c=C[(kv==k).all(1)];q=P[(kp==k).all(1)]-o;fs=[]
        for i,s0 in enumerate(range(0,len(v),21840)): f=f'meshes/sw_hw/{t}_h1_{i}.mesh';geo.write_mesh(v[s0:s0+21840],c[s0:s0+21840],od+'/'+f);fs.append(f)
        G_=geo.Soup();G_.P=list(q);G_.C=[(0,0,0)]*len(q);ph=geo.write_phys(G_,f'{od}/meshes/sw_hw/{t}_h1.phys') if len(q) else False
        INS[t]=dict(meshes=[f'\t\t<mesh id="swk_h1_{i}" file_name="{f}">\n\t\t\t<transform/>\n\t\t</mesh>' for i,f in enumerate(fs)],physics_meshes=[f'\t\t<physics_mesh id="swk_h1_ph" file_name="meshes/sw_hw/{t}_h1.phys">\n\t\t\t<transform/>\n\t\t</physics_mesh>'] if ph else [],lights_omni=[f'\t\t<light id="swk_lt{i}" radius="{r}" is_render_halo="true">\n\t\t\t<transform 30="{x-o[0]:.3f}" 31="{yy:.3f}" 32="{z-o[2]:.3f}"/>\n\t\t\t<color x="{co[0]}" y="{co[1]}" z="{co[2]}"/>\n\t\t</light>' for i,(x,yy,z,r,co) in enumerate(L[k])])
    json.dump(INS,open(od+'/insert_road.json','w'),ensure_ascii=False);print('タイル',len(INS))
