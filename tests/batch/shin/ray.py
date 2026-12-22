# 線路に沿って車両の断面を走らせ、地形・トンネル・置き物に当たらないか（縦の壁も見つける）
import sys,os,re,glob;sys.path[:0]=['/home/claude/yk','/home/claude/shin']
import numpy as np,dem
from dem import center
def tracks(s):
    P={};L=set();t=(re.search(r'<train_tracks>([\s\S]*?)</train_tracks>',s) or ['',''])[1]
    for e in re.finditer(r'<track\b([^>]*?)(/>|>([\s\S]*?)</track>)',t):
        i=re.search(r'\bid="([^"]*)"',e[1])[1];b=e[3] or '';g=lambda k:float((re.search(r'\b'+k+r'="([^"]*)"',b) or [0,0])[1]);P[i]=np.array([g('30'),g('31'),g('32')])
        for x in re.findall(r'<link\b[^>]*id="([^"]*)"',b): L.add(tuple(sorted((i,x))))
    return [(P[a],P[b]) for a,b in L if a in P and b in P]
def xform(e):
    M=np.eye(4)
    for r,c,v in re.findall(r'\b([0-3])([0-3])="([^"]*)"',e): M[int(r),int(c)]=float(v)
    return M
def meshes(out,s,pat,B='/home/claude/mod/'):
    r=[]
    for p,e in re.findall(r'<mesh [^>]*file_name="(meshes/(?:'+pat+r')/[^"]*\.mesh)"[^>]*>\s*<transform([^>]*)/>',s):
        if not os.path.exists(out+'/'+p) and not os.path.exists(B+p): continue
        dem.M=out+'/' if os.path.exists(out+'/'+p) else B;t,c=dem.load(p)
        if '"' in e: M=xform(e);t=t@M[:3,:3]+M[3,:3]
        r.append((p,t,c))
    return r
def hits(SEG,T,R=((-1.3,1.),(0,1.),(1.3,1.),(-1.3,3.2),(0,3.8),(1.3,3.2))):
    lo=T.min(1);hi=T.max(1);H=[]
    for a,b in SEG:
        d=b-a;l=np.hypot(d[0],d[2])
        if l<.2: continue
        N=np.array([-d[2],0,d[0]])/l;mn=np.minimum(a,b)-[1.6,-.6,1.6];mx=np.maximum(a,b)+[1.6,4.2,1.6]
        m=np.where(((lo<=mx)&(hi>=mn)).all(1))[0]
        if not len(m): continue
        A=T[m];e1=A[:,1]-A[:,0];e2=A[:,2]-A[:,0];p=np.cross(d,e2);D=(e1*p).sum(1);ok=np.abs(D)>1e-9
        for v,h in R:
            o=a+N*v+[0,h,0];t=o-A[:,0]
            with np.errstate(all='ignore'):
                u=(t*p).sum(1)/D;q=np.cross(t,e1);w=(d*q).sum(1)/D;k=(e2*q).sum(1)/D
            z=np.where(ok&(u>=0)&(w>=0)&(u+w<=1)&(k>=0)&(k<=1))[0]
            for i in z: H.append((m[i],o+d*k[i],v,h))
    return H
if __name__=='__main__':
    out=sys.argv[1].rstrip('/');pat=sys.argv[3] if len(sys.argv)>3 else 'sw_roads|sw_real'
    F={os.path.basename(f):f for b in('/home/claude/mod',out) for f in glob.glob(b+'/data/tiles/*.xml')}
    for n in sorted(F)[int(sys.argv[2])::2]:
        s=open(F[n]).read()
        if '<track ' not in s: continue
        M=meshes(out,s,pat)
        if not M: continue
        T=np.concatenate([m[1] for m in M]);C=np.concatenate([m[2] for m in M]);C=C[:,0] if C.ndim==3 else C;src=np.concatenate([[k]*len(m[1]) for k,m in enumerate(M)])
        H=hits(tracks(s),T)
        if H:
            m_=re.search(r'_(\d+)_(\d+)',n);o=center(int(m_[1]),int(m_[2]));G={}
            for i,p,v,h in H: G.setdefault((round((p[0]+o[0])/12),round((p[2]+o[1])/12)),[]).append((tuple(int(c) for c in C[i][:3]),os.path.basename(M[src[i]][0])[-14:],v,h,tuple((p+[o[0],0,o[1]]).round(1))))
            for g in G.values(): print(n[12:-4],len(g),g[0][:2],[x[2:4] for x in g][:4],[float(q) for q in g[0][4]])
