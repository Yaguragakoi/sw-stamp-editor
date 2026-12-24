# 川・新幹線のあとの仕上げ：out4 → out5
cd /home/claude/coast2; B=/home/claude/out4
sed -i "s#/home/claude/out2/#$B/#g" front.py dress.py; sed -i "s#^OUT='/home/claude/out[0-9]/'#OUT='$B/'#" ../yk/shore.py
(cd ../yk && python3 shore.py | head -1)
rm -rf ../out_front ../out_town ../out_play ../out_coast ../out_holes ../out_forest front_pts.npy front_pts2.npy ../out5
[ -z "$SKIPF" ] && python3 front.py /home/claude/out_front | grep -v arid | tr '\n' '|'; echo
python3 ../town/town.py /home/claude/out_town | tail -60 | cut -c1-200
python3 ../town/play.py /home/claude/out_play | tail -12
python3 dress.py /home/claude/out_coast | tail -2 | cut -c1-160
python3 ../yk/sleeve.py $B /home/claude/out_slv
python3 holes.py /home/claude/out_holes $B | cut -c1-250
python3 yard.py; python3 forest.py /home/claude/out_forest $B
cp -r $B ../out5
python3 - <<'P'
import re,json,os
s=open('/home/claude/out_dep/data/tiles/arid_island_26_8.xml').read();I=dict(meshes=[],physics_meshes=[])
for m in re.finditer(r'[\t ]*<(mesh|physics_mesh) id="sp_dep2[^"]*"[\s\S]*?</\1>',s): I['meshes' if m[1]=='mesh' else 'physics_meshes'].append(m[0])
print({k:len(v) for k,v in I.items()});os.makedirs('/home/claude/dep_ins',exist_ok=True);os.system('rm -rf /home/claude/dep_ins/*; cp -r /home/claude/out_dep/meshes /home/claude/dep_ins/');json.dump({'arid_island_26_8':I},open('/home/claude/dep_ins/insert_dep.json','w'))
P
for x in "dep_ins sp_dep2 insert_dep" "out_suwa swz insert_suwa" "out_brg swb insert_brg" "out_lake swl insert_lake" "out_stn sws insert_stn" "out_stnT sws insert_stn" "out_stnN sws insert_stn" "out_slv swv insert_slv" "out_riv swg insert_riv" "out_riv2 swu insert_riv" "out_road swk insert_road" "out_front swf insert_front" "out_town swx insert_town" "out_play swy insert_play" "out_coast swq insert_coast" "out_holes swh insert_holes" "out_forest sww insert_forest" "out_yard sxy insert_yard"; do set -- $x; [ -f ../$1/$3.json ] && python3 apply.py ../$1 ../out5 $2 $3.json; done
python3 fix26.py; python3 ../fix/rmold.py /home/claude/out5
python3 ../town/pave.py /home/claude/out5
python3 ../town/caps.py /home/claude/out5 && python3 apply.py ../out_caps ../out5 sxc insert_caps.json
python3 ../fix/curtain.py /home/claude/out5 && python3 apply.py ../out_curt ../out5 sxk insert_curt.json
python3 ../fix/ramp.py /home/claude/out5 && python3 apply.py ../out_ramp ../out5 sxr insert_ramp.json
cd ../port; python3 clean.py /home/claude/out5; python3 isl.py | tail -1 | cut -c1-90; python3 ship2.py | tail -1 | cut -c1-90; python3 ship2.py --cut /home/claude/out5 | tail -1; python3 pt.py /home/claude/out5 2>&1 | tail -6 | cut -c1-160; python3 ../land2/lm.py | tail -2 | cut -c1-90; python3 ../land2/by.py | tail -1; python3 ../land2/aq.py | tail -1; python3 ../land2/fp.py | tail -1; python3 ../land2/fr.py | tail -2 | cut -c1-200; python3 ../land2/port.py | tail -1 | cut -c1-90; cd ../coast2
for x in "out_air sxa insert_air" "out_ship sxh insert_ship" "out_pt sxp insert_pt" "out_lm sxl insert_lm" "out_gyo sxg insert_gyo" "out_fr sxf insert_fr" "out_by sxb insert_by" "out_aq sxo insert_aq" "out_fp sxi insert_fp"; do set -- $x; python3 apply.py ../$1 ../out5 $2 $3.json; done
python3 unpole.py /home/claude/out5
python3 light.py /home/claude/out5
HO=/home/claude/fix/H2.npy python3 ../fix/grid.py /home/claude/out4_r1 | tail -1; python3 ../fix/recol.py /home/claude/out5; python3 ../fix/cross.py /home/claude/out5
python3 ../fix/dredge.py /home/claude/out5
python3 ../port/fringe.py /home/claude/out5; python3 ../fix/clr.py /home/claude/out5; mkdir -p /tmp/insp_o5b; ln -sfn out5 ../o5b; python3 ../fix/beach.py /home/claude/out5 /home/claude/o5b
