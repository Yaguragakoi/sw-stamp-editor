# 分岐で2本の線路がほぼ重なったまま続く長さを測る。 python3 flat.py <out>
import sys,re,glob,numpy as np
OUT=sys.argv[1] if len(sys.argv)>1 else '/home/claude/out4'
for f in sorted(glob.glob(OUT+'/data/tiles/arid_island_*_*.xml')):
    m=re.search(r'island_(\d+)_(\d+)\.xml',f)
    if not m: continue
    X=(int(m[1])-2)*1000+500;Z=(int(m[2])-3)*1000+500;s=open(f,errors='replace').read();t=re.search(r'<train_tracks>([\s\S]*?)</train_tracks>',s)
    if not t: continue
    P={};N={}
    for e in re.finditer(r'<track\b([^>]*?)(/>|>([\s\S]*?)</track>)',t[1]):
        b=e[3] or '';i=re.search(r'\bid="([^"]*)"',e[1])[1];g=lambda k:float((re.search(r'\b'+k+r'="([^"]*)"',b) or [0,0])[1]);P[i]=np.array([X+g('30'),Z+g('32')]);N[i]=re.findall(r'<link\b[^>]*id="([^"]*)"',b)
    def walk(a,b,L=90):
        o=[P[a],P[b]];d=0
        while d<L:
            n=[c for c in N[b] if c!=a and c in P]
            if not n: break
            v=P[b]-P[a];c=max(n,key=lambda c:(P[c]-P[b])@v/np.hypot(*(P[c]-P[b])+1e-9)/np.hypot(*v+1e-9));d+=np.hypot(*(P[c]-P[b]));a,b=b,c;o.append(P[b])
        o=np.array(o);s=np.r_[0,np.cumsum(np.hypot(*np.diff(o,axis=0).T))];q=np.arange(0,s[-1],1.);return np.c_[np.interp(q,s,o[:,0]),np.interp(q,s,o[:,1])]
    for j,n in N.items():
        n=[c for c in n if c in P]
        for x in range(len(n)):
            for y in range(x+1,len(n)):
                u,v=P[n[x]]-P[j],P[n[y]]-P[j]
                if u@v<=0: continue
                A=walk(j,n[x]);B=walk(j,n[y]);D=np.hypot(A[:,None,0]-B[None,:,0],A[:,None,1]-B[None,:,1]).min(1);k=np.argmax(D>1.) if (D>1.).any() else len(D);k2=np.argmax(D>3) if (D>3).any() else len(D)
                if k>19: print(m[1]+'_'+m[2],j,P[j].round(),'重なり',k,'m  3m 離れるまで',k2)
