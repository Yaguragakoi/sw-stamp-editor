# 鳥飼の車両基地の構造物：出庫線の高架、敷地、作業台、検修庫、詰所、架線
import sys;sys.path[:0]=['/home/claude/trk'];from kit import *;import json
O=sys.argv[1];J=json.load(open('/home/claude/trk/tori.json'));B0,d0,r0,L0=(np.array(J[k]) for k in('B0','d0','r0','L0'));YD,SP,LEN=J['YD'],J['SP'],J['LEN'];K=(6,9)
W=lambda a,b,h=0.:np.array([B0[0]+d0[0]*a+r0[0]*b,YD+h,B0[2]+d0[1]*a+r0[1]*b])
from scipy.spatial import cKDTree
KD=cKDTree(np.concatenate([np.linspace(a,b,6) for a,b in zip(L0[:-1],L0[1:])])[:,XZ])
top=lambda a:np.minimum(27.,np.maximum(4.5,(a-6)*.158+7.5))
def inside(q): w=q-B0[XZ];a=w@d0;b=w@r0;return ((a>-8)&(a<LEN+24)&(b>-6)&(b<top(a)+2))|((a>LEN-120)&(a<LEN+20)&(b>20)&(b<44))|(KD.query(q)[0]<4.2)
clear(O,K,r'sw_town/.*x1|sw_forest',inside)
import stretch as ST
B=Obj('sxt','sw_land','tori')
# 門形の架線柱（本線）の北の足が出庫線にかかる所：外へ
T_,N=tris(O,K);m=np.array(['poles_0' in x for x in N]);uq,ix,n,lb=comps(T_[m]);LEG=[(uq[lb==i].min(0),uq[lb==i].max(0)) for i in range(n)];LEG=[((a+b)/2) for a,b in LEG if b[1]-a[1]>5 and np.ptp([a[0],b[0]])<1]
LEG=np.array(LEG)
for q in LEG[KD.query(LEG[:,XZ])[0]<2.9]:
    o=min((p for p in LEG if 6<np.hypot(*(p-q)[XZ])<16),key=lambda p:abs(np.hypot(*(p-q)[XZ])-10.5));dn=KD.query(q[XZ])[0];print('柱を外へ',q.round(1),'線路から',round(float(dn),2));ST.stretch(O,K,'poles_0',o[XZ],q[XZ],3.6 if dn<2.2 else 2.4)
# 出庫線の高架。はじめは本線の高架の上
S=np.r_[0,np.cumsum(np.hypot(*np.diff(L0[:,XZ],axis=0).T))];J_=np.array([T for T in L0])
T=Trk(O);ln=[(T.p[a],T.p[b]) for a,b in T.segs() if a[0]==K and '_xc' not in a[1] and '_xc' not in b[1] and T.p[a][1]>9]
MA=cKDTree(np.concatenate([np.linspace(a,b,12) for a,b in ln])[:,XZ]);dm=MA.query(L0[:,XZ])[0];i0=int(np.argmax(dm>1.0));print('高架のはじまり',i0,S[i0].round())
road=lambda p:not np.any([bool(re.search('_h1|_k1',x)) for x in N[(np.abs(T_.mean(1)[:,XZ]-p[XZ])<5).all(1)]])
i1=len(L0)-1
deck(B,O,L0[i0:i1+1],near=lambda i,s:(s<0 and dm[i0+i]<6.),ok=lambda p:MA.query(p[XZ])[0]>5.4 and road(p))
# 敷地（砂利）
rng=np.random.default_rng(5);GA=(150,146,138);A=np.r_[np.arange(-4,LEN+1,8.),LEN+1]
for a0,a1 in zip(A[:-1],A[1:]):
    bs0=np.linspace(-4,top(a0),5);bs1=np.linspace(-4,top(a1),5)
    for j in range(4): f_=rng.uniform(.95,1.03);c=tuple(int(v*f_) for v in GA);B.quad(W(a0,bs0[j],-.62),W(a1,bs1[j],-.62),W(a1,bs1[j+1],-.62),W(a0,bs0[j+1],-.62),c,(0,1,0))
    for z0,z1,sg in((bs0[0],bs1[0],-1),(bs0[-1],bs1[-1],1)): B.quad(W(a0,z0,-.62),W(a1,z1,-.62),W(a1,z1+sg*1.6,-1.7),W(a0,z0+sg*1.6,-1.7),(138,140,112),(r0[0]*sg,1,r0[1]*sg))
B.quad(W(-4,-4,-.62),W(-4,top(-4),-.62),W(-7,top(-4),-1.7),W(-7,-4,-1.7),(138,140,112),(-d0[0],1,-d0[1]))
# バラスト
from bed import bed
seg=[(T.p[a],T.p[b]) for a,b in T.segs() if '_xc' in a[1] and '_xc' in b[1] and T.p[a][1]<YD+.01]
for a,b in seg:
    d=(b-a)[XZ];l=np.hypot(*d);n=np.array([-d[1],0,d[0]])/l
    B.quad(a-n*1.7+[0,-.485,0],b-n*1.7+[0,-.485,0],b+n*1.7+[0,-.485,0],a+n*1.7+[0,-.485,0],(122,117,111),(0,1,0),False)
