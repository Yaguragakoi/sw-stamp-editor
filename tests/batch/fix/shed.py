# 検車庫・作業台・スポーンを線路に沿って 52 m 東へ（川の上から陸へ）。通り抜けの線の車止めは外す
import re,numpy as np
d=np.array([.74310533,.66917446]);n=np.array([-d[1],d[0]]);u=d-.0149*n;u/=np.hypot(*u);D=u*52
def go(src,dst):
    s=open(src).read();c=0
    for k in(2,3,4): s,q=re.subn(rf'[\t ]*<(mesh|physics_mesh) id="dep_buf{k}_(?:ph_)?dep"[\s\S]*?</\1>[\t ]*\r?\n','',s);c+=q
    m=0
    def f(e):
        nonlocal m
        a=dict(re.findall(r'(\d\d)="([^"]*)"',e[2]));a['30']=f"{float(a.get('30',0))+D[0]:.6f}";a['32']=f"{float(a.get('32',0))+D[1]:.6f}";m+=1;return e[1]+'<transform '+' '.join(f'{k}="{a[k]}"' for k in sorted(a))+'/>'
    s=re.sub(r'(<(?:mesh|physics_mesh|edit_area|interactable|markers) id="(?:swe\d+_|spp?_dep2?_26_8)[^>]*>\s*)<transform([^>]*)/>',f,s);open(dst,'w').write(s);print(dst,'外した',c,'動かした',m)
go('/home/claude/fix/r1_26_8.xml','/home/claude/out4_r1/data/tiles/arid_island_26_8.xml');go('/home/claude/fix/out_dep_26_8.xml','/home/claude/out_dep/data/tiles/arid_island_26_8.xml')
