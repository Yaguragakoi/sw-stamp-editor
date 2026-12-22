from net import *
from view import view
P,I,l,pts=pickle.load(open('exp0.pkl','rb'))
J=dp(P,38.);print([(int(a),int(b)) for a,b in J])
l,R=curve(J,700.);print(sorted(round(r) for r in R)[:20]);view([(l,'m-')],H,{n+'I':p for n,p in pts if p})
