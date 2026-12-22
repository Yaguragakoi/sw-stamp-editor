import sys;sys.argv=['stn.py','/home/claude/out4'];sys.path.insert(0,'/home/claude/shin')
import stn,collections
SRC=open('/home/claude/shin/stn.py').read().split('\n')
for z in stn.Z: stn.station(z)
for n,O in stn.AUD:
    c=collections.Counter();ex={}
    for i,a in enumerate(O):
        for b in O[i+1:]:
            if a[0]==b[0] and a[1]==b[1] and 'depot' : continue
            d=[min(a[k+1],b[k+1])-max(a[k],b[k]) for k in(2,4,6)]
            if min(d)>.03: k=tuple(sorted((a[0],b[0])));c[k]+=1;ex.setdefault(k,(round(max(a[2],b[2]),1),round(max(a[4],b[4]),1),round(max(a[6],b[6]),1),[round(x,2) for x in d]))
    print('==',n)
    for k,v in sorted(c.items()): print(k,v,ex[k])
used=set()
for n,O in stn.AUD: used|={a[0] for a in O}
for l in sorted(used): print(l,SRC[l-1].strip()[:110])
