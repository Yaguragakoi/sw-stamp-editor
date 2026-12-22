from gen import *
def yk_ops():
    L,ops,S=yk();s=St(L);C=dict(op='js',code="E.setMode('stamp');return 1")
    a,b=S['of'];s.island(a+1,b-1,-5,5,60,'大船')
    a,b=S['km'];s.island(a+1,b-1,-5,5,70,'鎌倉')
    a,b=S['zu'];p=s.island(a+1,b-1,-2.5,-12.5,60,'逗子 島',exits=())
    q=s.plat(a+1,b-1,2.5+3.35,note='逗子 片面');s.part(q,'stairs',60);s.part(p,'exitFar');s.part(p,'exitOut')
    s.furnish(q,b-a-2,False,[(47,73)],(24,104))
    a,b=S['yo'];p=s.side(a,b,-5,1,85.5,'横須賀 1');q=s.side(a,S['dend']-1,5,-1,None,'横須賀 2')
    a,b=S['ku'];s.island(a+1,b-2,-5,5,45,'久里浜',exits=('exitOut',))
    wb=[]
    for q,o in ((S['ku'][0]+22,-15),(S['ku'][0]+62,-15)):
        x,z,y=L.at(q,o);bx,bz,_=L.at(q,o-9);ax,az,_=L.at(q+5,o);r=round(math.degrees(math.atan2(ax-x,az-z)),1)
        wb.append(dict(op='placeWorkbench',x=round(bx,2),z=round(bz,2),rotY=r,area=dict(type='rail',x=round(x,2),z=round(z,2)),max=300,note='久里浜 留置線'))
    # 渡り線（東海道の上り⇔下り）
    P=R['24_6'][0];o=L.o;A=[np.array(P[f'swt2_{k}']) for k in range(143,155)];B=[np.array(P[f'swt1_{k+1}']) for k in range(143,155)];n=len(A)-1
    cr=[(lambda w:(a*(1-w)+c*w))(ramp(0,n,0,1)(k)) for k,(a,c) in enumerate(zip(A,B))]
    cross=[dict(op='drawTrack',points=[[round(q[0]-o[0],2),round(q[2]-o[1],2),round(q[1]-.5,2),'ground'] for q in cr],snap='ends',exact=True,terrain=False,allowConflict=True,note='渡り線')]
    sh=[C]+[SHOT('Y'+n,L,q,z,v) for n,q,z,v in (('of',160,110,'p'),('jT',60,150,'top'),('km',425,110,'p'),('kz',560,200,'p'),('zu',715,120,'p'),('zuT',715,190,'top'),('ta',900,220,'p'),('yo',1070,90,'p'),('yoT',1070,130,'top'),('ku',1360,110,'p'),('kuT',1340,180,'top'))]
    return [dict(op='openTile',name='arid_island_24_6'),dict(op='addNeighbor',tiles=[[0,-1]])]+ops+cross+s.ops+[dict(op='fixBleed',max=200)]+wb+sh+[dict(op='save',to='mod',max=1500)]
def iz_ops():
    L,ops,S=izu();st=S['st'];s=St(L,2);C=dict(op='js',code="E.setMode('stamp');return 1")
    def two(k,n,h,br):
        a,b=st[k];p=s.side(a,b,2.5,1,None,n+' 1');q=s.side(a,b,-2.5,-1,h,n+' 2');s.part(p,'bridge',br);return p
    two('aj','網代',14,48)
    a,b=st['ito'];s.island(a,b,-5,5,42,'伊東')
    a,b=st['ko'];p=s.island(a,b,-5,5,42,'伊豆高原',exits=('exitFar','concOut+','concOut+','exitOut'))
    a,b=st['at'];s.side(a,b,0,1,14,'伊豆熱川')
    two('in','伊豆稲取',14,48)
    a,b=st['kz'];s.side(a,b,0,1,14,'河津')
    a,b=st['sh'];s.island(a,b-2,-5,5,36,'伊豆急下田')
    m=lambda k:sum(st[k])/2
    q=S['ks'][1]-20;x,z,y=L.at(q,10);bx,bz,_=L.at(q,10+9);ax,az,_=L.at(q+5,10)
    wb=[dict(op='placeWorkbench',x=round(bx,2),z=round(bz,2),rotY=round(math.degrees(math.atan2(ax-x,az-z)),1),area=dict(type='rail',x=round(x,2),z=round(z,2)),max=300,note='伊豆高原 留置線')]
    sh=[C]+[SHOT('Z'+n,L,q,z,v) for n,q,z,v in (('at',40,100,'p'),('atT',40,150,'top'),('aj',m('aj'),100,'p'),('t2',480,150,'p'),('ito',m('ito'),110,'p'),('itT',m('ito'),200,'top'),('kn',880,160,'p'),('ko',m('ko'),110,'p'),('koT',m('ko'),170,'top'),('k2',1430,170,'p'),('ata',m('at'),110,'p'),('br',1830,130,'p'),('t5',1930,150,'p'),('in',m('in'),110,'p'),('kz',m('kz'),110,'p'),('t6',2350,170,'p'),('kd',2520,200,'p'),('sh',m('sh'),110,'p'))]
    return [dict(op='openTile',name='arid_island_21_5'),dict(op='addNeighbor',tiles=[[0,-1],[-1,-1],[-1,-2]])]+ops+s.ops+[dict(op='fixBleed',max=200)]+wb+sh+[dict(op='save',to='mod',max=1500)]
json.dump(yk_ops(),open('/tmp/yk.json','w'));json.dump(iz_ops(),open('/tmp/iz.json','w'))
