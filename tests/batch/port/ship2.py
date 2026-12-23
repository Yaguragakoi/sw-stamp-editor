# 大型船を作り直す（クルーズ船・コンテナ船・フェリー・自動車船）→ out_ship。箱の船は apply_ship で港のメッシュから抜く
import sys,os,json,math,re;ARG=sys.argv[1:];sys.argv=['x'];sys.path[:0]=['/home/claude/port','/home/claude/town','/home/claude/models','/home/claude/yk']
import numpy as np,geo,ships;from ak import *;from dem import center
OD='/home/claude/out_ship';CT=[(190,70,60),(60,110,170),(70,140,90),(214,150,50),(206,206,202),(90,96,104),(40,60,110),(150,60,50),(60,150,160)];WT=(240,241,240);BOOT=(140,46,40)
def hull(l,L_,W,H,c,line=None,red=.9,flat=False):
    """船首が -z。H：甲板の高さ"""
    w=W/2;h=L_/2;U=[0,.02,.05,.1,.17,.27,.8,.92,1.];dk=[.05,.34,.6,.82,.95,1,1,.98,.93];wl=[0,.1,.3,.58,.82,.98,1,.86,.62];sh_=[1.9,1.7,1.35,.9,.45,0,0,0,.2];rk=[-.028,-.014,-.004,0,0,0,0,0,0]
    lv=[-3.,red,red+.35,H*.62,H];S=[]
    for u,d,b,s,k in zip(U,dk,wl,sh_,rk):
        P=[]
        for y in lv:
            t=max(0,min(1,(y-red)/(H-red)));e=t**1.5;x=w*(b*(1-e)+d*e)*(1 if y>-1 else .9);P.append((x,y+(s*max(0,(y-red)/(H-red)) if y>red else 0),-h+u*L_+(rk[U.index(u)]*L_*t)))
        S.append(P)
    cs=[BOOT,(236,236,232),c,c]
    for A,B in zip(S[:-1],S[1:]):
        for i in range(4):
            for q in(-1,1): f=lambda p:(q*p[0],p[1],p[2]);l.quad(f(A[i]),f(B[i]),f(B[i+1]),f(A[i+1]),cs[i],(q,.05,-.25),True)
        a,b=A[4],B[4];l.quad((-a[0],a[1]-.02,a[2]),(a[0],a[1]-.02,a[2]),(b[0],b[1]-.02,b[2]),(-b[0],b[1]-.02,b[2]),(120,86,72) if not flat else (176,150,120),(0,1,0),True)
        for q in(-1,1):   # 手すり
            l.beam((q*(a[0]-.15),a[1]+1.,a[2]),(q*(b[0]-.15),b[1]+1.,b[2]),.07,WT);D=np.hypot(a[0]-b[0],a[2]-b[2]);[l.beam((q*(a[0]-.15+(b[0]-a[0])*k),a[1]+(b[1]-a[1])*k,a[2]+(b[2]-a[2])*k),(q*(a[0]-.15+(b[0]-a[0])*k),a[1]+(b[1]-a[1])*k+1.,a[2]+(b[2]-a[2])*k),.05,WT) for k in np.arange(0,1,2.4/max(D,2.4))]
    A=S[-1]
    for i in range(4): l.quad((-A[i][0],*A[i][1:]),(A[i][0],*A[i][1:]),(A[i+1][0],*A[i+1][1:]),(-A[i+1][0],*A[i+1][1:]),cs[i],(0,0,1),True)
    A=S[0]
    for i in range(1,4): l.quad((-A[i][0],*A[i][1:]),(A[i][0],*A[i][1:]),(A[i+1][0],*A[i+1][1:]),(-A[i+1][0],*A[i+1][1:]),cs[i],(0,0,-1))
    for q in(-1,1): l.box(q*w*.62-.5,q*w*.62+.5,H*.6,H*.6+1.2,-h+L_*.055,-h+L_*.062,(40,42,46),False)
    return h,w
