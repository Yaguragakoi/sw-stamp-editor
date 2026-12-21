// 実際の地形（.mesh）に、線路・道路を乱数で引いて欠陥を数える
// 使い方：node tests/lab/real.mjs <road.js> <出力> <1 枚あたりの本数> <mesh…>
import fs from 'fs'; import path from 'path'; import { pathToFileURL } from 'url';
import { CASES } from './terrain.mjs'; import { check } from './check.mjs'; import { TerrainIndex } from '../../src/road.js';
export function meshSoup(f) { const b = fs.readFileSync(f), nv = b.readUInt16LE(8); let o = 14; const V = [], C = [], N = []; for (let i = 0; i < nv; i++, o += 28) { for (let k = 0; k < 3; k++) { V.push(b.readFloatLE(o + k * 4)); N.push(b.readFloatLE(o + 16 + k * 4)); C.push(b[o + 12 + k]); } } const ni = b.readUInt32LE(o); o += 4; const pos = new Float32Array(ni * 3), col = new Uint8Array(ni * 3), nor = new Float32Array(ni * 3); for (let i = 0; i < ni; i++) { const j = b.readUInt16LE(o + i * 2) * 3; for (let k = 0; k < 3; k++) { pos[i * 3 + k] = V[j + k]; col[i * 3 + k] = C[j + k]; nor[i * 3 + k] = N[j + k]; } } return { pos, col, nor }; }
const [mod, outDir, per, ...files] = process.argv.slice(2); const Road = await import(pathToFileURL(path.resolve(mod))); fs.mkdirSync(outDir, { recursive: true });
let seed = +process.env.SEED || 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647; const S = {}; let nErr = 0, nRun = 0;
const rail = CASES.ridge.prm, road = CASES.steep.prm, hw = CASES.roadHighway.prm;
for (const f of files) { const s0 = meshSoup(f), idx = TerrainIndex.ground(s0); const H = (x, z) => Math.max(1.5, idx.height(x, z, 0) ?? 0);
  for (let k = 0; k < +per; k++) {
    const a = rnd() * 6.28, d = (rnd() - .5) * 400, c = Math.cos(a), s = Math.sin(a); const pt = (u, w) => [Math.max(-470, Math.min(470, u * c - (d + w) * s)), Math.max(-470, Math.min(470, u * s + (d + w) * c))];
    const P = [pt(-440, 0), pt(-150, (rnd() - .5) * 90), pt(150, (rnd() - .5) * 90), pt(440, 0)]; const prm = [rail, rail, road, hw][k % 4], mode = k % 3; // 0 地上 1 途中を高架 2 高架＋自動
    const g = P.map(([x, z]) => H(x, z)), m = prm.maxGrade / 100 * .8; let y = [g[0]]; for (let i = 1; i < 4; i++) { const L = Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]); y.push(Math.max(1.5, Math.max(y[i - 1] - L * m, Math.min(y[i - 1] + L * m, g[i] + 1)))); }
    const pts = P.map(([x, z], i) => ({ x, z, y: y[i], type: mode === 1 && (i === 1 || i === 2) ? 'elevated' : 'ground' }));
    const id = path.basename(f, '.mesh').replace('arid_island_', '') + '-' + k; nRun++; let R;
    try { const res = Road.buildRoad(s0, pts, { ...prm, heightMode: 'points', autoBridge: mode === 2 ? 10 : 0 }); R = check(s0, res, prm); const b = Buffer.alloc(8 + res.soup.pos.length * 4 + res.soup.col.length); b.writeUInt32LE(res.soup.pos.length / 9, 0); Buffer.from(res.soup.pos.buffer, res.soup.pos.byteOffset, res.soup.pos.byteLength).copy(b, 8); Buffer.from(res.soup.col).copy(b, 8 + res.soup.pos.length * 4); fs.writeFileSync(`${outDir}/${id}.bin`, b); fs.writeFileSync(`${outDir}/${id}.json`, JSON.stringify(res.profile.samples.map((q, i) => [q.x, res.profile.h[i], q.z, res.profile.tunnel[i] ? 2 : res.profile.bridge[i] ? 1 : 0]))); } catch (e) { nErr++; console.log(id, 'ERR', e.message.slice(0, 80)); continue; }
    for (const q of ['nan', 'bore', 'open', 'deck', 'hole', 'jump']) { S[q] = S[q] || [0, 0]; S[q][0] += R[q] > 0; S[q][1] += R[q]; }
    if (R.nan + R.bore + R.open + R.deck + R.hole + (R.jump > 30)) console.log(id, 'mode' + mode, prm.surface, Object.entries(R).filter(([q]) => ['bore', 'open', 'deck', 'hole', 'jump', 'tun', 'br', 'fill'].includes(q)).map((q) => q.join(':')).join(' '), JSON.stringify([R.where, R.holeAt, R.jumpAt]));
  } }
console.log('runs', nRun, 'errors', nErr, JSON.stringify(S));
