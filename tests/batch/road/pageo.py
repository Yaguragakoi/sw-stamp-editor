# SA・PA と駐車場の形。u：進む向き（m）、v：道の中心から外へ（m）
import numpy as np
def ss(x): x=np.clip(x,0,1);return x*x*(3-2*x)
DV=54.;BU=46.          # 奥行き、場内の半分の長さ
def inner(kind,u,w0):
    a=np.abs(np.asarray(u,float))
    if kind=='expc': a=a/.72;kind='exp'   # 小さい型：長さを 0.72 倍
    if kind=='exp': return 9+8*ss((88-a)/36)
    return np.full(a.shape,w0)
def outer(kind,u,w0):
    a=np.abs(np.asarray(u,float))
    if kind=='expc': a=a/.72;kind='exp'   # 小さい型：長さを 0.72 倍
    if kind=='exp': return np.where(a>BU+16,9+4.2*ss((132-a)/30)+.8*ss((104-a)/16)+11*ss((90-a)/30),np.maximum(9+4.2+.8+11*ss((90-a)/30),25+(DV-25)*ss((BU+16-a)/16)))
    return w0+6.*ss((38-a)/14)+18.5*ss((30-a)/8)
def ext(kind): return 132. if kind=='exp' else 95. if kind=='expc' else 38.
def area(kind,w0,st=2.):
    U,V=np.meshgrid(np.arange(-ext(kind),ext(kind)+.1,st),np.arange(w0-3,(DV if kind[:3]=='exp' else w0+24.5)+1.1,st));U=U.ravel();V=V.ravel();k=V<=outer(kind,U,w0)+.6;return U[k],V[k]
