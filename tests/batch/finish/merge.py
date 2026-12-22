# INS（タイル→差し込む行）を XML に入れる。前に入れた分（id="swq_…" / "swf_…"）は消してから
import re
def merge(s,ins,pre):
    s=re.sub(r'[\t ]*<(\w+)\s+id="'+pre+r'_[^"]*"[^>]*?(?:/>|>[\s\S]*?</\1>)[\t ]*\r?\n?','',s)
    for sec,L in ins.items():
        if not L: continue
        t='\n'.join(L)
        if re.search(rf'<{sec}\s*/>',s): s=re.sub(rf'<{sec}\s*/>',lambda m:f'<{sec}>\n{t}\n\t</{sec}>',s,count=1)
        elif f'</{sec}>' in s: i=s.rindex(f'</{sec}>');j=s.rindex('\n',0,i)+1;s=s[:j]+t+'\n'+s[j:]
        else: raise Exception('節がない '+sec)
    return s
