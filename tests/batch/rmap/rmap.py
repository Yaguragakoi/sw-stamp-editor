# 線路図とポイントの位置。 python3 rmap.py <out>
import sys,io,contextlib,os,pickle,re,json,collections;os.environ['HL']='/home/claude/chuo/H5.npy';sys.path[:0]=['/home/claude/chuo','/home/claude/yk','/home/claude/shin']
OUT=sys.argv[1];sys.argv=['x']
with contextlib.redirect_stdout(io.StringIO()): from dp1 import *
from quality import graph,chains
import sgen as SG;from map1 import ll
from matplotlib import font_manager as fm;import matplotlib.patheffects as pe
import matplotlib
plt.rcParams['font.family']='Noto Sans CJK JP'
A,G=graph(OUT);NS=pickle.load(open('/home/claude/chuo/ns.pkl','rb'));EN,W_=pickle.load(open('/home/claude/chuo/lines.pkl','rb'))
COL=collections.OrderedDict([('新幹線','#1464c8'),('東海道線','#f07800'),('横須賀線','#20346e'),('伊東線・伊豆急','#00a3ad'),('中央線・中央西線・篠ノ井線','#c8324b'),('宇都宮線・日光線','#2a9a50'),('高崎線〜信越線','#7a4bb8'),('長野〜メインランド連絡線','#7a5230')])
PA={'宇都宮線・日光線':NS['U'],'高崎線〜信越線':NS['K'],'長野〜メインランド連絡線':NS['L']}
def near(p,P): return cKDTree(P).query(p)
E_=np.array([(i,j) for i,k in G.items() for j in k if i<j]);M=(A[E_[:,0]]+A[E_[:,1]])/2;m2=M[:,[0,2]];kind=np.full(len(E_),'東海道線',object)
dE=np.minimum(near(m2,EN.l)[0],near(m2,W_.l)[0]);kind[(m2[:,0]>21900)&(m2[:,1]<4010)&(m2[:,0]>22000)]='横須賀線'
YK=np.array([(22222,3660),(22188,3400),(22340,3237),(22580,3030),(22675,2735),(22258,3785),(22313,3880),(22577,4000)],float)
kind[(m2[:,0]<19830)&(m2[:,0]>18350)&(m2[:,1]<2960)&(m2[:,1]>800)]='伊東線・伊豆急'
kind[(m2[:,1]>2840)&(m2[:,0]<19700)&(m2[:,0]>18350)]='東海道線'
_q=near(m2,EN.l)[1];_w=near(m2,W_.l)[1];_e0=near(m2,EN.l)[0];_w0=near(m2,W_.l)[0]
kind[((_e0<11)&~((EN.d[_q]<62)&(_e0>1)&(np.abs(_e0-2.5)>.45)))|((_w0<11)&(W_.d[_w]<W_.L-40))|((_w0<3.2)&(W_.d[_w]<W_.L-12))]='中央線・中央西線・篠ノ井線'
for n,p in PA.items(): d=near(m2,p.l)[0];kind[(d<11)&(d<dE-.4)&((n[0]!='高')|(near(m2,NS['U'].l)[0]>3.1))]=n
d,i=near(m2,SG.ALLL);kind[(d<17)&(np.abs(M[:,1]-SG.ALLY[i])<1.6)]='新幹線'
kind[(m2[:,0]>16600)&(m2[:,0]<16900)&(m2[:,1]>9850)&(m2[:,1]<10300)]='中央線・中央西線・篠ノ井線'
import heapq   # 伊東線：網代から熱海の分岐まで。まわりの残りは東海道線
_a=min(G,key=lambda i:np.hypot(*(A[i][[0,2]]-[19627.4,2620.3])));_b=min((i for i in G if len(G[i])>2),key=lambda i:np.hypot(*(A[i][[0,2]]-[19741,2958.7])));_D={_a:0};_P={};_h=[(0,_a)]
while _h:
    _d,_i=heapq.heappop(_h)
    if _i==_b: break
    for _j in G[_i]:
        _e=_d+np.hypot(*(A[_j]-A[_i])[[0,2]])
        if _e<_D.get(_j,1e9): _D[_j]=_e;_P[_j]=_i;heapq.heappush(_h,(_e,_j))
_s=set();_i=_b
while _i!=_a: _s.add(frozenset((_i,_P[_i])));_i=_P[_i]
_m=(m2[:,0]>18350)&(m2[:,0]<19830)&(m2[:,1]>2800)&(m2[:,1]<3100)&(kind!='新幹線');kind[_m]='東海道線'
for _k,_e in enumerate(E_):
    if frozenset(_e) in _s: kind[_k]='伊東線・伊豆急'
