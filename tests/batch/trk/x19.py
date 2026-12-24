# 長野・国道19号の踏切：両側の道を、複線をまたいでつなぎ直す
import sys;sys.path[:0]=['/home/claude/trk'];from kit import *
O=sys.argv[1];K=(20,14);A=np.array([18203.6,11861.3]);E=np.array([18237.,11888.4]);d=(E-A)/np.hypot(*(E-A));A=A-d*9;E=E+d*4;L_=np.hypot(*(E-A));n=np.array([d[1],-d[0]])
T=Trk(O);W=[(T.p[a],T.p[b]) for a,b in T.segs() if a[0]==K and np.hypot(*(T.p[a][XZ]-(A+E)/2))<70 and T.p[a][1]<50]
g=lambda q:float(ground_at(O,np.array([q]),46,skip='tracks|poles|wire')[0])
print('端の高さ',[(round(v,1),g(A+d*v)) for v in(-6,-3,0,3,26,30,34,36,L_,L_+3,L_+6)])
def rail(q):   # いちばん近い線路までの距離と高さ
    b=(9e9,0)
    for p,r in W:
        e=(r-p)[XZ];t=np.clip((q-p[XZ])@e/(e@e),0,1);z=p+(r-p)*t;D=np.hypot(*(q-z[XZ]));b=min(b,(D,z[1]))
    return b
x=np.arange(0,L_+.01,.8);x=np.r_[x,L_] if x[-1]<L_-.05 else x;v=np.linspace(-3.55,3.55,10);yA=g(A)+.015;yE=g(E)+.015;Y=np.zeros((len(x),len(v)))
Q=np.array([[A+d*a+n*b for b in v] for a in x]);R=np.array([[rail(q) for q in r] for r in Q]);IN=R[...,0]<3.1
for j in range(len(v)):
    i=np.where(IN[:,j])[0];i0,i1=i[0],i[-1]
    for a in range(len(x)):
        if IN[a,j]: Y[a,j]=R[a,j,1]-.05
    for a in range(len(x)):
        if IN[a,j]: continue
        if a<i0: Y[a,j]=np.interp(x[a],[x[0],9.,x[i0]] if x[i0]>9.5 else [x[0],x[i0]],[yA,g(A+d*9)+.03,Y[i0,j]] if x[i0]>9.5 else [yA,Y[i0,j]])
        elif a>i1: Y[a,j]=np.interp(x[a],[x[i1],x[-1]],[Y[i1,j],yE])
        else: lo=max(k for k in i if k<a);hi=min(k for k in i if k>a);Y[a,j]=np.interp(x[a],[x[lo],x[hi]],[Y[lo,j],Y[hi,j]])
yA9=0
# いまの板と、道の端の壁・白線（この帯の中）を消す
from delcomp import rphys,wphys
xs=T.xml(K);o=np.array([center(*K)[0],0,center(*K)[1]])
for p in sorted(set(re.findall(r'file_name="(meshes/sw_hw/[^"]*)"',xs))):
    me=p.endswith('.mesh')
    if me: dem.M=O+'/';t,c=dem.load(p);t=np.asarray(t,float);c=np.asarray(c);c=(c[:,0] if c.ndim==3 else c)[:,:3]
    else: t=np.concatenate(rphys(O+'/'+p)).astype(float)
    m=t.mean(1)+o;a=(m[:,XZ]-A)@d;b=(m[:,XZ]-A)@n;q=(a>9.5)&(a<L_-4.5)&(np.abs(b)<4.6)&(m[:,1]>38.5)&(m[:,1]<43)&(np.ptp(t[:,:,1],axis=1)<1.6);print(p[-24:],int(q.sum()),'枚')
    os.unlink(O+'/'+p)
    if me: geo.write_mesh(t[~q],c[~q].astype(np.uint8),O+'/'+p)
    else: z=t[~q];wphys([z[i:i+20000] for i in range(0,len(z),20000)],O+'/'+p)
B=Obj('sxn','sw_hw','x19');P=lambda i,j:np.array([Q[i,j,0],Y[i,j],Q[i,j,1]])
for i in range(len(x)-1):
    for j in range(len(v)-1):
        k=IN[i:i+2,j:j+2].all();B.quad(P(i,j),P(i+1,j),P(i+1,j+1),P(i,j+1),(120,112,98) if k else (78,80,84),(0,1,0))
    for j,s in((0,-1),(len(v)-1,1)):
        a,b=P(i,j),P(i+1,j);B.quad(a,b,b-[0,2.2,0],a-[0,2.2,0],(150,148,142),(n[0]*s,0,n[1]*s))
# 停止線と中央線
for a,s in((13.,None),(L_-9.6,None)):
    west=a<L_/2;go=d if west else -d;left=np.array([-go[1],go[0]]);sl=1 if left@n>0 else -1;i=int(np.argmin(np.abs(x-a)));js=[j for j in range(len(v)) if v[j]*sl>=-.01]
    for j0,j1 in zip(js[:-1],js[1:]): B.quad(P(i,j0)+[0,.02,0],P(i+1,j0)*.6+P(i,j0)*.4+[0,.02,0],P(i+1,j1)*.6+P(i,j1)*.4+[0,.02,0],P(i,j1)+[0,.02,0],WH,(0,1,0),False)
B.save(O);h=np.diff(Y,axis=0)/np.diff(x)[:,None];print('いちばん急な所',np.abs(h).max().round(2))
