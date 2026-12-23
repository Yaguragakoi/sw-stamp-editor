import sys;sys.path[:0]=['/home/claude/shin','/home/claude/yk']
from base import *
H,K=big(out='/home/claude/out4/',f='/home/claude/chuo/H.npz',force=True)
for z in range(170//10): print(z+3,''.join('#' if np.isfinite(H[z*100:z*100+100,x*100:x*100+100]).mean()>.5 else '.' for x in range(29)))
for n,p in dict(諏訪湖=(138.084,36.049),上諏訪=(138.12,36.045),岡谷=(138.05,36.06),甲府=(138.568,35.667),長野=(138.189,36.643),松本=(137.964,36.23),塩尻=(137.95,36.11),木曽福島=(137.69,35.84),中津川=(137.50,35.50),多治見=(137.13,35.34),飯田=(137.82,35.515),八王子=(139.34,35.655),大月=(138.94,35.61),小淵沢=(138.316,35.863),茅野=(138.15,35.995),高尾=(139.28,35.642),新宿=(139.70,35.69),立川=(139.413,35.698)).items():
    x,z=ll(*p);i,j=int(x//10),int(z//10);w=H[j-15:j+16,i-15:i+16];print(n,round(x),round(z),'標高',H[j,i].round(1),'周り',np.nanmin(w).round(1),np.nanmedian(w).round(1),np.nanmax(w).round(1))
