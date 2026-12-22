import sys;sys.path[:0]=['/home/claude/shin','/home/claude/yk','/home/claude/road']
from map1 import ll
import numpy as np
from scipy.interpolate import splprep,splev
OUT=[(137.594,34.690),(137.572,34.697),(137.552,34.712),(137.545,34.735),(137.553,34.755),(137.560,34.768),(137.552,34.778),(137.563,34.784),(137.585,34.780),(137.600,34.786),(137.618,34.792),(137.640,34.800),(137.655,34.803),(137.657,34.793),(137.640,34.785),(137.622,34.777),(137.612,34.765),(137.608,34.748),(137.618,34.735),(137.632,34.742),(137.642,34.738),(137.636,34.722),(137.622,34.708),(137.608,34.695)]
INO=[(137.556,34.788),(137.543,34.794),(137.540,34.806),(137.551,34.812),(137.563,34.806),(137.566,34.795)]
def sm(P,n=160):
    P=np.array([ll(*p) for p in P]);P=np.r_[P,P[:1]];t,_=splprep(P.T,s=0,per=1);return np.array(splev(np.linspace(0,1,n,endpoint=False),t)).T
if __name__=='__main__':
    import ov as O,sgen as SG;H=np.load('/home/claude/shin/H10b.npz')['H'];O.big=lambda:(H,0)
    a,b=sm(OUT),sm(INO,60);m=np.array([ll(137.600,34.692),ll(137.602,34.664)]);print(a.min(0),a.max(0),b.min(0),b.max(0),m)
    c=lambda p:np.r_[p,p[:1]]
    O.ov(12000,13400,2650,4000,'l.png',w=15,dpi=62,step=100,lines=[(SG.l,'b-'),(c(a),'c-'),(c(b),'c-'),(m,'c-')])
