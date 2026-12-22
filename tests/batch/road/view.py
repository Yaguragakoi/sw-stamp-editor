import ov as O,numpy as np
import sgen as SG
B=(('a',(18000,23300,3000,5050)),('b',(14500,18600,2250,4050)),('b2',(10700,14700,2250,5100)),('c',(7700,11200,5400,8400)),('d',(3300,7900,5700,8100)))
def view(lines,H,pts={},sel=None):
    from base import rails
    O.big=lambda:(H,0);S=rails('/home/claude/out2/')
    for f,b in B:
        if sel and f not in sel: continue
        w=27;O.ov(*b,f'/home/claude/road/{f}.png',w=w,dpi=60,step=200,lines=[(SG.l,'b-')]+lines,pts=pts,S=S)
