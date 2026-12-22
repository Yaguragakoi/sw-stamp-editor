cd /home/claude/shin; python3 poles.py /home/claude/out4 /tmp/p.json $1 | cut -c1-60
python3 -c "
import json;o=json.load(open('/tmp/p.json'));n=len(o)//5;k=(n//2)*5;json.dump(o[:k],open('/tmp/pA.json','w'));json.dump(o[k:],open('/tmp/pB.json','w'))"
for k in A B; do OUT=/home/claude/out4 /tmp/run.sh /tmp/p$k.json > /tmp/p$k.log 2>&1 & done; wait; tail -qn1 /tmp/pA.log /tmp/pB.log; echo done
