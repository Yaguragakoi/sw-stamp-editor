# いま PC にある状態（out5_pc、無ければ mod）との差だけを zip に。apply.bat / restore.bat つき
import os,zipfile,sys,struct
TAG=sys.argv[1];R='/home/claude/out5/';PC='/home/claude/out5_pc/';M='/home/claude/mod/';N=open('/tmp/new.txt').read().split('\n');T=[f'data/tiles/{f}' for f in os.listdir(R+'data/tiles')]
def cur(p):
    for b in(PC,M):
        if os.path.exists(b+p): return b+p
same=lambda p:(q:=cur(p)) is not None and os.path.getsize(q)==os.path.getsize(R+p) and open(q,'rb').read()==open(R+p,'rb').read()
INST='/home/claude/out_forest/inst/'   # 標準の木の置き場所
PVS=('/home/claude/out5_1223e/','/home/claude/out5_1223a/','/home/claude/out5_1223b/','/home/claude/out5_1223c/','/home/claude/out5_1223d/')   # ひとつ前の配布（入れていても入れていなくても、同じ結果になるように、どちらかと違えば入れる）
_s=same;same=lambda p:_s(p) and all(not os.path.exists(v+p) or open(v+p,'rb').read()==open(R+p,'rb').read() for v in PVS)
N=[p for p in N if not same(p)];T=[t for t in T if not same(t)];over=[p for p in N if cur(p) or any(os.path.exists(v+p) for v in PVS)];O=f'/mnt/user-data/outputs/izu_{TAG}/';os.makedirs(O,exist_ok=True)
for t in T:
    if t.endswith('.bin'):
        b=open(R+t,'rb').read();o=0
        for k in range(11): nv=struct.unpack_from('<H',b,o)[0];o+=2+nv*12;ni=struct.unpack_from('<H',b,o)[0];o+=2+ni*2
        for k in range(12): nv=struct.unpack_from('<H',b,o)[0];o+=2+nv*20
        assert o==len(b),t
z=zipfile.ZipFile(O+f'izu_{TAG}.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6)
for p in sorted(N)+sorted(T): z.write(R+p,p)
I_=sorted(os.listdir(INST));[z.write(INST+f,'data/tiles/'+f) for f in I_];over+=['data/tiles/'+f for f in I_]
z.close();print('木',len(I_),'メッシュ',len(N),'タイル',len(T),'上書き',len(over),round(os.path.getsize(O+f'izu_{TAG}.zip')/1e6),'MB');open(O+'overwrite.txt','w',newline='\r\n').write('\n'.join(p.replace('/','\\') for p in over))
for n in('apply.bat','restore.bat'):   # 前回うまくいった書き方をそのまま使う（英数字だけ）
    t=open('/mnt/user-data/outputs/izu_1222c/'+n,newline='').read().replace('izu_1222c','izu_'+TAG).replace('backup_1222c','backup_'+TAG).replace('about 1.1 GB','a few minutes');open(O+n,'w',newline='').write(t)
