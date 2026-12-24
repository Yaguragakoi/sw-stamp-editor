import sys;sys.path[:0]=['/home/claude/shin','/home/claude/yk','/home/claude/models'];_a=sys.argv;sys.argv=['x']
import numpy as np,sgen;from scipy.spatial import cKDTree
sys.argv=_a;K=cKDTree(np.asarray(sgen.ALLL));Y=np.asarray(sgen.ALLY)
def on(p): d,i=K.query([p[0],p[2]]);return d<17 and abs(Y[i]-p[1])<2.5
