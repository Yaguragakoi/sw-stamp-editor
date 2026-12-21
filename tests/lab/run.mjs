// 使い方：node tests/lab/run.mjs [road.js の場所] [出力の場所] [ケース名…]
import fs from 'fs'; import path from 'path'; import { pathToFileURL } from 'url';
import { CASES, gridSoup } from './terrain.mjs'; import { check } from './check.mjs';
const mod = process.argv[2] || 'src/road.js', outDir = process.argv[3] || 'tests/lab/out', only = process.argv.slice(4);
const Road = await import(pathToFileURL(path.resolve(mod))); fs.mkdirSync(outDir, { recursive: true });
const sum = {};
for (const [k, c] of Object.entries(CASES)) { if (only.length && !only.includes(k)) continue;
  const s0 = gridSoup(c.f), t0 = performance.now(); let res, R;
  try { res = Road.buildRoad(s0, c.pts, c.prm); if (c.second) { const recs = (res.stats.tunnelSpecs || []).map((q, i) => ({ id: 't' + i, rail: true, ...q })); const L = res.profile, segs = []; for (let i = 0; i + 1 < L.samples.length; i++) segs.push([L.samples[i].x, L.h[i] + .5, L.samples[i].z, L.samples[i + 1].x, L.h[i + 1] + .5, L.samples[i + 1].z]); const r2 = Road.buildRoad(res.soup, c.second, { ...c.prm, railSegs: segs, tunnelRecs: recs }); res = r2; }
    R = check(s0, res, c.prm);
    const b = Buffer.alloc(8 + res.soup.pos.length * 4 + res.soup.col.length); b.writeUInt32LE(res.soup.pos.length / 9, 0); Buffer.from(res.soup.pos.buffer, res.soup.pos.byteOffset, res.soup.pos.byteLength).copy(b, 8); Buffer.from(res.soup.col).copy(b, 8 + res.soup.pos.length * 4); fs.writeFileSync(`${outDir}/${k}.bin`, b);
    const pr = res.profile; fs.writeFileSync(`${outDir}/${k}.json`, JSON.stringify({ t: c.t, runs: pr.samples.map((q, i) => [q.x, pr.h[i], q.z, pr.tunnel[i] ? 2 : pr.bridge[i] ? 1 : 0]) }));
  } catch (e) { R = { error: e.message }; if (process.env.V) console.log(e.stack); }
  R.ms = Math.round(performance.now() - t0); sum[k] = R;
  const { where, holeAt, jumpAt, ...q } = R; console.log(k.padEnd(16), q.error || Object.entries(q).filter(([a]) => !['nan'].includes(a) || q[a]).map(([a, b]) => a + ':' + b).join(' '), JSON.stringify({ where, holeAt, jumpAt }));
}
fs.writeFileSync(`${outDir}/summary.json`, JSON.stringify(sum, null, 1));
