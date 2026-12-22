# 品川の車両基地：東京駅の一番外の線 (v=-12.5) から出庫線を下ろし、留置線 5 本。座標は東京〜新横浜の (q, v)
import sys;sys.path.insert(0,'/home/claude/shin')
from sgen import *
YD=3.6;V0=-36.;SP=5.5;NT=5;QE=815.;QA=234.;Q0=204.;QF=340.;SL=.25;QD=572.;R0=float(np.interp(100,d,y))
def lead_v(q):
    u=min(1,max(0,(q-Q0)/(QF-Q0)));f=2*u*u if u<.5 else 1-2*(1-u)**2;return -12.5+(V0+12.5)*f
def lead_y(q):
    a,b,c=240.,566.,62.;D=R0-YD;L=b-a;g=D/(L-c);u=min(max(q-a,0),L)
    return R0-(g*u*u/2/c if u<c else g*(u-c/2) if u<L-c else D-g*(L-u)**2/2/c)
def tv(k):
    """留置線 k の横位置：斜めの分岐線を下り、自分の線で平行に戻る"""
    if k==0: return lambda q:V0
    vk=V0-SP*k
    def f(q):
        e=10.;x=q-QD;dg=0 if x<-e else SL*(x+e)**2/4/e if x<e else SL*x        # 斜め線へなめらかに入る
        t=SP*k-dg;w=2.6                                                         # 自分の線へなめらかに
        off=dg if t>w else SP*k if t<-w else dg-(w-t)**2/4/w
        return V0-min(off,SP*k)
    return f
def path(f,h,a,b,o,st=8.):
    n=math.ceil((b-a)/st);r=[]
    for q in np.linspace(a,b,n+1): x,z,_=at(q,f(q));r.append([round(x-o[0],2),round(z-o[1],2),round((h(q) if callable(h) else h)-.5,2),'ground'])
    return r
LV=lambda q:lead_v(q) if q<QD-10 else tv(0)(q)
def jobs_():
    A=(25,8);oA=center(*A);B=(25,7);oB=center(*B)
    o=[dict(op='openTile',name='arid_island_25_8',discard=True),dict(op='addNeighbor',tiles=[[0,-1]]),
       dict(op='drawTrack',points=path(LV,lead_y,Q0,QA,oA,5.),snap='start',exact=True,terrain=False,allowConflict=True,autoBridge=99,note='出庫線(駅)'),
       dict(op='drawTrack',points=path(LV,lead_y,QA,QE,oA,8.),snap='start',exact=True,allowConflict=True,autoBridge=2.5,note='出庫線',max=500),dict(op='save',to='mod',max=120),
       dict(op='openTile',name='arid_island_25_7',discard=True)]
    for k in range(1,NT):
        s=QD+ (SP*(k-1)-(2.6 if k>1 else 10*SL))/SL - (0 if k>1 else 0)
        s=QD-10 if k==1 else QD+(SP*(k-1)-2.6)/SL
        o.append(dict(op='drawTrack',points=path(tv(k),YD,s,QE,oB,6.),snap='start',exact=True,allowConflict=True,autoBridge=99,note=f'留置 {k}'))
    for k,q in((1,735.),(3,735.)):
        x,z,_=at(q,V0-SP*k+SP/2*0);bx,bz,_=at(q-16,V0-SP*k+SP/2);bx,bz=round(bx-oB[0],2),round(bz-oB[1],2);x,z=round(x-oB[0],2),round(z-oB[1],2)
        ax,az,_=at(q-16,V0-SP*k);r=math.degrees(math.atan2(ax-oB[0]-bx,az-oB[1]-bz))
        o.append(dict(op='placeWorkbench',x=bx,z=bz,rotY=round(r,1),area=dict(type='rail',x=x,z=z),max=300,note='基地'))
    o.append(dict(op='save',to='mod',max=120));return o
if __name__=='__main__':
    json.dump(jobs_(),open('/tmp/dp.json','w'))
    for k in range(NT): f=tv(k);v=np.array([f(q) for q in np.arange(560,QE,1.)]);c=np.abs(np.gradient(np.gradient(v)));print(k,v[0],v[-1],'最小半径',round(1/c.max()) if c.max()>0 else '直')
    v=np.array([LV(q) for q in np.arange(204,560,1.)]);print('出庫線 R',round(1/np.abs(np.gradient(np.gradient(v))).max()),'勾配',np.abs(np.gradient([lead_y(q) for q in np.arange(204,600,1.)])).max())
