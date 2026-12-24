# 名所：山・岬・寺社・遊園地など（駅から離れた所）→ out_lm
import sys,os,json,math;sys.path[:0]=['/home/claude/port','/home/claude/town','/home/claude/models','/home/claude/yk'];sys.argv=['x']
import numpy as np,geo;from ak import *;from kit import *;import land
from land import ishigaki,castle,pagoda,ryokan,steam,torii
BRZ=(96,132,116);VER=(204,72,48);CYP=(150,116,82);THC=(128,112,88);PIN=(62,96,58);SAK=(238,192,206)
def disc(l,R,c,y=0.,n=28,d=2.6,hit=True):
    P=[(R*math.cos(i*2*math.pi/n),R*math.sin(i*2*math.pi/n)) for i in range(n)]
    for i in range(n): p,q=P[i],P[(i+1)%n];l.tri((0,y,0),(p[0],y,p[1]),(q[0],y,q[1]),sh(c,1+.03*math.sin(i*2.7)),(0,1,0));l.P.tri((0,y,0),(p[0],y,p[1]),(q[0],y,q[1]),c,(0,1,0));l.quad((p[0],y,p[1]),(q[0],y,q[1]),(q[0]*1.03,y-d,q[1]*1.03),(p[0]*1.03,y-d,p[1]*1.03),sh(c,.86),(p[0]+q[0],.2,p[1]+q[1]),True)
def hpad(l,x,z,m=2.6): h=getattr(l,'hp',None);return h and abs(x-h[0])<9.6+m and abs(z-h[1])<10.6+m
def cedar(l,r,x,z,h,y=0.,c=PIN):
    if hpad(l,x,z): return
    l.box(x-.02*h,x+.02*h,y-.4,y+h*.3,z-.02*h,z+.02*h,(98,72,54),True,'nsew');k=7;a0=r.uniform(0,6)
    for lo,hi,R in((.16,.5,.17),(.34,.7,.14),(.54,.88,.105),(.74,1.04,.065)):
        P=[(x+h*R*r.uniform(.88,1.12)*math.cos(a0+i*2*math.pi/k),y+h*lo+r.uniform(-.02,.02)*h,z+h*R*r.uniform(.88,1.12)*math.sin(a0+i*2*math.pi/k)) for i in range(k)]
        for i in range(k): p,q=P[i],P[(i+1)%k];l.tri(p,q,(x,y+h*hi,z),sh(c,r.uniform(.9,1.12)),(p[0]+q[0]-2*x,.5,p[2]+q[2]-2*z));l.tri(p,q,(x,y+h*(lo+.03),z),sh(c,.62),(0,-1,0))
def puffy(l,r,x,z,h,y=0.,c=SAK):
    if hpad(l,x,z): return
    l.beam((x,y-.4,z),(x+r.uniform(-.2,.2),y+h*.55,z),.045*h,(96,76,66));B=[(0,.66,0,.3),(.2,.56,.1,.22),(-.2,.58,-.08,.22),(.02,.6,-.22,.2),(-.04,.86,.03,.19)]
    for a,b,d,R in B:
        n=6;cx,cy,cz=x+a*h,y+b*h,z+d*h;R*=h;ph=r.uniform(0,6);A=[(cx+R*math.cos(ph+i*1.047),cy-R*.15,cz+R*math.sin(ph+i*1.047)) for i in range(n)];t=(cx,cy+R*.72,cz);bt=(cx,cy-R*.6,cz);U=[(cx+R*.72*math.cos(ph+.52+i*1.047),cy+R*.42,cz+R*.72*math.sin(ph+.52+i*1.047)) for i in range(n)]
        for i in range(n):
            j=(i+1)%n;m=lambda *q:(sum(v[0] for v in q)/len(q)-cx,sum(v[1] for v in q)/len(q)-cy,sum(v[2] for v in q)/len(q)-cz)
            l.tri(A[i],A[j],U[i],sh(c,r.uniform(.93,1.0)),m(A[i],A[j],U[i]));l.tri(A[j],U[j],U[i],sh(c,r.uniform(.96,1.04)),m(A[j],U[j],U[i]));l.tri(U[i],U[j],t,sh(c,1.05),m(U[i],U[j],t));l.tri(A[i],A[j],bt,sh(c,.74),m(A[i],A[j],bt))
def pine(l,r,x,z,h,y=0.):
    if hpad(l,x,z): return
    lx=r.uniform(-.25,.25)*h;l.beam((x,y-.4,z),(x+lx*.5,y+h*.55,z),.045*h,(120,88,66),True);l.beam((x+lx*.5,y+h*.55,z),(x+lx,y+h*.92,z),.035*h,(120,88,66))
    for f,R in((.55,.3),(.74,.25),(.95,.18)):
        cx=x+lx*(f*1.05)+r.uniform(-.1,.1)*h;cz=z+r.uniform(-.12,.12)*h;n=7;P=[(cx+R*h*r.uniform(.8,1.15)*math.cos(i*.9),y+f*h-.03*h,cz+R*h*r.uniform(.8,1.15)*math.sin(i*.9)) for i in range(n)]
        for i in range(n): p,q=P[i],P[(i+1)%n];l.tri(p,q,(cx,y+f*h+.13*h,cz),sh((64,100,62),r.uniform(.9,1.12)),(p[0]+q[0]-2*cx,1.,p[2]+q[2]-2*cz));l.tri(p,q,(cx,y+f*h-.05*h,cz),(44,70,44),(0,-1,0))
def rock(l,r,x,z,y0,h,R,c=(112,108,100),n=9,hit=True,tier=4):
    a0=r.uniform(0,6);S=[]
    for k in range(tier+1): f=k/tier;S.append([(x+R*(1-f**1.8*.86)*r.uniform(.84,1.14)*math.cos(a0+i*2*math.pi/n),y0+h*f+r.uniform(-.04,.04)*h,z+R*(1-f**1.8*.86)*r.uniform(.84,1.14)*math.sin(a0+i*2*math.pi/n)) for i in range(n)])
    for k in range(tier):
        for i in range(n): j=(i+1)%n;w=(S[k][i][0]+S[k][j][0]-2*x,.8,S[k][i][2]+S[k][j][2]-2*z);cc=sh(c,r.uniform(.84,1.14));l.tri(S[k][i],S[k][j],S[k+1][j],cc,w);l.tri(S[k][i],S[k+1][j],S[k+1][i],sh(cc,.95),w);l.P.quad(S[k][i],S[k][j],S[k+1][j],S[k+1][i],c,w) if hit else None
    t=(x,y0+h*1.03,z);[l.tri(S[-1][i],S[-1][(i+1)%n],t,sh(c,1.05),(0,1,0)) for i in range(n)]
def bench_(l,x,z,y=0,ax='x'): f=(lambda a,b,c,d:(x+a,x+b,z+c,z+d)) if ax=='x' else (lambda a,b,c,d:(x+c,x+d,z+a,z+b));q=f(-.9,.9,-.22,.22);l.box(q[0],q[1],y+.4,y+.48,q[2],q[3],(150,112,78),True,'tbnsew');[(lambda q:l.box(q[0],q[1],y,y+.4,q[2],q[3],(110,82,60),False,'nsew'))(f(a-.08,a+.08,-.18,.18)) for a in(-.7,.7)]
def tableset(l,x,z,y=0): l.box(x-.9,x+.9,y+.7,y+.78,z-.42,z+.42,(156,120,84),True,'tbnsew');[l.box(a-.06,a+.06,y,y+.7,z-.36,z+.36,(110,82,60),False,'nsew') for a in(x-.6,x+.6)];bench_(l,x,z-.85,y);bench_(l,x,z+.85,y)
def post(l,t,x,z,h=2.6,y=0,w=.34,c=(148,110,76),face='s',tc=(36,32,30)): l.box(x-w/2,x+w/2,y-.4,y+h,z-w/2,z+w/2,c,True);[l.text(t,x+(w/2+.02 if f=='e' else -(w/2+.02) if f=='w' else 0),y+h*.55,z+(w/2+.02 if f=='n' else -(w/2+.02) if f=='s' else 0),min(w*.86,(h*.86)/(len(t)*1.05)),tc,f,True) for f in(face,{'s':'n','n':'s','e':'w','w':'e'}[face])]
def board(l,t,x,z,w=3.,y=0.,c=(110,80,56),tc=WHT,h=1.1): [l.box(x+s*w*.4-.07,x+s*w*.4+.07,y-.3,y+1.9,z-.07,z+.07,sh(c,.8),False,'tnsew') for s in(-1,1)];l.box(x-w/2,x+w/2,y+1.9-h,y+1.9,z-.06,z+.06,c,True);[l.text(t,x,y+1.9-h/2,z+q,h*.6,tc,f,mx=w*.9) for q,f in((-.08,'s'),(.08,'n'))]
def lantern(l,x,z,h=2.,y=0,c=(160,158,148)):
    if hpad(l,x,z,.6): return
    l.box(x-.3*h/2,x+.3*h/2,y-.2,y+.2*h,z-.15*h,z+.15*h,c);l.cyl(x,z,.07*h,y+.2*h,y+.6*h,c,6);l.box(x-.14*h,x+.14*h,y+.6*h,y+.8*h,z-.14*h,z+.14*h,(240,226,170),False,'tbnsew');l.cyl(x,z,.26*h,y+.8*h,y+.98*h,c,6,r1=.03*h,bottom=True)
