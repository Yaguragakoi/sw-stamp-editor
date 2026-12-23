# 街の部品（軽いポリゴン）。局所座標：x=通りに沿う、z=通りから奥へ、y=上。正面は z=0
import sys,math;sys.path[:0]=['/home/claude/models','/home/claude/town']
import numpy as np,geo
from glyphs import text
class L:
    def __init__(s): s.V=geo.Soup();s.P=geo.Soup();s.T=[];s.TC=[];s.LT=[]
    def box(s,x0,x1,y0,y1,z0,z1,c,hit=True,faces='tnsew',top=None):
        geo.box(s.V,x0,x1,y0,y1,z0,z1,c,faces,top)
        if hit: geo.box(s.P,x0,x1,y0,y1,z0,z1,c,'tnsew')
    def quad(s,a,b,c,d,col,want,hit=False):
        s.V.quad(a,b,c,d,col,want)
        if hit: s.P.quad(a,b,c,d,col,want)
    def tri(s,a,b,c,col,want): s.V.tri(a,b,c,col,want)
    def flat(s,x0,x1,z0,z1,y,c,hit=False): s.quad((x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1),c,(0,1,0),hit)
    def pane(s,f,a,b,y0,y1,p,c):
        """壁に貼る板。f：'s'(z=p,正面) 'n' 'e' 'w'。a,b は横の範囲"""
        if f=='s': s.quad((a,y0,p),(b,y0,p),(b,y1,p),(a,y1,p),c,(0,0,-1))
        elif f=='n': s.quad((a,y0,p),(b,y0,p),(b,y1,p),(a,y1,p),c,(0,0,1))
        elif f=='e': s.quad((p,y0,a),(p,y0,b),(p,y1,b),(p,y1,a),c,(1,0,0))
        else: s.quad((p,y0,a),(p,y0,b),(p,y1,b),(p,y1,a),c,(-1,0,0))
    def cyl(s,x,z,r,y0,y1,c,n=10,hit=False,**k):
        geo.cyl(s.V,x,z,r,y0,y1,c,n,**k)
        if hit: geo.cyl(s.P,x,z,r,y0,y1,c,6)
    def beam(s,a,b,w,c,hit=False,h=None):
        geo.beam(s.V,a,b,w,c,h)
        if hit: geo.beam(s.P,a,b,w,c,h)
    def text(s,t,x,y,z,H,c,face='s',vertical=False,mx=None):
        g=text(t,vertical);W=np.ptp(g[:,:,0]);h=H if mx is None else min(H,mx/W);g=g*h
        for t3 in g:
            if face=='s': q=[(x+a,y+b,z) for a,b in t3];w=(0,0,-1)
            elif face=='n': q=[(x-a,y+b,z) for a,b in t3];w=(0,0,1)
            elif face=='e': q=[(x,y+b,z+a) for a,b in t3];w=(1,0,0)
            else: q=[(x,y+b,z-a) for a,b in t3];w=(-1,0,0)
            s.V.tri(*q,c,w)
    def light(s,x,y,z,r,c): s.LT.append((x,y,z,r,c))
    def place(s,c,ez,y,V,P,LT):
        """c：世界の (x,z)、ez：奥への単位ベクトル"""
        ez=np.asarray(ez,float);ex=np.array([ez[1],-ez[0]])
        for A,B in((s.V,V),(s.P,P)):
            if not A.P: continue
            T=A._a if hasattr(A,'_a') and len(A._a)==len(A.P) else np.array(A.P);A._a=T;q=np.stack([c[0]+ex[0]*T[...,0]+ez[0]*T[...,2],T[...,1]+y,c[1]+ex[1]*T[...,0]+ez[1]*T[...,2]],-1);B.P+=list(q);B.C+=A.C
        for x,yy,z,r,co in s.LT: LT.append((c[0]+ex[0]*x+ez[0]*z,yy+y,c[1]+ex[1]*x+ez[1]*z,r,co))
def sh(c,k): return tuple(int(min(255,max(0,v*k))) for v in c)
WALL=[(232,226,212),(222,214,198),(240,238,232),(206,200,188),(214,206,186),(196,186,168),(226,220,214),(188,180,166),(212,218,220)]
ROOF=[(64,68,76),(78,72,68),(92,76,66),(54,62,72),(110,72,58),(84,92,100),(70,84,92),(120,84,62)]
GLS=(76,104,122);GLN=(236,220,160);CONC=(172,170,164);ASP=(78,80,84);WHT=(236,236,230)
BRT=[(206,64,54),(38,110,176),(232,170,44),(48,138,88),(140,70,130),(226,112,48),(60,64,72)]
def wpane(l,f,a,b,y0,y1,p,c,fr=(226,224,216),bar=True,t=.07):
    """窓：枠＋ガラス＋まんなかの桟"""
    s=-1 if f in'sw' else 1;l.pane(f,a-t,b+t,y0-t,y1+t,p+s*.04,fr);l.pane(f,a,b,y0,y1,p+s*.075,c)
    if bar and b-a>.95: m=(a+b)/2;l.pane(f,m-.03,m+.03,y0,y1,p+s*.095,fr)
def win(l,r,f,a,b,y0,y1,p,n,c=None,w=.62,lit=.12):
    """帯を n 枚の窓に（枠つき）"""
    s=(b-a)/n;q=c is not None and sum(c)<240;fr=(70,72,76) if q else (226,224,216) if r.random()<.7 else (120,112,104)
    for i in range(n): m=a+s*(i+.5);wpane(l,f,m-s*w/2,m+s*w/2,y0,y1,p,c or (GLN if r.random()<lit else GLS),fr,s*w<2.6)
