import sys;sys.path.insert(0,'/home/claude/yk')
from dem import *
import math,json,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
plt.rcParams['font.family']='Noto Sans CJK JP'
def ll(lon,lat):
    oLon,oLat=135.16102,33.46239;th=math.radians(18.5);C=(lon-oLon)*111.32*math.cos(math.radians(35));P=(lat-oLat)*110.9
    return (C*math.cos(th)+P*math.sin(th))/20.05*1000,(-C*math.sin(th)+P*math.cos(th))/20.05*1000
ST={'熱海':(139.0777,35.1039),'網代':(139.0826,35.0436),'伊東':(139.0925,34.9748),'川奈':(139.1190,34.9500),'伊豆高原':(139.1022,34.8790),'伊豆熱川':(139.0684,34.8181),'伊豆稲取':(139.0395,34.7702),'河津':(138.9910,34.7505),'下田':(138.9445,34.6797),'大船':(139.5313,35.3540),'北鎌倉':(139.5458,35.3370),'鎌倉':(139.5502,35.3190),'逗子':(139.5801,35.2958),'田浦':(139.6360,35.3060),'横須賀':(139.6656,35.2840),'衣笠':(139.6534,35.2584),'久里浜':(139.7008,35.2300)}
R=rails()
def plot(ax,x0,x1,z0,z1,npy):
    if os.path.exists(npy): H=np.load(npy)
    else: H,_=dem(x0,x1,z0,z1);np.save(npy,H)
    ls=matplotlib.colors.LightSource(315,45);h=np.nan_to_num(H,nan=-10)
    ax.imshow(ls.shade(h,plt.cm.terrain,vert_exag=1.5,vmin=-60,vmax=220,dx=5,dy=5,blend_mode='soft'),origin='lower',extent=(x0,x1,z0,z1))
    X,Z=np.meshgrid(np.arange(x0,x1,5)+2.5,np.arange(z0,z1,5)+2.5);c=ax.contour(X,Z,h,[0,20,40,60,100,140],colors='k',linewidths=.4);ax.clabel(c,fontsize=6)
    for k,(P,L,s) in R.items():
        for a,b in L:
            if a in P and b in P: ax.plot([P[a][0],P[b][0]],[P[a][2],P[b][2]],'r-',lw=1.2)
    for n,(a,b) in ST.items():
        x,z=ll(a,b)
        if x0<x<x1 and z0<z<z1: ax.plot(x,z,'bs',ms=5);ax.text(x+12,z,n,color='b',fontsize=10)
    ax.set_xlim(x0,x1);ax.set_ylim(z0,z1);ax.set_xticks(range(x0,x1+1,100));ax.set_yticks(range(z0,z1+1,100));ax.tick_params(labelsize=7);ax.grid(alpha=.35)
if __name__=='__main__':
    f,a=plt.subplots(figsize=(13,17));plot(a,21700,23000,2500,4000,'miura.npy');plt.tight_layout();plt.savefig('miura.png',dpi=75)
    f,a=plt.subplots(figsize=(13,17));plot(a,18200,20100,700,3100,'izu.npy');plt.tight_layout();plt.savefig('izu.png',dpi=75)
    for k in ['21_5','24_6','24_7','23_6']: print(k,len(R[k][0]),sorted(set(re.findall(r'name="([^"]*駅[^"]*)"|"(swp[^"]{0,12})',R[k][2])))[:5])
