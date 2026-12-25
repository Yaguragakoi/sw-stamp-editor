import sys;sys.path.insert(0,'.');import spots;from spots import *
spots.O=sys.argv[1] if len(sys.argv)>1 else '/home/claude/out_e';import re
s=open('izu_cargo/playlist.xml').read();P=[]
for l in re.findall(r'<l id=.*?</l>',s,re.S):
    t=re.search(r'arid_island_(\d+)_(\d+)',l)
    if not t: continue
    for c in re.findall(r'<c .*?</c>',l,re.S):
        if 'izu_cargo=spawn' not in c: continue
        q={k:float(v) for k,v in re.findall(r'(\d\d)="([^"]*)"',re.search('<spawn_transform[^>]*>',c)[0])};P.append((q['30']+(int(t[1])-2)*1000+500,q['31']-1,q['32']+(int(t[2])-3)*1000+500,q['20'],q['22'],re.search('term=(\w+)',c)[1],(int(t[1]),int(t[2]))))
bad=0
for x,S,z,ax,az,n,k in P:
    assert k==(2+int(x//1000),3+int(z//1000));b=(x-14,x+14,z-14,z+14);T,_,N=topv.scene(spots.O,*b);T=T[np.array([not re.search('wire|_cat_',q) for q in N])];F=phys(*b);r=ok(T,F,L.Grid(T,(b[0],b[2],b[1],b[3])),L.Grid(F,(b[0],b[2],b[1],b[3])),(x,z),(ax,az),S,[])
    if r: bad+=1;print(n,round(x),round(z),r)
print('検査',len(P),'か所、問題',bad)
