import os,zipfile
R='/home/claude/out5/';M='/home/claude/mod/';N=open('/tmp/new.txt').read().split('\n');T=[f'data/tiles/{f}' for f in os.listdir(R+'data/tiles')]
T=[t for t in T if not os.path.exists(M+t) or open(M+t,'rb').read()!=open(R+t,'rb').read()];O='/mnt/user-data/outputs/izu_1222c/'
over=[p for p in N if os.path.exists(M+p)];print('同名で上書きするメッシュ',len(over),over[:3])
z=zipfile.ZipFile(O+'izu_1222c.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6)
for p in sorted(N)+sorted(T): z.write(R+p,p)
z.close();print(len(N),len(T),os.path.getsize(O+'izu_1222c.zip'));open('/tmp/over.txt','w').write('\n'.join(over))
B=r'''@echo off
chcp 65001 >nul
cd /d "%~dp0.."
if not exist "mod.xml" ( echo mod.xml が見つかりません。izu\_write の中に置いて実行してください。 & pause & exit /b 1 )
if exist "_write\backup_1222c\data" ( echo 前の控えを残したまま続けます。 ) else (
  echo 今のタイルと上書きされるメッシュを _write\backup_1222c に控えています...
  robocopy "data\tiles" "_write\backup_1222c\data\tiles" /E /NFL /NDL /NJH /NJS /NP >nul
  for /f "usebackq delims=" %%F in ("_write\overwrite.txt") do if exist "%%F" ( if not exist "_write\backup_1222c\%%~pnxF" xcopy /Y /Q "%%F" "_write\backup_1222c\meshes_old\" >nul )
)
echo 展開しています（数分かかることがあります）...
tar -xf "_write\izu_1222c.zip"
if errorlevel 1 ( echo 展開に失敗しました。restore.bat で戻せます。 & pause & exit /b 1 )
echo 終わりました。
pause
'''
S=r'''@echo off
chcp 65001 >nul
cd /d "%~dp0.."
if not exist "_write\backup_1222c\data" ( echo 控えがありません。 & pause & exit /b 1 )
robocopy "_write\backup_1222c\data\tiles" "data\tiles" /E /IS /NFL /NDL /NJH /NJS /NP >nul
echo 書き込む前のタイルに戻しました。
pause
'''
for n,t in(('apply.bat',B),('restore.bat',S)): open(O+n,'w',newline='\r\n').write(t)
