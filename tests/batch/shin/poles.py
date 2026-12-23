# 全部の線路タイルの柱と架線を作り直す（新幹線の駅のホームをよける）
import sys,json,glob,re;sys.path.insert(0,'/home/claude/shin')
from sgen import *
out=sys.argv[1];Q=[]
import subprocess
if os.environ.get('DUMPQ'): pass
for z in Z:
    PF=[(4.2,10.8),(-10.8,-4.2)] if z['n'] in('東京','新大阪') or z.get('end') else [(9.2,14.95),(-14.95,-9.2)]
    for q in np.arange(z['a'],z['b']+.1,4):
        x,zz,_=at(q);t_=at(q+.5);u=np.array([t_[0]-x,t_[1]-zz]);u/=np.hypot(*u)
        for v in PF: Q.append([round(float(k),3) for k in(x,zz,u[0],u[1],*v)])
if os.environ.get('DUMPQ'): json.dump(Q,open(os.environ['DUMPQ'],'w'));sys.exit()
for k in('T','N'):
    if os.path.exists(f'/home/claude/shin/sroute_{k}.pkl'): subprocess.run([sys.executable,__file__,out,'x'],env={**os.environ,'RT':k,'DUMPQ':f'/tmp/q_{k}.json'},check=True);Q+=json.load(open(f'/tmp/q_{k}.json'))
import depot as DP
for z in Z:   # 駅の付け根の高欄
    TR=tracks(z)
    if z.get('br'):
        for q in np.arange(z['br'][0],z['br'][1],3):   # 分岐の床の上には柱を立てない
            x,zz,_=at(q);t_=at(q+.5);u=np.array([t_[0]-x,t_[1]-zz]);u/=np.hypot(*u);Q.append([round(float(k),3) for k in(x,zz,u[0],u[1],-9.,24.)])
    for q in np.arange(z['za'],z['zb'],3):
        if z['a']-5<q<z['b']+5: continue
        w=max([abs(f(q) if callable(f) else f) for _,u,v,f,_ in TR if u-1<=q<=v+1] or [2.5])+2.95
        x,zz,_=at(q);t_=at(q+.5);u=np.array([t_[0]-x,t_[1]-zz]);u/=np.hypot(*u)
        for a,b in((w-.45,w+.2),(-w-.2,-w+.45)): Q.append([round(float(k),3) for k in(x,zz,u[0],u[1],a,b)])
for q in np.arange(724,DP.QE+1,4):   # 検修庫の中と点検台には柱を立てない
    x,zz,_=at(q);t_=at(q+.5);u=np.array([t_[0]-x,t_[1]-zz]);u/=np.hypot(*u);Q.append([round(float(k),3) for k in(x,zz,u[0],u[1],DP.V0-DP.SP*4-5.4,DP.V0-DP.SP*3+5.4)])
import os
NP=json.load(open('/home/claude/shin/nopole.json')) if os.path.exists('/home/claude/shin/nopole.json') else []
JS='const NP=%s,Q=%s,m=E.state.tile.name.match(/_(\\d+)_(\\d+)$/),OX=(+m[1]-2)*1000+500,OZ=(+m[2]-3)*1000+500;const L=Q.filter(q=>Math.abs(q[0]-OX)<1600&&Math.abs(q[1]-OZ)<1600);window.__swExtraPlat=(x,z)=>{const X=x+OX,Y=z+OZ;for(const n of NP)if(Math.hypot(X-n[0],Y-n[1])<1.1)return true;for(const q of L){const a=X-q[0],b=Y-q[1],u=a*q[2]+b*q[3],v=-a*q[3]+b*q[2];if(Math.abs(u)<2.4&&v>q[4]-.1&&v<q[5]+.1)return true}return false};return L.length'%(json.dumps(NP),json.dumps(Q))
R=sorted(re.search(r'island_(\d+_\d+)\.xml',f)[1] for b in(out,'/home/claude/mod') for f in glob.glob(b+'/data/tiles/*.xml') if '<track ' in open(f).read());R=sorted(set(R))
if len(sys.argv)>3: R=sys.argv[3].split(',')
o=[]
for t in R: o+=[dict(op='openTile',name='arid_island_'+t,discard=True),dict(op='js',code='await new Promise(r=>setTimeout(r,1200));return E.state.platforms.length'),dict(op='js',code=JS),dict(op='setPoles',newTracks=True,solid=False),dict(op='save',to='mod',max=120)]
json.dump(o,open(sys.argv[2],'w'));print(len(R),R)
