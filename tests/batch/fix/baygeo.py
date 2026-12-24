# 東京湾（横浜〜川崎〜東京〜房総）の海岸線。ここの折れ線が正。海＝SEA、島＝ISL、手を入れる範囲＝R
import numpy as np
from shapely.geometry import Polygon,LineString,Point,box;from shapely.ops import unary_union
COAST=[(22716,3440),(22716,3566.5),(22997,3566.5),(22997,3716),(23031.5,3716),(23031.5,3794),(22886,3794),(22886,3833),(23029.5,3833),(23029.5,3958),   # 本牧ふ頭・山下ふ頭・新港ふ頭
 (23149.5,3958),(23149.5,3921.5),(23326,3921.5),(23326,3988),   # 大さん橋の付け根・瑞穂の緑地
 (23546,3988),(23546,4255),(23766,4255),(23766,4335),(23808,4335),(23808,3988),(23985,3988),(23985,4128),   # 京浜運河
 (24392,4128),(24392,4200),(24236,4408),(24478,4612),(24560,4612),(24838,4438),(24968,4180),(24968,3985),(24905,3880),(24520,3584),(24052,3584),(23842,3214),(23500,3262),(23312,3000),(23398,2700),(23398,2500),(23290,2430)]
SEAW=[(23100,2280),(22690,2280),(22690,3440)]   # 外海の側の閉じ線（海岸ではない）
INNER=box(23608,4000,23766,4213)   # 運河にかこまれた島（W1 と W2 と北の運河の間）
W1=[(23608,3988),(23608,4213),(23766,4213),(23766,3988)]
DAI=[(23232,3492),(23350,3492),(23376,3530),(23376,3700),(23346,3742),(23232,3742)]   # 大黒ふ頭
_r=np.load('/home/claude/shin/rivers.npz');RA=_r['A'];RW=_r['W']
SEA0=Polygon(COAST+SEAW).buffer(0)
ISL=[Polygon(W1),Polygon(DAI)]
SEA=SEA0.difference(unary_union(ISL))
k_=(RA[:,0]>22900)&(RA[:,0]<24700)&(RA[:,1]>4080)&(RA[:,1]<4900)
RIV=unary_union([Point(p).buffer(w+3.) for p,w in zip(RA[k_],RW[k_])]).difference(unary_union(ISL).buffer(3))
PORT=[box(23396,2582,23447,2662),box(24388,3462,24544,3536),box(22716,3560,23000,3718),box(22880,3712,23034,3797),box(22815,3836,23034,4032),box(23026,3950,23332,4036),Polygon(W1),Polygon(DAI)]
DECK=[box(22729,3565,22998.5,3712),box(22822,3838,23031.5,4024),box(23140,3919.5,23329,4026),box(23090,3604,23151.5,3959)]
LC=LineString(COAST);OPEN=[COAST[0],COAST[-1]]
LAND_EDGE=unary_union([LC]+[g.exterior for g in ISL])
R=unary_union([LAND_EDGE.buffer(50),box(22700,3560,23340,4090),box(23540,3980,23990,4345)]+[g.buffer(12) for g in ISL]+[g.buffer(18) for g in PORT[:2]]+[Polygon([(24236,4408),(24478,4612),(24500,4330),(24392,4200)])]).difference(RIV.difference(SEA.buffer(9)).buffer(5))
R=R.difference(box(20000,0,30000,2395)).difference(box(20000,0,22960,3438)).buffer(0)
SW_=SEA.buffer(0).union(RIV.intersection(SEA.buffer(9))).buffer(0)   # 水面（川の口をふくむ）
GS=unary_union([LAND_EDGE.buffer(14)]+PORT)   # 灰色に塗る範囲
QUAY=LAND_EDGE.difference(RIV.buffer(-4))   # 岸壁を立てる線
if __name__=='__main__':   # 家と木がよける場所に足す
    from shapely import contains_xy
    PW=np.load('/home/claude/yk/padw.npy');zz,xx=np.mgrid[:PW.shape[0],:PW.shape[1]];x=xx*5.-997.5;z=zz*5.-997.5;m=(x>22600)&(x<25100)&(z>2300)&(z<4700);g=unary_union([LAND_EDGE.buffer(16)]+[p.buffer(3) for p in PORT]);q=np.zeros_like(PW);q[m]=contains_xy(g,x[m],z[m]);print('よける升',int((q&~PW).sum()));np.save('/home/claude/yk/padw.npy',PW|q)
