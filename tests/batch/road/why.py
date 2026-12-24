s=open('mesh.py').read();exec(s[:s.index("if __name__=='__main__':")]);prep_joints()
for r in RO: yards(r)
src=open('pa.py').read();src=src.replace("return None","return _W()");src=src.replace("def okspot(","import sys as S1\ndef _W(): WH.append(S1._getframe(1).f_lineno)\nWH=[]\ndef okspot(");exec(compile(src,'PA','exec'));L=src.split('\n')
for n,en,lo,la,x in SA:
    if n not in('養老SA','談合坂SA','双葉SA','諏訪湖SA','恵那峡SA'): continue
    p=XP[x];g=np.array(_ll(lo,la));q0=float(p.d[np.hypot(*(p.l-g).T).argmin()]);WH.clear()
    for sd in(1,-1):
        for q in np.arange(q0-1300,q0+1301,20.): okspot(p,q,sd,'exp')
    print(n,[(c,L[k-1].strip()[:70]) for k,c in collections.Counter(WH).most_common(6)])