def house(l,w,z0,z1,y,n,fh=2.7,wing=True,c=WT):
    for k in range(n):
        a=w*(1-.03*k);l.box(-a,a,y+k*fh,y+(k+1)*fh,z0,z1,c);l.box(-a-.3,a+.3,y+(k+1)*fh-.12,y+(k+1)*fh,z0-.5,z1+.5,sh(c,.95),False,'tbnsew')
        m=max(3,int(2*a/2.2));[l.pane('s' if s<0 else 'n',-a+2*a*(i+.25)/m,-a+2*a*(i+.75)/m,y+k*fh+1.,y+k*fh+1.9,(z0-.03 if s<0 else z1+.03),(50,62,76)) for i in range(m) for s in(-1,1)];p=max(2,int((z1-z0)/2.6));[l.pane('e' if s>0 else 'w',z0+(z1-z0)*(i+.3)/p,z0+(z1-z0)*(i+.7)/p,y+k*fh+1.,y+k*fh+1.9,s*(a+.03),(50,62,76)) for i in range(p) for s in(-1,1)]
    Y=y+n*fh;l.box(-w*.8,w*.8,Y,Y+2.8,z0+.6,z1-1,c);l.pane('s',-w*.78,w*.78,Y+1.,Y+2.3,z0+.56,(40,50,62));[l.pane('e' if s>0 else 'w',z0+.8,z0+3.6,Y+1.,Y+2.3,s*(w*.8+.03),(40,50,62)) for s in(-1,1)]
    if wing: l.box(-w*1.05,w*1.05,Y-.1,Y+.05,z0+.2,z0+3.,c,True,'tbnsew');[l.box(min(s*w*.8,s*w*1.05),max(s*w*.8,s*w*1.05),Y,Y+1.1,z0+.2,z0+.3,c,False,'nsew') for s in(-1,1)]
    l.box(-w*.85,w*.85,Y+2.8,Y+2.95,z0+.2,z1-.6,sh(c,.95),False,'tbnsew');l.beam((0,Y+2.9,(z0+z1)/2),(0,Y+8,(z0+z1)/2),.3,WT);l.box(-1.6,1.6,Y+5.6,Y+5.85,(z0+z1)/2-.15,(z0+z1)/2+.15,WT,False);l.beam((-1.8,Y+6.8,(z0+z1)/2),(1.8,Y+6.8,(z0+z1)/2),.1,WT);l.light(0,Y+8.3,(z0+z1)/2,14,(10,10,9));return Y+2.95
def funnel(l,z,y,w,d,h,c,band): l.box(-w,w,y,y+h,z-d,z+d,c);l.box(-w-.03,w+.03,y+h*.5,y+h*.78,z-d-.03,z+d+.03,band,False,'nsew');[l.cyl(q*w*.45,z,w*.22,y+h,y+h+1.,(40,42,46),8) for q in(-1,1)]
def container(l,r,L_,W,c):
    H=7.;h,w=hull(l,L_,W,H,c);house(l,w*.92,h-24,h-14,H,5);funnel(l,h-9.5,H,2.6,2.4,11,c,(236,236,232));nb=int((L_-24-L_*.13)/13.2);nx=int((W-1.2)/2.55)
    for b in range(nb):
        z=h-26.5-13.2*(b+1)+.8;l.box(-w*.96,w*.96,H,H+1.1,z-.3,z+12.6,(110,78,66));mx=5 if b>0 else 4;xn=nx if b<nb-1 else nx-2
        for i in range(xn):
            t=int(r.integers(2,mx+1));x=(i-(xn-1)/2)*2.55
            for k in range(t):
                cc=CT[int(r.integers(9))];l.box(x-1.22,x+1.22,H+1.15+k*2.62,H+1.15+k*2.62+2.59,z,z+12.2,cc,k==t-1 or i in(0,xn-1))
                if i in(0,xn-1): s=-1 if i==0 else 1;[l.box(min(x+s*1.22,x+s*1.25),max(x+s*1.22,x+s*1.25),H+1.3+k*2.62,H+3.6+k*2.62,z+q,z+q+.6,sh(cc,.86),False,'ew') for q in np.arange(.5,12,1.3)]
        [l.beam((s*w*.95,H+1.,z+12.65),(s*w*.95,H+9,z+12.65),.3,(214,110,50)) for s in(-1,1)]
    l.beam((0,H+1,-h+L_*.06),(0,H+9,-h+L_*.06),.3,WT);l.light(0,H+9.3,-h+L_*.06,10,(10,10,9))
    for s in(-1,1): l.box(s*w*.4-.6,s*w*.4+.6,H+1.2,H+2.2,-h+L_*.075,-h+L_*.09,(70,74,80),False)
