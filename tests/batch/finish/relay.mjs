// 点の列（タイルごと）→ 線路のメッシュ。エディタと同じ newTrackMesh を使う
import fs from 'fs';import {newTrackMesh} from '/home/claude/work/src/rail.js';
const J=JSON.parse(fs.readFileSync(process.argv[2]));const out={};
for(const [t,L] of Object.entries(J)){const V=[],C=[],P=[];for(const l of L){const r=newTrackMesh(l,{});for(const [k,D,E] of [['soup',V,C],['phys',P,null]]){const s=r[k];for(let i=0;i<s.pos.length;i++)D.push(s.pos[i]);if(E)for(let i=0;i<s.col.length;i++)E.push(s.col[i])}}
 fs.writeFileSync(process.argv[3]+'/'+t+'.v',Buffer.from(new Float32Array(V).buffer));fs.writeFileSync(process.argv[3]+'/'+t+'.c',Buffer.from(new Float32Array(C).buffer));fs.writeFileSync(process.argv[3]+'/'+t+'.p',Buffer.from(new Float32Array(P).buffer));out[t]=[V.length/9,P.length/9]}
console.log(JSON.stringify(out).slice(0,300));
