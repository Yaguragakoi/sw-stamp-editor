# 東京（25_8）は、東海道の駅（out_stn）と東北の駅（out_stnT）が同じ印 sws で同じタイルに入る。あとから入れるほうが前のを消すので、T の側に両方を入れておく
import json,re
a=json.load(open('/home/claude/out_stn/insert_stn.json'));p='/home/claude/out_stnT/insert_stn.json';b=json.load(open(p));ids=lambda I:set(re.findall(r' id="([^"]*)"',json.dumps(I).replace('\\"','"')))
for k in set(a)&set(b):
    if any(x in b[k].get(t,[]) for t in a[k] for x in a[k][t]): print(k,'もう入っている');continue
    c=ids(a[k])&ids(b[k]);s=json.dumps(b[k])
    for i in sorted(c,key=len,reverse=True): s=s.replace(f'\\"{i}\\"',f'\\"swsT{i[3:]}\\"')
    q=json.loads(s);assert not ids(a[k])&ids(q)
    for t in a[k]: q[t]=q.get(t,[])+a[k][t]
    b[k]=q;print(k,'まとめた',{t:len(v) for t,v in q.items()},'名前を変えた',len(c))
json.dump(b,open(p,'w'),ensure_ascii=False)
