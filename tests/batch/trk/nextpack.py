import os,re,glob,zipfile,hashlib,json,csv,sys
sys.path[:0]=['/home/claude/trk','/tmp'];A,B,F='/home/claude/out5/','/home/claude/out_n/','/home/claude/o5_bk/';h=lambda f:hashlib.sha256(open(f,'rb').read()).hexdigest();use=set()
for f in glob.glob(B+'data/tiles/*'):
    use.add(f[len(B):])
    if f.endswith('.xml'): use|={p for p in re.findall(r'file_name="(meshes/sw_[^"]+)"',open(f).read()) if os.path.exists(B+p)}
W=[p for p in sorted(use) if not os.path.exists(A+p) or h(A+p)!=h(B+p)];o='/mnt/user-data/outputs/switch_patch/izu_next_candidate_over_1225a.zip'
z=zipfile.ZipFile(o,'w',zipfile.ZIP_DEFLATED);[z.write(B+p,p) for p in W];z.close();assert zipfile.ZipFile(o).testzip() is None
# 重ねて確かめる：1225a ＋ 差分 ＝ 候補版
zz=zipfile.ZipFile(o);nm=set(zz.namelist());bad=[p for p in use if hashlib.sha256(zz.read(p) if p in nm else open(A+p,'rb').read()).hexdigest()!=h(B+p)]
m=[p for p in use if p.startswith('meshes/')];old=[p for p in m if os.path.exists(F+p)];ch=[p for p in old if h(F+p)!=h(B+p)]
P=[json.load(open(f'/home/claude/trk/swpatch/{n}.json')) for n in('91N','178N','208N','47N')]
M=dict(base='1225a（写し）に上書き',candidate_zip_sha256=h(o),files={p:h(B+p) for p in W},files_in_zip=len(W),overlay_matches_candidate=not bad,
 node_patches=[dict(name=p['name'],point=p['point'],node=next(iter(p['after'])),before=next(iter(p['before'].values()))['pos'],after=next(iter(p['after'].values()))['pos'],max_offset_from_old_line_m=p['max_offset_from_old_line_m'],evidence=p['source'],tile=p['tile'],tile_sha256_fix8=h(F+'data/tiles/'+p['tile']),tile_sha256_1225a=h(A+'data/tiles/'+p['tile']),tile_sha256_candidate=h(B+'data/tiles/'+p['tile'])) for p in P],
 meshes=dict(used_in_candidate=len(m),existing_in_fix8=len(old),changed_from_fix8=len(ch),new_since_fix8=len(m)-len(old),changed_by_folder={d:sum(p.split('/')[1]==d for p in ch) for d in sorted({p.split('/')[1] for p in ch})}))
json.dump(M,open('/home/claude/trk/swpatch/CANDIDATE-MANIFEST.json','w'),ensure_ascii=False,indent=1);print({k:v for k,v in M.items() if k!='files'});print('タイルと網',sum('tiles' in p for p in W),[p for p in W if 'meshes' in p])
# 優先順位
R=list(csv.DictReader(open('/home/claude/trk/swpatch/h2_candidates_next.csv',encoding='utf-8-sig')));S={'12_9:202':(0,'ユーザーが実際に困っている（左）。境目'),'6_9:290':(0,'ユーザーが実際に困っている。予想は右、報告は左'),'25_8:195':(1,'右の失敗を確かめる'),'25_8:225':(1,'右の失敗を確かめる')}
assert not {r['point'] for r in R}&{'20_3:5','25_7:2','25_8:387','15_5:74','22_13:39','14_5:5'}
for r in R: g=float(r['level_gap_m']);r['priority'],r['reason']=S.get(r['point'],(2,'失敗した点と同じ並び（差 0.1 m 以内）') if g<=.1 else (3,'差 0.1〜0.35 m') if g<=.35 else (4,'境目'))
R.sort(key=lambda r:(r['priority'],float(r['level_gap_m'])));w=csv.DictWriter(open('/home/claude/trk/swpatch/h2_candidates_next.csv','w',newline='',encoding='utf-8-sig'),['priority','reason']+[k for k in R[0] if k not in('priority','reason')]);w.writeheader();w.writerows(R);import collections;print(len(R),collections.Counter(r['priority'] for r in R),collections.Counter(r['fails_dir_predicted'] for r in R),'差.35以内',sum(float(r['level_gap_m'])<.35 and float(r['opposite_node_to_own_line_m'])<1 for r in R))
