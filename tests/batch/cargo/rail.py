import sys;sys.path.insert(0,'/home/claude/cargo');from spots import *;import collections
R={}
for n in 'sumi suit yoky ngyy'.split():
    y=json.load(open(f'y_{n}.json'));o,u,e=map(np.array,(y['o'],y['u'],y['e']));S=y['S'];w=lambda a,d:o+u*a+e*d
    c=np.array([w(0,0),w(y['L']+30,0),w(0,52),w(y['L']+30,52)]);b=(c[:,0].min()-5,c[:,0].max()+5,c[:,1].min()-5,c[:,1].max()+5)
    T,_,N=topv.scene(O,*b);k=np.array([not re.search('wire|_cat_',x) for x in N]);T=T[k];F=phys(*b);G=L.Grid(T,(b[0],b[2],b[1],b[3]));GP=L.Grid(F,(b[0],b[2],b[1],b[3]));print(n,len(T),len(F),list(MISS)[:4],end=' ')
    A=[];why=collections.Counter();a=100.
    while a<y['L']-6:
        r=ok(T,F,G,GP,w(a,5.55),u,S,A);why[r]+=1
        if not r: A.append(w(a,5.55));a+=9.4
        else: a+=.5
    R[n]=[[*map(float,p)] for p in A];print(len(A),dict(why),[round(float((p-o)@u)) for p in A])
json.dump(R,open('rail_spots.json','w'))
