cd /home/claude/road; python3 cut.py > /tmp/cut.log 2>&1; echo CUT; bash /tmp/all.sh > /tmp/all.log 2>&1; echo FIN5
cd /home/claude/road; python3 mesh.py 2>/dev/null | tail -1
python3 nop.py 2>/dev/null | tail -1 > /tmp/nop.txt; cd ../shin; bash runpoles.sh $(cat /tmp/pt); cd ../coast2; bash full2.sh > /tmp/full2.log 2>&1; tail -2 /tmp/full2.log
cd ..; python3 town/markers.py /home/claude/out5; OUT=/home/claude/out5 /tmp/run.sh /tmp/map.json 2>&1 | tail -1; python3 road/mapline.py /home/claude/out5; python3 yk/final.py | cut -c1-200
cd yk; for i in 0 1; do python3 ray.py /home/claude/out5 $i 'sw_\w+' 2>/dev/null; done | cut -c1-170; cd ../road; python3 drive.py /home/claude/out5 2>/dev/null | cut -c1-190 | grep -v "\[0.35\] 色 \[176\|段差"; cd ../town; python3 walk.py /home/claude/out5 2>/dev/null | tail -8 | cut -c1-160
echo FIN
