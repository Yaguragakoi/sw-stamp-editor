# 新しい在来線の駅（宇都宮線・日光線・高崎線・信越線）の駅名標・小物
import sys,io,contextlib,json,pickle;sys.path[:0]=['/home/claude/yk','/home/claude/chuo'];sys.argv=['x']
src=open('/home/claude/yk/finish.py').read()
import os;os.environ['HL']='/home/claude/chuo/H5.npy'
with contextlib.redirect_stdout(io.StringIO()): from dp1 import *
NS=pickle.load(open('/home/claude/chuo/ns.pkl','rb'));EN,_=pickle.load(open('/home/claude/chuo/lines.pkl','rb'));new={}
for p in(NS['U'],NS['K']):
    for n,(a,b) in p.ST.items(): x=p.at((a+b)/2);new[n]=(float(x[0]),float(x[1]))
a,b=EN.ST['長野'];x=EN.at((a+b)/2);NG=(float(x[0]),float(x[1]))
KN=dict(大宮='おおみや',小山='おやま',宇都宮='うつのみや',鹿沼='かぬま',日光='にっこう',熊谷='くまがや',高崎='たかさき',安中='あんなか',軽井沢='かるいざわ',小諸='こもろ',屋代='やしろ',長野='ながの')
s=src.replace("K=dict(","W.clear();W.update(%r)\nK=dict("%{**new,'長野':NG,'東京':(23758,4988)}).replace("SHOW={","K.update(%r)\nLN=[((240,120,20),['東京','大宮','小山','宇都宮']),((60,150,90),['宇都宮','鹿沼','日光']),((240,120,20),['大宮','熊谷','高崎']),((40,150,110),['高崎','安中','軽井沢','小諸','屋代','長野'])]\nSHOW={"%KN)
s=s.replace("    if n=='横浜': nb","    if n in('東京','長野'): continue\n    if n=='大宮': nb=['東京','小山'];col=(240,120,20)\n    if n=='横浜': nb")
s=s[:s.index("G=[('24_6'")];exec(s)
T=sorted({(2+int(x//1000),3+int(z//1000)) for x,z in new.values()});o=[]
for X,Y in T:
    q=[k for k in ops(f'{X}_{Y}',None) if k['op']!='setPoles'];q[0]['discard']=True;o+=q
json.dump(o,open('/tmp/names2.json','w'));print(T)
