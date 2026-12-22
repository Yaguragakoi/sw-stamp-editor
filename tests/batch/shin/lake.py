# 浜名湖：out4 の地形を掘り下げて水面を出す。新幹線の橋脚は湖底まで延ばす
from shape import *
import sys;sys.path[:0]=['/home/claude/models']
import re,os,json,math,collections,geo,shore,sgen as SG
from shapely.geometry import Polygon,LineString,Point,box as bx
from shapely.ops import unary_union
import shapely
from scipy.spatial import cKDTree,ConvexHull
OUT='/home/claude/out4/';shore.OUT=OUT
a,b=sm(__import__("shape").OUT),sm(INO,60)
main=Polygon(a).intersection(bx(12000,2700,12948,4000));mouth=LineString([ll(137.600,34.700),ll(137.600,34.692),ll(137.602,34.664)]).buffer(24);se=LineString([(12640,3445),(12652,3475),(12655,3520)]).buffer(9)
LK=unary_union([main,mouth,se,Polygon(b)]).buffer(6).buffer(-6);LK=max(LK.geoms,key=lambda g:g.area) if LK.geom_type!='Polygon' else LK
isl=Point(ll(137.600,34.7035)).buffer(26,quad_segs=8)   # 弁天島
LK=LK.difference(isl);shapely.prepare(LK);BD=LK.boundary;shapely.prepare(BD)
def field(p):
    P=shapely.points(p);d=shapely.distance(BD,P);ins=shapely.contains(LK,P);e=np.where(ins,-d,d);return np.where(e>0,-2.7+e/1.7,-2.7-np.minimum(3.,-e/22)),e
