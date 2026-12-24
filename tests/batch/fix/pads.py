# 敷地の造成：名所・新幹線車庫の広場・滑走路の下を平らに（out4_r1 を直接直す。元は /home/claude/pads_bak に取ってあり、何度でもやり直せる）
import sys,re,os,json,shutil,pickle;sys.path[:0]=['/home/claude/shin','/home/claude/yk','/home/claude/models']
import numpy as np,geo,shore,dem
from dem import center
OUT=os.environ.get('PO','/home/claude/out4_r1/');shore.OUT=OUT;BK=os.environ.get('PB','/home/claude/pads_bak')+'/';os.makedirs(BK,exist_ok=True)
for f in os.listdir(BK):
    if f.endswith('.xml'): shutil.copy(BK+f,OUT+'data/tiles/'+f)
for f in(json.load(open(BK+'none.json')) if os.path.exists(BK+'none.json') else []):   # もともと無かった XML
    p=OUT+'data/tiles/'+f
    if os.path.exists(p): os.remove(p)
NONE=set(json.load(open(BK+'none.json'))) if os.path.exists(BK+'none.json') else set()
# (cx,cz, 半幅x, 半幅z, 角度, 高さ, なじませる幅, 'flat'|'cut')
PD=[]
for s in json.load(open('/home/claude/land2/site.json')):
    lo,hi=s['rng'];fl={'塔ノ岳':156.6,'富士山頂':370.2,'筑波山':80.5}.get(s['name'],round(s['h'],2));s['fl']=fl;r=s['rad'];PD.append((*s['p'],r,r,0.,fl-.3,max(10.,(hi-lo)*1.6),'round'))
json.dump({s['name']:s['fl'] for s in json.load(open('/home/claude/land2/site.json')) if 0} or {},open('/tmp/x','w'))
import shin_yard_geom as YG
PD.append(YG.pad);PD.append((2105.,4918.,215.,88.,0.,-7.,14.,'cut'))   # 関空の対岸：出っぱりを水路に（連絡橋の下を船が通れる）
if os.environ.get('PFR'):   # 貨物ターミナルだけ（fix/frgeo.py）
    sys.path.insert(0,'/home/claude/fix');import frgeo;PD=[]
    if os.environ['PFR']=='2': import fpgeo as frgeo
    for s in json.load(open('/home/claude/land2/site.json')) if os.environ['PFR']=='2' else []:
        if '救命' in s['name']: lo,hi=s['rng'];PD.append((*s['p'],s['rad'],s['rad'],0.,round(s['h'],2)-.3,max(10.,(hi-lo)*1.6),'round'))
    for o in frgeo.S:
        an=float(np.arctan2(o.u[1],o.u[0]));R=lambda a0,a1,b0,b1,m:PD.append((*o.w((a0+a1)/2,(b0+b1)/2),(a1-a0)/2,(b1-b0)/2,an,o.Y-.6,m,'flat'))
        q=np.array(o.lead)[:,[0,2]];n=len(q)
        for i in range(5,n-1): c_=(q[i]+q[i+1])/2;d_=q[i+1]-q[i];PD.append((*c_,3.5,3.4,float(np.arctan2(d_[1],d_[0])),(o.lead[i][1]+o.lead[i+1][1])/2-.6,7.,'flat'))
        if os.environ['PFR']=='2': R(-6,o.L+18,-30,19,9.);continue
        R(-6,190,-5,19,8.);R(o.gs,708,-52,20,15.)
if os.environ.get('PFR')=='2': PD.append((22819.,2684.,24.,35.,0.,3.0,10.,'cut'))
CARVE=[(20,7),(4,7),(3,7),(4,8),(3,8)]
def dist(p,q):
    d=p-np.array(q[:2])
    if q[7]=='round': return np.hypot(*d.T)-q[2]
    c,s=np.cos(q[4]),np.sin(q[4]);u=np.abs(d[:,0]*c+d[:,1]*s)-q[2];v=np.abs(-d[:,0]*s+d[:,1]*c)-q[3];return np.hypot(np.maximum(u,0),np.maximum(v,0))+np.minimum(np.maximum(u,v),0)
def raise_(p,y,Q):
    for q in Q:
        d=dist(p,q);t=np.clip(d/q[6],0,1);t=t*t*(3-2*t);z=q[5]+(y-q[5])*t;y=np.minimum(y,z) if q[7]=='cut' else z
    return y
