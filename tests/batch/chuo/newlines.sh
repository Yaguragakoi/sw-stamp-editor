# 新しい線を out4_pre の上に引く → out4_pre2。 途中経過 /tmp/nl.log
cd /home/claude; rm -f /tmp/n_*.json* /tmp/nT*.json* /tmp/nN*.json* /tmp/nl.log; rm -rf out4; cp -r out4_pre out4
python3 chuo/nops.py; python3 chuo/nshin.py
for r in T N; do RT=$r python3 - <<'P'
import sys,os,json;sys.path.insert(0,'/home/claude/shin')
from sgen import *
J=jobs();L=[]
for i,j in enumerate(J):
    n=f'n{RT}{i:02d}';json.dump(ops([j]),open(f'/tmp/{n}.json','w'),ensure_ascii=False,default=float);L.append(n);print(n,j[0],j[1]['n'] if j[0]=='st' else (round(j[1]),round(j[2])))
json.dump(L,open(f'/tmp/nlist_{RT}.json','w'));print('渡り線',XO)
P
done
go(){ for k in $(python3 -c "import json,sys;[print(k) for k in json.load(open('/tmp/nlist_$1.json'))]"); do f=/tmp/$2$k.json; OUT=/home/claude/out4 timeout 1500 /tmp/run.sh $f > $f.log 2>&1; echo "$k $(tail -n1 $f.log | cut -c1-200) err$(grep -c '"err"' $f.log) $(date +%T)" >> /tmp/nl.log; done; }
go r n_; go s n_; go T ""; go N ""; echo ALLDONE >> /tmp/nl.log
