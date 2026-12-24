# 空港と港への道。いまの net.pkl（1223e）に足す。何度でもやり直せる
import sys,os,pickle,shutil;os.environ['OUT4']='/home/claude/out4_r1/';sys.argv=['x']
from fin import *
E,IC,RO,RM,LO,AK=pickle.load(open('net_1223e.pkl','rb'));N={r.name:r for r in RO}
def near(o,p): K=cKDTree(o.at(np.arange(0,o.L,.5)));d,i=K.query(p);return i*.5,o.at(i*.5)
def add(name,P,j0=None,j1=None,y0=None,y1=None,via=None,Rm=60.,W=4.):
    P=[np.array(p,float) for p in P]
    if j0:   # 相手の道に直角に入る
        q,a=near(N[j0],P[0]);sd=1 if (P[1]-a)@(N[j0].at(q,1.)-a)>0 else -1;P=[a,N[j0].at(q,sd*30.)]+P[1:]
    if j1: q,a=near(N[j1],P[-1]);sd=1 if (P[-2]-a)@(N[j1].at(q,1.)-a)>0 else -1;P=P[:-1]+[N[j1].at(q,sd*30.),a]
    l,R=curve(P,Rm,4.);r=Path(l,name,W,'loc');r.y0=y0;r.y1=y1;r.join0=(N[j0],) if j0 else None;r.join=(N[j1],q,sd) if j1 else None;r.ic=None;r.xi=0;r.end=None;r.icq=None;r.dp=None;r.Rm=None
    if via: K=cKDTree(r.l);r.via=[(float(r.d[K.query(p)[1]]),y) for p,y in via]
    else: r.via=None
    r.env();finalize(r);r.added=True;RO.append(r);N[name]=r;e=r.y-r.gc
    print(name,'長さ',round(r.L),'R',round(r.R),'踏切',[(round(a),round(b),round(c,1)) for a,b,c in r.xr],'高さ',r.y.min().round(1),r.y.max().round(1),'端',r.y[0].round(2),r.y[-1].round(2),'勾配',np.abs(np.gradient(r.y,r.d)).max().round(3),'無理',round(r.bad,2),'トンネル',r.tun);return r
add('湾岸道路',[(23578,4745),(23645,4660),(23705,4480),(23850,4420),(23905,4320),(23890,4120),(23868,4000),(23845,3885)],'国道246号',y1=5.0,via=[((23860,3967),10.8)])
add('名港通',[(10294,6135),(10225,6075),(10150,5985),(10050,5958),(9965,5932),(9936,5902)],'桜通',y1=4.63)
add('中部国際空港連絡橋',[(9705,5300),(9640,5296),(9520,5288),(9410,5268),(9345,5232),(9324.2,5209.8)],y0=4.62,y1=5.0,via=[((9560,5291),14.)])
add('国道26号',[(3520,5783),(3470,5735),(3390,5690),(3345,5600),(3290,5480),(3130,5380),(2950,5220),(2720,4980),(2560,4800),(2400,4760),(2250,4770),(2180,4840),(2158,4900),(2150,4978)],'国道423号',y1=5.92,via=[((2162,4880),13.0)])
add('大阪港通',[(3230,5640),(3280,5642),(3360,5640)],j1='国道26号',y0=4.32)
add('本牧通り',[(22588,4080),(22566,4010),(22590,3950),(22680,3885),(22790,3872),(22850,3872)],'保土ヶ谷バイパス',y1=3.65)
add('本牧ふ頭線',[(22705,3880),(22690,3800),(22705,3740),(22765,3696)],'本牧通り',y1=3.62)
import json
for s_ in json.load(open('/home/claude/land2/site.json')):   # 名所への道（land2/pick.py が見つけたもの）
    if s_.get('link'): k=s_['link'];add(s_['name']+'道',[k[2],k[3],k[4]] if 0 else [k[2],k[4]],k[1],y1=s_['fl'] if 'fl' in s_ else round(s_['h'],2))
# 貨物ターミナル（fix/frgeo.py）：国道17号は引込線の踏切に合わせて縦断を引き直す。専用の道も足す
import copy;r=N['国道17号'];o_=copy.deepcopy(r);r.env();finalize(r);q_=np.arange(0,r.L,2.);dq=np.array([r.h(q)-o_.h(near(o_,r.at(q))[0]) for q in q_[::4]]);print('国道17号 踏切',[(round(a),round(b),round(float(c),2)) for a,b,c in r.xr],'変わった所',[round(float(q)) for q in q_[::4][np.abs(dq)>.04]][::4],'最大',np.abs(dq).max().round(2))
add('隅田川貨物ターミナル連絡道',[(24305,5440),(24375,5440),(24412,5500),(24416.6,5580),(24416.6,5723.6)],'国道17号',y1=3.68)
z_=N['新御堂筋'];e_=max((z_.l[0],z_.l[-1]),key=lambda p:p[1]);ye=float(z_.h(0 if np.hypot(*(z_.l[0]-e_))<1 else z_.L));print('新御堂筋の端',e_,ye)
add('吹田貨物ターミナル連絡道',[e_,e_+[2,25],(3330,6545),(3420,6598),(3560,6612),(3820,6612.2)],y0=ye,y1=4.68,via=[((3530,6609),5.3),((3580,6612),6.2),((3640,6612),6.6),((3700,6612),6.2),((3760,6612),5.5),((3795,6612),4.9)])
pickle.dump((E,IC,RO,RM,LO,AK),open('net.pkl','wb'));print(len(RO))
if '--p' in os.environ.get('P',''):
    for n in('本牧通り','本牧ふ頭線'): r=N[n];print(n,[(round(a),round(float(y),1),round(float(g),1)) for a,y,g in list(zip(r.d,r.y,r.e))[::3]])
    o=N['保土ヶ谷バイパス'];print([(round(q),o.at(q).round().tolist(),round(float(o.h(q)),1)) for q in range(0,260,20)])
