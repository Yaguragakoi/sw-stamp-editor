# 分岐の枝を早く開く（開き始めが浅すぎると、切り替えても同じほうへ行く）。指定した分岐だけ。 switch.py <out>
import sys,re,os;sys.path[:0]=['/home/claude/insp','/home/claude/yk'];import graph,numpy as np;from dem import center
O=sys.argv[1].rstrip('/');N=graph.load(O);TG=[(((6,9),'swt1_290'),((6,9),'swt1_289'),((6,9),'swt1_328'))];SL=np.tan(np.radians(3.4))
def path(a,b,n=16):
    I=[a,b]
    for _ in range(n):
        f=[x for x in N[I[-1]][1] if x!=I[-2]]
        if not f: break
        v=N[I[-1]][0]-N[I[-2]][0];I.append(max(f,key=lambda x:(N[x][0]-N[I[-1]][0])@v/np.linalg.norm(N[x][0]-N[I[-1]][0])))
    return I
for J,m,b in TG:
    M=np.array([N[i][0] for i in path(J,m)]);I=path(J,b);s=0.;mv={}
    for a,i in zip(I,I[1:]):
        s+=float(np.hypot(*(N[i][0]-N[a][0])[[0,2]]));p=N[i][0];q=min((M[k]+np.clip((p-M[k])@(M[k+1]-M[k])/((M[k+1]-M[k])@(M[k+1]-M[k])),0,1)*(M[k+1]-M[k]) for k in range(len(M)-1)),key=lambda q:np.linalg.norm(p-q));d=(p-q)[[0,2]];o=np.hypot(*d);z=np.clip((s-8)/44,0,1);w=.42*(1-z*z*(3-2*z))
        if w>.004: mv[i]=d/o*w
        else: break
    for i,d in mv.items():
        f=f'{O}/data/tiles/arid_island_{i[0][0]}_{i[0][1]}.xml';x=open(f).read();c=center(*i[0]);r=re.compile(r'(<track id="'+i[1]+r'"[^>]*>\s*<transform[^>]*?30=")([^"]*)("[^>]*?32=")([^"]*)(")');assert len(r.findall(x))==1;x=r.sub(lambda m:f'{m[1]}{float(m[2])+d[0]:.3f}{m[3]}{float(m[4])+d[1]:.3f}{m[5]}',x);os.unlink(f);open(f,'w').write(x);print(i,'ずらした',np.hypot(*d).round(2))