box=lambda a0,a1,b0,b1,h0,h1,c,hit=True,top=None,bot=False:B.box(W((a0+a1)/2,(b0+b1)/2)[XZ],d0,r0,(a1-a0)/2,(b1-b0)/2,YD+h0,YD+h1,c,hit,top,bot)
# 作業台の床
FL=-.35;NC=[10,9,8,7,6];P=28.;q0,q1=LEN+.8,LEN+15.6;vl,vr=-4.,27.
box(q0,q1,vl,vr,-2.4,FL,CON,top=(186,184,176));B.quad(W(q0,vl,FL+.02),W(q0+.25,vl,FL+.02),W(q0+.25,vr,FL+.02),W(q0,vr,FL+.02),YEL,(0,1,0),False)
B.quad(W(q1,vl,FL),W(q1,vr,FL),W(q1+3.2,vr,FL-1.1),W(q1+3.2,vl,FL-1.1),CON,(0,1,0))
for b in(vl+.06,vr-.06):
    for h in(.55,1.05): box(q0,q1,b-.05,b+.05,FL+h-.04,FL+h+.04,STL,False)
    for a in np.arange(q0+.1,q1,2.4): box(a-.05,a+.05,b-.05,b+.05,FL,FL+1.09,STL,False)
    B.box(W((q0+q1)/2,b)[XZ],d0,r0,(q1-q0)/2,.05,YD+FL,YD+FL+1.1,STL,True) if False else None
box(q0+.35,q0+.6,vl+.3,vr-.3,FL+4.35,FL+5.5,BLUE)
for b in(vl+.5,7.,17.,vr-.5): box(q0+.36,q0+.6,b-.12,b+.12,FL,FL+4.4,STL)
text(B,'鳥飼 車両基地',W(q0+.63,(vl+vr)/2,FL+4.93),d0,.85,WH,20);text(B,'鳥飼 車両基地',W(q0+.32,(vl+vr)/2,FL+4.93),-d0,.85,WH,20)
num=0
for i,nc in enumerate(NC):
    v=SP*i;ac=3 if i in(0,4) else 2;vc=v+(-.6 if i==0 else 1.4 if i==4 else 0);box(q0+.4,q0+.56,vc-1.5,vc+1.5,FL+3.1,FL+3.9,WH,False);text(B,f'{i+1}番線 {nc}両',W(q0+.58,vc,FL+3.5),d0,.5,BLUE,2.8)
    for j in range(nc):
        r,s=divmod(j,ac);bq=q0+2.6+r*2.75;bv=vc+(s-(ac-1)/2)*(2.5 if ac==3 else 2.6);num+=1
        bench(B,W(bq,bv,FL),d0,W(LEN-17-P*j,v,3.),d0,num)
        box(bq-1.02,bq-.95,bv-.04,bv+.04,FL,FL+2.2,STL,False);box(bq-1.0,bq-.94,bv-.62,bv+.62,FL+2.05,FL+2.5,BLUE,False);text(B,f'{i+1}-{j+1}',W(bq-.93,bv,FL+2.275),d0,.34,WH,1.1)
print('作業台',num,'いちばん後ろの範囲の端 a',[LEN-17-P*(n-1)-12.5 for n in NC])
# 車止め
for i in range(5): v=SP*i;box(LEN-.8,LEN-.1,v-1.3,v+1.3,-.6,1.0,(206,64,48));box(LEN-.85,LEN-.05,v-1.32,v+1.32,.4,.65,WH,False)
# 検修庫：3・4 番線をまたぐ
CR=(226,226,220);RF=(120,130,140);GLS=(70,96,120);s0,s1=LEN-92,LEN-22;b0,b1=11-2.75,16.5+2.75;ea,ri=7.6,9.8;mid=(b0+b1)/2
for b,sg in((b0,-1),(b1,1)):
    box(s0,s1,min(b,b+sg*.3),max(b,b+sg*.3),-.9,ea,CR);box(s0,s1,min(b+sg*.3,b+sg*.36),max(b+sg*.3,b+sg*.36),1.6,2.0,BLUE,False)
    for a in np.arange(s0+4,s1-4,7): box(a,a+4.2,min(b+sg*.3,b+sg*.35),max(b+sg*.3,b+sg*.35),3.6,5.6,GLS,False);box(a,a+4.2,min(b,b-sg*.05),max(b,b-sg*.05),3.6,5.6,GLS,False)