dep=(M[:,1]<3.8)&(m2[:,0]>23330)&(m2[:,0]<23640)&(m2[:,1]>4760)&(m2[:,1]<4900);kind[dep]='新幹線'
# 駅
src=open('/home/claude/yk/finish.py').read();W={};exec(src[src.index('W={'):src.index('K=dict(')])
S=[(n,np.array(p,float),'c') for n,p in W.items()]
for p in(EN,W_,NS['U'],NS['K']): S+=[(n,p.at((a+b)/2),'c') for n,(a,b) in p.ST.items() if n!='塩尻W']
for r in SG.alls(): S+=[(z['n'],np.array(SG.atl(r,(z['a']+z['b'])/2)),'s') for z in r[3]]
# ポイント：路線ごと・場所ごとにまとめる
PT=[i for i,v in G.items() if len(v)>=3];XY=A[PT][:,[0,2]];ek=collections.defaultdict(list)
for (i,j),k in zip(E_,kind): ek[i].append(k);ek[j].append(k)
NK=[('新幹線' if '新幹線' in ek[i] else collections.Counter(ek[i]).most_common(1)[0][0]) for i in PT]
from scipy.cluster.hierarchy import fcluster,linkage
def ext(l,y,n=170.):   # 線の両端をまっすぐ伸ばす（端の先のポイントも図に入れる）
    a=l[0]-l[6];b=l[-1]-l[-7];a/=np.hypot(*a);b/=np.hypot(*b);k=np.arange(5,n,5.)
    return np.r_[l[0]+a*k[::-1,None],l,l[-1]+b*k[:,None]],np.r_[np.full(len(k),y[0]),y,np.full(len(k),y[-1])]
GR=[];NO={};n=0;LO=list(COL)
MG={'伊東線・伊豆急':1}
def ahead(p,q,n=5):
    r=[p,q]
    for _ in range(n):
        t=(A[r[-1]]-A[r[-2]])[[0,2]];c=[(((A[k]-A[r[-1]])[[0,2]]@t)/max(np.hypot(*(A[k]-A[r[-1]])[[0,2]])*np.hypot(*t),1e-6),k) for k in G[r[-1]] if k!=r[-2]]
        if not c: break
        r.append(max(c)[1])
        if np.hypot(*(A[r[-1]]-A[p])[[0,2]])>45: break
    return r[-1]
LA=[True]
def walk(i,j,Lm):
    r=[i,j];d=np.hypot(*(A[j]-A[i])[[0,2]])
    while d<Lm:
        p,q=r[-2],r[-1];t=(A[q]-A[p])[[0,2]];t/=max(np.hypot(*t),1e-6);c=[(((A[k]-A[q])[[0,2]]@t)/max(np.hypot(*(A[k]-A[q])[[0,2]]),1e-6),k) for k in G[q] if k!=p]
        if not c or max(c)[0]<.5: break
        c=[(z,k) for z,k in c if z>.5];back=r[max(0,len(r)-6)];tb=(A[q]-A[back])[[0,2]];tb/=max(np.hypot(*tb),1e-6)
        k=max(c,key=lambda z:(lambda v:(v@tb)/max(np.hypot(*v),1e-6))((A[ahead(q,z[1])]-A[q])[[0,2]]))[1] if len(c)>1 and LA[0] else max(c)[1];d+=np.hypot(*(A[k]-A[q])[[0,2]]);r.append(k)
    return r
class Ref:
    def __init__(s,ids,pl=None):
        p=A[ids][:,[0,2]] if pl is None else pl[0];d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];k=np.r_[True,np.diff(d)>.05];p,d=p[k],d[k];s.d=np.arange(0,d[-1],1.);s.p=np.c_[np.interp(s.d,d,p[:,0]),np.interp(s.d,d,p[:,1])]
        from scipy.ndimage import gaussian_filter1d as gf
        s.t=np.gradient(gf(s.p,6,axis=0,mode='nearest'),axis=0);s.t/=np.hypot(*s.t.T)[:,None];s.K=cKDTree(s.p);s.y=np.interp(s.d,d,A[np.array(ids)[k],1] if pl is None else pl[1][k])
    def sv(s,P):
        P=np.atleast_2d(P);d,i=s.K.query(P);w=P-s.p[i];return np.c_[s.d[i]+(w*s.t[i]).sum(1),s.t[i][:,0]*w[:,1]-s.t[i][:,1]*w[:,0]],i
