# 新しい線のあと：控え → 高さの格子・駅の出口・広場 → 道路
cd /home/claude; python3 chuo/sea1815.py; rm -rf out4_r1; rm -f road/z/*.npy road/block.npy road/piers.npy
python3 - <<'P'
import sys;sys.path[:0]=['/home/claude/shin','/home/claude/yk']
from base import *
H,K=big(out='/home/claude/out4/',f='/home/claude/chuo/H6.npz',force=True);np.save('/home/claude/road/H_lake.npy',H)
import json
a=[e for e in json.load(open('/home/claude/coast2/exits.json')) if e['tag'] not in('c','n')];n=json.load(open('/home/claude/chuo/exits_n.json'))
for e in n: e['tag']='n'
json.dump(a+json.load(open('/home/claude/chuo/exits_c.json'))+n,open('/home/claude/coast2/exits.json','w'),ensure_ascii=False);print('出口',len(a),len(n))
P
cp road/plaza.json /tmp/plaza_1223c.json; cp road/plaza.json road/plaza_fixed.json
(cd yk && python3 shore.py | head -1); cd coast2; NOROAD=1 python3 front.py /tmp/out_front0 | grep -v arid | tail -22; cp ../road/plaza.json ../road/plaza_fixed.json
cd ../road; cp net.pkl net_1223d.pkl; cp net0.pkl net0_1223d.pkl; OUT4=/home/claude/out4/ python3 local.py > /tmp/local.log 2>&1; grep -E "×|計|!" /tmp/local.log; python3 prof.py > /tmp/prof.log 2>&1; tail -3 /tmp/prof.log; echo FIN3
