# 新幹線を引く前（out2）にあった構造物（内張り・床・坑口・高架）で、消えてしまった三角形を見つけて戻す
from cutlib import *
import collections
FX=len(sys.argv)>1
fix=len(sys.argv)>1 and sys.argv[1]=='fix'
def ld(o,f):
    s=open(f).read();M=meshes(o,s,'sw_roads')
    if not M: return s,M,None,None
    T=np.concatenate([m[1] for m in M]).astype(float);C=np.concatenate([m[2] for m in M]);return s,M,T,(C[:,0] if C.ndim==3 else C)[:,:3].astype(int)
key=lambda T:[tuple(k) for k in np.round(np.sort(T.reshape(len(T),-1).reshape(-1,3,3),1).reshape(len(T),9)*20).astype(int)]
for f in sorted(glob.glob('/home/claude/out2/data/tiles/*.xml')):
    n=os.path.basename(f);g=out+'/data/tiles/'+n;a=open(f).read()
    if '<track ' not in a: continue
    if not re.search('sw_roads',a): continue
    _,_,T0,C0=ld('/home/claude/out2',f);s,M,T1,C1=ld(out,g)
    if T0 is None or T1 is None: continue
    m=~G_(C0)&(np.abs(C0[:,0]-C0[:,2])<30);S=np.array(tracks(a));P=np.concatenate([S[:,0]+(S[:,1]-S[:,0])*u for u in np.linspace(0,1,9)]);c=T0.mean(1);d,i=cKDTree(P[:,[0,2]]).query(c[:,[0,2]]);h=c[:,1]-P[i,1];m&=(d<7.5)&(h>-1.6)&(h<9)
    # 近さで比べる（切り分けで三角形が変わっていても、同じ面の上なら「ある」）
    B_=meshes('/home/claude/out_brg',open('/home/claude/out5/data/tiles/'+n).read(),'sw_shin') if os.path.exists('/home/claude/out5/data/tiles/'+n) else []
    B_=[b for b in B_ if '_b1' in b[0]];bp=np.concatenate([b[1].mean(1) for b in B_]) if B_ else np.zeros((1,3))-9e5
    I=np.where(m)[0];dd=np.zeros(len(I))
    for col in np.unique(C0[I],axis=0):
        w=(C0[I]==col).all(1);q=(np.abs(C1-col).max(1)<=1);dd[w]=cKDTree(T1[q].mean(1)).query(c[I][w])[0] if q.any() else 99
    ar=np.linalg.norm(np.cross(T0[I][:,1]-T0[I][:,0],T0[I][:,2]-T0[I][:,0]),axis=1)/2;dd=np.where(ar<.02,0,dd);db,_=cKDTree(bp).query(c[I]);dd=np.where(db<4.5,0,dd);k1=set(key(T1));miss=[i for i,q in zip(I,dd) if q>(.5 if FX else .9)]
    if not miss: continue
    A=np.linalg.norm(np.cross(T0[miss][:,1]-T0[miss][:,0],T0[miss][:,2]-T0[miss][:,0]),axis=1)/2;cl=collections.Counter();cc_=collections.Counter(tuple(int(v) for v in C0[i]) for i in miss)
    for i,q in zip(miss,A): cl[tuple(int(v) for v in np.round(c[i][[0,2]]/40)*40)]+=float(q)
    big={k:round(v) for k,v in cl.items() if v>4};print(n[12:-4],len(miss),'面積',round(A.sum()),dict(list(sorted(big.items(),key=lambda x:-x[1]))[:6]),cc_.most_common(4))
    if fix and any(n[12:-4]==t for t in sys.argv[2:]):
        T=np.concatenate([T1,T0[miss]]);C=np.concatenate([C1,C0[miss]]);v=P[i_] if 0 else None
        L=np.abs(C-[152,150,142]).max(1)<=1;cc=T.mean(1);_,j=cKDTree(P[:,[0,2]]).query(cc[:,[0,2]]);N=np.cross(T[:,2]-T[:,0],T[:,1]-T[:,0]);fl=L&((N*(P[j]+[0,2.2,0]-cc)).sum(1)<0)&(np.arange(len(T))>=len(T1));T[fl]=T[fl][:,[0,2,1]]
        base=re.sub(r'\.mesh$','',M[0][0]);base=re.sub(r'(_r[a-z0-9]+)$',r'\1y',base);fs=[]
        for q,t0 in enumerate(range(0,len(T),21840)): fn=base+(f'_{q}' if q else '')+'.mesh';geo.write_mesh(T[t0:t0+21840],C[t0:t0+21840].astype(np.uint8),out+'/'+fn);fs.append(fn)
        S_=geo.Soup();S_.P=list(T);S_.C=[(0,0,0)]*len(T);geo.write_phys(S_,out+'/'+base+'.phys')
        s=re.sub(r'[\t ]*<mesh id="mesh0_\d+"[^>]*>[\s\S]*?</mesh>[\t ]*\r?\n?','',s).replace(M[0][0],fs[0])
        if len(fs)>1: s=re.sub(r'(<mesh id="mesh0"[^>]*>[\s\S]*?</mesh>)',lambda m_:m_[1]+''.join(f'\n\t\t<mesh id="mesh0_{k}" file_name="{p}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,p in enumerate(fs[1:],1)),s,count=1)
        s,k=re.subn(r'file_name="meshes/sw_(?:roads|real)/[^"]*\.phys"',f'file_name="{base}.phys"',s);assert k==1;open(g,'w').write(s);print('  戻した',fs)
