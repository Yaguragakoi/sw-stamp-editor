# 新幹線の高架駅：床版・橋脚・ホーム・上屋・高架下の駅舎・階段・駅名。座標は (q=キロ程, v=横, h=レール面から)
import sys;sys.path.insert(0,'/home/claude/shin')
from sgen import *
import geo,shore,os
if not RT: import depot as DP
OUT=sys.argv[1] if len(sys.argv)>1 else '/home/claude/out4'
shore.OUT=OUT.rstrip('/')+'/'
G={k:np.array(v).reshape(-1,3,2) for k,v in json.load(open('/home/claude/shin/glyph.json')).items()}
HM={}
def raster(T,px=2.):
    n=int(1000/px);H=np.full((n,n),np.nan)
    for t in T:
        x0,x1,z0,z1=t[:,0].min(),t[:,0].max(),t[:,2].min(),t[:,2].max();i0,i1=max(0,math.ceil(x0/px-.5)),min(n-1,math.floor(x1/px-.5));j0,j1=max(0,math.ceil(z0/px-.5)),min(n-1,math.floor(z1/px-.5))
        if i1<i0 or j1<j0: continue
        a,b,e=t;D=(b[2]-e[2])*(a[0]-e[0])+(e[0]-b[0])*(a[2]-e[2])
        if abs(D)<1e-6: continue
        x=(np.arange(i0,i1+1)+.5)*px;z=((np.arange(j0,j1+1)+.5)*px)[:,None];l1=((b[2]-e[2])*(x-e[0])+(e[0]-b[0])*(z-e[2]))/D;l2=((e[2]-a[2])*(x-e[0])+(a[0]-e[0])*(z-e[2]))/D;l3=1-l1-l2
        k=(l1>=-1e-5)&(l2>=-1e-5)&(l3>=-1e-5);yy=l1*a[1]+l2*b[1]+l3*e[1];s=H[j0:j1+1,i0:i1+1];u=k&~(s>yy);s[u]=yy[u]
    return H
def ht(x,z):
    k=tile((x,z))
    if k not in HM: HM[k]=raster(np.concatenate([shore.load(q)[0] for q in shore.ref(*k)])+np.array([500.,0,500.]))
    v=HM[k][min(499,int((x%1000)/2)),min(499,int((z%1000)/2))] if 0 else HM[k][min(499,int((z%1000)/2)),min(499,int((x%1000)/2))]
    return -5. if np.isnan(v) else float(v)
CON=(172,172,168);CON2=(150,150,147);DK=(126,126,124);TOPC=(178,176,170);YEL=(232,200,60);WH=(236,236,232);STL=(196,200,204);ROOF=(214,218,222);BLUE=(24,72,150);GL=(92,122,142);DARK=(52,58,66);INT=(206,202,192)
class B:
    def __init__(s,R): s.R=R;s.V=geo.Soup();s.P=geo.Soup()
    def w(s,q,h,v): x,z,_=at(q,v);return (x,s.R+h,z)
    def put(s,L,hit,vis=True):
        for t,c in zip(L.P,L.C):
            p=np.array([s.w(a[0],a[1],a[2]) for a in t])
            if vis: s.V.P.append(p);s.V.C.append(c)
            if hit: s.P.P.append(p);s.P.C.append(c)
    def box(s,q0,q1,v0,v1,h0,h1,c,hit=True,top=None,faces='tbnsew',step=12.,vis=True):
        if hit: s.__dict__.setdefault('O',[]).append((sys._getframe(1).f_lineno,sys._getframe(1).f_code.co_name,q0,q1,v0,v1,h0,h1))
        n=max(1,math.ceil((q1-q0)/step-1e-6));e=np.linspace(q0,q1,n+1);L=geo.Soup()
        for i in range(n):
            f=''.join(k for k in faces if k in 'tbns' or (k=='w' and i==0) or (k=='e' and i==n-1));geo.box(L,e[i],e[i+1],h0,h1,v0,v1,c,f,top)
        s.put(L,hit,vis)
    def quad(s,pts4,c,want,hit=False,vis=True): L=geo.Soup();L.quad(*pts4,c,want);s.put(L,hit,vis)
    def beam(s,a,b,w,c,hit=False,h=None): L=geo.Soup();geo.beam(L,a,b,w,c,h);s.put(L,hit)
    def text(s,t,q,h,v,sv,H,c,mx=1e9):
        """sv=±1：v の向きに面した文字"""
        g=G[t];W=np.ptp(g[:,:,0])*H;k=min(1,mx/W);x,z,_=at(q,v);x2,z2,_=at(q,v+sv);n=np.array([x2-x,0,z2-z]);r=np.array([-n[2],0,n[0]]);cen=(g[:,:,0].min()+g[:,:,0].max())/2
        for t3 in g: s.V.tri(*[np.array([x,s.R+h,z])+r*(a-cen)*H*k+np.array([0,(b)*H,0]) for a,b in t3],c,n)
