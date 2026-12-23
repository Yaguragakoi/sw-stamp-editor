# 前の仮の島と建物を外す： clean.py <out5>
import sys,re,os,glob;O=sys.argv[1]
pat=r'_(?:hnd3|cbu2|kixd)_\d+\.mesh|_(?:hnd3|cbu2|kixd)_phys\.phys| id="kixd_[vp]'
for f in sorted(glob.glob(O+'/data/tiles/*.xml')):
    s=open(f).read();n=[0]
    if not re.search(pat,s): continue
    def g(m):
        if re.search(pat,m[0]): n[0]+=1;return ''
        return m[0]
    s=re.sub(r'[\t ]*<(mesh|physics_mesh) id="[^"]*"[^>]*>[\s\S]*?</\1>[\t ]*\r?\n?',g,s);open(f,'w').write(s);print(os.path.basename(f)[12:-4],'外した',n[0],end=' / ')
print()
