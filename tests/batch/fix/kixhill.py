# 関空の駐機場に残っていた元の丘を、床の下へ下げる（見た目と当たり）。 kixhill.py <out>
import sys,re,os,struct,numpy as np
O=sys.argv[1].rstrip('/')+'/';X0,X1,Z0,Z1,Y=1950.,2116.,5008.,5096.,4.6
for n in('3_8','4_8'):
    a,b=map(int,n.split('_'));c=np.array([(a-2)*1000+500,(b-3)*1000+500.])
    for p in set(re.findall(r'file_name="(meshes/sw_(?:roads|real)/[^"]*)"',open(O+f'data/tiles/arid_island_{n}.xml').read())):
        q=O+p
        if not os.path.exists(q) or not re.search('_be|sw_real',p): continue
        B=bytearray(open(q,'rb').read());k=0
        def low(o,st,m):
            v=np.frombuffer(B,np.uint8).copy() if 0 else None;k=0
            for i in range(m):
                x,y,z=struct.unpack_from('<3f',B,o+i*st)
                if X0<x+c[0]<X1 and Z0<z+c[1]<Z1 and y>Y: struct.pack_into('<f',B,o+i*st+4,Y);k+=1
            return k
        if p.endswith('.mesh'): k=low(14,28,struct.unpack_from('<H',B,8)[0])
        else:
            o=8
            for _ in range(struct.unpack_from('<H',B,6)[0]): m=struct.unpack_from('<H',B,o)[0];o+=2;k+=low(o,12,m);o+=m*12;s=struct.unpack_from('<H',B,o)[0];o+=2;assert s==0
            assert o==len(B)
        print(p,k)
        if k: os.unlink(q);open(q,'wb').write(B)
