# 分岐・側線・渡り線・駅
from ops import *
class St:
    def __init__(s,p,o): s.p=p;s.o=o;s.ops=[];s.n=None
    def xy(s,q,v): a=s.p.at(q,v);return [round(float(a[0]-s.o[0]),2),round(float(a[1]-s.o[1]),2)]
    def plat(s,a,b,v,w=3.3,note=''): s.ops.append(dict(op='placePlatform',points=[s.xy(a,v),s.xy(b,v)],width=w,note=note,max=160));s.n+=1;return s.n-1
    def part(s,p,kind,at=0,seam=False,**k): s.ops.append(dict(op='platformPart',platform=p,kind=kind,s=at,seam=seam,max=150,opt=1,**k))
    def furnish(s,p,l,seam,avoid=(),signs=(),step=20):
        s.part(p,'roofAll',0,seam);q=8
        while q<l-5:
            if not any(a-3<=q<=b+3 for a,b in avoid): s.part(p,'lamp',round(q,1),seam)
            m=q+step/2
            if m<l-5 and not any(a-3<=m<=b+3 for a,b in avoid): s.part(p,'bench',round(m,1),seam)
            q+=step
        for g in signs: s.part(p,'sign',g)
    def island(s,a,b,o1,o2,stair,note,exits=('exitFar','exitOut')):
        sg=1 if o2>o1 else -1;p=s.plat(a,b,o1+sg*3.35,note=note);s.part(p,'opposite');s.n+=1;s.part(p,'stairs',stair,True);s.part(p,'concourse',stair)
        for e in exits: s.part(p,e)
        l=b-a;s.furnish(p,l,True,[(stair-13,stair+13)]);
        for g in(22,l-22): s.part(p,'sign',g);s.part(p+1,'sign',g)
        return p
    def side(s,a,b,o,sg,house,note):
        p=s.plat(a,b,o+sg*3.35,note=note);l=b-a
        if house: s.part(p,'house',house)
        s.furnish(p,l,False,[(house-5,house+5)] if house else [],(l*.25,l*.8));return p
def pack(L):
    """駅の部品：ホームの番号は、開いたタイルに前からある数だけずらす"""
    P=[{k:v for k,v in o.items() if k not in('max','opt','note')} for o in L if o['op'] in('placePlatform','platformPart')]
    return [dict(op='js',code='const n0=E.state.platforms.length,L=%s,er=[];for(const o of L){const a={...o};delete a.op;if(o.op==="platformPart")a.platform+=n0;try{await E.llmOps[o.op](a,{})}catch(e){er.push((o.kind||"plat")+":"+String(e.message||e).slice(0,80))}}return JSON.stringify([n0,E.state.platforms.length,er])'%json.dumps(P,ensure_ascii=False),note='駅',max=900)]
def trim(P,snap):
    # つなぐ端のすぐ先の点は落とす（既存の点に吸い付いたとき、後ろへ戻る形になるのを防ぐ）
    d=lambda a,b:((a[0]-b[0])**2+(a[1]-b[1])**2)**.5
    if snap in('start','ends'): P=P[:1]+[q for q in P[1:] if d(q,P[0])>11 or q is P[-1]]
    if snap=='ends': P=[q for q in P[:-1] if d(q,P[-1])>11 or q is P[0]]+P[-1:]
    return P
def one(p,a,b,v,C,note,snap,dense=(),**k): return dict(op='drawTrack',points=trim([q[:3]+['ground'] for q in pts(p,a,b,v,C,dense=dense)],snap),snap=snap,exact=True,allowConflict=True,autoBridge=99,note=note,max=400,**k)
def gnd(p,q,v): return float(hgt(p.at(np.array([q]),v))[0])
EXIT=[];INFO={}
def station(n,p,a,b):
    """相対式 2 面 2 線。駅舎は地面とレールの差が小さい側"""
    m=(a+b)/2;C=center(*tile(p.at(m)));s=St(p,C);y=float(p.h(m));L=b-a;df={g:max(abs(gnd(p,m+u,g*v)-y) for u in(-24,-8,8,24) for v in(14,24)) for g in(1,-1)};sd=SD.get(n);h=min(df,key=lambda g:df[g]+(50 if sd and sd[3]==g else 0))
    INFO[n]=(h,round(df[h],1));s.n=0
    p1=s.side(a+2,b-2,2.5,1,L/2-14 if h>0 else None,n+' 左');p2=s.side(a+2,b-2,-2.5,-1,L/2-14 if h<0 else None,n+' 右');s.part(p1,'bridge',L/2+18)
    # 駅舎の前：左側ホームは進む向きのまま、右側も同じ
    q=a+2+L/2-14;x=p.at(q,h*(2.5+3.35+7.5));o=p.at(q,h*20.)-p.at(q,h*10.);o/=np.hypot(*o);EXIT.append(dict(name=n,tag='c',kind='house',p=[float(x[0]),y-.1,float(x[1])],d=[float(o[1]),float(-o[0])],o=o.tolist()))
    return C,s
