# 一般道：駅前 → IC（実際の道をなんとなくなぞる）
from fin import *
from pl import TM
import izu
EX_=json.load(open('/home/claude/coast2/exits.json'))+json.load(open('/home/claude/shin/exits_shin.json'))
# 本線と IC の区域をふさぐ
cl=cost('loc');cl[RIV&(DC<12)]=-1   # 川の上の鉄橋の所では線路を横切らない（下も同じ高さも通れない）
BLK=np.zeros_like(BL)
def mark(M,P,r):
    for p in np.atleast_2d(P):
        j,i=idx(p);k=int(r/10);M[max(0,j-k):j+k+1,max(0,i-k):i+k+1]=1
EXC=np.zeros_like(BL)
for _x in XP: mark(EXC,_x.at(np.arange(0,_x.L,6.)),12)
STUB={}
for c in IC:
    us=np.arange(-275,276,9);mark(BLK,np.concatenate([XP[c['x']].at(c['q']+us,np.full(len(us),v)) for v in range(-44,45,8)]),8)
ROADS=[];JT=[];JOIN0={};PZS={}
def roadcells(r,w=9):
    M=np.zeros_like(BL);mark(M,r.at(np.arange(0,r.L,6.)),w);return M
RC=np.zeros_like(BL);RC2=np.zeros_like(BL)
def allow(c,p,r=1):
    j,i=idx(p);c[j-r:j+r+1,i-r:i+r+1]=np.where(c[j-r:j+r+1,i-r:i+r+1]<0,3,c[j-r:j+r+1,i-r:i+r+1])
def dens(X,st=4.):
    X=np.array([tuple(x) for x in X],float);X=X[np.r_[True,np.hypot(*np.diff(X,axis=0).T)>.3]];d=np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))];q=np.linspace(0,d[-1],max(3,int(round(d[-1]/st))+1));return np.c_[np.interp(q,d,X[:,0]),np.interp(q,d,X[:,1])]
def ways(l): return [np.array(p,float) if p[0]>1000 else ll(*p) for p in l]
def route(name,starts,W,target):
    """starts:[(点, 向き, 高さ, 直線の長さ)]。target：('ic',IC名) / ('end',0か1) / ('join',道の名前の一覧 or None)"""
    W=ways(W);best_yp=[None]
    def search(RCX):
        c=cl.copy();c=np.where(EXC,np.where(c<0,c,c+26),c);c[BLK]=-1;c[RCX]=-1;best=None
        if target[0]=='ic':
            k=next(i for i in IC if i['n']==target[1]);T=[];E=XP[k['x']]
            for sd in(1,-1):
                a=E.at(k['q'],sd*112.);
                if c[idx(a)]>0 or True: allow(c,a,1);[allow(c,E.at(k['q'],sd*v),0) for v in(100.,106.)];T.append((a,[E.at(k['q'],sd*60.),E.at(k['q'],-sd*52.)],None,k,sd))
        elif target[0] in('end','end2'):
            E=XP[target[0]=='end2']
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
                for q in np.arange(25,r.L-(122 if r.ic else 25),12.):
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
    l,R=curve(X,75.,4.);r=Path(l,name,WL,'loc');r.y0=y;r.join0=(JOIN0[name],) if name in JOIN0 else None;r.ic=T[3]['n'] if T[3] else None;r.join=T[2];r.xi=int(target[0]=='end2') if target[0] in('end','end2') else IC[[i['n'] for i in IC].index(r.ic)]['x'] if r.ic else 0;r.end=target[1] if target[0] in('end','end2') else None;r.y1=best_yp[0] if target[0]=='plaza' else None;r.xr=railx(r,2.0,'c');r.cost=v;r.Rmin=min(R) if R else 999
    if T[3]: T[3]['road']=r;T[3]['sd']=T[4];r.icq=T[3]['q']
    finalize(r);ROADS.append(r);RC[:]=RC|roadcells(r,9);RC2[:]=RC2|roadcells(r,20)
    # つなぐ先に選べるよう、すぐ脇だけ通れるようにするのは T の点（30 m 脇）で足りる
    print(name,'長さ',round(r.L),'最小R',round(r.R),'踏切',len(r.xr),'新幹線',len(railx(r,3,'s')),'→',r.ic or (T[2][0].name if T[2] else '本線の端'),flush=True);return r
