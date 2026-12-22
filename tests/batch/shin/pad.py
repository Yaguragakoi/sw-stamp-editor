# 港・空港の舗装と建物の範囲（5 m 升）。森・家・道路が入らないように使う
import sys,re,glob,os;sys.path[:0]=['/home/claude/yk','/home/claude/shin'];import numpy as np,cv2
from ray import meshes,xform;import dem;from dem import center
ROM='/mnt/user-data/uploads/Stormworks/rom/'
OUT='/home/claude/out4';NX,NZ=5400,2600   # x −1000..26000、z −1000..12000
PAD=np.zeros((NZ,NX),np.uint8)
F={os.path.basename(f):f for b in('/home/claude/mod',OUT) for f in glob.glob(b+'/data/tiles/*.xml')}
for n,f in F.items():
    m=re.search(r'island_(\d+)_(\d+)\.xml',n)
    if not m: continue
    s=open(f,errors='replace').read()
    o=np.array(center(int(m[1]),int(m[2])))
    for p,t,c in meshes(OUT,s,'sw_port'):
        q=np.round((np.asarray(t,float)[:,:,[0,2]]+o+1000)/5*16).astype(np.int32)
        for a in q: cv2.fillConvexPoly(PAD,a,1,shift=4)
STK=np.zeros_like(PAD)
for n,f in F.items():
    m=re.search(r'island_(\d+)_(\d+)\.xml',n)
    if not m: continue
    s=open(f,errors='replace').read();o=np.array(center(int(m[1]),int(m[2])))
    for p,e in re.findall(r'<mesh [^>]*file_name="(meshes/[^"]*(?:runway|ultimate_base_(?:hangar|control|buildings|railings)|militaryhangar|multiplayer_\w+|control_tower)\.mesh)"[^>]*>\s*<transform([^>]*)/>',s):
        if 'door' in p or not os.path.exists(ROM+p): continue
        dem.M=ROM;t,c=dem.load(p);t=np.asarray(t,float)
        if '"' in e: M=xform(e);t=t@M[:3,:3]+M[3,:3]
        q=np.round((t[:,:,[0,2]]+o+1000)/5*16).astype(np.int32)
        for a in q: cv2.fillConvexPoly(STK,a,1,shift=4)
cv2.fillConvexPoly(STK,np.round((np.array([(1378,5285),(2578,5392),(2605,5205),(1402,5100)],float)+1000)/5).astype(np.int32),1)   # 関空の滑走路島
PAD|=STK;np.save('/home/claude/yk/pad.npy',PAD)
from scipy import ndimage as nd
Q=nd.binary_dilation(nd.binary_fill_holes(nd.binary_closing(PAD,iterations=8)),iterations=3);np.save('/home/claude/yk/padw.npy',Q);print(PAD.sum()*25,Q.sum()*25)
