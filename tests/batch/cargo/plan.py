import sys;sys.path.insert(0,'/home/claude/cargo');from spots import *;import subprocess
from PIL import Image,ImageDraw,ImageFont
FT=next(f for f in ('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc','/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc') if os.path.exists(f)) if any(os.path.exists(f) for f in('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc','/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc')) else subprocess.run("fc-list :lang=ja file | head -1 | cut -d: -f1",shell=True,capture_output=True,text=True).stdout.strip()
F=lambda s:ImageFont.truetype(FT,s)
def shot(out,b,px,P,ax,edit=True):
    f='/tmp/plan.png';subprocess.run(['python3','/home/claude/insp/topv.py',out,f,*map(str,b),str(px)],check=True);I=Image.open(f).convert('RGB');D=ImageDraw.Draw(I);H=I.height;q=lambda p:((p[0]-b[0])/px,H-(p[1]-b[2])/px);ax=np.array(ax);n=np.array([-ax[1],ax[0]])
    if edit:
        for i,x,z,M,sx,sz in AR:
            if b[0]<x<b[1] and b[2]<z<b[3]: D.polygon([q(np.array([x,z])+M[0][[0,2]]*sx*a+M[2][[0,2]]*sz*c) for a,c in((-1,-1),(1,-1),(1,1),(-1,1))],outline=(90,220,255),width=3)
    for p in P: D.polygon([q(np.array(p)+ax*a*3.9+n*c*1.6) for a,c in((-1,-1),(1,-1),(1,1),(-1,1))],fill=(255,225,0),outline=(0,0,0))
    return I
def title(I,t,s=30):
    J=Image.new('RGB',(I.width,I.height+s+18),(24,30,40));J.paste(I,(0,s+18));ImageDraw.Draw(J).text((12,6),t,font=F(s),fill='white');return J
pf=json.load(open('/home/claude/cargo/port_free2.json'));sel=json.load(open('/home/claude/cargo/sel.json'));im=[]
for n,r in pf.items():
    d,c,ax,Q=next(b for b in r['blocks'] if abs(np.dot(b[2],r['ax']))>.9);c=np.array(c);I=shot('/home/claude/out_d2',(c[0]-75,c[0]+75,c[1]-65,c[1]+65),.18,Q,ax);im.append(title(I.resize((760,int(I.height*760/I.width))),f"{r['name']}　{len(Q)}個"))
W=760;h=im[0].height;A=Image.new('RGB',(W*2+12,h*3+24),(24,30,40))
for i,I in enumerate(im): A.paste(I,((i%2)*(W+12),(i//2)*(h+12)))
D=ImageDraw.Draw(A);x,y=W+40,2*(h+12)+60
D.rectangle([x,y,x+46,y+22],fill=(255,225,0));D.text((x+64,y-8),'コンテナの出る場所',font=F(28),fill='white');D.rectangle([x,y+60,x+46,y+82],outline=(90,220,255),width=3);D.text((x+64,y+52),'作業台で船・車・列車が出る範囲',font=F(28),fill='white')
A.save('/mnt/user-data/outputs/izu_cargo/plan_ports.png')
R=json.load(open('/home/claude/cargo/rail_spots2.json'));im=[]
for n,nm,b in(('sumi','隅田川貨物ターミナル（中ほど）',(24345,24430,5790,6040)),('suit','吹田貨物ターミナル（中ほど）',(3990,4240,6595,6680)),('yoky','横浜港貨物駅',(23150,23400,3990,4075)),('ngyy','名古屋港貨物駅',(9915,10165,5695,5780))):
    y=json.load(open(f'/home/claude/cargo/y_{n}.json'))
    for out,P,t in(('/home/claude/out_c',sel[n],'前の案'),('/home/claude/out_d2',R[n],f'新しい案　全部で{len(R[n])}個')):
        I=shot(out,b,.2,P,y['u'],False)
        if n=='sumi': I=I.rotate(-90,expand=True)
        im.append(title(I.resize((1500,int(I.height*1500/I.width))),f'{nm}　{t}',28))
H=sum(i.height+8 for i in im);A=Image.new('RGB',(1500,H),(24,30,40));yy=0
for i in im: A.paste(i,(0,yy));yy+=i.height+8
A.save('/mnt/user-data/outputs/izu_cargo/plan_freight.png');print(A.size)
