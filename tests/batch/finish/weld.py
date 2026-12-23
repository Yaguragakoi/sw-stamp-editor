# 離れているが重なっている線路の端どうしをつなぐ（1 タイルの中）。 python3 weld.py <out> <X> <Y>
import sys,re,numpy as np
f=f'{sys.argv[1]}/data/tiles/arid_island_{sys.argv[2]}_{sys.argv[3]}.xml';s=open(f).read();m=re.search(r'<train_tracks>([\s\S]*?)</train_tracks>',s);b=m[1];P={};L={}
for i,x in re.findall(r'<track\b[^>]*id="([^"]*)"[^>]*>([\s\S]*?)</track>',b): P[i]=np.array([float((re.search(r'\b'+k+r'="([^"]*)"',x) or [0,0])[1]) for k in('30','31','32')]);L[i]=set(re.findall(r'<link\b[^>]*id="([^"]*)"',x))
E=[i for i in P if len(L[i])<=1];U=set()
for a in E:
    if a in U: continue
    if max(abs(P[a][0]),abs(P[a][2]))>499: continue
    o=P[a]-P[next(iter(L[a]))];o/=np.linalg.norm(o);c=sorted([(np.linalg.norm(P[a]-P[k]),k) for k in E if k!=a and k not in L[a] and (np.linalg.norm(P[k]-P[a])<.3 or (P[k]-P[a])@o/np.linalg.norm(P[k]-P[a])>.98)])or[(999,a)];c=c[0];print(a,P[a].round(1),len(L[a]),'→',round(c[0],2),c[1],len(L[c[1]]))
    if c[0]<22 and c[1] in E and c[1] not in U:
        k=c[1];U|={a,k}
        for u,v in((a,k),(k,a)): b=re.sub(r'(<track\b[^>]*id="'+re.escape(u)+r'"[^>]*>[\s\S]*?)(\s*</links>|<links\s*/>)',lambda q:q[1]+(f'\n\t\t\t\t<link id="{v}"/>'+q[2] if '/links' in q[2] else f'<links>\n\t\t\t\t<link id="{v}"/>\n\t\t\t</links>'),b,count=1)
s=s[:m.start(1)]+b+s[m.end(1):];open(f,'w').write(s);print('つないだ',len(U)//2)
