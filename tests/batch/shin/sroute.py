from ov import *
import align
from align import fillet
P=[(23905,5205),(23440,4740,420),(23020,4320,480),(22620,4215,450),(22330,4120,400),(22080,3900,420),(21700,3830,600),(21250,3850,700),(20800,3900,600),(20430,3780,500),(20180,3560,500),(19900,3270,500),(19420,3060,450),(19080,3260,450),(18700,3440,500),(18420,3700,420),(18050,3925,420),(17600,3850,450),(17200,3520,500),(16850,3470,500),(16400,3230,420),(16120,2935,300),(15600,2955,600),(15100,2880,600),(14500,2850,700),(13900,2820,700),(13275,2870,700),(12800,2930,450),(12380,3330,420),(12060,3480,420),(11900,3850,400),(11520,4260,420),(11310,4700,450),(11080,5060,420),(10700,5450,400),(10385,5780,320),(10330,6250,500),(10365,6470,420),(10195,6850,450),(9880,7370,500),(9450,7780,450),(8950,7930,500),(8250,7980,450),(7900,7740,450),(7250,7420,600),(6800,7230,600),(6350,6990,500),(5950,6790,450),(5520,6900,420),(5330,7060,320),(4985,7015,250),(4830,6740,330),(4500,6580,420),(4080,6425,400),(3890,6330,350),(3655,5965)]
def nearest(l,S):
    from scipy.spatial import cKDTree
    m=np.concatenate([S[:,0]*(1-u)+S[:,1]*u for u in np.linspace(0,1,7)]);T=cKDTree(m[:,[0,2]]);d,i=T.query(l);return d,m[i,1]
def main(plot=True):
    H,K=big(f='/home/claude/shin/H10b.npz');S=rails();l,d=fillet([tuple(p) if len(p)>2 else (*p,0) for p in P],5)
    n=len(l);ix=(l/10-.5);i=np.floor(ix).astype(int);f=ix-i;h=np.nan_to_num(H,nan=0);g=h[i[:,1],i[:,0]]*(1-f[:,0])*(1-f[:,1])+h[i[:,1],i[:,0]+1]*f[:,0]*(1-f[:,1])+h[i[:,1]+1,i[:,0]]*(1-f[:,0])*f[:,1]+h[i[:,1]+1,i[:,0]+1]*f[:,0]*f[:,1]
    dr,yr=nearest(l,S)
    return l,d,g,dr,yr,S,H,K
ST={'東京':(23735,5035),'新横浜':(22620,4215),'静岡':(16670,3375),'名古屋':(10362,6460),'京都':(5157,7058),'新大阪':(3710,6060)}
if __name__=='__main__':
    H,K=big(out='/home/claude/out4/',f='/home/claude/shin/H10b.npz')
    l,d,g,dr,yr,S,H,K=main();print('長',d[-1])
    c=[k for k in range(1,len(l)-1) if dr[k]<18 and dr[k]<=dr[k-1] and dr[k]<dr[k+1]];print('近い所',[(tuple(l[k].round().astype(int)),round(float(dr[k]),1),round(float(yr[k]),1)) for k in c])
    k=np.where(dr<32)[0];print('32m以内',[(int(d[a[0]]),int(d[a[-1]])) for a in np.split(k,np.where(np.diff(k)>1)[0]+1)] if len(k) else '')
    for n,(x,z) in ST.items(): j=np.argmin(np.hypot(l[:,0]-x,l[:,1]-z));print(n,round(d[j]),'横ずれ',round(np.hypot(l[j,0]-x,l[j,1]-z)),'在来線',round(dr[j]),'標高',g[max(0,j-30):j+31].min().round(1),g[max(0,j-30):j+31].max().round(1))
    import ov as O;O.big=lambda:(H,K)
    pt={n:q for n,q in ST.items()}
    ov(16000,24500,2700,5600,'sA.png',w=27,dpi=62,step=500,lines=[(l,'m-')],pts=pt)
    ov(9000,16500,2500,8300,'sB.png',w=22,dpi=62,step=500,lines=[(l,'m-')],pts=pt);ov(3300,10800,5700,8400,'sC.png',w=27,dpi=62,step=500,lines=[(l,'m-')],pts=pt)

