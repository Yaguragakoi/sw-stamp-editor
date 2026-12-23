# 名所・空港・漁港の地図（/tmp/top.png が要る）： spots.py <out.png>
import sys,json,pickle,numpy as np;from PIL import Image,ImageDraw,ImageFont
I=Image.open('/tmp/top.png').convert('RGB');W,H=I.size;s=.36;I=I.resize((int(W*s),int(H*s)),Image.LANCZOS);k=s/2.;D=ImageDraw.Draw(I);F=lambda n:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',n)
P=lambda x,z:(x*k,I.size[1]-z*k)
S=[(q['name'],*q['p'],(214,40,40)) for q in json.load(open('/home/claude/land2/site.json'))]+[('江の島',21812,3338,(214,40,40))]+[(n+'漁港',x,z,(20,90,200)) for n,_,(x,z,_g) in json.load(open('/home/claude/land2/gyo.json'))]+[(n,x,z,(110,40,170)) for n,x,z in(('羽田空港',23760,3700),('中部国際空港',9170,5000),('関西空港',2016,5150),('静岡空港',15300,2120),('大島空港',20552,369),('鹿島の滑走路',26450,4540))]
B=[];f=F(19)
for n,x,z,c in sorted(S,key=lambda q:-q[2]):
    a,b=P(x,z);w=D.textlength(n,font=f);best=None
    for dx,dy in((10,-12),(-w-10,-12),(-w/2,-34),(-w/2,10),(12,8),(-w-12,8),(12,-34),(-w-12,-34),(-w/2,-56),(-w/2,32)):
        r=(a+dx,b+dy,a+dx+w,b+dy+24);o=sum(max(0,min(r[2],q[2])-max(r[0],q[0]))*max(0,min(r[3],q[3])-max(r[1],q[1])) for q in B)+(1e6 if r[0]<2 or r[2]>I.size[0]-2 or r[1]<2 or r[3]>I.size[1]-2 else 0)
        if best is None or o<best[0]-1: best=(o,r)
    r=best[1];B+=[r,(a-7,b-7,a+7,b+7)];D.ellipse((a-6,b-6,a+6,b+6),fill=c,outline='white',width=2);D.text((r[0],r[1]-3),n,font=f,fill='white',stroke_width=3,stroke_fill=c)
D.rectangle((14,14,480,150),fill=(255,255,255));D.text((28,20),'新しく足した名所・漁港・空港',font=F(26),fill=(30,30,30))
for i,(t,c) in enumerate((('名所（飛び先あり）',(214,40,40)),('漁港（船の作業台つき）',(20,90,200)),('空港',(110,40,170)))): D.ellipse((30,66+i*27,44,80+i*27),fill=c);D.text((54,58+i*27),t,font=F(19),fill=(40,40,40))
I.save(sys.argv[1]);print(I.size)