def ac(l,x,y,z,s=-1): l.box(x-.4,x+.4,y,y+.56,min(z,z+s*.3),max(z,z+s*.3),(214,214,208),False,'tnsew');l.pane('s' if s<0 else 'n',x-.3,x+.12,y+.08,y+.48,z+s*.32,(110,112,112))
def tree(l,r,x,z,y,h,col=(92,128,66),low=False):
    g=r.uniform(.9,1.1);l.box(x-.12,x+.12,y-.3,y+h*.45,z-.12,z+.12,(98,78,58),False,'nsew');c=sh(col,g);k=6;a0=r.uniform(0,6);R=h*.31
    q=lambda f,rr,o:[(x+R*rr*r.uniform(.88,1.12)*math.cos(a0+(i+o)*2*math.pi/k),y+h*f+r.uniform(-.03,.03)*h,z+R*rr*r.uniform(.88,1.12)*math.sin(a0+(i+o)*2*math.pi/k)) for i in range(k)]
    A,B=q(.52,1.,0),q(.78,.72,.5);t=(x,y+h,z);b=(x,y+h*.33,z);w=lambda *v:(sum(e[0] for e in v)/len(v)-x,sum(e[1] for e in v)/len(v)-y-h*.62,sum(e[2] for e in v)/len(v)-z)
    for i in range(k):
        n=(i+1)%k;l.tri(A[i],A[n],B[i],sh(c,.92+.05*(i%2)),w(A[i],A[n],B[i]));l.tri(A[n],B[n],B[i],sh(c,1.+.04*(i%2)),w(A[n],B[n],B[i]));l.tri(B[i],B[n],t,sh(c,1.08+.04*(i%2)),w(B[i],B[n],t));l.tri(A[i],A[n],b,sh(c,.7),(w(A[i],A[n],b)[0],-1,w(A[i],A[n],b)[2]))
def pinecone(l,r,x,z,y,h,col=(58,92,56)):
    l.box(x-.12,x+.12,y-.3,y+h*.3,z-.12,z+.12,(92,74,56),False,'nsew');k=5
    for lo,hi,R in((.22,.72,.24),(.5,1.,.17)):
        P=[(x+h*R*math.cos(i*2*math.pi/k),y+h*lo,z+h*R*math.sin(i*2*math.pi/k)) for i in range(k)]
        for i in range(k): p,q=P[i],P[(i+1)%k];l.tri(p,q,(x,y+h*hi,z),sh(col,.95+.1*(i%2)),(p[0]+q[0]-2*x,.6,p[2]+q[2]-2*z))
CAR=[(236,236,234),(190,194,198),(48,52,58),(150,40,40),(50,84,140),(214,206,190),(90,110,96)]
def car(l,r,x,z,ax='z',y=0.,kei=None):
    """飾りの車：すぼんだ窓まわり・丸い車輪・灯火（当たり判定は箱ひとつ）"""
    c=CAR[r.integers(7)];kei=r.random()<.4 if kei is None else kei;h,w=(1.7,.74) if kei else (2.2,.87);H=1.66 if kei else 1.44;m=.86 if not kei else .98
    P=(lambda a,u,q:(x+u,y+q,z+a)) if ax=='z' else (lambda a,u,q:(x+a,y+q,z+u));N=(lambda a,u,q:(u,q,a)) if ax=='z' else (lambda a,u,q:(a,q,u))
    def Q(A,B,C_,D,col,n): l.quad(P(*A),P(*B),P(*C_),P(*D),col,N(*n))
    g=(50,62,74);b0=.3;k=.93;f0,f1,r1,r0=(-h*.42,-h*.12,h*.52,h*.8) if not kei else (-h*.62,-h*.36,h*.86,h*.96)
    for s in(-1,1):
        Q((-h,s*w*k,b0),(h,s*w*k,b0),(h,s*w*k,m-.05),(-h,s*w*k,m-.1),c,(0,s,0));Q((-h,s*w*k,m-.1),(h,s*w*k,m-.05),(h*.97,s*w*.9,m),(-h*.97,s*w*.9,m-.04),sh(c,1.05),(0,s,.6))
        Q((f0,s*w*.9,m),(r0,s*w*.9,m),(r1,s*w*.74,H-.04),(f1,s*w*.74,H-.04),g,(0,s,.25));Q((h*.12,s*w*.905,m),(h*.12+.09,s*w*.905,m),(h*.12+.09,s*w*.755,H-.04),(h*.12,s*w*.755,H-.04),c,(0,s,.25))
        for a in(-h*.62,h*.62):
            R=.31;K=8;V=[(R*math.cos(t*2*math.pi/K),R*math.sin(t*2*math.pi/K)) for t in range(K)]
            for t in range(K): p,q=V[t],V[(t+1)%K];l.tri(P(a,s*(w*k+.03),R),P(a+p[0],s*(w*k+.03),R+p[1]),P(a+q[0],s*(w*k+.03),R+q[1]),(34,34,36) if t%2 else (66,68,72),N(0,s,0))
        Q((-h-.02,s*w*.5,.55),(-h-.02,s*w*.86,.55),(-h-.02,s*w*.86,.72),(-h-.02,s*w*.5,.72),(246,244,226),(-1,0,0));Q((h+.02,s*w*.55,.6),(h+.02,s*w*.88,.6),(h+.02,s*w*.88,.78),(h+.02,s*w*.55,.78),(190,40,36),(1,0,0))
    Q((-h,-w*k,b0),(-h,w*k,b0),(-h,w*k,m-.1),(-h,-w*k,m-.1),sh(c,.94),(-1,0,0));Q((h,-w*k,b0),(h,w*k,b0),(h,w*k,m-.05),(h,-w*k,m-.05),sh(c,.94),(1,0,0))
    Q((-h,-w*k,m-.1),(-h,w*k,m-.1),(-h*.97,w*.9,m-.04),(-h*.97,-w*.9,m-.04),sh(c,1.02),(-.6,0,1));Q((-h*.97,-w*.9,m-.04),(-h*.97,w*.9,m-.04),(f0,w*.9,m),(f0,-w*.9,m),sh(c,1.08),(0,0,1));Q((r0,-w*.9,m),(r0,w*.9,m),(h*.97,w*.9,m),(h*.97,-w*.9,m),sh(c,1.08),(0,0,1));Q((h,-w*k,m-.05),(h,w*k,m-.05),(h*.97,w*.9,m),(h*.97,-w*.9,m),sh(c,1.02),(.6,0,1));Q((f0,-w*.9,m),(f0,w*.9,m),(f1,w*.74,H-.04),(f1,-w*.74,H-.04),g,(-1,0,.5));Q((r0,-w*.9,m),(r0,w*.9,m),(r1,w*.74,H-.04),(r1,-w*.74,H-.04),g,(1,0,.5));Q((f1,-w*.76,H),(f1,w*.76,H),(r1,w*.76,H),(r1,-w*.76,H),c,(0,0,1))
    if ax=='z': geo.box(l.P,x-w,x+w,y,y+H,z-h,z+h,c,'tnsew')
    else: geo.box(l.P,x-h,x+h,y,y+H,z-w,z+w,c,'tnsew')