def plaza(n): 
    p=PZ[n];c,d,o=map(np.array,(p['c'],p['d'],p['o']));return [(c+d*s*p['b']+o*27.2,d*s,p['T'],24.) for s in(1,-1)]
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
 ('#izu',None,None,None),
 ('国道246号 沼津','沼津',[],('ic','沼津')),('国道150号','静岡',[],('ic','静岡')),('駅南通り','静岡新幹線',[],('plaza','静岡')),
 ('国道152号','浜松',[],('ic','浜松')),('国道151号','豊橋',[(137.40,34.81)],('ic','豊川')),
 ('東山通','名古屋',[(136.93,35.17)],('ic','名古屋')),('桜通','名古屋新幹線',[],('join',None)),
 ('国道22号','岐阜',[],('ic','岐阜羽島')),('国道21号','米原',[],('ic','米原')),('国道1号 京都','京都',[],('ic','京都南')),('八条通','京都新幹線',[],('join',None)),
 ('新御堂筋','大阪',[],('ic','豊中')),('国道423号','新大阪',[],('join',None)),
 ('甲州街道','新宿',[],('end2',0)),('青梅街道','新宿',[],('join',['国道246号','首都高連絡'])),('国道16号 八王子','八王子',[],('ic','八王子')),('国道358号','甲府',[],('ic','甲府昭和')),('国道20号 韮崎','韮崎',[],('ic','韮崎')),
 ('国道19号','塩尻',[],('ic','伊那')),('国道19号 松本','松本',[],('join',['国道19号'])),('#chuo',None,None,None),('国道248号','多治見',[],('ic','多治見')),('#jct',None,None,None),
 # 北関東・信越：駅前どうしを国道でつなぐ
 ('国道17号','大宮',[],('join',['国道246号','首都高連絡','青梅街道','甲州街道'])),('国道4号','小山',[],('plaza','大宮')),('国道4号 宇都宮','宇都宮',[],('plaza','小山')),('日光街道','日光',[(25380,10090)],('plaza','宇都宮')),
 ('国道17号 熊谷','熊谷',[],('join',['国道17号','国道4号'])),('国道17号 高崎','高崎',[],('plaza','熊谷')),('国道18号 安中','安中',[],('plaza','高崎')),('国道18号 碓氷','軽井沢',[],('plaza','安中')),('国道18号 小諸','小諸',[],('plaza','軽井沢')),('国道18号 屋代','屋代',[],('plaza','小諸')),('国道18号 長野','屋代',[],('join',['国道19号 長野'])),
 ('例幣使街道','鹿沼',[],('join',['日光街道'])),('大宮西通り','大宮新幹線',[],('join',None)),('小山西通り','小山新幹線',[],('join',None)),('宇都宮西通り','宇都宮新幹線',[],('join',None)),('高崎東通り','高崎新幹線',[],('join',None)),('軽井沢北通り','軽井沢新幹線',[],('join',None)),('上田通り','上田新幹線',[],('join',None)),('長野西通り','長野新幹線',[(18745,12490),(18850,12400)],('join',['国道19号 長野','国道18号 長野']))]
if __name__=='__main__':
    import sys as _s
    ONLY=_s.argv[1].split(',') if len(_s.argv)>1 else None
    for n,s,w,t in JOB:
        if ONLY and n not in ONLY: continue
        if n=='#izu': PZS['沼津']=max((0,1),key=lambda k:plaza('沼津')[k][0][0]);izu.run(globals());continue
        if n=='#chuo': izu.run2(globals());continue
        if n=='#jct':
            r=next(o for o in ROADS if o.ic=='岐阜羽島');d=r.l[-1]-r.l[-3];d/=np.hypot(*d)
            try: route('小牧JCT連絡路',[(r.l[-1],d,float(r.y[-1]),24.)],[],('end2',1))
            except Exception as e: print('×',n,e)
            continue
        try: route(n,plaza(s) if s in PZ else exit_(s),w,t)
        except Exception as e: print('×',n,s,e,flush=True)
    pickle.dump((XP,IC,ROADS),open('net0.pkl','wb'));print('一般道 計',round(sum(r.L for r in ROADS)))
    from view import view
    view([(x.l,'m-') for x in XP]+[(r.l,'k-') for r in ROADS],H,{r.name:tuple(r.at(r.L/2)) for r in ROADS})
