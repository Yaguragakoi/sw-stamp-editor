from st import *;import ov as O
d=np.load('/home/claude/chuo/H.npz');O.big=lambda:(d['H'],d['K'])
import pickle
try:
    sys.path.insert(0,'/home/claude/road');import fin
    Er=pickle.load(open('/home/claude/road/net.pkl','rb'));RL=[(p.at(np.arange(0,p.L,8.)),'k-') for p in [Er[0]]]
except Exception as e: print(e);RL=[]
O.big=lambda:(d['H'],d['K'])
S=O.rails('/home/claude/out4/');np.save('/home/claude/chuo/S.npy',S)
Lm=[(A(E),'m-'),(A(W),'m-'),(A(N),'m-'),(A(X),'c-')]+RL
P={k:ll(*v) for D in(E,W,N,X) for k,v in D.items()}
O.ov(17000,24500,4500,10000,'e.png',w=27,dpi=60,lines=Lm,pts=P,S=S);O.ov(9500,18500,6000,12800,'w.png',w=26,dpi=60,lines=Lm,pts=P,S=S)
O.ov(16000,19200,8500,12800,'n.png',w=17,dpi=62,step=200,lines=Lm,pts=P,S=S)
