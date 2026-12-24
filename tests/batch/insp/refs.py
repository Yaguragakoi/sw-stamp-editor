# 同じタイルに相手がいない参照を全部出す（*_id、target*）。作業台の相手が無いとゲームが落ち、仕掛けの相手が無いとドアが動かない。 refs.py <out> [-v]
import re,glob,os,sys,collections
def refs(a):
    for k,v in a.items():
        if v and k!='id' and (k.endswith('_id') or k.startswith('target')): yield k,v
def scan(T):
    I={};R=[]
    for n,f in T.items():
        s=open(f,errors='replace').read();ids=set(re.findall(r'<\w+\b[^>]*?\sid="([^"]*)"',s));I[n]=ids
        for m in re.finditer(r'<(\w+)\b([^>]*)>',s):
            a=dict(re.findall(r'([\w]+)="([^"]*)"',m[2]))
            for k,v in refs(a):
                if v not in ids: R.append((n,m[1],a.get('id','-'),k,v))
    return I,R
def tiles(*B):
    T={}
    for b in B:
        for f in glob.glob(b+'/data/tiles/*.xml'):
            n=os.path.basename(f)[:-4]
            if not n.endswith('_instances'): T[n]=f
    return T
if __name__=='__main__':
    I,R=scan(tiles('/home/claude/mod',sys.argv[1].rstrip('/')));w=collections.defaultdict(list)
    for n,i in I.items():
        for x in i: w[x].append(n)
    print('参照切れ',len(R));c=collections.Counter((n,t,k if not k.startswith('target_id_') else 'target_id_N') for n,t,i,k,v in R)
    for k,v in sorted(c.items()): print(v,k)
    if '-v' in sys.argv:
        for r in R: print(r,w.get(r[4]),[x for x in I[r[0]] if x.startswith(r[4]+'_')][:3])
