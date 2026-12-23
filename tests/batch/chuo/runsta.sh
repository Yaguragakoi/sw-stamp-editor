while ! grep -q ALLDONE /tmp/rall.log; do sleep 3; done
rm -f /tmp/rsta.log
while read k; do OUT=/home/claude/out4 timeout 900 /tmp/run.sh /tmp/s_$k.json > /tmp/s_$k.log 2>&1; echo "$k $(tail -n1 /tmp/s_$k.log | cut -c1-160) $(grep -c '"err"' /tmp/s_$k.log) $(date +%T)" >> /tmp/rsta.log; done < <(cat /tmp/slist; echo)
echo ALLDONE >> /tmp/rsta.log
