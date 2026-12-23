import json
Q=json.load(open('/tmp/crack_c.json'));R=[]
for q in Q:
    x,y,z=q[3];m=(x>27000) or (x<1100) or z>11990 and (24000<x) or z<2050 and x<5100
    if m or q[0]<4: continue
    b=min(x%1000,1000-x%1000)<1.5 or min(z%1000,1000-z%1000)<1.5
    R.append((q[0],q[1],q[2],q[3],b))
B=[r for r in R if r[4]];I=[r for r in R if not r[4]];print('境',len(B),'中',len(I))
print('境',[(round(r[0]),round(r[2],1),[round(v) for v in r[3]]) for r in B[:70]])
print('中',[(round(r[0]),round(r[2],1),[round(v) for v in r[3]]) for r in I[:120]])
json.dump(I,open('/tmp/ci.json','w'));json.dump(B,open('/tmp/cb.json','w'))
