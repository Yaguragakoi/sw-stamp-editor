# 長さ 0.5 m 未満のつなぎをまとめる（境目の節に、内側の節の先を直接つなぐ）
import sys;sys.path[:0]=['/home/claude/trk'];from trk import *
T=Trk(sys.argv[1]);n=0
for a,b in T.segs():
    if a not in T.l or b not in T.l or b not in T.l[a] or np.linalg.norm(T.p[a]-T.p[b])>=.5: continue
    if len(T.l[a])!=2: a,b=b,a
    if len(T.l[a])!=2 or a in T.tw: print('残す',a,b,len(T.l[a]),len(T.l[b]));continue
    c=[m for m in T.l[a] if m!=b][0];T.l[b][T.l[b].index(a)]=c;T.l[c][T.l[c].index(a)]=b;del T.l[a],T.p[a];T.dx.add(a[0]);n+=1
print('まとめた',n);T.save()