def cruise(l,r,L_,W,c):
    H=7.6;h,w=hull(l,L_,W,H,(238,240,240),flat=True);fh=2.9;n=6
    l.box(-w*1.0,w*1.0,5.2,5.6,-h+L_*.2,h-L_*.1,(28,70,130),False,'ew')
    for k in range(n):
        z0=-h+L_*(.19+.022*k);z1=h-L_*(.05+.03*k);y=H+k*fh;a=w*.985 if k<5 else w*.8;l.box(-a+1.3,a-1.3,y,y+fh,z0,z1,WT)
        for s in(-1,1):   # 客室のベランダ
            l.box(min(s*(a-1.3),s*a),max(s*(a-1.3),s*a),y+fh-.15,y+fh,z0+2,z1,(232,234,234),True,'tbnsew');l.box(min(s*a,s*(a-.08)),max(s*a,s*(a-.08)),y,y+1.,z0+2,z1,(120,160,182),False,'new');l.pane('e' if s>0 else 'w',z0+2.4,z1-.6,y+.2,y+2.4,s*(a-1.27),(58,74,92))
            for z in np.arange(z0+2,z1,3.3): l.box(min(s*(a-1.3),s*a),max(s*(a-1.3),s*a),y,y+fh-.15,z-.05,z+.05,(226,228,228),False,'nse' if s>0 else 'nsw')
        m=int(2*(a-1.4)/2.2);[l.pane('s',-a+1.6+(2*a-3.2)*(i+.15)/m,-a+1.6+(2*a-3.2)*(i+.85)/m,y+.9,y+2.2,z0-.03,(50,62,78)) for i in range(m)]
    Y=H+n*fh;zb=-h+L_*.33;l.box(-w*1.04,w*1.04,Y-.1,Y+2.9,zb,zb+7,WT);l.pane('s',-w,w,Y+1.,Y+2.3,zb-.03,(40,50,62));l.box(-w*.74,w*.74,Y,Y+3,zb+9,h-L_*.24,WT);[l.pane('e' if s>0 else 'w',zb+10,h-L_*.25,Y+.8,Y+2.4,s*(w*.74+.03),(58,96,120)) for s in(-1,1)]
    zp=h-L_*.36;l.flat(-4,4,zp-9,zp+3,Y+3.04,(80,180,210));l.box(-4.4,4.4,Y+3,Y+3.2,zp-9.4,zp-9,WT,False);[l.box(q-.35,q+.35,Y+3.2,Y+3.5,z-.9,z+.9,[(240,220,120),(240,240,238)][int(z)%2],False) for q in(-7,-5.6,5.6,7) for z in np.arange(zp-8,zp+3,2.4)]
    funnel(l,h-L_*.2,Y,3.2,4.5,8.5,(28,70,130),(224,60,50));l.beam((0,Y+2.9,zb+4),(0,Y+11,zb+4),.4,WT);l.box(-2.2,2.2,Y+7,Y+7.25,zb+3.8,zb+4.2,WT,False);[l.cyl(q,zb+13,1.5,Y+3,Y+5.2,(236,238,238),10) for q in(-5,5)];l.light(0,Y+11.4,zb+4,18,(10,10,9))
    nl=int(L_*.42/9)
    for s in(-1,1):   # 救命艇
        for i in range(nl): z=-h+L_*.3+i*9.;x=s*(w+.7);loft(l,[(z,x,H-.2,.3,.3),(z+1.2,x,H-.2,1.0,.95),(z+5.8,x,H-.2,1.0,.95),(z+7,x,H-.2,.3,.3)],(236,120,44));l.box(x-1.05,x+1.05,H-.2,H-.0,z+.6,z+6.4,WT,False);[l.beam((s*w*.98,H+2.2,z+q),(x,H+.7,z+q),.14,WT) for q in(1.2,5.8)]
    for z in np.arange(-h+L_*.24,h-L_*.12,6.): [l.box(s*(w+.0)-.03,s*(w+.0)+.03,3.2,3.9,z,z+.8,(50,62,78),False,'ew') for s in(-1,1)]
    for z in np.arange(-h+L_*.35,h-L_*.2,18): l.light(0,Y+4,z,16,(9,8.4,6.6))
    l.text('あまのがわ',0,0,0,.01,WT) if 0 else None
def ferry(l,r,L_,W,c):
    H=8.6;h,w=hull(l,L_,W,H,c);l.box(-w*.97,w*.97,H,H+5.6,-h+L_*.2,h-L_*.04,WT);[l.pane('e' if s>0 else 'w',-h+L_*(.24+.045*i),-h+L_*(.24+.045*i)+1.8,H+2.8,H+4.2,s*(w*.97+.03),(50,62,78)) for i in range(15) for s in(-1,1)];[l.box(-w*.98,w*.98,H+.6+.5*k,H+.85+.5*k,-h+L_*.2-.02,h-L_*.04+.02,[c,(236,170,60)][k],False,'ew') for k in(0,1)];house(l,w*.86,-h+L_*.22,-h+L_*.36,H+5.6,1);l.box(-w*.7,w*.7,H+5.6,H+8.4,-h+L_*.38,h-L_*.2,WT);[l.pane('e' if s>0 else 'w',-h+L_*.39,h-L_*.21,H+6.6,H+7.8,s*(w*.7+.03),(58,96,120)) for s in(-1,1)];funnel(l,h-L_*.13,H+5.6,2.4,3.,7.,c,(240,240,238));l.box(-w*.7,w*.7,1.8,H-1,h-.1,h+.12,(170,174,178),False);[l.box(q-.2,q+.2,1.8,H-1,h+.12,h+.3,(140,144,148),False) for q in np.linspace(-w*.6,w*.6,5)]
    for i in range(4):
        for s in(-1,1): z=-h+L_*(.44+.08*i);x=s*w*.86;loft(l,[(z,x,H+7.,.3,.3),(z+1,x,H+7.,.9,.85),(z+4.6,x,H+7.,.9,.85),(z+5.6,x,H+7.,.3,.3)],(236,120,44))
