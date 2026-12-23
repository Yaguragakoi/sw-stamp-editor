cd /home/claude; python3 yk/cut.py /home/claude/out4 2>/dev/null | tail -3; OUT=/home/claude/out4 /tmp/run.sh /tmp/names2.json 2>&1 | grep -c 駅名
rm -rf out4_pre2; cp -r out4 out4_pre2; python3 yk/relay.py /home/claude/out4 | tail -30; python3 yk/quality.py /home/claude/out4 > /tmp/q3.txt; head -3 /tmp/q3.txt
for r in "" T N; do RT=$r python3 shin/stn.py /home/claude/out4 | cut -c1-200; done
python3 -c "
import json;a=[]
for k in('','T','N'): a+=json.load(open(f'/home/claude/shin/exits_shin_{k}.json'))
json.dump(a,open('/home/claude/shin/exits_shin.json','w'),ensure_ascii=False);print('出口',len(a))"
echo FIN2
