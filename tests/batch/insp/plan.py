# 標高・線路・道路の平面図。 plan.py x0 x1 z0 z1 scale out [追加の線 json]
import sys,json;sys.path[:0]=['/home/claude/yk','/home/claude/road','/home/claude/shin','/home/claude/models'];a_=sys.argv[1:];sys.argv=['x']
import numpy as np,pickle,os;from PIL import Image,ImageDraw;from quality import graph
H=np.load('/home/claude/fix/H2.npy')
if not os.path.exists('/tmp/A.pkl'): A,G=graph('/home/claude/out4_r1p');pickle.dump((np.array(A),dict(G)),open('/tmp/A.pkl','wb'))
A,G=pickle.load(open('/tmp/A.pkl','rb'));x0,x1,z0,z1=map(int,a_[:4]);s=SC=float(a_[4]);XZ=(x0,x1,z0,z1);IM=None
h=H[z0//10:z1//10,x0//10:x1//10][::-1];c=np.zeros(h.shape+(3,),np.uint8)
for lo,col in((-99,(60,100,170)),(0.,(235,225,190)),(3,(200,230,180)),(5,(150,210,130)),(7,(220,210,110)),(10,(230,170,80)),(15,(200,110,70)),(25,(140,80,70))): c[h>=lo]=col
im=Image.fromarray(c).resize((int((x1-x0)*s),int((z1-z0)*s)),0);IM=im;DW=ImageDraw.Draw(im);Q0=lambda x,z:((x-x0)*s,(z1-z)*s)
for x in range(x0,x1,100): DW.line([Q0(x,z0),Q0(x,z1)],fill=(170,170,170));DW.text(Q0(x,z1),str(x),fill=(0,0,0))
for z in range(z0,z1,100): DW.line([Q0(x0,z),Q0(x1,z)],fill=(170,170,170));DW.text(Q0(x0,z),str(z),fill=(0,0,0))
for i in G:
    for j in G[i]:
        if i<j and x0-50<A[i,0]<x1+50 and z0-50<A[i,2]<z1+50: DW.line([Q0(A[i,0],A[i,2]),Q0(A[j,0],A[j,2])],fill=(200,0,0) if A[i,1]<8 else (0,0,200),width=2)

os.chdir('/home/claude/road');os.environ.setdefault('OUT4','/home/claude/out4_r1/')
from fin import *
(x0,x1,z0,z1),s=XZ,SC
E_,IC,RO,RM,LO,AK=pickle.load(open('net.pkl','rb'))
from PIL import ImageDraw
for r in [E_]+RO+RM+[LO]:
    q_=np.arange(0,r.L,8);p=np.asarray(r.at(q_));y=r.h(q_);k=np.where((p[:,0]>x0)&(p[:,0]<x1)&(p[:,1]>z0)&(p[:,1]<z1))[0]
    if not len(k): continue
    print(r.name,r.kind,round(r.L),'q',round(q_[k[0]]),round(q_[k[-1]]),'y',y[k].min().round(1),y[k].max().round(1),'踏切',[(round(a),round(b),round(float(c),2)) for a,b,c in getattr(r,'xr',[])][:6])
    for a,b in zip(k[:-1],k[1:]):
        if b==a+1: DW.line([((p[a,0]-x0)*s,(z1-p[a,1])*s),((p[b,0]-x0)*s,(z1-p[b,1])*s)],fill=(20,20,20) if y[a]<8 else (120,0,160),width=3)
    m=k[len(k)//2];DW.text(((p[m,0]-x0)*s,(z1-p[m,1])*s),str(round(float(y[m]),1)),fill=(0,0,0))
if len(a_)>6:
    for L_ in json.load(open(a_[6])): DW.line([((p[0]-x0)*s,(z1-p[-1])*s) for p in L_],fill=(255,0,255),width=2)
IM.save(a_[5])
