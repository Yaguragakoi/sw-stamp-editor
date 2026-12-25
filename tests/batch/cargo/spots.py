import sys,re,os,json;sys.path[:0]=['/home/claude/insp','/home/claude/yk','/home/claude/models','/home/claude/fix','/home/claude/trk'];sys.argv=['x']
import numpy as np,topv,lib as L
from ray import xform
import struct
O='/home/claude/out_c';HX,HZ,H0,H1=1.72,4.0,.09,3.3
def rphys(f):
    b=open(f,'rb').read();q=8;l=[]
    for _ in range(struct.unpack_from('<H',b,6)[0]): m=struct.unpack_from('<H',b,q)[0];q+=2;l.append(np.frombuffer(b,'<f4',m*3,q).reshape(-1,3,3));q+=m*12+2
    return np.concatenate(l).astype(float) if l else np.zeros((0,3,3))
def phys(x0,x1,z0,z1):
    T=[]
    for X in range(2+int(x0//1000),3+int(x1//1000)):
        for Y in range(3+int(z0//1000),4+int(z1//1000)):
            f=next((b+f'/data/tiles/arid_island_{X}_{Y}.xml' for b in(O,'/home/claude/mod') if os.path.exists(b+f'/data/tiles/arid_island_{X}_{Y}.xml')),None)
            if not f: continue
            o=np.array([(X-2)*1000+500.,0,(Y-3)*1000+500.])
            for p,e in re.findall(r'<physics_mesh [^>]*file_name="(meshes/[^"]*)"[^>]*>\s*<transform([^>]*)/>',open(f,errors='replace').read()):
                g=next((b+'/'+p for b in(O,'/home/claude/mod','/home/claude/rom') if os.path.exists(b+'/'+p)),None)
                if not g: MISS.add(p);continue
                t=rphys(g)
                if '"' in e: M=xform(e);t=t@M[:3,:3]+M[3,:3]
                t=t+o;m=(t[:,:,0].max(1)>x0)&(t[:,:,0].min(1)<x1)&(t[:,:,2].max(1)>z0)&(t[:,:,2].min(1)<z1);T.append(t[m])
    return np.concatenate(T) if T else np.zeros((0,3,3))
MISS=set()
def areas():
    A=[]
    import glob
    for f in glob.glob(O+'/data/tiles/arid_island_*.xml'):
        if 'instances' in f: continue
        X,Y=map(int,re.findall(r'_(\d+)_(\d+)\.xml',f)[0])
        for i,e,sx,sy,sz in re.findall(r'<edit_area id="([^"]*)"[^>]*>\s*<transform([^>]*)/>\s*<size x="([^"]*)" y="([^"]*)" z="([^"]*)"',open(f).read()):
            M=xform(e);A.append((i,M[3,0]+(X-2)*1000+500,M[3,2]+(Y-3)*1000+500,M[:3,:3],float(sx)/2,float(sz)/2))
    return A
def hit(T,c,ax,S):
    """箱（向き ax、中心 c）に入る三角形があるか"""
    ax=np.array(ax,float);n=np.array([-ax[1],ax[0]]);q=T-np.array([c[0],S,c[1]]);u=q[:,:,0]*n[0]+q[:,:,2]*n[1];v=q[:,:,0]*ax[0]+q[:,:,2]*ax[1];w=np.stack([u,q[:,:,1],v],-1);lo=np.array([-HX,H0,-HZ]);hi=np.array([HX,H1,HZ])
    m=(w.max(1)>lo).all(1)&(w.min(1)<hi).all(1)
    for P in w[m]:
        P=list(P)
        for a in range(3):
            for s,b in((1,hi[a]),(-1,-lo[a])):
                o=[]
                for A,B in zip(P,P[1:]+P[:1]):
                    da,db=s*A[a]-b,s*B[a]-b
                    if da<=0:o.append(A)
                    if da*db<0:o.append(A+(B-A)*(da/(da-db)))
                P=o
                if len(P)<3: break
            if len(P)<3: break
        if len(P)>=3: return True
    return False
AR=areas()
def ok(T,F,G,GP,c,ax,S,used,gap=1.2):
    ax=np.array(ax,float);n=np.array([-ax[1],ax[0]]);c=np.array(c,float)
    if any(abs((c-u)@ax)<2*HZ+gap and abs((c-u)@n)<2*HX+.9 for u in used): return '近い'
    P=np.array([c+n*a+ax*b for a in(-1.7,0,1.7) for b in(-4,-2,0,2,4)]);h=G.tops(P,S+.5);
    if not (np.abs(h-S)<.07).all(): return '床'
    h=GP.tops(P,S+.5)
    if not (np.abs(h-S)<.07).all(): return '床の当たり'
    for i,x,z,R,sx,sz in AR:
        d=np.array([x-c[0],0,z-c[1]])
        rr=[abs(ax@R[q][[0,2]])*4.2+abs(n@R[q][[0,2]])*1.9 for q in(0,2)]
        if abs(d@R[0])<sx+rr[0] and abs(d@R[2])<sz+rr[1]: return '作業台'
    if hit(T,c,ax,S): return '物'
    if hit(F,c,ax,S): return '当たり'
    return ''
