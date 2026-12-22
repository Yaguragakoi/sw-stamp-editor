# 海岸線（y=0）を今の地形メッシュから取り出す → shore.pkl
import dem,os,re,glob,pickle,numpy as np,collections
OUT='/home/claude/out4/';B='/home/claude/mod/'
def ref(X,Y):
    for b in (OUT,B):
        f=f'{b}data/tiles/arid_island_{X}_{Y}.xml'
        if os.path.exists(f):
            r=[x for x in re.findall(r'file_name="(meshes/sw_r(?:eal|oads)/[^"]*\.mesh)"',open(f).read()) if '_shadow' not in x]
            if r: return r
    p=f'meshes/sw_real/arid_island_{X}_{Y}.mesh';return [p] if os.path.exists(B+p) else []
def load(p):
    dem.M=OUT if os.path.exists(OUT+p) else B;return dem.load(p)
tiles=sorted({tuple(map(int,re.search(r'island_(\d+)_(\d+)',f).groups())) for b in (OUT,B) for f in glob.glob(b+'meshes/sw_real/*.mesh')+glob.glob(b+'data/tiles/*.xml') if re.search(r'arid_island_(\d+)_(\d+)',f)})
if __name__=='__main__':
    S={};cc=collections.Counter()
    for X,Y in tiles:
        r=ref(X,Y)
        if not r: continue
        T=[];C=[]
        for p in r: t,c=load(p);T.append(t);C.append(c)
        T=np.concatenate(T);C=np.concatenate(C)[:,0];y=T[:,:,1];m=(y.min(1)<0)&(y.max(1)>0)
        n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);a=np.linalg.norm(n,axis=1);ny=np.abs(n[:,1])/np.maximum(a,1e-9)
        m&=(ny>.05);seg=[]
        for t,c,sl in zip(T[m],C[m],ny[m]):
            q=[]
            for i in range(3):
                a_,b_=t[i],t[(i+1)%3]
                if (a_[1]<0)!=(b_[1]<0): u=a_[1]/(a_[1]-b_[1]);q.append(a_+(b_-a_)*u)
            if len(q)==2 and np.hypot(*(q[0]-q[1])[[0,2]])>.05:
                hi=t[y[0:0].size*0+np.argmax(t[:,1])];d=(q[1]-q[0])[[0,2]];L=np.hypot(*d);nx=np.array([-d[1],d[0]])/L
                if nx@(hi-q[0])[[0,2]]<0: nx=-nx
                seg.append((q[0][[0,2]],q[1][[0,2]],nx,tuple(c),sl,hi[1]));cc[tuple(c)]+=L
        if seg: S[X,Y]=(seg,T,C)
    pickle.dump(S,open('shore.pkl','wb'));print(len(tiles),len(S),sum(cc.values()));
    for k,v in cc.most_common(25): print(k,round(v))
