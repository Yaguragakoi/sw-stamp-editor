# 目の高さの写真：線 L の弦長 q、左右 o、高さ h から、q2 を見る
from gen import *
def eye(n,L,q,o,h,q2,o2,h2):
    a=L.at(q,o);b=L.at(q2,o2);return dict(op='screenshot',name=n,view='p',x=0.1,z=0.1,eye=[a[0],a[2]+.5+h,a[1]],at=[b[0],b[2]+.5+h2,b[1]],max=60)