for kd in('新幹線','在来線','伊東線・伊豆急'):
    J=np.array([q for q in range(len(PT)) if (NK[q] if NK[q] in('新幹線','伊東線・伊豆急') else '在来線')==kd])
    if not len(J): continue
    lab=fcluster(linkage(XY[J],'single'),(430 if kd=='新幹線' else 390) if kd!='伊東線・伊豆急' else 260,'distance') if len(J)>1 else np.array([1]);g=[]
    for k in np.unique(lab):
        I=J[lab==k];c=XY[I].mean(0);ds=[np.hypot(*(q[1]-c))+(0 if (q[2]=='s')==(kd=='新幹線') else 60) for q in S];g.append((I,c,S[int(np.argmin(ds))][0],min(ds)))
    key=(lambda q:-q[1][1]) if kd in('伊東線・伊豆急','横須賀線') else (lambda q:q[1][1]) if kd in('宇都宮線・日光線','高崎線〜信越線') else (lambda q:q[1][0])
    for I,c,nm,ds in sorted(g,key=lambda q:(min(LO.index(NK[i]) for i in q[0]),(-q[1][1] if kd!='新幹線' and min(LO.index(NK[i]) for i in q[0]) in(2,3) else q[1][0]))):
        i0=PT[I[np.hypot(*(XY[I]-c).T).argmin()]];ex=np.hypot(*(XY[I]-c).T).max()+180
        # 基準の線：設計の線があればそれ、なければ線路をたどって、ポイントの横ずれが小さくなるもの
        CN=[]
        for l_,y_ in ([(r[0],r[2]) for r in SG.alls()] if kd=='新幹線' else [ext(np.r_[EN.l,NS['L'].l[1:]],np.r_[EN.y,NS['L'].y[1:]])]+[ext(p.l,p.y) for p in(W_,NS['U'],NS['K'])]):
            d_,j_=near(XY[I],l_)
            if np.median(d_)<(4 if kd!='新幹線' else 40):
                w_=np.where(near(l_,c[None])[0]<ex*1.6+250)[0];w_=np.arange(w_.min(),w_.max()+1);v=l_[w_[-1]]-l_[w_[0]];CN.append((float(np.abs(d_).sum()),Ref(None,(l_[w_],y_[w_]) if (v[0]>0 if abs(v[0])>abs(v[1])*.35 else v[1]>0) else (l_[w_][::-1],y_[w_][::-1]))))
        DS_=list(CN)
        for la in((False,) if nm in('横浜','大船') else (True,False)):
            for i0 in [PT[i] for i in I[np.argsort(np.hypot(*(XY[I]-c).T))[:4]]]:
                LA[0]=la;nb=[k for k in G[i0]];F_={k:(A[ahead(i0,k)] if la else A[k]) for k in nb};pr=max(((-(F_[p]-A[i0])[[0,2]]@(F_[q]-A[i0])[[0,2]]/np.hypot(*(F_[p]-A[i0])[[0,2]])/np.hypot(*(F_[q]-A[i0])[[0,2]]),p,q) for p in nb for q in nb if p!=q),key=lambda z:z[0]);r=walk(i0,pr[1],ex*1.6)[::-1][:-1]+walk(i0,pr[2],ex*1.6)
                v=A[r[-1]]-A[r[0]];r=r if (v[0]>0 if abs(v[0])>abs(v[2])*.35 else v[2]>0) else r[::-1];R=Ref(r);nn_=A[[k for i in I for k in G[PT[i]]]][:,[0,2]];
                # 駅の中で本線（まん中の線）を通っているか：まわりの線路の横ずれの合計で見る
                Pn=A[near(A[:,[0,2]],XY[I])[0]<150];Pn=Pn[np.abs(Pn[:,1]-np.median(A[[PT[i] for i in I],1]))<2.5][:,[0,2]];q_,j_=R.sv(Pn);CN.append((float(np.abs(R.sv(XY[I])[0][:,1]).sum())+float(np.clip(np.abs(q_[:,1]),0,30).mean())*(40 if nm in('横浜','大船') else 3),R))
        R=min(CN,key=lambda z:z[0])[1] if kd!='新幹線' and not DS_ else (DS_[0][1] if kd!='新幹線' else CN[0][1])
        q,_=R.sv(XY[I]);o=I[np.argsort(q[:,0])]
        for i in o: n+=1;NO[PT[i]]=n
        ks_=[k for k in LO if any(NK[i]==k or k in ek[PT[i]] for i in I)];GR.append((o,c,nm,ds,R,'・'.join(k for k in ks_) if kd=='在来線' else kd,ks_[0]))
