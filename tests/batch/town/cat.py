# 部品の見本を海の上に並べて撮る
import sys,os,json,re,shutil
import numpy as np
from kit import *;import land,kit
sys.path[:0]=['/home/claude/shin','/home/claude/coast2'];from merge import merge
from shots import make
r=np.random.default_rng(5);IT=[(k,v) for k,v in list(land.LM.items())+[('道の駅',land.mich),('横浜2',land.renga_soko)]]
IT2=[(n,getattr(kit,n)) for n in 'house house house house machiya machiya shop shop shop zak zak zak office office office office mansion mansion konbini gas parking park shrine hospital school'.split()]
T=(18,4);O=((T[0]-2)*1000+500,(T[1]-3)*1000+500);V=geo.Soup();P=geo.Soup();LT=[];S=[]
def row(items,x0,z0,W,rows,dz,tag):
    x=x0;z=z0;k=0
    for n,f in items:
        l=L();b=f(l,r)
        if x+b[0]+b[1]>W: x=x0;z+=dz
        l.place((x+b[0]-0,z),(0,1),20,V,P,LT);S.append((n,x+b[0],z,b));x+=b[0]+b[1]+5
row(IT,-480,-480,470,0,62,'a');row(IT2,-480,-480+62*5,470,0,60,'b')
o='/home/claude/out_cat';shutil.rmtree(o,ignore_errors=True);os.makedirs(o+'/meshes/sw_town');os.makedirs(o+'/data/tiles')
fs=geo.write_meshes(V,o+'/meshes/sw_town/cat');t=f'arid_island_{T[0]}_{T[1]}'
src=next(b+f'/data/tiles/{t}.xml' for b in('/home/claude/out4','/home/claude/mod','/home/claude/rom') if os.path.exists(b+f'/data/tiles/{t}.xml'));s=merge(open(src).read(),dict(meshes=[f'\t\t<mesh id="swx_c{i}" file_name="meshes/sw_town/{os.path.basename(f)}">\n\t\t\t<transform/>\n\t\t</mesh>' for i,f in enumerate(fs)]),'swx');open(o+f'/data/tiles/{t}.xml','w').write(s)
Q=[]
for i in range(0,len(S),4):
    g=S[i:i+4];a=min(q[1]-q[3][0] for q in g if abs(q[2]-g[0][2])<1);b=max(q[1]+q[3][1] for q in g if abs(q[2]-g[0][2])<1);c=(a+b)/2;w=max(40,(b-a));z=g[0][2];Q.append((f'c{i//4}',(O[0]+c+w*.25,20+w*.42,O[1]+z-w*.75),(O[0]+c,24,O[1]+z+12)))
make(Q,nb=False);print(len(Q))
