# 線路のあと：海のタイル → 控え → 高さの格子・道路の下ごしらえ
cd /home/claude; python3 chuo/sea1815.py
rm -rf out4_r1; rm -f road/z/*.npy road/block.npy road/piers.npy
python3 - <<'P'
import sys;sys.path[:0]=['/home/claude/shin','/home/claude/yk']
from base import *
H,K=big(out='/home/claude/out4/',f='/home/claude/chuo/H4.npz',force=True);np.save('/home/claude/road/H_lake.npy',H)
import json
a=[e for e in json.load(open('/home/claude/coast2/exits.json')) if e['tag']!='c'];json.dump(a+json.load(open('/home/claude/chuo/exits_c.json')),open('/home/claude/coast2/exits.json','w'),ensure_ascii=False)
P
cd coast2; [ -f /tmp/plaza_fixed_old.json ] || cp ../road/plaza_fixed.json /tmp/plaza_fixed_old.json; (cd ../yk && python3 shore.py | head -1); python3 -c "
import json;f='/home/claude/road/plaza_fixed.json';c={e['name'] for e in json.load(open('/home/claude/chuo/exits_c.json'))}|{'上諏訪'};p=[q for q in json.load(open(f)) if q['name'] not in c];print('固定',len(p));json.dump(p,open(f,'w'),ensure_ascii=False)"
NOROAD=1 python3 front.py /tmp/out_front0 | grep -v arid | tail -15
cp ../road/plaza.json ../road/plaza_fixed.json
