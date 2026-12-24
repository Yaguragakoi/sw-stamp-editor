# 神戸〜姫路：用地の造成、路盤、国道、踏切、駅 2 つ、街 2 つ、姫路城。先に ops4.py
import sys;sys.path[:0]=['/home/claude/trk'];from kit import *;import json,math
sys.path.insert(0,'/home/claude/town');_a=sys.argv;sys.argv=['x'];import importlib.util as IU
def mod(n,p): s=IU.spec_from_file_location(n,p);m=IU.module_from_spec(s);s.loader.exec_module(m);return m
_k=sys.modules.pop('kit');TK=mod('kit','/home/claude/town/kit.py');sys.modules['kit']=TK;LD=mod('land','/home/claude/town/land.py');sys.modules['kit']=_k;sys.argv=_a
from scipy.spatial import cKDTree;from fix_ground import pad;from bed import bed
O=sys.argv[1];J=json.load(open('/home/claude/trk/kobe.json'));M,Nn,Ss,PA,PB,PC,r,d=(np.array(J[k]) for k in('M','N','S','PA','PB','PC','r','d'))
S=np.r_[0,np.cumsum(np.hypot(*np.diff(M[:,XZ],axis=0).T))];at=lambda s,b=0.,h=0.:(lambda p,n:np.array([p[0]+n[0]*b,p[1]+h,p[2]+n[1]*b]))(np.array([np.interp(s,S,M[:,i]) for i in range(3)]),(lambda q:q/np.hypot(*q))(np.array([np.interp(s,S,r[:,i]) for i in(0,1)])))
sx=lambda x:float(S[np.argmin(np.abs(M[:,0]-x))])
class Fr:   # 駅の局所座標：a＝進む向き、b＝右
    def __init__(s,p): s.s0=S[int(np.argmin(np.hypot(*(M[:,XZ]-p).T)))];s.o=at(s.s0);i=int(np.argmin(np.abs(S-s.s0)));s.d=d[i]/np.hypot(*d[i]);s.r=np.array([s.d[1],-s.d[0]])
    def w(s,a,b,y=0.): q=s.o[XZ]+s.d*a+s.r*b;return np.array([q[0],s.o[1]+y,q[1]])
    def ab(s,q): w=np.asarray(q)-s.o[XZ];return w@s.d,w@s.r
KB=Fr((3130,6336));HJ=Fr((1121,7075));print('神戸',KB.o.round(1),KB.d.round(3),'姫路',HJ.o.round(1),HJ.d.round(3),'終点まで',round(S[-1]-HJ.s0))
YK=3.35;HP=lambda b:7.2+np.maximum(0,np.asarray(b,float)-24)*.043        # 街の地面
# ---- 国道の中心
RD=[at(s,13.,-.35) for s in np.arange(sx(3313),HJ.s0-152,6.)]
E1=[HJ.w(-143,14.2),HJ.w(-131,18.4),HJ.w(-119,23.8),HJ.w(-107,29.2),HJ.w(-95,33.4),HJ.w(-84,35.6),HJ.w(-74,36.)];
for e in E1: e[1]=HP(HJ.ab(e[XZ])[1])+.02
q=np.array(RD+E1);from scipy.ndimage import gaussian_filter1d as gf
RD=np.c_[gf(q[:,0],1.4,mode='nearest'),gf(q[:,1],2.5,mode='nearest'),gf(q[:,2],1.4,mode='nearest')]
RD[-1]=E1[-1];RD[-2]=(RD[-3]+RD[-1])/2 if 0 else RD[-2]
# ---- 造成
dense=lambda P,n=4:np.concatenate([np.linspace(a,b,n,endpoint=False) for a,b in zip(P[:-1],P[1:])]+[P[-1:]])
T=Trk(O);old=[(T.p[a],T.p[b]) for a,b in T.segs() if 'swt1_xd' not in a[1] and 'swt1_xd' not in b[1] and a[0] in((5,9),(6,9),(4,9),(3,9)) and T.p[a][1]<9];KO=cKDTree(np.concatenate([np.linspace(a,b,12) for a,b in old])[:,XZ])
Pc=dense(PC);Pc=Pc[~((Pc[:,2]>6232)&(Pc[:,2]<6312))]
IT=[(cKDTree(dense(P)[:,XZ]),dense(P)[:,1]-.8,w) for P,w in((np.r_[M,[M[-1]+(M[-1]-M[-2])/8*24]],5.4),(PA,3.),(PB,3.),(Pc,3.))]+[(cKDTree(dense(RD)[:,XZ]),dense(RD)[:,1]-.25,5.2)]
def rect(F,a0,a1,b0,b1,h): return (F,a0,a1,b0,b1,h)
RC=[rect(KB,-193,108,-176,-9.5,lambda b:np.full(np.shape(b),YK-.2)),rect(HJ,-80,110,9.6,176,lambda b:HP(b)-.2),rect(HJ,-46,46,170,246,lambda b:np.full(np.shape(b),float(HP(176))-.2))]
def ff(v):
    q=v[:,XZ];h=v[:,1].copy();hi=np.full(len(v),1e9);lo=np.full(len(v),-1e9);ins=np.full(len(v),np.nan)
    for K,y,w in IT:
        e,i=K.query(q);t=y[i];m=(e<=w)&np.isnan(ins);ins[m]=t[m];g=np.maximum(0,e-w)/1.5;hi=np.minimum(hi,t+g);lo=np.maximum(lo,t-g)
    for F,a0,a1,b0,b1,hf in RC:
        a,b=F.ab(q);e=np.hypot(np.maximum(0,np.maximum(a0-a,a-a1)),np.maximum(0,np.maximum(b0-b,b-b1)));t=hf(np.clip(b,b0,b1));m=(e<=0)&np.isnan(ins);ins[m]=t[m];g=e/1.5;hi=np.minimum(hi,t+g);lo=np.maximum(lo,t-g)
    n=np.minimum(np.maximum(h,lo),hi);n=np.where(np.isnan(ins),n,ins);e=KO.query(q)[0];return n,np.where(~np.isnan(ins)&(n<h)&(e>1.7),1.,np.clip((e-3.2)/1.5,0,1))