def terr(C): return ((C[:,1]>C[:,0]+5)&(C[:,1]>C[:,2]+8))|((C[:,0]>C[:,2]+20))|(np.abs(C-[104,102,98]).max(1)<=2)
if __name__=='__main__':
    print('湖の面積',round(LK.area),'範囲',np.round(LK.bounds));KS=cKDTree(SG.l);LP=[]
    for X in(13,14,15):
        for Y in(5,6):
            if (X,Y) not in shore.tiles: continue
            ox,oz=(X-2)*1000+500.,(Y-3)*1000+500.;c=np.array([ox,oz]);refs=shore.ref(X,Y);L_=[shore.load(q) for q in refs];T=np.concatenate([t for t,_ in L_]).astype(float);C=np.concatenate([k[:,0] if k.ndim==3 else k for _,k in L_])[:,:3].astype(int);w=lambda v:v.reshape(-1,3)[:,[0,2]]+c
            g=terr(C);m=T.mean(1)[:,[0,2]]+c;r=np.linalg.norm(T-T.mean(1,keepdims=True),axis=2).max(1);f,e=field(m);bed=np.abs(C-[104,102,98]).max(1)<=2;g&=~(bed&(KS.query(m)[0]<13));near=g&(e<r+30)
            if not near.any(): continue
            keep,kc=T[~near],C[~near];wk,wc=T[near],C[near];done=[];dc=[]
            for it in range(10):
                p,q=wk,wk[:,[1,2,0]];Ln=np.hypot(p[:,:,0]-q[:,:,0],p[:,:,2]-q[:,:,2]);M=(p+q)/2;dd=np.abs(field((M[:,:,[0,2]]+c).round(2).reshape(-1,2))[1]).reshape(-1,3);sp=((Ln>8)&(dd-Ln/2<16))|(Ln>60);n=sp.any(1);done.append(wk[~n]);dc.append(wc[~n])
                if not n.any(): break
                wk,wc,sp,M,Ln=wk[n],wc[n],sp[n],M[n],Ln[n];k=np.where(sp,Ln.round(3),-1).argmax(1);i=np.arange(len(wk));p0,p1,p2,q=wk[i,k],wk[i,(k+1)%3],wk[i,(k+2)%3],M[i,k];wk=np.concatenate([np.stack([p0,q,p2],1),np.stack([q,p1,p2],1)]);wc=np.concatenate([wc,wc])
            else: done.append(wk);dc.append(wc)
            D,DC=np.concatenate(done),np.concatenate(dc);f=field(w(D))[0].reshape(-1,3);y=D[:,:,1].copy();D[:,:,1]=np.minimum(y,f);ch=(y-D[:,:,1]).max(1)>.05;cy=D[:,:,1].mean(1);col=DC.copy();G=np.random.default_rng(X*100+Y).uniform(.95,1.05,len(D))[:,None]
            for k,v in ((ch&(cy<.2),(112,120,104)),(ch&(cy>=.2)&(cy<1.5),(178,166,126)),(ch&(cy>=1.5),(112,134,78))): col[k]=np.clip(np.array(v)*G[k],0,255)
            T2,C2=np.concatenate([keep,D]),np.concatenate([kc,col]);base=f'meshes/sw_roads/arid_island_{X}_{Y}_rlake';fs=[]
            for k,s0 in enumerate(range(0,len(T2),21840)): p=base+(f'_{k}' if k else '')+'.mesh';geo.write_mesh(T2[s0:s0+21840],C2[s0:s0+21840].astype(np.uint8),OUT+p);fs.append(p)
            SS=geo.Soup();SS.P=list(T2);SS.C=[(0,0,0)]*len(T2);geo.write_phys(SS,OUT+base+'.phys')
            xf=next(q for q in(f'{b0}data/tiles/arid_island_{X}_{Y}.xml' for b0 in(OUT,'/home/claude/mod/','/home/claude/rom/')) if os.path.exists(q));s=open(xf).read();s=re.sub(r'[\t ]*<mesh id="mesh0_\d+"[^>]*>[\s\S]*?</mesh>[\t ]*\r?\n?','',s).replace(refs[0],fs[0])
            if len(fs)>1: s=re.sub(r'(<mesh id="mesh0"[^>]*>[\s\S]*?</mesh>)',lambda m_:m_[1]+''.join(f'\n\t\t<mesh id="mesh0_{k}" file_name="{p}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,p in enumerate(fs[1:],1)),s,count=1)
            s,k=re.subn(r'file_name="meshes/sw_(?:roads|real)/[^"]*\.phys"',f'file_name="{base}.phys"',s);assert k==1;open(f'{OUT}data/tiles/arid_island_{X}_{Y}.xml','w').write(s);print(X,Y,'三角形',len(T),'→',len(T2),'変えた',int(ch.sum()))
    # 橋を架ける区域の印（bridge.py が読む）
    x0,z0,x1,z1=LK.bounds;gx,gz=np.meshgrid(np.arange(x0,x1,8),np.arange(z0,z1,8));P=np.c_[gx.ravel(),gz.ravel()];np.save('pts.npy',P[shapely.contains(LK,shapely.points(P))])
    # 新幹線の橋脚を湖底まで
    from ray import meshes
    V=geo.Soup();n=0
    for Y in(5,6):
        s=open(f'/home/claude/out4_b/data/tiles/arid_island_14_{Y}.xml').read();o=np.array([12500.,0,(Y-3)*1000+500.])
        for p,t,c_ in meshes('/home/claude/out4_b',s,'sw_roads'):
            t=np.asarray(t,float);cc=np.asarray(c_);cc=(cc[:,0] if cc.ndim==3 else cc)[:,:3].astype(int);nn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);v=np.abs(nn[:,1])/(np.linalg.norm(nn,axis=1)+1e-9);k=(v<.05)&(np.ptp(t[:,:,1],1)>2.2)&(np.abs(cc[:,0]-cc[:,2])<16)&(np.hypot(np.ptp(t[:,:,0],1),np.ptp(t[:,:,2],1))<4.5);W=t[k]+o
            if not k.any(): continue
            m=W.mean(1)[:,[0,2]];ok=(field(m)[1]<9)&(KS.query(m)[0]<8);W=W[ok];m=m[ok];left=np.ones(len(W),bool)
            while left.any():
                i=np.where(left)[0][0];g=left&(np.hypot(*(m-m[i]).T)<2.6);left&=~g;Q=W[g].reshape(-1,3)[:,[0,2]].round(3);Q=np.unique(Q,axis=0)
                if len(Q)<3: continue
                h=Q[ConvexHull(Q).vertices];low=float(W[g][:,:,1].min());col=tuple(int(x) for x in np.median(cc[k][ok][g],axis=0));geo.prism(V,[tuple(q) for q in h],-7.5,low+.6,col,top=False);n+=1
    np.save('pier_n.npy',n)
    # 弁天島の鳥居（湖の中）と小舟
    tx,tz=ll(137.5965,34.7075);R=(196,62,44)
    for s in(-3.6,3.6): geo.cyl(V,tx+s,tz,.42,-7,8.6,R,10,r1=.36);geo.box(V,tx+s-.7,tx+s+.7,-7,.5,tz-.7,tz+.7,(150,148,142))
    geo.box(V,tx-5.6,tx+5.6,8.5,9.2,tz-.5,tz+.5,R);geo.box(V,tx-6.1,tx+6.1,9.2,9.65,tz-.65,tz+.65,(52,52,56));geo.box(V,tx-4.4,tx+4.4,6.5,7.05,tz-.28,tz+.28,R);geo.box(V,tx-.35,tx+.35,7.05,8.5,tz-.2,tz+.2,R)
    od='/home/claude/out_lake';os.system('rm -rf '+od);os.makedirs(od+'/meshes/sw_shin');INS={};S={}
    for t,c in zip(V.P,V.C): k=(2+int(t[:,0].mean()//1000),3+int(t[:,2].mean()//1000));q=S.setdefault(k,geo.Soup());q.P.append(t-[(k[0]-2)*1000+500.,0,(k[1]-3)*1000+500.]);q.C.append(c)
    for (X,Y),q in S.items():
        t=f'arid_island_{X}_{Y}';fs=geo.write_meshes(q,f'{od}/meshes/sw_shin/{t}_l1');geo.write_phys(q,f'{od}/meshes/sw_shin/{t}_l1.phys');INS[t]=dict(meshes=[f'\t\t<mesh id="swl_l1_{k}" file_name="meshes/sw_shin/{os.path.basename(f)}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,f in enumerate(fs)],physics_meshes=[f'\t\t<physics_mesh id="swl_l1_ph" file_name="meshes/sw_shin/{t}_l1.phys">\n\t\t\t<transform/>\n\t\t</physics_mesh>'])
    json.dump(INS,open(od+'/insert_lake.json','w'));print('延ばした橋脚',n,'タイル',list(S))
