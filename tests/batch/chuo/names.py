# 新しい駅の駅名標・小物（finish.py の仕組みを使う）
import sys,io,contextlib,json;sys.path[:0]=['/home/claude/yk','/home/claude/chuo']
import importlib;sys.argv=['x']
src=open('/home/claude/yk/finish.py').read()
import pickle
with contextlib.redirect_stdout(io.StringIO()): from lines import *
P,W_=pickle.load(open('/home/claude/chuo/lines.pkl','rb'));new={}
for p in(P,W_):
    for n,(a,b) in p.ST.items():
        if n=='塩尻W': continue
        x=p.at((a+b)/2,7.5 if n=='塩尻' else 0);new[n]=(float(x[0]),float(x[1]))
KN=dict(新宿='しんじゅく',八王子='はちおうじ',大月='おおつき',甲府='こうふ',韮崎='にらさき',上諏訪='かみすわ',塩尻='しおじり',松本='まつもと',長野='ながの',木曽福島='きそふくしま',中津川='なかつがわ',多治見='たじみ')
s=src.replace("K=dict(","W.update(%r)\nK=dict("%new).replace("SHOW={","K.update(%r)\nLN+=[((0,120,190),['東京','新宿','八王子','大月','甲府','韮崎','上諏訪','塩尻']),((236,110,50),['塩尻','松本','長野']),((240,130,30),['名古屋','多治見','中津川','木曽福島','塩尻'])]\nSHOW={"%KN)
s=s.replace("    if n=='横浜': nb","    if n=='塩尻': nb=['上諏訪','松本']\n    if n=='横浜': nb")
s=s[:s.index("G=[('24_6'")];exec(s)
T=sorted({(2+int(x//1000),3+int(z//1000)) for x,z in new.values()});o=[]
for X,Y in T:
    q=ops(f'{X}_{Y}',None);q=[k for k in q if k['op']!='setPoles'];q[0]['discard']=True;o+=q
json.dump(o,open('/tmp/names.json','w'));print(T)
