# 中央線・西線・篠ノ井線をエディタの drawTrack の仕事に直す
import sys,io,contextlib;sys.path[:0]=['/home/claude/chuo']
with contextlib.redirect_stdout(io.StringIO()): from lines import *
from dem import center
import json
P_,W_=pickle.load(open('/home/claude/chuo/lines.pkl','rb'));HAVE=set(shore.tiles)|{tuple(map(int,k.split('_'))) for k in open('/home/claude/inland.txt').read().split()}
tile=lambda p:(2+int(p[0]//1000),3+int(p[1]//1000))
def kap(p): return np.abs(np.gradient(np.unwrap(np.arctan2(p.t[:,1],p.t[:,0])),p.d))
for p in(P_,W_): p.k=kap(p)
def ramp(a,b,h0,h1):
    def f(q): u=min(1,max(0,(q-a)/(b-a)));v=2*u*u if u<.5 else 1-2*(1-u)**2;return h0+(h1-h0)*v
    return f
def pts(p,a,b,off,o,wid=None,dense=(),sgn=1):
    q=[a]
    while q[-1]<b-1e-6:
        c=q[-1];s=14 if max(np.interp(c+e,p.d,p.k) for e in(0,8,16))>1/600 else 24
        if max(np.interp(c+e,p.d,p.k) for e in(0,6))>1/130: s=9
        if any(u-1<=c<v-1 for u,v in dense): s=7
        n=min(b,c+s)
        for u,v in dense:
            if c<u<n: n=u
        q.append(n)
    if len(q)>2 and q[-1]-q[-2]<5: q.pop(-2)
    r=[]
    for c in q:
        v=off(c) if callable(off) else off;x=p.at(c,v);e=[round(float(x[0]-o[0]),2),round(float(x[1]-o[1]),2),round(float(p.h(c))-.5,2),'ground']
        if wid: e.append([round(float(k),2) for k in wid(c)])
        r.append(e)
    return r
def tls(p,a,b,pad=70):
    s=set()
    for q in np.arange(a,b+1,20):
        for v in(-pad,0,pad): s.add(tile(p.at(q,v)))
    return s&HAVE
def cuts(p,a,b,avoid=(),mx=850):
    D=p.y-p.e;D2=p.y-p.g;n=int(np.ceil((b-a)/mx));r=[a];T=np.linspace(a,b,n+1)[1:-1]
    for t in T:
        best=None
        for q in np.arange(max(r[-1]+200,t-900),min(b-150,t+900),10):
            if any(u-25<q<v+25 for u,v in avoid): continue
            kq=p.k[(p.d>q-48)&(p.d<q+48)].max()
            if kq>1/420: continue
            for w in(90,60,35):
                m=(p.d>q-w)&(p.d<q+w)
                if D[m].min()>-.4 and D2[m].max()<14: s=abs(q-t)+(90-w)*3+(250 if kq>1/1200 else 0)+(0 if D[m].min()>3.6 else 40);best=min(best,(s,q)) if best else (s,q);break
        if best is None: print('区切りなし',p.name,round(t));continue
        r.append(float(best[1]))
    return r+[b]
# 駅の平らな床を広げる量、側線
SD={}   # 名前: (路線, 側線の始まり, 終わり, 符号)
A=P_.ST;B=W_.ST
SD['甲府']=(P_,A['甲府'][0]-188,A['甲府'][0]-18,1);SD['長野']=(P_,A['長野'][0]-200,A['長野'][0]-18,1);SD['中津川']=(W_,B['中津川'][1]+8,B['中津川'][1]+175,1)
def wide(p):
    def f(q):
        l=r=0
        for n,(a,b) in p.ST.items():
            w=min(1,max(0,(q-a+22)/16))*min(1,max(0,(b+22-q)/16));w0=4.4
            l=max(l,w*w0);r=max(r,w*w0)
        for n,(g,a,b,s) in SD.items():
            if g is not p: continue
            w=min(1,max(0,(q-a)/40))*min(1,max(0,(b+14-q)/12))*7
            if s>0: l=max(l,w)
            else: r=max(r,w)
        if p is P_:   # 塩尻：西線の線路と島ホーム
            a,b=A['塩尻'];w=min(1,max(0,(q-a+60)/30))*min(1,max(0,(b+112-q)/40));l=max(l,w*20)
        return l,r
    return f
def jobs():
    J=[]
    for p in(P_,W_):
        a0,b0=(46.,p.L) if p is P_ else (B['塩尻W'][1]+30,p.L-62.);av=[(a-10,b+10) for a,b in p.ST.values()]+[(a-5,b+16) for g,a,b,_ in SD.values() if g is p]
        if p is P_: av.append((A['塩尻'][0]-60,A['塩尻'][1]+115))
        e=cuts(p,a0,b0,av)
        J+=[(p,u,v) for u,v in zip(e[:-1],e[1:])]
    return J
def openop(T,c): return [dict(op='openTile',name=f'arid_island_{c[0]}_{c[1]}',discard=True)]+([dict(op='addNeighbor',tiles=[[x-c[0],y-c[1]] for x,y in sorted(T) if (x,y)!=c])] if len(T)>1 else [])
if __name__=='__main__':
    J=jobs();
    for p,a,b in J: print(p.name,round(a),round(b),'区切りの高さ',round(float(p.h(b)-np.interp(b,p.d,p.g)),1),sorted(tls(p,a-30,b+30)))
    O=[]
    for p,a,b in J:
        T=tls(p,a-30,b+30);c=tile(p.at((a+b)/2));C=center(*c);wd=wide(p);dn=[]
        for x,y in p.ST.values(): dn+=[(x-22,x-6),(y+6,y+22)]
        dn=[(u,v) for u,v in dn if u>a+2 and v<b-2]
        O.append((p.name,a,b,openop(T,c)+[dict(op='drawTrack',points=pts(p,a,b,0,C,wd,dn),snap='none',double=5,allowConflict=True,autoBridge=3,note=f'{p.name} {a:.0f}-{b:.0f}',max=500),dict(op='save',to='mod',max=120)]))
    pickle.dump(O,open('/home/claude/chuo/ops.pkl','wb'))
    json.dump(O[0][3],open('/tmp/c0.json','w'))
