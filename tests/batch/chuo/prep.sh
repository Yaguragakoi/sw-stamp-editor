cd /home/claude; [ -d out4_c0 ] || mv out4 out4_c0; [ -d out4_r1_old ] || mv out4_r1 out4_r1_old
rm -rf out4 out4_r1; cp -r out4_r1_old out4
python3 chuo/suwa.py
