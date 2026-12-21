// できた地形・構造物の欠陥を数える
import { analyzeTerrain, surfaceCols } from '../../src/road.js';
const STR = new Set(); // 構造物の色
for (const c of [[152, 150, 142], [118, 116, 110], [212, 209, 200], [140, 138, 132], [120, 118, 112], [255, 238, 190], [160, 158, 150], [168, 165, 156], [104, 102, 98], [45, 41, 45], [96, 90, 84], [240, 240, 240], [214, 136, 0], [122, 108, 88], [138, 124, 104], [168, 168, 162], [142, 142, 136], [210, 210, 205], [150, 150, 150], [255, 0, 255], [255, 0, 254]]) STR.add(c.join());
for (const surface of ['asphalt', 'gravel', 'ballast']) for (const c of surfaceCols({ surface }, true)) STR.add(Array.from(c).join()); // 高架の路面
export const isStr = (s, t) => STR.has(`${s.col[t * 9]},${s.col[t * 9 + 1]},${s.col[t * 9 + 2]}`);
class Grid { constructor(s, C = 8, f = () => true) { this.s = s; this.C = C; this.m = new Map(); const p = s.pos; for (let t = 0; t < p.length / 9; t++) { if (!f(t)) continue; const o = t * 9; const x0 = Math.min(p[o], p[o + 3], p[o + 6]), x1 = Math.max(p[o], p[o + 3], p[o + 6]), z0 = Math.min(p[o + 2], p[o + 5], p[o + 8]), z1 = Math.max(p[o + 2], p[o + 5], p[o + 8]); for (let i = Math.floor(x0 / C); i <= Math.floor(x1 / C); i++) for (let j = Math.floor(z0 / C); j <= Math.floor(z1 / C); j++) { const k = i * 100003 + j; let a = this.m.get(k); if (!a) this.m.set(k, a = []); a.push(t); } } }
  // 縦の線が当たる高さを全部
  hits(x, z) { const out = [], p = this.s.pos; for (const t of this.m.get(Math.floor(x / this.C) * 100003 + Math.floor(z / this.C)) || []) { const o = t * 9, ax = p[o], az = p[o + 2], bx = p[o + 3], bz = p[o + 5], cx = p[o + 6], cz = p[o + 8], d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz); if (Math.abs(d) < 1e-7) continue; const a = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / d, b = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / d, c = 1 - a - b; if (a >= -1e-6 && b >= -1e-6 && c >= -1e-6) out.push([a * p[o + 1] + b * p[o + 4] + c * p[o + 7], t]); } return out.sort((a, b) => b[0] - a[0]); } }
export function check(before, res, prm) {
  const s = res.soup, R = {}, pr = res.profile, n = pr.samples.length;
  let nan = 0; for (const v of s.pos) if (!Number.isFinite(v)) nan++; R.nan = nan;
  const G0 = new Grid(before), GT = new Grid(s, 8, (t) => !isStr(s, t)), GA = new Grid(s);
  const half = prm.lane / 2 + prm.shoulder, H = prm.surface === 'ballast' ? 5.2 : 5;
  // 1) 通り道に土：トンネル・切り通し・高架で、路面の上 0.35〜H m に地形の面がある断面の数
  let bore = 0, open = 0, deck = 0; const wBad = [];
  const spec = res.stats.tunnelSpecs || [], hw = half - 0.25;
  for (let i = 1; i < n - 1; i++) { const q = pr.samples[i], h = pr.h[i]; let bad = false; for (let d = -hw; d <= hw + 1e-6; d += hw / 3) { const x = q.x - q.tz * d, z = q.z + q.tx * d; if (GT.hits(x, z).some(([y]) => y > h + 0.35 && y < h + H)) bad = true; } if (bad) { if (pr.tunnel[i]) bore++; else if (pr.bridge[i]) deck++; else open++; wBad.push([+q.x.toFixed(0), +q.z.toFixed(0)]); } }
  R.bore = bore; R.open = open; R.deck = deck; R.where = wBad.slice(0, 4);
  // 2) 穴：もとは地面があったのに、真上から見て地形も構造物もない所（1 m 格子、線路から 90 m 以内）
  let hole = 0; const hp = []; const near = new Set(); for (const q of pr.samples) for (let a = -4; a <= 4; a++) for (let b = -4; b <= 4; b++) near.add((Math.floor(q.x / 20) + a) + ',' + (Math.floor(q.z / 20) + b));
  // 3) 段差：となり合う点の地面の高さが、もとより大きく飛ぶ所（構造物のない所だけ）
  let jump = 0; const jp = [];
  for (const c of near) { const [a, b] = c.split(',').map(Number); for (let i = 0; i < 20; i++) for (let j = 0; j < 20; j++) { const x = a * 20 + i + .37, z = b * 20 + j + .41; if (Math.abs(x) > 497 || Math.abs(z) > 497) continue; const g0 = G0.hits(x, z); if (!g0.length) continue; const all = GA.hits(x, z); if (!all.length) { hole++; if (hp.length < 4) hp.push([+x.toFixed(0), +z.toFixed(0)]); continue; }
    const g = GT.hits(x, z); if (g.length && !isStr(s, all[0][1])) for (const [dx, dz] of [[.5, 0], [0, .5]]) { const g2 = GT.hits(x + dx, z + dz), a2 = GA.hits(x + dx, z + dz); if (!g2.length || !a2.length || isStr(s, a2[0][1])) continue; const o1 = G0.hits(x, z), o2 = G0.hits(x + dx, z + dz); const d1 = Math.abs(g2[0][0] - g[0][0]), d0 = o1.length && o2.length ? Math.abs(o2[0][0] - o1[0][0]) : 0; if (d1 > 1.5 && d1 > d0 * 1.5 + 1) { jump++; if (jp.length < 4) jp.push([+x.toFixed(0), +z.toFixed(0), +d1.toFixed(1)]); } } } }
  R.hole = hole; R.jump = jump; R.holeAt = hp; R.jumpAt = jp;
  // 4) トンネルの殻が地面の上に出ている（土かぶりなし）：覆いの頂より地面が低いサンプル
  let bare = 0; for (let i = 0; i < n; i++) if (pr.tunnel[i]) { const q = pr.samples[i], g = GT.hits(q.x, q.z).filter(([y]) => y > pr.h[i] + 3); if (!g.length) bare++; } R.bare = bare;
  // 5) 宙に浮いた路面：地上区間なのに路面の下に地形も路面もなく 1 m 以上あいている／高い盛土
  let fillH = 0, cutH = 0; for (let i = 0; i < n; i++) if (!pr.tunnel[i] && !pr.bridge[i] && pr.ground[i] !== null) { fillH = Math.max(fillH, pr.h[i] - pr.ground[i]); cutH = Math.max(cutH, pr.ground[i] - pr.h[i]); } R.fill = +fillH.toFixed(1); R.cut = +cutH.toFixed(1);
  R.tun = spec.length; R.tunLen = Math.round(res.stats.tunnelLen || 0); R.br = Math.round(res.stats.bridgeLen || 0); R.piers = res.stats.piers; R.tris = s.pos.length / 9;
  const an = analyzeTerrain(s); let comps = new Set(); for (let t = 0; t < R.tris; t++) if (!isStr(s, t) && an.comp[t] !== an.ground) comps.add(an.comp[t]); R.isles = comps.size;
  return R;
}
