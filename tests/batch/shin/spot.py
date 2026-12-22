# 坑口のまわりに残った地形の切れ端（立った面）だけを、指定した所で取り除く
from cutlib import *
for t,x,z in [('19_6',-44,164)]:
    f=f'{out}/data/tiles/arid_island_{t}.xml';s=open(f).read();M=meshes(out,s,'sw_roads');T=np.concatenate([m[1] for m in M]).astype(float);C=np.concatenate([m[2] for m in M]);C=(C[:,0] if C.ndim==3 else C)[:,:3].astype(int)
    SEG=[(a,b) for a,b in tracks(s) if np.hypot((a[0]+b[0])/2-x,(a[2]+b[2])/2-z)<14 and np.hypot(*(b-a)[[0,2]])>.2];NT=[];NC=[];cut=0
    N_=np.cross(T[:,2]-T[:,0],T[:,1]-T[:,0]);st=np.abs(N_[:,1])/(np.linalg.norm(N_,axis=1)+1e-9)<.55;g=G_(C)&st&(np.hypot(T.mean(1)[:,0]-x,T.mean(1)[:,2]-z)<40)
    P=[T[i] for i in np.where(g)[0]];PC=[C[i] for i in np.where(g)[0]]
    for a,b in SEG:
        d=b-a;l=np.linalg.norm(d);tt=d/l;N=np.array([-d[2],0,d[0]])/np.hypot(d[0],d[2]);U=np.cross(tt,N);U=U if U[1]>0 else -U
        PL=[(tt,tt@a-.3),(-tt,-(tt@a)-l-.3),(N,N@a-6.4),(-N,-(N@a)-6.4),(U,U@a+.2),(-U,-(U@a)-7.2)];Q=[];QC=[]
        for p,c in zip(P,PC):
            ins=[p[0],p[1],p[2]]
            for q in PL:
                ins=clip(ins,*q,1)
                if len(ins)<3: break
            if len(ins)<3: Q.append(p);QC.append(c);continue
            cut+=1
            for r in subtract(p,PL) or []:
                for j in range(1,len(r)-1): Q.append(np.array([r[0],r[j],r[j+1]]));QC.append(c)
        P,PC=Q,QC
    T=np.concatenate([T[~g],np.array(P)]);C=np.concatenate([C[~g],np.array(PC)]);base=re.sub(r'\.mesh$','',M[0][0]);base=re.sub(r'(_r[a-z0-9]+)$',r'\1x',base);fs=[]
    for q,t0 in enumerate(range(0,len(T),21840)): fn=base+(f'_{q}' if q else '')+'.mesh';geo.write_mesh(T[t0:t0+21840],C[t0:t0+21840].astype(np.uint8),out+'/'+fn);fs.append(fn)
    S_=geo.Soup();S_.P=list(T);S_.C=[(0,0,0)]*len(T);geo.write_phys(S_,out+'/'+base+'.phys')
    s=re.sub(r'[\t ]*<mesh id="mesh0_\d+"[^>]*>[\s\S]*?</mesh>[\t ]*\r?\n?','',s).replace(M[0][0],fs[0])
    if len(fs)>1: s=re.sub(r'(<mesh id="mesh0"[^>]*>[\s\S]*?</mesh>)',lambda m_:m_[1]+''.join(f'\n\t\t<mesh id="mesh0_{k}" file_name="{p}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,p in enumerate(fs[1:],1)),s,count=1)
    s,k=re.subn(r'file_name="meshes/sw_(?:roads|real)/[^"]*\.phys"',f'file_name="{base}.phys"',s);assert k==1;open(f,'w').write(s);print(t,'切った',cut,fs)
