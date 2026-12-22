import json,os,sys
from merge import merge
src,dst,pre=sys.argv[1],sys.argv[2],sys.argv[3]
fn=sys.argv[4];n=0
for t,ins in json.load(open(f'{src}/{fn}')).items():
    for b in (dst,'/home/claude/mod','/home/claude/rom'):
        f=f'{b}/data/tiles/{t}.xml'
        if os.path.exists(f): break
    s=merge(open(f).read(),ins,pre);os.makedirs(dst+'/data/tiles',exist_ok=True);open(f'{dst}/data/tiles/{t}.xml','w').write(s);n+=1
os.system(f'cp -r {src}/meshes {dst}/');print('merged',n)
