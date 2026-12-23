# 一級河川を上流へ延ばす道すじ：実際の川の向きへ、谷を選んで進む
import sys;sys.path[:0]=['/home/claude/shin','/home/claude/yk','/home/claude/road']
import numpy as np,pickle
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from skimage.graph import MCP_Geometric
from pl import ll
from base import rails
H=np.load('/home/claude/fix/H.npy');NZ,NX=H.shape
r=np.load('/home/claude/shin/rivers.npz');A,W=r['A'],r['W']
S=rails('/home/claude/out4_r1/');mid=np.concatenate([S[:,0]*(1-u)+S[:,1]*u for u in np.linspace(0,1,7)]);KR=cKDTree(mid[:,[0,2]])
UP={}
def E(n,w,p,*T): UP[n]=(p,w,list(T))
E('多摩川',34,(22773,5000),(22420,5230),(21980,5560),(21700,5800));E('荒川',44,(23358,6000),(22900,6560),(22350,7250),(21900,7900));E('江戸川',32,(24500,5728),(24560,6300),(24620,6900));E('相模川',36,(21523,4000),(21500,4500),(21300,4900))
E('富士川',40,(17894,3945),(17800,4500),(17900,5100));E('安倍川',38,(16794,3974),(16900,4500));E('大井川',48,(15295,2982),(15200,3500));E('天竜川',50,(13688,2999),(13750,3600),(14050,4300));E('豊川',26,(12279,3999),(12650,4450),(12950,4900))
E('矢作川',34,(11952,5962),(12400,6200));E('庄内川',28,(10981,6725),(11500,6850),(11900,7100));E('木曽川',46,(10983,7645),(11500,7700),(12000,7560));E('長良川',36,(10965,8964),(11200,9500));E('揖斐川',38,(9702,8962),(9650,9500))
E('鈴鹿川',24,(8025,5475),(7700,5480));E('雲出川',26,(7030,4485),(6600,4450));E('櫛田川',24,(7028,3505),(6500,3450));E('宮川',30,(7037,2937),(6600,2700));E('桂川',26,(4455,7970),(4350,8450));E('大和川',30,(3994,5180),(4500,5150),(4900,5400),(5050,5900))
E('紀の川',38,(1998,3983),(2700,4060),(3500,4150),(4200,4000));E('加古川',34,(1295,7981),(1450,8500),(1500,9000));E('酒匂川',26,(20902,3992),(20800,4300))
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
pickle.dump(OUT,open('/home/claude/fix/route1.pkl','wb'))
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
f,a=plt.subplots(2,3,figsize=(30,18))
for ax,b in zip(a.flat,((6000,12600,2400,9800),(0,6500,3600,9200),(13000,18600,2000,5400),(20500,25000,3400,8000),(10000,14500,3500,8000))):
    ax.imshow(np.where(NA,np.nan,H),origin='lower',extent=(0,NX*10,0,NZ*10),vmin=-3,vmax=70,cmap='terrain');ax.plot(*A.T,'b,');ax.plot(mid[:,0],mid[:,2],'k,')
    for n,(P,w) in OUT.items(): ax.plot(*P.T,'r-');ax.text(*P[-1],n,clip_on=True,fontsize=9,fontname='Noto Sans CJK JP')
    ax.set_xlim(*b[:2]);ax.set_ylim(*b[2:]);ax.set_aspect('equal')
plt.savefig('/tmp/rr.png',dpi=48)
