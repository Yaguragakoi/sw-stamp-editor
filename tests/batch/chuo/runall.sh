cd /home/claude/chuo
python3 - <<'P'
import sys,pickle,json;sys.path[:0]=['/home/claude/chuo'];import io,contextlib
O=pickle.load(open('ops.pkl','rb'));e=[x[3] for x in O if x[0]=='EN'];w=[x[3] for x in O if x[0]=='W']
for n,L in(('A',e),('B',w[1:]),('C',w[:1])):
    for i,o in enumerate(L): json.dump(o,open(f'/tmp/r{n}{i:02d}.json','w'))
P
go(){ for f in /tmp/r$1*.json; do case $f in *log) continue;; esac; OUT=/home/claude/out4 timeout 1500 /tmp/run.sh $f > $f.log 2>&1; echo "$(basename $f) $(tail -n1 $f.log | cut -c1-200) $(date +%T)" >> /tmp/rall.log; done; }
rm -f /tmp/rall.log; go A & go B & wait; go C; echo ALLDONE >> /tmp/rall.log
