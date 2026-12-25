# 1225b の候補：①1225a の写しへの差分 ②修正 8（いまの本番）への累積版と、戻す用 ③差分マニフェスト
import os,re,glob,zipfile,hashlib,json
A,B,F,N='/home/claude/out5/','/home/claude/out_b/','/home/claude/o5_bk/','/home/claude/out_n/';Z='/mnt/user-data/outputs/izu_1225b/';os.makedirs(Z,exist_ok=True);G='/mnt/user-data/outputs/';C={}
def h(f):
    if f not in C: C[f]=hashlib.sha256(open(f,'rb').read()).hexdigest()
    return C[f]
use=set()
for f in glob.glob(B+'data/tiles/*'):
    use.add(f[len(B):])
    if f.endswith('.xml'): use|={p for p in re.findall(r'file_name="(meshes/sw_[^"]+)"',open(f).read()) if os.path.exists(B+p)}
def mk(o,W,S,lv=6):
    z=zipfile.ZipFile(o,'w',zipfile.ZIP_DEFLATED,compresslevel=lv);[z.write(S+p,p) for p in W];z.close();assert zipfile.ZipFile(o).testzip() is None
dif=lambda X:sorted(p for p in use if not os.path.exists(X+p) or h(X+p)!=h(B+p))
wa,wf,wn=dif(A),dif(F),dif(N);fix=set()
for q in glob.glob(G+'izu_1224d_fix*/*.zip')+glob.glob(G+'izu_1224d_test1/*.zip'): fix|=set(zipfile.ZipFile(q).namelist())
full=sorted(set(wf)|set(wa)|(fix&use));mk(Z+'izu_1225b_candidate_over_1225a.zip',wa,B);mk(Z+'izu_1225b.zip',full,B);und=[p for p in full if os.path.exists(F+p) and h(F+p)!=h(B+p)];mk(Z+'izu_1225b_undo.zip',und,F)
def over(X,o):
    z=zipfile.ZipFile(o);nm=set(z.namelist());return all(hashlib.sha256(z.read(p)).hexdigest()==h(B+p) if p in nm else (os.path.exists(X+p) and h(X+p)==h(B+p)) for p in use)
D=json.load(open('/mnt/user-data/uploads/izu1225a_more_nodes_trial_5b88502c/SIX-VERIFIED-NODES.json'))['changes'];K=[]
for n in '91N 178N 208N 47N 296N 16N 118N 134N 206N 254N'.split():
    p=json.load(open(f'/home/claude/trk/swpatch/{n}.json'));i=next(iter(p['after']));t='data/tiles/'+p['tile'];K.append(dict(name=n,point=p['point'],node=i,before=p['before'][i]['pos'],after=p['after'][i]['pos'],links=p['after'][i]['links'],max_offset_from_old_line_m=p['max_offset_from_old_line_m'],evidence=p['source'],in_previous_candidate=n in('91N','178N','208N','47N'),tile_sha256_fix8=h(F+t),tile_sha256_fb83fae0=h(N+t),tile_sha256_candidate=h(B+t)))
ms=[p for p in use if p.startswith('meshes/')]
M=dict(name='izu 1225b 候補',status='本番には未適用。6タイルはDOTSの実走版5b88502cとバイト一致',dots_rail_hash='5b88502c0063abffd6b8acef979239a22035b10cac272a390f00c05c76c85a5d',six_tiles_identical_to_dots=all(d['newFileSha']==h(B+'data/tiles/'+d['movedNode'].split(':')[0]+'.xml') for d in D),changed_from_fb83fae0=wn,meshes_changed_from_fb83fae0=sum(p.startswith('meshes') for p in wn),node_patches=K,skipped_because_old_position_differs=[],
 zips={o:dict(files=len(w),sha256=h(Z+o)) for o,w in(('izu_1225b_candidate_over_1225a.zip',wa),('izu_1225b.zip',full),('izu_1225b_undo.zip',und))},check=dict(over_1225a_equals_candidate=over(A,Z+'izu_1225b_candidate_over_1225a.zip'),over_fix8_equals_candidate=over(F,Z+'izu_1225b.zip')),meshes_vs_fix8=dict(changed=sum(os.path.exists(F+p) and h(F+p)!=h(B+p) for p in ms),new=sum(not os.path.exists(F+p) for p in ms)),files_sha256={p:h(B+p) for p in full})
z=zipfile.ZipFile(Z+'izu_1225b_undo.zip');un=set(z.namelist());M['check']['undo_restores_fix8']=all(hashlib.sha256(z.read(p)).hexdigest()==h(F+p) for p in un) and not [p for p in full if os.path.exists(F+p) and h(F+p)!=h(B+p) and p not in un]
json.dump(M,open(Z+'DIFF-MANIFEST.json','w'),ensure_ascii=False,indent=1);print({k:v for k,v in M.items() if k not in('files_sha256','node_patches')})
b=open(G+'izu_1225a/apply_1225a.bat','rb').read();open(Z+'apply_1225b.bat','wb').write(b.replace(b'1225a',b'1225b'));open(Z+'undo_1225b.bat','wb').write(b.replace(b'1225a',b'1225b_undo'))
