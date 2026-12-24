cd /home/claude; rm -rf out5; cp -al o5_bk out5; python3 fix/linkorder.py out5 6_9:290 12_9:202 | tail -1; python3 trk/ops1.py out5 | cut -c1-600; python3 trk/zero.py out5 | tail -1
