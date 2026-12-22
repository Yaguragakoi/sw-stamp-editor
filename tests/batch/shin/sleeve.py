# トンネルの坑口の板と内張りの間のすき間（空が見える）を、外側から囲う筒でふさぐ。当たり判定なし
import sys;sys.path[:0]=['/home/claude/yk','/home/claude/models']
from ray import *;import geo,json,collections
out,od=sys.argv[1].rstrip('/'),sys.argv[2];INS={};os.system('rm -rf '+od);os.makedirs(od+'/meshes/sw_shin');tot=0
for f in sorted(glob.glob(out+'/data/tiles/*.xml')):
    s=open(f).read();n=os.path.basename(f)[:-4]
    if '<track ' not in s: continue
    M=meshes(out,s,'sw_roads')
    if not M: continue
    T=np.concatenate([m[1] for m in M]).astype(float);C=np.concatenate([m[2] for m in M]);C=(C[:,0] if C.ndim==3 else C)[:,:3].astype(int)
    li=np.abs(C-[152,150,142]).max(1)<=1
    if not li.any(): continue
    Li=T[li];gr=(np.abs(C[:,0]-C[:,2])<16)&~li&(np.abs(C-[62,86,50]).max(1)>3);Gr=T[gr];Nn=np.cross(Gr[:,2]-Gr[:,0],Gr[:,1]-Gr[:,0]);Ar=np.linalg.norm(Nn,axis=1)/2;Nn/=(2*Ar[:,None]+1e-9)
    LV=Li.reshape(-1,3);V=geo.Soup();done=[]
    for a,b in tracks(s):
        for p,q in((a,b),(b,a)):
            d=q-p;l=np.hypot(d[0],d[2])
            if l<.3: continue
            t=np.array([d[0],0,d[2]])/l;N=np.array([-t[2],0,t[0]])
            for u in np.arange(0,l,1.):
                c=p+d*u/l;r=LV-c;al=r@t;la=r@N;h=r[:,1]
                m=(np.abs(la)<9.5)&(h>-1.5)&(h<11)
                fr=m&(al>0)&(al<1.2);bk=m&(al<=0)&(al>-3.2)
                if fr.sum()<3 or bk.any() or al[fr].size==0: continue
                s0=al[fr].min()
                if any(np.hypot(*(c-e)[[0,2]])<7 for e in done): continue
                # 坑口の板：線路に直角な灰色の面
                g=Gr.mean(1)-c;ga=g@t;ok=(np.abs(Nn@t)>.9)&(ga<s0+.3)&(ga>s0-6)&(np.abs(g@N)<10)&(g[:,1]>4)&(g[:,1]<13)
                fa=(np.average(ga[ok],weights=Ar[ok]) if ok.any() else s0-1.2)
                st=m&(al>=s0-.05)&(al<s0+1.2);v0,v1,h1=la[st].min()-1.1,la[st].max()+1.1,h[st].max()+1.1
                done.append(c);A,B=max(fa,s0)+.04,s0+2.6;K=lambda x,v,y:c+t*x+N*v+np.array([0,y,0]);col=(118,116,110)
                if B-A<.1: continue
                V.quad(K(A,v0,-1),K(B,v0,-1),K(B,v0,h1),K(A,v0,h1),col,N);V.quad(K(A,v1,-1),K(B,v1,-1),K(B,v1,h1),K(A,v1,h1),col,-N);V.quad(K(A,v0,h1),K(B,v0,h1),K(B,v1,h1),K(A,v1,h1),col,(0,-1,0));tot+=1
                # 奥のふた：内張りの外まわりから筒までの輪
                rg=m&(al>-.2)&(al<9.);A_=al[rg];pick=np.abs(A_-A_[np.abs(A_-B).argmin()])<.7;pv=la[rg][pick];ph=h[rg][pick];cv=(v0+v1)/2;TH=np.linspace(-.12,np.pi+.12,25)
                rr=[max([np.hypot(x-cv,y) for x,y in zip(pv,ph) if abs(np.arctan2(y,x-cv)-th)<.28 or abs(np.arctan2(y,x-cv)-th+2*np.pi)<.28] or [0]) for th in TH]
                if min(rr)>2:
                    def pt(th,r): return K(B,cv+r*np.cos(th),r*np.sin(th))
                    def ro(th): cx,sy=abs(np.cos(th)),np.sin(th);return min((v1-v0)/2/max(cx,1e-6),h1/sy if sy>1e-6 else 1e9)
                    for i in range(24): p1,p2=TH[i],TH[i+1];V.quad(pt(p1,rr[i]-.03),pt(p2,rr[i+1]-.03),pt(p2,max(ro(p2),rr[i+1])),pt(p1,max(ro(p1),rr[i])),col,-t)
                0 and print(n[12:],'坑口',np.round(c,0)[[0,2]],'すき間',round(float(s0-fa),2),'幅',round(float(v1-v0),1),'高さ',round(float(h1),1),'板',int(ok.sum()))
    if V.P: fs=geo.write_meshes(V,f'{od}/meshes/sw_shin/{n}_v1');INS[n]=dict(meshes=[f'\t\t<mesh id="swv_v1_{k}" file_name="meshes/sw_shin/{os.path.basename(x)}">\n\t\t\t<transform/>\n\t\t</mesh>' for k,x in enumerate(fs)])
json.dump(INS,open(od+'/insert_slv.json','w'));print(tot)
