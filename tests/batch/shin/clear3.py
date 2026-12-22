# 線路の上（レールの上 0.3〜4.3 m、左右 ±1.6 m）に地形・トンネルの面が入っていないか。穴も細かく
import dem,sys,os,re,numpy as np,math
out=sys.argv[1];B='/home/claude/mod/'
import glob
for f in sorted(glob.glob(out+'/data/tiles/*.xml'))[int(sys.argv[2])::2]:
    s=open(f).read();n=os.path.basename(f)
    T=[]
    for p in [q for q in re.findall(r'file_name="(meshes/(?:sw_front|sw_coast|sw_port|sw_rails|sw_shin|sw_forest)/[^"]*\.mesh)"',s) if 'sw_rails' not in q or '_poles_' in q or '_swp' in q]:
        dem.M=out+'/' if os.path.exists(out+'/'+p) else B;T.append(dem.load(p)[0])
    if '<track ' not in s or not T: continue
    T=np.concatenate(T);lo=T.min(1);hi=T.max(1)
    P={};L=set();t=(re.search(r'<train_tracks>([\s\S]*?)</train_tracks>',s) or [0,''])[1]
    for e in re.finditer(r'<track\b([^>]*?)(/>|>([\s\S]*?)</track>)',t):
        i=re.search(r'\bid="([^"]*)"',e[1])[1];b=e[3] or '';g=lambda k:float((re.search(r'\b'+k+r'="([^"]*)"',b) or [0,0])[1]);P[i]=np.array([g('30'),g('31'),g('32')])
        for x in re.findall(r'<link\b[^>]*id="([^"]*)"',b): L.add(tuple(sorted((i,x))))
    bad=[];tot=0;nof=0
    for a,b in L:
        d=P[b]-P[a];l=math.hypot(d[0],d[2]);
        if l<.5: continue
        nx,nz=-d[2]/l,d[0]/l
        for u in np.arange(0,1,2/l):
            for o in(-1.6,0,1.6):
                q=P[a]+d*u;x,z=q[0]+nx*o,q[2]+nz*o;tot+=1
                m=np.where((lo[:,0]<=x)&(hi[:,0]>=x)&(lo[:,2]<=z)&(hi[:,2]>=z)&(hi[:,1]>q[1]-1.5))[0];fl=False
                for A,Bb,C in T[m]:
                    D=(Bb[2]-C[2])*(A[0]-C[0])+(C[0]-Bb[0])*(A[2]-C[2])
                    if abs(D)<1e-9: continue
                    l1=((Bb[2]-C[2])*(x-C[0])+(C[0]-Bb[0])*(z-C[2]))/D;l2=((C[2]-A[2])*(x-C[0])+(A[0]-C[0])*(z-C[2]))/D
                    if l1<0 or l2<0 or l1+l2>1: continue
                    y=l1*A[1]+l2*Bb[1]+(1-l1-l2)*C[1]
                    if q[1]+.3<y<q[1]+4.3: bad.append((round(x,1),round(z,1),round(y-q[1],2)))
                    if abs(y-q[1]+.5)<.3: fl=True
                if not fl and abs(x)<500 and abs(z)<500: nof+=1
    if bad: print(n,'標本',tot,'支障',len(bad),bad[:8],'道床なし',nof)