allq=np.concatenate([dense(M)[:,XZ],dense(RD)[:,XZ],PA[:,XZ],PB[:,XZ],PC[:,XZ],np.array([F.w(a,b)[XZ] for F,a0,a1,b0,b1,_ in RC for a in np.linspace(a0,a1,12) for b in np.linspace(b0,b1,8)])]);KA=cKDTree(allq);KD2=cKDTree(np.concatenate([dense(M)[:,XZ],dense(RD)[:,XZ],PA[:,XZ],PB[:,XZ],PC[:,XZ]]))
_cr=np.random.default_rng(8)
def cf(t,c):
    q=t.mean(1)[:,XZ];m=np.zeros(len(t),bool)
    for F,a0,a1,b0,b1,_ in RC[:2]: a,b=F.ab(q);m|=(a>a0-2)&(a<a1+2)&(b>b0-2)&(b<b1+2)
    a,b=HJ.ab(q);m&=~((np.abs(a)<48)&(b>172));c[m]=np.clip(np.array([170,166,156])*_cr.uniform(.96,1.03,(int(m.sum()),1)),0,255);return c
def nf(t):
    c=t.mean(1)[:,XZ];R=np.linalg.norm(t[:,:,XZ]-c[:,None],axis=2).max(1);e=np.full(len(t),1e9)
    for F,a0,a1,b0,b1,_ in RC: x,y=F.ab(c);o=np.hypot(np.maximum(0,np.maximum(a0-x,x-a1)),np.maximum(0,np.maximum(b0-y,y-b1)));i=np.minimum.reduce([x-a0,a1-x,y-b0,b1-y]);e=np.minimum(e,np.where(o>0,o-R-9,i-R))
    return (KD2.query(c)[0]-R<19)|(e<0)
def town(q): u=np.zeros(len(q),bool);[u.__ior__((lambda a,b:(a>a0-3)&(a<a1+3)&(b>b0-3)&(b<b1+3))(*F.ab(q))) for F,a0,a1,b0,b1,_ in RC];return u
clr=lambda q:(np.minimum.reduce([IT[i][0].query(q)[0]-IT[i][2] for i in range(5)])<1.5)|town(q)
clear(O,(4,9),r'sw_pt/.*_p',lambda q:(np.abs(q[:,0]-2249)<4.6)&(q[:,1]>6287.5)&(q[:,1]<6301))
for k in((3,9),(4,9),(5,9),(3,10)):
    clear(O,k,r'sw_town/.*x1|sw_forest',clr)
    x0,z0=(k[0]-2)*1000.,(k[1]-3)*1000.;m=((allq>np.array([x0,z0])-30)&(allq<np.array([x0,z0])+1030)).all(1)
    if not m.any(): continue
    lo,hi=allq[m].min(0)-34,allq[m].max(0)+34;pad(O,k,ff,(max(lo[0],x0-1),min(hi[0],x0+1001),max(lo[1],z0-1),min(hi[1],z0+1001)),None,mx=5.,nf=nf,cf=cf)
import chk;chk._G.clear();import bed as BD;BD._g.clear()
B=Obj('sxk','sw_land','kobe')
# ---- 路盤、連絡線の橋
seg=[(T.p[a],T.p[b]) for a,b in T.segs() if 'swt1_xd' in a[1] or 'swt1_xd' in b[1]];print('線路',len(seg));riv=lambda p:6236<p[2]<6309 and 3640<p[0]<3745
bed(O,[s for s in seg if not riv(s[0])],'',B)
Pd=PC[(PC[:,2]>6228)&(PC[:,2]<6316)&(PC[:,0]>3640)];j=int(np.argmin(np.hypot(*(PC[:,XZ]-Pd[0][XZ]).T)));deck(B,O,Pd,pier=26.,ok=lambda p:KO.query(p[XZ])[0]>5.5)
for a,b in zip(M[:-1],M[1:]):
    if riv(a): continue
    n=(lambda q:np.array([q[1],0,-q[0]])/np.hypot(*q))((b-a)[XZ]);B.quad(a-n*.7+[0,-.48,0],b-n*.7+[0,-.48,0],b+n*.7+[0,-.48,0],a+n*.7+[0,-.48,0],(136,132,126),(0,1,0),False)
