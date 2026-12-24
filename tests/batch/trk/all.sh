# 修正 8 の out5（o5_bk）から、今夜の版を作り直す
set -e; cd /home/claude; rm -rf out5; cp -al o5_bk out5
python3 fix/linkorder.py out5 ${LO:-all} | tail -1
python3 trk/ops1.py out5 | tail -1; python3 trk/zero.py out5 | tail -1; python3 trk/ops2.py out5 | tail -1
python3 trk/bed.py out5 a | tail -1; python3 trk/bed.py out5 b | tail -1; python3 trk/stretch.py out5 25 8 poles_0 23954.5 5186.4 23961 5178.2 3
python3 trk/ops3.py out5 | tail -1; python3 trk/tori.py out5 | tail -1
python3 trk/ops4.py out5 | tail -1; python3 trk/zero.py out5 | tail -2; python3 trk/kobe.py out5 | grep sxk; python3 trk/lands.py out5 | grep sxe
python3 trk/x19.py out5 | tail -1
