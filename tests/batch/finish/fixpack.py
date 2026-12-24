# これまでに渡した ZIP の中身（CRC）を順に重ねて、いまの out5 と違うファイルだけを入れる。 fixpack.py <TAG> <zip…古い順>
import sys,zipfile,zlib,os,glob
TAG=sys.argv[1];O='/home/claude/out5/';D=f'/mnt/user-data/outputs/izu_{TAG}/';os.makedirs(D,exist_ok=True);S={}
for z in sys.argv[2:]:
    for i in zipfile.ZipFile(z).infolist(): S[i.filename]=(i.CRC,i.file_size)
import re
use=set()
for f in glob.glob(O+'data/tiles/*'):
    use.add(f[len(O):])
    if f.endswith('.xml'): use|={p for p in re.findall(r'file_name="(meshes/sw_[^"]+)"',open(f,errors='replace').read()) if os.path.exists(O+p)}
FX=set()   # 前の修正版で配ったファイルは、元に戻った物も必ず入れる
for z in glob.glob(f'/mnt/user-data/outputs/izu_{TAG.split("_")[0]}_fix*/*.zip'): FX|=set(zipfile.ZipFile(z).namelist())
use|={p for p in FX if os.path.exists(O+p)}
W=[];new=0
for p in sorted(use):
    b=open(O+p,'rb').read();c=(zlib.crc32(b),len(b))
    if S.get(p)!=c or p in FX: W.append(p);new+=p not in S
print('使う',len(use),'違う',len(W),'どの ZIP にも無い',new)
z=zipfile.ZipFile(D+f'izu_{TAG}.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6)
for p in W: z.write(O+p,p)
z.close();print(zipfile.ZipFile(z.filename).testzip(),round(os.path.getsize(z.filename)/1e6,1),'MB');import collections;print(collections.Counter(p.split('/')[1] for p in W))