def gable(l,x0,x1,z0,z1,y,h,c,wc,o=.45,ax='x'):
    if ax=='x':
        m=(z0+z1)/2;a,b=(x0-o,x1+o)
        for z,s in((z0-o,-1),(z1+o,1)): l.quad((a,y-.12,z),(b,y-.12,z),(b,y+h,m),(a,y+h,m),c,(0,1,s*.6),True)
        for x,s in((x0,-1),(x1,1)): l.tri((x,y,z0),(x,y,z1),(x,y+h-.1,m),wc,(s,0,0))
        for z in(z0-o,z1+o): l.quad((a,y-.12,z),(b,y-.12,z),(b,y-.3,z),(a,y-.3,z),sh(c,.7),(0,0,z-m))
    else:
        m=(x0+x1)/2;a,b=(z0-o,z1+o)
        for x,s in((x0-o,-1),(x1+o,1)): l.quad((x,y-.12,a),(x,y-.12,b),(m,y+h,b),(m,y+h,a),c,(s*.6,1,0),True)
        for z,s in((z0,-1),(z1,1)): l.tri((x0,y,z),(x1,y,z),(m,y+h-.1,z),wc,(0,0,s))
        for x in(x0-o,x1+o): l.quad((x,y-.12,a),(x,y-.12,b),(x,y-.3,b),(x,y-.3,a),sh(c,.7),(x-m,0,0))
def hip(l,x0,x1,z0,z1,y,h,c,o=.5,flare=0.):
    x0-=o;x1+=o;z0-=o;z1+=o;d=min(x1-x0,z1-z0)/2;mz=(z0+z1)/2;mx=(x0+x1)/2
    if x1-x0>=z1-z0: A,B=(x0+d,y+h,mz),(x1-d,y+h,mz)
    else: A,B=(mx,y+h,z0+d),(mx,y+h,z1-d)
    p=[(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)]
    if x1-x0>=z1-z0: l.quad(p[0],p[1],B,A,c,(0,1,-1),True);l.quad(p[3],p[2],B,A,c,(0,1,1),True);l.tri(p[0],p[3],A,sh(c,.94),(-1,1,0));l.tri(p[1],p[2],B,sh(c,.94),(1,1,0))
    else: l.quad(p[0],p[3],B,A,c,(-1,1,0),True);l.quad(p[1],p[2],B,A,c,(1,1,0),True);l.tri(p[0],p[1],A,sh(c,.94),(0,1,-1));l.tri(p[3],p[2],B,sh(c,.94),(0,1,1))
    for i in range(4): a,b=p[i],p[(i+1)%4];l.quad(a,b,(b[0],y-.22,b[2]),(a[0],y-.22,a[2]),sh(c,.7),((a[0]+b[0])/2-mx,0,(a[2]+b[2])/2-mz))
