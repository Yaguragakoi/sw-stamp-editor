# 新幹線の延長：T＝東京→大宮→小山→宇都宮、N＝大宮→高崎→軽井沢→上田→長野。L＝長野駅→メインランドの橋（在来線）
import os;os.environ['HL']='/home/claude/chuo/H5.npy'
import sys,io,contextlib;sys.path[:0]=['/home/claude/chuo','/home/claude/shin']
with contextlib.redirect_stdout(io.StringIO()): from dp1 import *
import pickle,importlib.util as iu
SR=pickle.load(open('/home/claude/shin/sroute.pkl','rb'));l0=SR[0];u=l0[0]-l0[1];u/=np.hypot(*u);A0=l0[0]-u*8.      # 東京駅の線路の端（q=8）
RV=pickle.load(open('/home/claude/chuo/lines.pkl','rb'));EN=RV[0];jq_=float(EN.d[np.hypot(*(EN.l-np.array([18420.,12112.])).T).argmin()]);PK0=EN.at(jq_)-(EN.at(jq_)-EN.at(jq_-5))/np.hypot(*(EN.at(jq_)-EN.at(jq_-5)))*330;jq_=12964.;JP=EN.at(jq_);JT_=EN.at(jq_)-EN.at(jq_-5);JT_/=np.hypot(*JT_);q=EN.L;e=EN.at(q);ue=EN.at(q)-EN.at(q-5);ue/=np.hypot(*ue)
OM=(23560.,6380.)
PT=[tuple(A0),(24040,5340,250),(23560,5950,420),(23560,6860,420),(24060,7330,600),(25035,8244,900),(25790,9270,700),(25873,9489)]
m1=OM[1]+100.   # 分岐の始まり（大宮駅の北）
PN_=[(23560,m1),(23560,m1+105,260),(23180,7560,500),(22560,8420,500),(21860,9130,500),(21220,9600,450),(20820,9900,450),(20480,10080,400),(19960,10100,450),(19300,10020,450),(18760,10480,420),(18480,10900,450),(18420,11420,400),(18560,11780,330),(18395,12115,230),(18700,12430)]
EDGE=(19500.,13000.)
U0=np.array([24261.5,5442.]);PU=[tuple(U0),(24372,5536,104),(23600,6120,260),(23600,6843,380),(24087,7300,600),(25062,8214,900),(25826,9250,700),(25938,9620,240),(25700,9960,260),(25330,10130,240),(25230,10520,300),(24960,10840)]
PK=[(23600,6560),(23600,7120,330),(22960,7800,420),(22510,8450,500),(21830,9100,520),(21190,9565,450),(20800,9865,430),(20465,10038,380),(19960,10056,440),(19310,9976,430),(18725,10450,400),(18437,10890,450),(18330,11420,420),tuple(PK0)+(260,),tuple(JP)]
PL=[tuple(e),tuple(e+ue*60)+(200,),(19130,12600,300),(19500,12745,170),EDGE]
def cr(p,S,w=9.):
    """よその線路・道路をまたぐ所：[(q0,q1,相手の高さ)]"""
    q=np.arange(0,p.L,3.);d,i=cKDTree(S[:,[0,2]]).query(p.at(q));k=np.where(d<w)[0];r=[]
    for g in np.split(k,np.where(np.diff(k)>6)[0]+1) if len(k) else []: r.append((float(q[g[0]]),float(q[g[-1]]),float(S[i[g],1].max()),float(S[i[g],1].min())))
    return r