def holes_grid(b,q0,q1,v0,v1,h0,h1,c,H,top=None,step=12.,hit=True):
    """穴 H=[(qa,qb,va,vb)] をよけて床版を張る（穴の縁は壁になる）"""
    Q=sorted({q0,q1,*[x for a in H for x in a[:2] if q0<x<q1]});X=sorted({v0,v1,*[x for a in H for x in a[2:] if v0<x<v1]})
    ins=lambda q,v:any(a<q<e and f<v<g for a,e,f,g in H)
    for i in range(len(Q)-1):
        for j in range(len(X)-1):
            m=((Q[i]+Q[i+1])/2,(X[j]+X[j+1])/2)
            if ins(*m): continue
            f='tb'
            if j==0 or ins(m[0],(X[j-1]+X[j])/2): f+='s'
            if j==len(X)-2 or ins(m[0],(X[j+1]+X[j+2])/2): f+='n'
            if i==0 or ins((Q[i-1]+Q[i])/2,m[1]): f+='w'
            if i==len(Q)-2 or ins((Q[i+1]+Q[i+2])/2,m[1]): f+='e'
            b.box(Q[i],Q[i+1],X[j],X[j+1],h0,h1,c,hit,top,f,step)
def DEPOT(b):
    """品川の基地：検修庫・詰所・車止め・点検台・照明塔。h はレール面から（東京駅の b を借り、高さだけずらす）"""
    D=DP.YD-b.R;V=lambda k:DP.V0-DP.SP*k;E=DP.QE;X=lambda q0,q1,v0,v1,h0,h1,c,hit=True,**k:b.box(q0,q1,min(v0,v1),max(v0,v1),D+h0,D+h1,c,hit,**k)
    CR=(226,226,220);RF=(120,130,140)
    # 検修庫（線 3・4）
    q0,q1=728.,E+1.2;v0,v1=V(3)+2.75,V(4)-3.6;m=(V(3)+V(4))/2;ea,ri=7.6,9.6
    for v,s in((v0,1),(v1,-1)):
        X(q0,q1,v,v+s*.3,-3,ea,CR);X(q0,q1,v+s*.3,v+s*.36,1.6,2.0,BLUE,False)
        for q in np.arange(q0+4,q1-4,7): X(q,q+4.2,v+s*.3,v+s*.35,3.6,5.6,GL,False);X(q,q+4.2,v-s*.05,v,3.6,5.6,GL,False)
    for q in np.arange(q0,q1+.1,(q1-q0)/11): b.beam((q,D+ea-.2,v0),(q,D+ri-.3,m),.25,(150,156,164));b.beam((q,D+ea-.2,v1),(q,D+ri-.3,m),.25,(150,156,164))
    n_=8;Es=np.linspace(q0-.8,q1+.8,n_+1)
    for i in range(n_):
        p,q=Es[i],Es[i+1]
        for v,s in((v0+.8,1),(v1-.8,-1)): b.quad([(p,D+ea-.1,v),(q,D+ea-.1,v),(q,D+ri,m),(p,D+ri,m)],RF,(0,1,s*.2),True);b.quad([(p,D+ea-.3,v),(q,D+ea-.3,v),(q,D+ri-.2,m),(p,D+ri-.2,m)],(206,208,208),(0,-1,0));b.quad([(p,D+ea-.3,v),(q,D+ea-.3,v),(q,D+ea-.1,v),(p,D+ea-.1,v)],BLUE,(0,0,s))
    for q,s in((q0,-1),(q1,1)):   # 妻：上だけ壁（車両の出入口は開ける）
        for h0,h1,w in((6.4,ea,0),):
            b.box(q-.12,q+.12,v1,v0,D+h0,D+h1,CR)
        b.quad([(q+s*.12,D+ea,v0),(q+s*.12,D+ea,v1),(q+s*.12,D+ri-.2,m),(q+s*.12,D+ri-.2,m)],CR,(s,0,0));b.quad([(q-s*.12,D+ea,v0),(q-s*.12,D+ea,v1),(q-s*.12,D+ri-.2,m),(q-s*.12,D+ri-.2,m)],CR,(-s,0,0))
        if s>0: X(q-.12,q+.12,v0,v1,-3,6.4,CR)
        else:
            for v in(v0-.35,m,v1+.35): X(q-.25,q+.25,v-.35,v+.35,-3,6.4,(200,170,60))
    X(q0+2,q1,m-.75,m+.75,-1,.95,(150,152,150),top=(176,178,174));X(q0+2,q1,m-.77,m+.77,.8,.9,YEL,False)
    for v in(V(3),V(4)):
        for q in np.arange(q0+6,q1-3,12): X(q-1.4,q+1.4,v-.12,v+.12,7.0,7.1,(252,250,236),False)
    x,z_,_=at(q0,m);x2,z2,_=at(q0-1,m);r=np.array([x2-x,0,z2-z_]);rr=np.array([-r[2],0,r[0]]);g=G['新幹線'];c_=(g[:,:,0].min()+g[:,:,0].max())/2
    for t3 in g: b.V.tri(*[np.array([x,DP.YD+ea+.35,z_])+r*.16+rr*(a_-c_)*1.0+np.array([0,b_*1.0,0]) for a_,b_ in t3],BLUE,r)
    # 詰所
    a,c=740.,772.;w0,w1=v1-3.2,v1-11.2
    X(a,c,w0,w1,-3,6.8,CR,top=(170,172,172))
    for fl in(0.9,4.0):
        for q in np.arange(a+1.5,c-2,3.4):
            for v,s in((w0,1),(w1,-1)): X(q,q+2.2,v,v+s*.05,fl+.2,fl+1.7,GL,False)
    X(a-.3,c+.3,w0+.3,w1-.3,6.8,7.2,BLUE);X(a+6,a+10,w0-2,w1+2,7.2,8.6,(190,194,198))
    # 車止め・点検台・照明塔
    for k in range(3): v=V(k);X(E-.9,E-.1,v-1.3,v+1.3,-.6,1.0,(206,64,48));X(E-.95,E-.05,v-1.3,v+1.3,.4,.65,WH,False)
    for u in np.arange(700,E-8,1e9): pass
    X(712,E-6,V(1)-SP2+.55,V(1)-SP2-.55,-1,.7,(170,172,168))
    for q,v in((600.,V(0)+5.2),(690.,V(0)+5.2),(790.,V(0)+5.2)):
        X(q-.22,q+.22,v-.22,v+.22,-3,13,(150,156,162));X(q-1.6,q+1.6,v-.3,v+.3,13,13.6,(90,96,104));X(q-1.5,q+1.5,v-.32,v+.32,13.05,13.45,(252,250,236),False,faces='ns')