def base(l,x0,x1,z0,z1,c=(158,156,150),d=1.6,y=.0): l.box(x0,x1,-d,y,z0,z1,c,True)
# ---- 建物（返り値：幅と奥行き） ----
def house(l,r,old=False):
    w=r.uniform(7.2,9.4);d=r.uniform(6.6,8.);w1=w/2;s=r.uniform(1.6,3.);F=1 if r.random()<(.45 if old else .12) else 2;H=2.8*F+.3;wc=WALL[r.integers(len(WALL))] if not old else [(206,196,172),(150,118,88),(222,214,196),(126,98,74)][r.integers(4)];rc=ROOF[r.integers(len(ROOF))] if not old else [(72,76,84),(62,66,74),(88,84,80)][r.integers(3)]
    base(l,-w1-.1,w1+.1,s-.1,s+d+.1,y=.25);l.box(-w1,w1,.25,H,s,s+d,wc)
    if F==2 and not old and r.random()<.5: l.box(-w1-.02,w1+.02,2.9,3.1,s-.02,s+d+.02,sh(wc,.8),False)
    k=r.random()
    if k<.45: gable(l,-w1,w1,s,s+d,H,1.7,rc,wc,ax='x')
    elif k<.6: gable(l,-w1,w1,s,s+d,H,2.,rc,wc,ax='z')
    elif k<.93 or old: hip(l,-w1,w1,s,s+d,H,1.6,rc)
    else: l.box(-w1-.15,w1+.15,H,H+.35,s-.15,s+d+.15,sh(wc,.75))
    dx=r.uniform(-w1+1,w1-1);l.pane('s',dx-.5,dx+.5,.25,2.35,s-.05,(112,78,54));l.box(dx-.9,dx+.9,2.5,2.62,s-1.,s,rc,False,'tbsew')
    for f in range(F):
        y=1.1+2.8*f
        for q in(-w1*.55,w1*.5):
            if f==0 and abs(q-dx)<1.5: continue
            wpane(l,'s',q-.8,q+.8,y,y+1.15,s,GLN if r.random()<.15 else GLS,(214,208,196) if not old else (96,76,60))
        win(l,r,'n',-w1+.5,w1-.5,y,y+1.,s+d,2,w=.45);win(l,r,'e',s+.5,s+d-.5,y,y+1.,w1,2,w=.36);win(l,r,'w',s+.5,s+d-.5,y,y+1.,-w1,1,w=.2)
    if F==2 and r.random()<.6: l.box(-w1*.9,-w1*.1,2.85,3.75,s-.95,s-.88,sh(wc,.9),False);l.box(-w1*.9,-w1*.1,2.75,2.88,s-.95,s,CONC,False,'tbsew')
    dp=sh(wc,.72)
    for a in(-w1-.02,w1+.02): l.box(a-.05,a+.05,.25,H,s-.09,s-.01,dp,False,'nsew')
    l.box(-w1-.03,w1+.03,.25,.6,s-.03,s+d+.03,(150,146,140),False,'nsew');ac(l,r.uniform(-w1+.8,w1-.8),.3,s+d+.1,1)
    if k<.93 and r.random()<.5: ax_=r.uniform(-1.5,1.5);az=s+d/2;l.beam((ax_,H+1.2,az),(ax_,H+3.2,az),.05,(170,172,174));[l.beam((ax_-.5,H+3.1-g*.25,az-.3+g*.2),(ax_+.5,H+3.1-g*.25,az-.3+g*.2),.03,(170,172,174)) for g in(0,1,2)]
    l.box(dx+.62,dx+.76,1.7,1.95,s-.12,s,(250,232,180),False,'tbsew')
    q=r.random()
    if q<.35: car(l,r,w1+1.5,s+1.2);W=w/2+2.6
    else: W=w/2+.7
    if r.random()<.5:
        c=(158,150,138) if r.random()<.5 else (80,112,62)
        for a,b in((-w1-.5,dx-.8),(dx+.8,w1+.5)):
            if b-a>.6: l.box(a,b,-.4,1.05,.25,.5 if c[0]>c[1] else .85,c)
    if r.random()<.55: tree(l,r,r.choice([-w1+.4,w1-.4]),s-.9 if s>2 else s+d+1.2,0,r.uniform(2.4,4.2))
    return w/2+.7,W,s+d+1.4
def machiya(l,r):
    w=r.uniform(5.6,7.4);w1=w/2;d=9.;H=5.;wc=(112,86,64) if r.random()<.6 else (200,190,166);rc=(74,78,86);base(l,-w1,w1,.6,.6+d,y=.15);l.box(-w1,w1,.15,H,.6+.8,.6+d,wc);l.box(-w1+.05,w1-.05,.15,2.7,.6,1.45,(96,72,54));l.quad((-w1-.15,2.7,.1),(w1+.15,2.7,.1),(w1+.15,3.35,1.5),(-w1-.15,3.35,1.5),rc,(0,1,-.5),True);l.pane('s',-w1-.1,w1+.1,2.5,2.7,.12,sh(rc,.6))
    gable(l,-w1,w1,1.4,.6+d,H,1.7,rc,wc,.4);n=int(w/.45)
    for i in range(n): x=-w1+.3+i*.45;(l.box(x,x+.12,.5,2.3,.5,.58,(140,104,74),False,'sew') if x<w1*.35 or x>w1*.8 else None)
    l.pane('s',w1*.4,w1*.75,.15,2.2,.56,(196,186,158));l.pane('s',-w1+.6,w1-.6,3.6,4.5,1.36,(64,52,44))
    if r.random()<.6: c=BRT[r.integers(4)];l.box(w1*.35,w1*.8,2.,2.65,.44,.48,(40,60,96) if r.random()<.5 else c,False)
    return w1+.12,w1+.12,10.6
SHOP=['本','薬','酒','米','茶','花','鮨','肉','魚','茶房','食堂','洋食','中華','珈琲','文具','時計','写真','電器','理容','歯科','靴','旅館','うどん','ラーメン','そば','パン','居酒屋','おみやげ','カメラ','模型']
def shop(l,r,F=None,name=None):
    w=r.uniform(6.,8.4);w1=w/2;d=9.5;F=F or int(r.integers(2,4));H=3.3+3.*(F-1)+.3;wc=WALL[r.integers(len(WALL))];c=BRT[r.integers(len(BRT))];base(l,-w1,w1,.4,.4+d,y=.12);l.box(-w1,w1,.12,H,.4,.4+d,wc,top=(150,150,146));l.box(-w1,w1,H,H+.6,.4,.7,sh(wc,.92),False,'tnsew')
    l.pane('s',-w1+.3,w1-.3,.25,2.4,.36,GLN if r.random()<.6 else GLS);l.pane('s',-.6,.6,.12,2.3,.33,(150,170,178))
    n=6
    for i in range(n): a=-w1+w*i/n;l.quad((a,2.95,.4),(a+w/n,2.95,.4),(a+w/n,2.45,-.6),(a,2.45,-.6),c if i%2 else WHT,(0,1,-.6))
    l.box(-w1+.2,w1-.2,3.05,3.95,.22,.4,WHT if r.random()<.5 else sh(c,1.),False);lc=l.V.C[-1]
    t=name or SHOP[r.integers(len(SHOP))];l.text(t,0,3.5,.19,.72,(40,40,44) if lc==WHT else WHT,'s',mx=w-1.2)
    for f in range(1,F): y=4.2+3.*(f-1);win(l,r,'s',-w1+.4,w1-.4,y,y+1.4,.4,3)
    win(l,r,'n',-w1+.4,w1-.4,1.2,2.4,.4+d,2);l.box(w1-1.6,w1-.5,H,H+1.,3,4.2,(196,198,198),False);[ac(l,-w1+1.1+1.3*g,H+.02,6.5) for g in range(2)];l.box(-w1+.06,-w1+.16,.12,H,.3,.4,sh(wc,.7),False,'nsew');l.box(-w1+.3,w1-.3,.12,.3,.3,.4,(90,90,92),False,'ts')
    for a in(-w1*.5,w1*.5): l.box(a-.04,a+.04,.25,2.4,.3,.36,(90,92,96),False,'nsew')
    return w1+.1,w1+.1,10.6
