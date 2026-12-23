# 地形の段差のすき間（横から向こうが見える所）を、縁からたらした壁でふさぐ。道路・線路の通る所には張らない → out_curt
import sys,os,json,subprocess;O=sys.argv[1].rstrip('/');sys.path[:0]=['/home/claude/yk','/home/claude/models','/home/claude/shin','/home/claude/road']
os.system('rm -rf /tmp/insp_'+os.path.basename(O));print(subprocess.run([sys.executable,'/home/claude/insp/crack.py',O],capture_output=True,text=True,cwd='/home/claude/insp').stdout[:200])
sys.argv=['x'];import numpy as np,geo;import base as shb;from scipy.spatial import cKDTree;from shot import E as _E,RO as _RO,RM as _RM,LO as _LO
S=shb.rails(O+'/');R=np.concatenate([S[:,0]+(S[:,1]-S[:,0])*u for u in np.linspace(0,1,9)]);RW=np.full(len(R),2.6);A=[R];W=[RW]
for p in [_E]+_RO+_RM+[_LO]: q=np.arange(0,p.L,1.5);a=p.at(q);A.append(np.c_[a[:,0],p.h(q),a[:,1]]);W.append(np.full(len(q),float(p.W)+.6))
A=np.concatenate(A);W=np.concatenate(W);K=cKDTree(A[:,[0,2]]);INS={};n=0;sk=0
J=json.load(open('/tmp/crack.json'));od='/home/claude/out_curt';os.system('rm -rf '+od);os.makedirs(od+'/meshes/sw_coast')
for t,v in J.items():
    X,Y=map(int,t.split('_'));o=np.array([(X-2)*1000+500.,0,(Y-3)*1000+500.]);V=geo.Soup()
    for r in v:
        p=np.array(r[:3]);lo,hi=max(r[3],r[4]-8),r[4];e=np.array(r[7:10])*.54;c=tuple(int(x*.93) for x in r[10:13]);y0=lo-.35;y1=p[1]+.02
        if y1-y0<.2: continue
        if any(np.hypot(*(A[i][[0,2]]-p[[0,2]]))<W[i] and y1>A[i,1]-.25 and y0<A[i,1]+4.6 for i in K.query_ball_point(p[[0,2]],11)):
            y1_=min((A[i,1]-.3 for i in K.query_ball_point(p[[0,2]],11) if np.hypot(*(A[i][[0,2]]-p[[0,2]]))<W[i]),default=y1)
            if y1_-y0<.25 or y1_<p[1]-3.5: sk+=1;continue
            y1=y1_
        a=p-e-o;b=p+e-o;nn=(e[2],0,-e[0]);dy=min(0.,y1-p[1])
        q=[(a[0],y0,a[2]),(b[0],y0,b[2]),(b[0],b[1]+dy+.02,b[2]),(a[0],a[1]+dy+.02,a[2])]
        V.quad(*q,c,nn);V.quad(*q,c,tuple(-x for x in nn));n+=1
    if not V.P: continue
    nm=f'arid_island_{t}';fs=geo.write_meshes(V,f'{od}/meshes/sw_coast/{nm}_k1');geo.write_phys(V,f'{od}/meshes/sw_coast/{nm}_k1.phys')
    INS[nm]=dict(meshes=[f'\t\t<mesh id="sxk_{k}" file_name="meshes/sw_coast/{os.path.basename(f)}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,f in enumerate(fs)],physics_meshes=[f'\t\t<physics_mesh id="sxk_ph" file_name="meshes/sw_coast/{nm}_k1.phys">\n\t\t\t<transform/>\n\t\t</physics_mesh>'])
json.dump(INS,open(od+'/insert_curt.json','w'));print('ふさいだ',n,'よけた',sk,len(INS),'タイル')
