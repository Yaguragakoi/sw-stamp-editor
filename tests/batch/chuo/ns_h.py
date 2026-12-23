import sys;sys.path[:0]=['/home/claude/shin','/home/claude/yk']
from base import *
H,K=big(out='/home/claude/out4_r1/',f='/home/claude/chuo/H5.npz',force=True);np.save('/home/claude/chuo/H5.npy',H);print(np.isnan(H[600:1000,2100:2700]).mean())
