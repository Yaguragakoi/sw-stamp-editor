# 看板の文字：Noto Sans CJK JP の輪郭を粗く三角形に
import json,sys,numpy as np,shapely
from fontTools.ttLib import TTCollection
from fontTools.pens.recordingPen import DecomposingRecordingPen
from shapely.geometry import Polygon
from shapely.ops import unary_union
T=TTCollection('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc');F=next(f for f in T.fonts if 'JP' in f['name'].getDebugName(1));GS=F.getGlyphSet();CM=F.getBestCmap();UP=F['head'].unitsPerEm
def one(ch):
    p=DecomposingRecordingPen(GS);GS[CM[ord(ch)]].draw(p);C=[];cur=None
    for op,a in p.value:
        if op=='moveTo': cur=[a[0]]
        elif op=='lineTo': cur.append(a[0])
        elif op=='curveTo':
            p0,p1,p2,p3=[np.array(x,float) for x in(cur[-1],*a)]
            for t in(.5,1.): cur.append(tuple((1-t)**3*p0+3*(1-t)**2*t*p1+3*(1-t)*t*t*p2+t**3*p3))
        elif op in('closePath','endPath') and cur and len(cur)>2: C.append(cur)
    P=None
    for c in sorted(C,key=lambda c:-abs(Polygon(c).area)):
        q=Polygon(c).buffer(0);P=q if P is None else P.symmetric_difference(q)
    P=P.simplify(9)
    return [np.array(t.exterior.coords)[:3]/UP for t in shapely.constrained_delaunay_triangles(P).geoms],GS[CM[ord(ch)]].width/UP
_c={}
def text(s,vertical=False):
    """→ (n,3,2)。高さ 1、中心が原点"""
    R=[];x=0
    for i,ch in enumerate(s):
        if ch==' ': x+=.4;continue
        if ch not in _c: _c[ch]=one(ch)
        t,w=_c[ch];t=np.array(t)
        if vertical: R.append(t-[w/2,.38+i*1.02])
        else: R.append(t+[x,-.38]);x+=w
    A=np.concatenate(R);c=(A.reshape(-1,2).min(0)+A.reshape(-1,2).max(0))/2;return A-c
if __name__=='__main__':
    for s in('温泉','道の駅','東京'): print(s,len(text(s)))