print('ポイント',n,'かたまり',len(GR))
halo=[pe.withStroke(linewidth=3,foreground='white')]
H=np.load('/home/claude/chuo/H5.npy');sea=np.where(np.isnan(H)|(H<.6),0,1)
def seg(ax,ks,lw,al=1):
    from matplotlib.collections import LineCollection
    for k in COL:
        m=(kind==k)&ks
        if m.any(): ax.add_collection(LineCollection([A[e][:,[0,2]] for e in E_[m]],colors=COL[k],linewidths=lw*(1.7 if k=='新幹線' and lw<3 else 1),alpha=al,capstyle='round',zorder=3 if k!='新幹線' else 4))
f,a=plt.subplots(figsize=(27,14.6));a.imshow(sea,origin='lower',extent=(0,H.shape[1]*10,0,H.shape[0]*10),cmap=matplotlib.colors.ListedColormap(['#dfeaf3','#f7f5ef']) if 'matplotlib' in globals() else None,interpolation='bilinear',vmin=0,vmax=1);seg(a,np.ones(len(E_),bool),2.6)
seen=[]
for nm,p,t in S:
    if any(nm==q[0] and np.hypot(*(p-q[1]))<120 for q in seen): continue
    seen.append((nm,p));a.plot(*p,'o',ms=7,mfc='white',mec='#1464c8' if t=='s' else '#333',mew=1.6,zorder=6);a.annotate(nm,p,xytext=(8,7),textcoords='offset points',fontsize=12,color='#1464c8' if t=='s' else '#222',path_effects=halo,zorder=8,fontweight='bold' if t=='s' else 'normal')
for gi,(o,c,nm,d,u,kd,k0) in enumerate(GR):
    a.plot(*XY[o].T,'s',ms=4,color='#e00030',zorder=7);v=[NO[PT[i]] for i in o];a.annotate(f'{min(v)}–{max(v)}' if len(v)>1 else str(v[0]),c,xytext=((-9,9) if kd=='新幹線' else (-7,-19)),textcoords='offset points',fontsize=10.5,color=COL[k0] if kd=='新幹線' else '#c00028',ha='right',path_effects=halo,zorder=9,fontweight='bold')
from matplotlib.lines import Line2D
a.legend(handles=[Line2D([],[],color=c,lw=4,label=k) for k,c in COL.items()]+[Line2D([],[],marker='s',color='#e00030',lw=0,label='ポイント（番号は配線図と同じ。青字は新幹線）')],loc='upper left',fontsize=15,framealpha=.95)
a.set_xlim(1200,26700);a.set_ylim(500,13200);a.set_aspect('equal');a.axis('off');a.set_title('線路図とポイントの位置（作業中の版。北が上）',fontsize=24,loc='left');plt.tight_layout();plt.savefig('/home/claude/rmap/line_map.png',dpi=100);plt.close()
# 配線図：線路に沿ってまっすぐに伸ばし、横だけ引き伸ばす
from matplotlib.collections import LineCollection
FW=780.;rows=[];
for g in GR:
    q,_=g[4].sv(XY[g[0]]);w=np.ptp(q[:,0])+170;need=2 if w>FW else 1
    if rows and (rows[-1][0]=='新幹線')==(g[5]=='新幹線') and rows[-1][1]+need<=2: rows[-1][1]+=need;rows[-1][2].append((g,need))
    else: rows.append([g[5],need,[(g,need)]])
