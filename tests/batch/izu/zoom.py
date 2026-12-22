import sys;sys.path.insert(0,'/home/claude/yk')
from align import *
def zoom(T,x0,x1,z0,z1,out,lines=[],w=12,dpi=75,lv=None):
    f,a=plt.subplots(figsize=(w,w*(z1-z0)/(x1-x0)*.97+.3))
    xs=np.arange(x0,x1,2.5);zs=np.arange(z0,z1,2.5);X,Z=np.meshgrid(xs,zs);h=T.h(X,Z)
    a.imshow(matplotlib.colors.LightSource(315,45).shade(h,plt.cm.terrain,vert_exag=1.5,vmin=-60,vmax=160,dx=2.5,dy=2.5,blend_mode='soft'),origin='lower',extent=(x0,x1,z0,z1))
    c=a.contour(X,Z,h,lv or [0,5,10,15,20,25,30,35,40,50,60,70,80,100,120],colors='k',linewidths=.5);a.clabel(c,fontsize=7,fmt='%g')
    for k,(P,L,s) in R.items():
        for i,j in L:
            if i in P and j in P: a.plot([P[i][0],P[j][0]],[P[i][2],P[j][2]],'r-',lw=1.5)
    for n,(q,r) in ST.items():
        x,z=ll(q,r)
        if x0<x<x1 and z0<z<z1: a.plot(x,z,'bs',ms=6);a.text(x+6,z,n,color='b',fontsize=12)
    for l in lines:
        a.plot(l[:,0],l[:,1],'m-',lw=2)
    a.set_xlim(x0,x1);a.set_ylim(z0,z1);a.set_xticks(np.arange(x0,x1+1,50));a.set_yticks(np.arange(z0,z1+1,50));a.tick_params(labelsize=7,axis='x',rotation=90);a.grid(alpha=.35);plt.tight_layout();plt.savefig(out,dpi=dpi);plt.close()
IZ=Ter('/home/claude/yk/izu.npy',18200,700);MI=Ter('/home/claude/yk/miura.npy',21700,2500)
if __name__=='__main__':
    zoom(IZ,19400,19850,2150,3000,'z1.png',w=9)
    zoom(IZ,19150,19850,1400,2300,'z2.png',w=11)
    zoom(IZ,18350,19350,850,1550,'z3.png',w=16)
