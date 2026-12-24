# 沿線の小物：高架の桁と橋脚・架線・柱・文字・作業台・目印
import sys;sys.path[:0]=['/home/claude/trk','/home/claude/insp','/home/claude/town'];from trk import *;from obj import Obj;from chk import tris;import lib as LB,glyphs as GL
CON=(172,172,166);TOP=(136,132,126);STL=(150,156,162);WH=(238,238,234);YEL=(232,200,60);BLUE=(24,72,150);DRK=(70,72,76)
V3=lambda p,y=None:np.array([p[0],p[1] if y is None else y,p[2]])
def frame(P):
    P=np.asarray(P,float);d=np.gradient(P[:,XZ],axis=0);d/=np.hypot(*d.T)[:,None];return d,np.c_[d[:,1],-d[:,0]]          # 向き、右
def ground_at(O,q,ymax=1e9,skip=r'tracks|poles|wire|sign|_lt|sxt'):
    out=np.full(len(q),np.nan);import re as _r
    for k in {(2+int(a//1000),3+int(b//1000)) for a,b in q}:
        T,N=tris(O,k);m=np.array([not _r.search(skip,x) for x in N]);lo,hi=q.min(0)-5,q.max(0)+5;m&=(T[:,:,XZ].max(1)>lo).all(1)&(T[:,:,XZ].min(1)<hi).all(1);G=LB.Grid(T[m],(*(lo-9),*(hi+9)));s=(q//1000+[2,3]==k).all(1);h=G.tops(q[s],ymax);h[h<-900]=np.nan;out[s]=h
    return out
def wire(B,p,q,w=.035,c=(60,56,52)):
    d=(q-p)[XZ];d/=np.hypot(*d)+1e-9;n=np.array([-d[1],0,d[0]])*w/2;u=np.array([0,w/2,0])
    for o in(n,u): B.quad(p-o,q-o,q+o,p+o,c,(0,1,0) if o is n else (n[0],0,n[2]),False);B.quad(p-o,q-o,q+o,p+o,c,(0,-1,0) if o is n else (-n[0],0,-n[2]),False)
def beam(B,p,q,w,c=STL):   # 四角い棒（当たりなし）
    p=np.array(p,float);q=np.array(q,float);d=q-p;d/=np.linalg.norm(d);a=np.cross(d,[0,1,0] if abs(d[1])<.9 else [1,0,0]);a/=np.linalg.norm(a);b=np.cross(d,a);a*=w/2;b*=w/2
    for s,t in((a,b),(b,a)):
        for g in(1,-1): B.quad(p+g*s-t,q+g*s-t,q+g*s+t,p+g*s+t,c,g*s,False)
def text(B,t,o,face,H,c,mx=1e9):
    """o を中心に、face（水平の向き）から読める字"""
    g=np.asarray(GL.text(t))*H;w=np.ptp(g[:,:,0]);g=g*min(1,mx/w);n=np.array([face[0],0,face[1]]);r=np.array([-n[2],0,n[0]]);o=np.asarray(o,float);g[:,:,0]-=(g[:,:,0].min()+g[:,:,0].max())/2
    for q in g: B.tri(*[o+r*x+np.array([0,y,0]) for x,y in q],c,False,True,n)
TRK=None
def catenary(B,P,off=2.9,step=42,side=1,h=5.15,skip=()):
    """単線の架線：片持ちの柱（当たりなし）＋電線 2 本"""
    P=np.asarray(P,float);s=np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,XZ],axis=0).T))];n=max(1,int(round(s[-1]/step)));q=np.linspace(0,s[-1],n+1);A=np.stack([np.interp(q,s,P[:,i]) for i in range(3)],1);d,r=frame(A)
    for i,(p,rr) in enumerate(zip(A,r)):
        if i in skip: continue
        if TRK is not None:
            z=[g for g in(side,-side) if TRK.query((p[XZ]+rr*off*g))[0]>2.5]
            if not z: continue
            g=z[0]
        else: g=side
        b=p+np.array([rr[0],0,rr[1]])*off*g;beam(B,b-[0,.9,0],b+[0,7,0],.26);t=p+[0,h+1.2,0];beam(B,b+[0,h+1.3,0],t,.09);beam(B,b+[0,h-.1,0],p+[0,h+.12,0],.07)
    F=np.linspace(0,s[-1],n*3+1);C=np.stack([np.interp(F,s,P[:,i]) for i in range(3)],1)
    for i in range(len(C)-1): sg=lambda j:h+1.2-.55*(1-abs((j%3)-1.5)/1.5)*(1 if j%3 else 0);wire(B,C[i]+[0,h,0],C[i+1]+[0,h,0]);wire(B,C[i]+[0,sg(i),0],C[i+1]+[0,sg(i+1),0])
