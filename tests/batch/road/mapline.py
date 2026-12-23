# ゲーム内の地図に東名と一般道の線を足す（等高線の層に、道路の線を重ねる）。 python3 mapline.py <out>
import sys,os,struct;O=sys.argv[1].rstrip('/');sys.argv=['x'];sys.path[:0]=['/home/claude/road','/home/claude/shin']
import numpy as np;from shot import E,RO,RM,LO
from dem import center
L=[]
for p,vs,st in [(E,(-6.5,6.5),14.)]+[(r,(0,),12.) for r in RO]+[(r,(-6.5,6.5) if r.kind=='exp' else (0,),12.) for r in RM]+[(LO,(0,),10.)]:
    for v in vs:
        q=np.linspace(0,p.L,max(2,int(p.L/st)+1));P=p.at(q,v)
        for a,b in zip(P[:-1],P[1:]): L.append((a,b))
T={}
for a,b in L:
    m=(a+b)/2;k=(2+int(m[0]//1000),3+int(m[1]//1000));T.setdefault(k,[]).append((a,b))
n=0
for (X,Y),S in T.items():
    f=f'{O}/data/tiles/arid_island_{X}_{Y}_map_geometry.bin'
    if not os.path.exists(f): print('地図なし',X,Y);continue
    b=open(f,'rb').read();o=0
    for k in range(11): nv=struct.unpack_from('<H',b,o)[0];o+=2+nv*12;ni=struct.unpack_from('<H',b,o)[0];o+=2+ni*2
    nv=struct.unpack_from('<H',b,o)[0];c=np.array(center(X,Y));Q=[]
    for p,q in S:
        p,q=p-c,q-c;t=q-p;l=np.hypot(*t);u=np.array([-t[1],t[0]])/max(l,1e-6)*2.2
        for (x,z),w,v in((p-u,0,1),(p+u,0,0),(q+u,l,0),(q-u,l,1)): Q.append((x,0,z,w,v))
    Q=Q[:max(0,(65532-nv)//4*4)];e=o+2+nv*20;b2=b[:o]+struct.pack('<H',nv+len(Q))+b[o+2:e]+np.array(Q,'<f4').tobytes()+b[e:];open(f,'wb').write(b2);n+=1
print('道路の線を入れた地図',n)
