import sys;sys.path.insert(0,'/home/claude/cargo');from spots import *;import collections
# 名前: 床の高さ, 探す範囲(x0,x1,z0,z1), 向き, 寄せたい点（岸壁・クレーンの近く）
from math import sqrt
P={'nhyoko':('横浜港',(22780,23080,3480,3790),None),'nhngy':('名古屋港',(9640,9900,5570,5870),None),'nhshmz':('清水港',(17090,17360,3090,3390),None),'nhkobe':('神戸港',(2270,2490,5830,6130),None),'nhosaka':('大阪港',(3000,3230,5680,5990),None)}
R={}
for k,(nm,b,_) in P.items():
    T,_,N=topv.scene(O,*b);m=np.array([not re.search('wire|_cat_',x) for x in N]);T=T[m];F=phys(*b);G=L.Grid(T,(b[0],b[2],b[1],b[3]));GP=L.Grid(F,(b[0],b[2],b[1],b[3]))
    # 床の高さ：当たりのある面でいちばん広い高さ
    q=np.stack(np.meshgrid(np.arange(b[0]+3,b[1],1.5),np.arange(b[2]+3,b[3],1.5)),-1).reshape(-1,2);h=GP.tops(q,8.);v,c=np.unique(np.round(h[np.isfinite(h)&(h>2)],2),return_counts=True);o=np.argsort(-c)[:3];print(nm,[(float(v[i]),int(c[i])) for i in o])
    # 港の向き：ドックの edit_area
    a=[A for A in AR if k in A[0]][0];ax0=a[3][2][[0,2]];ax0=ax0/np.hypot(*ax0);dock=np.array([a[1],a[2]])
    R[k]=dict(name=nm,S=[float(v[i]) for i in o],dock=dock.tolist(),ax=ax0.tolist(),b=b);A={}
    S=R[k]['S'][0];best=[]
    def cl(c,ax): return not ok(T,F,G,GP,c,ax,S,[])
    memo={}
    for ax in(ax0,np.array([-ax0[1],ax0[0]])):
        n=np.array([-ax[1],ax[0]]);r=np.arange(-190,190,5.);g=np.array([dock+ax*i+n*j for i in r for j in r]);g=g[(g[:,0]>b[0]+25)&(g[:,0]<b[1]-25)&(g[:,1]>b[2]+25)&(g[:,1]<b[3]-25)];g=g[np.argsort(np.hypot(*(g-dock).T))]
        for c in g:
            Q=[c+ax*i*13.+n*j*7.5 for i in(-.5,.5) for j in(-1.5,-.5,.5,1.5)];ring=[c+ax*i+n*j for i in(-19,0,19) for j in(-19,-15,15,19)]
            h=GP.tops(np.array(Q+ring),S+.5)
            if not (np.abs(h-S)<.06).all(): continue
            h=G.tops(np.array(Q+ring),S+4)
            if not (np.abs(h-S)<.08).all(): continue
            if all(cl(q,ax) for q in Q): best.append((float(np.hypot(*(c-dock))),c.tolist(),ax.tolist(),[list(map(float,q)) for q in Q]))
    best.sort();print('  候補',len(best),[(round(x[0]),np.round(x[1]).tolist(),np.round(x[2],2).tolist()) for x in best[::max(1,len(best)//8)]][:9]);R[k]['blocks']=best
json.dump(R,open('port_free2.json','w'))
