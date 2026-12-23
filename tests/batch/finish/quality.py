# 線路の質：折れ・細かい蛇行・勾配の折れを全線で測る。 python3 quality.py <out>
import sys,re,glob,os;sys.path[:0]=['/home/claude/yk','/home/claude/shin'];import numpy as np
from dem import center
from scipy.spatial import cKDTree
def graph(out):
    P={};N={}
    F={os.path.basename(f):f for b in('/home/claude/mod',out) for f in glob.glob(b+'/data/tiles/*.xml')}
    for n,f in F.items():
        m=re.search(r'island_(\d+)_(\d+)\.xml',n)
        if not m: continue
        t=re.search(r'<train_tracks>([\s\S]*?)</train_tracks>',open(f,errors='replace').read())
        if not t: continue
        ox,oz=center(int(m[1]),int(m[2]))
        for e in re.finditer(r'<track\b([^>]*?)(/>|>([\s\S]*?)</track>)',t[1]):
            b=e[3] or '';i=(m[1]+'_'+m[2],re.search(r'\bid="([^"]*)"',e[1])[1]);g=lambda k:float((re.search(r'\b'+k+r'="([^"]*)"',b) or [0,0])[1]);P[i]=np.array([ox+g('30'),g('31'),oz+g('32')]);N[i]=[(i[0],x) for x in re.findall(r'<link\b[^>]*id="([^"]*)"',b)]
    # タイルの境：同じ場所の点を同一視
    K=list(P);A=np.array([P[k] for k in K]);T=cKDTree(A);rep=list(range(len(K)))
    def fd(x):
        while rep[x]!=x: x=rep[x]
        return x
    for i,j in T.query_pairs(.25): rep[fd(i)]=fd(j)
    ix={k:fd(i) for i,k in enumerate(K)};G={}
    for k in K:
        for x in N[k]:
            if x in ix and ix[x]!=ix[k]: G.setdefault(ix[k],set()).add(ix[x]);G.setdefault(ix[x],set()).add(ix[k])
    return A,G
def chains(A,G):
    done=set();R=[]
    for s in G:
        if len(G[s])==2: continue
        for n in G[s]:
            if (s,n) in done: continue
            c=[s,n]
            while len(G[c[-1]])==2:
                x=[q for q in G[c[-1]] if q!=c[-2]]
                if not x or x[0]==s: break
                c.append(x[0])
            done|={(c[0],c[1]),(c[-1],c[-2])};R.append(c)
    return R
if __name__=='__main__':
    A,G=graph(sys.argv[1]);R=chains(A,G);print('点',len(A),'区間',len(R));B=[]
    for c in R:
        p=A[c];d=np.diff(p,axis=0);L=np.hypot(d[:,0],d[:,2])
        if len(p)<3: 
            continue
        th=np.unwrap(np.arctan2(d[:,2],d[:,0]));gr=d[:,1]/np.maximum(L,.1);l2=(L[1:]+L[:-1])/2;dt=np.diff(th);k=dt/np.maximum(l2,.5)
        for i in range(len(dt)):
            q=p[i+1]
            if abs(dt[i])>.02 and abs(k[i])>1/65: B.append(('急な折れ',round(float(1/abs(k[i]))),round(float(np.degrees(dt[i])),1),q))
            if abs(gr[i+1]-gr[i])>.018 and l2[i]>1: B.append(('勾配の折れ',round(float(gr[i+1]-gr[i]),3),round(float(l2[i]),1),q))
            if L[i]<1.2: B.append(('短すぎる',round(float(L[i]),2),0,q))
        for i in range(1,len(dt)-1):   # 蛇行：左右左と 1 点ごとに向きが変わる
            if dt[i]*dt[i-1]<0 and dt[i]*dt[i+1]<0 and min(abs(dt[i-1]),abs(dt[i]),abs(dt[i+1]))>.0045: B.append(('蛇行',round(float(np.degrees(dt[i])),2),round(float(l2[i]),1),p[i+1]))
    # 分岐での折れ
    for s in G:
        if len(G[s])>=3:
            V=[(A[n]-A[s])[[0,2]] for n in G[s]];V=[v/max(np.hypot(*v),1e-6) for v in V];
            for v in V:
                m=min(np.degrees(np.arccos(np.clip(-v@w,-1,1))) for w in V if w is not v)
                if m>4.5: B.append(('分岐の折れ',round(m,1),0,A[s]));break
    import collections;print(collections.Counter(b[0] for b in B))
    seen=[]
    for b in sorted(B,key=lambda b:(b[0],b[3][0])):
        if any(b[0]==s[0] and np.hypot(*(b[3]-s[3])[[0,2]])<25 for s in seen): continue
        seen.append(b);print(b[0],b[1],b[2],b[3].round(1).tolist())
