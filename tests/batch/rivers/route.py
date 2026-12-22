# 一級河川を上流へ延ばす道すじ：実際の川の向きへ、谷を選んで進む
import sys;sys.path[:0]=['/home/claude/shin','/home/claude/yk','/home/claude/road']
import numpy as np,pickle
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from skimage.graph import MCP_Geometric
from pl import ll
from base import rails
H=np.load('/home/claude/road/H_lake.npy');NZ,NX=H.shape
r=np.load('/home/claude/shin/rivers.npz');A,W=r['A'],r['W']
S=rails('/home/claude/out4/');mid=np.concatenate([S[:,0]*(1-u)+S[:,1]*u for u in np.linspace(0,1,7)]);KR=cKDTree(mid[:,[0,2]])
UP={'安倍川':((16511,3569),38,[(16790,3970)]),'大井川':((15374,2891),48,[(15290,2985)]),'菊川':((14892,2526),22,[(15080,2700)]),'矢作川':((11433,5374),34,[(11950,5960)]),'庄内川':((10965,6699),28,[(10985,6720)]),
'木曽川':((10965,7573),46,[(10985,7640)]),'長良川':((10181,8066),36,[(10500,8300),(10960,8960)]),'揖斐川':((9590,8322),38,[(9700,8960)]),'鈴鹿川':((8251,5452),24,[(8020,5470)]),'雲出川':((7571,4269),26,[(7400,4480),(7020,4480)]),
'櫛田川':((7707,3630),24,[(7020,3500)]),'宮川':((8125,3122),30,[(7600,3010),(7030,2930)]),'桂川':((4930,7209),26,[(4450,7970)]),'宇治川':((5259,6573),28,[(5900,6830)]),'加古川':((1159,7524),34,[(1290,7980)]),
'野洲川':(tuple(ll(135.985,35.135)),24,[tuple(ll(136.06,35.05)),tuple(ll(136.22,34.95))]),'愛知川':(tuple(ll(136.11,35.235)),24,[tuple(ll(136.20,35.15)),tuple(ll(136.33,35.07))]),'酒匂川':(tuple(ll(139.182,35.256)),26,[tuple(ll(139.14,35.33))])}
h=np.where(np.isnan(H),0,H);gs=nd.gaussian_filter(h,1.2);NA=np.isnan(H);E=nd.distance_transform_edt(~NA)*10
zz,xx=np.mgrid[0:NZ,0:NX];C=np.c_[xx.ravel()*10+5.,zz.ravel()*10+5.];d,i=KR.query(C,distance_upper_bound=60);d=np.minimum(d,60).reshape(NZ,NX);ry=np.r_[mid[:,1],0][np.minimum(i,len(mid))].reshape(NZ,NX);surf=(ry>h-7)&(d<60)
EL=cKDTree(A)
OUT={}
for n,(p,w,T) in UP.items():
    c=1+np.clip(gs-3,0,400)/7;c=np.where(surf&(d<34),c+14,c);c=np.where(surf&(d<20),c+60,c);deep=(d<34)&(ry<=h-7)&(ry>h-32);c=np.where(deep,c+10,c);c=np.where(NA|(E<8),-1,np.where(E<w/2+14,c+4,c))
    P=[];cur=(int(p[1]//10),int(p[0]//10))
    for t in T:
        q=t;j,k=int(q[1]//10),int(q[0]//10)
        if not(0<=j<NZ and 0<=k<NX) or c[j,k]<0:
            # 範囲外：地図の中で一番近い所
            ok=np.argwhere(c>0);e=ok[np.hypot(ok[:,0]-j,ok[:,1]-k).argmin()];
            if np.hypot(e[0]-j,e[1]-k)>120: print(n,t,'遠い',np.hypot(e[0]-j,e[1]-k));continue
            j,k=e
        if c[cur]<0: c[cur]=1
        m=MCP_Geometric(c);m.find_costs([cur],[(j,k)]);q=m.traceback((j,k));P+=q if not P else q[1:];cur=(j,k)
    if not P: continue
    P=np.array([(k*10+5.,j*10+5.) for j,k in P]);H_=np.array([gs[int(z//10),int(x//10)] for x,z in P]);print(n,'延長',len(P)*11,'高さ',H_[::max(1,len(P)//14)].round().tolist());OUT[n]=(P,w)
pickle.dump(OUT,open('route0.pkl','wb'))
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
f,a=plt.subplots(2,3,figsize=(30,18))
for ax,b in zip(a.flat,((7000,12500,2600,9200),(4000,9000,5800,8800),(14000,18600,2200,4200),(500,4000,6500,9500),(20000,22500,3200,4400))):
    ax.imshow(np.where(NA,np.nan,H),origin='lower',extent=(0,NX*10,0,NZ*10),vmin=-3,vmax=70,cmap='terrain');ax.plot(*A.T,'b,');ax.plot(mid[:,0],mid[:,2],'k,')
    for n,(P,w) in OUT.items(): ax.plot(*P.T,'r-');ax.text(*P[-1],n,clip_on=True,fontsize=9,fontname='Noto Sans CJK JP')
    ax.set_xlim(*b[:2]);ax.set_ylim(*b[2:]);ax.set_aspect('equal')
plt.savefig('/tmp/rr.png',dpi=48)