# ---- 道
ASP=(78,80,84);WHT=(236,236,230);KERB=(176,174,168);SWK=(186,182,172)
RD_PTS=[]
def road(P,W=7.,mark=True,side_=0.,hit=True,c=ASP,cut=None):
    P=np.asarray(P,float);dd=np.gradient(P[:,XZ],axis=0);dd/=np.hypot(*dd.T)[:,None];n=np.c_[dd[:,1],np.zeros(len(P)),-dd[:,0]];Q=lambda i,v,y=0.:P[i]+n[i]*v+[0,y,0];L=0.;RD_PTS.append((P[:,XZ],W/2+side_))
    for i in range(len(P)-1):
        B.quad(Q(i,-W/2),Q(i+1,-W/2),Q(i+1,W/2),Q(i,W/2),c,(0,1,0),hit);l=np.hypot(*(P[i+1]-P[i])[XZ])
        for s in(-1,1):
            if cut and cut(P[i]*.5+P[i+1]*.5,n[i]*s): continue
            if side_: B.quad(Q(i,s*W/2,.14),Q(i+1,s*W/2,.14),Q(i+1,s*(W/2+side_),.14),Q(i,s*(W/2+side_),.14),SWK,(0,1,0),hit);B.quad(Q(i,s*W/2),Q(i+1,s*W/2),Q(i+1,s*W/2,.14),Q(i,s*W/2,.14),KERB,(-s*n[i][0],0,-s*n[i][2]),hit);B.quad(Q(i,s*(W/2+side_),-.6),Q(i+1,s*(W/2+side_),-.6),Q(i+1,s*(W/2+side_),.14),Q(i,s*(W/2+side_),.14),KERB,(s*n[i][0],0,s*n[i][2]),hit)
            else: B.quad(Q(i,s*W/2),Q(i+1,s*W/2),Q(i+1,s*(W/2+.9),-.5),Q(i,s*(W/2+.9),-.5),(132,130,118),(s*n[i][0],2,s*n[i][2]),hit)
            if mark: v=s*(W/2-.35);B.quad(Q(i,v-.07,.02),Q(i+1,v-.07,.02),Q(i+1,v+.07,.02),Q(i,v+.07,.02),WHT,(0,1,0),False)
        if mark and not(cut and (cut(P[i]*.5+P[i+1]*.5,n[i]) or cut(P[i]*.5+P[i+1]*.5,-n[i]))):
            m=max(1,int(l//5))
            for u in range(m):
                if int((L+u*5)//5)%2==0: f0,f1=u*5/l,min(1,(u*5+4)/l);a=Q(i,0,.02)*(1-f0)+Q(i+1,0,.02)*f0;b=Q(i,0,.02)*(1-f1)+Q(i+1,0,.02)*f1;B.quad(a-n[i]*.07,b-n[i]*.07,b+n[i]*.07,a+n[i]*.07,WHT,(0,1,0),False)
        L+=l
road(RD)
# 国道の街灯
for s in np.arange(sx(3280),HJ.s0-156,56.): p=at(s,17.6,-.4);beam(B,p,p+[0,7,0],.16,(120,124,128));q=at(s,15.6,6.7);beam(B,p+[0,7,0],q,.1,(120,124,128));B.box(q[XZ],[1,0],[0,1],.35,.35,q[1]-.12,q[1],(240,238,220),False,bot=True)
def crossing(s,b0,b1,W,y0,y1,name,sk=.9):
    """線路を横切る道：b0→b1（右が＋）。y0,y1 は両端の道の高さ（None＝いまの高さ）"""
    e=[at(s,b0)[XZ],at(s,b1)[XZ]];y=[ground_at(O,np.array([q]),9,skip=r'tracks|poles|wire|_w1')[0] if v is None else v for q,v in zip(e,(y0,y1))];R=at(s)[1];B_=[b0,-5.6,-4.2,4.2,5.6,b1];Yy=[y[0]+.03,R-.12,R-.05,R-.05,R-.12,y[1]+.03]
    fr=at(s);n=(at(s,1.)-fr)[XZ];t=np.array([-n[1],n[0]]);P=lambda b,a,y:np.array([fr[0]+n[0]*b+t[0]*a,y,fr[2]+n[1]*b+t[1]*a]);h=W/2;RD_PTS.append((np.array([e[0],e[1]]),h))
    for i in range(5):
        cl=ASP
        if i==2:   # レールの間は板。レールのみぞを空ける
            c_=[-4.2]+[v for k in(-2.35,2.35) for v in(k-1.02,k-.84,k+.84,k+1.02)]+[4.2]
            for u,v in zip(c_[::2],c_[1::2]): B.quad(P(u,-h,R-.05),P(v,-h,R-.05),P(v,h,R-.05),P(u,h,R-.05),(120,112,98),(0,1,0),True)
            for k in(-2.35,2.35):
                for g in(-.93,.93): B.quad(P(k+g-.09,-h,R-.16),P(k+g+.09,-h,R-.16),P(k+g+.09,h,R-.16),P(k+g-.09,h,R-.16),(60,58,54),(0,1,0),True)
        else: B.quad(P(B_[i],-h,Yy[i]),P(B_[i+1],-h,Yy[i+1]),P(B_[i+1],h,Yy[i+1]),P(B_[i],h,Yy[i]),cl,(0,1,0),True)
        for sg in(-1,1): B.quad(P(B_[i],sg*h,Yy[i]),P(B_[i+1],sg*h,Yy[i+1]),P(B_[i+1],sg*(h+1.),Yy[i+1]-sk),P(B_[i],sg*(h+1.),Yy[i]-sk),(132,130,118),(t[0]*sg,2,t[1]*sg),True)
    # しゃ断機・警報機・停止線（左側通行：入ってくる側の左）
    for sb in(-1,1):
        # sb 側から来る車は -sb·n の向き。左＝ t*? 
        go=-sb*n;left=np.array([-go[1],go[0]]);sl=float(left@t);p=P(sb*6.6,sl*(h+.5),R-.2);beam(B,p-[0,.6,0],p+[0,3.1,0],.16,(236,200,60));a=p+[0,2.7,0];cr=np.array([t[0]*sl,0,t[1]*sl])
        for v in(1,-1): beam(B,a+cr*.55+[0,.35*v,0],a-cr*.55-[0,.35*v,0],.12,(236,200,60))
        for v in(-.35,.35): B.box((a+cr*v)[XZ]+go*-.12,t,n,.16,.06,a[1]-.95,a[1]-.63,(200,40,36),False)
        base=p+[0,.7,0];B.box(base[XZ],t,n,.25,.25,p[1]-.6,p[1]+1.1,(90,92,96),False)
        for i in range(8): u0,u1=i/8*(W+.4),(i+1)/8*(W+.4);beam(B,base+[0,.25,0]-cr*u0*0+np.array([-cr[0]*u0*.25,u0*.93,-cr[2]*u0*.25]),base+[0,.25,0]+np.array([-cr[0]*u1*.25,u1*.93,-cr[2]*u1*.25]),.09,(30,30,30) if i%2 else (240,204,60))
        yb=np.interp(8.6,[5.6,abs(b1 if sb>0 else b0)],[R-.12,(y[1] if sb>0 else y[0])+.03])+.02;B.quad(P(sb*8.4,sl*.15,yb),P(sb*8.85,sl*.15,yb),P(sb*8.85,sl*(h-.3),yb),P(sb*8.4,sl*(h-.3),yb),WHT,(0,1,0),False)
    print('踏切',name,fr.round(1),'両端の高さ',np.round(y,2),'線路',round(float(R),2))
crossing(sx(3313),-17,9.4,8.4,None,RD[0][1],'神戸の東');crossing(sx(2249),-27,9.4,7.,3.57,at(sx(2249))[1]-.35,'神戸港の入口',4.)
# ---- 架線
_k.TRK=alltracks(T)
XS=[sx(3313),sx(2249)];gs=[s for s in np.arange(sx(3500),S[-1]-4,44.) if min(abs(s-x) for x in XS)>9 and not abs(s-KB.s0)<64 and not abs(s-HJ.s0)<64]+[F.s0+v for F in(KB,HJ) for v in(-64,-32,0,32,64)]
for s in gs:
    ns=any(abs(s-F.s0)<65 for F in(KB,HJ));w=9.0 if ns and abs(abs(s-KB.s0)-64)>.1 and abs(abs(s-HJ.s0)-64)>.1 else 5.3
    if w>9: pass
    for b in(-w,w): beam(B,at(s,b,-.9),at(s,b,7.5),.28)
    for h_,q in((7.3,.16),(6.6,.12)): beam(B,at(s,-w,h_),at(s,w,h_),q)
    m=int(2*w/1.5)
    for i in range(m): beam(B,at(s,-w+2*w*i/m,6.6 if i%2 else 7.3),at(s,-w+2*w*(i+1)/m,7.3 if i%2 else 6.6),.07)
for k in(-2.35,2.35):
    q=np.arange(sx(3655),S[-1]-3,14.)
    for a,b in zip(q[:-1],q[1:]): wire(B,at(a,k,5.15),at(b,k,5.15));wire(B,at(a,k,6.2),at(b,k,6.2))
for x_ in(3645,3608,3572,3536):
    s_=sx(x_);beam(B,at(s_,-5.3,-.9),at(s_,-5.3,7.5),.28);beam(B,at(s_,-5.3,7.2),at(s_,3.,7.2),.14);beam(B,at(s_,-5.3,6.5),at(s_,3.,7.1),.08)
catenary(B,PC[4:],off=3.,side=-1,step=40)
for Q in(PA,PB):
    e=int(np.argmin(np.abs(Q[:,0]-3656)));A=Q[:e+1]
    catenary(B,A[3:],off=3.,side=(1 if Q is PB else -1),step=42)
# ---- 駅
CR=(228,226,218);GLS=(84,112,130);WD=(150,112,76)
def station(F,sd,name,en,col,W0=22.,F2=2):
    R=F.o[1];bx=lambda a0,a1,b0,b1,h0,h1,c,hit=True,top=None,bot=False:B.box(F.w((a0+a1)/2,(b0+b1)/2)[XZ],F.d,F.r,abs(a1-a0)/2,abs(b1-b0)/2,R+h0,R+h1,c,hit,top,bot)
    for s in(-1,1):
        b0,b1=s*4.35,s*8.35;bx(-60,60,b0,b1,-1.2,1.1,CONW,top=(188,184,176));bx(-60,60,s*4.35,s*4.75,1.1,1.115,(232,200,60),False);bx(-60,60,s*4.35,s*4.45,1.1,1.12,WHT,False)
        for e in(-1,1): z=[F.w(e*60,b0,1.1),F.w(e*60,b1,1.1),F.w(e*66,b1,-.55),F.w(e*66,b0,-.55)];B.quad(*z,(176,172,164),(0,1,0),True);[B.tri(F.w(e*60,b,1.1),F.w(e*66,b,-.55),F.w(e*60,b,-.9),CONW,True,True,(F.r[0]*g,0,F.r[1]*g)) for b,g in((b0,-s),(b1,s))]
        for a in np.arange(-42,43,12.): bx(a-.12,a+.12,s*6.6-.12,s*6.6+.12,1.1,4.6,(120,126,132))
        # 屋根
        for g,(u,v,h0,h1) in enumerate(((4.9,6.6,4.9,4.55),(6.6,8.6,4.55,4.9))): B.quad(F.w(-46,s*u,h0),F.w(46,s*u,h0),F.w(46,s*v,h1),F.w(-46,s*v,h1),col,(0,1,0),True);B.quad(F.w(-46,s*u,h0-.12),F.w(46,s*u,h0-.12),F.w(46,s*v,h1-.12),F.w(-46,s*v,h1-.12),(210,210,206),(0,-1,0),False)
        for a in(-36,-12,12,36): bx(a-1.5,a+1.5,s*7.3-.05,s*7.3+.05,3.,3.7,WHT,False);[text(B,name,F.w(a,s*7.3+g*.07,3.35),F.r*g,.42,(30,40,60),2.6) for g in(-1,1)]
        for a in(-30,-6,18): bx(a-1,a+1,s*7.6-.25,s*7.6+.25,1.5,1.6,WD,False);bx(a-.9,a+.9,s*7.75-.04,s*7.75+.04,1.6,2.,WD,False)
        # 跨線橋の階段（ホームの上）
        B.quad(F.w(14,s*5.6,1.1),F.w(14,s*7.7,1.1),F.w(1.,s*7.7,7.7),F.w(1.,s*5.6,7.7),(170,168,160),(F.d[0],1,F.d[1]),True);B.quad(F.w(14,s*5.6,.95),F.w(14,s*7.7,.95),F.w(1.,s*7.7,7.55),F.w(1.,s*5.6,7.55),(130,130,126),(-F.d[0],-1,-F.d[1]),False)
        for k in range(22): u=14-13*(k+.5)/22;h=1.1+6.6*(k+.5)/22;B.quad(F.w(u,s*5.6,h+.03),F.w(u,s*7.7,h+.03),F.w(u-.3,s*7.7,h+.18),F.w(u-.3,s*5.6,h+.18),(196,192,184),(0,1,0),False)
        for b in(5.6,7.7): beam(B,F.w(14,s*b,2.1),F.w(1,s*b,8.7),.07,(120,126,132))
    # 跨線橋
    bx(-3.6,1.,-8.4,8.4,7.4,7.7,CONW,top=(188,184,176),bot=True)
    for a in(-3.6,1.):
        u=(-8.4,8.4) if a<0 else (-5.6,5.6);bx(a-.08,a+.08,*u,7.7,8.7,CR);bx(a-.05,a+.05,*u,8.7,9.9,GLS,False)
    for b in(-8.4,8.4):
        if b*sd<0: bx(-3.6,1.,b-.08,b+.08,7.7,9.9,CR)
    bx(-4.,1.4,-8.8,8.8,10.2,10.45,col,True,bot=True)
    for a in(-3.5,.9):
        for b in(-8.3,8.3): bx(a-.15,a+.15,b-.15,b+.15,1.1,10.2,(120,126,132))
    # 駅舎：跨線橋と 2 階でつながる
    g=(YK if F is KB else float(HP(12)))-R;a0,a1=-W0,W0;u,v=sd*9.6,sd*20.
    bx(a0,a1,min(u,v),max(u,v),g-1.2,g+.05,(196,192,184));
    for a in np.linspace(a0+.3,a1-.3,9):
        for b in(u+sd*.3,v-sd*.3): bx(a-.25,a+.25,b-.25,b+.25,g,7.4,CR)
    # 1 階：両わきに部屋、真ん中は通り抜け
    for x0,x1 in((a0,-7.),(9.,a1)): bx(x0,x1,min(u+sd*.4,v-sd*1.6),max(u+sd*.4,v-sd*1.6),g+.05,7.4,CR);[bx(x,x+2.4,v-sd*1.6-.04,v-sd*1.6+.04,g+.9,g+3.,GLS,False) for x in np.arange(x0+1,x1-2.6,3.4)]
    # 改札
    for a in np.arange(-5,7.5,1.9): bx(a-.16,a+.16,min(u+sd*4,u+sd*5.6),max(u+sd*4,u+sd*5.6),g,g+1.05,(196,200,204))
    # 階段：1 階 → 2 階
    B.quad(F.w(8.4,u+sd*1.,g+.05),F.w(8.4,u+sd*3.2,g+.05),F.w(-3.,u+sd*3.2,7.7),F.w(-3.,u+sd*1.,7.7),(170,168,160),(F.d[0],1,F.d[1]),True)
    bx(a0,-3.,min(u,v),max(u,v),7.4,7.7,CONW,top=(188,184,176),bot=True);bx(-3.,a1,min(u+sd*3.4,v),max(u+sd*3.4,v),7.4,7.7,CONW,top=(188,184,176),bot=True);bx(-3.6,1.,min(sd*8.4,u+sd*1.),max(sd*8.4,u+sd*1.),7.4,7.7,CONW,top=(188,184,176),bot=True)
    top_=7.7+3.9*(F2-1)+.2;bx(a0,a1,v-.12,v+.12,7.7,8.5,CR);bx(a0,a1,v-.06,v+.06,8.5,top_-.7,GLS);bx(a0,a1,v-.12,v+.12,top_-.7,top_,CR)
    for a in(a0,a1): bx(a-.12,a+.12,min(u,v),max(u,v),7.7,top_,CR)
    for x0,x1 in((a0,-3.7),(1.1,a1)): bx(x0,x1,u-.12,u+.12,7.7,top_,CR)
    bx(a0-1,a1+1,min(u-sd*.6,v+sd*1.6),max(u-sd*.6,v+sd*1.6),top_,top_+.45,col,True,bot=True)
    bx(-9,9,v+sd*1.75-.08,v+sd*1.75+.08,top_-.6,top_+1.9,(40,64,110),False);text(B,name+'駅',F.w(0,v+sd*1.88,top_-.1),F.r*sd,1.5,WHT,16)
    for n,a in enumerate((-14.,14.)): lamp(B,F.w(a,sd*7,4.2),(name=='姫路')*10+n);lamp(B,F.w(a,sd*22,4.5),(name=='姫路')*10+n+4)
    p=F.w(0,sd*23.5,0);p[1]=(YK if F is KB else float(HP(23.5)))+.1;marker(B,p,en,1 if F is KB else 2)
CONW=(176,174,166)
station(KB,-1,'神戸','Kobe Station',(96,150,150));station(HJ,1,'姫路','Himeji Station',(92,98,108),24.)
# ---- 街
V=geo.Soup();VP=geo.Soup();LT=[];occ=set()
def cells(F,a0,a1,b0,b1): return {(F is KB,i,j) for i in range(int(math.floor(a0)),int(math.ceil(a1))) for j in range(int(math.floor(b0)),int(math.ceil(b1)))}
def put(l,F,a,b,ez,y): e=F.d*ez[0]+F.r*ez[1];q=F.w(a,b);l.place(q[XZ],e,y,V,VP,LT)
SL=[]
def street(F,a0,b0,a1,b1,W,yf,sw=2.2,ends=(None,None),mark=True):
    SL.append((F,a0,b0,a1,b1,W,yf,sw,ends,mark));h=W/2+sw+.3;occ.update(cells(F,min(a0,a1)-(h if a0==a1 else 0),max(a0,a1)+(h if a0==a1 else 0),min(b0,b1)-(h if b0==b1 else 0),max(b0,b1)+(h if b0==b1 else 0)))
def lay():
    for F,a0,b0,a1,b1,W,yf,sw,ends,mark in SL:
        ax=a0==a1;L_=np.hypot(a1-a0,b1-b0);ts={0.,L_};ts|=set(np.arange(8,L_-4,8.));O_=[z for z in SL if z[0] is F and (z[1]==z[3])!=ax]
        g=min(b0,b1) if ax else min(a0,a1);sgn=1 if (b1>b0 if ax else a1>a0) else -1;z0=b0 if ax else a0
        for z in O_:
            c=z[2] if ax else z[1];
            for v in(c-z[5]/2,c+z[5]/2,c-z[5]/2-z[7],c+z[5]/2+z[7]):
                t=(v-z0)*sgn
                if 0<t<L_: ts.add(float(t))
        ts=np.array(sorted(ts));ts=ts[np.r_[True,np.diff(ts)>.05]];P=[]
        for t in ts: a,b=(a0,b0+sgn*t) if ax else (a0+sgn*t,b0);p=F.w(a,b);p[1]=yf(b)+(0. if ax else .02);P.append(p)
        P=np.array(P)
        for i,e in zip((0,-1),ends):
            if e is not None: w=np.clip(1-np.abs(ts-ts[i])/24,0,1);P[:,1]+=(e-P[i,1])*w
        def cut(p,n,F=F,ax=ax,O_=O_,W=W):
            a,b=F.ab(p[XZ])
            if F is KB and a<-189: return True
            da,db=F.d@n[XZ],F.r@n[XZ]
            for z in O_:
                if ax:   # この通りは b 向き、相手は a 向き
                    if abs(b-z[2])<z[5]/2 and min(z[1],z[3])-.5<a+da*(W/2+1.)<max(z[1],z[3])+.5: return True
                elif abs(a-z[1])<z[5]/2 and min(z[2],z[4])-.5<b+db*(W/2+1.)<max(z[2],z[4])+.5: return True
            return False
        road(P,W,mark,sw,cut=cut)
def row(F,fixed,axis,t0,t1,inw,pick,yf,rg,gap=(.8,2.6)):
    """通りの片側に並べる。axis 'a'：a に沿う通り（b=fixed が建物の正面）、inw＝奥の向き ±1"""
    t=t0;n=0
    while t<t1-6:
        l=TK.L();o=pick(rg)(l,rg);w0,w1,dp=o[:3];ok=False
        while t+w0+w1<t1:
            c=t+w0;q=(c-w0,c+w1,*sorted((fixed,fixed+inw*dp)));z=q if axis=='a' else (*q[2:],*q[:2])
            C=cells(F,*z)
            if not(C&occ): ok=True;break
            t+=1.5
        if not ok: break
        occ.update(C);a,b=(c,fixed) if axis=='a' else (fixed,c);bb=b+inw*dp/2 if axis=='a' else b;y=float(yf(b if axis=='a' else c))+.12;put(l,F,a,b,(0,inw) if axis=='a' else (inw,0),y);n+=1;t=c+w1+rg.uniform(*gap)
    return n
rg=np.random.default_rng(1225);ch=lambda L_,p:(lambda r_:L_[r_.choice(len(L_),p=np.array(p)/sum(p))])
CTR=ch([TK.office,TK.zak,TK.shop,TK.mansion,TK.konbini,TK.parking],[4,5,3,2,.6,.6]);MID=ch([TK.zak,TK.shop,TK.house,TK.mansion,TK.parking,TK.park],[3,3,4,1.4,.6,.4]);RES=ch([TK.house,TK.shop,TK.mansion,TK.park],[8,1,.8,.4]);OLD=ch([TK.machiya,TK.house,TK.shop],[4,4,1.5])
yk=lambda b:YK;hw=[ground_at(O,np.array([KB.w(-184,-34)[XZ]]),9)[0]]
occ|=cells(KB,-26,26,-33,-8);occ|=cells(HJ,-26,26,8,32)
print('既存の道の高さ',hw)
eK=3.37
street(KB,-198,-34,104,-34,9.,yk,ends=(eK,None));street(KB,-160,-100,104,-100,7.,yk);street(KB,-160,-164,104,-164,7.,yk)
street(KB,0,-34,0,-164,12.,yk,3.2)
for a in(-150,-76,70): street(KB,a,-34,a,-164,6.,yk,1.8)
hq=lambda b:float(HP(b))
street(HJ,-74,36,104,36,9.,hq);street(HJ,-74,102,104,102,7.,hq);street(HJ,0,36,0,176,14.,hq,3.6);street(HJ,-74,164,104,164,7.,hq)
for a in(-62,62): street(HJ,a,36,a,164,6.,hq,1.8)
lay()
# 広場
for F,s,yf in((KB,-1,yk),(HJ,1,hq)):
    R=F.o[1]
    for a in np.arange(-26,26,6.5):
        for u0,u1 in((20,24),(24,29.2)):
            q=[F.w(a,s*u0),F.w(a+6.5,s*u0),F.w(a+6.5,s*u1),F.w(a,s*u1)]
            for p,u in zip(q,(u0,u0,u1,u1)): p[1]=yf(s*u if s>0 else 0)+.13
            f_=.94+.08*((int(a//6.5)+u0//4)%2);B.quad(*q,tuple(int(v*f_) for v in(196,190,178)),(0,1,0))
    for a in(-20,-13,13,20): l=TK.L();TK.tree(l,rg,0,0,0,5.6);put(l,F,a,s*26,(0,s),yf(s*26)+.1)
# 店と家
n=0
occ|=cells(KB,80,100,-150,-108)
n+=row(KB,-41.2,'a',-146,100,-1,CTR,yk,rg);n+=row(KB,-26.8,'a',-172,-28,1,MID,yk,rg);n+=row(KB,-26.8,'a',28,100,1,MID,yk,rg)
for s,p in((1,CTR),(-1,CTR)): n+=row(KB,s*10.05,'b',-160,-41,s,p,yk,rg)
n+=row(KB,-94,'a',-146,100,1,MID,yk,rg);n+=row(KB,-106,'a',-146,100,-1,MID,yk,rg);n+=row(KB,-158,'a',-146,100,1,RES,yk,rg)
for a in(-150,-76,70):
    for s in(1,-1): n+=row(KB,a+s*6.05,'b',-158,-42,s,RES,yk,rg)
print('神戸の建物',n);m=0
m+=row(HJ,43.2,'a',-72,100,1,CTR,hq,rg);m+=row(HJ,28.9,'a',28,100,-1,MID,hq,rg);m+=row(HJ,28.9,'a',-60,-28,-1,MID,hq,rg)
for s in(1,-1): m+=row(HJ,s*11.2,'b',43,160,s,ch([TK.zak,TK.shop,TK.office,TK.machiya],[4,3,1.4,2]),hq,rg)
m+=row(HJ,96,'a',-72,100,-1,MID,hq,rg);m+=row(HJ,108,'a',-72,100,1,OLD,hq,rg);m+=row(HJ,158,'a',-72,100,-1,OLD,hq,rg)
for a in(-62,62):
    for s in(1,-1): m+=row(HJ,a+s*6.05,'b',43,158,s,OLD,hq,rg)
m+=row(HJ,170,'a',50,104,1,OLD,hq,rg);m+=row(HJ,170,'a',-74,-50,1,OLD,hq,rg);print('姫路の建物',m)
# 並木
for a in(-9.,9.):
    for b in np.arange(50,158,11.):
        if min(abs(b-102),abs(b-36))>7: l=TK.L();TK.tree(l,rg,0,0,0,5.2,(120,148,70));put(l,HJ,a,b,(0,1),hq(b)+.14)
# ---- 姫路城：大天守と小天守 3 つを廊下でつなぐ
l=TK.L();ST_=(168,162,148);RF=(108,116,124);WL=(244,243,238);y=9.5
LD.ishigaki(l,-31,31,6,58,4.2,c=ST_);LD.ishigaki(l,-22,22,17,54,9.5,c=ST_) if True else None
top=LD.keep(l,-10.2,10.2,31,48,y,6,WL,RF,5.4)
for x,z,nn,hh in((-16.5,25,3,4.2),(-17,45,3,4.2),(16.5,24.5,2,4.4)): LD.keep(l,x-4,x+4,z-3.8,z+3.8,y,nn,WL,RF,hh)
for x0,x1,z0,z1 in((-19,-14.2,28.8,41.2),(-12.5,-10.2,43,47),(-12.5,12.5,22.6,26.6)): l.box(x0,x1,y,y+4.2,z0,z1,WL,True);TK.gable(l,x0,x1,z0,z1,y+4.2,1.7,RF,WL,.6,ax='z' if z1-z0>x1-x0 else 'x')
for x0,x1,z0,z1 in((-30.4,30.4,6.4,7.),(-30.4,-29.8,7,57),(29.8,30.4,7,57)):   # 塀
    if z1-z0<1:
        for u,v in((x0,-4.5),(4.5,x1)): l.box(u,v,4.2,6.3,z0,z1,WL,True);l.box(u,v,6.3,6.6,z0-.3,z1+.3,RF,False)
    else: l.box(x0,x1,4.2,6.3,z0,z1,WL,True);l.box(x0-.3,x1+.3,6.3,6.6,z0,z1,RF,False)
l.quad((-4,.0,-6),(4,.0,-6),(4,4.25,7.5),(-4,4.25,7.5),(182,176,162),(0,1,-.5),True)      # 大手の坂
l.quad((-3,4.2,11),(3,4.2,11),(3,9.55,20.5),(-3,9.55,20.5),(182,176,162),(0,1,-.5),True)
for s in(-1,1): l.box(s*4.2-.4,s*4.2+.4,4.2,9.2,6.2,8.,(84,66,50),True)
l.box(-5,5,8.2,11.2,5.8,8.6,WL,False,'tbnsew');TK.gable(l,-5,5,5.8,8.6,11.2,1.8,RF,WL,.8)
for x,z in((-26,11),(-24,53),(25,12),(26,50),(-27,30),(27,30),(-14,11),(15,11)): TK.tree(l,rg,x,z,4.2,7.,(236,178,192))
for x in(-34,-22,22,34): TK.tree(l,rg,x,-1,0,7.5,(236,178,192))
l.text('姫路城',-8.5,1.2,-5.9,.9,(60,40,30));l.box(-9.9,-7.1,.4,2.3,-5.85,-5.7,(214,196,160),False)
for x,z in((-9,2),(9,2),(-24,12),(24,12)): l.light(x,3,z,18,(9,8,6))
HB=float(HP(176));put(l,HJ,0,178,(0,1),HB);print('姫路城の高さ',round(top+HB,1),HJ.w(0,218).round(1))
p=HJ.w(0,171.5);p[1]=float(HP(171.5))+.1;marker(B,p,'Himeji Castle',3)
# 神戸：海側に観覧車、赤れんがの倉庫
l=TK.L();cx=0;Rr=17.;cy=20.
for s in(-1,1):
    for t in(-1,1): l.beam((t*9,0,s*3.2),(0,cy,s*1.6),.7,(238,238,234),True)
    for i in range(24): a,b=i*2*math.pi/24,(i+1)*2*math.pi/24;l.beam((Rr*math.cos(a),cy+Rr*math.sin(a),s*1.3),(Rr*math.cos(b),cy+Rr*math.sin(b),s*1.3),.28,(214,74,60));l.beam((0,cy,s*1.3),(Rr*math.cos(a),cy+Rr*math.sin(a),s*1.3),.1,(238,238,234))
for i in range(24): a=i*2*math.pi/24;x,y_=(Rr+.2)*math.cos(a),cy+(Rr+.2)*math.sin(a);l.beam((x,y_,-1.3),(x,y_,1.3),.12,(120,126,132));l.box(x-1.,x+1.,y_-2.6,y_-.5,-1.,1.,[(226,86,70),(240,180,60),(70,140,200),(90,170,110)][i%4],False,'tbnsew')
l.box(-12,12,-1,.3,-6,6,(186,182,172),True);l.box(-2.5,2.5,.3,3.,-5.4,-3.4,(70,120,170),True);l.light(0,cy,-3,30,(12,6,5));put(l,KB,88,-128,(1,0),YK+.02)
l=TK.L();LD.renga_soko(l,rg);put(l,KB,-112,-133,(0,-1),YK+.02) if False else None
B.tris(V.P,V.C,False,True);B.tris(VP.P,[(0,0,0)]*len(VP.P),True,False)
for i,(x,y,z,rr,c) in enumerate(LT):
    if i<70: lamp(B,(x,y,z),200+i,c,rr)
# ---- 姫路の留置（駅の先）：列車の作業台 2×3
E=S[-1];u=HJ.d;fl=HJ.o[1]-.35;L_=E-HJ.s0
B.box(HJ.w(L_+7.5,0)[XZ],HJ.d,HJ.r,6.4,6.,fl-1.6,fl,CONW,True,(186,184,176))
for k,b in enumerate((-2.35,2.35)):
    B.box(HJ.w(L_-.4,b)[XZ],HJ.d,HJ.r,.4,1.3,HJ.o[1]-.6,HJ.o[1]+1.,(206,64,48),True)
    for j in range(3):
        c=HJ.w(L_-17-28*j,b,3.);bq=HJ.w(L_+4+3.*j,b*1.25);bq[1]=fl;bench(B,bq,u,c,u,k*3+j+1);z=bq-np.array([u[0],0,u[1]])*1.;B.box(z[XZ],u,HJ.r,.03,.04,fl,fl+2.2,STL,False);B.box(z[XZ],u,HJ.r,.03,.62,fl+2.05,fl+2.5,BLUE,False);text(B,f'{k+1}-{j+1}',z+np.array([u[0]*.05,2.275,u[1]*.05]),u,.34,WH,1.1)
print('留置の範囲の端',L_-17-56-12.5)
B.save(O)