SP2=DP.SP/2 if not RT else 0
def station(z):
    n=z['n'];a,e=z['a'],z['b'];R=float(np.interp((a+e)/2,d,y));b=B(R);EN_=n=='新大阪' or bool(z.get('end'));term=n=='東京' or EN_
    PF=[(4.2,10.8,'i'),(-10.8,-4.2,'i')] if term else [(9.2,14.4,'s'),(-14.4,-9.2,'s')]
    HW=15.4 if not term else 15.6;PT=1.1;ST=-.55;SB=-1.55
    # --- 高架下の駅舎の場所：一番平らな 44 m
    Lc=46;best=None
    for q in np.arange(a+30,e-Lc-20,4):
        g_=[ht(*at(u,v)[:2]) for u in np.arange(q,q+Lc+1,6) for v in(-15,-9,-3,3,9,15)];s=(max(g_)-min(g_))+abs(q+Lc/2-(a+e)/2)*.01
        if best is None or s<best[0]: best=(s,q,max(g_),min(g_))
    if n=='小田原': c0=3998.-Lc/2;g_=[ht(*at(u,v)[:2]) for u in np.arange(c0,c0+Lc+1,6) for v in(-15,-9,-3,3,9,15)];best=(0,c0,max(g_),min(g_))
    _,c0,gx,gn=best;c1=c0+Lc;F=max(gx,1.2)+.12-R;CE=SB-1.25   # 床・天井
    H=PT-F;run=H*1.72;stairs=[]
    for v0,v1,k in PF:
        m=(v0+v1)/2 if k=='i' else (v0+v1)/2+(.5 if v0>0 else -.5);qs=(c0+c1)/2-run/2;stairs.append((qs,qs+run,m-1.25,m+1.25))
    # --- 床版と高欄
    q0,q1=(z['za'] if not EN_ else a-8),(z['zb'] if n!='東京' else e+8);qa,qb=max(q0,a-5),min(q1,e+5)
    if term: qa,qb=(q0,e+6) if n=='東京' else (a-6,q1)
    holes_grid(b,qa,qb,-HW,HW,SB,ST,CON,stairs,top=(136,132,126))
    TR={k[0]:k for k in tracks(z)}
    def offs(q): return [abs(f(q) if callable(f) else f) for _,u,v,f,_ in TR.values() if u-1<=q<=v+1] or [2.5]
    def side(q,s): return max([s*(f(q) if callable(f) else f) for _,u,v,f,_ in TR.values() if u-1<=q<=v+1] or [2.5])
    thr=[]
    if n=='東京': thr=[(qb,z['zb'])]
    elif EN_: thr=[(z['za'],qa)]
    else: thr=[(z['za'],qa),(qb,z['zb'])]
    for u,v in thr:
        N=max(1,math.ceil((v-u)/6));E_=np.linspace(u,v,N+1);W=[max(offs(q))+2.95 for q in E_]
        if n=='東京': E_=np.array(sorted(set(np.round(np.linspace(u,DP.QA,7),3))|set(np.round(np.linspace(DP.QA,v,10),3))));N=len(E_)-1;W=[max(offs(q))+2.95 for q in E_]
        for i in range(N):
            p,q=E_[i],E_[i+1];w0,w1=W[i],W[i+1];o0,o1=w0,w1
            if z.get('br'): w0,w1,o0,o1=side(p,1)+2.95,side(q,1)+2.95,side(p,-1)+2.95,side(q,-1)+2.95
            if n=='東京' and q<=DP.QA+.01: o0,o1=2.95-DP.lead_v(p),2.95-DP.lead_v(q)
            for hit,(h,c,wn) in ((1,(ST,(136,132,126),(0,1,0))),(1,(SB,CON,(0,-1,0)))): b.quad([(p,h,-o0),(q,h,-o1),(q,h,w1),(p,h,w0)],c,wn,True)
            for s in(1,-1):
                if s<0: w0,w1=o0,o1
                b.quad([(p,SB,s*w0),(q,SB,s*w1),(q,.45,s*w1),(p,.45,s*w0)],CON,(0,0,s),True);b.quad([(p,ST,s*(w0-.22)),(q,ST,s*(w1-.22)),(q,.45,s*(w1-.22)),(p,.45,s*(w0-.22))],CON,(0,0,-s),True);b.quad([(p,.45,s*(w0-.22)),(q,.45,s*(w1-.22)),(q,.45,s*w1),(p,.45,s*w0)],TOPC,(0,1,0),True)
        for q,s in((u,-1),(v,1)):
            w=max(offs(q))+2.95;w_=w if not z.get('br') else side(q,-1)+2.95;w=w if not z.get('br') else side(q,1)+2.95;b.quad([(q,SB,-w_),(q,SB,w),(q,ST,w),(q,ST,-w_)],CON,(s,0,0))
    if term:
        for s in(1,-1): b.box(qa,qb,min(s*HW,s*(HW-.25)),max(s*HW,s*(HW-.25)),ST,.75,CON,faces='tnsew')
        qe=qa if n=='東京' else qb;s=1 if n=='東京' else -1
        THRU=n=='東京' and os.path.exists('/home/claude/shin/sroute_T.pkl')   # 東京は通り抜け
        for v0_,v1_ in(() if THRU else ((-HW,HW),)):   # 東京は 4 線とも大宮方面へ抜ける
            b.box(min(qe,qe+s*.4),max(qe,qe+s*.4),v0_,v1_,ST,1.9,CON)
        for t in(() if THRU else (2.5,-2.5,12.5,-12.5)): # 車止め
            g=qe+s*5.2;b.box(g-.35,g+.35,t-1.3,t+1.3,ST,1.0,(206,64,48));b.box(g-.37,g+.37,t-1.3,t+1.3,.45,.7,WH,False);b.beam((g-s*.3,.8,t-.9),(g-s*2.2,ST,t-.9),.22,DARK);b.beam((g-s*.3,.8,t+.9),(g-s*2.2,ST,t+.9),.22,DARK)
    if n=='東京':
        q=DP.QA;a_,b_=DP.lead_v(q)-2.95,-(max(offs(q))+2.95);b.quad([(q,SB,a_),(q,SB,b_),(q,ST,b_),(q,ST,a_)],CON,(1,0,0),True);DEPOT(b)
    # --- 橋脚
    def pier(q,w,big):
        cols=[-w+2.6,0,w-2.6] if big else ([-w+2.2,w-2.2] if w>6.4 else [0]);t=.75
        b.box(q-.8,q+.8,-w+.5,w-.5,SB-1.2,SB,CON2)
        for v in cols: gy=ht(*at(q,v)[:2])-R;b.box(q-t,q+t,v-t,v+t,min(gy,F if big and c0<q<c1 else 0)-1.5 if gy<SB else SB-2,SB-1.2,CON2)
    PQ=np.arange(qa+4,qb-2,(qb-qa-8)/max(1,round((qb-qa-8)/16)))
    for q in PQ:
        if not any(abs(q-x)<3 for x in(c0,c1)): pier(q,HW,True)
    pier(qb-4,HW,True)
    for u,v in thr:
        N=max(1,round((v-u)/17))
        for i in range(N):
            q=u+(i+.5)*(v-u)/N
            if z.get('br') and abs(side(q,1)-side(q,-1))>.3:   # 分岐の広い床：左右で幅がちがう
                wa,wb=side(q,-1)+2.95,side(q,1)+2.95;b.box(q-.8,q+.8,-wa+.5,wb-.5,SB-1.2,SB,CON2)
                for v_ in(-wa+2.2,wb-2.2): gy=ht(*at(q,v_)[:2])-R;b.box(q-.75,q+.75,v_-.75,v_+.75,min(gy,0)-1.5,SB-1.2,CON2)
            else: pier(q,max(offs(q))+2.95,False)
        if n=='東京': q=DP.QA-6;w=DP.lead_v(q);gy=ht(*at(q,w)[:2])-R;b.box(q-.7,q+.7,w-1.,w+1.,min(gy,0)-1.5,SB,CON2)
    # --- ホーム
    p0,p1=a,e
    for (v0,v1,k),st in zip(PF,stairs):
        holes_grid(b,p0,p1,v0,v1,ST,PT,TOPC,[st],top=(186,184,178))
        ed=[v0,v1] if k=='i' else [v0 if v0>0 else v1]
        for x in ed:
            s=1 if x==v0 else -1;S=lambda p,q:(min(x+s*p,x+s*q),max(x+s*p,x+s*q))
            b.box(p0,p1,*S(-.06,.32),PT-.22,PT+.012,WH,False,faces='tnsew');b.box(p0,p1,*S(.95,1.25),PT,PT+.016,YEL,False,faces='t')
            b.box(p0,p1,*S(0,.05),PT-.55,PT-.24,(60,64,70),False,faces='ns')
            for q in np.arange(p0+6,p1-4,12.5):
                for j in(-.55,.55): b.box(q+j-.05,q+j+.05,*S(1.35,2.3),PT,PT+.018,WH,False,faces='t')
            # ホーム柵（低い白い柵。乗る所は空ける）
            for q in np.arange(p0+2,p1-9,12.5):
                lo,hi=q+5.6,min(q+14.9,p1-.5);b.box(lo,hi,*S(.5,.66),PT,PT+1.05,(226,228,230),True,faces='tnsew');b.box(lo,hi,*S(.485,.675),PT+.62,PT+.74,BLUE,False,faces='ns')
        out=[] if k=='i' else [v1 if v0>0 else v0]
        for x in out:
            s=1 if x>0 else -1;lo,hi=min(x,x+s*.22),max(x,x+s*.22);b.box(p0,p1,lo,hi,ST,PT+1.25,CON,faces='tnsew');b.box(p0,p1,min(x+s*.06,x+s*.14),max(x+s*.06,x+s*.14),PT+1.25,PT+2.6,GL,True,faces='tns')
            for q in np.arange(p0,p1+.1,4): b.box(q-.06,q+.06,lo,hi,PT+1.25,PT+2.66,STL,False)
            b.box(p0,p1,lo-.02,hi+.02,PT+2.6,PT+2.72,STL,False)
        for q,s in((p0,-1),(p1,1)): # 端の柵
            for h in(.55,1.05): b.beam((q-s*.15,PT+h,v0+.7),(q-s*.15,PT+h,v1-.7),.07,STL)
            for v in np.linspace(v0+.7,v1-.7,4): b.beam((q-s*.15,PT,v),(q-s*.15,PT+1.05,v),.07,STL)
            b.box(q-s*.15-.05,q-s*.15+.05,v0+.7,v1-.7,PT,PT+1.1,STL,True,vis=False)
        # 上屋
        m=(v0+v1)/2;r0,r1=(v0-.15,v1+.15) if k=='i' else ((v0-.15,v1+.35) if v0>0 else (v0-.35,v1+.15));h0=PT+3.75;U=np.arange(p0+4,p1-3.9,(p1-p0-8)/round((p1-p0-8)/8));T=PT+3.45
        mv=m if k=='i' else (m+1.75 if v0>0 else m-1.75)
        n8=math.ceil((p1-p0-4)/12);Es=np.linspace(p0+2,p1-2,n8+1)
        for i in range(n8):
            q,w=Es[i],Es[i+1]
            for s,(x,y_) in enumerate(((r0,h0+.35),(r1,h0+.35))):
                sg=-1 if s==0 else 1
                b.quad([(q,h0,mv),(w,h0,mv),(w,y_,x),(q,y_,x)],ROOF,(0,1,0),True);b.quad([(q,h0-.16,mv),(w,h0-.16,mv),(w,y_-.16,x),(q,y_-.16,x)],(228,230,230),(0,-1,0))
                b.quad([(q,y_-.3,x),(w,y_-.3,x),(w,y_+.06,x),(q,y_+.06,x)],BLUE,(0,0,sg));b.quad([(q,y_-.3,x),(w,y_-.3,x),(w,y_+.06,x),(q,y_+.06,x)],(210,214,218),(0,0,-sg))
            for v in((m-1.6,m+1.6) if k=='i' else (m,)): b.box(q+1.5,w-1.5,v-.09,v+.09,h0-.2,h0-.1,(252,250,236),False)
        for q,s in((p0+2,-1),(p1-2,1)):
            for x in(r0,r1): b.quad([(q,h0-.16,mv),(q,h0,mv),(q,h0+.35,x),(q,h0+.19,x)],BLUE,(s,0,0))
        for q in U:
            if st[0]-.5<q<st[1]+.5 and st[2]-.4<mv<st[3]+.4: continue
            b.box(q-.13,q+.13,mv-.13,mv+.13,PT,h0,(188,194,200),True,faces='nsew')
            for x in(r0,r1): b.beam((q,h0-.75,mv),(q,h0+.35-.2-(0),mv+(x-mv)*.92),.14,(188,194,200))
        b.box(p0+2,p1-2,mv-.1,mv+.1,h0-.36,h0-.12,(170,176,184),False)
        # 階段まわり：腰壁・ガラス・上がり口の表示
        s0,s1,sa,sb=st
        for v in(sa-.12,sb): b.box(s0-.12,s1,v,v+.12,PT-.02,PT+1.05,(208,210,210));b.box(s0,s1,v+.04,v+.08,PT+1.05,PT+1.5,GL,False)
        b.box(s0-.12,s0,sa,sb,PT-.02,PT+1.05,(208,210,210))
        b.box(s1-.4,s1-.28,sa-.1,sb+.1,PT+2.5,PT+2.95,BLUE,False)
        N=round(H/.175);dq=run/N
        for i in range(N): # 段。上がり口は s1 側
            q=s0+i*dq;h=F+(i+1)*H/N;b.quad([(q,h,sa),(q+dq,h,sa),(q+dq,h,sb),(q,h,sb)],(188,186,180),(0,1,0));b.quad([(q,h-H/N,sa),(q,h-H/N,sb),(q,h,sb),(q,h,sa)],(150,148,144),(-1,0,0))
            b.quad([(q,h+.004,sa),(q+.07,h+.004,sa),(q+.07,h+.004,sb),(q,h+.004,sb)],YEL,(0,1,0))
        b.quad([(s0,F,sa),(s1,PT,sa),(s1,PT,sb),(s0,F,sb)],CON,(0,1,0),True,False)
        b.quad([(s0,F-.05,sa),(s1,PT-.35,sa),(s1,PT-.35,sb),(s0,F-.05,sb)],CON2,(0,-1,0),True)
        for v,s in((sa,-1),(sb,1)):
            for hit,g in((True,0),): b.quad([(s0,F,v+s*.1),(s1,PT-.35,v+s*.1),(s1,PT+.1,v+s*.1),(s0,F+1.1,v+s*.1)],(204,206,204),(0,0,s),True);b.quad([(s0,F,v),(s1,PT-.35,v),(s1,PT+.1,v),(s0,F+1.1,v)],(204,206,204),(0,0,-s),True);b.quad([(s0,F+1.1,v),(s1,PT+.1,v),(s1,PT+.1,v+s*.1),(s0,F+1.1,v+s*.1)],(176,180,182),(0,1,0))
        # 駅名標・ベンチ・自販機
        kana={'東京':'とうきょう','新横浜':'しんよこはま','静岡':'しずおか','小田原':'おだわら','大宮':'おおみや','小山':'おやま','宇都宮':'うつのみや','高崎':'たかさき','軽井沢':'かるいざわ','上田':'うえだ','長野':'ながの','名古屋':'なごや','京都':'きょうと','新大阪':'しんおおさか'}[n]
        busy=[(s0-2,s1+3)]+[(q-.35,q+.35) for q in U]
        def free(q,w): return not any(q+w>x and q-w<u_ for x,u_ in busy)
        for q in np.linspace(p0+18,p1-18,5):
            for j in range(1,60):
                if free(q,1.6): break
                q+=(.5*j)*(1 if j%2 else -1)
            busy.append((q-1.8,q+1.8));vm=mv
            for x in(-1.35,1.35): b.box(q+x-.05,q+x+.05,vm+.3-.05,vm+.3+.05,PT,PT+2.6,DARK)
            b.box(q-1.55,q+1.55,vm+.24,vm+.36,PT+1.4,PT+2.6,BLUE,False)
            for s in(1,-1):
                f=vm+.3+s*.066;b.quad([(q-1.5,PT+1.45,f),(q+1.5,PT+1.45,f),(q+1.5,PT+2.55,f),(q-1.5,PT+2.55,f)],WH,(0,0,s));f+=s*.006;b.quad([(q-1.5,PT+1.62,f),(q+1.5,PT+1.62,f),(q+1.5,PT+1.74,f),(q-1.5,PT+1.74,f)],BLUE,(0,0,s));b.text(n,q,PT+2.2,f+s*.006,s,.46,(26,30,38),2.4);b.text(kana,q,PT+1.9,f+s*.006,s,.15,(80,84,90),2.2)
        for i,q in enumerate(np.linspace(p0+10,p1-10,9)):
            for j in range(1,40):
                if free(q,1.2): break
                q+=(.4*j)*(1 if j%2 else -1)
            if not free(q,1.2) or q<p0+2 or q>p1-2: continue
            busy.append((q-1.2,q+1.2))
            if i%4==1: b.box(q-1.1,q-.05,mv-.42,mv+.42,PT,PT+1.85,(222,60,50));b.box(q+.05,q+1.1,mv-.42,mv+.42,PT,PT+1.85,(40,96,176));[b.box(q+x,q+x+.75,mv-.44,mv+.44,PT+.95,PT+1.65,(226,236,240),False,faces='ns') for x in(-.95,.2)]
            else:
                b.box(q-1.1,q+1.1,mv-.5,mv+.5,PT+.38,PT+.46,(70,110,170));b.box(q-1.1,q+1.1,mv-.05,mv+.05,PT,PT+.85,(150,156,162))
    # --- 高架下の駅舎
    X=HW-1.;gl=gn-R-1.
    b.box(c0-.4,c1+.4,-X-.4,X+.4,gl,F,(150,148,142),top=INT)
    en=(c0+c1)/2;eh=3.4
    for s in(1,-1):
        S=lambda p,q:(min(s*p,s*q),max(s*p,s*q))
        for u,v in((c0,en-5),(en+5,c1)): b.box(u,v,*S(X-.25,X),F,F+.7,CON2);b.box(u,v,*S(X-.16,X-.09),F+.7,F+eh,GL)
        b.box(c0,c1,*S(X-.3,X+.02),F+eh,SB+.02,(222,222,216))
        for q in np.arange(c0,c1+.1,Lc/20):
            if abs(q-en)>4.9: b.box(q-.07,q+.07,*S(X-.22,X+.04),F+.7,F+eh,STL,False)
        for q in(en-5,en+5): b.box(q-.3,q+.3,*S(X-.35,X+.1),F,F+eh,(222,222,216))
        b.box(en-7,en+7,*S(X+.02,X+3.2),F+eh+.05,F+eh+.3,BLUE,top=(190,196,204))   # 庇
        for q in(en-6.6,en+6.6): b.box(q-.1,q+.1,*S(X+2.8,X+3.0),gl,F+eh+.05,STL)
        b.box(c0,c1,*S(X+.02,X+.06),F+eh+.1,F+eh+.22,BLUE,False)
        hb=min(CE,F+eh+2.2);cy=max((F+eh+.35+max(CE,SB-.2))/2,F+eh+1.0);bh=min(1.9,max(1.1,(SB+.6)-(F+eh+.4)));cy=F+eh+.4+bh/2+.05;fx=HW+.35
        b.box(en-7.5,en+7.5,*S(fx-.3,fx),cy-bh/2,cy+bh/2,BLUE);b.text(n+'駅',en+1.6*s*0,cy,s*(fx+.02),s,bh*.72,(250,250,250),13)
        for q in(en-7,en+7): b.box(q-.1,q+.1,*S(X,fx-.3),cy-.1,cy+.1,DARK,False)
        # 入口から地面へ
        gy=min(ht(*at(q,s*(X+6))[:2]) for q in(en-3,en,en+3))-R;L_=max(2.5,(F-gy)*4)
        b.quad([(en-5,F,s*(X+.4)),(en+5,F,s*(X+.4)),(en+5,gy-.1,s*(X+.4+L_)),(en-5,gy-.1,s*(X+.4+L_))],(168,166,158),(0,1,0),True)
        for q,k in((en-5,-1),(en+5,1)): b.quad([(q,F,s*(X+.4)),(q,gy-.1,s*(X+.4+L_)),(q,gy-2.5,s*(X+.4+L_)),(q,gy-2.5,s*(X+.4))],(150,148,142),(k,0,0),True)
    for q,s in((c0,-1),(c1,1)): b.box(min(q,q-s*.25),max(q,q-s*.25),-X,X,F,SB+.02,(222,222,216))
    b.box(c0+.2,c1-.2,-X+.2,X-.2,CE-.02,CE+.1,(232,230,224),False,faces='b') if False else None
    # 改札・券売機・灯り
    for s in(1,-1):
        for i in range(6): x=en+4.2+i*1.15 if s>0 else en-4.2-i*1.15;b.box(x-.14,x+.14,s*2-.9,s*2+.9,F,F+1.05,(196,200,206));b.box(x-.15,x+.15,s*2-.5,s*2+.5,F+1.05,F+1.09,(40,120,200),False)
        if not term: b.box(en+3.8*s if s>0 else en-11,en+11 if s>0 else en-3.8,s*2-.1,s*2+.1,F+2.5,F+2.95,BLUE,False);b.text('新幹線',en+7.4*s,F+2.72,s*2.12,1,.3,WH);b.text('新幹線',en+7.4*s,F+2.72,s*2-.12,-1,.3,WH)
        for i in range(4):
            x=c0+2+i*1.4
            if any(abs(x-u)<1.6 for u in PQ): continue
            b.box(x-.55,x+.55,s*(X-1.0)-.35,s*(X-1.0)+.35,F,F+1.9,(80,90,104));b.box(x-.4,x+.4,s*(X-1.0)-.37,s*(X-1.0)+.37,F+1.0,F+1.5,(150,200,220),False)
    LT=[(at(q,(v0+v1)/2)[0],R+PT+3.3,at(q,(v0+v1)/2)[1]) for v0,v1,_ in PF for q in np.arange(p0+14,p1-8,26)]+[(at(q,v)[0],R+CE-.3,at(q,v)[1]) for q in(c0+9,c1-9) for v in(-7,7)]
    if n=='東京': LT+=[(at(q,v)[0],DP.YD+h,at(q,v)[1]) for q,v,h in((600,-31,12.6),(690,-31,12.6),(790,-31,12.6),(745,-55,6.6),(770,-55,6.6),(795,-55,6.6))]
    ex=[]
    for s in(1,-1):
        x,zz,_=at(en,s*(X+.4));x2,z2,_=at(en,s*(X+1.4));t_=at(en+1,0);t0=at(en,0);ex.append(dict(name=n if n not in('東京','名古屋','京都','静岡','小田原','大宮','小山','宇都宮','高崎','軽井沢','上田','長野') else n+'新幹線',tag='shin',kind='concourse',p=[x,R+F,zz],d=[t_[0]-t0[0],t_[1]-t0[1]],o=[x2-x,z2-zz]))
    print(n,'床',round(F+R,2),'地盤',round(gn,1),round(gx,1),'階高',round(H,2),'桁下',round(CE-F,2),'三角形',b.V.ntri(),b.P.ntri())
    AUD.append((n,b.O));return b,LT,ex
