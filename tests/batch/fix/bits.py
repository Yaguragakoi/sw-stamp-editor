# 名古屋港貨物駅の中に残った古い床の縁と、(17457,3670) の岸の破片を消す。 bits.py <out>
import sys,os,re;sys.path[:0]=['/home/claude/yk','/home/claude/models'];O=sys.argv[1].rstrip('/')+'/';sys.argv=['x']
import numpy as np,geo,dem
exec(open('/home/claude/port/ngycut.py').read().split("X0,X1")[0].split("sys.argv=['x']\n",1)[1])
def go(p,o,f):
    if not os.path.exists(O+p): print('無い',p);return
    if p.endswith('.mesh'): dem.M=O;T,C=dem.load(p);T=np.asarray(T,float);C=np.asarray(C);C=(C[:,0] if C.ndim==3 else C)[:,:3]
    else: T=np.concatenate(rphys(O+p)).astype(float)
    m=~f(T+o);print(p,len(T),'→',m.sum());os.unlink(O+p)
    if p.endswith('.mesh'): geo.write_mesh(T[m],C[m].astype(np.uint8),O+p)
    else: T=T[m];wphys([T[i:i+20000] for i in range(0,len(T),20000)],O+p)
ng=lambda T:(T[:,:,0]>9924.6).all(1)&(T[:,:,0]<10299).all(1)&(T[:,:,2]>5704.).all(1)&(T[:,:,2]<5761.2).all(1)&(T[:,:,1].max(1)<4.66)
for k,cx in(('11_8',9500),('12_8',10500)):
    for q in('ngy_0.mesh','ngy_phys.phys'): go(f'meshes/sw_port/arid_island_{k}_{q}',np.array([cx,0,5500.]),ng)
kb=lambda T:(np.hypot(T[:,:,0]-17459,T[:,:,2]-3669).max(1)<14)
for q in('k1_0.mesh','k1.phys'): go('meshes/sw_coast/arid_island_19_6_'+q,np.array([17500,0,3500.]),kb)
