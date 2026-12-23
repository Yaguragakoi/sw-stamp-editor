# 森：山すそ・尾根の針葉樹林、平野の雑木林、川べりの桜。当たり判定なし。1 タイルに 1 メッシュ
import sys,os
sys.path[:0]=['/home/claude/yk','/home/claude/models','/home/claude/shin']
import numpy as np
OUTD,BASE=sys.argv[1],sys.argv[2].rstrip('/')
src=open('/home/claude/coast2/dress.py').read();sys.argv=['x',OUTD]
exec(src[:src.index('# ---- 灯台 ----')].replace('/home/claude/out2',BASE))
exec(src[src.index('def raster('):src.index('HM={}')])
import shore,base as shb;shore.OUT=BASE+'/'
rng=np.random.default_rng(77);r=np.load('/home/claude/shin/rivers.npz');KA=cKDTree(r['A']);RW=r['W']
SR=shb.rails(BASE+'/');RP=np.concatenate([S_[0]+(S_[1]-S_[0])*u for S_ in [(SR[:,0],SR[:,1])] for u in(0,.25,.5,.75,1)])[:,[0,2]];import sgen as _g;_dq=[_g.at(q,o)[:2] for q in np.arange(560,830,5) for o in range(-76,-28,7)]+_g.stpts();KR=cKDTree(np.concatenate([RP,np.array(_dq)]))
G=rng.random((300,300))
def noise(p,s):
    q=p/s;i=np.floor(q).astype(int);f=q-i;f=f*f*(3-2*f);g=lambda a,b:G[(i[:,0]+a)%300,(i[:,1]+b)%300]
    return (g(0,0)*(1-f[:,0])+g(1,0)*f[:,0])*(1-f[:,1])+(g(0,1)*(1-f[:,0])+g(1,1)*f[:,0])*f[:,1]
def orient(t,cen):
    n=np.cross(t[:,2]-t[:,0],t[:,1]-t[:,0]);f=(n*(t.mean(1)-cen)).sum(1)<0;t[f]=t[f][:,[0,2,1]];return t
def trunk(h,w):
    a=[(math.cos(k*2.094),math.sin(k*2.094)) for k in range(3)];T=[]
    for k in range(3): p,q=a[k],a[(k+1)%3];A,B,C,D=(p[0]*w,-1.6,p[1]*w),(q[0]*w,-1.6,q[1]*w),(q[0]*w*.7,h,q[1]*w*.7),(p[0]*w*.7,h,p[1]*w*.7);T+=[(A,B,C),(A,C,D)]
    T=np.array(T,float);n=np.cross(T[:,2]-T[:,0],T[:,1]-T[:,0]);m=T.mean(1);f=(n[:,[0,2]]*m[:,[0,2]]).sum(1)<0;T[f]=T[f][:,[0,2,1]];return T
def conifer():
    T=[trunk(.25,.028)];C=[np.tile((92,74,56),(6,1))];a0=rng.uniform(0,6)
    for lo,hi,R_,s in((.13,.7,.23,.9),(.45,1.,.165,1.06)):
        n=6;P=[np.array([math.cos(a0+k*2*math.pi/n)*R_*rng.uniform(.88,1.1),lo,math.sin(a0+k*2*math.pi/n)*R_*rng.uniform(.88,1.1)]) for k in range(n)];ap=np.array([0,hi,0])
        T.append(orient(np.array([(P[k],P[(k+1)%n],ap) for k in range(n)]),np.array([0,lo,0])));C.append(np.array([(62*s*q,94*s*q,58*s*q) for q in rng.uniform(.93,1.07,n)]))
    return np.concatenate(T),np.concatenate(C)
def leafy(c0):
    T=[trunk(.38,.035)];C=[np.tile((104,84,62),(6,1))];v=IV*rng.uniform(.82,1.14,(12,1))*[.42,.36,.42]+[0,.62,0];t=orient(np.array([v[list(f)] for f in IF]),np.array([0,.62,0]));t=t[t.mean(1)[:,1]>.36];m=t.mean(1)[:,1];k=np.clip(.72+.5*(m-.35)/.62,.7,1.12)
    T.append(t);C.append(np.array(c0)[None]*k[:,None]*rng.uniform(.96,1.04,(len(t),1)));return np.concatenate(T),np.concatenate(C)
CF=[conifer() for _ in range(8)];LF=[leafy(c) for c in((96,130,66),(84,120,62),(108,136,70),(92,122,58),(120,138,66),(80,112,64))];SK=[leafy(c) for c in((236,186,200),(242,204,214),(230,176,194))]
PADW=np.load('/home/claude/yk/padw.npy')
def frees(p,a,b,c):
    i=np.clip(((p+1000)/5).astype(int),0,None);return ~PADW[np.minimum(i[:,1],PADW.shape[0]-1),np.minimum(i[:,0],PADW.shape[1]-1)]& (KR.query(p)[0]>a)&(KP.query(p)[0]>b)&(KO.query(p)[0]>c)