def hall(l,x0,x1,z0,z1,y,H,wc,rc,pc=(130,84,58),n=5,o=1.6,rh=None,base=1.,steps=True,irimoya=True,bc=(168,164,152)):
    """お堂：基壇・柱・白壁・入母屋の屋根"""
    l.box(x0-1.4,x1+1.4,y-.8,y+base,z0-1.4,z1+1.4,bc);y+=base;l.box(x0,x1,y,y+H,z0,z1,wc);mx=(x0+x1)/2;mz=(z0+z1)/2
    for i in range(n+1): x=x0+(x1-x0)*i/n;[l.box(x-.2,x+.2,y,y+H,z-.2,z+.2,pc,False,'nsew') for z in(z0,z1)]
    for i in range(1,4): z=z0+(z1-z0)*i/4;[l.box(x-.2,x+.2,y,y+H,z-.2,z+.2,pc,False,'nsew') for x in(x0,x1)]
    for h in(.12,.72,.96): l.box(x0-.1,x1+.1,y+H*h-.12,y+H*h+.12,z0-.1,z1+.1,pc,False,'nsew')
    k=max(1,n//2);w=(x1-x0)/n;l.pane('s',mx-w*.5-(w if n%2==0 else 0)*.5,mx+w*.5+(w if n%2==0 else 0)*.5,y+.1,y+H*.68,z0-.06,(74,54,42))
    for i in range(n):
        a=x0+w*(i+.18);b=x0+w*(i+.82)
        if abs((a+b)/2-mx)>w*.6: l.pane('s',a,b,y+H*.2,y+H*.66,z0-.05,(120,150,120) if i%2 else (92,70,54));l.pane('n',a,b,y+H*.2,y+H*.66,z1+.05,(92,70,54))
    if steps: l.quad((mx-2.2,y,z0-1.4),(mx+2.2,y,z0-1.4),(mx+2.2,y-base-.1,z0-1.4-base*1.7),(mx-2.2,y-base-.1,z0-1.4-base*1.7),sh(bc,1.05),(0,1,-.6),True)
    rh=rh or min(x1-x0,z1-z0)*.36;Y=y+H;roof2(l,x0,x1,z0,z1,Y,rh,rc,o,irimoya);return Y+rh
def roof2(l,x0,x1,z0,z1,y,h,c,o=1.6,iri=True):
    """反りのある寄棟／入母屋"""
    a0,a1,b0,b1=x0-o,x1+o,z0-o,z1+o;D=min(a1-a0,b1-b0)/2;mx,mz=(a0+a1)/2,(b0+b1)/2;pr=[(0,0),(.3,.17),(.62,.48),(1.,1.)]
    if iri: S=[(f*D*(.5 if 0 else 1),g*h) for f,g in pr];top=.52
    ring=lambda d,e:[(a0+d,b0+e),(a1-d,b0+e),(a1-d,b1-e),(a0+d,b1-e)];lf=[.35,0,0,0]
    R=[]
    for k,(f,g) in enumerate(pr):
        d=e=f*D*.998
        if iri and f>top:
            if a1-a0>=b1-b0: d=top*D
            else: e=top*D
        R.append([(p[0],y+g*h+lf[k],p[1]) for p in ring(d,e)])
    # 軒は中央が低く隅が上がる
    for k in range(3):
        for i in range(4):
            p,q,s,t=R[k][i],R[k][(i+1)%4],R[k+1][(i+1)%4],R[k+1][i];w=((p[0]+q[0]+s[0]+t[0])/4-mx,1.2,(p[2]+q[2]+s[2]+t[2])/4-mz)
            if k==0: m=((p[0]+q[0])/2,y+.0,(p[2]+q[2])/2);v=((s[0]+t[0])/2,s[1],(s[2]+t[2])/2);l.quad(p,m,v,t,sh(c,.97),w);l.quad(m,q,s,v,sh(c,.97),w);l.P.quad(p,q,s,t,c,w);[l.quad(a,b,(b[0],b[1]-.35,b[2]),(a[0],a[1]-.35,a[2]),(134,96,70),(w[0],0,w[2])) for a,b in((p,m),(m,q))];l.quad((p[0],p[1]-.35,p[2]),(q[0],q[1]-.35,q[2]),(max(min(q[0],x1),x0),y-.1,max(min(q[2],z1),z0)),(max(min(p[0],x1),x0),y-.1,max(min(p[2],z1),z0)),(150,112,82),(0,-1,0))
            else: l.quad(p,q,s,t,sh(c,1.+.03*k),w,True)
    if a1-a0>=b1-b0: L0=top*D if iri else D;l.beam((a0+L0-.3,y+h+.1,mz),(a1-L0+.3,y+h+.1,mz),.5,sh(c,.82));[l.box(x-.3,x+.3,y+h,y+h+1.1,mz-.35,mz+.35,sh(c,.75),False) for x in(a0+L0,a1-L0)]
def lighthouse(l,r,h=17,R=2.3,c=(240,240,236),band=None,yard=9,house=True):
    disc(l,13.6,(120,142,84));l.flat(-1.2,1.2,-13,-2,.04,(196,190,176));n=16
    for a in range(16):
        t0,t1=[2*math.pi*(a+q)/16 for q in(0,1)]
        if abs((t0+t1)/2-4.71)<.25: continue
        p,q=(yard*math.cos(t0),yard*math.sin(t0)),(yard*math.cos(t1),yard*math.sin(t1));l.beam((p[0],.45,p[1]),(q[0],.45,q[1]),.35,(236,234,226),True,.95)
    l.cyl(0,0,R*1.7,0,.9,(206,204,196),n,True);l.cyl(0,0,R,.9,h*.8,c,n,True,r1=R*.68);[l.cyl(0,0,R*(1-.32*(b/(h*.8)))+.03,b,b+h*.14,band,n,top=False,r1=R*(1-.32*((b+h*.14)/(h*.8)))+.03) for b in([h*.15,h*.44] if band else [])]
    [l.box(-.3,.3,h*q,h*q+.9,-R*(1-.32*q/.8)-.05,-R*(1-.32*q/.8)+.2,(60,70,80),False) for q in(.24,.42,.6)];l.box(-.6,.6,.9,3.,-R-.08,-R+.3,(70,96,120),False);l.cyl(0,0,R*1.12,h*.8,h*.8+.3,(226,226,220),n,bottom=True)
    for i in range(12): a=i*math.pi/6;p=(R*1.08*math.cos(a),R*1.08*math.sin(a));q=(R*1.08*math.cos(a+math.pi/6),R*1.08*math.sin(a+math.pi/6));l.beam((p[0],h*.8+.3,p[1]),(p[0],h*.8+1.3,p[1]),.06,c);l.beam((p[0],h*.8+1.3,p[1]),(q[0],h*.8+1.3,q[1]),.06,c)
    l.cyl(0,0,R*.62,h*.8+.3,h*.8+.9,c,12);l.cyl(0,0,R*.56,h*.8+.9,h*.8+2.5,(176,214,222),12);l.cyl(0,0,.32,h*.8+1.,h*.8+2.3,(255,244,190),8);l.cyl(0,0,R*.72,h*.8+2.5,h*.8+3.5,(200,60,46) if band is None else band,12,r1=.12,bottom=True);l.beam((0,h*.8+3.4,0),(0,h*.8+4.6,0),.07,STL);l.light(0,h*.8+1.7,0,34,(17,16,11))
    if house: l.box(3.6,8.2,0,2.9,.6,5.,c);l.box(3.4,8.4,2.9,3.2,.4,5.2,(196,196,190),False,'tbnsew');win(l,r,'s',4,8,1.1,2.1,.6,3);win(l,r,'e',1.,4.6,1.1,2.1,8.2,2)
    bench_(l,-6,-3);bench_(l,-6,2.4);[tree(l,r,*p,0,2.2) for p in((-10.5,4),(-9.6,6.6),(10.4,-5),(11,-1))]
# ---- それぞれ ----
def sonbutsu(l,r):
    """塔ノ岳 尊仏山荘（小さめ）"""
    disc(l,11.8,(172,156,126),d=3.4)
    for i in range(26): a=r.uniform(0,6.28);d=r.uniform(8.6,11.4);s=r.uniform(.12,.4);l.box(d*math.cos(a)-s,d*math.cos(a)+s,-.1,s*1.1,d*math.sin(a)-s*.8,d*math.sin(a)+s*.8,sh((140,136,126),r.uniform(.85,1.1)),False)
    x0,x1,z0,z1=-4.6,4.6,2.6,8.6;l.box(x0-.25,x1+.25,-1.2,.55,z0-.25,z1+.25,(146,142,132));W=(134,98,70);l.box(x0,x1,.55,5.5,z0,z1,W)
    for i in range(24):
        x=x0+(x1-x0)*i/23
        for z,s in((z0,-1),(z1,1)): l.box(x-.035,x+.035,.55,5.5,min(z,z+s*.05),max(z,z+s*.05),sh(W,.78),False,'nsew')
    for i in range(16): z=z0+(z1-z0)*i/15;[l.box(min(x,x+s*.05),max(x,x+s*.05),.55,5.5,z-.035,z+.035,sh(W,.78),False,'nsew') for x,s in((x0,-1),(x1,1))]
    gable(l,x0,x1,z0,z1,5.5,2.1,(72,92,116),W,.55,'x')
    for k in range(12): x=x0-.5+(x1-x0+1.)*k/11;[l.beam((x,5.42,z),(x,7.62,(z0+z1)/2),.07,(60,78,100)) for z in(z0-.5,z1+.5)]
    for y,n in((1.55,4),(3.9,5)):
        for i in range(n):
            x=x0+(x1-x0)*(i+.5)/n
            if y<2 and i==1: continue
            for z,s,f in((z0,-1,'s'),(z1,1,'n')): l.box(x-.62,x+.62,y-.06,y+1.06,min(z,z+s*.09),max(z,z+s*.09),(228,222,208),False);l.pane(f,x-.54,x+.54,y,y+1.,z+s*.11,(94,120,134) if (i+int(y))%3 else (240,214,150));l.box(x-.02,x+.02,y,y+1.,min(z,z+s*.13),max(z,z+s*.13),(228,222,208),False,'nsew')
    dx=x0+(x1-x0)*1.5/4;l.box(dx-.95,dx+.95,.55,2.75,z0-1.1,z0,W);l.box(dx-1.2,dx+1.2,2.75,2.9,z0-1.45,z0,(72,92,116),False,'tbnsew');l.pane('s',dx-.5,dx+.5,.6,2.5,z0-1.13,(84,58,42));l.quad((dx-.8,.55,z0-1.1),(dx+.8,.55,z0-1.1),(dx+.8,0,z0-2.),(dx-.8,0,z0-2.),(150,146,136),(0,1,-.5),True)
    l.box(-1.3,3.7,2.78,3.5,z0-.2,z0-.08,(92,64,46),False);l.text('尊仏山荘',1.2,3.14,z0-.23,.56,(244,238,220),'s')
    l.box(2.9,3.4,6.2,8.4,6.6,7.1,(150,90,70),False);l.cyl(5.8,6.4,.62,0,1.7,(70,110,150),10,True);l.box(-6.6,-5.2,0,1.6,5.4,7.8,(118,86,62));l.box(-6.8,-5.,1.6,1.75,5.2,8.,(80,88,96),False,'tbnsew')   # 水のタンク・薪小屋
    for i in range(3): x=-3.2+i*2.1;l.quad((x-.95,5.72,2.35),(x+.95,5.72,2.35),(x+.95,7.0,4.55),(x-.95,7.0,4.55),(30,42,72),(0,1,-.6))
    l.beam((5.2,5.6,8.),(5.2,10.4,8.),.1,STL);[l.beam((5.2,10.2,8.),(5.2+1.1*math.cos(a),10.2+1.1*math.sin(a),7.9),.09,WHT) for a in(.5,2.6,4.7)];l.light(dx,2.6,z0-1.4,7,(9,7.4,4.6));l.light(1.5,4.2,z0-1.,7,(6,5,3))
    # 山頂：標柱・尊仏の石像・ベンチ・道しるべ
    post(l,'塔ノ岳山頂',-2.2,-5.2,2.9);l.text('一四九一米',-2.2,.52,-5.39,.14,(36,32,30),'s',True) if 0 else None;l.box(-3.2,-1.2,-.2,.35,-6.,-4.4,(150,146,136));board(l,'標高1491m',-5.8,-4.6,2.2,0,(120,88,62))
    l.box(5.3,6.5,-.2,.6,-4.6,-3.4,(150,146,136));loft(l,[(0,5.9,-4.,.42,.36),(0,5.9,-4.,.42,.36)],(150,148,140)) if 0 else None;l.cyl(5.9,-4.,.42,.6,1.3,(158,156,148),8,r1=.32);l.cyl(5.9,-4.,.3,1.3,1.75,(158,156,148),8,r1=.24);l.cyl(5.9,-4.,.2,1.75,2.15,(162,160,152),8,r1=.14);l.cyl(5.9,-3.72,.46,.7,2.3,(140,138,130),8,r1=.3) if 0 else None
    for x,z in((1.6,-4.4),(1.6,-8.2),(-6.4,-.4),(-6.6,-8.0) if 0 else (5.4,-7.6)): tableset(l,x,z)
    for i in range(6): l.box(-9.6+i*1.25,-8.45+i*1.25,-.25-(5-i)*0,.12,-1.2,.9,(136,102,72),False) if 0 else None
    l.box(8.2,8.4,0,2.4,-1.2,-1.,(140,104,72),True);[l.box(8.3-(.9 if s<0 else 0),8.3+(.9 if s>0 else 0),2.0-k*.42,2.32-k*.42,-1.24,-1.18,(170,134,96),False) for k,s in((0,1),(1,-1),(2,1))];[l.text(t,8.3+s*.45,2.16-k*.42,-1.26,.2,(40,34,30),'s') for k,s,t in((0,1,'丹沢山'),(1,-1,'大倉'),(2,1,'鍋割山'))]
    return dict(spawn=(0,-1.))
def fujisan(l,r):
    disc(l,12.6,(128,96,82),d=5.)
    for i in range(40): a=r.uniform(0,6.28);d=r.uniform(7,12);s=r.uniform(.15,.6);l.box(d*math.cos(a)-s,d*math.cos(a)+s,-.1,s,d*math.sin(a)-s,d*math.sin(a)+s,sh((112,76,64),r.uniform(.8,1.2)),False)
    torii(l,0,-9.4,.62,c=(236,234,228));l.box(-3.4,3.4,-.2,.7,3,8.,(120,108,100));l.box(-3,3,.7,3.2,3.4,7.6,(120,88,62));gable(l,-3.1,3.1,3.2,7.8,3.2,1.6,(84,78,74),(120,88,62),.6);l.pane('s',-1,1,.8,2.7,3.36,(80,54,40));l.box(-1.3,1.3,2.75,3.3,3.1,3.3,(60,46,38),False);l.text('奥宮',0,3.02,3.06,.42,(236,214,140),'s')
    l.box(-10,-5.2,-.2,2.4,.6,7.4,(110,98,90));l.box(-10.2,-5.,2.4,2.6,.4,7.6,(90,96,100),False,'tbnsew');[l.box(-10+r.uniform(0,4.6),-9.6+r.uniform(.3,4.7),2.6,2.9,.8+i*.6,1.2+i*.6,(120,110,104),False) for i in range(10)];win(l,r,'s',-9.6,-5.6,1.,2.,.6,3);l.text('頂上小屋',-7.6,2.1,.52,.4,WHT,'s')
    l.box(5.2,10.4,-.2,3.2,1.6,7.6,(222,226,228));l.cyl(7.8,4.6,2.3,3.2,3.7,(206,210,212),14);[l.cyl(7.8,4.6,2.6*math.cos(a0),4.6+2.6*math.sin(a0),4.6+2.6*math.sin(a1),(244,246,246),14,top=False,r1=2.6*math.cos(a1)) for a0,a1 in((-.35,.1),(.1,.55),(.55,1.),(1.,1.5))];win(l,r,'s',5.6,10,1.2,2.3,1.6,4)
    post(l,'日本最高峰',-4.4,-5.,2.8,w=.4);post(l,'富士山',4.,-6.4,2.2,w=.4,c=(168,164,156));board(l,'標高3776m',0,-4.,2.6);tableset(l,7.2,-3.4);l.light(0,2.6,2.,7,(8,6,4));return dict(spawn=(0,-1.6))
def owakudani(l,r):
    disc(l,23,(166,158,136));
    for x,z,R in((-9,8,5.),(4,13,4.),(-14,-2,3.4),(-3,4,2.6)): [l.tri((x,.03+.01*k,z),(x+R*f*math.cos(i*.7),.03+.01*k,z+R*f*math.sin(i*.7)),(x+R*f*math.cos((i+1)*.7),.03+.01*k,z+R*f*math.sin((i+1)*.7)),c,(0,1,0)) for k,(f,c) in enumerate(((1.,(214,196,110)),(.7,(196,186,150)),(.45,(150,172,176)))) for i in range(9)];steam(l,x,z,.2,7.,6);rock(l,r,x+R*.9,z,-.3,1.4,1.3,(150,140,110),7,True,2)
    # 黒たまご・茶屋・ロープウェイの駅
    l.cyl(-3,-14,1.,-.2,.8,(150,146,136),12,True);[l.cyl(-3,-14,1.35*math.cos(a0),2.3+1.75*math.sin(a0),2.3+1.75*math.sin(a1),(44,42,44),14,top=False,r1=1.35*math.cos(a1)) for a0,a1 in zip(np.arange(-1.4,1.4,.35),np.arange(-1.05,1.8,.35))];l.text('黒たまご',-3,.36,-15.02,.34,WHT,'s')
    l.box(7,21,-.2,.4,-9,1.,CONC);l.box(7.6,20.4,.4,4.6,-8.4,.4,(228,222,206));gable(l,7.6,20.4,-8.4,.4,4.6,2.6,(150,66,48),(228,222,206),.9);win(l,r,'s',8,20,1.2,3.2,-8.4,6,w=.8);l.box(9.6,18.4,3.5,4.5,-8.7,-8.5,(110,60,44),False);l.text('大涌谷駅',14,4.,-8.73,.74,WHT,'s')
    P0=np.array([14,8.,1.]);P1=np.array([16,15.,19.]);l.box(12,16,.4,7.,-1,1.2,(200,204,206))
    for s in(-1.5,1.5): l.beam((14+s,7.6,0),(15+s,14.6,18.5),.09,DGR)
    l.beam((15,0,18.5),(15,15,18.5),.7,STL,True);l.box(13,17,14.6,15,18.2,18.8,STL,False,'tbnsew')
    for t,s in((.3,-1.5),(.72,1.5)): q=np.array([14+t+s,7.6+7*t,18.5*t]);l.beam(tuple(q),tuple(q-[0,1.4,0]),.1,DGR);l.box(q[0]-1.1,q[0]+1.1,q[1]-3.6,q[1]-1.4,q[2]-1.1,q[2]+1.1,(220,70,50),True,'tbnsew');[l.pane(f,*((q[0]-.9,q[0]+.9) if f in'sn' else (q[2]-.9,q[2]+.9)),q[1]-2.7,q[1]-1.7,p,GLA) for f,p in(('s',q[2]-1.13),('n',q[2]+1.13),('e',q[0]+1.13),('w',q[0]-1.13))]
    board(l,'大涌谷',-10,-13,3.);[bench_(l,x,-11) for x in(-7,1)];return dict(spawn=(2,-9),heli=(-13,-10.5) if 0 else None)
def shinmei(l,x,z,w,d,y,h):
    """神明造：掘立柱・茅葺き・千木・鰹木"""
    x0,x1,z0,z1=x-w/2,x+w/2,z-d/2,z+d/2;[l.cyl(a,b,.22,y-.3,y+h,CYP,8,True) for a in np.linspace(x0,x1,4) for b in(z0,z1)];l.box(x0-.7,x1+.7,y+1.3,y+1.5,z0-.7,z1+.7,sh(CYP,1.1),True,'tbnsew');l.box(x0,x1,y+1.5,y+h,z0,z1,(196,158,112));[l.box(x0-.02,x1+.02,y+q,y+q+.08,z0-.02,z1+.02,sh(CYP,.86),False,'nsew') for q in np.arange(1.9,h,.42)];l.pane('s',x-.7,x+.7,y+1.55,y+h-.3,z0-.05,(120,84,58))
    for a in(x0-.7,x1+.7): l.beam((a,y+2.2,z0-.7),(a,y+2.2,z1+.7),.08,(196,158,112))
    l.beam((x0-.7,y+2.2,z0-.7),(x1+.7,y+2.2,z0-.7),.08,(196,158,112));H=y+h;R=d*.72
    for s in(-1,1): l.quad((x0-1.4,H-.25,z+s*(d/2+1.2)),(x1+1.4,H-.25,z+s*(d/2+1.2)),(x1+1.4,H+R,z),(x0-1.4,H+R,z),THC,(0,1,s*.9),True);l.quad((x0-1.4,H-.75,z+s*(d/2+1.2)),(x1+1.4,H-.75,z+s*(d/2+1.2)),(x1+1.4,H-.25,z+s*(d/2+1.2)),(x0-1.4,H-.25,z+s*(d/2+1.2)),sh(THC,.8),(0,0,s));l.quad((x0-1.4,H-.75,z+s*(d/2+1.2)),(x1+1.4,H-.75,z+s*(d/2+1.2)),(x1+1.4,H+R-.6,z),(x0-1.4,H+R-.6,z),sh(THC,.66),(0,-1,s*.4))
    for a,s in((x0-1.4,-1),(x1+1.4,1)):
        for q in(-1,1): l.quad((a,H-.75,z+q*(d/2+1.2)),(a,H-.25,z+q*(d/2+1.2)),(a,H+R,z),(a,H+R-.6,z),sh(THC,.74),(s,0,0));l.beam((a+s*.1,H-.4,z+q*(d/2+1.2)),(a+s*.1,H+R+2.0,z-q*1.35),.22,(206,170,120))
        l.tri((a-s*1.4,H,z0),(a-s*1.4,H,z1),(a-s*1.4,H+R*.9,z),(196,158,112),(s,0,0))
    l.box(x0-1.3,x1+1.3,H+R-.1,H+R+.3,z-.55,z+.55,(150,116,82),False);[l.beam((a,H+R+.5,z-1.),(a,H+R+.5,z+1.),.42,(214,180,128)) for a in np.linspace(x0-.4,x1+.4,6)]
def ise(l,r):
    disc(l,25,(196,190,174));shinmei(l,0,9,11,6,0,5.4);shinmei(l,-10.5,13,5,3.6,0,3.6);shinmei(l,10.5,13,5,3.6,0,3.6)
    for a,b in(((-17,1),(-3,1)),((3,1),(17,1)),((-17,1),(-17,19)),((17,1),(17,19)),((-17,19),(17,19))):
        D=np.hypot(b[0]-a[0],b[1]-a[1]);n=int(D/.5);[l.box(a[0]+(b[0]-a[0])*i/n-.16,a[0]+(b[0]-a[0])*i/n+.16,0,1.9,a[1]+(b[1]-a[1])*i/n-.16,a[1]+(b[1]-a[1])*i/n+.16,sh((186,150,106),1-.06*(i%2)),False,'tnsew') for i in range(n+1)];geo.box(l.P,min(a[0],b[0])-.1,max(a[0],b[0])+.1,0,1.9,min(a[1],b[1])-.1,max(a[1],b[1])+.1,CYP);l.beam((a[0],1.6,a[1]),(b[0],1.6,b[1]),.12,sh(CYP,.9))
    for z,s in((1.,.7),(-19,1.)): torii(l,0,z,s,c=(190,154,110))
    l.flat(-2,2,-24,1,.05,(214,210,198))
    for i in range(20): s=r.choice([-1,1]);cedar(l,r,s*r.uniform(6.5,20),r.uniform(-18,-2),r.uniform(12,19))
    for i in range(9): a=.25+i*.33;cedar(l,r,23*math.cos(a),23*math.sin(a),r.uniform(13,20))
    [lantern(l,s*3.,z,2.2) for s in(-1,1) for z in(-15,-9,-3)];post(l,'伊勢神宮',4.2,-21.5,2.8,w=.5);return dict(spawn=(0,-12),heli=None)
def meoto(l,r,sea=(0,1)):
    disc(l,15,(190,180,150));c=(110,100,88);dz=getattr(l,'sea',20)+12;x1,z1,x2,z2=-4.5,dz,5.8,dz+2;l.quad((-1.5,.03,13),(1.5,.03,13),(1.5,-3.6,dz-14),(-1.5,-3.6,dz-14),(196,186,160),(0,1,0)) if 0 else None
    rock(l,r,x1,z1,-6,14.5,6.2,c,11,True,6);rock(l,r,x2,z2,-6,9.8,3.2,c,9,True,5);torii(l,x1,z1,.34,8.1);A=np.array([x1+2.6,6.2,z1]);B=np.array([x2-1.8,1.2,z2])
    pt=lambda t:tuple(A+(B-A)*t-np.array([0,math.sin(t*math.pi)*.9,0]))
    for i in range(10): l.beam(pt(i/10),pt((i+1)/10),.62,(222,204,150));l.beam(pt(i/10+.05),tuple(np.array(pt(i/10+.05))-[0,1.1,0]),.1,(226,208,156)) if i%2 else None
    [l.cyl(x,z,w,y,y+.55,(222,204,150),12,top=True) for x,z,w,y in((x1,z1,2.95,5.6),(x2,z2,1.95,.9))]
    for i in range(12): a=i*.55;rock(l,r,12*math.cos(a)*1.1,dz-6+r.uniform(-1,5),-3.6,4.4,r.uniform(1.2,2.4),c,7,True,3) if math.cos(a)**2>.12 else None
    torii(l,0,9.5,.8,c=(200,196,186));l.box(-9.6,-3.8,-.2,.7,-4.4,1.2,(150,146,136));l.box(-9.2,-4.2,.7,3.4,-3.6,.6,(164,92,64));hip(l,-9.2,-4.2,-3.6,.6,3.4,1.9,(76,104,92),.8);l.pane('s',-7.8,-5.6,.8,2.9,-3.64,(232,222,196));[lantern(l,x,5.,1.8) for x in(-3.4,3.4)]
    for i in range(6): pine(l,r,r.choice([-1,1])*r.uniform(8,13),r.uniform(-9,6) if i else 3,r.uniform(5,7.5))
    board(l,'夫婦岩',5,-7,2.6);bench_(l,5,3);bench_(l,8,3);return dict(spawn=(2,-3))
def tahoto(l,x,z,y,s=1.):
    a=5.*s;l.box(x-a-2*s,x+a+2*s,y-.6,y+1.3*s,z-a-2*s,z+a+2*s,(176,172,160));y+=1.3*s;H=4.6*s;l.box(x-a,x+a,y,y+H,z-a,z+a,(238,234,224))
    for q in np.linspace(-a,a,6): [l.box(x+u-.2*s,x+u+.2*s,y,y+H,z+v-.2*s,z+v+.2*s,VER,False,'nsew') for u,v in((q,-a),(q,a),(-a,q),(a,q))]
    [l.box(x-a-.1,x+a+.1,y+H*h-.15,y+H*h+.15,z-a-.1,z+a+.1,VER,False,'nsew') for h in(.1,.75,.97)];l.pane('s',x-a*.18,x+a*.18,y+.3,y+H*.7,z-a-.06,(120,50,36));roof2(l,x-a,x+a,z-a,z+a,y+H,3.2*s,(70,84,82),2.6*s,False);Y=y+H+2.*s;l.cyl(x,z,3.5*s,Y,Y+2.2*s,(240,238,230),20,r1=2.7*s);l.cyl(x,z,2.9*s,Y+2.2*s,Y+4.4*s,(238,234,224),20,True);[l.box(x+2.9*s*math.cos(t)-.14*s,x+2.9*s*math.cos(t)+.14*s,Y+2.2*s,Y+4.4*s,z+2.9*s*math.sin(t)-.14*s,z+2.9*s*math.sin(t)+.14*s,VER,False,'nsew') for t in np.arange(12)*math.pi/6];l.cyl(x,z,3.3*s,Y+4.3*s,Y+4.9*s,VER,20,r1=3.9*s);q=3.4*s;roof2(l,x-q,x+q,z-q,z+q,Y+5.*s,4.*s,(70,84,82),2.6*s,False);Y+=9.*s;l.cyl(x,z,.8*s,Y,Y+.7*s,(196,160,70),8);l.beam((x,Y,z),(x,Y+6.4*s,z),.22*s,(206,170,76));[l.cyl(x,z,(.75-.05*i)*s,Y+(1.4+.5*i)*s,Y+(1.56+.5*i)*s,(206,170,76),8,bottom=True) for i in range(8)];l.cyl(x,z,.3*s,Y+6.2*s,Y+6.9*s,(224,186,84),6)
def koya(l,r):
    l.hp=(-9,-14);disc(l,25,(188,182,164));tahoto(l,-6,6,0,1.05);hall(l,7,18,3,12,0,4.4,(170,130,96),(84,90,92),(110,76,54),5,1.8);[cedar(l,r,24*math.cos(a),24*math.sin(a),r.uniform(12,20)) for a in np.arange(-.5,3.7,.27)];[cedar(l,r,r.choice([-1,1])*r.uniform(17,22),r.uniform(-12,2),r.uniform(12,18)) for _ in range(9)];[lantern(l,x,-6,2.2) for x in(-12,0,8,16)];hall(l,-4,4,-17,-13.4,0,3.6,(206,90,60),(84,90,92),VER,3,1.4,base=.3) if 0 else None;post(l,'高野山',4,-14,2.8,w=.5);board(l,'根本大塔',3.4,-5.4,3.);return dict(spawn=(4,-10),heli=(-9,-14))
def daibutsuden(l,r):
    l.hp=(21,-17);disc(l,37,(200,192,170));y=0;l.box(-22,22,-.8,1.6,4,34,(176,172,160));l.quad((-6,1.6,4),(6,1.6,4),(6,0,.6),(-6,0,.6),(186,182,170),(0,1,-.6),True);wc=(238,234,224);bc=(116,78,56);Y=1.6
    l.box(-19,19,Y,Y+8.4,7,31,wc)
    for i in range(8): x=-19+38*i/7;[l.box(x-.42,x+.42,Y,Y+8.4,z-.42,z+.42,bc,False,'nsew') for z in(7,31)]
    for i in range(7): z=7+24*i/6;[l.box(x-.42,x+.42,Y,Y+8.4,z-.42,z+.42,bc,False,'nsew') for x in(-19,19)]
    for h in(.4,5.6,8.): l.box(-19.2,19.2,Y+h,Y+h+.45,6.8,31.2,bc,False,'nsew')
    for i in(1,2,4,5): l.pane('s',-19+38*(i+.12)/7,-19+38*(i+.88)/7,Y+.9,Y+5.4,6.9,(120,86,62));l.pane('s',-2.6,2.6,Y+.2,Y+6.4,6.55,(40,30,26))
    l.pane('s',-2.2,2.2,Y+6.6,Y+8.2,6.5,(96,66,48));roof2(l,-19,19,7,31,Y+8.4,5.2,(92,100,104),3.6,False);l.box(-14,14,Y+10.6,Y+17.,11,27,wc);[l.box(-14+28*i/6-.36,-14+28*i/6+.36,Y+10.6,Y+17,z-.36,z+.36,bc,False,'nsew') for i in range(7) for z in(11,27)];l.box(-14.2,14.2,Y+14.4,Y+14.8,10.8,27.2,bc,False,'nsew');l.box(-14.2,14.2,Y+16.5,Y+17,10.8,27.2,bc,False,'nsew')
    l.quad((-4.4,Y+10.6,6.2),(4.4,Y+10.6,6.2),(3.4,Y+13.6,9.6),(-3.4,Y+13.6,9.6),(92,100,104),(0,1,-.6)) if 0 else None;roof2(l,-14,14,11,27,Y+17,8.2,(92,100,104),4.,True);[(l.box(x-.5,x+.5,Y+25.4,Y+28.,18.4,19.6,(232,190,70),False),l.beam((x,Y+28,19),(x-np.sign(x)*.9,Y+29,19),.5,(232,190,70))) for x in(-10.4,10.4)]
    l.cyl(0,-8,1.1,-.2,.8,(150,146,136),8,True);l.cyl(0,-8,.35,.8,2.4,(96,118,100),8);l.cyl(0,-8,1.,2.4,4.3,(150,150,90),8);l.cyl(0,-8,1.5,4.3,5.2,(96,118,100),8,r1=.2,bottom=True)
    for x,z,a in((-9,-14,0),(-6,-18,1),(8,-12,2),(11,-19,3),(-15,-8,4),(4,-23,5)): deer(l,x,z,a)
    for a in np.arange(0,6.3,.3):
        if not(4.3<a<5.1): (puffy if r.random()<.35 else cedar)(l,r,34.5*math.cos(a),34.5*math.sin(a),r.uniform(6,9))
    [lantern(l,s*5.,z,2.4) for s in(-1,1) for z in(-24,-18,-12,-5)];post(l,'東大寺',7,-28,3.,w=.55);return dict(spawn=(0,-20),heli=(21,-17))
def deer(l,x,z,a,c=(168,118,78)):
    T=L();T.box(-.22,.22,.75,1.25,-.55,.55,c,False,'tbnsew');[T.box(p-.05,p+.05,0,.76,q-.05,q+.05,sh(c,.8),False,'nsew') for p in(-.15,.15) for q in(-.45,.45)];T.beam((0,1.15,-.5),(0,1.7,-.8),.2,c);T.box(-.11,.11,1.6,1.85,-1.12,-.7,c,False,'tbnsew');[T.beam((s*.06,1.8,-.78),(s*.3,2.25,-.7),.05,(130,100,76)) for s in(-1,1)];T.box(-.1,.1,.95,1.2,.55,.68,WHT,False);put_(l,T,x,0,z,a)
def horyuji(l,r):
    l.hp=(12,-10);disc(l,23,(204,196,174));T=L();pagoda(T,r);put_(l,T,-9.5,0,-3,0,1.);hall(l,3.5,15.5,5,15,0,3.6,(236,230,216),(86,88,86),(136,92,66),5,1.8);l.box(5.6,13.4,6.2,8.4,7,13,(236,230,216));roof2(l,5.6,13.4,7,13,8.4,2.8,(86,88,86),1.7,True);[pine(l,r,20*math.cos(a),20*math.sin(a),r.uniform(5.5,8)) for a in np.arange(-.4,3.6,.33)];[lantern(l,x,-9,2.) for x in(-3,3)];post(l,'法隆寺',-5,-17,2.6,w=.45);return dict(spawn=(0,-14),heli=(12,-10))
def gassho(l,r,x,z,phi,s=1.):
    T=L();w,d,h=5.2*s,7.*s,2.7*s;T.box(-w-.4,w+.4,-1.,.35,-d-.4,d+.4,(150,146,136));T.box(-w,w,.35,h,-d,d,(120,92,68));R=8.4*s;o=1.3*s
    for q in(-1,1): T.quad((q*(w+o),h-1.*s,-d-.9),(q*(w+o),h-1.*s,d+.9),(0,h+R,d+.9),(0,h+R,-d-.9),THC,(q,.7,0),True);T.quad((q*(w+o)*.97,h-1.5*s,-d-.9),(q*(w+o)*.97,h-1.5*s,d+.9),(q*(w+o),h-1.*s,d+.9),(q*(w+o),h-1.*s,-d-.9),sh(THC,.75),(q,-.4,0));T.quad((q*(w+o)*.94,h-1.5*s,-d-.9),(q*(w+o)*.94,h-1.5*s,d+.9),(0,h+R-.8*s,d+.9),(0,h+R-.8*s,-d-.9),sh(THC,.6),(-q,-.5,0));[T.quad((q*(w+o),h-1.*s,z_),(0,h+R,z_),(0,h+R-.8*s,z_),(q*(w+o)*.94,h-1.5*s,z_),sh(THC,.8),(0,0,z_)) for z_ in(-d-.9,d+.9)]
    for z_,f in((-d,'s'),(d,'n')):
        T.tri((-w-.6,h-.2,z_),(w+.6,h-.2,z_),(0,h+R-.7*s,z_),(206,190,160),(0,0,z_));
        for k,(y,n) in enumerate(((.6,5),(h+1.*s,4),(h+3.2*s,2),(h+5.*s,1))): W_=(w*.86 if k==0 else (w+.6)*(1-(y-h+1.2*s)/R)*.82);[T.pane(f,-W_+2*W_*(i+.15)/n,-W_+2*W_*(i+.85)/n,y,y+(1.5 if k==0 else 1.1)*s,z_+(-.05 if z_<0 else .05),(238,214,150) if (i+k)%3==0 else (96,84,72)) for i in range(n)]
    T.beam((0,h+R+.15,-d-1.1),(0,h+R+.15,d+1.1),.7*s,sh(THC,.86));put_(l,T,x,0,z,phi)
def shirakawa(l,r):
    disc(l,32.6,(122,142,82));G=[(-16,12,.1,1.),(2,17,-.05,1.05),(18,9,.12,.95),(-19,-9,0.,.9),(20,-12,-.1,.9)]
    for x,z,p,s in G: gassho(l,r,x,z,p,s);l.light(x,2.,z-8.6*s,8,(9,7,4))
    def pad(x0,x1,z0,z1,c): l.box(x0-.4,x1+.4,-.4,.22,z0-.4,z1+.4,(112,116,72),False);l.flat(x0,x1,z0,z1,.25,c);[l.box(x-.12,x+.12,.25,.7,z0+.5,z1-.5,(140,170,84),False) for x in np.arange(x0+.7,x1,1.1)]
    pad(-8,4,-4,6,(120,140,120));pad(-11,-1,-18,-8,(120,140,120));pad(6,12,-6,3,(120,140,120));l.flat(-1.6+4,1.6+4,-30,-6,.05,(186,176,150));[cedar(l,r,31*math.cos(a),31*math.sin(a),r.uniform(8,14)) for a in np.arange(-.3,3.6,.22)];post(l,'白川郷',7,-25,2.6,w=.45);[lantern(l,x,-22,1.8) for x in(1,7.4)];return dict(spawn=(4,-20),heli=(-8,-25) if 0 else None)
def yubatake(l,r):
    disc(l,25,(178,172,160));l.box(-6.6,6.6,-.3,.8,-7.,11,(120,112,100),False);l.flat(-6.2,6.2,-6.6,10.6,.55,(120,196,176));geo.box(l.P,-6.6,6.6,-.3,1.,-7,11,GRY)
    for i in range(7): x=-5.1+i*1.7;l.box(x-.5,x+.5,.7,1.05,-3.6,10.4,(150,118,84),False);l.flat(x-.36,x+.36,-3.5,10.3,1.06,(190,222,196));l.tri((x-.36,1.05,-3.6),(x+.36,1.05,-3.6),(x,.56,-4.6),(220,238,226),(0,.4,-1))
    for a,b in(((-7.4,-8),(7.4,-8)),((-7.4,-8),(-7.4,12)),((7.4,-8),(7.4,12)),((-7.4,12),(7.4,12))): D=np.hypot(b[0]-a[0],b[1]-a[1]);n=int(D/1.6);[l.box(a[0]+(b[0]-a[0])*i/n-.14,a[0]+(b[0]-a[0])*i/n+.14,0,1.15,a[1]+(b[1]-a[1])*i/n-.14,a[1]+(b[1]-a[1])*i/n+.14,(176,172,162),False) for i in range(n+1)];l.beam((a[0],.9,a[1]),(b[0],.9,b[1]),.16,(176,172,162))
    for x,z in((-3,2),(3,6),(0,-4.6),(-4,9)): steam(l,x,z,1.,6.5,6)
    for x,z,p,n in((-17.5,4,math.pi/2,'湯の宿'),(17.5,4,-math.pi/2,'草津館')): T=L();ryokan(T,r,n,3);k=np.array(T.V.P).reshape(-1,3);s=min(1.,11./np.ptp(k[:,2]),22./np.ptp(k[:,0]));put_(l,T,np.sign(x)*9.6,0,2.,-np.sign(x)*math.pi/2,s)
    [(l.box(x-.1,x+.1,0,2.6,z-.1,z+.1,(70,54,44),False),l.box(x-.3,x+.3,2.3,3.1,z-.3,z+.3,(250,226,160),False,'tbnsew'),l.light(x,2.6,z,8,(9,7,4))) for x,z in((-8.4,-9.4),(8.4,-9.4),(-8.4,13.4),(8.4,13.4))];hall(l,-4,4,14.4,19.6,0,3.4,(150,112,80),(84,90,92),(104,74,54),3,1.2,base=.5);post(l,'草津温泉',5,-14,2.8,w=.5);return dict(spawn=(0,-12),heli=None)
def tsukuba(l,r):
    disc(l,14.6,(160,152,134),d=6.);[rock(l,r,x,z,-1,h,R,(132,128,120),8,True,3) for x,z,h,R in((-9,7,4.4,3),(-11,2,3.,2.2),(9.6,8,3.6,2.6),(11,-3,2.4,1.8))];T=L();l.box(-3,3,-.2,1.2,3,8.6,(150,146,136));l.box(-2.4,2.4,1.2,3.8,3.8,7.8,(170,96,66));hip(l,-2.4,2.4,3.8,7.8,3.8,2.,(84,110,96),.9);l.pane('s',-1.4,1.4,1.3,3.4,3.76,(232,222,196));l.quad((-1.3,1.2,3),(1.3,1.2,3),(1.3,0,1.2),(-1.3,0,1.2),(170,166,156),(0,1,-.6),True);torii(l,0,-5,.72)
    for sx in(-1,1):
        for sz in(-1,1): l.beam((7+sx*1.6,0,2+sz*1.6),(7+sx*.3,20,2+sz*.3),.22,WHT if sx>0 else (214,80,50),True)
    for k in range(6): a,b=20*k/6,20*(k+1)/6;u,v=1.6-1.3*k/6,1.6-1.3*(k+1)/6;[(l.beam((7-u,a,2+s*u),(7+v,b,2+s*v),.1,WHT),l.beam((7+s*u,a,2-u),(7+s*v,b,2+v),.1,WHT)) for s in(-1,1)]
    l.beam((7,20,2),(7,25,2),.16,(214,80,50));[l.cyl(7,2.-0,1.1,h,h+.25,WHT,10,bottom=True) for h in(9,14)];l.light(7,25.2,2,20,(18,2,1));l.box(-11,-4.6,0,3.4,-6,-1,(226,220,206));gable(l,-11,-4.6,-6,-1,3.4,1.6,(150,66,48),(226,220,206),.6);win(l,r,'s',-10.6,-5,1.,2.4,-6,4);l.text('女体山駅',-7.8,2.9,-6.05,.5,(60,40,30),'s');post(l,'筑波山',3.4,-8.6,2.6,w=.45);return dict(spawn=(0,-2.4))
def buddha_stand(l,r):
    l.hp=(-19,-14);disc(l,33,(190,186,170));l.flat(-3,3,-33,-10,.05,(214,210,198));l.cyl(0,6,10,-.3,3,(170,166,154),24,True);l.cyl(0,6,8.4,3,6,(182,178,166),24,True)
    for k,(R,y,c) in enumerate(((7.6,6,1.),(6.6,7.6,1.08))):
        for i in range(16): a=i*math.pi/8+k*.2;p=(R*math.cos(a),R*math.sin(a));q=((R-1.6)*math.cos(a+.36),(R-1.6)*math.sin(a+.36));s=((R-1.6)*math.cos(a-.36),(R-1.6)*math.sin(a-.36));l.tri((q[0],y,6+q[1]),(s[0],y,6+s[1]),(p[0]*1.12,y+2.2,6+p[1]*1.12),sh(BRZ,c+.05*(i%2)),(p[0],.6,p[1]));l.tri((q[0],y+1.9,6+q[1]),(s[0],y+1.9,6+s[1]),(p[0]*1.12,y+2.2,6+p[1]*1.12),sh(BRZ,c*.9),(0,1,0))
    l.cyl(0,6,5.6,6,9.2,BRZ,20,True)
    # 体：衣のすそ → 肩 → 首
    S=[(9,4.9,3.6),(12,4.3,3.2),(20,4.2,3.1),(28,4.6,3.2),(36,5.4,3.4),(41,5.8,3.4),(44,5.1,3.),(45.8,3.2,2.4),(46.6,1.7,1.7),(47.6,1.6,1.6)];n=20;R_=[[(a*math.cos(i*2*math.pi/n)*(1+.035*math.cos(i*2*math.pi/n*6)),y,6+b*math.sin(i*2*math.pi/n)*(1+.05*math.cos(i*2*math.pi/n*6))) for i in range(n)] for y,a,b in S]
    for A,B in zip(R_[:-1],R_[1:]):
        for i in range(n): j=(i+1)%n;l.quad(A[i],A[j],B[j],B[i],sh(BRZ,.97+.06*(i%2)),(A[i][0]+A[j][0],.1,A[i][2]+A[j][2]-12),True)
    for k in range(6): y0=14+k*4.;[l.beam((-3.6+k*.1,y0+3.4,6-2.9),(0,y0,6-3.35),.34,sh(BRZ,.84)),l.beam((3.6-k*.1,y0+3.4,6-2.9),(0,y0,6-3.35),.34,sh(BRZ,.84))]   # 衣のひだ
    for q in(-1,1): l.beam((q*5.4,41,6),(q*6.2,32,4.6),2.3,BRZ,True);l.beam((q*6.2,32,4.6),(q*4.4,(38.5 if q>0 else 26.5),1.2),1.9,BRZ,True);l.box(q*4.4-.9,q*4.4+.9,(38.5 if q>0 else 25),(42. if q>0 else 27.6),.5,1.4,sh(BRZ,1.1),False,'tbnsew');l.beam((q*5.8,33,6.4),(q*5.4,18,6.6),1.6,sh(BRZ,.92))
    H=[(47.2,1.7,1.8),(48.6,2.5,2.6),(50.6,2.8,2.9),(52.6,2.7,2.8),(54.,2.1,2.2),(54.8,1.3,1.3),(56.,1.0,1.0),(56.7,.3,.3)];R_=[[(a*math.cos(i*2*math.pi/14),y,6+b*math.sin(i*2*math.pi/14)) for i in range(14)] for y,a,b in H]
    for k,(A,B) in enumerate(zip(R_[:-1],R_[1:])):
        for i in range(14): j=(i+1)%14;fr=8.5<=i+.5<=12.5 and k<3;l.quad(A[i],A[j],B[j],B[i],sh(BRZ,1.12) if fr else (66,92,86) if k>=2 else BRZ,(A[i][0]+A[j][0],.2,A[i][2]+A[j][2]-12),k in(1,3))
    [l.box(q*1.-.55,q*1.+.55,50.5,50.72,3.06,3.4,(52,72,66),False) for q in(-1,1)];l.box(-.28,.28,49.7,50.6,2.9,3.4,sh(BRZ,1.15),False);l.box(-.6,.6,49.1,49.32,3.2,3.5,(80,104,94),False);l.box(-.2,.2,51.6,51.95,3.05,3.4,(236,206,120),False);[l.box(q*2.8-.25,q*2.8+.25,48.8,51.4,5.6,6.4,BRZ,False) for q in(-1,1)]
    n=24;[l.quad((5.*math.cos(a),50.6+5.*math.sin(a),9),(5.*math.cos(b),50.6+5.*math.sin(b),9),(4.2*math.cos(b),50.6+4.2*math.sin(b),9),(4.2*math.cos(a),50.6+4.2*math.sin(a),9),(214,184,96),(0,0,s)) for a,b in[(i*2*math.pi/n,(i+1)*2*math.pi/n) for i in range(n)] for s in(-1,1)];l.light(0,60 if 0 else 57.5,6,26,(16,2,1))
    for a in np.arange(0,6.3,.2): (None if 4.4<a<5.0 else puffy(l,r,31*math.cos(a),31*math.sin(a),r.uniform(3.5,5.5)))
    for i in range(60): a=r.uniform(0,6.28);d=r.uniform(14,27);c=[(224,90,120),(240,200,90),(230,140,190),(240,240,236)][i%4];x,z=d*math.cos(a),6*0+d*math.sin(a);(abs(x)>4 and not hpad(l,x,z,1.)) and l.box(x-.7,x+.7,0,.35,z-.7,z+.7,c,False)
    [lantern(l,s*4.5,z,2.6) for s in(-1,1) for z in(-28,-20,-12)];post(l,'牛久大仏',6,-29,3.,w=.5);return dict(spawn=(0,-17),heli=(-19,-14))
def daibutsu(l,r):
    disc(l,19,(196,190,172));l.box(-6.6,6.6,-.3,1.8,-.4,11.6,(150,146,136));y=1.8;C=(104,140,122)
    # 結跏趺坐
    loft(l,[(-5.6,3.6,y+1.2,.5,.9),(-3.4,2.6,y+1.5,2.4,1.5),(0,2.2,y+1.5,3.,1.55),(3.4,2.6,y+1.5,2.4,1.5),(5.6,3.6,y+1.2,.5,.9)],C,'x',True);S=[(1.5,3.9,3.),(4.,3.5,2.6),(6.4,3.4,2.4),(7.6,3.1,2.1),(8.4,1.8,1.6),(8.9,1.05,1.1)];n=16;R_=[[(a*math.cos(i*2*math.pi/n),y+h,5.4+b*math.sin(i*2*math.pi/n)) for i in range(n)] for h,a,b in S]
    for A,B in zip(R_[:-1],R_[1:]): [l.quad(A[i],A[(i+1)%n],B[(i+1)%n],B[i],sh(C,.97+.05*(i%2)),(A[i][0]+A[(i+1)%n][0],.2,A[i][2]+A[(i+1)%n][2]-10.8),True) for i in range(n)]
    for q in(-1,1): l.beam((q*3.2,y+7.2,5.2),(q*3.9,y+4.,4.4),1.7,C);l.beam((q*3.9,y+4.,4.4),(q*.9,y+3.,1.9),1.4,C);[l.beam((q*(2.6-k*.5),y+6.6-k*.9,3.2),(q*.2,y+4.6-k*.5,2.7),.2,sh(C,.84)) for k in range(3)]
    l.box(-1.2,1.2,y+2.9,y+3.5,1.2,2.4,sh(C,1.1),False);H=[(8.6,1.2,1.3),(9.5,1.75,1.8),(10.8,1.95,2.),(12.,1.75,1.8),(12.8,1.1,1.1),(13.3,.75,.75),(13.7,.2,.2)];R_=[[(a*math.cos(i*2*math.pi/14),y+h,5.2+b*math.sin(i*2*math.pi/14)) for i in range(14)] for h,a,b in H]
    for k,(A,B) in enumerate(zip(R_[:-1],R_[1:])): [l.quad(A[i],A[(i+1)%14],B[(i+1)%14],B[i],sh(C,1.12) if 8.5<=i+.5<=12.5 and k<2 else (72,100,90) if k>=2 else C,(A[i][0]+A[(i+1)%14][0],.2,A[i][2]+A[(i+1)%14][2]-10.4),k==1) for i in range(14)]
    [l.box(q*.7-.38,q*.7+.38,y+10.6,y+10.76,3.2,3.5,(52,74,66),False) for q in(-1,1)];l.box(-.2,.2,y+10.,y+10.6,3.,3.5,sh(C,1.15),False);l.box(-.42,.42,y+9.6,y+9.76,3.3,3.6,(84,110,98),False);[l.box(q*1.95-.16,q*1.95+.16,y+9.,y+11.2,5.,5.6,C,False) for q in(-1,1)]
    [lantern(l,q*8.5,-2,2.6) for q in(-1,1)];l.cyl(0,-3.4,1.,0,1.1,(96,110,100),10,True);[puffy(l,r,17*math.cos(a),17*math.sin(a),r.uniform(5,7.5),0,(96,132,70) if r.random()<.6 else SAK) for a in np.arange(-.5,3.7,.3)];hall(l,-4,4,-15.4,-12.6,0,3.2,(170,130,96),(84,90,92),(110,76,54),3,1.1,base=.2,steps=False) if 0 else None;post(l,'鎌倉大仏',5,-12,2.7,w=.45);[bench_(l,q*10,4,0,'z') for q in(-1,1)];l.light(0,5,-3,14,(8,7,5));return dict(spawn=(0,-8))
def narita(l,r):
    l.hp=(16,-10);disc(l,27,(200,194,178));T=L();pagoda(T,r);put_(l,T,-13,0,-4,0,.95);hall(l,-6,12,5,19,0,5.2,(236,228,210),(80,94,100),VER,7,2.6,rh=6.);[puffy(l,r,25.4*math.cos(a),25.4*math.sin(a),r.uniform(5,7.5),0,(96,132,70)) for a in np.arange(-.4,3.6,.24)];l.cyl(3,-2,1.2,0,1.6,(96,110,100),10,True);steam(l,3,-2,1.7,3.,4);[lantern(l,x,-9,2.4) for x in(-4,10)];hall(l,-1,7,-22,-18.6,0,4.4,(206,90,60),(80,94,100),VER,3,1.6,base=.2,steps=False) if 0 else None;torii(l,3,-20,.9,c=(176,172,162)) if 0 else None;post(l,'成田山',-2,-19,2.8,w=.5);return dict(spawn=(3,-8),heli=(16,-10))
def skytree(l,r):
    disc(l,23,(196,198,198));C=(226,234,240);C2=(196,210,224);h1,h2,H=92,118,166;n=12
    W=lambda y:11.*(1-y/h1)**1.35*.72+2.9;Y=np.r_[0,7,15,24,34,44,54,64,74,83,h1];ring=lambda y,k:[((W(y)*(1+(.16*math.cos(3*(a+k)) if y<70 else 0)*(1-y/70)))*math.cos(a+k),(W(y)*(1+(.16*math.cos(3*(a+k)) if y<70 else 0)*(1-y/70)))*math.sin(a+k)) for a in np.arange(n)*2*math.pi/n]
    for i,(a,b) in enumerate(zip(Y[:-1],Y[1:])):
        A,B=ring(a,0),ring(b,0)
        for k in range(n): j=(k+1)%n;l.beam((A[k][0],a,A[k][1]),(B[k][0],b,B[k][1]),.62-.03*i,C,i<3);l.beam((A[k][0],a,A[k][1]),(B[j][0],b,B[j][1]),.26,C2);l.beam((A[j][0],a,A[j][1]),(B[k][0],b,B[k][1]),.26,C2);l.beam((B[k][0],b,B[k][1]),(B[j][0],b,B[j][1]),.34,C)
    l.cyl(0,0,2.2,0,h1,(206,216,226),12,True)
    def deck(y,R,h): l.cyl(0,0,R*.62,y-2.4,y,(206,216,226),24,r1=R);l.cyl(0,0,R,y,y+h*.3,C,24,True,top=False);l.cyl(0,0,R*1.02,y+h*.3,y+h*.72,(70,104,130),24,top=False,r1=R*1.08);l.cyl(0,0,R*1.08,y+h*.72,y+h,C,24,True,bottom=True);l.cyl(0,0,R*.7,y+h,y+h+1.6,C2,24)
    deck(h1,6.8,7.);l.cyl(0,0,2.6,h1+8,h2,C,14,True);[l.cyl(0,0,2.7,y,y+.4,C2,14,top=False) for y in np.arange(h1+10,h2,3)];deck(h2,4.6,5.);l.cyl(0,0,1.7,h2+6,h2+18,C,12,r1=1.4);l.cyl(0,0,1.2,h2+18,h2+32,C2,10,r1=.8);[l.cyl(0,0,1.9,y,y+.5,WHT,12,bottom=True) for y in(h2+17,h2+24,h2+31)];l.beam((0,h2+32,0),(0,H,0),.5,WHT)
    for y,rr,c in((H+.5,40,(18,3,2)),(h1+3,26,(4,9,16)),(h2+3,20,(4,9,16)),(48,30,(4,7,13)),(12,22,(4,7,13))): l.light(7. if y<60 else 0,y,0,rr,c)
    l.box(-21,-11,-.2,7.6,4,16,(214,218,222),top=(170,176,180));[l.pane(f,a,b,1.,6.4,p,GLA) for f,a,b,p in(('s',-20,-12,3.96),('e',5,15,-10.96))];l.box(-20.6,-11.4,6.5,7.4,3.7,4,(60,110,160),False);l.text('展望台入口',-16,6.95,3.66,.62,WHT,'s');[tree(l,r,20*math.cos(a),20*math.sin(a),0,4.6) for a in np.arange(.2,2.2,.3)];bench_(l,14,-12);bench_(l,-14,-12);board(l,'東京の空の塔',10,-17,3.4,0,(40,70,120)) if 0 else None;return dict(spawn=(9,-13))
def tomioka(l,r):
    l.hp=(15,-16);disc(l,33,(184,170,140));B=(160,84,64);WF=(222,214,196)
    def long_(x0,x1,z0,z1,F=2):
        l.box(x0-.3,x1+.3,-.8,.4,z0-.3,z1+.3,(160,156,146));l.box(x0,x1,.4,.4+3.9*F,z0,z1,B);n=int((x1-x0)/3.6)
        for f,p,s in(('s',z0,-1),('n',z1,1)):
            for i in range(n+1): x=x0+(x1-x0)*i/n;l.box(x-.16,x+.16,.4,.4+3.9*F,min(p,p+s*.12),max(p,p+s*.12),WF,False,'nsew')
            for k in range(F):
                y=.4+3.9*k;l.box(x0,x1,y+3.6,y+3.9,min(p,p+s*.12),max(p,p+s*.12),WF,False,'tbns')
                for i in range(n): a=x0+(x1-x0)*(i+.5)/n;l.pane(f,a-.75,a+.75,y+1.1,y+3.,p+s*.06,(226,226,216));l.pane(f,a-.6,a+.6,y+1.25,y+2.85,p+s*.08,(88,110,116));l.box(a-.03,a+.03,y+1.25,y+2.85,min(p,p+s*.1),max(p,p+s*.1),(226,226,216),False,'nsew')
        gable(l,x0,x1,z0,z1,.4+3.9*F,(z1-z0)*.3,(92,98,104),B,.9)
        for a in(x0,x1): win(l,r,'w' if a==x0 else 'e',z0+1,z1-1,1.5,3.4,a,3);
    long_(-28,8,14,22.5);long_(-28,14,-3,3.5) if 0 else None;long_(-29,-20.4,-16,10) if 0 else None;long_(-26,16,-6,2);l.cyl(20,14,1.7,0,24,(176,170,160),14,True,r1=1.1);l.cyl(20,14,1.4,24,24.8,(140,136,128),14);l.box(14,25,0,4.6,17,24,(210,204,190));gable(l,14,25,17,24,4.6,2.,(92,98,104),(210,204,190),.5);l.cyl(25,6,4.,0,2.4,(110,90,80),16,True);l.box(-4.4,3.8,3.6,4.5,-6.3,-6.14,(70,60,52),False);l.text('富岡製糸場',-.3,4.05,-6.33,.66,WHT,'s');[puffy(l,r,x,-12+r.uniform(-1,1),r.uniform(5,6.5)) for x in(-24,-17,-10,20,26)];[l.box(x-.4,x+.4,0,2.6,-18.6,-17.8,B) for x in(-7,3)];return dict(spawn=(0,-14),car=(15,-16))
def takayama(l,r):
    disc(l,35,(176,170,156));l.flat(-3.4,3.4,-34,33,.04,(150,148,142));[l.box(s*3.3-.18,s*3.3+.18,-.02,.09,-33,33,(120,118,112),False) for s in(-1,1)]
    for s in(-1,1):
        z=-15.
        while z<27: T=L();w,_,d=machiya(T,r);z+=w;put_(l,T,s*4.6,0,z,-s*math.pi/2);l.light(s*4.4,2.4,z,5,(7,5,3)) if r.random()<.5 else None;z+=w+.1
    # 赤い中橋と小川
    l.flat(-33,33,-25.6,-19.4,.05,(96,150,166)) if 0 else None;l.box(-34,-3.6,-.3,.12,-26,-19,(120,116,106),False);l.box(3.6,34,-.3,.12,-26,-19,(120,116,106),False);[l.flat(a,b,-25.2,-19.8,.16,(84,136,152)) for a,b in((-33,-3.8),(3.8,33))];k=8
    for i in range(k): z0,z1=-28+11*i/k,-28+11*(i+1)/k;f=lambda z:1.5*math.sin((z+28)/11*math.pi);l.quad((-2.8,f(z0)+.06,z0),(2.8,f(z0)+.06,z0),(2.8,f(z1)+.06,z1),(-2.8,f(z1)+.06,z1),(150,110,80),(0,1,0),True);[(l.beam((s*2.8,f(z0)+1.15,z0),(s*2.8,f(z1)+1.15,z1),.2,VER,True),l.beam((s*2.8,f(z0),z0),(s*2.8,f(z0)+1.4,z0),.24,VER),l.beam((s*2.8,f(z0)+.6,z0),(s*2.8,f(z1)+.6,z1),.12,VER)) for s in(-1,1)]
    [puffy(l,r,x,z,r.uniform(5,7)) for x,z in((-10,-17),(-18,-16.6),(-26,-17),(10,-28),(18,-27.6),(-14,-28),(-22,-27),(26,-18))];T=L();hall(T,-5,5,0,8,0,3.8,(150,112,80),(84,90,92),(104,74,54),5,1.4);put_(l,T,0,0,24,0) if 0 else None;torii(l,0,31.,.7) if 0 else None;post(l,'飛騨高山',4.2,-31.4,2.6,w=.45);[cedar(l,r,34*math.cos(a),34*math.sin(a),r.uniform(8,13)) for a in np.arange(.3,2.9,.22)];return dict(spawn=(0,-14),heli=(20,-9) if 0 else None)
def shiro(name,n,s,rc,band=None):
    def f(l,r): disc(l,21,(170,166,146));T=L();castle(T,r,False,n,s,band);put_(l,T,0,0,-15.5*s,0);[puffy(l,r,19*math.cos(a),19*math.sin(a),r.uniform(4.6,6.6)) for a in np.arange(-.3,6.,.42) if not 4.2<a<5.2];post(l,name,5,-17,2.7,w=.45);l.light(-7,2,-15,16,(9,8,6));l.light(7,2,-15,16,(9,8,6));return dict(spawn=(0,-17.6))
    return f
def kashima(l,r):
    disc(l,25,(190,184,164));T=L();l.box(-6.4,6.4,-.3,.5,-9,-3.4,(160,156,146));[l.cyl(x,z,.34,.5,4.6,VER,8,True) for x in(-5,-1.9,1.9,5) for z in(-8,-4.4)];l.box(-5,-1.9,.5,4.4,-7.8,-4.6,(238,232,220));l.box(1.9,5,.5,4.4,-7.8,-4.6,(238,232,220));l.box(-5.6,5.6,4.4,5.,-8.6,-3.8,VER,True,'tbnsew');l.box(-4.8,4.8,5.,8.2,-7.8,-4.6,(238,232,220));[l.box(x-.2,x+.2,5,8.2,z-.2,z+.2,VER,False,'nsew') for x in np.linspace(-4.8,4.8,5) for z in(-7.8,-4.6)];roof2(l,-4.8,4.8,-7.8,-4.6,8.2,3.,(84,96,92),1.9,True);l.flat(-1.7,1.7,-24,8,.06,(210,206,194))
    hall(l,-6,6,8,16,0,4.,(150,112,80),(70,84,80),(110,66,48),5,1.8);torii(l,0,-19,1.1,c=(170,132,94));[cedar(l,r,s*r.uniform(6.5,21),r.uniform(-17,4),r.uniform(13,21)) for s in(-1,1) for _ in range(9)];[cedar(l,r,23.4*math.cos(a),23.4*math.sin(a),r.uniform(14,22)) for a in np.arange(.1,3.1,.28)];[lantern(l,s*3.,z,2.2) for s in(-1,1) for z in(-15,-11,0,4)];deer(l,7,-1,1.);deer(l,-8,1,2.4);post(l,'鹿島神宮',4.4,-22,2.8,w=.5);return dict(spawn=(0,-13))
def miho(l,r):
    disc(l,19,(206,190,146));[pine(l,r,*p,r.uniform(6,10)) for p in [(d*math.cos(a),d*math.sin(a)) for a,d in zip(r.uniform(0,6.28,34),r.uniform(6,18,34))] if not(abs(p[0])<2.4 and p[1]<4)];l.box(-2.2,2.2,-.2,.6,3.4,7.,(150,146,136));l.box(-1.5,1.5,.6,2.6,4,6.4,(164,92,64));hip(l,-1.5,1.5,4,6.4,2.6,1.4,(76,104,92),.7);torii(l,0,-6,.8,c=(200,196,186));post(l,'三保の松原',3.2,-12,2.6,w=.42);bench_(l,-4,-4);bench_(l,4,-2);return dict(spawn=(0,-9))
def yoshino(l,r):
    disc(l,25,(156,148,110));hall(l,-9,9,2,17,0,6.2,(120,84,60),(96,86,76),(84,58,44),5,3.,rh=7.,base=1.4);[puffy(l,r,d*math.cos(a),d*math.sin(a),r.uniform(5,8.5),0,[(240,196,210),(246,212,222),(232,180,198)][i%3]) for i,(a,d) in enumerate(zip(np.arange(0,6.28,.135),np.tile([24,21.4],24))) if not 4.4<a<5.0];[puffy(l,r,s*r.uniform(6,14),r.uniform(-15,-5),r.uniform(5,7),0,(242,204,216)) for s in(-1,1) for _ in range(4)];[lantern(l,s*3.2,z,2.2) for s in(-1,1) for z in(-16,-9)];post(l,'吉野山',4,-20,2.7,w=.45);return dict(spawn=(0,-12))
def nobeyama(l,r):
    l.hp=(-22,14);disc(l,39,(122,142,80));l.box(-6,6,-.4,1.2,2,14,CONC);l.cyl(0,8,8,-.2,.6,(170,168,160),24,True)
    # 45 m 電波望遠鏡（縮小：直径 26 m）
    for sx in(-1,1):
        for sz in(-1,1): l.beam((sx*5,1.2,8+sz*5),(sx*4.2,12,8+sz*1.4),.8,WHT,True)
        l.beam((sx*5,1.2,3),(sx*5,1.2,13),.9,WHT,True);l.beam((sx*4.6,6,5.2),(sx*4.6,6,10.8),.5,WHT)
    l.beam((-5,1.4,3),(5,1.4,3),.8,WHT);l.beam((-5,1.4,13),(5,1.4,13),.8,WHT);l.beam((-4.4,12,8),(4.4,12,8),1.3,(206,210,212),True);el=.95;ax=np.array([0,math.sin(el),-math.cos(el)]);u=np.array([1.,0,0]);v=np.cross(ax,u);O=np.array([0,13.4,7.4]);R=13.;m=20;rs=[0,.25,.5,.75,1.];P=lambda q,a,o=0:tuple(O+ax*(R*.32*q*q+o)+(u*math.cos(a)+v*math.sin(a))*R*q)
    for q0,q1 in zip(rs[:-1],rs[1:]):
        for i in range(m): a,b=i*2*math.pi/m,(i+1)*2*math.pi/m;l.quad(P(q0,a),P(q0,b),P(q1,b),P(q1,a),sh((238,240,240),.97+.04*(i%2)),tuple(ax),q1==1.);l.quad(P(q0,a,-.3),P(q0,b,-.3),P(q1,b,-.3),P(q1,a,-.3),(190,196,200),tuple(-ax))
    for i in range(m): a=i*2*math.pi/m;l.beam(P(1.,a,-.2),P(.3,a,-3.2),.2,(206,210,212));l.beam(P(.65,a,-.3),P(.3,a,-3.2),.16,(206,210,212));l.beam(P(.3,a,-3.2),P(.3,a+2*math.pi/m,-3.2),.3,(206,210,212))
    F=O+ax*R*.86;[l.beam(P(.72,a),tuple(F),.24,WHT) for a in(.78,2.35,3.93,5.5)];l.cyl(*(0,0),.01,0,.01,WHT,3);l.box(F[0]-.8,F[0]+.8,F[1]-.8,F[1]+.8,F[2]-.8,F[2]+.8,(206,210,212),False,'tbnsew');l.light(0,P(1.,math.pi/2 if v[1]>0 else -math.pi/2)[1]+.6,P(1.,math.pi/2 if v[1]>0 else -math.pi/2)[2],16,(16,2,1))
    def small(x,z,s=.32,az=0.):
        T=L();T.cyl(0,0,.6,0,3.4,WHT,8,True);O2=np.array([0,4.2,0]);A=np.array([0,.8,-.6]);U=np.array([1.,0,0]);V2=np.cross(A,U);Q=lambda q,a:tuple(O2+A*(1.2*q*q)+(U*math.cos(a)+V2*math.sin(a))*3.4*q)
        for q0,q1 in((0,.5),(.5,1.)): [T.quad(Q(q0,i*.524),Q(q0,(i+1)*.524),Q(q1,(i+1)*.524),Q(q1,i*.524),(238,240,240),tuple(s_*A)) for i in range(12) for s_ in(-1,1)]
        [T.beam(Q(.8,a),tuple(O2+A*3.),.1,WHT) for a in(.5,2.6,4.7)];put_(l,T,x,0,z,az)
    for i,(x,z) in enumerate(((-26,-8),(-18,-14),(-10,-20),(26,-8),(18,-14))): small(x,z)
    l.box(18,31,-.3,6.4,6,15,(232,232,226),top=(170,172,172));win(l,r,'s',18.5,30.5,1.,2.4,6,6);win(l,r,'s',18.5,30.5,4.,5.4,6,6);l.text('宇宙電波観測所',24.5,3.2,5.94,.8,(50,70,120),'s');[cedar(l,r,37*math.cos(a),37*math.sin(a),r.uniform(7,12)) for a in np.arange(.1,3.1,.17)];post(l,'野辺山',5,-27,2.7,w=.45);return dict(spawn=(0,-18),heli=(27,-20) if 0 else (-22,14))
def wheel(l,r,x,z,R,n=16,y=0.,cs=None):
    """観覧車"""
    H=R+4.;cs=cs or [(224,70,60),(240,170,50),(70,160,90),(50,120,200),(230,120,180),(140,90,180)]
    for s in(-1.7,1.7):
        for q in(-1,1): l.beam((x+q*R*.52,y,z+s*2.),(x,y+H,z+s),.6,WHT,True)
        P=[(x+R*math.cos(i*2*math.pi/n),y+H+R*math.sin(i*2*math.pi/n)) for i in range(n)]
        for i in range(n): p,q=P[i],P[(i+1)%n];l.beam((*p,z+s),(*q,z+s),.28,(236,238,240));l.beam((x,y+H,z+s),(*p,z+s),.13,(226,230,232));k=.72;l.beam((x+(p[0]-x)*k,y+H+(p[1]-y-H)*k,z+s),(x+(q[0]-x)*k,y+H+(q[1]-y-H)*k,z+s),.16,(236,238,240))
    l.beam((x,y+H,z-2.6),(x,y+H,z+2.6),1.2,(206,210,214))
    for i in range(n): a=i*2*math.pi/n;p=(x+R*math.cos(a),y+H+R*math.sin(a));c=cs[i%len(cs)];l.beam((*p,z-1.7),(*p,z+1.7),.16,STL);l.cyl(p[0],z,1.15,p[1]-2.6,p[1]-1.7,c,8,bottom=True);l.cyl(p[0],z,1.1,p[1]-1.7,p[1]-.7,(120,160,180),8);l.cyl(p[0],z,1.2,p[1]-.7,p[1]-.2,c,8,r1=.4);(i%4==0) and l.light(p[0],p[1],z-2,10,tuple(v/16 for v in c))
    l.box(x-5,x+5,y-.2,y+.7,z-4,z+4,CONC);l.box(x+3,x+6.6,y+.7,y+3.4,z-3.6,z-.6,(236,230,214));l.box(x+2.6,x+7.,y+3.4,y+3.7,z-4,z-.2,cs[0],False,'tbnsew')
def coaster(l,r,P,c=(214,60,60),sc=(236,238,240)):
    """ジェットコースター：閉じた線路 P（点の列）"""
    P=np.array(P,float);n=len(P);m=n*7;t=np.arange(m)/7;i=t.astype(int);f=(t-i)[:,None];a,b,c_,d=[P[(i+k)%n] for k in(-1,0,1,2)];C=.5*((2*b)+(-a+c_)*f+(2*a-5*b+4*c_-d)*f**2+(-a+3*b-3*c_+d)*f**3);C[:,1]=np.maximum(C[:,1],1.)
    for k in range(m):
        p,q=C[k],C[(k+1)%m];e=C[(k+2)%m];u=(q-p)/np.linalg.norm(q-p);w=np.cross([0,1,0],u);w/=np.linalg.norm(w)+1e-9;u2=(e-q)/np.linalg.norm(e-q);w2=np.cross([0,1,0],u2);w2/=np.linalg.norm(w2)+1e-9;[l.beam(tuple(p+w*s),tuple(q+w2*s),.2,c) for s in(-.6,.6)];l.beam(tuple(p-[0,.6,0]),tuple(q-[0,.6,0]),.34,c);l.beam(tuple(p-w*.6),tuple(p+w*.6),.12,c)
        if k%5==0 and p[1]>1.6: l.beam((p[0],0,p[2]),(p[0],p[1]-.6,p[2]),.36,sc,True);(p[1]>9) and [l.beam((p[0]+w[0]*s*3,0,p[2]+w[2]*s*3),(p[0],p[1]-1,p[2]),.24,sc) for s in(-1,1)]
    for j in range(4): k=(9+j*2)%m;p,q=C[k],C[k+1];y=math.atan2(-(q-p)[0],(q-p)[2]);T=L();T.box(-.75,.75,.15,1.,-1.,1.,[(40,90,170),(240,190,60)][j%2],False);T.box(-.6,.6,1.,1.6,.2,.4,DGR,False);put_(l,T,p[0],p[1],p[2],y)
def carousel(l,r,x,z,R=5.):
    l.cyl(x,z,R,-.2,.5,(236,226,206),16,True);l.cyl(x,z,.9,.5,4.4,(240,230,200),10,True);n=16
    for i in range(n): a,b=i*2*math.pi/n,(i+1)*2*math.pi/n;c=(214,60,70) if i%2 else (246,240,226);l.tri((x+R*1.05*math.cos(a),4.2,z+R*1.05*math.sin(a)),(x+R*1.05*math.cos(b),4.2,z+R*1.05*math.sin(b)),(x,6.8,z),c,(math.cos(a+.2),1,math.sin(a+.2)));l.quad((x+R*1.05*math.cos(a),4.2,z+R*1.05*math.sin(a)),(x+R*1.05*math.cos(b),4.2,z+R*1.05*math.sin(b)),(x+R*1.05*math.cos(b),3.6,z+R*1.05*math.sin(b)),(x+R*1.05*math.cos(a),3.6,z+R*1.05*math.sin(a)),(240,190,70) if i%2 else c,(math.cos(a+.2),0,math.sin(a+.2)))
    for i in range(8): a=i*math.pi/4;p=(x+R*.72*math.cos(a),z+R*.72*math.sin(a));l.beam((p[0],.5,p[1]),(p[0],4.2,p[1]),.08,(230,190,80));T=L();T.box(-.2,.2,.0,.5,-.6,.6,[(246,240,232),(150,100,70),(90,90,96)][i%3],False,'tbnsew');T.beam((0,.4,-.5),(0,1.,-.8),.22,(246,240,232));put_(l,T,p[0],1.2+.4*(i%2),p[1],a)
    l.beam((x,6.8,z),(x,8.2,z),.12,(230,190,80));l.light(x,3.6,z-R*.6,12,(10,8,5))
def yuenchi(l,r):
    disc(l,54,(150,164,104));l.flat(-4,4,-53,30,.05,(214,204,184));l.flat(-40,40,-12,-6,.055,(214,204,184));wheel(l,r,-24,20,17,16)
    coaster(l,r,[(10,3,-2),(22,4,-4),(34,9,2),(42,20,12),(38,25,24),(28,12,34),(16,4,38),(6,13,32),(8,17,22),(20,8,16),(32,5,22),(30,10,34),(18,14,44),(2,7,40),(-4,3,24),(0,3,8)]);carousel(l,r,-14,-20);l.box(6,18,-.2,3.8,-6,-1,(236,226,206)) if 0 else None
    # 入口の城門
    for s in(-1,1): l.cyl(s*7,-43,2.6,-.2,9,(236,226,210),12,True);l.cyl(s*7,-43,3.2,9,13.4,(80,120,190),12,r1=.1,bottom=True);[l.box(s*7-.4,s*7+.4,y,y+1.2,-45.7,-45.5,(80,96,130),False) for y in(3,6)];l.beam((s*7,13.4,-43),(s*7,15.4,-43),.1,STL);l.quad((s*7,15.4,-43),(s*7,14.4,-43),(s*7+1.6,14.6,-43),(s*7+1.6,15.2,-43),(224,70,60),(0,0,-1))
    l.box(-5,5,6,8.6,-43.6,-42.4,(224,70,90),True,'tbnsew');[l.text('富士山麓遊園地',0,7.3,q,1.2,WHT,f) for q,f in((-43.65,'s'),(-42.35,'n'))]
    for i,(x,z,n,c) in enumerate(((-30,-24,'売店',(224,120,60)),(-36,-12,'食堂',(60,140,170)),(22,-22,'おみやげ',(190,80,120)),(32,-16,'射的',(90,160,90)))): T=L();T.box(-3.6,3.6,-.2,3.4,0,5,(240,232,214));gable(T,-3.6,3.6,0,5,3.4,1.6,c,(240,232,214),.5);T.box(-3.,3.,2.5,3.3,-.2,0,c,False);T.text(n,0,2.9,-.23,.56,WHT,'s');T.pane('s',-2.8,2.8,.9,2.3,-.03,(80,90,96));put_(l,T,x,0,z,0)
    for k in range(9): a=k*2*math.pi/9;p=(26+5*math.cos(a),-36+5*math.sin(a));l.cyl(p[0],p[1],1.2,.1,.9,[(224,70,60),(60,130,200),(240,190,60)][k%3],10,r1=1.5);  # コーヒーカップ
    l.cyl(26,-36,7.6,-.2,.12,(206,196,210),20,True);l.cyl(26,-36,.8,.1,2.6,(240,220,120),8,r1=.4)
    l.cyl(-34,-36,6,-.2,.5,(180,176,166),20,True);l.cyl(-34,-36,5.4,.5,.55,(90,170,200),20);l.cyl(-34,-36,.6,.5,2.2,(200,196,186),8);[l.beam((-34,2.2,-36),(-34+1.8*math.cos(a),3.4,-36+1.8*math.sin(a)),.12,(210,236,244)) for a in np.arange(8)*.785]
    for a in np.arange(0,6.28,.115):
        if not 4.55<a<4.87: (puffy(l,r,52*math.cos(a),52*math.sin(a),r.uniform(5,7.5),0,(96,132,70) if r.random()<.7 else SAK))
    for x in(-4.8,4.8):
        for z in np.arange(-38,28,11): lamp(l,x,z,0,5.,False)
    return dict(spawn=(0,-33),heli=(38,-28) if 0 else (-6,-33) if 0 else None)
def mukogaoka(l,r):
    """向ヶ丘遊園：花の大階段・ばら苑・観覧車"""
    disc(l,39,(150,164,104));l.flat(-3.4,3.4,-38,-2,.05,(214,204,184));N=16;C=[(226,70,90),(246,206,80),(240,240,236),(236,140,180),(150,100,190)]
    l.box(-14,14,-.3,.2,-3,22,(176,170,158),False)
    for k in range(N):
        z0=-1+k*1.25;y=.45*k;l.box(-13,13,-.2,y+.45,z0,z0+1.27 if k<N-1 else 24,(206,200,186),True,'tsew')
        for i in range(24):
            x=-12+i*1.04
            if abs(x)<1.7 or abs(abs(x)-9)<.6: continue
            d=abs(abs(x)-5.4)+abs(k-7.5)*.62;l.box(x-.46,x+.46,y+.45,y+.78,z0+.25,z0+1.05,C[int(d)%5],False)
        l.box(-1.5,1.5,y+.45,y+.5,z0,z0+1.2,(226,222,210),False)
    [l.beam((s*13,.9,-1),(s*13,.45*N+.9,19),.25,(236,234,226),True,.9) for s in(-1,1)];y=.45*N;l.cyl(0,21.4,2.2,y,y+.6,(200,196,186),16,True);l.cyl(0,21.4,1.9,y+.6,y+.64,(96,176,206),16);[l.beam((0,y+.6,21.4),(1.2*math.cos(a),y+2.4,21.4+1.2*math.sin(a)),.1,(214,238,246)) for a in np.arange(7)*.9]
    wheel(l,r,25,12,12,12)
    # ばら苑
    l.flat(-34,-17,-14,14,.05,(196,180,150))
    for i in range(4):
        for j in range(6): x=-31.6+i*4.2;z=-11.6+j*4.4;l.box(x-1.5,x+1.5,0,.5,z-1.6,z+1.6,(70,110,60),False);[l.box(x+a-.22,x+a+.22,.5,.85,z+b-.22,z+b+.22,C[(i+j)%5],False) for a in(-1,0,1) for b in(-1.1,0,1.1)]
    for i in range(5): z=-9+i*4.4;l.beam((-35,0,z),(-35,2.8,z),.16,WHT);l.beam((-35.,2.8,z),(-33.4,2.8,z),.12,WHT)
    for s in(-1,1): l.box(s*5.2-.7,s*5.2+.7,-.2,5.4,-34.8,-33.4,(236,226,210));l.cyl(s*5.2,-34.1,1.,5.4,7.,(224,90,70),8,r1=.1,bottom=True)
    l.box(-4.6,4.6,4.,5.6,-34.5,-33.7,(70,150,110),True,'tbnsew');[l.text('向ヶ丘遊園',0,4.8,q,1.,WHT,f) for q,f in((-34.54,'s'),(-33.66,'n'))]
    carousel(l,r,15,-14,4.4);l.box(20,31,-.2,3.6,-26,-20,(240,232,214)) if 0 else None;[puffy(l,r,37*math.cos(a),37*math.sin(a),r.uniform(5,7),0,SAK if r.random()<.45 else (96,132,70)) for a in np.arange(0,6.28,.165) if not 4.4<a<5.0];[lamp(l,x,z,0,5.,False) for x in(-4.4,4.4) for z in(-28,-18,-8)];return dict(spawn=(0,-26))
def alpine(l,r):
    disc(l,19,(134,148,96));l.box(-7.4,7.4,-.3,1.,2,11,(140,136,128));l.box(-7,7,1.,6.6,2.4,10.6,(146,108,76));gable(l,-7,7,2.4,10.6,6.6,3.8,(176,58,44),(146,108,76),1.);[win(l,r,f,-6.4,6.4,y,y+1.3,p,5,w=.5) for f,p in(('s',2.4),('n',10.6)) for y in(1.9,4.6)];l.box(-7.6,7.6,3.9,4.1,1.2,2.4,(120,88,62),True,'tbnsew');[l.box(x-.1,x+.1,1,4,1.2,1.4,(120,88,62),False,'nsew') for x in(-7.4,-2.6,2.6,7.4)];l.box(-3,3,3.1,3.8,1.02,1.14,(84,58,42),False);l.text('穂高の山荘',0,3.45,1.,.5,WHT,'s')
    for i,(x,z) in enumerate(((-12,-3),(-9,-9),(10,-6),(13,0))): c=[(230,130,50),(60,140,190),(220,200,70),(120,170,90)][i];[l.tri((x-1.3,0,z+s*1.3),(x+1.3,0,z+s*1.3),(x,1.5,z),c,(0,.6,s)) for s in(-1,1)];[l.tri((x+s*1.3,0,z-1.3),(x+s*1.3,0,z+1.3),(x,1.5,z),sh(c,.86),(s,.6,0)) for s in(-1,1)]
    tableset(l,3,-3);tableset(l,-3,-3);[cedar(l,r,17.6*math.cos(a),17.6*math.sin(a),r.uniform(6,11)) for a in np.arange(-.2,3.4,.26)];post(l,'上高地',3,-13,2.6,w=.42);l.light(0,3.,1.4,9,(9,7,4));return dict(spawn=(0,-8))
def enoshima(l,r):
    """江の島：島の形ごと自作。北（-z）に広場と橋、頂上に展望灯台、参道と赤い鳥居、南は磯"""
    n=44;ph=r.uniform(0,6,4);A=np.arange(n)*2*math.pi/n;E=(1+.09*np.sin(3*A+ph[0])+.06*np.sin(5*A+ph[1])+.03*np.sin(9*A+ph[2]));ex,ez=74*E,52*E
    pr=[(0,17.),(.3,17.),(.42,16.2),(.56,13.),(.7,10.5),(.82,8.),(.9,4.6),(.95,1.2),(1.04,-1.6),(1.2,-7)];G=[]
    for f,h in pr:
        R=[]
        for i,a in enumerate(A):
            x=ex[i]*f*math.cos(a);z=ez[i]*f*math.sin(a);y=h+(r.uniform(-.7,.7) if .4<f<.96 else 0);t=max(0,min(1,(-z-26)/9))*(1 if f<.97 else 0);tx=max(0,min(1,(40-abs(x))/8));t*=tx;y=y*(1-t)+3.2*t if h>3.2 or t>.5 else y;R.append((x,y,z))
        G.append(R)
    for k in range(len(G)-1):
        for i in range(n):
            j=(i+1)%n;p,q,s_,t=G[k][i],G[k][j],G[k+1][j],G[k+1][i]
            for T3 in((p,q,s_),(p,s_,t)):
                e=np.cross(np.array(T3[1])-T3[0],np.array(T3[2])-T3[0]);L_=np.linalg.norm(e)
                if L_<1e-6: continue
                st=abs(e[1])/L_;y=np.mean([v[1] for v in T3]);fl=max(v[1] for v in T3)<3.3 and min(v[1] for v in T3)>3.1;c=(176,172,162) if fl else (196,182,146) if y<1.4 and st>.5 else (128,118,102) if st<.72 else (92,122,66);l.tri(*T3,sh(c,r.uniform(.94,1.06)),(0,1,0));l.P.tri(*T3,c,(0,1,0))
    # 広場・店・参道
    y=3.2;l.flat(-3,3,-50,-28,y+.05,(196,190,176));torii(l,0,-30,1.,y,c=(86,132,112));k=0
    for s in(-1,1):
        for i in range(3): T=L();(shop if i<2 else machiya)(T,r) if 1 else 0;put_(l,T,s*(5+0),y,-46+i*8.2,-s*math.pi/2);
    N=22   # 頂上への石段
    for i in range(N): z0=-27+i*.62;yy=y+(17-y)*(i+1)/N;l.box(-2,2,yy-3.,yy,z0,z0+.66,(178,174,164),True,'tsew')
    [l.beam((s*2,y+1,-27),(s*2,18.1,-27+N*.62),.14,(204,80,56)) for s in(-1,1)];torii(l,0,-10,.8,17,c=(204,66,46));l.box(-9,-4,16.8,17.6,-9,-4,(150,146,136));l.box(-8.6,-4.4,17.6,20.4,-8.6,-4.4,(200,76,54));hip(l,-8.6,-4.4,-8.6,-4.4,20.4,2.2,(76,150,130),.9)
    # 展望灯台
    X,Z=9,4;l.cyl(X,Z,6.,16.8,17.6,(206,204,196),20,True)
    for i in range(10): a=i*.628;b=a+.628;[l.beam((X+(3.4-1.3*q0)*math.cos(a+q0*1.2),17.6+20*q0,Z+(3.4-1.3*q0)*math.sin(a+q0*1.2)),(X+(3.4-1.3*q1)*math.cos(a+q1*1.2),17.6+20*q1,Z+(3.4-1.3*q1)*math.sin(a+q1*1.2)),.24,(236,240,242)) for q0,q1 in((0,.25),(.25,.5),(.5,.75),(.75,1))]
    l.cyl(X,Z,1.3,17.6,39,(214,220,224),12,True);l.cyl(X,Z,2.2,36.4,38.6,(236,240,242),20,r1=5.4);l.cyl(X,Z,5.4,38.6,39.4,(236,240,242),20,True);l.cyl(X,Z,5.1,39.4,41.8,(96,140,164),20,top=False,r1=5.5);l.cyl(X,Z,5.8,41.8,42.6,(236,240,242),20,True,bottom=True);l.cyl(X,Z,2.2,42.6,44.6,(236,240,242),14);l.cyl(X,Z,1.2,44.6,46.8,(190,220,226),10);l.cyl(X,Z,1.5,46.8,48,(236,240,242),10,r1=.2);l.light(X,45.8,Z,44,(17,16,11));l.light(X,35,Z,22,(4,9,16))
    for _ in range(90):
        a=r.uniform(0,6.28);d=r.uniform(.2,.86);x,z=62*d*math.cos(a),44*d*math.sin(a)
        if (abs(x)<4 and z<0) or z<-22 or np.hypot(x-X,z-Z)<8 or (-11<x<-2 and -11<z<-2): continue
        f=d;yy=np.interp(f*.88,[q for q,_ in pr],[h for _,h in pr])-.4;(pine if r.random()<.5 else puffy)(l,r,x,z,r.uniform(4.5,7.5),yy) if r.random()<.5 else puffy(l,r,x,z,r.uniform(4.5,7),yy,(88,126,66))
    for i in range(26): a=r.uniform(.15,3.0);rock(l,r,82*math.cos(a)*r.uniform(.92,1.12),58*math.sin(a)*r.uniform(.92,1.12),-4,r.uniform(3.6,7),r.uniform(1.4,3.4),(118,110,98),7,True,3)
    # 橋（弁天橋）と小さな港
    z0,z1=-150.,-48.
    for i in range(12): a=z0+(z1-z0)*i/12;b=z0+(z1-z0)*(i+1)/12;f=lambda z:3.2+2.6*math.sin((z-z0)/(z1-z0)*math.pi);l.quad((-4.4,f(a),a),(4.4,f(a),a),(4.4,f(b),b),(-4.4,f(b),b),(170,166,158),(0,1,0),True);l.quad((-2.9,f(a)+.03,a),(2.9,f(a)+.03,a),(2.9,f(b)+.03,b),(-2.9,f(b)+.03,b),(84,86,90),(0,1,0));l.quad((-4.4,f(a)-1.1,a),(4.4,f(a)-1.1,a),(4.4,f(b)-1.1,b),(-4.4,f(b)-1.1,b),(130,128,122),(0,-1,0));[(l.quad((s*4.4,f(a)-1.1,a),(s*4.4,f(b)-1.1,b),(s*4.4,f(b)+.35,b),(s*4.4,f(a)+.35,a),(186,182,172),(s,0,0),True),l.quad((s*4.1,f(a),a),(s*4.1,f(b),b),(s*4.1,f(b)+.35,b),(s*4.1,f(a)+.35,a),(186,182,172),(-s,0,0),True),l.beam((s*4.25,f(a)+1.1,a),(s*4.25,f(b)+1.1,b),.1,(86,132,112)),[l.beam((s*4.25,f(a+(b-a)*q)+.3,a+(b-a)*q),(s*4.25,f(a+(b-a)*q)+1.1,a+(b-a)*q),.08,(86,132,112)) for q in(0,.25,.5,.75)]) for s in(-1,1)];(i and i%2==0) and [l.cyl(s*2.6,a,.8,-9,f(a)-1.,(168,166,158),10,True) for s in(-1,1)];(i%3==1) and [lamp(l,s*4.0,a,f(a),4.6,False,False) for s in(-1,1)]
    l.quad((-4.4,3.2,-150),(4.4,3.2,-150),(4.4,1.1,-178),(-4.4,1.1,-178),(150,146,138),(0,1,-.1),True);[l.quad((q*4.4,3.2,-150),(q*4.4,1.1,-178),(q*4.4,-1.5,-178),(q*4.4,-1.5,-150),(160,156,148),(q,0,0),True) for q in(-1,1)]
    l.box(28,46,-6,1.5,-52,-44,(168,166,158),True);l.box(42,46,-6,1.5,-74,-52,(168,166,158),True);l.quad((30,3.2,-40),(34,3.2,-40),(34,1.5,-46),(30,1.5,-46),(170,166,158),(0,1,-.2),True);tou_=None
    T=L();T.cyl(0,0,.8,0,4.6,(206,56,46),10,True,r1=.6);T.cyl(0,0,.9,4.6,5.,WHT,10);T.light(0,5.4,0,14,(16,3,2));put_(l,T,44,1.5,-72);return dict(spawn=(0,-39.5),spy=3.2)
LH=lambda **k:(lambda l,r:(lighthouse(l,r,**k),dict(spawn=(0,-7)))[1])
def kyumei(l,r,name='救命救急センター'):
    """ドクターヘリの基地病院。正面（道の側）は −z。右手前がヘリポート"""
    W=(236,238,238);G=(74,104,122);GN=(40,140,96);RD=(206,52,48);l.hp=(-22,-12);disc(l,38,(168,170,166));l.box(-6,24,-.6,.05,-30,-10,(96,98,102),True)
    l.box(-14,18,-.4,18.,4,20,W,top=(168,172,172));l.box(18,30,-.4,10.8,6,20,(226,230,232),top=(168,172,172))
    for k in range(5): k<4 and win(l,r,'s',-13,17,.9+3.6*k+.3,2.9+3.6*k+.2,4,9,w=.72);win(l,r,'n',-13,17,1.2+3.6*k,3.1+3.6*k,20,9,w=.72);win(l,r,'w',5,19,1.2+3.6*k,3.1+3.6*k,-14,4,w=.7)
    for k in range(3): win(l,r,'e',7,19,1.2+3.6*k,3.1+3.6*k,30,4,w=.7);win(l,r,'s',19,29,1.2+3.6*k,3.1+3.6*k,6,3,w=.7)
    l.box(-14.2,18.2,18.,18.9,3.8,4.1,W);l.box(-14.2,18.2,18.,18.9,19.9,20.2,W);l.box(-14.2,-13.9,18.,18.9,3.8,20.2,W);l.box(17.9,18.2,18.,18.9,3.8,20.2,W)
    l.box(-13,-1,17.9,18.4,6,18,(200,204,204));heli(l,-7,12,18.45,5.8)   # 屋上のヘリポート
    l.box(8,15,18.,21.4,8,16,(214,218,218));l.box(9.2,13.8,21.4,23.2,3.9,4.15,W) if 0 else None
    for a,b,c,d in((12.4,13.6,13.6,17.4),(11.1,14.9,14.9,16.1)): l.box(a,b,c,d,3.78,3.96,GN,False)
    l.text(name,-1.5,16.3,3.94,1.7,(30,60,120),'s',mx=22)
    l.box(-4,8,3.5,4.0,-3,4,(214,218,220),True,'tbnsew');[l.box(x-.2,x+.2,.05,3.5,-2.7,-2.3,W) for x in(-3.6,7.6)];l.pane('s',-2,6,.1,3.2,3.93,G)
    l.box(19,29,3.4,3.9,0,6,RD,True,'tbnsew');[l.box(x-.2,x+.2,.05,3.4,.3,.7,W) for x in(19.4,28.6)];l.pane('s',20.5,27.5,.1,3.1,5.93,(60,80,96));l.text('救急入口',24,3.66,-.04,.42,WHT,'s')
    for x in(21.2,26.4):   # 救急車
        l.box(x-1.05,x+1.05,.5,2.5,-7.6,-2.2,WHT);l.box(x-1.07,x+1.07,1.1,1.35,-7.62,-2.18,RD,False,'nsew');l.box(x-.7,x+.7,2.5,2.75,-6.9,-6.4,RD,False);l.pane('s',x-.9,x+.9,1.5,2.25,-7.64,(40,50,62));[l.cyl(x+a,z,.05,0,.1,(30,30,32),6) for a in(-.9,.9) for z in(-6.6,-3.2)];[l.box(x+a-.12,x+a+.12,.02,.7,z-.35,z+.35,(30,30,32),False) for a in(-.95,.95) for z in(-6.6,-3.2)]
    l.box(-33,-24,-.3,5.6,4,16,(206,214,218),top=(120,132,140));l.pane('s',-32,-25,.1,4.6,3.94,(176,186,192));[l.pane('s',-32+i*1.4-.03,-32+i*1.4+.03,.1,4.6,3.92,(130,140,148)) for i in range(1,5)];l.text('ドクターヘリ格納庫',-28.5,5.1,3.93,.7,(30,60,120),'s',mx=8.4)
    l.box(-22.06,-21.94,0,5.2,1.9,2.02,(200,204,206),True);l.beam((-22,5.,2),(-20.6,4.7,2.2),.42,(236,110,40))   # 吹き流し
    for i in range(7): l.flat(2+i*2.8-.06,2+i*2.8+.06,-22,-17,.08,WHT)
    for i in range(6):
        if r.random()<.6: car(l,r,3.4+i*2.8,-19.5,'z',y=.06)
    for x,z in((-9,-28),(27,-14),(-2,-6)): l.beam((x,0,z),(x,6.5,z),.16,(130,136,142),True);l.box(x-.5,x+.5,6.5,6.65,z-.2,z+.2,(250,246,220),False,'tbnsew');l.light(x,6.2,z,13,(9,8.6,7.6))
    [puffy(l,r,x,z,5.,0,(92,128,66)) for x,z in((33,2),(-34,-2),(2,29),(14,29),(-10,29))]
    return dict(spawn=(-8,-8),heli=(-22,-12))
B_={'江の島':(enoshima,'Enoshima'),'塔ノ岳':(sonbutsu,'Mt. Tonodake'),'富士山頂':(fujisan,'Mt. Fuji Summit'),'大涌谷':(owakudani,'Owakudani'),'伊勢神宮':(ise,'Ise Shrine'),'夫婦岩':(meoto,'Meoto Iwa'),'高野山':(koya,'Koyasan'),'東大寺':(daibutsuden,'Nara Todaiji'),'法隆寺':(horyuji,'Horyuji'),'白川郷':(shirakawa,'Shirakawa-go'),'草津温泉':(yubatake,'Kusatsu Onsen'),'筑波山':(tsukuba,'Mt. Tsukuba'),'牛久大仏':(buddha_stand,'Ushiku Great Buddha'),'犬吠埼灯台':(LH(h=26,R=2.7),'Inubosaki Lighthouse'),'成田山':(narita,'Naritasan'),'スカイツリー':(skytree,'Tokyo Sky Tower'),'富岡製糸場':(tomioka,'Tomioka Silk Mill'),'高山':(takayama,'Hida-Takayama'),'犬山城':(shiro('犬山城',4,.9,None),'Inuyama Castle'),'野島崎灯台':(LH(h=20,R=2.5),'Nojimazaki Lighthouse'),'石廊崎灯台':(LH(h=13,R=2.),'Irozaki Lighthouse'),'御前崎灯台':(LH(h=18,R=2.5),'Omaezaki Lighthouse'),'伊良湖岬灯台':(LH(h=13,R=2.,house=False),'Irago Lighthouse'),'鎌倉大仏':(daibutsu,'Kamakura Great Buddha'),'鹿島神宮':(kashima,'Kashima Shrine'),'三保の松原':(miho,'Miho Pine Grove'),'彦根城':(shiro('彦根城',3,.95,None),'Hikone Castle'),'吉野山':(yoshino,'Mt. Yoshino'),'野辺山観測所':(nobeyama,'Nobeyama Observatory'),'河口湖遊園地':(yuenchi,'Kawaguchiko Park'),'向ヶ丘遊園':(mukogaoka,'Mukogaoka Yuen'),'鬼ヶ城灯台':(LH(h=15,R=2.2,band=(206,56,46)),'Kumano Lighthouse'),'上高地山荘':(alpine,'Kamikochi Lodge')}
for n_,e_ in(('房総救命救急センター','Boso Medical Center'),('伊豆救命救急センター','Izu Medical Center'),('遠州救命救急センター','Enshu Medical Center'),('信州救命救急センター','Shinshu Medical Center'),('浪速救命救急センター','Naniwa Medical Center')): B_[n_]=((lambda n_:lambda l,r:kyumei(l,r,n_))(n_),e_)
def heliport(l,x,z): l.box(x-9.6,x+9.6,-1.2,.06,z-10.6,z+10.6,(92,98,102),True);[l.flat(*q,.09,WHT) for q in((x-9.2,x+9.2,z-10.2,z-9.9),(x-9.2,x+9.2,z+9.9,z+10.2),(x-9.2,x-8.9,z-10.2,z+10.2),(x+8.9,x+9.2,z-10.2,z+10.2),(x-2.2,x-1.5,z-2.8,z+2.8),(x+1.5,x+2.2,z-2.8,z+2.8),(x-1.5,x+1.5,z-.35,z+.35))];[l.light(x+a,.5,z+b,4,(2,10,4)) for a in(-9,9) for b in(-10,10)]
if __name__=='__main__':
    S=json.load(open('/home/claude/land2/site.json'));V=L();MK=[];BN=[];FLX={'塔ノ岳':156.6,'富士山頂':370.2,'筑波山':80.5};H=np.load('/home/claude/fix/H2.npy')
    S.append(dict(name='江の島',p=[21812.,3338.],h=-.02,rad=80,link=None,rng=[0,0],ezz=[-.13,-1.]))
    for i,s in enumerate(S):
        f,en=B_[s['name']];l=L();l.sea=50.;r=np.random.default_rng(900+list(B_).index(s['name']));o=f(l,r);p=np.array(s['p']);y=FLX.get(s['name'],round(s['h'],2))+.02;ez=np.array([0.,1.])
        if s.get('link'): e=np.array(s['link'][4]);ez=(p-e)/np.hypot(*(p-e))
        elif s['name'] in('夫婦岩',) or '灯台' in s['name']:   # 海のほうを向く
            zz_,xx_=np.mgrid[-14:15,-14:15];h_=np.nan_to_num(H[int(p[1]/10)-14:int(p[1]/10)+15,int(p[0]/10)-14:int(p[0]/10)+15],nan=9);d_=np.where(h_<-1.2,np.hypot(xx_,zz_),1e9);k_=np.unravel_index(d_.argmin(),d_.shape);v=np.array([xx_[k_],zz_[k_]],float);sea_=float(np.hypot(*v)*10);ez=v/np.hypot(*v)
        elif s.get('ezz'): ez=np.array(s['ezz']);ez/=np.hypot(*ez)
        elif s['name'] in('犬山城','彦根城'): q=np.array(s['rp']);ez=(p-q)/np.hypot(*(p-q))
        ex=np.array([ez[1],-ez[0]]);w=lambda a,b:p+ex*a+ez*b;h=o.get('heli')
        if h: heliport(l,*h);BN.append(dict(name=en,edit=[*w(*h)],y=y+.06,b=[*w(h[0]+11.2,h[1])] if h[0]<0 else [*w(h[0]-11.2,h[1])],ez=ez.tolist(),size=[16.5,6,18.5],face=1 if h[0]<0 else -1))
        if o.get('car'): c=o['car'];l.box(c[0]-9,c[0]+9,-1,.05,c[1]-10,c[1]+10,(96,98,102),True);BN.append(dict(name=en,edit=[*w(*c)],y=y+.05,b=[*w(c[0]-10.2,c[1])],ez=ez.tolist(),size=[16.5,6,18.5],face=-1))
        put_(V,l,p[0],y,p[1],math.atan2(-ez[0],ez[1]));sp=w(*o['spawn']);MK.append([en,float(sp[0]),y+.05+o.get('spy',0),float(sp[1]),float(p[0]),float(p[1])]);X=np.array(l.V.P).reshape(-1,3);print(s['name'],len(l.V.P),len(l.P.P),'高さ',X[:,1].max().round(1),'半径',np.hypot(X[:,0],X[:,2]).max().round(1),'/',s['rad'])
    EX={}
    from dem import center
    for i,b in enumerate(BN):
        e=b['edit'];k=(2+int(e[0]//1000),3+int(e[1]//1000));o=center(*k);I=EX.setdefault(f'arid_island_{k[0]}_{k[1]}',{});ez=np.array(b['ez']);ex=np.array([ez[1],-ez[0]])*b['face'];q=b['b'];R=lambda X_:f'00="{X_[0]:.6f}" 02="{X_[1]:.6f}" 20="{-X_[1]:.6f}" 22="{X_[0]:.6f}"';Xb=np.array([-ex[1],ex[0]]);yb=b['y']+.943 if 0 else b['y']-.04+.943;t=f'<transform {R(Xb)} 30="{q[0]-o[0]:.3f}" 31="{yb:.3f}" 32="{q[1]-o[1]:.3f}"/>'
        I.setdefault('meshes',[]).append(f'\t\t<mesh id="sxl_b{i}" file_name="meshes/workbench.mesh">\n\t\t\t{t}\n\t\t</mesh>');I.setdefault('physics_meshes',[]).append(f'\t\t<physics_mesh id="sxl_b{i}_ph" file_name="meshes/workbench_phys.phys">\n\t\t\t{t}\n\t\t</physics_mesh>');s=b['size'];exx=np.array([ez[1],-ez[0]])
        I.setdefault('edit_areas',[]).append(f'\t\t<edit_area id="sxl_b{i}_edit" grid_size="3">\n\t\t\t<transform {R(exx)} 30="{e[0]-o[0]:.3f}" 31="{b["y"]+.02+s[1]/2:.3f}" 32="{e[1]-o[1]:.3f}"/>\n\t\t\t<size x="{s[0]}" y="{s[1]}" z="{s[2]}"/>\n\t\t</edit_area>');I.setdefault('interactables',[]).append(f'\t\t<interactable id="sxl_b{i}_it" target_object_id="sxl_b{i}_edit" label="Workbench" interact_type="2">\n\t\t\t<transform 30="{q[0]-o[0]:.3f}" 31="{yb:.3f}" 32="{q[1]-o[1]:.3f}"/>\n\t\t\t<size x="2" y="1.9" z="2"/>\n\t\t</interactable>')
    json.dump(MK,open('/home/claude/land2/marks.json','w'),ensure_ascii=False);from pt_emit import emit;emit(V,'/home/claude/out_lm','sw_land','sxl','lm',EX);print('作業台',len(BN))
