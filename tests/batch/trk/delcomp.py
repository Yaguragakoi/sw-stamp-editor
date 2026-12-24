# 小さい部品（柱など）を消す：delc(O,k,meshの正規表現,(x,z),半径,(y0,y1)) 中心がその範囲に入る連結部品を、見た目と当たりの両方から
import sys,re,os;sys.path[:0]=['/home/claude/trk'];from trk import *
exec(open('/home/claude/port/ngycut.py').read().split("X0,X1")[0].split("sys.argv=['x']\n",1)[1])
def delc(O,k,rx,q,r,yr=(-99,99),big=60,dry=False):
    x=open(f'{O}/data/tiles/arid_island_{k[0]}_{k[1]}.xml').read();o=np.array([center(*k)[0],0,center(*k)[1]]);tot=0
    for p in sorted(set(re.findall(r'file_name="(meshes/[^"]*)"',x))):
        if not re.search(rx,p) or not os.path.exists(O+'/'+p): continue
        me=p.endswith('.mesh')
        if me: dem.M=O+'/';T,C=dem.load(p);T=np.asarray(T,float);C=np.asarray(C);C=(C[:,0] if C.ndim==3 else C)[:,:3]
        else: T=np.concatenate(rphys(O+'/'+p)).astype(float)
        if not len(T): continue
        W=T+o;uq,ix,n,lb=comps(W,2);lo=np.full((n,3),1e9);hi=-lo;np.minimum.at(lo,lb,uq);np.maximum.at(hi,lb,uq);c=(lo+hi)/2;b=(np.hypot(c[:,0]-q[0],c[:,2]-q[1])<r)&(c[:,1]>yr[0])&(c[:,1]<yr[1])&((hi-lo)[:,[0,2]].max(1)<big);m=b[lb[ix[:,0]]]
        if not m.any(): continue
        tot+=int(m.sum());print('  消す',p[-26:],int(b.sum()),'部品',int(m.sum()),'枚',c[b][:3].round(1).tolist())
        if dry: continue
        os.unlink(O+'/'+p)
        if me: geo.write_mesh(T[~m],C[~m].astype(np.uint8),O+'/'+p)
        else: A=T[~m];wphys([A[i:i+20000] for i in range(0,len(A),20000)] or [T[:1]*0],O+'/'+p)
    return tot
if __name__=='__main__': a=sys.argv;delc(a[1],(int(a[2]),int(a[3])),a[4],(float(a[5]),float(a[6])),float(a[7]),(float(a[8]),float(a[9])) if len(a)>9 else (-99,99),dry='--dry' in a)