for e0,e1,n in((s0-.8,s1+.8,1),):
    for b,sg in((b0-.8,-1),(b1+.8,1)):
        B.quad(W(e0,b,ea-.1),W(e1,b,ea-.1),W(e1,mid,ri),W(e0,mid,ri),RF,(r0[0]*sg*.2,1,r0[1]*sg*.2));B.quad(W(e0,b,ea-.3),W(e1,b,ea-.3),W(e1,mid,ri-.2),W(e0,mid,ri-.2),(206,208,208),(0,-1,0),False);B.quad(W(e0,b,ea-.3),W(e1,b,ea-.3),W(e1,b,ea-.1),W(e0,b,ea-.1),RF,(r0[0]*sg,0,r0[1]*sg),False)
for a,sg in((s0,-1),(s1,1)):
    box(a-.12,a+.12,b0-.3,b1+.3,6.4,ea,CR)
    for g in(1,-1): B.tri(W(a+g*.12,b0,ea),W(a+g*.12,b1,ea),W(a+g*.12,mid,ri-.15),CR,False,True,(d0[0]*g,0,d0[1]*g))
    text(B,'鳥飼',W(a+sg*.16,mid,8.4),d0*sg,1.1,BLUE,6)
    for b in(b0-.3,mid,b1+.3): box(a-.25,a+.25,b-.3,b+.3,-.9,6.4,(200,170,60))
for a in np.arange(s0+6,s1-3,12):
    for v in(11.,16.5): box(a-1.4,a+1.4,v-.12,v+.12,7.0,7.1,(252,250,236),False)
# 詰所（3 階）と駐車場
a0,a1,w0,w1=LEN-74,LEN-36,31.,40.;box(a0-4,a1+22,28.6,43,-2.2,-.45,(128,128,124),top=(112,114,116));box(a0,a1,w0,w1,-.5,9.8,CR,top=(170,172,172));box(a0-.3,a1+.3,w0-.3,w1+.3,9.8,10.3,BLUE);box(a0+6,a0+10,w0+3,w1-2,10.3,11.8,(190,194,198))
for f in(.4,3.5,6.6):
    for a in np.arange(a0+1.5,a1-2,3.4):
        for b,sg in((w0,-1),(w1,1)):
            if not(f<1 and abs(a-(a0+a1)/2)<3): box(a,a+2.2,min(b,b+sg*.05),max(b,b+sg*.05),f+.3,f+1.9,GLS,False)
box((a0+a1)/2-1.6,(a0+a1)/2+1.6,w0-.06,w0,-.45,2.2,DRK,False);box((a0+a1)/2-2.4,(a0+a1)/2+2.4,w0-1.8,w0,2.5,2.75,BLUE)
for a in np.arange(a1+3,a1+20,2.8): B.quad(W(a-.06,31,-.43),W(a+.06,31,-.43),W(a+.06,36,-.43),W(a-.06,36,-.43),WH,(0,1,0),False)
# 照明塔
for n,(a,b) in enumerate(((60.,-3.),(150.,-3.),(240.,-3.),(LEN-4,24.8))):
    box(a-.2,a+.2,b-.2,b+.2,-1,13,STL);box(a-1.6,a+1.6,b-.3,b+.3,13,13.6,(90,96,104));box(a-1.5,a+1.5,b-.33,b+.33,13.05,13.45,(252,250,236),False);lamp(B,W(a,b,12.6),n)
# 架線：出庫線は片持ち、構内は門形
import kit;kit.TRK=alltracks(T);P1=np.r_[L0[i0+3:],[W(4,0)]];catenary(B,P1,off=3.0,side=1)
LN=[lambda a,k=k:SP*k for k in range(5)];st=[8,57,92,127,161]
for a in np.arange(66,LEN-6,45.):
    if s0-4<a<s1+4: continue
    bt=max(SP*k for k in range(5) if a>=st[k]-6)+3.1 if a>st[1] else 8.;bt=min(max(bt,(a-12)*.1584+3.3 if a<158 else 0),25.2);b_=-2.9
    for b in(b_,bt): beam(B,W(a,b,-.8),W(a,b,7.4),.3)
    beam(B,W(a,b_,7.2),W(a,bt,7.2),.16);beam(B,W(a,b_,6.5),W(a,bt,6.5),.12);nn=max(2,int((bt-b_)/1.8))
    for i in range(nn): x0=b_+(bt-b_)*i/nn;x1=b_+(bt-b_)*(i+1)/nn;beam(B,W(a,x0,6.5 if i%2 else 7.2),W(a,x1,7.2 if i%2 else 6.5),.07)
for k in range(5):
    q=np.r_[np.arange(st[k],LEN-3,18.),LEN-3]
    for a,b in zip(q[:-1],q[1:]): wire(B,W(a,SP*k,5.15),W(b,SP*k,5.15));wire(B,W(a,SP*k,6.2),W(b,SP*k,6.2))
marker(B,W(q1-1.2,12,FL),'Torikai Shinkansen Depot',1)
B.save(O)
