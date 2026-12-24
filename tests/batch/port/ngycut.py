# 名古屋港の床（y4.6）を、港貨物駅の範囲だけ切り抜く。縁には縁石の面を足す。 ngycut.py <out5>
import sys,os,re;sys.path[:0]=['/home/claude/yk','/home/claude/models','/home/claude/fix'];O=sys.argv[1].rstrip('/')+'/';sys.argv=['x']
import numpy as np,geo,dem
src=open('/home/claude/port/fringe.py').read();i=src.index('def rphys');exec('import struct\n'+src[i:src.index("for k in('24_6'")])
X0,X1,Z0,Z1=9924.,10300.,5703.4,5761.8
def clip(P,ax,s,v):   # s*(p-v)<=0 の側を残す
    o=[]
    for a,b in zip(P,P[1:]+P[:1]):
        da,db=s*(a[ax]-v),s*(b[ax]-v)
        if da<=0:o.append(a)
        if (da<0<db) or (db<0<da):o.append(a+(b-a)*(da/(da-db)))
    return o
def cut(t,R):
    out=[];P=list(t);e=[]
    for ax,s,v in((0,1,R[0]),(0,-1,R[1]),(2,1,R[2]),(2,-1,R[3])):
        q=clip(P,ax,s,v)
        if len(q)>=3:out+=[np.array([q[0],q[j],q[j+1]]) for j in range(1,len(q)-1)]
        P=clip(P,ax,-s,v)
        if len(P)<3:return out,None
    return out,P
def run(T,C,R,col):
    lo,hi=T.min(1),T.max(1);f=(hi[:,0]>R[0])&(lo[:,0]<R[1])&(hi[:,2]>R[2])&(lo[:,2]<R[3])
    flat=f&(hi[:,1]-lo[:,1]<.35)&(lo[:,1]>3.8)&(hi[:,1]<4.8);nt=[];nc=[];hole=[]
    for j in np.where(flat)[0]:
        o,P=cut(T[j],R)
        if P is None: nt.append(T[j]);nc.append(C[j]);continue
        nt+=o;nc+=[C[j]]*len(o);hole.append((T[j],P))
    ins=f&~flat&(lo[:,0]>R[0])&(hi[:,0]<R[1])&(lo[:,2]>R[2])&(hi[:,2]<R[3])
    for t,P in hole:   # 縁石：穴の境目に、穴の側を向いた面
        for a,b in zip(P,P[1:]+P[:1]):
            for ax,v,nrm in((0,R[0],1),(0,R[1],-1),(2,R[2],1),(2,R[3],-1)):
                if abs(a[ax]-v)<1e-4 and abs(b[ax]-v)<1e-4 and np.linalg.norm(a-b)>.05:
                    d=np.array([0,-.75,0]);q=[np.array([a,b,b+d]),np.array([a,b+d,a+d])];n=np.cross(q[0][1]-q[0][0],q[0][2]-q[0][0])
                    if n[ax]*nrm*SG<0: q=[x[::-1] for x in q]
                    nt+=q;nc+=[col]*2
    k=~flat;return np.concatenate([T[k],np.array(nt).reshape(-1,3,3)]),np.concatenate([C[k],np.array(nc).reshape(-1,C.shape[1])]).astype(np.uint8),int(flat.sum()),len(hole),T[ins]
for k in('11_8','12_8'):
    a,b=map(int,k.split('_'));cx,cz=(a-2)*1000+500,(b-3)*1000+500;R=(X0-cx,X1-cx,Z0-cz,Z1-cz)
    p=f'meshes/sw_port/arid_island_{k}_ngy_0.mesh';s=open(O+f'data/tiles/arid_island_{k}.xml').read();print(k,sorted(set(re.findall(r'meshes/sw_port/\S*ngy[^"]*',s))))
    B=next(b for b in('/home/claude/ngysrc/','/home/claude/out5_1224c/','/home/claude/mod/') if os.path.exists(b+p));dem.M=B;T,C=dem.load(p);T=np.asarray(T,float);C=np.asarray(C);C=(C[:,0] if C.ndim==3 else C)[:,:3]
    n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);up=(C==[96,128,74]).all(1)&(np.ptp(T[:,:,1],axis=1)<.01);SG=np.sign(np.median(n[up][:,1])) if up.any() else 1.
    T2,C2,nf,nh,ins=run(T,C,R,np.array([150,148,140]));print(' 見た目',len(T),'→',len(T2),'平ら',nf,'切った',nh,'範囲内の立体',len(ins),ins[:,:,1].max() if len(ins) else '',B)
    if len(ins): print('  立体の位置',(ins.mean(1)[::max(1,len(ins)//6)]+[cx,0,cz]).round(0).tolist())
    os.makedirs(O+'meshes/sw_port',exist_ok=True)
    q=next((x for x in re.findall(r'meshes/sw_port/\S*ngy[^"]*\.phys',s)),None);B=next(b for b in('/home/claude/ngysrc/','/home/claude/out5_1224c/','/home/claude/mod/') if os.path.exists(b+q));L=rphys(B+q);N=[];h=0
    for t in L:
        t=t.astype(float);u,_,_,nh,_=run(t,np.zeros((len(t),3)),R,np.zeros(3));h+=nh
        for g in range(0,len(u),20000): N.append(u[g:g+20000])
    print(' 当たり',sum(map(len,L)),'→',sum(map(len,N)),'切った',h)
    for x in(O+p,O+q):
        if os.path.exists(x): os.unlink(x)
    geo.write_mesh(T2,C2,O+p);wphys(N,O+q)
