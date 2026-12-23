# 中央線・篠ノ井線の線形：駅を通る点に、谷筋をたどる最短経路 → 曲線
import os;os.environ.setdefault('HL','/home/claude/chuo/H2.npy')
from st import *
sys.path[:0]=['/home/claude/road']
from net import *
W0=lambda *P:[np.array(p,float) for p in P]
hs0=nd.gaussian_filter(nd.grey_opening(nd.gaussian_filter(h,3),45),12)
def rcost(ex=None):
    hs=nd.gaussian_filter(h,4);a,b=np.gradient(hs,10);c=1+np.minimum(1.6,(np.hypot(a,b)/.22)**1.5)+np.clip(hs-hs0,0,60)/28
    c=np.where(RIV,2.5,c);c=np.where(SEA,-1,c);c=np.where(DC<30,c+12,c);c=np.where(DS<26,c+8,c);c=np.where(BL,-1,c);c=np.where(NA|(edge<40),-1,c)
    for l in ex or []: d,_=cKDTree(l).query(C,distance_upper_bound=45);c=np.where(d.reshape(NZ,NX)<45,c+10,c)
    return c
def auto(c,W,g0=.12):
    P=[]
    for a,b in zip(W[:-1],W[1:]): q,v=segg(c,a,[idx(b)],g0);P+=q if not P else q[1:]
    return P
def hgt(l):
    x=l/10-.5;i=np.floor(x).astype(int);f=x-i;hh=np.where(NA,0,h);return hh[i[:,1],i[:,0]]*(1-f[:,0])*(1-f[:,1])+hh[i[:,1],i[:,0]+1]*f[:,0]*(1-f[:,1])+hh[i[:,1]+1,i[:,0]]*(1-f[:,0])*f[:,1]+hh[i[:,1]+1,i[:,0]+1]*f[:,0]*f[:,1]
if __name__=='__main__':
    c=rcost();p=lambda D,*k:[ll(*D[q]) for q in k]
    LS={}
    WE=W0((23600,5305),(23440,5290))+p(E,'三鷹','立川','日野','八王子','高尾','相模湖','上野原','猿橋','大月','初狩','笹子','甲斐大和','勝沼','山梨市','石和','甲府','竜王','韮崎','日野春','長坂','小淵沢','富士見','茅野')+W0((17395,9150),(17400,9330),(17330,9480),(17190,9580),(17020,9600),(16900,9640),(16790,9760),(16700,9900),(16700,10040))
    WW=W0((16700,10040),(16660,9900),(16560,9790))+p(W,'贄川','奈良井','藪原','木曽福島','上松','須原','南木曽','坂下','中津川','恵那','瑞浪','土岐市','多治見','高蔵寺')+W0((10900,6890),(10500,6875))
    WN=W0((16700,10040))+p(N,'松本','明科','聖高原','姨捨','篠ノ井','長野')
    for n,w in(('E',WE),('W',WW),('N',WN)):
        P=auto(c,w);I=dp(P,30.);l,R=curve(I,420.);LS[n]=(P,I,l);g=hgt(l);print(n,'長さ',len(l)*5,'折れ点',len(I),'R',sorted(round(r) for r in R)[:14],'標高最大',g.max().round())
    pickle.dump(LS,open('rl0.pkl','wb'))
    import ov as O;O.big=lambda:(np.where(NA,np.nan,h),0);a=[(np.array(v[0]),'y-') for v in LS.values()]+[(v[2],'m-') for v in LS.values()];S0=np.load('S.npy');pt={k:ll(*v) for D in(E,W,N) for k,v in D.items()}
    O.ov(17000,24500,4500,10000,'e.png',w=27,dpi=60,lines=a,pts=pt,S=S0);O.ov(9500,18500,6000,12800,'w.png',w=26,dpi=60,lines=a,pts=pt,S=S0)
