# 真上の図（ゲーム標準の部品も入れる）。python3 topv.py out png x0 x1 z0 z1 [px]
import sys;sys.path.insert(0,'/home/claude/insp');a=sys.argv;sys.argv=['x']
import numpy as np,cv2,re,os;from lib import rast,center;from ray import meshes as _m,xform;import dem
_CA={}
def meshes(out,s,pat):
    r=[]
    for p,e in re.findall(r'<mesh [^>]*file_name="(meshes/[^"]*\.mesh)"[^>]*>\s*<transform([^>]*)/>',s):
        if not re.match('meshes/(?:'+pat+')',p): continue
        B=next((b for b in(out.rstrip('/')+'/','/home/claude/mod/','/home/claude/rom/') if os.path.exists(b+p)),None)
        if not B: continue
        dem.M=B;t,c=_CA[p] if p in _CA else dem.load(p)
        if B.endswith('rom/'): _CA[p]=(t,c)
        if '"' in e: M=xform(e);t=t@M[:3,:3]+M[3,:3]
        r.append((p,t,c))
    return r
def scene(out,x0,x1,z0,z1,pat=r'[^"]*'):
    T=[];C=[];N=[]
    for X in range(2+int(x0//1000),3+int((x1-.01)//1000)):
        for Y in range(3+int(z0//1000),4+int((z1-.01)//1000)):
            f=next((b+f'/data/tiles/arid_island_{X}_{Y}.xml' for b in(out,'/home/claude/mod','/home/claude/rom') if os.path.exists(b+f'/data/tiles/arid_island_{X}_{Y}.xml')),None)
            if not f: continue
            o=np.array([(X-2)*1000+500.,0,(Y-3)*1000+500.])
            for p,t,c in meshes(out,open(f,errors='replace').read(),pat):
                if '_shadow' in p: continue
                t=np.asarray(t,float)+o;c=np.asarray(c);c=(c[:,0] if c.ndim==3 else c)[:,:3];m=(t[:,:,0].max(1)>x0)&(t[:,:,0].min(1)<x1)&(t[:,:,2].max(1)>z0)&(t[:,:,2].min(1)<z1);T.append(t[m]);C.append(c[m]);N+=[p]*int(m.sum())
    return np.concatenate(T),np.concatenate(C),np.array(N)
if __name__=='__main__':
    out,png=a[1],a[2];x0,x1,z0,z1=map(float,a[3:7]);px=float(a[7]) if len(a)>7 else max(x1-x0,z1-z0)/1500;T,C,N=scene(out,x0,x1,z0,z1)
    n=np.cross(T[:,2]-T[:,0],T[:,1]-T[:,0]);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9;sh=np.clip(.6+.4*(np.abs(n)@np.array([.35,.8,.45])),.3,1.05)
    W,H=int((x1-x0)/px),int((z1-z0)/px);h,I,k=rast(T.astype(np.float32),np.clip(C*sh[:,None],0,255).astype(np.uint8),np.zeros(len(T),np.uint8),x0,z0,px,W,H);I=I.astype(int);I[h<0]=I[h<0]*.4+np.array([200,150,110])*.6 if 0 else (I[h<0]*.4+np.array([200,150,110])*.6).astype(int);I=np.clip(I,0,255).astype(np.uint8)[::-1].copy()
    st=100 if x1-x0>500 else 50 if x1-x0>200 else 20
    for v in np.arange(np.ceil(x0/st)*st,x1,st): u=int((v-x0)/px);cv2.line(I,(u,0),(u,H),(255,255,255),1);cv2.putText(I,f'{v:.0f}',(u+2,12),0,.42,(0,0,255),1)
    for v in np.arange(np.ceil(z0/st)*st,z1,st): u=H-int((v-z0)/px);cv2.line(I,(0,u),(W,u),(255,255,255),1);cv2.putText(I,f'{v:.0f}',(2,u-2),0,.42,(0,0,255),1)
    cv2.imwrite(png,I);np.save(png+'.h.npy',h)