def prof():
    l,d,g,dr,yr,S,H,K=main();G=np.clip(g,3.2,10.);n=len(l);Z=[];F=[]
    for k,(nm,(x,z)) in enumerate(ST.items()):
        c=float(d[np.argmin(np.hypot(l[:,0]-x,l[:,1]-z))])
        if nm=='東京': a,b,za,zb=20.,200.,0.,290.
        elif nm=='新大阪': b=d[-1]-15.;a=b-180;za=a-90;zb=d[-1]
        else: a,b=c-80,c+80;za,zb=c-150,c+150
        i=(d>=za)&(d<=zb);y=float(np.round(np.clip(np.percentile(g[i],95),3,12)+8.6,1));Z.append(dict(n=nm,a=a,b=b,za=za,zb=zb,y=y));F.append((za,zb,y))
    # 目標：平地は地面 +8.5、在来線の上は 14 以上
    lo=np.full(n,3.5);from scipy.ndimage import uniform_filter1d as uf
    t=uf(G,21)+8.6;cr=dr<16;t[cr]=np.maximum(t[cr],yr[cr]+10.2)
    from scipy.optimize import linprog;import scipy.sparse as sp
    I=sp.eye(n);dd=np.diff(d);D=sp.diags([-1/dd,1/dd],[0,1],shape=(n-1,n)).tocsr();D2=D[1:]-D[:-1];gm=.024;cu=5/2500.
    A=[sp.hstack([I,-I]),sp.hstack([-I,-I])];b=[t,-t]
    for M,v in ((D,gm),(D2,cu)):
        Zr=sp.csr_matrix(M.shape);A+=[sp.hstack([M,Zr]),sp.hstack([-M,Zr])];b+=[np.full(M.shape[0],v)]*2
    lb=np.r_[np.where(cr,yr+10,3.5),np.zeros(n)];ub=np.full(2*n,300.)
    for a_,b_,y in F: k=(d>=a_-.1)&(d<=b_+.1);lb[:n][k]=ub[:n][k]=y
    r=linprog(np.r_[np.zeros(n),np.ones(n)],A_ub=sp.vstack(A).tocsr(),b_ub=np.concatenate(b),bounds=np.c_[lb,ub],method='highs');print(r.message[:40]);y=r.x[:n]
    return l,d,g,y,Z,dr,yr
if __name__=='__main__' :
    l,d,g,y,Z,dr,yr=prof();import pickle;pickle.dump((l,d,g,y,Z,dr,yr),open('sroute.pkl','wb'))
    f,a=plt.subplots(3,1,figsize=(27,15))
    for k,x in enumerate(a):
        x.fill_between(d,-5,g,color='#9a8');x.plot(d,y,'r');x.axhline(0,color='b',lw=.6);[x.axvspan(q['za'],q['zb'],color='y',alpha=.3) for q in Z];x.set_xlim(k*8400,(k+1)*8400);x.set_ylim(-5,90);x.set_xticks(np.arange(k*8400,(k+1)*8400,200));x.tick_params(axis='x',rotation=90,labelsize=7);x.grid(alpha=.3)
        for s in np.arange(k*8400,(k+1)*8400,400): 
            i=min(len(l)-1,np.searchsorted(d,s));x.text(s,78,f'{l[i,0]:.0f},{l[i,1]:.0f}',fontsize=7,rotation=60)
    plt.tight_layout();plt.savefig('sp.png',dpi=62);print(Z);dep=g-y;print('地下 8m 超',(dep>8).sum()*5,'切取 2-8',((dep>2)&(dep<=8)).sum()*5,'高架',(dep<-4).sum()*5,'最小すきま',min((y-yr)[dr<12]) if (dr<12).any() else '')
