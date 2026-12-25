# 三保の松原が清水港の空き地に重なっていたので、西側の海辺へ移す（見た目・当たり・目印）。 miho.py <out>
import sys;OUT=sys.argv[1].rstrip('/');sys.argv=['x'];sys.path[:0]=['/home/claude/trk'];import re,os,numpy as np
from delcomp import rphys,wphys;import dem,geo
from dem import center
k=(19,6);q0=np.array([center(*k)[0],0,center(*k)[1]],float);c=np.array([17208.,3262.5]);new=np.array([17068.,3283.]);top=3.5
f=f'{OUT}/data/tiles/arid_island_19_6.xml';s=open(f).read();base=None
for p in sorted(set(re.findall(r'file_name="(meshes/sw_land/[^"]*_sxl[^"]*)"',s)),key=lambda p:p.endswith('.phys')):
    me=p.endswith('.mesh')
    if me: dem.M=OUT+'/';T,C=dem.load(p);T=np.asarray(T,float);C=np.asarray(C);C=(C[:,0] if C.ndim==3 else C)[:,:3]
    else: T=np.concatenate(rphys(OUT+'/'+p)).astype(float)
    m=(np.hypot(*((T+q0).mean(1)[:,[0,2]]-c).T)<24)
    if base is None:
        n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);fl=m&(abs(n[:,1])>.99*np.linalg.norm(n,axis=1))&(C.astype(int).sum(1)>480);y,w=np.unique(T[fl][:,:,1].mean(1).round(2),return_counts=True);base=float(y[np.argmax(w)]);D=np.array([new[0]-c[0],top-base,new[1]-c[1]]);print('面の高さ',base,'動かす',D)
    T=T.copy();T[m]+=D;os.unlink(OUT+'/'+p);print(p[-20:],int(m.sum()),'/',len(m))
    if me: geo.write_mesh(T,C.astype(np.uint8),OUT+'/'+p)
    else: wphys([T[i:i+20000] for i in range(0,len(T),20000)],OUT+'/'+p)
n=0
def mv(m):
    global n
    t=dict(re.findall(r'(\d\d)="([^"]*)"',m[2]));x,y,z=(float(t.get(a,0)) for a in('30','31','32'))
    if np.hypot(x+q0[0]-c[0],z+q0[2]-c[1])>24: return m[0]
    n+=1;print('  ',m[1][:90]);r=m[2]
    for a,v in(('30',x+D[0]),('31',y+D[1]),('32',z+D[2])): r=re.sub(a+r'="[^"]*"',f'{a}="{v:.4f}"',r)
    return m[1]+r+m[3]
s=re.sub(r'(<\w+ id="sw[^"]*ln?\d*[^"]*"[^>]*>\s*<transform)([^>]*)(/>)',lambda m:mv(m) if re.search(r'swm_ln24|sxl',m[1]) and 'file_name' not in m[1] else m[0],s);os.unlink(f);open(f,'w').write(s);print('目印',n)
