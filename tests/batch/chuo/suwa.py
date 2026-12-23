# 諏訪湖：もとの高さのまま、湖の形に浅く凹ませて、水の色の板を敷く
import sys;sys.path[:0]=['/home/claude/models','/home/claude/chuo']
from bowl import *
import re,os,json,geo,shore,shapely
src=open('/home/claude/chuo/suwa_carve.py').read();exec(src)
def color(D,DC,ch,st,rng):
    e=bowl(D.mean(1)[:,[0,2]]+COFF[0])[1];col=DC.copy();G=rng.uniform(.95,1.05,len(D))[:,None]
    for k,v in ((ch&(e>=0),(150,150,112)),(ch&(e<1.5),(46,84,112))): col[k]=np.clip(np.array(v)*G[k],0,255)
    return col
COFF=[None]
if __name__=='__main__':
    carve(bowl,[(X,Y) for X in(18,19,20) for Y in(11,12,13)],'rsuwa',14,7,color)
    # 水の板：岸から沖へ、明るい青 → 紺。わずかなむら
    V=geo.Soup();P=geo.Soup();rng=np.random.default_rng(3);y0=LY+.35;R=[LK.buffer(.4)]+[LK.buffer(-k) for k in(5,14,28,48,74)];C=[(74,136,160),(58,118,150),(44,98,136),(34,80,122),(27,64,106),(22,52,92)]
    for i,g in enumerate(R):
        g2=g.difference(R[i+1]) if i+1<len(R) else g
        gs=[g2] if g2.geom_type=='Polygon' else list(g2.geoms)
        for q in gs:
            q=shapely.segmentize(q,9.)
            for t in shapely.constrained_delaunay_triangles(q).geoms:
                a=np.array(t.exterior.coords)[:3];k=rng.uniform(.965,1.035);c=tuple(int(min(255,x*k)) for x in C[i]);w=[(a[j][0],y0,a[j][1]) for j in range(3)];V.tri(*w,c,(0,1,0));P.tri(*w,c,(0,1,0))
    od='/home/claude/out_suwa';os.system('rm -rf '+od);os.makedirs(od+'/meshes/sw_shin');INS={}
    for S_,K in((V,'v'),(P,'p')):
        T=np.array(S_.P);C_=S_.C;kx=np.floor(T.mean(1)[:,[0,2]]/1000).astype(int)
        for k in {tuple(x) for x in kx}:
            m=np.where((kx==k).all(1))[0];t=f'arid_island_{k[0]+2}_{k[1]+3}';Q=geo.Soup();Q.P=[T[j]-[k[0]*1000+500.,0,k[1]*1000+500.] for j in m];Q.C=[C_[j] for j in m];I=INS.setdefault(t,dict(meshes=[],physics_meshes=[]))
            if K=='v': fs=geo.write_meshes(Q,f'{od}/meshes/sw_shin/{t}_su1');I['meshes']=[f'\t\t<mesh id="swz_su_{j}" file_name="meshes/sw_shin/{os.path.basename(f)}">\n\t\t\t<transform/>\n\t\t</mesh>' for j,f in enumerate(fs)]
            else: geo.write_phys(Q,f'{od}/meshes/sw_shin/{t}_su1.phys');I['physics_meshes']=[f'\t\t<physics_mesh id="swz_su_ph" file_name="meshes/sw_shin/{t}_su1.phys">\n\t\t\t<transform/>\n\t\t</physics_mesh>']
    json.dump(INS,open(od+'/insert_suwa.json','w'));print('湖',len(V.P),list(INS))
