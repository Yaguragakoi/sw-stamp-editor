# 駐車場・SA の場所を選ぶ（地形を整える前に）
s=open('/home/claude/road/mesh.py').read();exec(s[:s.index("if __name__=='__main__':")])
prep_joints()
for r in RO: yards(r)
exec(open('/home/claude/road/pa.py').read());print('選んだ',len(choose()))