def zak(l,r,F=None):
    w=r.uniform(6.6,9.2);w1=w/2;d=r.uniform(11,14);F=F or int(r.integers(4,9));H=3.6+3.1*(F-1)+.4;wc=[(206,204,198),(180,176,168),(222,218,208),(150,128,112),(196,206,210),(168,150,134)][r.integers(6)];base(l,-w1,w1,.6,.6+d,y=.12);l.box(-w1,w1,.12,H,.6,.6+d,wc,top=(140,140,138));c=BRT[r.integers(len(BRT))]
    l.pane('s',-w1+.3,w1-.3,.2,2.9,.56,(210,214,206) if r.random()<.5 else GLS);l.box(-w1+.1,w1-.1,3.,3.7,.4,.6,c,False);l.text(SHOP[r.integers(len(SHOP))],0,3.35,.37,.6,WHT,'s',mx=w-1)
    for f in range(1,F):
        y=3.9+3.1*(f-1)+.5
        if f%2==0 and r.random()<.3: l.pane('s',-w1+.3,w1-.3,y-.1,y+1.9,.56,GLS)
        else: win(l,r,'s',-w1+.3,w1-.3,y,y+1.6,.6,3,w=.8,lit=.2)
        win(l,r,'n',-w1+.5,w1-.5,y,y+1.3,.6+d,2,w=.5)
    for f in range(1,F,2): win(l,r,'e',2,d-1,4.4+3.1*(f-1),5.6+3.1*(f-1),w1,2,w=.3)
    for f in range(1,F): l.box(-w1-.02,w1+.02,3.72+3.1*(f-1)+.05,3.72+3.1*(f-1)+.2,.55,.62,sh(wc,.8),False,'tbs');(f%2 and ac(l,-w1+1.2,3.9+3.1*(f-1),.6+d,1))
    l.box(-w1,w1,H,H+.7,.6,.75,sh(wc,.93),False,'tns');[l.box(a,a+.12*(1 if a<0 else -1) if 0 else a+.12,H,H+.7,.6,.6+d,sh(wc,.93),False,'tew') for a in(-w1,w1-.12)]
    c2=BRT[r.integers(len(BRT))];n=min(F-1,4);l.box(w1-.1-.9,w1-.1,4.2,4.2+2.3*n/1.4,-.5,.5,c2,False)
    t=['カラオケ','ホテル','英会話','焼肉','マンガ','サウナ','占い','麻雀','歯科'][r.integers(9)];h=min(1.,2.3*n/1.4/(len(t)*1.05)*.92)
    for z_,f in((-.53,'s'),): l.text(t,w1-.55,4.2+2.3*n/2.8,z_,h*.8,WHT,f,True)
    if r.random()<.5: l.box(-w1*.5,w1*.6,H,H+2.4,3,6,sh(wc,.9),False)
    else: l.cyl(0,6,1.1,H+.6,H+2.6,(206,206,200),8);l.box(-.9,.9,H,H+.6,5.1,6.9,(120,120,120),False)
    return w1+.15,w1+.15,.6+d+.4
