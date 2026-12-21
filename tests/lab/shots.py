# 使い方：python3 tests/lab/shots.py <run の出力> <出力 png> 名前:cx,cy,cz,tx,ty,tz ...
import sys,subprocess,os
from PIL import Image,ImageDraw,ImageFont
d,o=sys.argv[1:3];S=[];W,H=640,400
R=os.environ.get('RENDER','/tmp/render')
for a in sys.argv[3:]:
    n,v=a.split(':');v=v.split(',');p=f'/tmp/_s.ppm';subprocess.run([R,f'{d}/{n}.bin',p,str(W),str(H),'60',*v],check=True);im=Image.open(p).convert('RGB');ImageDraw.Draw(im).text((6,4),n,fill=(0,0,0));S.append(im)
c=3;r=-(-len(S)//c);A=Image.new('RGB',(W*c,H*r),'white')
for i,s in enumerate(S):A.paste(s,((i%c)*W,(i//c)*H))
A.save(o)
