# 新幹線基地の古い作業台 2 つ（yard.py の並んだ作業台に置きかえ）
import re,sys
p=sys.argv[1].rstrip('/')+'/data/tiles/arid_island_25_7.xml';s=open(p).read();s,n=re.subn(r'[\t ]*<(\w+) id="swe[1-4]_(?:bench|benchphys|edit|interact)"[\s\S]*?</\1>[\t ]*\r?\n','',s);open(p,'w').write(s);print('古い作業台の部品を外した',n)
