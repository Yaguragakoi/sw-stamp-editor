# 一般道：駅前 → IC（実際の道をなんとなくなぞる）
from fin import *
from pl import TM
EX_=json.load(open('/home/claude/coast2/exits.json'))+json.load(open('/home/claude/shin/exits_shin.json'))
# 本線と IC の区域をふさぐ
cl=cost('loc');BLK=np.zeros_like(BL)
def mark(M,P,r):
    for p in np.atleast_2d(P):
        j,i=idx(p);k=int(r/10);M[max(0,j-k):j+k+1,max(0,i-k):i+k+1]=1
q=np.arange(0,E.L,6.);EXC=np.zeros_like(BL);mark(EXC,E.at(q),12)
STUB={}
for c in IC:
    us=np.arange(-275,276,9);mark(BLK,np.concatenate([E.at(c['q']+us,np.full(len(us),v)) for v in range(-44,45,8)]),8)
ROADS=[];JT=[]
def roadcells(r,w=9):
    M=np.zeros_like(BL);mark(M,r.at(np.arange(0,r.L,6.)),w);return M
RC=np.zeros_like(BL);RC2=np.zeros_like(BL)
def allow(c,p,r=1):
    j,i=idx(p);c[j-r:j+r+1,i-r:i+r+1]=np.where(c[j-r:j+r+1,i-r:i+r+1]<0,3,c[j-r:j+r+1,i-r:i+r+1])
def ways(l): return [ll(*p) for p in l]
def route(name,starts,W,target):
    """starts:[(点, 向き, 高さ, 直線の長さ)]。target：('ic',IC名) / ('end',0か1) / ('join',道の名前の一覧 or None)"""
    W=ways(W);best_yp=[None]
    def search(RCX):
        c=cl.copy();c=np.where(EXC,np.where(c<0,c,c+26),c);c[BLK]=-1;c[RCX]=-1;best=None
        if target[0]=='ic':
            k=next(i for i in IC if i['n']==target[1]);T=[]
            for sd in(1,-1):
                a=E.at(k['q'],sd*112.);
                if c[idx(a)]>0 or True: allow(c,a,1);[allow(c,E.at(k['q'],sd*v),0) for v in(100.,106.)];T.append((a,[E.at(k['q'],sd*60.),E.at(k['q'],-sd*42.)],None,k,sd))
        elif target[0]=='end':
            z=0. if target[1]==0 else E.L;t=E.t[0] if z==0 else -E.t[-1];p=E.at(z);a=p-t*40;allow(c,a,1);allow(c,p-t*28,1);T=[(a,[p],None,None,0)]
        elif target[0]=='plaza':
            T=[]
            for p_,d_,y_,s_ in plaza(target[1]):
                if any(np.hypot(*(r.l[0]-p_))<6 or np.hypot(*(r.l[-1]-p_))<6 for r in ROADS): continue
                a=p_+d_*36;allow(c,a,1);[allow(c,p_+d_*u,1) for u in(12,24)];T.append((a,[p_],None,None,0));best_yp[0]=y_
        else:
            T=[]
            for gr_ in(.04,.065,.3):
             if T: break
             for r in ROADS:
                if target[1] and r.name not in target[1]: continue
                for q in np.arange(25,r.L-(112 if r.ic else 25),12.):
                    if abs(float(r.h(q+7)-r.h(q-7)))/14>gr_: continue
                    if any(a-28<q<b+28 for a,b,*_ in r.xr) or any(abs(q-g[0])<34 for g in r.gap) or np.abs(r.h(np.array([q-12,q,q+12]))-G(r.at(np.array([q-12,q,q+12])))).max()>(4.5 if not target[2:] else target[2]) or any(a-12<q<b+12 for a,b,_ in r.tun): continue
                    for sd in(1,-1):
                        a=r.at(q,sd*36.);
                        if cl[idx(a)]>0 and c[idx(a)]>0 and abs(float(gsm[idx(a)])-float(gsm[idx(r.at(q))]))<3.5: T.append((a,[r.at(q)],(r,q,sd),None,0))
        if not T: raise Exception(name+' 行き先なし')
        for S0 in starts:
            p,d,y,st=S0;p=np.array(p);d=np.array(d)/np.hypot(*d);a=p+d*st
            cc=c.copy()
            for u in np.arange(0,st+12,8): allow(cc,p+d*u,1)
            if cc[idx(a)]<0: continue
            try:
                P=[];v=0;cur=tuple(a)
                for w in W:
                    w=snap(w,cc,18)
                    if w is None: continue
                    qh,k=segg(cc,cur,[idx(w)]);P+=qh if not P else qh[1:];v+=k;cur=w
                qh,k=segg(cc,cur,[idx(t[0]) for t in T]);P+=qh if not P else qh[1:];v+=k
            except Exception as e: continue
            j=min(range(len(T)),key=lambda i:np.hypot(*(np.array(P[-1])-T[i][0])));
            if best is None or v<best[0]: best=(v,S0,P,T[j])
        return best
    b1=search(RC);best=b1
    try:
        b2=search(RC2)
        if b2 is not None and (b1 is None or b2[0]<b1[0]*1.35+25): best=b2
    except Exception: pass
    if best is None: raise Exception(name+' 道がない')
    v,(p,d,y,st),P,T=best;d=np.array(d)/np.hypot(*d);I=dp(P,9.);X=[np.array(p),np.array(p)+d*st]+[x for x in I[1:-1] if np.hypot(*(x-(np.array(p)+d*st)))>32 and np.hypot(*(x-T[0]))>34]+[np.array(T[0])]+[np.array(x) for x in T[1]]
    l,R=curve(X,75.,4.);r=Path(l,name,WL,'loc');r.y0=y;r.ic=T[3]['n'] if T[3] else None;r.join=T[2];r.end=target[1] if target[0]=='end' else None;r.y1=best_yp[0] if target[0]=='plaza' else None;r.xr=railx(r,2.0,'c');r.cost=v;r.Rmin=min(R) if R else 999
    if T[3]: T[3]['road']=r;T[3]['sd']=T[4];r.icq=T[3]['q']
    finalize(r);ROADS.append(r);RC[:]=RC|roadcells(r,9);RC2[:]=RC2|roadcells(r,20)
    # つなぐ先に選べるよう、すぐ脇だけ通れるようにするのは T の点（30 m 脇）で足りる
    print(name,'長さ',round(r.L),'最小R',round(r.R),'踏切',len(r.xr),'新幹線',len(railx(r,3,'s')),'→',r.ic or (T[2][0].name if T[2] else '本線の端'),flush=True);return r
