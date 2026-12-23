import os,json,numpy as np,geo
from dem import center
def emit(V,OD,sub,pre,name,extra=None):
    os.system('rm -rf '+OD);os.makedirs(f'{OD}/meshes/{sub}');INS={};S={}
    for w,D in((0,V.V),(1,V.P)):
        for t,c in zip(D.P,D.C): t=np.asarray(t,float);m=t.mean(0);k=(2+int(m[0]//1000),3+int(m[2]//1000));q=S.setdefault((k,w),geo.Soup());o=center(*k);q.P.append(t-[o[0],0,o[1]]);q.C.append(c)
    for (k,w),q in S.items():
        t=f'arid_island_{k[0]}_{k[1]}';I=INS.setdefault(t,{})
        if w: geo.write_phys(q,f'{OD}/meshes/{sub}/{t}_{pre}.phys');I['physics_meshes']=[f'\t\t<physics_mesh id="{pre}_ph" file_name="meshes/{sub}/{t}_{pre}.phys">\n\t\t\t<transform/>\n\t\t</physics_mesh>']
        else: I['meshes']=[f'\t\t<mesh id="{pre}_{i}" file_name="meshes/{sub}/{os.path.basename(f)}">\n\t\t\t<transform/>\n\t\t</mesh>' for i,f in enumerate(geo.write_meshes(q,f'{OD}/meshes/{sub}/{t}_{pre}'))]
    for i,(x,y,z,rr,c) in enumerate(V.LT): k=(2+int(x//1000),3+int(z//1000));o=center(*k);INS.setdefault(f'arid_island_{k[0]}_{k[1]}',{}).setdefault('lights_omni',[]).append(f'\t\t<light id="{pre}_l{i}" radius="{rr}" is_render_halo="true">\n\t\t\t<transform 30="{x-o[0]:.3f}" 31="{y:.3f}" 32="{z-o[1]:.3f}"/>\n\t\t\t<color x="{c[0]}" y="{c[1]}" z="{c[2]}"/>\n\t\t</light>')
    for t,I in(extra or {}).items():
        for a,b in I.items(): INS.setdefault(t,{}).setdefault(a,[]).extend(b)
    json.dump(INS,open(f'{OD}/insert_{name}.json','w'),ensure_ascii=False);print('三角形',len(V.V.P),'当たり',len(V.P.P),'灯',len(V.LT),sorted(INS))
