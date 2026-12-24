# 保存用の版どうしで、同じ中身のファイルをハードリンクにまとめて空きを作る（何も消えない）
import os,sys,filecmp
A=sys.argv[1:];S={};free=0
for a in A:
    for d,_,F in os.walk(a):
        for f in F:
            p=os.path.join(d,f);r=os.path.relpath(p,a);s=os.stat(p)
            for q in S.setdefault(r,[]):
                t=os.stat(q)
                if t.st_ino==s.st_ino: break
                if t.st_size==s.st_size and filecmp.cmp(p,q,False): os.link(q,p+'.lnk');os.replace(p+'.lnk',p);free+=s.st_size if s.st_nlink==1 else 0;break
            else: S[r].append(p)
print('空いた',round(free/1e9,2),'GB')