def office(l,r,F=None,w=None):
    w=w or r.uniform(13,20);w1=w/2;d=r.uniform(11.5,14.5);F=F or int(r.integers(7,15));fh=3.5;H=4.4+fh*(F-1)+.6;st=r.integers(4);wc=[(196,202,206),(212,208,198),(120,132,144),(168,160,150),(226,226,222),(92,104,116)][r.integers(6)];z0=1.4;gc=[(74,106,128),(60,88,108),(96,128,140),(84,110,118)][r.integers(4)];base(l,-w1,w1,z0,z0+d,y=.1);l.box(-w1,w1,.1,H,z0,z0+d,wc,top=(146,146,144));fs=(('s',-w1,w1,z0),('n',-w1,w1,z0+d),('e',z0,z0+d,w1),('w',z0,z0+d,-w1))
    for f,a,b,p in fs:
        e=.05 if f in'ne' else -.05;l.pane(f,a+.6,b-.6,.3,3.6,p+e,(92,112,122))
        if st==0:   # 横連窓
            for k in range(1,F): y=4.4+fh*(k-1)+.8;l.pane(f,a+.5,b-.5,y,y+1.9,p+e,gc if r.random()>.1 else sh(gc,1.5))
        elif st==1: # 縦の帯
            n=max(3,int((b-a)/2.6));s=(b-a-1)/n
            for i in range(n): l.pane(f,a+.5+s*(i+.2),a+.5+s*(i+.8),4.6,H-1.,p+e,gc if i%4 else sh(gc,1.12))
        elif st==2: # 全面ガラス＋床の線
            l.pane(f,a+.3,b-.3,4.4,H-.6,p+e*.6,gc)
            for k in range(1,F): y=4.4+fh*(k-1);l.pane(f,a+.3,b-.3,y,y+.35,p+e*1.4,sh(wc,1.05))
        else:
            n=max(3,int((b-a)/3.4))
            for k in range(1,F): y=4.4+fh*(k-1)+.9;win(l,r,f,a+.4,b-.4,y,y+1.7,p,n,None if r.random()<.0 else gc,w=.66)
    [l.box(a,b_,H,H+1.,c0,c1,sh(wc,1.02),False,'tnsew') for a,b_,c0,c1 in((-w1,w1,z0,z0+.3),(-w1,w1,z0+d-.3,z0+d),(-w1,-w1+.3,z0+.3,z0+d-.3),(w1-.3,w1,z0+.3,z0+d-.3))];[l.box(a,a+1.8,H,H+1.5,z0+d-2.7,z0+d-1.2,(196,198,198),False) for a in np.arange(-w1+1,w1-2.5,2.6)]
    if st in(1,2): [l.box(-w1-.12,w1+.12,4.4+fh*(k-1)-.12,4.4+fh*(k-1)+.12,z0-.12,z0+d+.12,sh(wc,.9),False,'tbnsew') for k in range(1,F,1 if st==1 else 2)]
    [l.box(a-.12,a+.12,.1,3.7,z0-.16,z0,sh(wc,.85),False,'nsew') for a in np.linspace(-w1+.6,w1-.6,max(3,int(w/3.2)))];l.pane('s',-1.6,1.6,.15,2.8,z0-.09,(150,184,196))
    l.box(-w1*.5,w1*.4,H,H+2.8,z0+4,z0+d-3,sh(wc,.88),False);l.box(-2.4,2.4,3.3,3.5,.4,z0,(120,124,128),False,'tbsew')
    if r.random()<.6: t=['銀行','証券','保険','物産','製作所','電機','新聞','放送','本社','商事'][r.integers(10)];l.text(t,0,H-.0+1.5 if False else H-1.4 if st!=2 else H-.9,z0-.12,1.5,WHT if sum(wc)<480 else (40,60,100),'s',mx=w*.6)
    return w1+.6,w1+.6,z0+d+1
def mansion(l,r,F=None):
    w=r.uniform(19,27);w1=w/2;d=10.5;F=F or int(r.integers(5,12));fh=2.9;H=fh*F+.6;wc=[(214,200,178),(226,222,212),(178,140,116),(202,206,206),(160,124,104)][r.integers(5)];z0=3.4;base(l,-w1,w1,z0-1.3,z0+d,y=.1);l.box(-w1,w1,.1,H,z0,z0+d,wc,top=(150,150,148));n=max(4,int(w/5.2));s=w/n
    for k in range(F):
        y=fh*k+.35;l.pane('s',-w1+.3,w1-.3,y+.1,y+2.2,z0-.04,GLS if k%2 else sh(GLS,.94))
        if k: l.box(-w1,w1,y-.25,y+.95,z0-1.35,z0-1.2,sh(wc,1.06),False,'tns');l.quad((-w1,y-.25,z0-1.3),(w1,y-.25,z0-1.3),(w1,y-.25,z0),(-w1,y-.25,z0),CONC,(0,-1,0))
        l.pane('n',-w1+.3,w1-.3,y+.95,y+2.1,z0+d+.04,(110,112,112));l.pane('n',-w1,w1,y-.2,y+.85,z0+d+.06,sh(wc,1.05))
    for i in range(n+1): x=-w1+s*i;l.box(x-.1,x+.1,.1,H-.2,z0-1.35,z0,sh(wc,.95),False,'sew')
    for i in range(n):
        for k in range(F): x=-w1+s*(i+.5);y=fh*k+.35;l.pane('s',x-s*.36,x-s*.36+.08,y+.1,y+2.2,z0-.07,(226,226,220));l.pane('s',x-.04,x+.04,y+.1,y+2.2,z0-.07,(226,226,220));(k and (i+k)%2==0 and ac(l,x+s*.3,y-.2,z0-.5));l.pane('n',x-.45,x+.45,y-.1,y+2.,z0+d+.09,(130,96,74) if i%2 else (96,110,120))
    l.box(-2.2,2.2,.1,H+2.4,z0+d,z0+d+3,sh(wc,.92),True);l.cyl(w1*.5,z0+5,1.3,H+.4,H+2.4,(206,206,200),8)
    for x in np.arange(-w1+1,w1,3.2): l.box(x-1.3,x+1.3,-.3,.7,.4,1.1,(88,118,66),False)
    return w1+.8,w1+.8,z0+d+3.6
def konbini(l,r):
    T=(28,138,132);Yl=(244,196,60);l.box(-12,12,-1.2,.06,0,18,ASP);l.box(-8,8,.06,3.7,9.5,17.5,(228,228,224),top=(170,170,168));l.box(-8.2,8.2,2.9,3.9,9.2,17.7,WHT,False);l.box(-8.22,8.22,3.05,3.4,9.18,17.72,T,False,'nsew');l.box(-8.23,8.23,3.45,3.6,9.17,17.73,Yl,False,'nsew');l.pane('s',-7.6,7.6,.3,2.7,9.45,(214,226,220));l.pane('s',-1.2,1.2,.06,2.5,9.42,(150,186,194));l.text('ミナトマート',0,3.55,9.14,.62,(20,90,88),'s')
    for x in(-9.6,-6.7,-3.8,3.8,6.7,9.6): l.flat(x-.05,x+.05,3.6,8.6,.09,WHT)
    for x in(-8.1,-5.2,5.2,8.1):
        if r.random()<.5: car(l,r,x,6.2,y=.06)
    l.box(-11.2,-10.9,.06,6.4,.8,1.1,(150,154,158),True);l.box(-12,-9.6,6.4,8.2,.8,1.1,T,False,'tbnsew');l.text('24',-10.8,7.3,.76,1.2,WHT,'s');l.text('24',-10.8,7.3,1.14,1.2,WHT,'n');l.light(0,3.4,8.2,8,(8,8,7.6));return 12.2,12.2,18.2
