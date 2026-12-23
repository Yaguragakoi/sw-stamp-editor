import math,numpy as np,json,sys,pickle,os
sys.path[:0]=['/home/claude/road','/home/claude/yk','/home/claude/shin','/home/claude/models'];os.environ['OUT4']='/home/claude/out4_r1/';sys.argv=['x']
from scipy import ndimage as nd;from scipy.spatial import cKDTree
import base as shb;R=shb.rails('/home/claude/out4_r1/');rp=np.concatenate([R[:,0]*(1-u)+R[:,1]*u for u in(0,.5,1)])[:,[0,2]]
os.chdir('/home/claude/road');from fin import *
E,IC,RO,RM,LO,AK=pickle.load(open('net.pkl','rb'));rd=np.concatenate([p.at(np.arange(0,p.L,6.)) for p in [E]+RO+RM+[LO]]);st=np.array([s['p'] for s in json.load(open('/home/claude/land2/site.json'))]+[c for _,c,_ in pickle.load(open('/home/claude/town/marina.pkl','rb'))]);riv=np.load('/home/claude/shin/rivers.npz')['A'];K1=cKDTree(np.concatenate([rp,rd,riv]));K2=cKDTree(st)
def ll(lon,lat):
    th=math.radians(18.5);C=(lon-135.16102)*111.32*math.cos(math.radians(35));P=(lat-33.46239)*110.9
    return (C*math.cos(th)+P*math.sin(th))/20.05*1000,(-C*math.sin(th)+P*math.cos(th))/20.05*1000
H=np.load('/home/claude/fix/H2.npy');Hn=np.nan_to_num(H,nan=-20);land=Hn>.2;sm=nd.gaussian_filter(land.astype(float),6);gz,gx=np.gradient(sm);sh=land&~nd.binary_erosion(land);jj,ii=np.where(sh);T=[]
for n,en,a in(('白浜','Shirahama',(135.34,33.68)),('鳥羽','Toba',(136.85,34.48)),('尾鷲','Owase',(136.21,34.07)),('館山','Tateyama',(139.85,34.99)),('勝浦','Katsuura',(140.32,35.14)),('銚子','Choshi',(140.85,35.74)),('焼津','Yaizu',(138.33,34.87)),('田子の浦','Tagonoura',(138.70,35.14)),('蒲郡','Gamagori',(137.22,34.81)),('敦賀','Tsuruga',(136.07,35.66)),('和歌山','Wakayama',(135.13,34.20))):
    x,z=ll(*a);best=None
    for j,i in zip(jj,ii):
        d=math.hypot(i*10+5-x,j*10+5-z)
        if d>1000 or not(12<j<1388 and 12<i<2888): continue
        c=np.array([i*10+5.,j*10+5.]);g=np.array([-gx[j,i],-gz[j,i]]);m=np.hypot(*g)
        if m<1e-4 or K1.query(c)[0]<75 or K2.query(c)[0]<130: continue
        g/=m;t=np.array([-g[1],g[0]]);v=lambda a,b:Hn[min(1399,max(0,int((j*10+5+g[1]*b+t[1]*a)/10))),min(2899,max(0,int((i*10+5+g[0]*b+t[0]*a)/10)))]
        sea=[v(a,b) for a in(-40,-20,0,20,40) for b in(30,50,70,90)];far=[v(a,b) for a in(-30,0,30) for b in(60,90,120,150,190)];ld=[v(a,b) for a in(-36,0,36) for b in(-30,-20)]
        if max(sea)>-.8 or min(ld)<.4 or max(ld)>6 or max(far)>-2.4: continue
        sc=d+max(ld)*25+(np.mean(far)+6 if np.mean(far)>-6 else 0)*40
        if best is None or sc<best[0]: best=(float(sc),float(c[0]),float(c[1]),[float(q) for q in g],round(d),np.round(ld,1).tolist(),round(float(np.mean(far)),1))
    print(n,round(x),round(z),best and best[1:]);best and T.append((n,en,best[1:4]))
json.dump(T,open('/home/claude/land2/gyo.json','w'),ensure_ascii=False)