from terrc import terr
TO=[]
for X,Y in shore.tiles:
    c=np.array([(X-2)*1000+500.,(Y-3)*1000+500.]);Q=[q for q in PD if (np.abs(np.array(q[:2])-c)<500+max(q[2],q[3])*1.42+q[6]+24).all()];RW=None if os.environ.get('PFR') else YG.runway(X,Y)
    if not Q and RW is None: continue
    refs=shore.ref(X,Y)
    if not refs: continue
    L_=[shore.load(q) for q in refs];T=np.concatenate([t for t,_ in L_]).astype(float);C=np.concatenate([k[:,0] if k.ndim==3 else k for _,k in L_])[:,:3].astype(int);g=terr(C)|((X,Y) in CARVE);n0=len(T)
    w=lambda t:t.reshape(-1,3)[:,[0,2]]+c
    if Q:
        near=lambda t:np.min([dist(w(t),q)-q[6]-22 for q in Q],0).reshape(-1,3).min(1)<0
        m=g&near(T);keep,kc=T[~m],C[~m];wk,wc=T[m],C[m];D=[];DC=[]
        for it in range(9):
            if not len(wk): break
            p,q=wk,wk[:,[1,2,0]];Ln=np.hypot(p[:,:,0]-q[:,:,0],p[:,:,2]-q[:,:,2]);M=(p+q)/2;dd=np.min([dist((M[:,:,[0,2]]+c).round(2).reshape(-1,2),q_)-q_[6] for q_ in Q],0).reshape(-1,3);sp=(Ln>5.2)&(dd<Ln/2+1);n=sp.any(1);D.append(wk[~n]);DC.append(wc[~n])
            if not n.any(): wk=wk[:0];wc=wc[:0];break
            wk,wc,sp,M,Ln=wk[n],wc[n],sp[n],M[n],Ln[n];kk=np.where(sp,Ln.round(3),-1).argmax(1);i=np.arange(len(wk));p0,p1,p2,q=wk[i,kk],wk[i,(kk+1)%3],wk[i,(kk+2)%3],M[i,kk];wk=np.concatenate([np.stack([p0,q,p2],1),np.stack([q,p1,p2],1)]);wc=np.concatenate([wc,wc])
        D.append(wk);DC.append(wc);D=np.concatenate(D);DC=np.concatenate(DC);D[:,:,1]=raise_(w(D),D[:,:,1].reshape(-1),Q).reshape(-1,3);T=np.concatenate([keep,D]);C=np.concatenate([kc,DC])
    if RW is not None:
        g=terr(C);v=T[g].reshape(-1,3);f=RW(v);v[:,1]=np.minimum(v[:,1],f);T[g]=v.reshape(-1,3,3)
    t=f'arid_island_{X}_{Y}';xf=OUT+f'data/tiles/{t}.xml'
    if os.path.exists(xf):
        if not os.path.exists(BK+t+'.xml') and t+'.xml' not in NONE: shutil.copy(xf,BK+t+'.xml')
    else: NONE.add(t+'.xml')
    xf=next(q for q in(f'{b0}data/tiles/{t}.xml' for b0 in(OUT,'/home/claude/mod/','/home/claude/rom/')) if os.path.exists(q));s=open(xf).read()
    base=f'meshes/sw_roads/{t}'+os.environ.get('PS','_rv4');fs=[]
    for k,s0 in enumerate(range(0,len(T),21840)): p=base+(f'_{k}' if k else '')+'.mesh';geo.write_mesh(T[s0:s0+21840],np.clip(C[s0:s0+21840],0,255).astype(np.uint8),OUT+p);fs.append(p)
    SS=geo.Soup();SS.P=list(T);SS.C=[(0,0,0)]*len(T);geo.write_phys(SS,OUT+base+'.phys')
    s=re.sub(r'[\t ]*<mesh id="mesh0_\d+"[^>]*>[\s\S]*?</mesh>[\t ]*\r?\n?','',s).replace(refs[0],fs[0])
    if len(fs)>1: s=re.sub(r'(<mesh id="mesh0"[^>]*>[\s\S]*?</mesh>)',lambda m_:m_[1]+''.join(f'\n\t\t<mesh id="mesh0_{k}" file_name="{p}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,p in enumerate(fs[1:],1)),s,count=1)
    s,k=re.subn(r'file_name="meshes/sw_(?:roads|real)/[^"]*\.phys"',f'file_name="{base}.phys"',s);assert k==1,(X,Y,k);open(f'{OUT}data/tiles/{t}.xml','w').write(s)
    sh=next((b+refs[0][:-5]+'_shadow.mesh' for b in(OUT,'/home/claude/mod/') if os.path.exists(b+refs[0][:-5]+'_shadow.mesh')),None)
    if sh: shutil.copy(sh,OUT+base+'_shadow.mesh')
    TO.append([X,Y]);print(X,Y,n0,'→',len(T),len(fs))
json.dump(sorted(NONE),open(BK+'none.json','w'));json.dump(TO,open('/home/claude/fix/touch_pad.json','w'));print('造成',len(PD),'タイル',len(TO))