INS={};tot=0;nt=0;os.makedirs(OUTD+'/meshes/sw_forest',exist_ok=True);CAP=330;ICAP=900;TI={};ni=0
for X,Y in shore.tiles:
    if (X,Y)==(28,7): continue   # 滑走路（元からある）
    R_=shore.ref(X,Y)
    if not R_: continue
    T=[];C=[]
    for q in R_: t,c=shore.load(q);T.append(t);C.append(c)
    H,K=raster(np.concatenate(T).astype(float),np.concatenate(C)[:,0]);n=400;gy,gx=np.gradient(H,2.5);SL=np.hypot(gx,gy);o=np.array(center(X,Y))
    s=8.6;g=np.arange(-497,497,s);p=np.stack(np.meshgrid(g,g),-1).reshape(-1,2)+rng.uniform(0,s*.95,(len(g)**2,2));p=p[(np.abs(p)<496).all(1)]
    i=((p[:,0]+500)/2.5).astype(int);j=((p[:,1]+500)/2.5).astype(int);h=H[j,i];sl=SL[j,i];k=K[j,i].astype(int);w=p+o
    ok=~np.isnan(h)&(h>1.6)&~np.isnan(sl)&(sl<.85)&(k[:,1]>=k[:,0]-4)&(k[:,1]>k[:,2]+8)
    p,h,sl,k,w=p[ok],h[ok],sl[ok],k[ok],w[ok]
    if not len(p): continue
    dv,iv=KA.query(w);riv=dv-RW[iv]
    ok=frees(w,11,30,16)&(riv>7);p,h,sl,k,w,riv=[a[ok] for a in(p,h,sl,k,w,riv)]
    if not len(p): continue
    p0,h0,sl0,w0=p,h,sl,w
    N1=.65*noise(w,170.)+.35*noise(w+5000,55.);hill=np.clip((h-14)/30,0,1)*.6+np.clip((sl-.12)/.3,0,1)*.4
    pr=np.where(N1>.735-.15*hill,.62+.2*hill,.012);sak=(riv<17)&(noise(w+9000,90.)>.62);pr=np.where(sak,.55,pr)
    u=rng.random(len(p))<pr;p,h,sl,k,w,sak,hill=[a[u] for a in(p,h,sl,k,w,sak,hill)]
    # 針葉樹：ゲーム標準のもみの木（タイルの _instances.xml に置く。メッシュの容量がいらない）
    hl=np.clip((h0-14)/30,0,1)*.6+np.clip((sl0-.12)/.3,0,1)*.4;nz=.6*noise(w0+7000,140.)+.4*noise(w0+1500,48.);far=frees(w0,15,34,20)&(KR.query(w0)[0]<900)
    pi=np.where(nz+hl*.42>.78,.5+.3*hl,.015*hl);ui=far&(rng.random(len(p0))<pi);ix=np.where(ui)[0]
    if len(ix)>ICAP: ix=rng.choice(ix,ICAP,replace=False)
    TI[f'arid_island_{X}_{Y}']=[(p0[i][0],h0[i]-.12,p0[i][1],rng.uniform(.72,1.28)) for i in ix];ni+=len(ix)
    if len(p)>CAP:
        # 多すぎるときは、まとまりを残して間引く
        q=noise(w+3000,120.)+rng.random(len(p))*.35;u=np.argsort(-q)[:CAP];p,h,sl,k,w,sak,hill=[a[u] for a in(p,h,sl,k,w,sak,hill)]
    if not len(p): continue
    V=[];VC=[]
    con=noise(w+7000,140.)+hill*.5+rng.random(len(p))*.25>.78
    for q,y,s_,kk,c_ in zip(p,h,sak,k,con):
        A,B_=(SK[rng.integers(3)] if s_ else CF[rng.integers(8)] if c_ and rng.random()<.4 else LF[rng.integers(6)]);z=rng.uniform(4.2,5.6) if s_ else rng.uniform(7,12) if c_ else rng.uniform(5.2,8.6);a=rng.uniform(0,6.28);c,s2=math.cos(a),math.sin(a);t=A*z
        V.append(np.stack([t[...,0]*c-t[...,2]*s2+q[0],np.where(A[...,1]<0,-1.6,t[...,1])+y-.15,t[...,0]*s2+t[...,2]*c+q[1]],-1));VC.append(B_*rng.uniform(.9,1.08))
    P=np.concatenate(V);C=np.clip(np.concatenate(VC),0,255).astype(np.uint8);t=f'arid_island_{X}_{Y}';L=[]
    for q,t0 in enumerate(range(0,len(P),21840)): f=f'meshes/sw_forest/{t}_w1_{q}.mesh';geo.write_mesh(P[t0:t0+21840],C[t0:t0+21840],OUTD+'/'+f);L.append(f'\t\t<mesh id="sww_w1_{q}" file_name="{f}">\n\t\t\t<transform/>\n\t\t</mesh>')
    INS[t]=dict(meshes=L);tot+=len(P);nt+=len(p)
json.dump(INS,open(OUTD+'/insert_forest.json','w'));os.makedirs(OUTD+'/inst',exist_ok=True)
for t,L_ in TI.items():
    if L_: open(f'{OUTD}/inst/{t}_instances.xml','w').write('<?xml version="1.0" encoding="UTF-8"?>\n<Trees>\n'+''.join(f'\t<T>\n\t\t<p x="{a:.2f}" y="{b:.2f}" z="{c:.2f}" w="{d:.4f}"/>\n\t</T>\n' for a,b,c,d in L_)+'</Trees>\n')
print('標準のもみの木',ni,'タイル',sum(bool(v) for v in TI.values()));print('タイル',len(INS),'木',nt,'三角形',tot)
