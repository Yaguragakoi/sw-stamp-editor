# 町の通りの行き止まり：断ち切った端に、低い車止めと反射板を付ける。 python3 caps.py <out5>
import sys,os,re,glob,json,pickle,collections,math;O=sys.argv[1].rstrip('/');sys.path[:0]=['/home/claude/yk','/home/claude/shin','/home/claude/models','/home/claude/road'];sys.argv=['x']
import numpy as np,geo;from scipy.spatial import cKDTree;from ray import meshes;from dem import center;from shot import E,RO,RM,LO
ST=pickle.load(open('/home/claude/town/st.pkl','rb'));PZ=json.load(open('/home/claude/road/plaza.json'))
RP=np.concatenate([p.at(np.arange(0,p.L,1.),v) for p in [E]+RO+RM+[LO] for v in((-8,-4,0,4,8) if p.kind=='exp' else (-3.6,0,3.6))]);KR=cKDTree(RP)
Z=np.concatenate([np.array([np.array(p['c'])+np.array(p['d'])*u+np.array(p['o'])*v for u in np.arange(-p['b'],p['b']+1,2.) for v in(22,25,28,31)]) for p in PZ]);KZ=cKDTree(Z)
dn=lambda P:np.concatenate([a+(b-a)*np.linspace(0,1,max(2,int(np.hypot(*(b-a))/1.)+1))[:,None] for a,b in zip(P[:-1],P[1:])])
D=[dn(np.asarray(p,float)) for _,p in ST];A=np.concatenate(D);I=np.concatenate([np.full(len(d),i) for i,d in enumerate(D)]);KA=cKDTree(A);S=collections.defaultdict(lambda:(geo.Soup(),geo.Soup()));cache={};n=0;OP=pickle.load(open('/home/claude/town/open.pkl','rb'));KO=cKDTree(np.array(OP)) if len(OP) else None
def tops(p,y0=None):
    k=(2+int(p[0]//1000),3+int(p[1]//1000))
    if k not in cache:
        f=f'{O}/data/tiles/arid_island_{k[0]}_{k[1]}.xml';o=np.array([center(*k)[0],0,center(*k)[1]]);R=[np.asarray(t,float)[(np.asarray(c)[:,0] if np.asarray(c).ndim==3 else np.asarray(c))[:,:3].max(1)<96]+o for q,t,c in meshes(O,open(f).read(),r'sw_town')];cache[k]=np.concatenate(R) if R else np.zeros((0,3,3))
    T=cache[k];a,b,e=T[:,0],T[:,1],T[:,2];d=(b[:,2]-e[:,2])*(a[:,0]-e[:,0])+(e[:,0]-b[:,0])*(a[:,2]-e[:,2]);ok=np.abs(d)>1e-6
    with np.errstate(all='ignore'): l1=((b[:,2]-e[:,2])*(p[0]-e[:,0])+(e[:,0]-b[:,0])*(p[1]-e[:,2]))/d;l2=((e[:,2]-a[:,2])*(p[0]-e[:,0])+(a[:,0]-e[:,0])*(p[1]-e[:,2]))/d
    i=ok&(l1>=-1e-3)&(l2>=-1e-3)&(l1+l2<=1.001);h=l1[i]*a[i,1]+l2[i]*b[i,1]+(1-l1[i]-l2[i])*e[i,1];return float(h.max()) if len(h) else None
for j,(_,P_) in enumerate(ST):
    P_=np.asarray(P_,float)
    for e,f in((0,1),(-1,-2)):
        p=P_[e];t=p-P_[f];L=np.hypot(*t)
        if L<1e-6: continue
        t/=L;k=[q for q in KA.query_ball_point(p,4.6) if I[q]!=j]
        if KO is not None and KO.query(p)[0]<.6: continue   # 道や地面へ、段差なしで抜けられる端
        if k or KR.query(p)[0]<3.2 or KZ.query(p)[0]<3.4: continue
        c=p-t*.45;y=tops(p-t*.8);nn=np.array([-t[1],t[0]])
        if y is None: continue
        hw=3.5 if tops(p-t*.8+nn*3.2) is not None else 2.7;V,H=S[2+int(c[0]//1000),3+int(c[1]//1000)];n+=1;w=lambda u,h,v:(c[0]+nn[0]*u+t[0]*v,y+h,c[1]+nn[1]*u+t[1]*v)
        for m in range(4):
            u0,u1=-hw+m*hw/2,-hw+(m+1)*hw/2;col=(226,190,60) if m%2 else (58,60,64)
            for q,want in(([(u0,0,-.2),(u1,0,-.2),(u1,.5,-.2),(u0,.5,-.2)],-t),([(u0,-.6,.2),(u1,-.6,.2),(u1,.5,.2),(u0,.5,.2)],t),([(u0,.5,-.2),(u1,.5,-.2),(u1,.5,.2),(u0,.5,.2)],None)):
                wv=(0,1,0) if want is None else (want[0],0,want[1])
                for Q in(V,H): Q.quad(*[w(*x) for x in q],col,wv)
OD='/home/claude/out_caps';os.system('rm -rf '+OD);os.makedirs(OD+'/meshes/sw_town');INS={}
for (X,Y),(V,H) in S.items():
    o=np.array(center(X,Y));t=f'arid_island_{X}_{Y}'
    for Q in(V,H): Q.P=[np.asarray(p)-[o[0],0,o[1]] for p in Q.P]
    fs=geo.write_meshes(V,f'{OD}/meshes/sw_town/{t}_c1');geo.write_phys(H,f'{OD}/meshes/sw_town/{t}_c1.phys')
    INS[t]=dict(meshes=[f'\t\t<mesh id="sxc_{k}" file_name="meshes/sw_town/{os.path.basename(f)}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,f in enumerate(fs)],physics_meshes=[f'\t\t<physics_mesh id="sxc_ph" file_name="meshes/sw_town/{t}_c1.phys">\n\t\t\t<transform/>\n\t\t</physics_mesh>'])
json.dump(INS,open(OD+'/insert_caps.json','w'));print('通りの行き止まり',n,'通り',len(ST),'タイル',len(INS))
