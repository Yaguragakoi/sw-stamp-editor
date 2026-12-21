// 試験用の地形（1 タイル＝1000 m 四方、20 m 格子）と、線路・道路の引き方の組
import { PRESETS, DETAIL } from '../../src/road.js';
export function gridSoup(f, { cell = 20, half = 500 } = {}) {
  const n = Math.round(half * 2 / cell), pos = [], col = [], nor = [];
  const P = (i, j) => { const x = -half + i * cell, z = -half + j * cell; const y = f(x, z); return y === null ? null : [x, y, z]; };
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
    const a = P(i, j), b = P(i + 1, j), c = P(i + 1, j + 1), d = P(i, j + 1); if (!a || !b || !c || !d) continue;
    for (const t of [[a, b, c], [a, c, d]]) {
      let u = [0, 1, 2].map((k) => t[1][k] - t[0][k]), v = [0, 1, 2].map((k) => t[2][k] - t[0][k]);
      let m = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]; const L = Math.hypot(...m); m = m.map((x) => x / L); let tr = t; if (m[1] < 0) m = m.map((x) => -x); else tr = [t[0], t[2], t[1]]; // 時計回りが表
      const my = Math.min(...t.map((q) => q[1])), C = my < 0.5 ? [180, 164, 120] : m[1] < 0.75 ? [96, 90, 78] : [104, 134, 68];
      for (const q of tr) { pos.push(...q); col.push(...C); nor.push(...m); }
    }
  }
  return { pos: new Float32Array(pos), col: new Uint8Array(col), nor: new Float32Array(nor) };
}
const G = (x, s) => Math.exp(-x * x / (2 * s * s));
function noise(seed) { const h = (i, j) => { let n = Math.sin(i * 127.1 + j * 311.7 + seed * 74.7) * 43758.5453; return n - Math.floor(n); }; return (x, z) => { const i = Math.floor(x), j = Math.floor(z), u = x - i, v = z - j, s = (t) => t * t * (3 - 2 * t); const a = h(i, j) + (h(i + 1, j) - h(i, j)) * s(u), b = h(i, j + 1) + (h(i + 1, j + 1) - h(i, j + 1)) * s(u); return a + (b - a) * s(v) - .5; }; }
const n1 = noise(3), n2 = noise(8), n3 = noise(21); const fb = (n, x, z, s) => n(x / s, z / s) + .5 * n(x / s * 2.1, z / s * 2.1) + .25 * n(x / s * 4.3, z / s * 4.3);
const RAIL = { ...PRESETS.rail, name: undefined, step: 2, heightMode: 'smooth', minHeight: null, seaFloor: -10, detail: DETAIL.normal, tunnel: true, tunnelDepth: 8, railKeep: false, railWiden: 5 * 1.35, railBedHalf: 2.3, railTop: 0.5, railSegs: [], tunnelRecs: [], tunnelGap: 5 };
const ROAD = (k) => ({ ...PRESETS[k], name: undefined, step: 2, heightMode: 'smooth', minHeight: null, seaFloor: -10, detail: DETAIL.normal, tunnel: true, tunnelDepth: 8, railSegs: [], tunnelRecs: [] });
const line = (pts, type) => pts.map(([x, z, y, t]) => ({ x, z, y: y ?? null, type: t || type || 'ground' }));
export const CASES = {
  ridge: { t: '尾根を直角に抜ける', f: (x, z) => 6 + 60 * G(x, 90), prm: RAIL, pts: line([[-450, 0, 8], [450, 0, 8]]) },
  ridgeSkew: { t: '尾根を斜めに抜ける（45°の斜め坑口）', f: (x, z) => 6 + 60 * G((x + z) * .7071, 90), prm: RAIL, pts: line([[-450, 0, 8], [450, 0, 8]]) },
  sidehill: { t: '山腹に沿う（片側が崖）', f: (x, z) => 8 + 55 / (1 + Math.exp(-(z - 25 + 20 * Math.sin(x / 90)) / 28)), prm: RAIL, pts: line([[-450, 0, 16], [450, 0, 16]]) },
  thin: { t: '薄い土かぶり（9〜12 m）', f: (x, z) => 6 + 14 * G(x, 110) + 1.5 * fb(n1, x, z, 60), prm: RAIL, pts: line([[-450, 0, 7], [450, 0, 7]]) },
  twoRidges: { t: '近い 2 つの尾根', f: (x, z) => 6 + 45 * G(x + 110, 45) + 45 * G(x - 110, 45), prm: RAIL, pts: line([[-450, 0, 8], [450, 0, 8]]) },
  cliff: { t: '海ぎわの崖に突っこむ', f: (x, z) => x < -20 ? -3 : x < 20 ? 60 : 60 + 12 * fb(n1, x, z, 120), prm: RAIL, pts: line([[-450, 0, 12, 'elevated'], [-60, 0, 12, 'elevated'], [450, 0, 14]]) },
  bridgeTunnel: { t: '谷を橋で渡ってすぐトンネル', f: (x, z) => 60 - 58 * G(x, 70), prm: RAIL, pts: line([[-450, 0, 34], [-85, 0, 34, 'elevated'], [85, 0, 34, 'elevated'], [450, 0, 34]]) },
  curveTunnel: { t: 'カーブしたトンネル（R≈250）', f: (x, z) => 6 + 60 * G(x, 110), prm: RAIL, pts: line([[-420, -200, 8], [-200, -90, 8], [0, 0, 9], [200, -90, 9], [420, -200, 9]]) },
  sea: { t: '海を渡る（地面の点）', f: (x, z) => 5 - 20 * G(x, 90), prm: RAIL, pts: line([[-450, 0, 7], [-150, 0, 10, 'elevated'], [150, 0, 10, 'elevated'], [450, 0, 7]]) },
  hump: { t: '高架の途中で丘が床版を突き抜ける', f: (x, z) => 5 + 18 * G(x, 60) * G(z, 80), prm: RAIL, pts: line([[-450, 0, 7], [-300, 0, 14, 'elevated'], [300, 0, 14, 'elevated'], [450, 0, 7]]) },
  lowViaduct: { t: '地面すれすれの高架', f: (x, z) => 6 + 2.4 * fb(n2, x, z, 90), prm: RAIL, pts: line([[-450, 0, 8.4, 'elevated'], [450, 0, 8.4, 'elevated']]) },
  viaductSlope: { t: '横に傾いた斜面の上の高架', f: (x, z) => 20 + z * .35, prm: RAIL, pts: line([[-450, 0, 27, 'elevated'], [450, 0, 27, 'elevated']]) },
  mountain: { t: 'でこぼこの山地', f: (x, z) => Math.max(4, 40 + 75 * fb(n3, x, z, 230)), prm: RAIL, pts: line([[-450, -120, 45], [0, 40, 42], [450, 120, 45]]) },
  mountainElev: { t: 'でこぼこの山地を高架指定で', f: (x, z) => Math.max(4, 40 + 75 * fb(n3, x, z, 230)), prm: RAIL, pts: line([[-450, 120, 40], [-250, 60, 42, 'elevated'], [250, -60, 44, 'elevated'], [450, -120, 46]]) },
  roadMountain: { t: '山道（トンネルあり）', f: (x, z) => 6 + 70 * G(x, 70) + 6 * fb(n1, x, z, 80), prm: ROAD('mountain'), pts: line([[-450, -30, 8], [0, 0, 14], [450, 30, 8]]) },
  roadHighway: { t: '高速道路のトンネル（6 車線）', f: (x, z) => 6 + 70 * G(x, 90), prm: ROAD('highway'), pts: line([[-450, 0, 8], [450, 0, 8]]) },
  roadHighwayElev: { t: '高速道路の高架（起伏の上）', f: (x, z) => Math.max(-5, 10 + 26 * fb(n2, x, z, 200)), prm: ROAD('highway'), pts: line([[-450, 0, 14], [-300, 0, 22, 'elevated'], [300, 0, 22, 'elevated'], [450, 0, 14]]) },
  steep: { t: '急な下り坂のトンネル（道路 7%）', f: (x, z) => 30 + 55 * G(x, 100) - x * .06, prm: ROAD('local'), pts: line([[-450, 0, 58], [450, 0, 4]]) },
  double: { t: '複線：平行に 2 本目のトンネル（間隔 5 m）', f: (x, z) => 6 + 60 * G(x, 90), prm: RAIL, pts: line([[-450, 0, 8], [450, 0, 8]]), second: line([[-450, 5, 8], [450, 5, 8]]) },
  portalFlat: { t: '坑口の前が平地、裏が急斜面', f: (x, z) => 6 + 50 / (1 + Math.exp(-(120 - Math.abs(x)) / 7)), prm: RAIL, pts: line([[-450, 0, 7], [450, 0, 7]]) },
  mountainAuto: { t: 'でこぼこの山地（深い盛土を高架に）', f: (x, z) => Math.max(4, 40 + 75 * fb(n3, x, z, 230)), prm: { ...RAIL, autoBridge: 10 }, pts: line([[-450, -120, 45], [0, 40, 42], [450, 120, 45]]) },
  valleySide: { t: '坑口の横に谷がある', f: (x, z) => 6 + 60 * G(x, 90) - 26 * G(x + 150, 40) * G(z - 45, 28), prm: RAIL, pts: line([[-450, 0, 14], [450, 0, 14]]) },
};