def throatN():
    """東京駅の北：外側の 2 線が本線に寄るまでの広い床。まん中は元の高架橋、その両わきに床・高欄・橋脚を足す"""
    R=float(np.interp(0,d,y));b=B(R);f={1:ramp(3,144,12.5,2.5),-1:ramp(3,141,12.5,2.5)};SB=-1.55;ST=-.55;LX=[]
    sys.path.insert(0,'/home/claude/yk');from quality import graph as _gr;A_,G_=_gr(OUT.rstrip('/'));lo=np.array([A_[i]+(A_[j]-A_[i])*u for i,k in G_.items() for j in k if i<j and np.hypot(A_[i][0]-23930,A_[i][2]-5270)<260 and A_[i][1]<8 for u in np.linspace(0,1,9)])
    dh=lambda q:float(np.interp(q,d,y))-R
    for s,g in f.items():
        E_=np.linspace(8,136,33);w=lambda q:max(5.46,g(q)+2.95)
        for p,q in zip(E_[:-1],E_[1:]):
            a,c=w(p),w(q);hp,hq=dh(p),dh(q);iv=4.55
            for h,cl,wn in((ST,(136,132,126),(0,1,0)),(SB,CON,(0,-1,0))): b.quad([(p,h+hp,s*iv),(q,h+hq,s*iv),(q,h+hq,s*c),(p,h+hp,s*a)],cl,wn,True)
            b.quad([(p,SB+hp,s*a),(q,SB+hq,s*c),(q,.45+hq,s*c),(p,.45+hp,s*a)],CON,(0,0,s),True);b.quad([(p,ST+hp,s*(a-.22)),(q,ST+hq,s*(c-.22)),(q,.45+hq,s*(c-.22)),(p,.45+hp,s*(a-.22))],CON,(0,0,-s),True);b.quad([(p,.45+hp,s*(a-.22)),(q,.45+hq,s*(c-.22)),(q,.45+hq,s*c),(p,.45+hp,s*a)],TOPC,(0,1,0),True)
        q=136.;a=w(q);b.quad([(q,SB+dh(q),s*4.55),(q,SB+dh(q),s*a),(q,.45+dh(q),s*a),(q,.45+dh(q),s*4.55)],CON,(1,0,0),True)
        # 橋脚：下を通る中央線・道路・線路をよける
        q=17.
        while q<104:
            a=w(q)
            if a<7.4: break
            for dq in(0,-3,3,-6,6):
                v=a-1.9;x,z_=at(q+dq,s*v)[:2];ok=not len(lo) or np.hypot(lo[:,0]-x,lo[:,2]-z_).min()>4.3
                if ok: break
            if ok:
                gy=ht(x,z_)-R;h=dh(q+dq);b.box(q+dq-.75,q+dq+.75,min(s*3.,s*(a-.4)),max(s*3.,s*(a-.4)),SB-1.2+h,SB+h,CON2);b.box(q+dq-.72,q+dq+.72,s*v-.75,s*v+.75,min(gy,0)-1.5,SB-1.2+h,CON2)
            else: print('橋脚を置けない',round(q),s)
            q+=12.
    print('東京の北の床',b.V.ntri());return b
