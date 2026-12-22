# 検車区の上屋の作り込み（追加メッシュ _dep2）。座標は depot.py と同じ：x＝線路方向、z＝横
import sys,math,os,re,numpy as np
from geo import *
O=np.array((23938.9,5165.2));TH=math.atan2(.658,.753);BX,BZ=24500,5500
YR,S0,S6=4.0,130.,259.;SH0,SH1=S0-6,S6+6;IN,OUT=-2.6,-25.;EAVE,RIDGE=11.5,14.2;oc=(IN+OUT)/2
V,P=Soup(),Soup()
ST=(118,128,136);DK=(74,82,90);RF=(96,104,112);CL=(178,184,186);CL2=(160,167,170);GL=(78,100,118);CO=(168,166,160);WH=(226,228,226);BL=(38,84,140);GR=(60,120,90);BK=(40,42,44);LT=(250,248,220)
o=OUT
# 壁：波板の縦すじ・窓の方立・腰壁の水切り・軒どい・縦どい
for x in np.arange(SH0+1.25,SH1-.5,1.25): box(V,x-.05,x+.05,4.62,7.98,o-.06,o,CL2,'tbsew')
for x in np.arange(SH0+2.5,SH1-1,2.5): box(V,x-.06,x+.06,8.0,9.6,o-.09,o,ST,'sew')
for y in (4.6,8.0,9.6): box(V,SH0,SH1,y-.06,y+.06,o-.14,o,ST,'tbs')
for z,sg in ((OUT-.6,-1),(IN+.6,1)):
    box(V,SH0-.6,SH1+.6,EAVE-.34,EAVE-.08,z-.16,z+.16,DK)
    for x in np.arange(SH0+10,SH1,20): box(V,x-.08,x+.08,3.0,EAVE-.2,z+sg*.02-.08,z+sg*.02+.08,DK,'nsew')
# 棟の換気塔（がらり付き）
for x in np.arange(SH0+8,SH1-8,18):
    box(V,x-4,x+4,RIDGE-.5,RIDGE+.95,oc-1.1,oc+1.1,CL,'nsew');box(V,x-4.3,x+4.3,RIDGE+.95,RIDGE+1.1,oc-1.45,oc+1.45,RF)
    for y in (RIDGE+.2,RIDGE+.42,RIDGE+.64):
        for z in (oc-1.12,oc+1.12): box(V,x-3.7,x+3.7,y,y+.08,z-.05,z+.05,DK,'tbns')
# 妻面：出入口の上に番線の板・梁・赤い限界の桁
for x,sg in ((SH0-.6,-1),(SH1+.6,1)):
    box(V,x-.12,x+.12,10.45,10.65,OUT-.6,IN+.6,DK)
    for t in (-18.,-9.):
        box(V,x+sg*.04-.05,x+sg*.04+.05,10.75,11.35,t-.55,t+.55,BL);box(V,x+sg*.1-.02,x+sg*.1+.02,10.85,11.25,t-(.08 if t==-18. else .28),t+(.08 if t==-18. else .28),WH)
        for q in (-2.1,2.1): box(V,x-.1,x+.1,YR,10.5,t+q-.07,t+q+.07,(214,170,40))
# 外壁の扉・庇・壁灯
for x in (SH0+15,SH0+75,SH0+130):
    box(V,x-.95,x+.95,3.0,6.3,o-.07,o,(92,104,112),'tsew');box(V,x-.03,x+.03,3.0,6.2,o-.1,o-.07,DK,'sew');box(V,x-1.4,x+1.4,6.5,6.62,o-1.1,o,ST)
    box(V,x-.25,x+.25,6.85,7.02,o-.35,o,LT)
# 事務所棟（2 階建て・外側に接続）
a,b,z0,z1=SH0+34,SH0+58,OUT-7.2,OUT-.02
box(V,a,b,2.4,3.35,z0,z1,CO,'nsew');box(V,a,b,3.35,10.2,z0,z1,WH,'nsew');box(V,a-.25,b+.25,10.2,10.5,z0-.25,z1,CO)
for z in (z0-.25,):box(V,a-.25,b+.25,10.5,10.95,z,z+.2,CO)
for x in (a-.25,b+.05): box(V,x,x+.2,10.5,10.95,z0-.05,z1,CO)
box(V,a-.02,b+.02,6.72,6.98,z0-.03,z1,(120,150,176),'nsew')
for fl in (4.35,7.75):
    for x in np.arange(a+1.5,b-1,3.0):
        if fl<5 and abs(x+.9-(a+b)/2)<2: continue
        box(V,x,x+1.9,fl,fl+1.5,z0-.05,z0,GL,'tbsew');box(V,x+.92,x+.98,fl,fl+1.5,z0-.08,z0-.05,WH,'sew');box(V,x-.1,x+2,fl-.1,fl,z0-.12,z0,ST,'tbsew')
    for x,sg in ((a,-1),(b,1)):
        for z in (z0+1.2,z0+4.2): box(V,min(x,x+sg*.05),max(x,x+sg*.05),fl,fl+1.5,z,z+1.7,GL)
