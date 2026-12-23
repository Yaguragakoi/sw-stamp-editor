cd /home/claude; [ -d out4_c0 ] || mv out4 out4_c0; [ -d out4_r1_old ] || mv out4_r1 out4_r1_old
rm -rf out4 out4_r1; cp -r out4_r1_old out4
python3 - <<'P'
import sys;sys.path[:0]=['/home/claude/chuo'];import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): from lines import *
p,w=pickle.load(open('/home/claude/chuo/lines.pkl','rb'));q=np.arange(8880,9740,3.);a=p.at(q);np.save('/home/claude/chuo/ringrail.npy',np.c_[q,a,p.h(q)])
P
python3 chuo/suwa.py