def gas(l,r):
    c=BRT[[0,1,3,5][r.integers(4)]];l.box(-12,12,-1.2,.06,0,17,(150,150,148));l.box(-9,4,4.9,5.7,1.5,11,WHT,True,'tbnsew');l.box(-9.05,4.05,5.0,5.4,1.45,11.05,c,False,'nsew')
    for x in(-7,2):
        for z in(3.4,9): l.box(x-.18,x+.18,.06,4.9,z-.18,z+.18,(210,212,212))
    for z in(4.6,8): 
        for x in(-4.6,-.6): l.box(x-.9,x+.9,.06,.25,z-.5,z+.5,CONC,False);l.box(x-.4,x+.4,.25,1.9,z-.28,z+.28,c,True);l.pane('s',x-.3,x+.3,1.1,1.6,z-.3,(40,44,50))
    l.box(-8,9,.06,3.6,12.2,16.6,(226,226,222),top=(160,160,158));l.box(-8.05,9.05,2.8,3.3,12.15,16.65,c,False,'nsew');l.pane('s',-7.4,1,.4,2.5,12.15,GLS);l.pane('s',3,8,.1,2.6,12.15,(96,100,106));l.box(9.6,9.9,.06,5.6,.8,1.1,(150,154,158));l.box(8.4,11.1,5.6,8.4,.75,1.15,c,False,'tbnsew');l.text('油',9.75,7.0,.7,1.9,WHT,'s');l.text('油',9.75,7.0,1.2,1.9,WHT,'n');l.light(-2.5,4.6,6,9,(8,8,7.4));return 12.2,12.2,17.2
def parking(l,r):
    n=int(r.integers(4,7));w=n*2.7;w1=w/2;l.box(-w1,w1,-1.2,.05,.2,14,ASP)
    for i in range(n+1): x=-w1+i*2.7;l.flat(x-.05,x+.05,8.6,13.6,.08,WHT)
    for i in range(n):
        if r.random()<.6: car(l,r,-w1+(i+.5)*2.7,11.2,y=.05)
    l.box(-w1+.3,-w1+.6,.05,3.4,.5,.7,(150,154,158));l.box(-w1+.0,-w1+1.4,2.2,3.6,.45,.75,(36,96,176),False,'tbnsew');l.text('P',-w1+.7,2.9,.4,1.1,WHT,'s');return w1+.2,w1+.2,14.2
def park(l,r):
    l.box(-10,10,-1.2,.05,.3,18,(112,140,80));l.flat(-6,6,3,11,.08,(196,182,146))
    for x in(-10,10): l.box(x-.12,x+.12,.05,.7,.3,18,(96,128,72),False)
    for i in range(7): tree(l,r,r.uniform(-9,9),r.choice([1.6,13,15,17]),.05,r.uniform(4,7),(206,150,166) if i%3==0 and r.random()<.4 else (92,128,66))
    c=BRT[r.integers(4)]
    for x in(-4,-1): 
        for z in(6.2,8.2): l.beam((x,.05,z),(x,2.6,7.2),.12,c)
    l.beam((-4,2.6,7.2),(-1,2.6,7.2),.12,c);[l.beam((x,2.6,7.2),(x,.7,7.2),.05,(90,90,94)) for x in(-3.2,-1.8)]
    l.box(2.2,3.2,.05,2.,8,8.9,c);l.quad((2.2,2.,8),(3.2,2.,8),(3.2,.15,4.4),(2.2,.15,4.4),(214,218,222),(0,1,-.5),True);return 10.2,10.2,18.4
def torii(l,x,z,s=1.,y=0.,c=(204,66,46)):
    for q in(-2.1,2.1): l.cyl(x+q*s,z,.24*s,y-.6,y+4.3*s,c,8,True)
    l.box(x-3.3*s,x+3.3*s,y+4.3*s,y+4.7*s,z-.28*s,z+.28*s,c);l.box(x-3.6*s,x+3.6*s,y+4.7*s,y+5.*s,z-.4*s,z+.4*s,(56,54,58),False);l.box(x-2.7*s,x+2.7*s,y+3.3*s,y+3.6*s,z-.14*s,z+.14*s,c,False)
def shrine(l,r):
    l.box(-8,8,-1.2,.08,.3,21,(170,164,146));torii(l,0,1.6,.85)
    for x in(-2.6,2.6): l.box(x-.35,x+.35,.08,.5,5,5.7,(150,148,142));l.box(x-.18,x+.18,.5,1.6,5.17,5.53,(160,158,150),False);l.box(x-.45,x+.45,1.6,2.05,4.9,5.8,(150,148,142),False)
    l.box(-3.4,3.4,.08,.9,12.5,19,(150,146,136));l.box(-2.8,2.8,.9,3.7,13.4,18.4,(164,92,64));l.pane('s',-2.2,2.2,1.,3.2,13.35,(232,222,196));hip(l,-3,3,13.2,18.6,3.7,2.2,(70,92,84),.9);l.quad((-1.4,.9,12.5),(1.4,.9,12.5),(1.4,.08,11.2),(-1.4,.08,11.2),(170,166,156),(0,1,-.6),True)
    for i in range(6): pinecone(l,r,r.choice([-6.8,6.8,-5.6,5.6]),r.uniform(6,20),.05,r.uniform(6,10))
    return 8.3,8.3,21.3
