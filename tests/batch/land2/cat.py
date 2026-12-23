import sys,importlib.util as u;sys.path[:0]=['/home/claude/land2','/home/claude/port','/home/claude/town','/home/claude/insp'];A=sys.argv[1:];sys.argv=['x']
import numpy as np,cv2,lm;sp=u.spec_from_file_location('ct','/home/claude/insp/cat.py');C=u.module_from_spec(sp);sp.loader.exec_module(C)
from kit import L
N=list(lm.B_) if not A else A
for q in range(0,len(N),8):
    I=[]
    for n in N[q:q+8]:
        l=L();o=lm.B_[n][0](l,np.random.default_rng(900+list(lm.B_).index(n)))
        if o.get('heli'): lm.heliport(l,*o['heli'])
        T=np.array(l.V.P);im=C.draw(T,np.array(l.V.C)[:,::-1],210,24,560);cv2.putText(im,lm.B_[n][1],(6,18),0,.6,(0,0,180),1);I.append(im)
    while len(I)%4: I.append(np.full_like(I[0],255))
    cv2.imwrite(f'/tmp/lm{q//8}.png',np.vstack([np.hstack(I[i:i+4]) for i in range(0,len(I),4)]))
