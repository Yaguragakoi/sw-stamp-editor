from base import *
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
plt.rcParams['font.family']='Noto Sans CJK JP'
C={'東京':(23758,4988),'横浜':(22753,4069),'小田原':(20455,3657),'熱海':(19770,2971),'静岡':(16607,3275),'浜松':(13275,2799),'豊橋':(11862,3621),'名古屋':(10419,6475),'岐阜':(10271,7888),'米原':(8113,8080),'京都':(5137,7125),'大阪':(3617,6014)}
def ov(x0,x1,z0,z1,out,w=27,dpi=62,lines=[],pts={},step=500,cont=True,S=None):
    H,K=big();S=rails() if S is None else S
    i0,i1,j0,j1=x0//10,x1//10,z0//10,z1//10;h=np.nan_to_num(H[j0:j1,i0:i1],nan=-30)
    im=matplotlib.colors.LightSource(315,45).shade(h,plt.cm.terrain,vert_exag=1.5,vmin=-60,vmax=220,dx=10,dy=10,blend_mode='soft');im[h<=0]=(.55,.75,.9,1)
    f,a=plt.subplots(figsize=(w,w*(z1-z0)/(x1-x0)+.4));a.imshow(im,origin='lower',extent=(x0,x1,z0,z1))
    if cont: c=a.contour(np.arange(x0,x1,10)+5,np.arange(z0,z1,10)+5,h,[4,8,12,20,40,80],colors='k',linewidths=.35);a.clabel(c,fontsize=6,fmt='%g')
    for p,q in S: a.plot([p[0],q[0]],[p[2],q[2]],'r-',lw=1)
    for l,c in lines: a.plot(l[:,0],l[:,1],c,lw=2)
    for n,(x,z) in {**C,**pts}.items():
        if x0<x<x1 and z0<z<z1: a.text(x,z,n,fontsize=11,color='b')
    a.set_xlim(x0,x1);a.set_ylim(z0,z1);a.set_xticks(range(x0,x1+1,step));a.set_yticks(range(z0,z1+1,step));a.tick_params(axis='x',rotation=90,labelsize=7);a.grid(alpha=.3);plt.tight_layout();plt.savefig(out,dpi=dpi);plt.close()
if __name__=='__main__':
    H,K=big(force=True);print(len(shore.tiles),np.isnan(H[150:1050,200:2550]).mean())
    ov(2000,25500,1500,10500,'ov.png',cont=False)
