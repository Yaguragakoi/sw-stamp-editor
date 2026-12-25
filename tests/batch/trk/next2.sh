# 1225c の候補：next.sh と同じ。東京車庫の入口だけ複線どうしの合流（ops1b＋tokyo）に替え、車庫横の渡り線を敷かない
set -e; cd /home/claude; O=${1:-out_c}; rm -rf $O; cp -al o5_bk $O
python3 trk/ops1b.py $O; python3 trk/zero.py $O | tail -1; python3 trk/tokyo.py $O
python3 trk/ops3.py $O | tail -1; python3 trk/tori.py $O | tail -1
python3 trk/ops4.py $O | tail -1; python3 trk/zero.py $O | tail -2; python3 trk/kobe.py $O | grep sxk; python3 trk/lands.py $O | grep sxe; python3 trk/x19.py $O | tail -1
mkdir -p /tmp/nt; rm -rf /tmp/nt/*
for p in 91N 178N 208N 47N 296N 16N 118N 134N 206N 254N; do python3 - $O $p <<'P'
import sys,json,os,shutil
O,p=sys.argv[1:];J=json.load(open(f'/home/claude/trk/swpatch/{p}.json'));f=f'/home/claude/{O}/data/tiles/{J["tile"]}';b=open(f,'rb').read();os.unlink(f);open(f,'wb').write(b)   # 写しから切り離す
P
python3 trk/swpatch/swpatch.py apply trk/swpatch/$p.json $O/data/tiles; done; rm -f $O/data/tiles/*.swbak*
