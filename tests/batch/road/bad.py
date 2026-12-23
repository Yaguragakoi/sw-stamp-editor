import sys;sys.argv=['x']
import pickle,numpy as np
from fin import *
XP,IC,RO=pickle.load(open('net0.pkl','rb'))
for r in RO:
    # 端・合流・踏切の高さが守れているか
    P=[]
    if r.y0 is not None: P.append((0,r.y0,'始'))
    if getattr(r,'y1',None) is not None: P.append((r.L,r.y1,'終'))
    if r.join: P.append((r.L-4,float(r.join[0].h(r.jq)),'合流 '+r.join[0].name))
    if getattr(r,'join0',None): P.append((4,float(r.join0[0].h(r.jq0)),'分岐 '+r.join0[0].name))
    for a,b,y in r.xr: P.append(((a+b)/2,y-.025,'踏切'))
    e=r.env();lo=e-r.y
    for q,y,n in P:
        if abs(float(r.h(q))-y)>.06: print(r.name,round(r.L),n,'q',round(q),'差',round(float(r.h(q))-y,2),np.round(r.at(q)))
    m=(lo>.25)&(np.array([not any(a<=q<=b for a,b,_ in r.tun) for q in r.d]))
    if m.any(): k=np.where(m)[0];print('  地面より低い',r.name,[(round(r.d[g[0]]),round(r.d[g[-1]]),round(lo[g].max(),2)) for g in np.split(k,np.where(np.diff(k)>1)[0]+1)][:8])
