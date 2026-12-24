# 仮説：行きたい枝 W の最初の節 W2 を過ぎた先で、反対の枝 U の節が W から r 以内にあると乗り移る。swrule.py <out>
import sys;sys.path[:0]=['/home/claude/trk'];from swgeo import *
def proj(q,P):
    b=(9e9,0);s=0
    for a,c in zip(P[:-1],P[1:]):
        e=(c-a)[XZ];l=np.hypot(*e);t=np.clip((q-a)[XZ]@e/(e@e),0,1);d=np.hypot(*((q-a)[XZ]-e*t))
        if d<b[0]: b=(d,s+t*l)
        s+=l
    return b
def risk(T,n,g=None):
    """{'L':(最小の横距離, その節の W 上の位置, W2 の位置), 'R':…}：W2 より先の U の節だけ"""
    g=g or geo_(T,n);P={z:pl(T,n,g[z],45) for z in 'LR'};o={}
    for w,u in('LR','RL'):
        W,U=P[w],P[u];w2=np.hypot(*(W[1]-W[0])[XZ]);c=[(d,s) for d,s in (proj(q,W) for q in U[1:]) if s>w2+.1];o[w]=(*(min(c) if c else (99.,0.)),w2)
    return g,o
if __name__=='__main__':
    T=Trk(sys.argv[1]);R=[risk(T,n) for n in T.l if len(T.l[n])==3];lab=lambda g:f"{g['n'][0][0]}_{g['n'][0][1]}:{g['n'][1][5:]}"
    for th in(1.,1.2,1.35): print(th,'左で危ない',sum(o['L'][0]<th for g,o in R),'右で危ない',sum(o['R'][0]<th for g,o in R),'どちらか',sum(min(o['L'][0],o['R'][0])<th for g,o in R),'/',len(R))
    if len(sys.argv)>2:
        D={lab(g):(g,o) for g,o in R}
        for a in sys.argv[2:]: g,o=D[a];print(a,'左へ:',[round(float(v),2) for v in o['L']],'右へ:',[round(float(v),2) for v in o['R']])