def plaza(n): 
    p=PZ[n];c,d,o=map(np.array,(p['c'],p['d'],p['o']));return [(c+d*s*p['b']+o*26.0,d*s,p['T'],24.) for s in(1,-1)]
def exit_(n):
    r=[]
    for e in EX_:
        if e['name']!=n: continue
        p=np.array([e['p'][0],e['p'][2]]);o=np.array(e['o']);r.append((p+o*4.5,o,e['p'][1],18.))
        for a in(.6,-.6,1.1,-1.1): r.append((p+o*4.5,np.array([o[0]*math.cos(a)-o[1]*math.sin(a),o[0]*math.sin(a)+o[1]*math.cos(a)]),e['p'][1],18.))
    return r
JOB=[('国道246号','東京',[(139.728,35.672),(139.70,35.658),(139.665,35.643)],('end',0)),('首都高連絡','東京新幹線',[],('join',None)),
 ('保土ヶ谷バイパス','横浜',[(139.595,35.452),(139.535,35.475)],('ic','横浜町田')),('環状2号','新横浜',[],('join',None)),
 ('横浜新道','大船',[(139.535,35.40)],('join',None)),('県道21号','鎌倉',[],('join',None)),('国道134号','逗子',[],('join',None)),('国道16号','横須賀',[],('join',None)),('久里浜街道','久里浜',[],('join',None)),
 ('国道255号','小田原',[],('ic','大井松田')),('国道135号 熱海','熱海',[],('join',None)),('国道135号 網代','網代',[],('join',['国道135号 熱海','国道135号 熱海','国道135号 網代','国道135号 伊東'],9.)),('国道135号 伊東','伊東',[],('join',['国道135号 網代','国道135号 熱海','国道135号 網代','国道135号 伊東'],9.)),('国道135号 伊豆高原','伊豆高原',[],('join',['国道135号 伊東','国道135号 熱海','国道135号 網代','国道135号 伊東'],9.)),('国道135号 熱川','伊豆熱川',[],('join',None,9.)),('国道135号 稲取','伊豆稲取',[],('join',None,9.)),('国道135号 河津','河津',[],('join',None,9.)),('国道135号 下田','伊豆急下田',[],('join',None,9.)),
 ('国道246号 沼津','沼津',[],('ic','沼津')),('国道150号','静岡',[],('ic','静岡')),('駅南通り','静岡新幹線',[],('plaza','静岡')),
 ('国道152号','浜松',[],('ic','浜松')),('国道151号','豊橋',[(137.40,34.81)],('ic','豊川')),
 ('東山通','名古屋',[(136.93,35.17)],('ic','名古屋')),('桜通','名古屋新幹線',[],('join',None)),
 ('国道22号','岐阜',[],('ic','岐阜羽島')),('国道21号','米原',[],('ic','米原')),('国道1号 京都','京都',[],('ic','京都南')),('八条通','京都新幹線',[],('join',None)),
 ('新御堂筋','大阪',[],('ic','豊中')),('国道423号','新大阪',[],('join',None))]
if __name__=='__main__':
    for n,s,w,t in JOB:
        try: route(n,plaza(s) if s in PZ else exit_(s),w,t)
        except Exception as e: print('×',n,s,e,flush=True)
    pickle.dump((E,IC,ROADS),open('net0.pkl','wb'));print('一般道 計',round(sum(r.L for r in ROADS)))
    from view import view
    view([(E.l,'m-')]+[(r.l,'k-') for r in ROADS],H,{r.name:tuple(r.at(r.L/2)) for r in ROADS})
