# 車両基地のタイル：作業台まわりは元の MOD のまま、基地の作り込みだけ足す
import re
T='arid_island_26_8';p=f'/home/claude/out5/data/tiles/{T}.xml';new=open(p).read();dep=open(f'/home/claude/out_dep/data/tiles/{T}.xml').read()
E=lambda s,sec:re.search(rf'<{sec}\b[^>]*?(?:/>|>[\s\S]*?</{sec}>)',s)[0]
new=re.sub(r'[\t ]*<physics_mesh id="swe\d+_benchphys"[\s\S]*?</physics_mesh>\r?\n','',new)
new=new.replace(E(new,'interactables'),E(dep,'interactables'))
if 'spp_dep2' not in new:
    l=re.search(r'[\t ]*<physics_mesh id="spp_dep2[\s\S]*?</physics_mesh>',dep)[0];i=new.rindex('</physics_meshes>');j=new.rindex('\n',0,i)+1;new=new[:j]+l+'\n'+new[j:]
open(p,'w').write(new);print(new.count('benchphys'),new.count('sp_dep2'),new.count('spp_dep2'))