c=(a+b)/2
box(V,c-1.3,c+1.3,3.35,5.9,z0-.06,z0,GL,'tsew');box(V,c-.03,c+.03,3.35,5.9,z0-.1,z0-.06,WH,'sew');box(V,c-2.1,c+2.1,6.1,6.3,z0-1.9,z0,ST)
for x in (c-1.9,c+1.9): box(V,x-.07,x+.07,3.1,6.1,z0-1.8,z0-1.66,ST,'nsew')
box(V,c-2.2,c+2.2,2.4,3.33,z0-2,z0,CO);box(V,c-2.2,c+2.2,2.4,3.17,z0-2.4,z0-2,CO)
for x in (a+3,a+6,b-5): # 室外機
    box(V,x,x+1.5,10.5,11.7,z0+2,z0+3,CL);cyl(V,x+.75,z0+2.5,.4,11.7,11.76,DK,12)
cyl(V,b-2.2,z1-2,1.0,10.9,12.9,(190,196,196),16);[box(V,b-2.2+i-.06,b-2.2+i+.06,10.5,10.9,z1-2+j-.06,z1-2+j+.06,ST) for i in(-.6,.6) for j in(-.6,.6)]
for S_ in (P,):
    box(S_,a,b,2.4,10.5,z0,z1,WH);box(S_,c-2.2,c+2.2,2.4,3.33,z0-2,z0,CO);box(S_,c-2.2,c+2.2,2.4,3.0,z0-2.5,z0-2,CO)
# 屋内：工具棚・部品箱（外側の通路の壁ぎわ）、天井の空調ダクト
rng=np.random.RandomState(4)
for x in np.arange(SH0+20,SH1-12,14):
    box(V,x,x+3,4.0,5.9,OUT+.35,OUT+.95,[(150,60,50),(60,96,140),(110,116,120)][rng.randint(3)]);
    for y in (4.45,4.95,5.45): box(V,x+.1,x+2.9,y,y+.05,OUT+.95,OUT+.98,WH,'tbn')
    box(P,x,x+3,4.0,5.9,OUT+.35,OUT+.95,ST)
box(V,SH0+4,SH1-4,10.2,10.75,-14.0,-13.0,(176,180,180))
for S_ in (V,P):
    pass
def world(S):
    R=S.xform(TH);
    for i in range(len(R.P)): R.P[i]=R.P[i]+[O[0]-BX,0,O[1]-BZ]
    return R
V,P=world(V),world(P)
out=sys.argv[1];os.makedirs(out+'/meshes/sw_port',exist_ok=True);os.makedirs(out+'/data/tiles',exist_ok=True)
f=write_meshes(V,out+'/meshes/sw_port/arid_island_26_8_dep2');write_phys(P,out+'/meshes/sw_port/arid_island_26_8_dep2_phys.phys');print(f,V.ntri(),P.ntri())
s=open('/home/claude/mod/data/tiles/arid_island_26_8.xml').read();assert '_dep2' not in s
m='\t\t<mesh id="dep_buf1_dep"';assert m in s
s=s.replace(m,''.join(f'\t\t<mesh id="sp_dep2_26_8_{k}_dep" file_name="meshes/sw_port/{os.path.basename(x)}">\n\t\t\t<transform/>\n\t\t</mesh>\n' for k,x in enumerate(f))+m,1)
m='\t\t<physics_mesh id="dep_buf1_ph_dep"';assert m in s
s=s.replace(m,'\t\t<physics_mesh id="spp_dep2_26_8_dep" file_name="meshes/sw_port/arid_island_26_8_dep2_phys.phys">\n\t\t\t<transform/>\n\t\t</physics_mesh>\n'+m,1)
open(out+'/data/tiles/arid_island_26_8.xml','w').write(s)
