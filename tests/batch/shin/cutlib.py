# 線路をふさぐ地形（坑口をふさぐ壁・こぶ）を、車両の通る箱の形に切り取る。当たり判定も作り直す
import sys;sys.path[:0]=['/home/claude/yk','/home/claude/models']
from ray import *;import geo,struct
from scipy.spatial import cKDTree
out='/home/claude/out4'
def G_(C): return ((C[:,1]>C[:,0]+5)&(C[:,1]>C[:,2]+8))|((C[:,0]>C[:,2]+25)&(C[:,0]<185))   # 地形の色だけ（トンネルの内張り・床版は切らない）
def clip(poly,n,c,keep):
    r=[];D=[float(np.dot(n,p)-c)*keep for p in poly]
    for i in range(len(poly)):
        a,b,x,y=poly[i],poly[(i+1)%len(poly)],D[i],D[(i+1)%len(poly)]
        if x>=0: r.append(a)
        if (x>0 and y<0) or (x<0 and y>0): r.append(a+(b-a)*x/(x-y))
    return r
def subtract(t,PL):
    res=[];cur=[t[0],t[1],t[2]]
    for n,c in PL:   # 内側：n・p−c ≥ 0
        o=clip(cur,n,c,-1);cur=clip(cur,n,c,1)
        if len(o)>=3: res.append(o)
        if len(cur)<3: return None if len(res)==0 else res
    return res
