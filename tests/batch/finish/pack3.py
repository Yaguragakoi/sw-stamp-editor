# いま PC にある状態（out5_pc、無ければ mod）との差だけを zip に。apply.bat / restore.bat つき
import os,zipfile,sys,struct
TAG=sys.argv[1];R='/home/claude/out5/';PC='/home/claude/out5_pc/';M='/home/claude/mod/';N=open('/tmp/new.txt').read().split('\n');T=[f'data/tiles/{f}' for f in os.listdir(R+'data/tiles')]
def cur(p):
    for b in(PC,M):
        if os.path.exists(b+p): return b+p
same=lambda p:(q:=cur(p)) is not None and os.path.getsize(q)==os.path.getsize(R+p) and open(q,'rb').read()==open(R+p,'rb').read()
INST='/home/claude/out_forest/inst/'   # 標準の木の置き場所
PVS=('/home/claude/ttu/','/home/claude/out5_1224c/','/home/claude/out5_1224b/','/home/claude/out5_1224a/','/home/claude/out5_1223e/','/home/claude/out5_1223a/','/home/claude/out5_1223b/','/home/claude/out5_1223c/','/home/claude/out5_1223d/')   # ひとつ前の配布（入れていても入れていなくても、同じ結果になるように、どちらかと違えば入れる）
_s=same;same=lambda p:_s(p) and all(not os.path.exists(v+p) or open(v+p,'rb').read()==open(R+p,'rb').read() for v in PVS)
N=[p for p in N if not same(p)];T=[t for t in T if not same(t)];over=[p for p in N if cur(p) or any(os.path.exists(v+p) for v in PVS)];O=f'/mnt/user-data/outputs/izu_{TAG}/';os.makedirs(O,exist_ok=True)
for t in T:
    if t.endswith('.bin'):
        b=open(R+t,'rb').read();o=0
        for k in range(11): nv=struct.unpack_from('<H',b,o)[0];o+=2+nv*12;ni=struct.unpack_from('<H',b,o)[0];o+=2+ni*2
        for k in range(12): nv=struct.unpack_from('<H',b,o)[0];o+=2+nv*20
        assert o==len(b),t
# 1 つ 390 MB までに分ける
I_=sorted(os.listdir(INST)) if os.path.isdir(INST) else [];over+=['data/tiles/'+f for f in I_];part=0;z=None
for p,src in [(p,R+p) for p in sorted(N)+sorted(T)]+[('data/tiles/'+f,INST+f) for f in I_]:
    if z is None or z.fp.tell()>385e6:
        if z: z.close()
        part+=1;z=zipfile.ZipFile(O+f'izu_{TAG}_{part}.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6)
    z.write(src,p)
z.close();print('木',len(I_),'メッシュ',len(N),'タイル',len(T),'上書き',len(over),[round(os.path.getsize(O+f'izu_{TAG}_{k+1}.zip')/1e6) for k in range(part)],'MB');open(O+'overwrite.txt','w',newline='\r\n').write('\n'.join(p.replace('/','\\') for p in over))
Z=[f'izu_{TAG}_{k+1}.zip' for k in range(part)];E='\r\n'
t=open('/mnt/user-data/outputs/izu_1223e/restore.bat',newline='').read().replace('1223e',TAG);open(O+'restore.bat','w',newline='').write(t)
t=open('/mnt/user-data/outputs/izu_1223e/apply.bat',newline='').read().replace('\r\n','\n').split('\n');B=[]
for l in t:
    if l.startswith('if not exist "_write\\izu_1223e_'): B+=[f'if not exist "_write\\{q}" goto nozip' for q in Z] if '_1.zip' in l else [];continue
    if l.startswith('tar -xf'): B+=[x for q in Z for x in(f'tar -xf "_write\\{q}"','if errorlevel 1 goto exfail')] if '_1.zip' in l else [];skip=True;continue
    if l=='if errorlevel 1 goto exfail': continue
    if l.startswith('echo ERROR: izu_1223e'): l='echo ERROR: '+' or '.join(Z)+' not found.'
    B.append(l.replace('1223e',TAG))
open(O+'apply.bat','w',newline='').write(E.join(B));print(E.join(B))