def build():
    from quality import graph
    A,G=graph('/home/claude/out4_r1');RP=np.concatenate([A[i]+(A[j]-A[i])*np.linspace(0,1,6)[:,None] for i,k in G.items() for j in k if i<j])
    o=pickle.load(open('/home/claude/road/net.pkl','rb')) if 0 else None
    sys.argv=['x'];sys.path.insert(0,'/home/claude/road');from shot import E as E1,RO,RM
    RD=np.concatenate([np.insert(p.at(np.arange(0,p.L,3.)),1,p.h(np.arange(0,p.L,3.)),1) for p in [E1]+RO+RM])
    RDX=np.concatenate([np.insert(p.at(np.arange(0,p.L,3.)),1,p.h(np.arange(0,p.L,3.)),1) for p in [E1]+RM]);out={}
    for n,PI,ST in(('T',PT,[('大宮',*OM,150.),('小山',25035,8244,300.),('宇都宮',25835,9390,400.)]),('N',PN_,[('高崎',21860,9130,350.),('軽井沢',19720,10062,160.),('上田',18470,11030,350.),('長野',18586,12320,60.)]),('L',PL,[]),('U',PU,[('大宮',23600,6380,40.),('小山',24890,8053,60.),('宇都宮',25902,9468,60.),('鹿沼',25480,10060,200.),('日光',25040,10750,150.)]),('K',PK,[('熊谷',22960,7800,300.),('高崎',21968,8966,60.),('安中',21480,9350,140.),('軽井沢',19700,10024,120.),('小諸',19080,10160,160.),('屋代',18425,11010,70.)])):
        l,rep=line(PI);p=ground(Path(l,n,5,'rail'));F=[];p.ST={}
        th=np.unwrap(np.arctan2(p.t[:,1],p.t[:,0]))
        conv=n in 'LUK'
        for s,x,z,r in ST:
            q0=float(p.d[np.hypot(*(p.l-[x,z]).T).argmin()]);hl=(150. if s!='大宮' else 160.) if not conv else 72.;best=None;end=s in('宇都宮','長野') and not conv
            for q in np.arange(max(hl+(45 if conv else 0),q0-r),min(p.L-hl-(20 if conv else 0)+(125 if end else 0),q0+r)+1,5.):
                m=(p.d>q-hl)&(p.d<q+hl);gm=p.g[(p.d>q-(60 if conv else 90))&(p.d<q+(60 if conv else 90))];c=np.ptp(th[m])*400+np.ptp(gm)*(1. if not conv else 2.)+abs(q-q0)*.02+max(0,p.g[m].max()-np.median(p.g[m])-6)*3
                if best is None or c<best[0]: best=(c,q)
            q=best[1]
            if conv: p.ST[s]=(q-65.,q+65.);F.append([q-71.-(192 if s in('宇都宮','高崎') else 0),q+71.,float(np.percentile(p.g[(p.d>q-62)&(p.d<q+62)],55))+.7]);continue
            p.ST[s]=q;a,b=(q-150,q+150) if not end else (p.L-290,p.L)
            if s=='大宮': b=q+285
            if end: p.ST[s]=p.L-105
            g=float(np.percentile(p.g[(p.d>q-90)&(p.d<q+90)],85));F.append([max(0,a),min(p.L,b),max(g,3.)+8.8])
        lb=[];ub=[]
        for a,b,hi,lo in cr(p,RP): lb.append((a-14,b+14,hi+8.8)) if hi<np.interp((a+b)/2,p.d,p.g)+15 else None
        for a,b,hi,lo in cr(p,RD if not conv else RDX,11.): lb.append((a-10,b+10,hi+7.4))
        if conv:
            for o in ('T','N'):   # 新幹線の下をくぐる
                O_=out[o];S=np.c_[O_.l[:,0],O_.y,O_.l[:,1]]
                for a,b,hi,lo in cr(p,S,12.): ub.append((a-6,b+6,lo-8.9)) if lo-8.9>np.interp((a+b)/2,p.d,p.g)-1.5 else None
            d_,i_=cKDTree(rv['A']).query(p.l);k=d_<rv['W'][i_]+4   # 川は船が通れる高さで渡る
            for g in (np.split(np.where(k)[0],np.where(np.diff(np.where(k)[0])>2)[0]+1) if k.any() else []): lb.append((p.d[g[0]]-5,p.d[g[-1]]+5,8.6))
        if n=='T': lb=[x for x in lb if x[0]>30 or x[2]<13];F=[[0,12,12.9]]+F;kw=dict(start=12.9)
        elif n=='N': kw=dict(start=None);F=[[0,142,out['T'].h(out['T'].ST['大宮']+170)]]+F
        elif n=='L': kw=dict(start=float(EN.y[-1]),end=16.);lb=[];F=[[0,8,float(EN.y[-1])],[p.L-36,p.L,16.]]
        # 新幹線は平地では地面 +8.6 を走る
        if n=='U': kw=dict(start=4.);lb=[x for x in lb if x[0]>60];F=[[0,20,4.]]+F
        if n=='K': kw=dict(start=float(out['U'].h(U_K)),end=JN_[1]);lb=[x for x in lb if x[0]>200 and x[1]<p.L-120];F=[[0,70,float(out['U'].h(U_K))]]+F+[[p.L-104,p.L,JN_[1]]]
        g=p.e.copy();tg=np.where(p.g<60,np.maximum(p.g,2.5)+7.6,p.e) if not conv else p.e
        p.F=F;p.lb=lb;p.y,c=vdp(p.d,tg if not conv else np.maximum(p.e,2.),flat=[tuple(f) for f in F],lb=lb,ub=ub,G0=.0138 if n=='N' else .0148 if n=='K' else .0125 if n!='L' else .0095,K=3,ym=130.,via=.11 if not conv else .16,**kw);p.y=uf(p.y,5,mode='nearest')
        for a,b,y in F: k=(p.d>=a)&(p.d<=b);p.y[k]=np.median(p.y[k])
        p.tun=tunnels(p);out[n]=p
        if n=='U': U_K=float(p.d[np.hypot(*(p.l-np.array([23600.,6560.])).T).argmin()]);jq=jq_;JN_=(jq,float(EN.h(jq)))
        gr=np.gradient(p.y,p.d)
        print(n,'長さ',round(p.L),'縮めたR',rep,'駅',{k:(lambda v:(round(v),round(float(p.h(v)),1),round(float(np.interp(v,p.d,p.g)),1),np.round(p.at(v)).tolist()))(v if not isinstance(v,tuple) else sum(v)/2) for k,v in p.ST.items()},'\n 勾配',np.abs(gr).max().round(3),'高架最大',(p.y-p.g).max().round(1),'トンネル',[(round(a),round(b-a),round(c)) for a,b,c in p.tun],'最小R',round(1/np.abs(np.gradient(th,p.d)).max()),'またぐ',[(round(a),round(y,1),round(float(p.h((a+b)/2)),1)) for a,b,y in lb])
    return out
if __name__=='__main__':
    o=build();pickle.dump(o,open('ns.pkl','wb'));show([(p,[(a,b,0) for a,b,_ in p.F]) for p in o.values()],'/tmp/nsp.png')
    H=np.load('H5.npy');f,a=plt.subplots(figsize=(15,13));a.imshow(H,origin='lower',extent=(0,H.shape[1]*10,0,H.shape[0]*10),cmap='terrain',vmin=-10,vmax=160)
    for p,c in zip(o.values(),'brmgc'): a.plot(*p.l.T,c+'-',lw=2);[a.text(*p.at(v if not isinstance(v,tuple) else v[1]),k,fontsize=12,family='Noto Sans CJK JP') for k,v in p.ST.items()]
    from quality import graph
    A,G=graph('/home/claude/out4_r1')
    for i,k in G.items():
        for j in k:
            if i<j: a.plot([A[i,0],A[j,0]],[A[i,2],A[j,2]],'k-',lw=1)
    a.set_xlim(18000,26500);a.set_ylim(5000,13050);plt.tight_layout();plt.savefig('/tmp/ns.png',dpi=62)
