# 新しい形（見た目＋当たり）をタイルごとに置く：B=Obj('sxz'); B.quad/box/tri…（世界座標）; B.save(O, sub)
import sys,os,re;sys.path[:0]=['/home/claude/yk','/home/claude/models'];_a=sys.argv;sys.argv=['x']
import numpy as np,geo,collections;from dem import center;sys.argv=_a
class Obj:
    def __init__(s,tag,sub='sw_land',fn=None): s.tag=tag;s.sub=sub;s.fn=fn or tag;s.V=collections.defaultdict(lambda:[[],[]]);s.H=collections.defaultdict(list);s.xml=collections.defaultdict(lambda:collections.defaultdict(list))
    def tri(s,a,b,c,col,hit=True,vis=True,n=None):
        q=np.array([a,b,c],float)
        if n is not None and np.cross(q[2]-q[0],q[1]-q[0])@np.array(n,float)<0: q=q[[0,2,1]]
        m=q.mean(0);k=(2+int(m[0]//1000),3+int(m[2]//1000))
        if vis: s.V[k][0].append(q);s.V[k][1].append(col)
        if hit: s.H[k].append(q)
    def quad(s,a,b,c,d,col,n,hit=True,vis=True): s.tri(a,b,c,col,hit,vis,n);s.tri(a,c,d,col,hit,vis,n)
    def box(s,c,ux,uz,hx,hz,y0,y1,col,hit=True,top=None,bot=False):   # 中心 c=(x,z)、向き ux,uz、半幅
        c=np.array(c,float);ux=np.array(ux,float);uz=np.array(uz,float);P=lambda i,j,y:np.array([*(c+ux*hx*i+uz*hz*j)[:1],y,(c+ux*hx*i+uz*hz*j)[1]]);sh=lambda k:tuple(min(255,int(v*k)) for v in col)
        for i,j,n,f in((1,0,ux,.92),(-1,0,-ux,.92),(0,1,uz,.84),(0,-1,-uz,.84)):
            if i: a,b=P(i,-1,y0),P(i,1,y0);d,e=P(i,-1,y1),P(i,1,y1)
            else: a,b=P(-1,j,y0),P(1,j,y0);d,e=P(-1,j,y1),P(1,j,y1)
            s.quad(a,b,e,d,sh(f),(n[0],0,n[1]),hit)
        s.quad(P(-1,-1,y1),P(1,-1,y1),P(1,1,y1),P(-1,1,y1),top or col,(0,1,0),hit)
        if bot: s.quad(P(-1,-1,y0),P(1,-1,y0),P(1,1,y0),P(-1,1,y0),sh(.7),(0,-1,0),hit)
    def tris(s,T,C,hit=True,vis=True):
        for t,c in zip(T,C):
            m=t.mean(0);k=(2+int(m[0]//1000),3+int(m[2]//1000))
            if vis: s.V[k][0].append(t);s.V[k][1].append(tuple(c))
            if hit: s.H[k].append(t)
    def add_xml(s,k,sec,x): s.xml[k][sec].append(x)
    def save(s,O):
        for k in set(s.V)|set(s.H)|set(s.xml):
            o=np.array([center(*k)[0],0,center(*k)[1]]);t=f'arid_island_{k[0]}_{k[1]}';f=f'{O}/data/tiles/{t}.xml';x=open(f).read();assert f'id="{s.tag}_v0"' not in x and f'id="{s.tag}_h0"' not in x,'もう入っている '+s.tag;os.makedirs(f'{O}/meshes/{s.sub}',exist_ok=True);I=collections.defaultdict(list)
            if s.V[k][0]:
                T=np.array(s.V[k][0])-o;C=np.array(s.V[k][1]).clip(0,255).astype(np.uint8)
                for i,a in enumerate(range(0,len(T),20000)): p=f'meshes/{s.sub}/{t}_{s.fn}_{i}.mesh';geo.write_mesh(T[a:a+20000],C[a:a+20000],f'{O}/{p}');I['meshes'].append(f'\t\t<mesh id="{s.tag}_v{i}" file_name="{p}">\n\t\t\t<transform/>\n\t\t</mesh>')
            if s.H[k]: V=geo.Soup();V.P=[q-o for q in s.H[k]];V.C=[(0,0,0)]*len(V.P);p=f'meshes/{s.sub}/{t}_{s.fn}.phys';geo.write_phys(V,f'{O}/{p}');I['physics_meshes'].append(f'\t\t<physics_mesh id="{s.tag}_h0" file_name="{p}">\n\t\t\t<transform/>\n\t\t</physics_mesh>')
            for q,v in s.xml[k].items(): I[q]+=v
            for q,v in I.items():
                b='\n'.join(v)
                if f'\t</{q}>' in x: x=x.replace(f'\t</{q}>',b+f'\n\t</{q}>',1)
                else: assert f'\t<{q}/>' in x,q;x=x.replace(f'\t<{q}/>',f'\t<{q}>\n{b}\n\t</{q}>',1)
            os.unlink(f);open(f,'w').write(x);print(s.tag,k,'三角形',len(s.V[k][0]),'当たり',len(s.H[k]),{q:len(v) for q,v in I.items()})