AUD=[]
if __name__=='__main__':
    SP={};EX=[]
    for z in Z:
        b,LT,ex=station(z);EX+=ex
        for i,S in enumerate((b.V,b.P)):
            for t,c in zip(S.P,S.C): SP.setdefault(tile((t[:,0].mean(),t[:,2].mean())),(geo.Soup(),geo.Soup(),[]))[i].P.append(t);SP[tile((t[:,0].mean(),t[:,2].mean()))][i].C.append(c)
        for l_ in LT: SP[tile((l_[0],l_[2]))][2].append(l_)
    if RT=='T':
        b=throatN()
        for i,S in enumerate((b.V,b.P)):
            for t,c in zip(S.P,S.C): k_=tile((t[:,0].mean(),t[:,2].mean()));SP.setdefault(k_,(geo.Soup(),geo.Soup(),[]))[i].P.append(t);SP[k_][i].C.append(c)
    if RT=='T':   # 日光線の終点（日光）の車止め
        NU=__import__('subprocess').run([sys.executable,'-c',"""
import os,sys,io,contextlib,json,pickle;os.environ['HL']='/home/claude/chuo/H5.npy';sys.path[:0]=['/home/claude/chuo']
with contextlib.redirect_stdout(io.StringIO()): from dp1 import *
u=pickle.load(open('/home/claude/chuo/ns.pkl','rb'))['U'];q=u.L-3;print(json.dumps([[*u.at(q,v).tolist(),float(u.h(q)),*(u.at(q)-u.at(q-1)).tolist()] for v in(2.5,-2.5)]))"""],capture_output=True,text=True).stdout
        for x,z_,y_,tx,tz in json.loads(NU.strip().splitlines()[-1]):
            k=math.hypot(tx,tz);tx/=k;tz/=k;Q=SP.setdefault(tile((x,z_)),(geo.Soup(),geo.Soup(),[]))
            for u0,u1,w,h0,h1,c,hit in((-.35,.35,1.3,-.5,1.0,(206,64,48),1),(-.37,.37,1.3,.45,.7,WH,0),(-2.4,-.35,.2,-.5,.5,DARK,1),(3.2,3.9,10.5,-2.,6.4,CON,1),(3.9,16.,10.5,-3.,3.95,(88,116,74),1)):
                L=geo.Soup();geo.box(L,u0,u1,h0,h1,-w,w,c,'tnsew',None)
                for t,cc in zip(L.P,L.C):
                    p=np.array([(x+a_[0]*tx-a_[2]*tz,y_+a_[1],z_+a_[0]*tz+a_[2]*tx) for a_ in t]);Q[0].P.append(p);Q[0].C.append(cc)
                    if hit: Q[1].P.append(p);Q[1].C.append(cc)
    if RT=='N':   # メインランドの橋につながる最後の 4.5 m の床
        o_=SP.setdefault(tile((19500,12990)),(geo.Soup(),geo.Soup(),[]))
        for S_ in o_[:2]: geo.box(S_,19494.4,19505.6,14.3,15.42,12995.6,13000.,CON,'tbnsew',(136,132,126))
    TG='s1' if not RT else 's'+RT.lower();od='/home/claude/out_stn'+RT;os.system('rm -rf '+od);os.makedirs(od+'/meshes/sw_shin');INS={}
    for (X_,Y_),(V,P,LT) in SP.items():
        o=center(X_,Y_);t=f'arid_island_{X_}_{Y_}'
        for S in(V,P): S.P=[p-[o[0],0,o[1]] for p in S.P]
        fs=geo.write_meshes(V,f'{od}/meshes/sw_shin/{t}_{TG}') if V.P else [];ph=geo.write_phys(P,f'{od}/meshes/sw_shin/{t}_{TG}.phys') if P.P else False
        INS[t]=dict(meshes=[f'\t\t<mesh id="sws_{TG}_{k}" file_name="meshes/sw_shin/{os.path.basename(f)}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,f in enumerate(fs)],physics_meshes=[f'\t\t<physics_mesh id="sws_{TG}_ph" file_name="meshes/sw_shin/{t}_{TG}.phys">\n\t\t\t<transform/>\n\t\t</physics_mesh>'] if P.P else [],
          lights_omni=[f'\t\t<light id="sws_{TG}lt{k}" radius="10" is_render_halo="true">\n\t\t\t<transform 30="{x-o[0]:.3f}" 31="{yy:.3f}" 32="{zz-o[1]:.3f}"/>\n\t\t\t<color x="7" y="6.8" z="6"/>\n\t\t</light>' for k,(x,yy,zz) in enumerate(LT)])
    json.dump(INS,open(od+'/insert_stn.json','w'),ensure_ascii=False);json.dump(EX,open(f'/home/claude/shin/exits_shin_{RT}.json','w'),ensure_ascii=False)
