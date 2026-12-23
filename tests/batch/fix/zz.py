import sys,os,json;os.environ['OUT4']='/home/claude/out4_r1/';sys.path[:0]=['/home/claude/road','/home/claude/yk','/home/claude/shin'];os.chdir('/home/claude/road');sys.argv=['x']
from fin import *
import solve as SV
TC=json.load(open(os.environ["TJ"] if "TJ" in os.environ else "/home/claude/fix/touch.json"))+([] if "TJ" in os.environ else [[25,8],[26,8]])
Z0={}
for k in TC:
    f=f'/home/claude/road/z/{k[0]}_{k[1]}.npy';f0=f'/tmp/z_bak/{k[0]}_{k[1]}.npy';Z0[tuple(k)]=np.load(f0) if os.path.exists(f0) else None
    if os.path.exists(f): os.remove(f)
    SV._R.pop(tuple(k),None);SV.tileZ(tuple(k))
print('作り直した',len(TC))
H=np.load('H_lake.npy');np.save('/tmp/H_lake_old.npy',H)
for k in TC:
    z=SV.tileZ(tuple(k));j,i=(k[1]-3)*100,(k[0]-2)*100;b=z[2::5,2::5];s=H[j:j+100,i:i+100]
    if s.shape==(100,100): H[j:j+100,i:i+100]=np.where(b>-90,b,s)
np.save('H_lake.npy',H)
E,IC,RO,RM,LO,AK=pickle.load(open('/home/claude/road/net.pkl','rb'));R=[]
for p in [E]+RO+RM+[LO]:
    q=np.arange(0,p.L,4.);P=p.at(q);g=SV.G(P);h=p.h(q);tun=np.zeros(len(q),bool)
    for a,b,_ in p.tun: tun|=(q>a)&(q<b)
    # 前の地面
    g0=np.full(len(q),np.nan)
    for a in range(len(q)):
        k=(int(P[a][0]//1000)+2,int(P[a][1]//1000)+3);z=Z0.get(k)
        if z is not None: g0[a]=z[min(499,int((P[a][1]%1000)/2)),min(499,int((P[a][0]%1000)/2))]
    m=(~tun)&(g<g0-.8)&(h-g>1.5);i=0
    while i<len(q):
        if m[i]:
            j=i
            while j+1<len(q) and m[j+1:j+4].any(): j+=1
            R.append((p.name,round(q[i]),int(q[j]-q[i])+4,P[(i+j)//2].round().astype(int).tolist(),round(float(h[(i+j)//2]),1),round(float(g[i:j+1].min()),1)));i=j
        i+=1
for r in sorted(R,key=lambda r:-r[2]): print(r)
