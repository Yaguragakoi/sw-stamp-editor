# view.py out.png "ex,ey,ez,tx,ty,tz" …  O=…
import sys,os,subprocess;sys.path[:0]=['/home/claude/shin','/home/claude/road'];o=sys.argv[1];V=sys.argv[2:];sys.argv=['x']
from shots import make
make([(f'z{i}',tuple(map(float,v.split(',')[:3])),tuple(map(float,v.split(',')[3:]))) for i,v in enumerate(V)],'/tmp/lk.json')
subprocess.run(['bash','-c',f'cd /tmp; rm -f shots/z*.png; OUT={os.environ.get("O","/home/claude/out5")} /tmp/run.sh /tmp/lk.json >/dev/null 2>&1; python3 sheet.py {o} 4 600 '+' '.join(f'z{i}' for i in range(len(V)))])