def full():
    O={}
    # 東京の分岐
    T=tls(P_,0,50);c=tile(P_.at(20));C=center(*c)
    O['jT']=openop(T,c)+[one(P_,0,46,2.5,C,'東京 左','ends',[(0,46)]),one(P_,0,46,-2.5,C,'東京 右','ends',[(0,46)])]
    e=W_.L;T=tls(W_,e-70,e);c=tile(W_.at(e-30));C=center(*c);O['jN']=openop(T,c)+[one(W_,e-62,e,2.5,C,'名古屋 左','ends',[(e-62,e)]),one(W_,e-62,e,-2.5,C,'名古屋 右','ends',[(e-62,e)])]
    # 塩尻
    a,b=A['塩尻'];C=center(18,13);r=ramp(b+6,b+104,15,0);o=[]
    for v in(2.5,-2.5): q=pts(W_,B['塩尻W'][1]+4,B['塩尻W'][1]+30,v,C)[::-1]+pts(P_,a+2,b+104,lambda q,v=v:r(q)-v,C,dense=[(b+6,b+104)]);o.append(dict(op='drawTrack',points=[k[:3]+['ground'] for k in q],snap='ends',exact=True,terrain=False,allowConflict=True,note='西線 塩尻',max=400))
    s=St(P_,C);s.n=0;s.island(a+2,b-2,2.5,12.5,56,'塩尻 島',exits=('exitFar','concOut+','concOut+','concOut+','exitOut'));p1=s.side(a+2,b-2,-2.5,-1,None,'塩尻 東');p2=s.side(a+2,b-2,17.5,1,None,'塩尻 西')
    O['塩尻']=openop(tls(P_,a-60,b+110),(18,13))+o+pack(s.ops)
    m=a+2+56;
    for g in(1,-1): x=P_.at(m,7.5+g*19.);d=P_.at(m,g*20.)-P_.at(m,g*10.);d/=np.hypot(*d);EXIT.append(dict(name='塩尻',tag='c',kind='concourse',p=[float(x[0]),65.,float(x[1])],d=[float(d[1]),float(-d[0])],o=d.tolist()))
    for p in(P_,W_):
        for n,(a,b) in p.ST.items():
            if '塩尻' in n: continue
            C,s=station(n,p,a,b);x=[];wb=[]
            if n in SD:
                _,u,v,g=SD[n];rr=ramp(u,u+58,2.5*g,9.*g);x.append(one(p,u,v,rr,C,'側線 '+n,'start',[(u,u+58)],terrain=False));q=v-52;X=s.xy(q,9.*g);bx=s.xy(q,9.*g+9.*g);ax=s.xy(q+5,9.*g);wb=[dict(op='placeWorkbench',x=bx[0],z=bx[1],rotY=round(math.degrees(math.atan2(ax[0]-X[0],ax[1]-X[1])),1),area=dict(type='rail',x=X[0],z=X[1]),max=300,note=n+' 留置線')]
            if n in('長野','甲府','新宿'):
                u=a-82 if n!='新宿' else b+22
                if n=='長野': u=a-268
                x.append(one(p,u,u+60,ramp(u,u+60,2.5,-2.5),C,'渡り線 '+n,'ends',[(u,u+60)],terrain=False))
            O[n]=openop(tls(p,a-60,b+60),tile(p.at((a+b)/2)))+x+pack(s.ops)+wb
    return {k:v+[dict(op='fixBleed',max=160,opt=1),dict(op='save',to='mod',max=120)] for k,v in O.items()}
if __name__=='__main__':
    O=full();print(INFO);pickle.dump(O,open('sta.pkl','wb'));json.dump(EXIT,open('exits_c.json','w'),ensure_ascii=False)
    for k,v in O.items(): json.dump(v,open(f'/tmp/s_{k}.json','w'))
    open('/tmp/slist','w').write('\n'.join(O))
