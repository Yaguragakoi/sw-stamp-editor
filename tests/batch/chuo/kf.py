from ops import *
for n,p in (('甲府',P_),('長野',P_),('中津川',W_)):
    a,b=p.ST[n];print(n,a,b,p.L,[(int(q-a),round(float(p.h(q)),1),round(float(np.interp(q,p.d,p.g)),1),int(min(9999,1/max(1e-6,np.interp(q,p.d,p.k))))) for q in np.arange(a-240,b+241,40) if 0<=q<=p.L])