def paddy(l,r,w=30,d=22,k=None):
    k=r.integers(4) if k is None else k;c=[(126,156,72),(150,164,82),(118,144,120),(168,150,96)][k];l.box(-w/2,w/2,-1.,.12,0,d,(120,120,78),False);l.flat(-w/2+.5,w/2-.5,.5,d-.5,.14,c);n=int((w-1.4)/1.5)
    if k<2:
        for i in range(n): x=-w/2+.9+i*1.5;l.quad((x-.25,.16,.8),(x+.25,.16,.8),(x+.25,.16,d-.8),(x-.25,.16,d-.8),sh(c,.84),(0,1,0))
def greenhouse(l,r,n=3):
    for i in range(n):
        x=(i-(n-1)/2)*6.4;pr=[(-2.8,0),(-2.6,1.7),(-1.5,2.8),(0,3.2),(1.5,2.8),(2.6,1.7),(2.8,0)]
        for (a,b),(c_,d_) in zip(pr[:-1],pr[1:]): l.quad((x+a,b,1),(x+c_,d_,1),(x+c_,d_,21),(x+a,b,21),(216,226,228),((a+c_),1.5,0),True)
        for z in(1,21): [l.tri((x+pr[0][0],0,z),(x+p[0],p[1],z),(x+q[0],q[1],z),(196,208,212),(0,0,z-11)) for p,q in zip(pr[1:-1],pr[2:])]
def heli(l,x,z,y,R=6.,hit=True):
    n=16;P=[(x+R*math.cos(i*2*math.pi/n),y,z+R*math.sin(i*2*math.pi/n)) for i in range(n)]
    for i in range(n): p,q=P[i],P[(i+1)%n];l.tri((x,y,z),p,q,(66,92,80),(0,1,0));hit and l.P.tri((x,y,z),p,q,(0,0,0),(0,1,0));f=lambda a,k:(x+(a[0]-x)*k,y+.03,z+(a[2]-z)*k);l.quad(f(p,.86),f(q,.86),f(q,.95),f(p,.95),WHT,(0,1,0));l.quad(p,q,(q[0],y-.5,q[2]),(p[0],y-.5,p[2]),(180,180,176),(p[0]+q[0]-2*x,0,p[2]+q[2]-2*z),hit)
    for a,b,c,d in((-1.7,-1.1,-2.2,2.2),(1.1,1.7,-2.2,2.2),(-1.1,1.1,-.3,.3)): l.flat(x+a*R/6,x+b*R/6,z+c*R/6,z+d*R/6,y+.04,WHT)
    for i in range(0,n,4): l.light(P[i][0],y+.3,P[i][2],3,(2,10,4))
def hospital(l,r):
    l.box(-19,19,-1.4,.06,0,30,(150,150,148));wc=(232,234,232);l.box(-16,16,.06,15.6,10,24,wc,top=(150,152,150))
    for f,a,b,p in(('s',-16,16,10),('n',-16,16,24),('e',10,24,16),('w',10,24,-16)):
        for k in range(1,5): y=.9+3.6*(k-1)+3.2;l.pane(f,a+.8,b-.8,y-2.9 if k==1 and f=='s' else y-2.2,y-.6,p+(.05 if f in'ne' else -.05),GLS)
    l.box(-5,5,3.4,3.8,5,10,(206,208,208),True,'tbnsew');[l.box(x-.2,x+.2,.06,3.4,5.3,5.7,wc) for x in(-4.6,4.6)]
    l.box(-1.,1.,12.4,14.8,9.86,9.96,(40,140,96),False);l.box(-2.2+1.,2.2-1.,13.2,14.,9.86,9.97,(40,140,96),False);l.box(-1.6,1.6,13.2,14.,9.84,9.95,(40,140,96),False);l.text('総合病院',-9,14.2,9.9,1.5,(40,70,120),'s')
    l.box(-7,7,15.6,17.2,11,23,(200,202,200),True);heli(l,0,17,17.75,6.2);l.box(10,15,15.6,18.6,12,17,(214,216,214))
    for x in np.arange(-16,17,2.9):
        if r.random()<.5: car(l,r,x,2.8,y=.06)
    return 19.3,19.3,30.4
def school(l,r):
    l.box(-26,26,-1.4,.06,0,46,(192,176,138));l.box(-22,22,.06,11.4,34,43,(226,220,204),top=(150,150,148))
    for k in range(3): win(l,r,'s',-21,21,1.+3.7*k,3.+3.7*k,34,13,w=.76,lit=.05);win(l,r,'n',-21,21,1.+3.7*k,3.+3.7*k,43,10,w=.6,lit=0)
    l.box(-3,3,11.4,14.8,34,38,(226,220,204));l.cyl(0,33.95,1.,12.6,12.6,(240,240,240),4);l.pane('s',-.9,.9,12.2,14.,33.94,WHT);l.beam((0,13.1,33.9),(0,13.8,33.9),.12,(30,30,30));l.beam((0,13.1,33.9),(.5,13.1,33.9),.12,(30,30,30))
    n=20;c=(236,232,220)
    for i in range(n): a,b=[(14*math.cos(t),17+10*math.sin(t)) for t in(2*math.pi*i/n,2*math.pi*(i+1)/n)];l.quad((a[0],.1,a[1]),(b[0],.1,b[1]),(b[0]*.98,.1,17+(b[1]-17)*.98),(a[0]*.98,.1,17+(a[1]-17)*.98),c,(0,1,0))
    for i in range(10): tree(l,r,-24+i*5.3,1.4,.05,r.uniform(4.5,6.5),(226,176,190))
    l.box(-26,-23,.06,1.6,.1,.4,(170,166,158));return 26.3,26.3,46.4
