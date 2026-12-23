# 宇都宮線・日光線（U）、高崎線〜信越（K）、長野→メインランドの橋（L）の仕事を作る。ops.py / sta.py の仕組みを使う
import sys,os;os.environ['HL']='/home/claude/chuo/H5.npy';sys.path[:0]=['/home/claude/chuo']
import sta;from sta import *;import pickle,json
NS=pickle.load(open('/home/claude/chuo/ns.pkl','rb'));U,K,L=NS['U'],NS['K'],NS['L']
for p in(U,K,L): p.k=kap(p)
EN,W_=P_,W_
SD.clear();a,b=U.ST['宇都宮'];SD['宇都宮']=(U,a-188,a-18,-1);a,b=K.ST['高崎'];SD['高崎']=(K,a-188,a-18,1)
UK=float(U.d[np.hypot(*(U.l-K.l[0]).T).argmin()])      # 高崎線の分かれる所
JE=float(EN.d[np.hypot(*(EN.l-K.l[-1]).T).argmin()])   # 篠ノ井線に入る所
XB=[U.ST['日光'][1]+2]
def lead(p,q0,q1,v0,v1): return lambda s:(lambda q:ramp(q0,q1,v0*s,v1*s)(q))
def plan():
    """(路線, 単独で引く区間[(a,b,横ずれ)], 複線の区間)"""
    J=[]
    for p,a0,b0 in((U,56.,U.L),(K,96.,K.L-96.),(L,30.,L.L)):
        av=[(a-10,b+10) for a,b in p.ST.values()]+[(a-5,b+16) for g,a,b,_ in SD.values() if g is p]
        if p is U: av.append((UK-20,UK+110))
        e=cuts(p,a0,b0,av);J+=[(p,u,v) for u,v in zip(e[:-1],e[1:])]
    return J
def build():
    R={}   # 名前: 仕事
    for i,(p,a,b) in enumerate(plan()):
        T=tls(p,a-30,b+30);c=tile(p.at((a+b)/2));C=center(*c);wd=wide(p);dn=[]
        for x,y in p.ST.values(): dn+=[(x-22,x-6),(y+6,y+22)]
        dn=[(u,v) for u,v in dn if u>a+2 and v<b-2]
        R[f'{p.name}{i:02d}']=openop(T,c)+[dict(op='drawTrack',points=pts(p,a,b,0,C,wd,dn),snap='none',double=5,allowConflict=True,autoBridge=3,note=f'{p.name} {a:.0f}-{b:.0f}',max=500),dict(op='save',to='mod',max=120)]
    def single(nm,p,a,b,f,snap):
        T=tls(p,a-20,b+20);c=tile(p.at((a+b)/2));C=center(*c)
        R[nm]=openop(T,c)+[one(p,a,b,(lambda q,s=s:s*f(q)),C,nm+(' 左' if s>0 else ' 右'),snap,[(a,b)]) for s in(1,-1)]+[dict(op='save',to='mod',max=120)]
    c25=lambda q:2.5
    dU=float(cKDTree(np.array([[24258,5446.],[24265,5438.]])).query(U.at(0.))[0]);U0=RAIL0()
    single('jU',U,0,56,ramp(4,52,U0,2.5),'ends')
    single('jK',K,0,96,c25,'ends');single('jKe',K,K.L-96,K.L,c25,'ends')
    single('jL',L,0,30,c25,'ends')
    return R
def RAIL0():
    """東京の留置線の先の、いまの線路の端までの横の距離"""
    from quality import graph
    A,G=graph('/home/claude/out4_pre');e=[i for i in G if len(G[i])==1];x=A[e][:,[0,2]];d=np.hypot(*(x-U.at(0.)).T);k=np.argsort(d)[:2];print('宇都宮線の始まり：線路の端',x[k].round(2).tolist(),A[e][k,1],d[k].round(2));return float(d[k].mean())
def stas():
    O={}
    for p in(U,K):
        for n,(a,b) in p.ST.items():
            sd=SD.get(n);key=n if n not in O else n+p.name
            v=NS['N' if p is K else 'T'];x=p.at((a+b)/2);t=p.at((a+b)/2+1)-x;j=np.hypot(*(v.l-x).T).argmin();w=v.l[j]-x;far=np.hypot(*w)>90;s_=1 if t[0]*w[1]-t[1]*w[0]>0 else -1
            # 新幹線と並ぶ駅は、駅舎を新幹線の反対側に置く（側線とは前後にずれているので重ならない）
            keep=dict(SD);SD.pop(n,None)
            if not far: SD[n]=(p,0,0,s_)
            C,s=sta.station(n,p,a,b);SD.clear();SD.update(keep);x_=[];wb=[]
            if sd:
                _,u,v_,g=sd;rr=ramp(u,u+58,2.5*g,9.*g);x_.append(one(p,u,v_,rr,C,'側線 '+n,'start',[(u,u+58)],terrain=False));q=v_-52;X=s.xy(q,9.*g);bx=s.xy(q,18.*g);ax=s.xy(q+5,9.*g);wb=[dict(op='placeWorkbench',x=bx[0],z=bx[1],rotY=round(math.degrees(math.atan2(ax[0]-X[0],ax[1]-X[1])),1),area=dict(type='rail',x=X[0],z=X[1]),max=300,note=n+' 留置線')]
            if n in('日光',):
                u=a-84;x_.append(one(p,u,u+60,ramp(u,u+60,2.5,-2.5),C,'渡り線 '+n,'ends',[(u,u+60)],terrain=False))
            O[key]=openop(tls(p,a-60,b+60),tile(p.at((a+b)/2)))+x_+pack(s.ops)+wb+[dict(op='fixBleed',max=160,opt=1),dict(op='save',to='mod',max=120)]
    return O
if __name__=='__main__':
    R=build();S=stas();sta.EXIT[:]=[e for e in sta.EXIT];print(sta.INFO)
    for k,v in {**R,**S}.items(): json.dump(v,open(f'/tmp/n_{k}.json','w'),ensure_ascii=False,default=float)
    json.dump([k for k in R],open('/tmp/nlist_r.json','w'));json.dump([k for k in S],open('/tmp/nlist_s.json','w'),ensure_ascii=False)
    json.dump(sta.EXIT,open('exits_n.json','w'),ensure_ascii=False)
    for p,a,b in plan(): print(p.name,round(a),round(b),end=' | ')
