# 港の床のまわりに残った水の溝を埋め立てる（地形の見た目・当たり、いらなくなった岸の壁）。 fillport.py <out>
import sys,re,os,struct;sys.path[:0]=['/home/claude/yk','/home/claude/models','/home/claude/fix'];O=sys.argv[1].rstrip('/')+'/';sys.argv=['x']
import numpy as np,geo,dem;from matplotlib.path import Path;from dem import center
exec(open('/home/claude/port/ngycut.py').read().split("X0,X1")[0].split("sys.argv=['x']\n",1)[1])
sys.path[:0]=['/home/claude/road','/home/claude/shin'];import shot;from scipy.spatial import cKDTree
_r=[np.c_[r.at(q),r.h(q),np.full(len(q),r.W)] for r in [shot.E]+shot.RO+shot.RM for q in[np.arange(0,r.L,1.)]];_r=np.concatenate(_r);KR=cKDTree(_r[:,:2])
def lim(v,Y):   # 道路のそばは路面より低く
    d,i=KR.query(v[:,[0,2]]);e=np.clip((d-_r[i,3]-22)/12,0,1);return np.minimum(Y,_r[i,2]-.45+e*3)
FILL=[ # (多角形, 高さ, 埋めた所の色)
 ([(3236,5655),(3236,5845),(3262,5880),(3300,5880),(3303,5634),(3246,5634)],4.12,(158,156,148)),
 ([(3004,5452),(3180,5452),(3200,5436),(3264,5436),(3264,5490),(3248,5510),(3004,5510)],4.12,(158,156,148)),
 ([(3236,5840),(3236,6005),(3262,6005),(3262,5840)],4.12,(158,156,148)),
]
tl=set()
for P,_,_ in FILL:
    a=np.array(P)
    for x in(a[:,0].min(),a[:,0].max()):
        for z in(a[:,1].min(),a[:,1].max()): tl.add((2+int(x//1000),3+int(z//1000)))
for k in sorted(tl):
    f=O+f'data/tiles/arid_island_{k[0]}_{k[1]}.xml'
    if not os.path.exists(f): continue
    o=np.array([center(*k)[0],0,center(*k)[1]])
    for p in sorted(set(re.findall(r'file_name="(meshes/sw_(?:roads|real|coast)/[^"]*)"',open(f).read()))):
        q=O+p if os.path.exists(O+p) else '/home/claude/mod/'+p
        if not os.path.exists(q): print('無い',p);continue
        me=p.endswith('.mesh');co='/sw_coast/' in p
        if me: dem.M=q[:-len(p)];T,C=dem.load(p);T=np.asarray(T,float)+o;C=np.asarray(C);C=(C[:,0] if C.ndim==3 else C)[:,:3].copy()
        else:
            L=rphys(q)
            if not L: continue
            T=np.concatenate(L).astype(float)+o;C=np.zeros((len(T),3),np.uint8)
        v=T.reshape(-1,3);n=0;kp=np.ones(len(T),bool)
        for P,Y,col in FILL:
            H=Path(P);iv=H.contains_points(v[:,[0,2]])
            if co: r=iv.reshape(-1,3).all(1);kp&=~r;n+=int(r.sum());continue
            YY=np.full(len(v),Y);YY[iv]=lim(v[iv],Y) if iv.any() else 0;m=iv&(v[:,1]<YY-.01);u=T.copy().reshape(-1,3);u[m,1]=YY[m];t=H.contains_points(T.mean(1)[:,[0,2]])&(m.reshape(-1,3).any(1));C[t]=col;T=u.reshape(-1,3,3);v=T.reshape(-1,3);n+=int(m.sum())
        if not n: continue
        if not kp.any(): kp[0]=True;T[0]=np.array([[0,-40,0],[.1,-40,0],[0,-40,.1]])+o   # 空のメッシュは作れないので、地中に 1 枚残す
        T=T[kp]-o;C=C[kp]
        if os.path.exists(O+p): os.unlink(O+p)
        if me: geo.write_mesh(T,C.astype(np.uint8),O+p)
        else: wphys([T[a:a+20000] for a in range(0,len(T),20000)],O+p)
        print(p,n,len(kp),'→',len(T))
