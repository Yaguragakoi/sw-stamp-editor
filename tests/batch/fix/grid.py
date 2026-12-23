# 地形だけの高さ（10 m 格子）を out から作る → fix/H.npy。元の MOD の 20 m 格子の頂点 → fix/V.npz
import sys;sys.path.insert(0,'/home/claude/insp')
from lib import *
OUT=sys.argv[1]
def terr(C): C=C.astype(int);return ((C[:,1]>C[:,0]+5)&(C[:,1]>C[:,2]+8))|((C[:,0]>=C[:,2]+16)&(C[:,0]<215))|(np.abs(C-[116,118,102]).max(1)<=9)|(np.abs(C-[104,102,98]).max(1)<=2)
if __name__=='__main__':
    H=np.full((1400,2900),np.nan,np.float32);V={}
    for k in tiles(OUT):
        T,C,K=load(OUT,k,True)
        if not len(T): continue
        m=(K<2)&terr(C);h,_,_=rast(T[m],C[m],K[m],(k[0]-2)*1000,(k[1]-3)*1000,10.,100,100);h=np.where(h<-1e8,np.nan,h);j,i=(k[1]-3)*100,(k[0]-2)*100
        if j<1400 and i<2900: H[j:j+100,i:i+100]=h
        T,C,K=load('/home/claude/mod',k);q=T[K==0].reshape(-1,3)
        if not len(q): print('元の地形がない',k);continue
        ij=np.round((q[:,[0,2]]-[(k[0]-2)*1000,(k[1]-3)*1000])/20);ok=np.abs(q[:,[0,2]]-[(k[0]-2)*1000,(k[1]-3)*1000]-ij*20).max(1)<.02
        v=np.full((51,51),np.nan);ij=ij[ok].astype(int);v[ij[:,1],ij[:,0]]=q[ok,1];V[f'{k[0]}_{k[1]}']=v
        if ok.mean()<.999 or np.isnan(v).any(): print(k,'格子でない',round(float(ok.mean()),3),int(np.isnan(v).sum()))
    np.save(os.environ.get('HO','/home/claude/fix/H.npy'),H);('HO' in os.environ) or np.savez('/home/claude/fix/V.npz',**V);print(H.shape,np.isnan(H).sum(),len(V))