f=plt.figure(figsize=(25,2.75*len(rows)+1.2));gs=f.add_gridspec(len(rows),2,hspace=.42,wspace=.03,left=.012,right=.988,top=1-1.15/(2.75*len(rows)+1.2),bottom=.006)
def dirn(t): a=np.degrees(np.arctan2(t[1],t[0]))%360;return ['東','北東','北','北西','西','南西','南','南東'][int((a+22.5)//45)%8]
last=None
for r,(kd,_,L) in enumerate(rows):
    col=0
    for g,need in L:
        o,c,nm,ds,R,kd,k0=g;x=f.add_subplot(gs[r,col:col+need]);col+=need;q,_=R.sv(XY[o]);m_=(q[:,0].min()+q[:,0].max())/2;hw=max(FW/2,np.ptp(q[:,0])/2+85) if need==1 else max(FW,np.ptp(q[:,0])/2+85);s0,s1=m_-hw,m_+hw
        P,ii=R.sv(A[:,[0,2]]);ok=(np.hypot(*(A[:,[0,2]]-R.p[ii]).T)<95)&(np.abs(P[:,1])<(95 if nm=='東京' or np.abs(q[:,1]).max()>40 else 48));ok&=(np.abs(A[:,1]-R.y[ii])<(1.8 if kd=='新幹線' else 3.))|((kd=='新幹線')&(nm=='東京')&(A[:,1]<4.2)&np.isin(np.arange(len(A)),E_[kind=='新幹線']));end=(ii<2)|(ii>len(R.d)-3);ok&=~(end&(np.abs(P[:,0]-R.d[ii])>25));ks=ok[E_[:,0]]&ok[E_[:,1]]
        ks&=(P[E_].max(1)[:,0]>s0)&(P[E_].min(1)[:,0]<s1);ks&=np.abs(P[E_[:,0],0]-P[E_[:,1],0])<40
        for k in COL:
            m=(kind==k)&ks
            if m.any(): x.add_collection(LineCollection([P[e] for e in E_[m]],colors=COL[k],linewidths=3.2,capstyle='round',zorder=3))
        v=q;x.plot(*v.T,'s',ms=9,color='#e00030',mec='white',zorder=5);ys=P[np.unique(E_[ks])][:,1];lo,hi=min(-9,ys.min()-5,v[:,1].min()-5),max(9,ys.max()+5,v[:,1].max()+5);prev=[]
        for i,p in zip(o,v):
            nbv=[z[1] for z in v if abs(z[0]-p[0])<16 and abs(z[1]-p[1])>.8];above=(p[1]>max(nbv)) if nbv and max(nbv)-min(nbv+[p[1]])<14 else p[1]>=np.median(ys)-.1
            if nbv and not above and p[1]>min(nbv): above=True
            same=sum(1 for a_,b_,c_ in prev if b_==above and abs(a_-p[0])<17 and abs(c_-p[1])<3);prev.append((p[0],above,p[1]));x.annotate(str(NO[PT[i]]),p,xytext=(0,(9+17*same) if above else (-22-17*same)),textcoords='offset points',ha='center',fontsize=14,fontweight='bold',color='#c00028',path_effects=halo,zorder=7)
        x.set_xlim(s0,s1);x.set_ylim(lo,hi);x.axis('off')
        for t,p,st in S:
            z,jj=R.sv(p)
            if np.hypot(*(p-R.p[jj[0]]))<26 and (st=='s')==(kd=='新幹線') and s0-60<z[0,0]<s1+60: h_=90 if st=='s' and t in('東京','新大阪','宇都宮','長野') else 80 if st=='s' else 65;x.axvspan(max(s0,z[0,0]-h_),min(s1,z[0,0]+h_),color='#8899aa',alpha=.16,lw=0);x.text(np.clip(z[0,0],s0+20,s1-20),hi-.4,t+'駅',fontsize=13,ha='center',va='top',color='#445')
        vv=[NO[PT[i]] for i in o];num=f'{min(vv)}〜{max(vv)}' if len(vv)>1 else str(vv[0]);j0,j1=int(np.clip(s0,0,len(R.t)-1)),int(np.clip(s1,0,len(R.t)-1))
        x.text(s0,hi+.5,f'{kd}　{nm}{"" if ds<420 else "の近く"}　{num}',fontsize=15,fontweight='bold',va='bottom',color=COL[k0]);x.text(s0+4,lo+.4,'← '+dirn(-R.t[j0]),fontsize=13,color='#666');x.text(s1-4,lo+.4,dirn(R.t[j1])+' →',fontsize=13,color='#666',ha='right');x.plot([s0+70,s0+170],[lo+1.]*2,color='#444',lw=2);x.text(s0+120,lo+1.2,'100 m',fontsize=10,ha='center',va='bottom',color='#444')
        x.plot([s0,s1,s1,s0,s0],[lo,lo,hi,hi,lo],color='#ccc',lw=1,clip_on=False)
f.text(.012,1-.5/(2.75*len(rows)+1.2),'配線図：ポイントのある所（線路に沿ってまっすぐに伸ばし、横方向だけ引き伸ばしてあります）',fontsize=22,va='center');plt.savefig('/home/claude/rmap/points.png',dpi=80)
