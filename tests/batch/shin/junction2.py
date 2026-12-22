# 横須賀線の分岐を引き直す：本線と重なって長く並ぶのをやめ、はっきり分かれる形に。渡り線も短く
import sys,re,json,math;sys.path[:0]=['/home/claude/yk'];import numpy as np
OUT='/home/claude/out4';f=OUT+'/data/tiles/arid_island_24_6.xml';s=open(f).read();O=(22500.,3500.)
m=re.search(r'<train_tracks>([\s\S]*?)</train_tracks>',s);t=m[1];E=re.findall(r'[\t ]*<track\b[^>]*?(?:/>|>[\s\S]*?</track>)[\t ]*\r?\n?',t);ID=lambda e:re.search(r'\bid="([^"]*)"',e)[1];LK=lambda e:re.findall(r'<link\b[^>]*id="([^"]*)"',e)
def pos(e): g=lambda k:float((re.search(r'\b'+k+r'="([^"]*)"',e) or [0,0])[1]);return np.array([O[0]+g('30'),g('31'),O[1]+g('32')])
D={ID(e):e for e in E}
kill={'swt19_j137','swt20_j120'}|{f'swt19_{i}' for i in range(20)}|{f'swt20_{i}' for i in range(11)}|{k for k in D if k.startswith('swt25_')}
print('渡り線',sorted([(k,LK(D[k])) for k in D if k.startswith('swt25_')])[:3])
stub=sorted({x for k in kill for x in LK(D[k]) if x not in kill});P={k:pos(e) for k,e in D.items()};print(stub)
rel={}
def link(a,b): rel.setdefault(a,set()).add(b);rel.setdefault(b,set()).add(a)
# 分岐点を抜いた本線をつなぎ直す
for j in [k for k in kill if '_j' in k]:
    n=[x for x in LK(D[j]) if x.split('_')[0] in('swt1','swt2')]
    if len(n)==2: link(*n)
out=[]
for k,e in D.items():
    if k in kill: continue
    L=[x for x in LK(e) if x not in kill];L+=[x for x in rel.get(k,()) if x not in L];tr=re.search(r'<link\b',e)
    body=re.sub(r'[\t ]*<link\b[^>]*?/>[\t ]*\r?\n?','',e);one=(re.search(r'<link\b[^>]*?/>',e) or ['<link id="x"/>'])[0]
    ls=''.join('\t\t\t\t'+re.sub(r'id="[^"]*"',f'id="{x}"',one)+'\n' for x in L)
    body=re.sub(r'<links>[\s\S]*?</links>|<links\s*/>','<links>\n'+ls+'\t\t\t</links>',body) if '<links' in body else body.replace('</track>',ls+'\t\t</track>')
    out.append(body)
s=s[:m.start(1)]+'\n'+''.join(out)+'\t'+s[m.end(1):];open(f,'w').write(s)
# 新しい線
a=P['swt1_157'];b=P['swt20_11'];d=b-P['swt20_12'];d=np.array([d[0],d[2]]);d/=np.hypot(*d);p0=P['swt1_156'][[0,2]];u=a[[0,2]]-P['swt1_158'][[0,2]];u=-u/np.hypot(*u);A0=a[[0,2]];B0=b[[0,2]]
M=np.array([u,d]).T;q=np.linalg.solve(M,B0-A0);PI=A0+u*q[0];T=q[0];w=-d;th=math.acos(np.clip(u@w,-1,1));R=T/math.tan(th/2);print('交点',PI.round(1),'接線長',round(T,1),'角',round(math.degrees(th),1),'半径',round(R))
arc=[];n=np.array([-u[1],u[0]])*(1 if u[0]*w[1]-u[1]*w[0]>0 else -1);c=A0+n*R
for k in range(7): t_=th*k/6;arc.append(c-n*R*math.cos(t_)+u*R*math.sin(t_))
L=np.hypot(*(B0-arc[-1]));line=arc+[arc[-1]+w*x for x in np.linspace(0,L,max(3,int(L/8)))[1:]];S=np.r_[0,np.cumsum([np.hypot(*(y-x)) for x,y in zip(line[:-1],line[1:])])]
Y=lambda s_:5.08-.04*min(1,s_/40)
C=P['swt19_20'];N=np.array([-w[1],w[0]]);off=(C[[0,2]]-B0)@N;s1=S[-1]+(C[[0,2]]-B0)@w;s0=s1-66
def ramp(x): v=min(1,max(0,(x-s0)/(s1-s0)));return off*(2*v*v if v<.5 else 1-2*(1-v)**2)
at=lambda x:np.array([np.interp(x,S,[p[k] for p in line]) for k in(0,1)]) if x<=S[-1] else line[-1]+w*(x-S[-1])
pt=lambda p,y,wd=None:[round(float(p[0]-O[0]),2),round(float(p[1]-O[1]),2),round(y-.5,2),'ground']+([wd] if wd else [])
lf=1 if off>0 else -1
A=[pt(at(x),Y(x),[abs(ramp(x))+.0,0] if off>0 else [0,abs(ramp(x))]) for x in np.unique(np.r_[S,np.arange(s0,S[-1],8)])]
sb=np.linspace(s0,s1,12);Bp=[pt(at(x)+N*ramp(x),Y(x)) for x in sb]
i0,i1=146,152;X=[]
for k,x in enumerate(np.linspace(0,1,9)):
    pa=np.array([np.interp(i0+x*(i1-i0),range(140,157),[P[f'swt2_{i}'][c] for i in range(140,157)]) for c in(0,2)]);pb=np.array([np.interp(i0+1+x*(i1-i0),range(140,158),[P[f'swt1_{i}'][c] for i in range(140,158)]) for c in(0,2)]);v=2*x*x if x<.5 else 1-2*(1-x)**2;X.append(pt(pa*(1-v)+pb*v,5.08))
K=dict(snap='ends',exact=True,allowConflict=True,max=500)
o=[dict(op='openTile',name='arid_island_24_6',discard=True),dict(op='addNeighbor',tiles=[[0,-1]]),dict(op='drawTrack',points=A,note='分岐 本体',autoBridge=99,tunnels=[],**K),dict(op='drawTrack',points=Bp,terrain=False,note='もう一方',autoBridge=99,**K),dict(op='drawTrack',points=X,terrain=False,note='渡り線',autoBridge=99,**K),dict(op='save',to='mod',max=200)]
json.dump(o,open('/tmp/jn.json','w'));print('横ずれ',round(off,1),'分かれ始め',round(s0,1),'全長',round(S[-1],1))