def deck(B,O,P,w=2.6,near=None,pier=24.,ok=None,ped=.22):
    """線路 P の下の高架：桁・欄干・橋脚。地面が近い所は擁壁。near(i,side)→欄干を省くか"""
    P=np.asarray(P,float);d,r=frame(P);R=np.c_[r[:,0],np.zeros(len(r)),r[:,1]];g=ground_at(O,P[:,XZ],None or 1e9) if False else np.array([ground_at(O,p[None,XZ],p[1]-.3)[0] for p in P]);H=P[:,1]-g;Y=lambda i,v,y:P[i]+R[i]*v+[0,y,0]
    s=np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,XZ],axis=0).T))];last=-pier*.5
    for i in range(len(P)-1):
        low=max(H[i],H[i+1])<2.6;bt=[-(max(1.7,H[j]+.5)) if low else -1.75 for j in(i,i+1)]
        if low: bt=[-(H[i]+.5) if np.isfinite(H[i]) else -2,-(H[i+1]+.5) if np.isfinite(H[i+1]) else -2]
        B.quad(Y(i,-w,-.53),Y(i+1,-w,-.53),Y(i+1,w,-.53),Y(i,w,-.53),TOP,(0,1,0))
        if not low: B.quad(Y(i,-w,bt[0]),Y(i+1,-w,bt[1]),Y(i+1,w,bt[1]),Y(i,w,bt[0]),(120,120,116),(0,-1,0))
        for sd in(-1,1):
            nn=(R[i][0]*sd,0,R[i][2]*sd);par=not(near and near(i,sd));tp=-.24 if par else -.53
            B.quad(Y(i,sd*w,bt[0]),Y(i+1,sd*w,bt[1]),Y(i+1,sd*w,tp),Y(i,sd*w,tp),(156,156,151),nn)
            if par: v=w-ped;B.quad(Y(i,sd*v,tp),Y(i+1,sd*v,tp),Y(i+1,sd*w,tp),Y(i,sd*w,tp),(196,196,190),(0,1,0));B.quad(Y(i,sd*v,-.53),Y(i+1,sd*v,-.53),Y(i+1,sd*v,tp),Y(i,sd*v,tp),(150,150,146),(-nn[0],0,-nn[2]))
        if not low and s[i]-last>=pier and (ok is None or ok(P[i])): B.box(P[i][XZ],d[i],r[i],.6,1.7,g[i]-1.2 if np.isfinite(g[i]) else P[i][1]-18,P[i][1]-1.7,CON);last=s[i]
    for i,sg in((0,-1),(len(P)-1,1)): B.quad(Y(i,-w,-1.75),Y(i,w,-1.75),Y(i,w,-.53),Y(i,-w,-.53),CON,(d[i][0]*sg,0,d[i][1]*sg))
