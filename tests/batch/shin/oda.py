# 小田原：R500 のカーブ 1 つを R700 2 つに分け、間を駅用の直線にする。sroute.pkl を作りかえる（元は sroute0.pkl）
import sys,os,shutil,pickle,numpy as np;sys.path[:0]=['/home/claude/shin','/home/claude/yk','/home/claude/models']
os.chdir('/home/claude/shin')
if not os.path.exists('sroute0.pkl'): shutil.copy('sroute.pkl','sroute0.pkl')
l,d,g,y,Z,dr,yr=pickle.load(open('sroute0.pkl','rb'));from align import fillet
QS,QE,D1,D2,R0,YS=3700.,4272.,202.,212.,500,15.8
if __name__=='__main__':
    P=np.array([20430.,3780.]);i0=np.searchsorted(d,QS);i1=np.searchsorted(d,QE);u=l[i0+1]-l[i0];u/=np.hypot(*u);w=l[i1]-l[i1-1];w/=np.hypot(*w)
    A=np.c_[u,-w];s=np.linalg.solve(A,l[i1]-l[i0]);P=l[i0]+u*s[0];a=P-u*D1;b=P+w*D2
    m,_=fillet([(*l[i0],0),(*a,R0),(*b,R0),(*l[i1],0)],5);nl=np.concatenate([l[:i0],np.asarray(m)[:-1] if np.hypot(*(np.asarray(m)[-1]-l[i1]))<1 else m,l[i1:]]);nd=np.r_[0,np.cumsum(np.hypot(*np.diff(nl,axis=0).T))]
    n=len(nl);k1=n-(len(l)-i1);dl=nd[k1]-d[i1];print('PI',P.round(1),a.round(1),b.round(1),'長さの差',round(dl,2))
    t=np.gradient(nl,axis=0);t/=np.hypot(*t.T)[:,None];kp=np.abs(np.gradient(np.unwrap(np.arctan2(t[:,1],t[:,0])),nd));st=(kp<1e-4)&(nd>3650)&(nd<4300);q=nd[st];gs=np.split(q,np.where(np.diff(q)>8)[0]+1);print([(round(x[0]),round(x[-1])) for x in gs])
    S=max((x for x in gs if x[0]>3700 and x[-1]<4250),key=lambda x:x[-1]-x[0]);c=(S[0]+S[-1])/2;za,zb=c-150,c+150
    from sroute import nearest;import geo;H=np.load('H10b.npz');H=H[H.files[0]] if hasattr(H,'files') else H
    f=lambda A,v: None
    ix=nl/10-.5;i=np.floor(ix).astype(int);fr=ix-i;h=np.nan_to_num(H,nan=0);G=sum(h[i[:,1]+a_,i[:,0]+b_]*(fr[:,1] if a_ else 1-fr[:,1])*(fr[:,0] if b_ else 1-fr[:,0]) for a_ in(0,1) for b_ in(0,1))
    # 高さ：前後は元のまま、駅は水平
    oy=np.r_[y[:i0],np.interp(np.linspace(d[i0],d[i1],k1-i0),d,y),y[i1:]];from scipy.optimize import linprog;import scipy.sparse as sp
    j0,j1=np.searchsorted(nd,3380),np.searchsorted(nd,4400);N=j1-j0;q=nd[j0:j1];dd=np.diff(q);DD=sp.diags([-1/dd,1/dd],[0,1],shape=(N-1,N)).tocsr();D2_=DD[1:]-DD[:-1];I=sp.eye(N);O=oy[j0:j1]
    AA=[sp.hstack([I,-I]),sp.hstack([-I,-I])];B=[O,-O]
    for M,v in((DD,.025),(D2_,5/2300.)): z=sp.csr_matrix(M.shape);AA+=[sp.hstack([M,z]),sp.hstack([-M,z])];B+=[np.full(M.shape[0],v)]*2
    lo=np.full(N,3.5);hi=np.full(N,300.);k=(q>=za-1)&(q<=zb+1);lo[k]=hi[k]=YS;e=(q<3400)|(q>nd[k1]);lo[e]=hi[e]=O[e]
    r=linprog(np.r_[np.zeros(N),np.ones(N)],A_ub=sp.vstack(AA).tocsr(),b_ub=np.concatenate(B),bounds=np.c_[np.r_[lo,np.zeros(N)],np.r_[hi,np.full(N,300.)]],method='highs');print(r.message[:50])
    ny=oy.copy();ny[j0:j1]=r.x[:N]
    Z2=[]
    for z_ in Z:
        z_=dict(z_)
        if z_['a']>4000: z_.update({k_:float(z_[k_]+dl) for k_ in('a','b','za','zb')})
        Z2.append(z_)
    Z2.insert(2,dict(n='小田原',a=c-80,b=c+80,za=za,zb=zb,y=YS));from sroute import main
    from ov import rails;ndr,nyr=nearest(nl,rails())
    pickle.dump((nl,nd,G,ny,Z2,ndr,nyr),open('sroute.pkl','wb'));print(Z2[2])
    for q in range(3500,4420,30): x=[np.interp(q,nd,v) for v in(nl[:,0],nl[:,1],ny,G,ndr)];print(q,*[round(float(v),1) for v in x])
