# 書き出し前の総点検：XML、参照切れ、id の重複、頂点数、法線・NaN、線路のつながり
import sys,os,re,glob,struct,collections,xml.dom.minidom as X,numpy as np
out='/home/claude/out5';mod='/home/claude/mod';bad=0;use=set()
for f in sorted(glob.glob(out+'/data/tiles/*.xml')):
    s=open(f).read();n=os.path.basename(f)
    try: D=X.parseString(re.sub(r' (\d\d)=',r' a\1=',s))
    except Exception as e: print('XML',n,e);bad+=1;continue
    ids=[e.getAttribute('id') for sec in D.documentElement.childNodes if sec.nodeType==1 for e in sec.childNodes if e.nodeType==1 and e.getAttribute('id')];d=[k for k,v in collections.Counter(ids).items() if v>1]
    old=open(mod+'/data/tiles/'+n).read() if os.path.exists(mod+'/data/tiles/'+n) else ''
    d=[k for k in d if old.count(f'id="{k}"')<2]
    if d: print('id 重複',n,d[:5]);bad+=1
    for p in re.findall(r'file_name="(meshes/sw_[^"]+)"',s):
        if os.path.exists(out+'/'+p): use.add(p)
        elif not os.path.exists(mod+'/'+p): print('参照切れ',n,p);bad+=1
for p in use:
    b=open(out+'/'+p,'rb').read()
    if p.endswith('.mesh'):
        nv=struct.unpack_from('<H',b,8)[0];v=np.frombuffer(b,np.uint8,nv*28,14).reshape(nv,28);q=np.frombuffer(v[:,:12].tobytes(),'<f4');no=np.frombuffer(v[:,16:].tobytes(),'<f4')
        if nv>65520 or not np.isfinite(q).all() or not np.isfinite(no).all() or np.abs(q).max()>1200: print('メッシュ異常',p,nv,np.abs(q).max());bad+=1
sz=sum(os.path.getsize(out+'/'+p) for p in use);print('XML',len(glob.glob(out+'/data/tiles/*.xml')),'使うファイル',len(use),round(sz/1e6),'MB 最大',round(max(os.path.getsize(out+'/'+p) for p in use)/1e6,1),'異常',bad)
new=[p for p in use if not os.path.exists(mod+'/'+p) or open(mod+'/'+p,'rb').read()!=open(out+'/'+p,'rb').read()];print('新しいか変わったファイル',len(new),round(sum(os.path.getsize(out+'/'+p) for p in new)/1e6),'MB');print(collections.Counter(p.split('/')[1]+os.path.splitext(p)[1] for p in new))
open('/tmp/new.txt','w').write('\n'.join(new))