def pcc(l,r,L_,W,c):
    H=7.;h,w=hull(l,L_,W,H,c);l.box(-w*.98,w*.98,H,H+13,-h+L_*.16,h-1.5,sh(c,1.06));[l.box(-w*.985,w*.985,H+a,H+a+.16,-h+L_*.16-.02,h-1.48,sh(c,.8),False,'nsew') for a in np.arange(1.3,13,2.3)];l.box(-w*.99,w*.99,H+4.,H+6.4,-h+L_*.16-.03,h-1.45,(240,240,238),False,'nsew');house(l,w*.9,-h+L_*.19,-h+L_*.29,H+13,1);funnel(l,h-L_*.12,H+13,2.2,2.6,5.,(240,240,238),c);[l.cyl(q*w*.6,z,.7,H+13,H+15,WT,8) for q in(-1,1) for z in np.arange(-h+L_*.36,h-L_*.2,11)]
    l.box(w*.98,w*1.06,1.6,9.6,h-L_*.22,h-L_*.14,(150,156,160),False)
K=[('24_6_yoko_0',0,container),('25_6_yoko_0',100,ferry),('25_6_yoko_0',148,cruise),('4_8_osaka_0',150,container),('4_8_osaka_0',-1,pcc),('4_8_kobe_0',0,container),('11_8_ngy_0',0,container),('11_8_ngy_1',0,ferry),('19_6_shmz_0',0,container)]
def lst():
    R=[]
    for s in ships.find():
        if s['W']<12 or s['mesh'].startswith('5_8'): continue
        k=tuple(map(int,s['mesh'].split('_')[:2]));o=center(*s['tile']);o2=center(*k);s['w']=[s['c'][0]-o[0]+o2[0],s['c'][1]-o[1]+o2[1]];w=s['col'];s['f']=container if s['mesh'] in('24_6_yoko_0','4_8_kobe_0','11_8_ngy_0','19_6_shmz_0') else ferry if s['L']<105 else cruise if 'yoko' in s['mesh'] else container if s['w'][1]<5700 else pcc;R.append(s)
    return R
if __name__=='__main__' and ARG[:1]!=['--cut']:
    V=L();r=np.random.default_rng(4);C={'cruise':0};R=lst()
    for i,s in enumerate(R):
        T=L();c={'cruise':(240,240,240),'ferry':[(30,80,150),(226,104,44)][i%2],'pcc':(40,110,120),'container':[(34,48,72),(120,40,40),(36,96,80),(40,70,130)][i%4]}[s['f'].__name__];s['f'](T,r,s['L'],s['W'],c);d=s['d'];put_(V,T,s['w'][0],0.,s['w'][1],math.atan2(d[0],-d[1]));print(s['f'].__name__,np.round(s['w']),round(s['L']),round(s['W']),len(T.V.P))
    # 宗谷のような展示船は置かない。発着場から離れた沖に、錨泊の貨物船を 2 隻
    from pt_emit import emit;emit(V,OD,'sw_ship','sxh','ship')
elif __name__=='__main__':   # python3 ship2.py --cut <out5>：箱の船を抜く
    import dem;O=ARG[1];R=lst();M={}
    for s in ships.find(): 
        if s['W']<12 and not s['mesh'].startswith('5_8'): continue
        M.setdefault(s['mesh'],[]).append(s)
    for m,ss in M.items():
        p=f'meshes/sw_port/arid_island_{m}.mesh';dem.M='/home/claude/mod/';t,co=dem.load(p);t=np.asarray(t,float);co=ships.col(co);o=center(*ss[0]['tile']);k=np.zeros(len(t),bool)
        for s in ss:
            c=np.array(s['c'])-o;d=np.array(s['d']);n=np.array([-d[1],d[0]]);q=t[:,:,[0,2]]-c;a=np.abs(q@d).max(1);b=(q@n);k|=(a<s['L']/2+14)&(np.abs(b).max(1)<s['W']/2+.6)&(t[:,:,1].max(1)<33)&(t[:,:,1].min(1)>-6)
        os.makedirs(O+'/meshes/sw_port',exist_ok=True);q=O+'/'+p
        if os.path.exists(q): os.remove(q)
        geo.write_mesh(t[~k],co[~k].astype(np.uint8),q);print(m,'抜いた',int(k.sum()),'/',len(t))