def marker(B,p,name,n):
    k=(2+int(p[0]//1000),3+int(p[2]//1000));c=center(*k)
    B.add_xml(k,'tile_markers',f'\t\t<markers id="{B.tag}_s{n}" marker_type="5" icon="1">\n\t\t\t<transform 30="{p[0]-c[0]:.3f}" 31="{p[1]+.25:.3f}" 32="{p[2]-c[1]:.3f}"/>\n\t\t</markers>');B.add_xml(k,'tile_markers',f'\t\t<markers id="{B.tag}_n{n}" marker_type="13" string_data="{name}" icon="1">\n\t\t\t<transform 30="{p[0]-c[0]:.3f}" 31="{p[1]+15:.3f}" 32="{p[2]-c[1]:.3f}"/>\n\t\t</markers>')
def lamp(B,p,n,c=(7,6.8,6),r=10):
    k=(2+int(p[0]//1000),3+int(p[2]//1000));o=center(*k);B.add_xml(k,'lights_omni',f'\t\t<light id="{B.tag}lt{n}" radius="{r}" is_render_halo="true">\n\t\t\t<transform 30="{p[0]-o[0]:.3f}" 31="{p[1]:.3f}" 32="{p[2]-o[1]:.3f}"/>\n\t\t\t<color x="{c[0]}" y="{c[1]}" z="{c[2]}"/>\n\t\t</light>')
def bench(B,b,front,area,u,num,size=(5,6,25)):
    """作業台 b（床の高さ、front＝正面の水平の向き）と、線路の上の編集範囲 area（中心）。u＝線路の向き"""
    k=(2+int(b[0]//1000),3+int(b[2]//1000));assert k==(2+int(area[0]//1000),3+int(area[2]//1000)),'作業台と範囲が別のタイル';c=np.array([center(*k)[0],0,center(*k)[1]]);a=np.asarray(area)-c;Z=np.asarray(front,float);X=np.array([Z[1],-Z[0]]);q=np.asarray(b)+[0,.943,0]-c;t=B.tag
    m=f'00="{X[0]:.6f}" 02="{X[1]:.6f}" 20="{Z[0]:.6f}" 22="{Z[1]:.6f}" 30="{q[0]:.4f}" 31="{q[1]:.4f}" 32="{q[2]:.4f}"'
    B.add_xml(k,'edit_areas',f'\t\t<edit_area id="{t}_{num}_edit" grid_size="7">\n\t\t\t<transform 00="{u[1]:.6f}" 02="{-u[0]:.6f}" 20="{u[0]:.6f}" 22="{u[1]:.6f}" 30="{a[0]:.4f}" 31="{a[1]:.4f}" 32="{a[2]:.4f}"/>\n\t\t\t<size x="{size[0]}" y="{size[1]}" z="{size[2]}"/>\n\t\t</edit_area>')
    B.add_xml(k,'meshes',f'\t\t<mesh id="{t}_{num}_bench" file_name="meshes/workbench.mesh">\n\t\t\t<transform {m}/>\n\t\t</mesh>');B.add_xml(k,'physics_meshes',f'\t\t<physics_mesh id="{t}_{num}_benchphys" file_name="meshes/workbench_phys.phys">\n\t\t\t<transform {m}/>\n\t\t</physics_mesh>')
    B.add_xml(k,'interactables',f'\t\t<interactable id="{t}_{num}_interact" target_object_id="{t}_{num}_edit" label="Workbench" interact_type="2">\n\t\t\t<transform 30="{q[0]:.4f}" 31="{q[1]:.4f}" 32="{q[2]:.4f}"/>\n\t\t\t<size x="1.9" y="1.9" z="1.9"/>\n\t\t</interactable>')
def clear(O,k,rx,test,dry=False):
    """test(xz の配列)→真 の頂点を持つ部品を、見た目と当たりから消す（家・田んぼ・木）"""
    from delcomp import rphys,wphys
    x=open(f'{O}/data/tiles/arid_island_{k[0]}_{k[1]}.xml').read();o=np.array([center(*k)[0],0,center(*k)[1]])
    for p in sorted(set(re.findall(r'file_name="(meshes/[^"]*)"',x))):
        if not re.search(rx,p) or not os.path.exists(O+'/'+p): continue
        me=p.endswith('.mesh')
        if me: dem.M=O+'/';T,C=dem.load(p);T=np.asarray(T,float);C=np.asarray(C);C=(C[:,0] if C.ndim==3 else C)[:,:3]
        else: T=np.concatenate(rphys(O+'/'+p)).astype(float)
        if not len(T): continue
        uq,ix,n,lb=comps(T+o,2);lo=np.full((n,3),1e9);hi=-lo;np.minimum.at(lo,lb,uq);np.maximum.at(hi,lb,uq);big=np.hypot(*(hi-lo)[:,[0,2]].T)<70;b=np.zeros(n,bool);b[lb[test(uq[:,XZ])]]=True;b&=big;bx=np.zeros(len(uq),bool)
        for i in np.where(b)[0]: bx|=(uq[:,0]>lo[i,0]-.3)&(uq[:,0]<hi[i,0]+.3)&(uq[:,2]>lo[i,2]-.3)&(uq[:,2]<hi[i,2]+.3)&(uq[:,1]>lo[i,1]-1)&(uq[:,1]<hi[i,1]+9)
        full=np.ones(n,bool);np.logical_and.at(full,lb,bx);b|=full&big;m=b[lb[ix[:,0]]]
        if not m.any(): continue
        print('  どける',p[-24:],int(b.sum()),'部品',int(m.sum()),'枚')
        if dry: continue
        os.unlink(O+'/'+p)
        if me: geo.write_mesh(T[~m],C[~m].astype(np.uint8),O+'/'+p)
        else: A=T[~m];wphys([A[i:i+20000] for i in range(0,len(A),20000)],O+'/'+p)

def alltracks(T): return __import__('scipy.spatial',fromlist=['x']).cKDTree(np.concatenate([np.linspace(T.p[a],T.p[b],10)[:,XZ] for a,b in T.segs()]))
