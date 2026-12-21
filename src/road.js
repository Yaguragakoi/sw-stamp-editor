import * as THREE from 'three';
import cdt2d from 'cdt2d';

// ---------------------------------------------------------------------------
// 地形スープ: { pos: Float32Array(9T), col: Uint8Array(9T), nor: Float32Array(9T) }
// ---------------------------------------------------------------------------
function soupCount(s) {
  return s.pos.length / 9;
}

// 地形の解析：同じ座標の頂点をまとめ、つながっている塊（地面・岩など）に分ける
// 高さ・色を引くための格子索引
function analyzeTerrain(soup) {
  let p = soup.pos;
  let T = p.length / 9;
  let key = o => `${Math.round(p[o] * 1000)},${Math.round(p[o + 1] * 1000)},${Math.round(p[o + 2] * 1000)}`;
  let vmap = new Map();
  let vid = new Int32Array(T * 3);
  for (let v = 0; v < T * 3; v++) {
    let k = key(v * 3);
    let id = vmap.get(k);
    if (id === undefined) {
      id = vmap.size;
      vmap.set(k, id);
    }
    vid[v] = id;
  }
  let parent = new Int32Array(vmap.size).map((_, i) => i);
  let find = a => {
    while (parent[a] !== a) {
      parent[a] = parent[parent[a]];
      a = parent[a];
    }
    return a;
  };
  for (let t = 0; t < T; t++) {
    let a = find(vid[t * 3]);
    let b = find(vid[t * 3 + 1]);
    let c = find(vid[t * 3 + 2]);
    parent[b] = a;
    parent[find(c)] = a;
  }
  let comp = new Int32Array(T);
  let area = new Map();
  let ny = new Float32Array(T);
  for (let t = 0; t < T; t++) {
    let o = t * 9;
    let ux = p[o + 3] - p[o];
    let uy = p[o + 4] - p[o + 1];
    let uz = p[o + 5] - p[o + 2];
    let wx = p[o + 6] - p[o];
    let wy = p[o + 7] - p[o + 1];
    let wz = p[o + 8] - p[o + 2];
    let cx = uy * wz - uz * wy;
    let cy = uz * wx - ux * wz;
    let cz = ux * wy - uy * wx;
    let L = Math.hypot(cx, cy, cz) || 1;
    // 時計回りが表なので外積の逆が面の向き
    ny[t] = -cy / L;
    comp[t] = find(vid[t * 3]);
    area.set(comp[t], (area.get(comp[t]) || 0) + Math.hypot(cx, cz) / 2);
  }
  let ground = -1;
  let best = -1;
  for (let [c, a] of area) {
    if (a > best) {
      best = a;
      ground = c;
    }
  }
  return {
    vid,
    comp,
    ny,
    ground
  };
}

// 地面だけ（いちばん大きい塊の上向きの面）の索引
// 最も高い面の高さと、その三角形
const TerrainIndex = class TerrainIndex {
  constructor(soup, cell = 16, filter = null) {
    this.s = soup;
    this.cell = cell;
    this.map = new Map();
    let p = soup.pos;
    let T = p.length / 9;
    for (let t = 0; t < T; t++) {
      if (filter && !filter(t)) {
        continue;
      }
      let o = t * 9;
      let x0 = Math.min(p[o], p[o + 3], p[o + 6]);
      let x1 = Math.max(p[o], p[o + 3], p[o + 6]);
      let z0 = Math.min(p[o + 2], p[o + 5], p[o + 8]);
      let z1 = Math.max(p[o + 2], p[o + 5], p[o + 8]);
      for (let i = Math.floor(x0 / cell); i <= Math.floor(x1 / cell); i++) {
        for (let j = Math.floor(z0 / cell); j <= Math.floor(z1 / cell); j++) {
          let k = i * 100003 + j;
          let a = this.map.get(k);
          if (!a) {
            this.map.set(k, a = []);
          }
          a.push(t);
        }
      }
    }
  }
  cellTris(x, z) {
    return this.map.get(Math.floor(x / this.cell) * 100003 + Math.floor(z / this.cell)) || [];
  }
  hit(x, z) {
    let p = this.s.pos;
    let best = null;
    let bt = -1;
    for (let t of this.cellTris(x, z)) {
      let o = t * 9;
      let ax = p[o];
      let az = p[o + 2];
      let bx = p[o + 3];
      let bz = p[o + 5];
      let cx = p[o + 6];
      let cz = p[o + 8];
      let d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz);
      if (Math.abs(d) < 1e-12) {
        continue;
      }
      let l1 = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / d;
      let l2 = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / d;
      let l3 = 1 - l1 - l2;
      if (l1 < -0.000001 || l2 < -0.000001 || l3 < -0.000001) {
        continue;
      }
      let y = l1 * p[o + 1] + l2 * p[o + 4] + l3 * p[o + 7];
      if (best === null || y > best) {
        best = y;
        bt = t;
      }
    }
    if (best === null) {
      return null;
    } else {
      return {
        y: best,
        t: bt
      };
    }
  }
  height(x, z, fallback = null) {
    let h = this.hit(x, z);
    if (h) {
      return h.y;
    } else {
      return fallback;
    }
  }
  static ground(soup) {
    let an = analyzeTerrain(soup);
    let idx = new TerrainIndex(soup, 16, t => an.comp[t] === an.ground && an.ny[t] > 0.05);
    idx.an = an;
    return idx;
  }
  color(x, z) {
    let h = this.hit(x, z);
    if (!h) {
      return [90, 110, 60];
    }
    let c = this.s.col;
    let o = h.t * 9;
    return [c[o], c[o + 1], c[o + 2]];
  }
};
// ---------------------------------------------------------------------------
// 2D 幾何
// ---------------------------------------------------------------------------
function pointInPoly(x, z, poly) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    let [xi, zi] = poly[i];
    let [xj, zj] = poly[j];
    if (zi > z != zj > z && x < (xj - xi) * (z - zi) / (zj - zi) + xi) {
      inside = !inside;
    }
  }
  return inside;
}

function segX(a, b, c, d) {
  let o = (p, q, r) => (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]);
  let d1 = o(c, d, a);
  let d2 = o(c, d, b);
  let d3 = o(a, b, c);
  let d4 = o(a, b, d);
  return (d1 > 0 && d2 < 0 || d1 < 0 && d2 > 0) && (d3 > 0 && d4 < 0 || d3 < 0 && d4 > 0);
}

function polySelfIntersects(poly) {
  let n = poly.length;
  for (let i = 0; i < n; i++) {
    let a = poly[i];
    let b = poly[(i + 1) % n];
    for (let j = i + 2; j < n; j++) {
      if ((i !== 0 || j !== n - 1) && segX(a, b, poly[j], poly[(j + 1) % n])) {
        polySelfIntersects.last = [i, j, n];
        return true;
      }
    }
  }
  return false;
}

function triIntersectsPoly(t, poly, bb) {
  let tx0 = Math.min(t[0][0], t[1][0], t[2][0]);
  let tx1 = Math.max(t[0][0], t[1][0], t[2][0]);
  let tz0 = Math.min(t[0][1], t[1][1], t[2][1]);
  let tz1 = Math.max(t[0][1], t[1][1], t[2][1]);
  if (tx1 < bb[0] || tx0 > bb[2] || tz1 < bb[1] || tz0 > bb[3]) {
    return false;
  }
  for (let v of t) {
    if (pointInPoly(v[0], v[1], poly)) {
      return true;
    }
  }
  let inTri = p => {
    let [a, b, c] = t;
    let s1 = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]);
    let s2 = (c[0] - b[0]) * (p[1] - b[1]) - (c[1] - b[1]) * (p[0] - b[0]);
    let s3 = (a[0] - c[0]) * (p[1] - c[1]) - (a[1] - c[1]) * (p[0] - c[0]);
    return s1 >= 0 && s2 >= 0 && s3 >= 0 || s1 <= 0 && s2 <= 0 && s3 <= 0;
  };
  for (let i = 0; i < poly.length; i++) {
    let a = poly[i];
    let b = poly[(i + 1) % poly.length];
    if (!(Math.max(a[0], b[0]) < tx0) && !(Math.min(a[0], b[0]) > tx1) && !(Math.max(a[1], b[1]) < tz0) && !(Math.min(a[1], b[1]) > tz1)) {
      if (inTri(a)) {
        return true;
      }
      for (let k = 0; k < 3; k++) {
        if (segX(a, b, t[k], t[(k + 1) % 3])) {
          return true;
        }
      }
    }
  }
  return false;
}

// ---------------------------------------------------------------------------
// 道路の中心線（点列 → 等間隔サンプル）と高さプロファイル
// ---------------------------------------------------------------------------
function sampleCenterline(points, step) {
  let v = points.map(p => new THREE.Vector3(p.x, 0, p.z));
  // 分岐点（向きの候補が複数）は、隣の点の方向にいちばん近い向きを選ぶ
  // つなぎ目で向きがそろうようにする
  // 既存の道路の端につなぐ点（dir = 既存の道路から外へ向かう向き）は、既存の道路側に見えない制御点を足して
  let dirOf = (p, q) => {
    if (!p.dirs || p.dirs.length < 2) {
      return p.dir;
    }
    let vx = q.x - p.x;
    let vz = q.z - p.z;
    let best = p.dirs[0];
    let bd = -Infinity;
    for (let d of p.dirs) {
      let dd = d[0] * vx + d[1] * vz;
      if (dd > bd) {
        bd = dd;
        best = d;
      }
    }
    return best;
  };
  points = points.map((p, i) => p.dir && (i === 0 || i === points.length - 1) && points.length >= 2 ? {
    ...p,
    dir: dirOf(p, points[i === 0 ? 1 : i - 1])
  } : p);
  let ph = (p, q) => {
    let G = Math.min(30, Math.max(10, Math.hypot(p.x - q.x, p.z - q.z)));
    return new THREE.Vector3(p.x - p.dir[0] * G, 0, p.z - p.dir[1] * G);
  };
  let n0 = points.length;
  let first = points[0];
  let last = points[n0 - 1];
  let pre = first.dir && n0 >= 2 ? ph(first, points[1]) : null;
  let post = last.dir && n0 >= 2 ? ph(last, points[n0 - 2]) : null;
  if (!pre && !post) {
    let curve = v.length === 2 ? new THREE.LineCurve3(v[0], v[1]) : new THREE.CatmullRomCurve3(v, false, "centripetal");
    let len = curve.getLength();
    let n = Math.max(2, Math.ceil(len / step));
    let out = [];
    for (let i = 0; i <= n; i++) {
      let u = i / n;
      let p = curve.getPointAt(u);
      let t = curve.getTangentAt(u);
      out.push({
        x: p.x,
        z: p.z,
        tx: t.x,
        tz: t.z
      });
    }
    return {
      samples: out,
      length: len
    };
  }
  // つなぐ点では向きを厳密に合わせたいので、3次ベジェをつないだ曲線にする（各点の向き＝前後の点を結ぶ向き）
  let n1 = v.length;
  let T = [];
  let nrm = (x, z) => {
    let l = Math.hypot(x, z) || 1;
    return [x / l, z / l];
  };
  for (let i = 0; i < n1; i++) {
    if (i === 0 && pre) {
      T.push([first.dir[0], first.dir[1]]);
    } else if (i === n1 - 1 && post) {
      T.push([-last.dir[0], -last.dir[1]]);
    } else if (i > 0 && i < n1 - 1) {
      // 前後の区間の向きを長さで重み付け（centripetal に近い）
      let a1 = nrm(v[i].x - v[i - 1].x, v[i].z - v[i - 1].z);
      let a2 = nrm(v[i + 1].x - v[i].x, v[i + 1].z - v[i].z);
      T.push(nrm(a1[0] + a2[0], a1[1] + a2[1]));
    } else {
      T.push(null);
    }
  }
  // 向きの決まっていない端は、隣の向きを鏡に映したもの（自然な端）
  let mirror = (i, j) => {
    let d = nrm(v[j].x - v[i].x, v[j].z - v[i].z);
    let tj = T[j] || d;
    return nrm(d[0] * 2 * (d[0] * tj[0] + d[1] * tj[1]) - tj[0], d[1] * 2 * (d[0] * tj[0] + d[1] * tj[1]) - tj[1]);
  };
  T[0] ||= n1 === 2 && !T[1] ? nrm(v[1].x - v[0].x, v[1].z - v[0].z) : mirror(0, 1);
  if (!T[n1 - 1]) {
    let tj = T[n1 - 2];
    T[n1 - 2] = tj && [-tj[0], -tj[1]];
    T[n1 - 1] = mirror(n1 - 1, n1 - 2).map(x => -x);
    T[n1 - 2] = tj;
  }
  let path = new THREE.CurvePath();
  for (let i = 0; i < n1 - 1; i++) {
    let L = Math.hypot(v[i + 1].x - v[i].x, v[i + 1].z - v[i].z) / 3;
    path.add(new THREE.CubicBezierCurve3(v[i], new THREE.Vector3(v[i].x + T[i][0] * L, 0, v[i].z + T[i][1] * L), new THREE.Vector3(v[i + 1].x - T[i + 1][0] * L, 0, v[i + 1].z - T[i + 1][1] * L), v[i + 1]));
  }
  let len = path.getLength();
  let n = Math.max(2, Math.ceil(len / step));
  let out = [];
  for (let i = 0; i <= n; i++) {
    let u = i / n;
    let p = path.getPointAt(u);
    let t = path.getTangentAt(u);
    out.push({
      x: p.x,
      z: p.z,
      tx: t.x,
      tz: t.z
    });
  }
  out[0].x = first.x;
  out[0].z = first.z;
  out[n].x = last.x;
  out[n].z = last.z;
  if (pre) {
    out[0].tx = first.dir[0];
    out[0].tz = first.dir[1];
  }
  if (post) {
    out[n].tx = -last.dir[0];
    out[n].tz = -last.dir[1];
  }
  return {
    samples: out,
    length: len
  };
}

// 単調な3次補間（Fritsch–Carlson）：点と点の間で行き過ぎない、なめらかな高さ
function monotoneInterp(xs, ys) {
  let n = xs.length;
  if (n === 1) {
    return () => ys[0];
  }
  let d = [];
  let m = new Array(n);
  for (let i = 0; i < n - 1; i++) {
    d.push((ys[i + 1] - ys[i]) / Math.max(1e-9, xs[i + 1] - xs[i]));
  }
  m[0] = d[0];
  m[n - 1] = d[n - 2];
  for (let i = 1; i < n - 1; i++) {
    m[i] = d[i - 1] * d[i] <= 0 ? 0 : (d[i - 1] + d[i]) / 2;
  }
  for (let i = 0; i < n - 1; i++) {
    if (d[i] === 0) {
      m[i] = 0;
      m[i + 1] = 0;
      continue;
    }
    let a = m[i] / d[i];
    let b = m[i + 1] / d[i];
    let s2 = a * a + b * b;
    if (s2 > 9) {
      let t = 3 / Math.sqrt(s2);
      m[i] = t * a * d[i];
      m[i + 1] = t * b * d[i];
    }
  }
  return x => {
    let i = 0;
    while (i < n - 2 && x > xs[i + 1]) {
      i++;
    }
    let h = xs[i + 1] - xs[i];
    let t = Math.min(1, Math.max(0, (x - xs[i]) / h));
    let t2 = t * t;
    let t3 = t2 * t;
    return (t3 * 2 - t2 * 3 + 1) * ys[i] + (t3 - t2 * 2 + t) * h * m[i] + (t3 * -2 + t2 * 3) * ys[i + 1] + (t3 - t2) * h * m[i + 1];
  };
}

function heightProfile(samples, idx, prm, ds, ctrl) {
  let n = samples.length;
  let ground = samples.map(s => idx.height(s.x, s.z, prm.seaFloor));
  if (prm.heightMode !== "terrain" && ctrl && ctrl.length >= 2) {
    // 打った点の高さを通す：各点が中心線のどこにあるか（距離）を求めて補間
    let xs = [];
    let ys = [];
    let j = 0;
    ctrl.forEach((c, k) => {
      let best = j;
      let bd = Infinity;
      for (let i = j; i < n; i++) {
        let d2 = (samples[i].x - c.x) ** 2 + (samples[i].z - c.z) ** 2;
        if (d2 < bd) {
          bd = d2;
          best = i;
        }
      }
      if (k === 0) {
        best = 0;
      }
      if (k === ctrl.length - 1) {
        best = n - 1;
      }
      j = best;
      let s = best * ds;
      if (xs.length && s <= xs[xs.length - 1]) {
        ys[ys.length - 1] = c.y;
        return;
      }
      xs.push(s);
      ys.push(c.y);
    });
    let f = monotoneInterp(xs, ys);
    return {
      ground,
      h: samples.map((_, i) => f(i * ds))
    };
  }
  // ならし（移動平均）
  let w = Math.max(1, Math.round(prm.smooth / ds / 2));
  let h = ground.map((_, i) => {
    let s = 0;
    let c = 0;
    for (let k = Math.max(0, i - w); k <= Math.min(n - 1, i + w); k++) {
      s += ground[k];
      c++;
    }
    return s / c;
  });
  h[0] = ground[0];
  h[n - 1] = ground[n - 1];
  // 最大勾配の制限（前後から）
  let g = prm.maxGrade / 100 * ds;
  for (let it = 0; it < 4; it++) {
    for (let i = 1; i < n; i++) {
      h[i] = Math.min(Math.max(h[i], h[i - 1] - g), h[i - 1] + g);
    }
    for (let i = n - 2; i >= 0; i--) {
      h[i] = Math.min(Math.max(h[i], h[i + 1] - g), h[i + 1] + g);
    }
  }
  if (prm.minHeight !== null) {
    h = h.map(y => Math.max(y, prm.minHeight));
  }
  return {
    ground,
    h
  };
}

// ---------------------------------------------------------------------------
// プリセット
// ---------------------------------------------------------------------------
const PRESETS = {
  mountain: {
    name: "山道（1車線・急こう配・急カーブ可）",
    lane: 4,
    shoulder: 0.5,
    slope: 1,
    maxGrade: 15,
    smooth: 20,
    maxDay: 30,
    lanes: 1,
    lines: "edge",
    surface: "asphalt",
    guard: "bridge_fill",
    elevClear: 6,
    pierSpacing: 15,
    deckThick: 0.9
  },
  gravel: {
    name: "林道（砂利・線なし）",
    lane: 3.5,
    shoulder: 0.3,
    slope: 1,
    maxGrade: 18,
    smooth: 15,
    maxDay: 25,
    lanes: 1,
    lines: "none",
    surface: "gravel",
    guard: "bridge",
    elevClear: 6,
    pierSpacing: 12,
    deckThick: 0.8
  },
  local: {
    name: "一般道（2車線）",
    lane: 7,
    shoulder: 1.5,
    slope: 1.5,
    maxGrade: 8,
    smooth: 40,
    maxDay: 50,
    lanes: 2,
    lines: "std",
    surface: "asphalt",
    guard: "bridge_fill",
    elevClear: 10,
    pierSpacing: 25,
    deckThick: 1.2
  },
  arterial: {
    name: "幹線道路（4車線・なだらか）",
    lane: 14,
    shoulder: 2.5,
    slope: 2,
    maxGrade: 5,
    smooth: 80,
    maxDay: 80,
    lanes: 4,
    lines: "std",
    surface: "asphalt",
    guard: "bridge_fill",
    elevClear: 12,
    pierSpacing: 30,
    deckThick: 1.6
  },
  rail: {
    name: "🚆 線路（Sgauge・単線）",
    lane: 4.6,
    shoulder: 0,
    slope: 1.5,
    maxGrade: 3,
    smooth: 120,
    maxDay: 120,
    lanes: 1,
    lines: "none",
    surface: "ballast",
    guard: "none",
    elevClear: 8,
    pierSpacing: 20,
    deckThick: 1.2
  },
  highway: {
    name: "高速道路（6車線）",
    lane: 21,
    shoulder: 3,
    slope: 2.5,
    maxGrade: 4,
    smooth: 120,
    maxDay: 100,
    lanes: 6,
    lines: "std",
    surface: "asphalt",
    guard: "bridge_fill",
    elevClear: 15,
    pierSpacing: 35,
    deckThick: 2
  }
};
// ---------------------------------------------------------------------------
//  points: [{x,y,z,type:'ground'|'elevated'}]
// 計画：中心線・高さ・高架にする区間
// ---------------------------------------------------------------------------
function mapCtrl(samples, points) {
  let n = samples.length;
  let ci = [];
  let j = 0;
  points.forEach((c, k) => {
    let best = j;
    let bd = Infinity;
    for (let i = j; i < n; i++) {
      let d2 = (samples[i].x - c.x) ** 2 + (samples[i].z - c.z) ** 2;
      if (d2 < bd) {
        bd = d2;
        best = i;
      }
    }
    if (k === 0) {
      best = 0;
    }
    if (k === points.length - 1) {
      best = n - 1;
    }
    j = best;
    ci.push(best);
  });
  return ci;
}

function runsOf(flags) {
  let runs = [];
  for (let i = 0; i < flags.length; i++) {
    let r = runs[runs.length - 1];
    if (r && r.bridge === !!flags[i]) {
      r.b = i;
    } else {
      runs.push({
        bridge: !!flags[i],
        a: i,
        b: i
      });
    }
  }
  return runs;
}

function planRoad(points, idx, prm) {
  let ds = prm.step;
  let {
    samples,
    length
  } = sampleCenterline(points, ds);
  let prm2 = points.some(p => p.type === "elevated") ? {
    ...prm,
    heightMode: "points"
  } : prm;
  let {
    h
  } = heightProfile(samples, idx, prm2, ds, points);
  let ground = samples.map(s => idx.height(s.x, s.z, null));
  let n = samples.length;
  let ci = mapCtrl(samples, points);
  if (points.some(y => y.widen)) {
    for (let y = 0; y < points.length - 1; y++) {
      let widen = points[y].widen || [0, 0];
      let M = points[y + 1].widen || [0, 0];
      let v = ci[y];
      let w = ci[y + 1];
      for (let S = v; S <= w; S++) {
        let A = w > v ? (S - v) / (w - v) : 0;
        samples[S].wid = [widen[0] + (M[0] - widen[0]) * A, widen[1] + (M[1] - widen[1]) * A];
      }
    }
  }
  let bridge = new Uint8Array(n);
  let clearMin = prm.bridgeMin ?? (prm.deckThick ?? 1.2) + 0.3;
  for (let k = 0; k < points.length - 1; k++) {
    let ea = points[k].type === "elevated";
    let eb = points[k + 1].type === "elevated";
    if (!!ea || !!eb) {
      for (let i = ci[k]; i <= ci[k + 1]; i++) {
        if (ea && eb) {
          bridge[i] = 1;
          continue;
        }
        if (ea && i === ci[k] || eb && i === ci[k + 1] || ground[i] === null || h[i] - ground[i] > clearMin) {
          bridge[i] = 1;
        }
      }
    }
  }
  // 短すぎる区間（3サンプル未満）は隣に合わせる。まず短い地上区間を橋に、次に短い橋を地上に
  for (let flipTo of [1, 0]) {
    for (let it = 0; it < 20; it++) {
      let runs = runsOf(bridge);
      if (runs.length < 2) {
        break;
      }
      let changed = false;
      for (let r of runs) {
        if (r.b - r.a + 1 < 3 && (r.bridge ? 1 : 0) !== flipTo && (flipTo !== 1 || r.a !== 0 && r.b !== bridge.length - 1 || !(r.b - r.a + 1 >= 2))) {
          for (let i = r.a; i <= r.b; i++) {
            bridge[i] = flipTo;
          }
          changed = true;
        }
      }
      if (!changed) {
        break;
      }
    }
  }
  // トンネル：地上の区間で、道の真ん中と両端の地面がどれも prm.tunnelDepth m より深いところ（短い区間・短いすき間はならす）
  let tunnel = new Uint8Array(n);
  let half = prm.lane / 2 + prm.shoulder;
  if (prm.tunnelRanges) {
    // 範囲を指定したトンネル（[[x0,z0,x1,z1],…]：中心線のいちばん近い点から点まで）。指定のないところは自動で作らない。中の高架はやめる
    let near = (x, z) => {
      let bi = 0;
      let bd = Infinity;
      for (let i = 0; i < n; i++) {
        let d = (samples[i].x - x) ** 2 + (samples[i].z - z) ** 2;
        if (d < bd) {
          bd = d;
          bi = i;
        }
      }
      return bi;
    };
    for (let [x0, z0, x1, z1] of prm.tunnelRanges) {
      let a = near(x0, z0);
      let b = near(x1, z1);
      if (a > b) {
        [a, b] = [b, a];
      }
      for (let i = a; i <= b; i++) {
        tunnel[i] = 1;
        bridge[i] = 0;
      }
    }
  } else if (prm.tunnel) {
    // 1) 深さ：道の真ん中と両端（法面の肩の外）の地面が、どれも D m より上
    let D = prm.tunnelDepth ?? TUNNEL.depth;
    let minLen = Math.max(3, Math.round(TUNNEL.minLen / ds));
    let merge = Math.round(TUNNEL.merge / ds);
    for (let i = 0; i < n; i++) {
      if (bridge[i]) {
        continue;
      }
      let sm = samples[i];
      let lo = Infinity;
      for (let d of [0, half + 1, -half - 1]) {
        let g = idx.height(sm.x - sm.tz * d, sm.z + sm.tx * d, null);
        lo = Math.min(lo, g === null ? -Infinity : g);
      }
      if (lo - h[i] > D) {
        tunnel[i] = 1;
      }
    }
    //    （坑門が近くに並ぶと、坑門のまわりの地形の作り直しが重なってくずれる。薄いところは上に土をかぶせる：carveTunnel）
    // 2) トンネルとトンネルの間の短い切り通し（merge m 未満・高架がなく、地面が路面より下がらない）は、つないで 1 本のトンネルにする
    for (let r of runsOf(tunnel)) {
      if (r.bridge || r.a === 0 || r.b === n - 1 || r.b - r.a + 1 >= merge) {
        continue;
      }
      let ok = true;
      for (let i = r.a; i <= r.b && ok; i++) {
        if (bridge[i] || ground[i] === null || ground[i] < h[i] - 1) {
          ok = false;
        }
      }
      if (ok) {
        for (let i = r.a; i <= r.b; i++) {
          tunnel[i] = 1;
        }
      }
    }
    // 3) 短すぎるトンネルはやめて切り通しにする
    for (let r of runsOf(tunnel)) {
      if (r.bridge && r.b - r.a + 1 < minLen) {
        for (let i = r.a; i <= r.b; i++) {
          tunnel[i] = 0;
        }
      }
    }
  }
  let code = Array.from({
    length: n
  }, (_, i) => bridge[i] ? 1 : tunnel[i] ? 2 : 0);
  let runs = [];
  for (let i = 0; i < n; i++) {
    let r = runs[runs.length - 1];
    if (r && r.code === code[i]) {
      r.b = i;
    } else {
      runs.push({
        code: code[i],
        bridge: code[i] === 1,
        tunnel: code[i] === 2,
        a: i,
        b: i
      });
    }
  }
  return {
    samples,
    length,
    h,
    ground,
    bridge,
    tunnel,
    ci,
    runs
  };
}

// トンネルの大きさ：内のりの高さ（路面から天井まで）、入口の外へ張り出すコンクリの覆い（m）、自動で切り替える深さ
const TUNNEL = {
  depth: 8,
  minLen: 50,
  merge: 150,
  hood: 0.3,
  line: 0.5,
  colIn: [152, 150, 142],
  colLow: [118, 116, 110],
  colFace: [212, 209, 200],
  colRing: [140, 138, 132],
  colCap: [120, 118, 112],
  colLamp: [255, 238, 190],
  colWalk: [160, 158, 150]
};
// ---------------------------------------------------------------------------
//  buried: 高架の桁が地面に埋まる
//  grade: 最大勾配を超える / slope: 法面が最大幅の中で地面に届かない / curve: カーブが急すぎて道路の幅が折り返す
// 制限のチェック（プレビュー用）：区間ごとに問題の種類を返す
// ---------------------------------------------------------------------------
function checkRoad(samples, h, idx, prm, ds, bridge = null, tunnel = null) {
  let n = samples.length;
  let half = prm.lane / 2 + prm.shoulder;
  let k = 1 / prm.slope;
  let bad = Array.from({
    length: n
  }, () => new Set());
  for (let i = 1; i < n; i++) {
    if (Math.abs(h[i] - h[i - 1]) / ds * 100 > prm.maxGrade + 0.05) {
      bad[i].add("grade");
      bad[i - 1].add("grade");
    }
  }
  let deck = prm.deckThick ?? 1.2;
  for (let i = 0; i < n; i++) {
    let s = samples[i];
    if (bridge && bridge[i]) {
      // 端の数サンプルは盛土に乗るので見ない
      if (i > 0 && i < n - 1 && bridge[i - 1] && bridge[i + 1]) {
        for (let d of [0, half, -half]) {
          let g = idx.height(s.x - s.tz * d, s.z + s.tx * d, null);
          if (g !== null && h[i] - deck < g + 0.3) {
            bad[i].add("buried");
            break;
          }
        }
      }
      continue;
    }
    // トンネルの中は法面を作らない
    if (!tunnel || !tunnel[i]) {
      for (let side of [1, -1]) {
        let P = d => [s.x - s.tz * side * d, s.z + s.tx * side * d];
        let e = P(half);
        let tgE = idx.height(e[0], e[1], null);
        // 地形がない（海の上など）ところは対象外
        if (tgE === null || Math.abs(tgE - h[i]) < 0.05) {
          continue;
        }
        let cut = tgE > h[i];
        let ok = false;
        for (let d = 1; d <= prm.maxDay; d += 1) {
          let q = P(half + d);
          let tg = idx.height(q[0], q[1], null);
          if (tg === null) {
            ok = true;
            break;
          }
          let yl = cut ? h[i] + d * k : h[i] - d * k;
          if (cut ? yl >= tg : yl <= tg) {
            ok = true;
            break;
          }
        }
        if (!ok) {
          bad[i].add("slope");
        }
      }
    }
  }
  for (let i = 1; i < n - 1; i++) {
    let a = Math.atan2(samples[i].tz, samples[i].tx);
    let b = Math.atan2(samples[i + 1].tz, samples[i + 1].tx);
    let d = Math.abs(b - a);
    if (d > Math.PI) {
      d = Math.PI * 2 - d;
    }
    if (d > 0.000001 && ds / d < half * 1.2) {
      bad[i].add("curve");
      bad[i + 1].add("curve");
    }
  }
  return bad;
}

const COL_ASPHALT = [45, 41, 45];
const COL_SHOULDER = [96, 90, 84];
const COL_LINE = [240, 240, 240];
const COL_CENTER = [214, 136, 0];
// 前の版で作った道路の色（見分けるため）
const LEGACY = {
  asphalt: [62, 62, 66],
  shoulder: [128, 122, 110],
  line: [235, 235, 230],
  center: [230, 180, 45]
};
const COL_GRAVEL = [122, 108, 88];
const COL_GRAVEL_S = [138, 124, 104];
// 線路モードで引いた線路の道床（地形に描かれた線路の道床 174,150,121 と見分けるため少しずらす）
const COL_BALLAST = [104, 102, 98];
const COL_DECK = [168, 168, 162];
const COL_PIER = [142, 142, 136];
const COL_RAIL = [210, 210, 205];
const COL_POST = [150, 150, 150];
// シャドウ（当たり判定だけの箱）：見た目のメッシュには出さず、.phys にだけ入れる
const COL_SHADOW = [255, 0, 255];
const COL_SHADOW_DECK = [255, 0, 254];
// ガードレール用／桁用
const colIs = (c, o, C) => c[o] === C[0] && c[o + 1] === C[1] && c[o + 2] === C[2];
const isShadowTri = (soup, t) => colIs(soup.col, t * 9, COL_SHADOW) || colIs(soup.col, t * 9, COL_SHADOW_DECK);
// 当たり判定に入れない細かいもの（区画線・ガードレールの支柱とビーム）。代わりにシャドウの箱が入る
const isPhysSkipTri = (soup, t) => {
  let c = soup.col;
  let o = t * 9;
  return colIs(c, o, COL_LINE) || colIs(c, o, COL_CENTER) || colIs(c, o, LEGACY.line) || colIs(c, o, LEGACY.center) || LEGACY_DECK.some(C => colIs(c, o, C)) || colIs(c, o, COL_RAIL) || colIs(c, o, COL_POST) || colIs(c, o, COL_DECK) || DECK_SURF.some(C => colIs(c, o, C));
};
function filterSoup(soup, keep) {
  let T = soup.pos.length / 9;
  let n = 0;
  let flags = new Uint8Array(T);
  for (let t = 0; t < T; t++) {
    if (keep(t)) {
      flags[t] = 1;
      n++;
    }
  }
  let pos = new Float32Array(n * 9);
  let col = new Uint8Array(n * 9);
  let nor = new Float32Array(n * 9);
  let k = 0;
  for (let t = 0; t < T; t++) {
    if (flags[t]) {
      pos.set(soup.pos.subarray(t * 9, t * 9 + 9), k * 9);
      col.set(soup.col.subarray(t * 9, t * 9 + 9), k * 9);
      nor.set(soup.nor.subarray(t * 9, t * 9 + 9), k * 9);
      k++;
    }
  }
  return {
    pos,
    col,
    nor
  };
}

const visualSoup = soup => filterSoup(soup, t => !isShadowTri(soup, t));
const shadowSoup = soup => filterSoup(soup, t => isShadowTri(soup, t));
const physSoup = n => filterSoup(n, t => !isPhysSkipTri(n, t));
// 2点を結ぶ棒（横方向 side を基準に断面の向きを決める）
// 箱：中心 c、互いに直交する単位ベクトル u,v,w と半分の大きさ（行列 [u v w | c] で単位立方体を変換）
// 法線 n の向きを表にする
// 上向きの面：時計回り（外積の y<0）にそろえる
const Out = class {
  constructor() {
    this.pos = [];
    this.col = [];
    this.nor = [];
  }
  tri(A, B, C, ca, cb, cc, normal) {
    let ux = B[0] - A[0];
    let uy = B[1] - A[1];
    let uz = B[2] - A[2];
    let vx = C[0] - A[0];
    let vy = C[1] - A[1];
    let vz = C[2] - A[2];
    let cx = uy * vz - uz * vy;
    let cy = uz * vx - ux * vz;
    let cz = ux * vy - uy * vx;
    if (cy > 0) {
      [B, C] = [C, B];
      [cb, cc] = [cc, cb];
      cx = -cx;
      cy = -cy;
      cz = -cz;
    }
    let L = Math.hypot(cx, cy, cz);
    if (L < 1e-9) {
      return;
    }
    let nn = normal || [-cx / L, -cy / L, -cz / L];
    for (let [V, Cc] of [[A, ca], [B, cb], [C, cc]]) {
      this.pos.push(V[0], V[1], V[2]);
      this.col.push(Cc[0], Cc[1], Cc[2]);
      this.nor.push(nn[0], nn[1], nn[2]);
    }
  }
  triN(A, B, C, col, n) {
    let ux = B[0] - A[0];
    let uy = B[1] - A[1];
    let uz = B[2] - A[2];
    let vx = C[0] - A[0];
    let vy = C[1] - A[1];
    let vz = C[2] - A[2];
    let cx = uy * vz - uz * vy;
    let cy = uz * vx - ux * vz;
    let cz = ux * vy - uy * vx;
    if (Math.hypot(cx, cy, cz) < 1e-9) {
      return;
    }
    if (-(cx * n[0] + cy * n[1] + cz * n[2]) < 0) {
      [B, C] = [C, B];
    }
    let nl = Math.hypot(n[0], n[1], n[2]) || 1;
    let nn = [n[0] / nl, n[1] / nl, n[2] / nl];
    for (let V of [A, B, C]) {
      this.pos.push(V[0], V[1], V[2]);
      this.col.push(col[0], col[1], col[2]);
      this.nor.push(nn[0], nn[1], nn[2]);
    }
  }
  quadN(A, B, C, D, col, n) {
    this.triN(A, B, C, col, n);
    this.triN(A, C, D, col, n);
  }
  box(c, u, v, w, hu, hv, hw, col) {
    let P = (a, b, d) => [c[0] + u[0] * hu * a + v[0] * hv * b + w[0] * hw * d, c[1] + u[1] * hu * a + v[1] * hv * b + w[1] * hw * d, c[2] + u[2] * hu * a + v[2] * hv * b + w[2] * hw * d];
    let neg = x => [-x[0], -x[1], -x[2]];
    this.quadN(P(1, -1, -1), P(1, 1, -1), P(1, 1, 1), P(1, -1, 1), col, u);
    this.quadN(P(-1, -1, -1), P(-1, -1, 1), P(-1, 1, 1), P(-1, 1, -1), col, neg(u));
    this.quadN(P(-1, 1, -1), P(-1, 1, 1), P(1, 1, 1), P(1, 1, -1), col, v);
    this.quadN(P(-1, -1, -1), P(1, -1, -1), P(1, -1, 1), P(-1, -1, 1), col, neg(v));
    this.quadN(P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1), col, w);
    this.quadN(P(-1, -1, -1), P(-1, 1, -1), P(1, 1, -1), P(1, -1, -1), col, neg(w));
  }
  beam(A, B, side, halfW, halfH, col) {
    let d = [B[0] - A[0], B[1] - A[1], B[2] - A[2]];
    let L = Math.hypot(...d);
    if (L < 0.000001) {
      return;
    }
    let u = d.map(x => x / L);
    // v = side × u（上向き寄り）、w = u × v
    let v = [side[1] * u[2] - side[2] * u[1], side[2] * u[0] - side[0] * u[2], side[0] * u[1] - side[1] * u[0]];
    if (v[1] < 0) {
      v = v.map(x => -x);
    }
    let vl = Math.hypot(...v);
    v = v.map(x => x / vl);
    let w = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
    this.box([(A[0] + B[0]) / 2, (A[1] + B[1]) / 2, (A[2] + B[2]) / 2], u, v, w, L / 2, halfH, halfW, col);
  }
  soup() {
    return {
      pos: new Float32Array(this.pos),
      col: new Uint8Array(this.col),
      nor: new Float32Array(this.nor)
    };
  }
};
// 高架の路面は色を 1 だけずらして見分ける（見た目は同じ。当たり判定ではシャドウの箱に置き換える）
// 路面の色
const deckVar = C => [C[0], C[1], C[2] + 1];
const DECK_SURF = [COL_ASPHALT, COL_SHOULDER, COL_GRAVEL, COL_GRAVEL_S, COL_BALLAST].map(deckVar);
const LEGACY_DECK = [LEGACY.asphalt, LEGACY.shoulder].map(deckVar);
// ---------------------------------------------------------------------------
//  地形メッシュに焼き込まれた道床（ベージュ）とレール（こげ茶）の三角形を、線路の線から W 以内・色で見分ける
//  線路：タイル XML の <train_tracks>（RailPoint）から線路の位置を割り出す
// ---------------------------------------------------------------------------
const RAIL_COLS = [[174, 150, 121], [45, 34, 32], [106, 104, 100]];
// 3 つ目：鉄道モードでグレーに塗り替えた地形の道床
const RAIL_GREY = [106, 104, 100];
// XML の文字列から線路の区間 [[x0,y0,z0,x1,y1,z1], ...]（ox,oz だけずらす）
function parseRailSegs(xml, ox = 0, oz = 0) {
  let nodes = new Map();
  let segs = [];
  let block = (xml.match(/<train_tracks>([\s\S]*?)<\/train_tracks>/) || [])[1];
  if (!block) {
    return segs;
  }
  for (let m of block.matchAll(/<track id="([^"]+)"[^>]*>([\s\S]*?)<\/track>/g)) {
    let tf = (m[2].match(/<transform([^>]*)\/?>/) || [])[1] || "";
    let a = {};
    for (let q of tf.matchAll(/(\d+)="([-\d.eE+]+)"/g)) {
      a[q[1]] = parseFloat(q[2]);
    }
    let links = [...((m[2].match(/<links>([\s\S]*?)<\/links>/) || [])[1] || "").matchAll(/id="([^"]+)"/g)].map(q => q[1]);
    nodes.set(m[1], {
      p: [(a[30] || 0) + ox, a[31] || 0, (a[32] || 0) + oz],
      links
    });
  }
  for (let [id, nd] of nodes) {
    for (let l of nd.links) {
      let o = nodes.get(l);
      if (o && id < l) {
        segs.push([...nd.p, ...o.p]);
      }
    }
  }
  return segs;
}

// 線路の三角形の印（1 = 線路）
function railMask(soup, segs, W = 4) {
  let p = soup.pos;
  let c = soup.col;
  let T = p.length / 9;
  let mask = new Uint8Array(T);
  if (!segs || !segs.length) {
    return mask;
  }
  let CS = 32;
  let grid = new Map();
  segs.forEach((sg, k) => {
    let x0 = Math.min(sg[0], sg[3]) - W;
    let x1 = Math.max(sg[0], sg[3]) + W;
    let z0 = Math.min(sg[2], sg[5]) - W;
    let z1 = Math.max(sg[2], sg[5]) + W;
    for (let i = Math.floor(x0 / CS); i <= Math.floor(x1 / CS); i++) {
      for (let j = Math.floor(z0 / CS); j <= Math.floor(z1 / CS); j++) {
        let kk = i * 100003 + j;
        let a = grid.get(kk);
        if (!a) {
          grid.set(kk, a = []);
        }
        a.push(k);
      }
    }
  });
  for (let t = 0; t < T; t++) {
    let o = t * 9;
    if (!RAIL_COLS.some(C => colIs(c, o, C))) {
      continue;
    }
    let x = (p[o] + p[o + 3] + p[o + 6]) / 3;
    let y = (p[o + 1] + p[o + 4] + p[o + 7]) / 3;
    let z = (p[o + 2] + p[o + 5] + p[o + 8]) / 3;
    for (let k of grid.get(Math.floor(x / CS) * 100003 + Math.floor(z / CS)) || []) {
      let sg = segs[k];
      let vx = sg[3] - sg[0];
      let vz = sg[5] - sg[2];
      let l2 = vx * vx + vz * vz || 1;
      let u = Math.max(0, Math.min(1, ((x - sg[0]) * vx + (z - sg[2]) * vz) / l2));
      if (Math.hypot(x - sg[0] - vx * u, z - sg[2] - vz * u) < W && Math.abs(y - (sg[1] + (sg[4] - sg[1]) * u)) < 3) {
        mask[t] = 1;
        break;
      }
    }
  }
  return mask;
}

// 線路の三角形を、まわりの自然の地面の色で塗る（形はそのまま）
// 濃いめのグレー
// 既存のタイルの道路の色に合わせる（mega_island のアスファルト 45,41,45／白線 240,240,240／黄線 214,136,0）
// ---------------------------------------------------------------------------
// 出力用の三角形スープ（向きを法線で指定できる）と箱メッシュ
// ---------------------------------------------------------------------------
function paintRails(soup, mask) {
  let p = soup.pos;
  let c = new Uint8Array(soup.col);
  let T = p.length / 9;
  let CS = 8;
  let grid = new Map();
  let bad = [...RAIL_COLS, [45, 41, 45], [96, 90, 84], [240, 240, 240], [214, 136, 0], [62, 62, 66], [128, 122, 110], [235, 235, 230], [230, 180, 45], [168, 168, 162], [142, 142, 136], [210, 210, 205], [150, 150, 150], [255, 0, 255], [255, 0, 254]];
  let isBad = o => bad.some(C => colIs(c, o, C)) || colIs(c, o, [45, 41, 46]) || colIs(c, o, [96, 90, 85]);
  let cen = t => {
    let o = t * 9;
    return [(p[o] + p[o + 3] + p[o + 6]) / 3, (p[o + 2] + p[o + 5] + p[o + 8]) / 3];
  };
  for (let t = 0; t < T; t++) {
    // 上を向いた地面だけ
    if (mask[t] || isBad(t * 9) || soup.nor[t * 9 + 1] < 0.5) {
      continue;
    }
    let [x, z] = cen(t);
    let kk = Math.floor(x / CS) * 100003 + Math.floor(z / CS);
    let a = grid.get(kk);
    if (!a) {
      grid.set(kk, a = []);
    }
    a.push(t);
  }
  let n = 0;
  for (let t = 0; t < T; t++) {
    if (!mask[t]) {
      continue;
    }
    let [x, z] = cen(t);
    let gi = Math.floor(x / CS);
    let gj = Math.floor(z / CS);
    let best = -1;
    let bd = Infinity;
    for (let r = 0; r <= 4 && best < 0; r++) {
      for (let i = gi - r; i <= gi + r; i++) {
        for (let j = gj - r; j <= gj + r; j++) {
          if (Math.max(Math.abs(i - gi), Math.abs(j - gj)) === r) {
            for (let u of grid.get(i * 100003 + j) || []) {
              let [ux, uz] = cen(u);
              let d = (ux - x) ** 2 + (uz - z) ** 2;
              if (d < bd) {
                bd = d;
                best = u;
              }
            }
          }
        }
      }
    }
    let C = best >= 0 ? [c[best * 9], c[best * 9 + 1], c[best * 9 + 2]] : [77, 77, 62];
    for (let q = 0; q < 3; q++) {
      c[t * 9 + q * 3] = C[0];
      c[t * 9 + q * 3 + 1] = C[1];
      c[t * 9 + q * 3 + 2] = C[2];
    }
    n++;
  }
  return {
    soup: {
      pos: soup.pos,
      col: c,
      nor: soup.nor
    },
    painted: n
  };
}

const ROAD_SURF = [COL_ASPHALT, COL_SHOULDER, COL_LINE, COL_CENTER, COL_GRAVEL, COL_GRAVEL_S, LEGACY.asphalt, LEGACY.shoulder, LEGACY.line, LEGACY.center];
function surfaceCols(prm, deck = false) {
  let c = prm.surface === "ballast" ? [COL_BALLAST, COL_BALLAST] : prm.surface === "gravel" ? [COL_GRAVEL, COL_GRAVEL_S] : [COL_ASPHALT, COL_SHOULDER];
  if (deck) {
    return c.map(deckVar);
  } else {
    return c;
  }
}

// 区画線：samples/h はその区間だけ、off は全体での番号（破線の位相をそろえる）
function paintLines(out, samples, h, off, prm, ds, ok = null) {
  let lines = prm.lines ?? "std";
  if (lines === "none") {
    return;
  }
  let halfA = prm.lane / 2;
  let n = samples.length;
  let lineQuad = (i0, i1, o, w, col) => {
    if (ok && (!ok(i0, o) || !ok(i1, o))) {
      return;
    }
    let P = (i, o2) => {
      let s = samples[i];
      return [s.x - s.tz * o2, h[i] + 0.02, s.z + s.tx * o2];
    };
    out.tri(P(i0, o - w), P(i1, o - w), P(i1, o + w), col, col, col);
    out.tri(P(i0, o - w), P(i1, o + w), P(i0, o + w), col, col, col);
  };
  let dash = Math.max(1, Math.round(3 / ds));
  let cyc = dash + Math.max(1, Math.round(6 / ds));
  let dashed = (o, col) => {
    for (let i = 0; i < n - 1; i++) {
      if ((i + off) % cyc < dash) {
        lineQuad(i, i + 1, o, 0.075, col);
      }
    }
  };
  let solid = (o, col, w = 0.075) => {
    for (let i = 0; i < n - 1; i++) {
      lineQuad(i, i + 1, o, w, col);
    }
  };
  solid(halfA - 0.25, COL_LINE);
  solid(-(halfA - 0.25), COL_LINE);
  if (lines !== "std") {
    return;
  }
  let lanes = Math.max(1, prm.lanes ?? 2);
  if (lanes === 2) {
    dashed(0, COL_LINE);
  } else if (lanes >= 3) {
    if (lanes % 2 === 0) {
      solid(0.2, COL_CENTER, 0.075);
      solid(-0.2, COL_CENTER, 0.075);
    }
    let lw = (prm.lane - (lanes % 2 === 0 ? 0.4 : 0)) / lanes;
    let per = Math.floor(lanes / 2);
    for (let k = 1; k < per; k++) {
      let o = (lanes % 2 === 0 ? 0.2 : 0) + k * lw;
      dashed(o, COL_LINE);
      dashed(-o, COL_LINE);
    }
    if (lanes % 2 === 1) {
      for (let k = 0; k < lanes - 1; k++) {
        dashed(-halfA + (k + 1) * (prm.lane / lanes), COL_LINE);
      }
    }
  }
}

// ---------------------------------------------------------------------------
//         lanes, lines, surface, guard, elevClear, pierSpacing, deckThick }
//  prm: { lane, shoulder, slope(横:縦), maxGrade(%), smooth(m), step(m), maxDay(m), seaFloor, minHeight,
// 道路を作る
// ---------------------------------------------------------------------------
function distToPoly(x, z, poly) {
  let d = Infinity;
  for (let i = 0; i < poly.length; i++) {
    let [ax, az] = poly[i];
    let [bx, bz] = poly[(i + 1) % poly.length];
    let vx = bx - ax;
    let vz = bz - az;
    let L = vx * vx + vz * vz;
    let t = L ? ((x - ax) * vx + (z - az) * vz) / L : 0;
    t = Math.max(0, Math.min(1, t));
    d = Math.min(d, Math.hypot(x - ax - vx * t, z - az - vz * t));
  }
  return d;
}

//  maxLen: 断面の最大間隔(m)、maxAng: 向きの変化(度)、maxGr: 勾配の変化(%)。粗いほど三角形が減り、カーブがカクカクになる
// 断面の間引き：まっすぐ・勾配一定のところは断面を減らす（法面や路面の三角形を減らす）
const DETAIL = {
  fine: null,
  normal: {
    maxLen: 12,
    maxAng: 8,
    maxGr: 2
  },
  coarse: {
    maxLen: 20,
    maxAng: 14,
    maxGr: 3.5
  }
};
function decimate(samples, h, a, b, opt) {
  if (!opt || b - a < 2) {
    let r = [];
    for (let i = a; i <= b; i++) {
      r.push(i);
    }
    return r;
  }
  let keep = [a];
  let last = a;
  let ang = (i, j) => {
    let d = Math.abs(Math.atan2(samples[j].tz, samples[j].tx) - Math.atan2(samples[i].tz, samples[i].tx));
    if (d > Math.PI) {
      d = Math.PI * 2 - d;
    }
    return d * 180 / Math.PI;
  };
  let len = (i, j) => Math.hypot(samples[j].x - samples[i].x, samples[j].z - samples[i].z);
  for (let i = a + 1; i < b; i++) {
    let L = len(last, i + 1);
    let g0 = (h[i] - h[last]) / Math.max(len(last, i), 0.000001) * 100;
    let g1 = (h[i + 1] - h[i]) / Math.max(len(i, i + 1), 0.000001) * 100;
    // 次の点まで延ばすと条件を超えるなら、ここで断面を置く
    let dev = 0;
    for (let q = last + 1; q <= i; q++) {
      let f = len(last, q) / Math.max(L, 0.000001);
      dev = Math.max(dev, Math.abs(h[q] - (h[last] + (h[i + 1] - h[last]) * f)));
    }
    if (L > opt.maxLen || ang(last, i + 1) > opt.maxAng || Math.abs(g1 - g0) > opt.maxGr || dev > 0.15) {
      keep.push(i);
      last = i;
    }
  }
  keep.push(b);
  return keep;
}

function buildRoad(soup, points, prm, idx0 = null) {
  let idx = idx0 || TerrainIndex.ground(soup);
  let plan = planRoad(points, idx, prm);
  let {
    samples,
    h,
    bridge
  } = plan;
  let ds = prm.step;
  let n = samples.length;
  let cur = soup;
  let polys = [];
  let stats = {
    samples: n,
    removed: 0,
    fill: 0,
    maxCut: 0,
    maxFill: 0,
    grade: prm.maxGrade,
    rocks: 0,
    bridges: 0,
    bridgeLen: 0,
    piers: 0
  };
  let extra = new Out();
  // トンネルに続く地上の区間は、切り通しを 1 サンプルぶんトンネルの中へ延ばす（坑門の壁の位置まで地形を切る）
  // 地上の区間：順に地形を作り直す
  plan.runs.map((r, k) => r.bridge || r.tunnel ? r : {
    ...r,
    a: k > 0 && plan.runs[k - 1].tunnel ? r.a - 1 : r.a,
    b: k < plan.runs.length - 1 && plan.runs[k + 1].tunnel ? r.b + 1 : r.b
  }).forEach((r, k) => {
    if (r.bridge || r.tunnel) {
      return;
    }
    let ks = decimate(samples, h, r.a, r.b, prm.detail);
    {
      let P = Math.round((TUNNEL_APP + 6) / ds);
      let I = [];
      if (k > 0 && plan.runs[k - 1].tunnel) {
        for (let a = r.a; a <= Math.min(r.b, r.a + P); a++) {
          I.push(a);
        }
      }
      if (k < plan.runs.length - 1 && plan.runs[k + 1].tunnel) {
        for (let z = Math.max(r.a, r.b - P); z <= r.b; z++) {
          I.push(z);
        }
      }
      if (I.length) {
        ks = [...new Set([...ks, ...I])].sort((z, L) => z - L);
      }
    }
    let res = roadRun(cur, ks.map(i => samples[i]), ks.map(i => h[i]), r.a, prm, k === 0 && idx0 ? idx : null, {
      // 区画線の高さは、間引いた路面（区間の直線）の高さに合わせる（細かい高さのままだと、くぼみで線が路面の下に埋もれる）
      samples: samples.slice(r.a, r.b + 1),
      h: (() => {
        let out = [];
        let j = 0;
        for (let i = r.a; i <= r.b; i++) {
          while (j < ks.length - 2 && ks[j + 1] < i) {
            j++;
          }
          let i0 = ks[j];
          let i1 = ks[Math.min(j + 1, ks.length - 1)];
          let u = i1 > i0 ? (i - i0) / (i1 - i0) : 0;
          out.push(h[i0] + (h[i1] - h[i0]) * Math.max(0, Math.min(1, u)));
        }
        return out;
      })(),
      off: r.a
    }, {
      start: r.a === 0 ? prm.capStart : null,
      end: r.b === n - 1 ? prm.capEnd : null
    });
    cur = res.soup;
    polys.push(res.poly);
    stats.removed += res.stats.removed;
    stats.fill += res.stats.fill;
    stats.rocks += res.stats.rocks;
    stats.maxCut = Math.max(stats.maxCut, res.stats.maxCut);
    stats.maxFill = Math.max(stats.maxFill, res.stats.maxFill);
    if ((prm.guard ?? "bridge_fill") === "bridge_fill") {
      fillGuards(extra, res.secs, ks.map(i => samples[i]), ks.map(i => h[i]), prm);
    }
  });
  // 高架の区間：桁・橋脚・ガードレール（隣の地上区間に1サンプル食い込ませてつなぐ）
  for (let r of plan.runs) {
    if (!r.bridge) {
      continue;
    }
    let a = Math.max(0, r.a - 1);
    let b = Math.min(n - 1, r.b + 1);
    // 分岐点から出る高架は、元の高架と重なる区間で路面がちらつかないよう少しだけ上げる
    // 既存の高架につないだ端には、つなぎ先の橋脚があるので足さない
    let lift = a === 0 && points[0].branch || b === n - 1 && points[points.length - 1].branch ? 0.03 : 0;
    let ks = decimate(samples, h, a, b, prm.detail);
    let S = ks.map(i => samples[i]);
    let H = ks.map(i => h[i]);
    let m = S.length - 1;
    // 細かい点 → いちばん近い断面
    let map = [];
    for (let i = a, j = 0; i <= b; i++) {
      while (j < m && Math.abs(ks[j + 1] - i) <= Math.abs(ks[j] - i)) {
        j++;
      }
      map.push(j);
    }
    let g = bridgeRun(extra, S, H, 0, m, prm, idx, a === 0 && r.a === 0 && !points[0].joint, b === n - 1 && r.b === n - 1 && !points[points.length - 1].joint, lift, {
      samples: samples.slice(a, b + 1),
      h: h.slice(a, b + 1),
      off: a,
      map
    });
    cur = removeGuardsOn(cur, S, H, 0, m, prm);
    if (prm.avoid && prm.avoid.length) {
      cur = removeCurbsOn(cur, S, H, 0, m, prm);
      cur = {
        ...cur,
        col: new Uint8Array(cur.col)
      };
      recolorJunction(cur, S, H, 0, m, prm);
    }
    stats.bridges++;
    stats.bridgeLen += (b - a) * ds;
    stats.piers += g.piers;
  }
  // 既存のトンネル（prm.tunnelRecs）と平行（間隔 prm.tunnelGap 前後）なら、古い覆いを外して、2 本の真ん中に幅の広い複線トンネルを作り直す
  // トンネル：区間ごとに「仕様」（中心線・寸法・入口）を作る。
  let specs = [];
  let joined = [];
  for (let r of plan.runs) {
    if (!r.tunnel) {
      continue;
    }
    // 引いた区間の端で終わるトンネルも、続きの既存のトンネルがなければ坑門を付ける（入口が欠けたままにしない）
    let recEnd = p => (prm.tunnelRecs || []).some(q => q.core && q.core.length && [q.core[0], q.core[q.core.length - 1]].some(e => Math.hypot(e.x - p.x, e.z - p.z) < 4));
    let sp = {
      core: [],
      extra: 0,
      openA: r.a > 0 || !recEnd(samples[r.a]),
      openB: r.b < n - 1 || !recEnd(samples[r.b]),
      gA: plan.ground[r.a],
      gB: plan.ground[r.b]
    };
    for (let i = r.a; i <= r.b; i++) {
      sp.core.push({
        x: samples[i].x,
        y: h[i],
        z: samples[i].z,
        tx: samples[i].tx,
        tz: samples[i].tz
      });
    }
    // 坑門の手前の線路（溝を線路に沿って曲げるため）：外へ向かう順。高架の手前まで
    let nApp = Math.round(TUNNEL_APP / ds);
    let app = (i0, di) => {
      let o = [];
      for (let i = i0 + di, k = 0; i >= 0 && i < n && k < nApp && !bridge[i]; i += di, k++) {
        o.push({
          x: samples[i].x,
          y: h[i],
          z: samples[i].z
        });
      }
      return o;
    };
    sp.appA = app(r.a, -1);
    sp.appB = app(r.b, 1);
    let j = joinTunnel(sp, prm);
    if (j) {
      cur = removeTunnelGeom(cur, j.rec, prm);
      joined.push(j.rec.id);
      sp = j.spec;
    }
    specs.push(sp);
    stats.tunnels = (stats.tunnels || 0) + 1;
    stats.tunnelLen = (stats.tunnelLen || 0) + (r.b - r.a) * ds;
  }
  if (specs.length) {
    for (let sp of specs) {
      cur = carveSpecs(cur, sp, prm);
    }
    let tIdx = new TerrainIndex(cur, 8);
    for (let sp of specs) {
      tunnelMesh(extra, sp, prm, tIdx);
    }
    stats.tunnelSpecs = specs.map(sp => ({
      core: sp.core.map(c => ({
        x: +c.x.toFixed(2),
        y: +c.y.toFixed(2),
        z: +c.z.toFixed(2)
      })),
      extra: sp.extra,
      openA: sp.openA,
      openB: sp.openB,
      gA: sp.gA,
      gB: sp.gB,
      double: !!sp.double
    }));
    stats.tunnelJoined = joined;
    stats.tunnelDouble = specs.filter(sp => sp.double).length;
  }
  // まとめる
  let E = extra.soup();
  let T1 = cur.pos.length;
  let T2 = E.pos.length;
  let pos = new Float32Array(T1 + T2);
  let col = new Uint8Array(T1 + T2);
  let nor = new Float32Array(T1 + T2);
  pos.set(cur.pos);
  pos.set(E.pos, T1);
  col.set(cur.col);
  col.set(E.col, T1);
  nor.set(cur.nor);
  nor.set(E.nor, T1);
  return {
    soup: {
      pos,
      col,
      nor
    },
    poly: polys[0] || [],
    polys,
    length: plan.length,
    stats,
    profile: {
      samples,
      h,
      ground: plan.ground,
      bridge,
      tunnel: plan.tunnel
    }
  };
}

// 入口（openA／openB：隣が地上か高架）は、外へ TUNNEL.hood m 張り出す覆い（外側の面と端の面）と、坑門の壁（面壁）を付ける
// トンネル：samples[a..b]（高さ h）に沿って、馬てい形の断面（垂直の壁＋アーチ）の内側の面と路面を張る。
function tunnelDims(prm, extra = 0) {
  let half = prm.lane / 2 + prm.shoulder + extra;
  let A = half + 0.6;
  let rise = Math.min(A, 3.6);
  let Hin = prm.surface === "ballast" ? 6.6 : 6.4;
  let hw = Math.max(2.4, Hin - rise);
  let th = 0.6;
  return {
    half,
    A,
    rise,
    hw,
    th,
    crown: hw + rise + th
  };
}

const TUNNEL_COLS = () => [TUNNEL.colIn, TUNNEL.colLow, TUNNEL.colFace, TUNNEL.colRing, TUNNEL.colCap, TUNNEL.colLamp, TUNNEL.colWalk, [168, 165, 156]];
// 折れ線（core）への最寄り：番号・奥行き（u）・横（w、左が +）
function nearCore(K, x, z) {
  let bi = 0;
  let bd = Infinity;
  for (let i = 0; i < K.length; i++) {
    let d = (K[i].x - x) ** 2 + (K[i].z - z) ** 2;
    if (d < bd) {
      bd = d;
      bi = i;
    }
  }
  let q = K[bi];
  let dx = x - q.x;
  let dz = z - q.z;
  return {
    i: bi,
    q,
    along: dx * q.tx + dz * q.tz,
    w: -dx * q.tz + dz * q.tx
  };
}

const withTan = pts => pts.map((p, i) => {
  let a = pts[Math.max(0, i - 1)];
  let b = pts[Math.min(pts.length - 1, i + 1)];
  let l = Math.hypot(b.x - a.x, b.z - a.z) || 1;
  return {
    ...p,
    tx: (b.x - a.x) / l,
    tz: (b.z - a.z) / l
  };
});
// 新しいトンネルが既存のトンネル（記録）と平行なら、複線トンネルの仕様を返す
function joinTunnel(sp, prm) {
  let recs = prm.tunnelRecs || [];
  let gap = prm.tunnelGap || 5;
  for (let rec of recs) {
    // すでに複線のトンネル
    if (rec.extra) {
      continue;
    }
    let K = withTan(rec.core);
    if (K.length < 2) {
      continue;
    }
    let ws = [];
    let inside = 0;
    for (let c of sp.core) {
      let nb = nearCore(K, c.x, c.z);
      if ((nb.i > 0 || nb.along >= -2) && (nb.i < K.length - 1 || nb.along <= 2)) {
        inside++;
        ws.push(nb.w);
      }
    }
    if (inside < sp.core.length * 0.5 || !ws.length) {
      continue;
    }
    ws.sort((p, q) => p - q);
    let med = ws[ws.length >> 1];
    if (Math.abs(Math.abs(med) - gap) > gap * 0.35) {
      continue;
    }
    // 2 本の真ん中：記録の中心線を med/2 だけ横へ。両端は、新しいトンネルの端まで延ばす
    let off = med / 2;
    let shift = p => ({
      x: p.x - p.tz * off,
      y: p.y,
      z: p.z + p.tx * off
    });
    let core = K.map(shift);
    // c（新しい端）が記録の端より外なら、まっすぐ延ばす
    let ext = (end, c) => {
      let k = end ? K[K.length - 1] : K[0];
      let sg = end ? 1 : -1;
      let u = ((c.x - k.x) * k.tx + (c.z - k.z) * k.tz) * sg;
      if (u <= 0.5) {
        return [];
      }
      let out = [];
      for (let d = 2; d < u + 1; d += 2) {
        let dd = Math.min(d, u);
        out.push(shift({
          x: k.x + k.tx * dd * sg,
          y: k.y + (c.y - k.y) * dd / u,
          z: k.z + k.tz * dd * sg,
          tx: k.tx,
          tz: k.tz
        }));
        if (dd >= u) {
          break;
        }
      }
      if (end) {
        return out;
      } else {
        return out.reverse();
      }
    };
    core = [...ext(false, sp.core[0]), ...core, ...ext(true, sp.core[sp.core.length - 1])];
    let spec = {
      core: withTan(core),
      extra: Math.abs(med) / 2,
      openA: rec.openA || sp.openA,
      openB: rec.openB || sp.openB,
      gA: Math.max(rec.gA ?? -1000000000, sp.gA ?? -1000000000),
      gB: Math.max(rec.gB ?? -1000000000, sp.gB ?? -1000000000),
      double: true
    };
    // 向きをそろえる（新しいトンネルと記録の向きが逆なら、記録側の始点と終点の扱いはそのまま）
    return {
      rec,
      spec
    };
  }
  return null;
}

// 記録したトンネルの見た目（覆い・坑門・照明・監査路・床）を地形から外す
function removeTunnelGeom(soup, rec, prm) {
  let K = withTan(rec.core);
  let {
    A,
    th
  } = tunnelDims(prm, rec.extra || 0);
  let cols = TUNNEL_COLS();
  let pos = soup.pos;
  let col = soup.col;
  let T = pos.length / 9;
  let floor = [prm.surface === "ballast" ? COL_BALLAST : prm.surface === "gravel" ? COL_GRAVEL : COL_ASPHALT, COL_LINE, COL_CENTER];
  let same = (o, c) => col[o] === c[0] && col[o + 1] === c[1] && col[o + 2] === c[2];
  let keep = [];
  for (let t = 0; t < T; t++) {
    let o = t * 9;
    let cx = (pos[o] + pos[o + 3] + pos[o + 6]) / 3;
    let cy = (pos[o + 1] + pos[o + 4] + pos[o + 7]) / 3;
    let cz = (pos[o + 2] + pos[o + 5] + pos[o + 8]) / 3;
    let nb = nearCore(K, cx, cz);
    let endOut = nb.i === 0 && nb.along < -(PORTAL.wing + 4) || nb.i === K.length - 1 && nb.along > PORTAL.wing + 4;
    let outside = nb.i === 0 && nb.along < -0.5 || nb.i === K.length - 1 && nb.along > 0.5;
    let drop = false;
    if (!endOut) {
      // 床
      // 覆い・坑門（坑門は幅が広い）
      if (cols.some(c => same(o, c)) && Math.abs(nb.w) < 45 || !outside && floor.some(c => same(o, c)) && Math.abs(nb.w) < A + th && cy < nb.q.y + 0.4 && cy > nb.q.y - 0.2) {
        drop = true;
      }
    }
    if (!drop) {
      keep.push(t);
    }
  }
  if (keep.length === T) {
    return soup;
  }
  let P = new Float32Array(keep.length * 9);
  let C = new Uint8Array(keep.length * 9);
  let N = new Float32Array(keep.length * 9);
  keep.forEach((t, i) => {
    P.set(pos.subarray(t * 9, t * 9 + 9), i * 9);
    C.set(col.subarray(t * 9, t * 9 + 9), i * 9);
    N.set(soup.nor.subarray(t * 9, t * 9 + 9), i * 9);
  });
  return {
    pos: P,
    col: C,
    nor: N
  };
}

// 坑門（シンプルな長方形の面壁）の寸法：Ht＝壁の裏の地面の高さ（レールから）、Wp＝壁の半分の幅（張り直しの格子の倍数）
const PORTAL = {
  cell: 2,
  sf: 1,
  sb: 1.5,
  sl: 1.5,
  se: 1,
  fill: 6,
  wing: 16,
  round: 4
};
function portalDims(d) {
  return {
    Ht: d.crown + 2.5,
    Wp: PORTAL.cell * Math.ceil((d.A + d.th + 2.5) / PORTAL.cell)
  };
}

const TUNNEL_APP = 34;
function tunnelFrame(n, t) {
  if (n._fr) {
    return n._fr;
  }
  let core = n.core;
  let d = tunnelDims(t, n.extra);
  let pd = portalDims(d);
  let r = (w, S, A) => {
    let b = A && A.length ? A.map(O => ({
      x: O.x,
      y: O.y,
      z: O.z
    })) : [];
    let E = Math.hypot(w.x - S.x, w.z - S.z) || 1;
    let R = (w.x - S.x) / E;
    let C = (w.z - S.z) / E;
    let P = (w.y - S.y) / E;
    let I = b.length ? b[b.length - 1] : w;
    let z = b.length > 1 ? b[b.length - 2] : b.length ? w : S;
    let L = 0;
    for (let O = 1; O < b.length; O++) {
      L += Math.hypot(b[O].x - b[O - 1].x, b[O].z - b[O - 1].z);
    }
    if (b.length) {
      L += Math.hypot(b[0].x - w.x, b[0].z - w.z);
    }
    let k = Math.hypot(I.x - z.x, I.z - z.z) || 1;
    let N = b.length ? (I.x - z.x) / k : R;
    let Z = b.length ? (I.z - z.z) / k : C;
    for (let O = 2; L + O <= TUNNEL_APP + 30; O += 2) {
      b.push({
        x: I.x + N * O,
        y: I.y + P * O,
        z: I.z + Z * O
      });
    }
    return b;
  };
  let o = core.length > 1 ? r(core[0], core[1], n.appA) : [];
  let a = core.length > 1 ? r(core[core.length - 1], core[core.length - 2], n.appB) : [];
  let E = [...o.slice().reverse(), ...core.map(w => ({
    x: w.x,
    y: w.y,
    z: w.z
  })), ...a];
  let c = o.length;
  let s = [0];
  for (let w = 1; w < E.length; w++) {
    s.push(s[w - 1] + Math.hypot(E[w].x - E[w - 1].x, E[w].z - E[w - 1].z));
  }
  let f = s[c];
  for (let w = 0; w < s.length; w++) {
    s[w] -= f;
  }
  let L = s[c + core.length - 1];
  let d2 = E.map((w, S) => {
    let A = E[Math.max(0, S - 1)];
    let b = E[Math.min(E.length - 1, S + 1)];
    let E2 = Math.hypot(b.x - A.x, b.z - A.z) || 1;
    return [(b.x - A.x) / E2, (b.z - A.z) / E2];
  });
  let p = w => {
    let S = 0;
    let A = E.length - 1;
    if (w <= s[0]) {
      return [0, 0];
    }
    if (w >= s[A]) {
      return [A - 1, 1];
    }
    while (A - S > 1) {
      let b = S + A >> 1;
      if (s[b] <= w) {
        S = b;
      } else {
        A = b;
      }
    }
    return [S, (w - s[S]) / (s[S + 1] - s[S] || 1)];
  };
  let at = w => {
    let [S, A] = p(w);
    let b = E[S];
    let E2 = E[S + 1];
    let R = d2[S];
    let C = d2[S + 1];
    let tx = R[0] + (C[0] - R[0]) * A;
    let tz = R[1] + (C[1] - R[1]) * A;
    let z = Math.hypot(tx, tz) || 1;
    tx /= z;
    tz /= z;
    let L = w < s[0] ? w - s[0] : w > s[E.length - 1] ? w - s[E.length - 1] : 0;
    return {
      x: b.x + (E2.x - b.x) * A + tx * L,
      y: b.y + (E2.y - b.y) * A,
      z: b.z + (E2.z - b.z) * A + tz * L,
      tx,
      tz
    };
  };
  let world = (w, S) => {
    let A = at(w);
    return [A.x - A.tz * S, A.z + A.tx * S];
  };
  let x = pd.Wp + 50;
  let y = 10;
  let byKey = new Map();
  for (let w = 0; w < E.length - 1; w++) {
    let S = Math.min(E[w].x, E[w + 1].x) - x;
    let A = Math.max(E[w].x, E[w + 1].x) + x;
    let b = Math.min(E[w].z, E[w + 1].z) - x;
    let E2 = Math.max(E[w].z, E[w + 1].z) + x;
    for (let R = Math.floor(S / y); R <= Math.floor(A / y); R++) {
      for (let C = Math.floor(b / y); C <= Math.floor(E2 / y); C++) {
        let P = R * 100003 + C;
        let I = byKey.get(P);
        if (!I) {
          byKey.set(P, I = []);
        }
        I.push(w);
      }
    }
  }
  let toSV = (w, S) => {
    let A = byKey.get(Math.floor(w / y) * 100003 + Math.floor(S / y));
    if (!A) {
      return null;
    }
    let b = null;
    let E2 = Infinity;
    for (let R of A) {
      let C = E[R];
      let P = E[R + 1];
      let I = P.x - C.x;
      let z = P.z - C.z;
      let L = I * I + z * z || 1;
      let k = ((w - C.x) * I + (S - C.z) * z) / L;
      if ((R !== 0 || !(k < 0)) && (R !== E.length - 2 || !(k > 1))) {
        k = Math.max(0, Math.min(1, k));
      }
      let Z = C.x + I * k;
      let O = C.z + z * k;
      let U = (w - Z) ** 2 + (S - O) ** 2;
      if (U < E2) {
        E2 = U;
        let X = Math.sqrt(L);
        b = {
          s: s[R] + k * X,
          v: (-(w - C.x) * z + (S - C.z) * I) / X
        };
      }
    }
    return b;
  };
  let rail = w => at(w).y;
  n._fr = {
    E,
    s,
    L,
    sMin: s[0],
    sMax: s[E.length - 1],
    at,
    world,
    toSV,
    rail,
    d,
    pd
  };
  return n._fr;
}

// 段差ができるのは「壁の線」と「溝の両側の線（v=±Wp, u<0）」だけで、どちらも格子の線の上にある → 壁・翼壁がぴったりふさぐ
//   ・覆いの上は、天井＋0.4 m より下がらない
//   ・壁の手前（u<0）は、壁の幅の中（線路の通る溝）はそのまま。溝の外は壁の高さから手前へ斜面で下げる（溝との段差は翼壁でふさぐ：tunnelMesh）
//   ・壁の線（u=0）の奥は、壁の幅（±Wp）の中の地面をちょうど Ht の高さにそろえる（低ければ盛り、高ければ削る）。そこから奥・横へは斜面でもとの地面につなぐ
// 坑門のまわりの地形を、坑門の向きの 2 m の格子で張り直す。すき間ができないよう、地面のほうを壁に合わせて作る：
function carveSpecs(soup, specs, prm) {
  let K = specs.core;
  if (K.length < 2) {
    return soup;
  }
  let s = tunnelFrame(specs, prm);
  let {
    d,
    L
  } = s;
  let {
    Ht,
    Wp: F
  } = s.pd;
  let cell = PORTAL.cell;
  let h = 30;
  let f = 28;
  let u = 45;
  let y = K[0].y;
  let e = K[K.length - 1].y;
  let openA = specs.openA;
  let openB = specs.openB;
  let x = false;
  let y2 = false;
  let idx = new TerrainIndex(soup, 8);
  let pos = soup.pos;
  let col = soup.col;
  let T = pos.length / 9;
  let S = d.crown + 1;
  let inChan = (F2, u) => Math.abs(u) < F && (openA && F2 < 0 || openB && F2 > L);
  let b = prm.surface === "ballast" ? 0.6 : -0.25;
  let chanCap = q => {
    let Y = q < 0 ? -q : q - L;
    return s.rail(q) + b + Math.max(0, Y - 10) * 0.4;
  };
  let R = (q, Y, ht) => {
    if (ht <= 0.000001) {
      return Math.min(q, Y);
    }
    let At = Math.max(ht - Math.abs(q - Y), 0) / ht;
    return Math.min(q, Y) - At * At * ht * 0.25;
  };
  let C = (q, Y, ht) => -R(-q, -Y, ht);
  let P = (q, Y) => Math.min(PORTAL.round, (Math.abs(q) + Y) * 0.5);
  let I = (u, lat, H, At, Mt) => {
    let Ct = u >= 0 ? H - Math.max(0, u - PORTAL.fill) / PORTAL.sb - lat / PORTAL.sl : H - -u / PORTAL.sf - lat / PORTAL.sl;
    let cut = H + Math.abs(u) / PORTAL.se + lat / PORTAL.se;
    let t = P(u, lat);
    return R(C(At, Ct, t), cut, t);
  };
  let z = (q, Y, ht) => {
    let At = Math.abs(Y);
    let Mt = Math.max(0, At - F);
    if (At > F + u) {
      return null;
    }
    if (q < 0) {
      if (!openA || q < -f || x) {
        return null;
      } else {
        return I(q, Mt, y + Ht, ht);
      }
    }
    if (q > L) {
      if (!openB || q > L + f || y2) {
        return null;
      } else {
        return I(L - q, Mt, e + Ht, ht);
      }
    }
    let Ct = ht;
    let ot = openA && !x ? q : Infinity;
    let J = openB && !y2 ? L - q : Infinity;
    if (Math.min(ot, J) < h) {
      Ct = ot <= J ? I(ot, Mt, y + Ht, ht) : I(J, Mt, e + Ht, ht);
    }
    if (ht < s.rail(q) - 1) {
      if (Ct === ht) {
        return null;
      } else {
        return Ct;
      }
    }
    let ct = s.rail(q) + S - Mt / PORTAL.sl;
    return C(Ct, ct, Math.min(PORTAL.round, Mt * 0.5 + Math.max(0, Math.min(ot, J)) * 0.5));
  };
  let L2 = Infinity;
  let LF = -Infinity;
  let N = Infinity;
  let Z = -Infinity;
  for (let q of s.E) {
    L2 = Math.min(L2, q.x);
    LF = Math.max(LF, q.x);
    N = Math.min(N, q.z);
    Z = Math.max(Z, q.z);
  }
  let O = F + u + 5;
  L2 -= O;
  LF += O;
  N -= O;
  Z += O;
  let U = [...TUNNEL_COLS(), COL_BALLAST, COL_ASPHALT, COL_SHOULDER, COL_LINE, COL_CENTER, COL_GRAVEL, COL_GRAVEL_S, COL_DECK, COL_PIER];
  let isStruct = q => U.some(Y => Y[0] === q[0] && Y[1] === q[1] && Y[2] === q[2]);
  let remove = new Uint8Array(T);
  let V = [];
  let j = [];
  let at = q => {
    let Y = [0, 1, 2].map(Ft => [pos[q + Ft * 3], pos[q + Ft * 3 + 1], pos[q + Ft * 3 + 2]]);
    let ht = Y.map(Ft => s.toSV(Ft[0], Ft[2]));
    if (ht.some(Ft => !Ft)) {
      return null;
    }
    let At = (ht[0].s + ht[1].s + ht[2].s) / 3;
    let Mt;
    let Ct;
    if (openA && At < h && At > -f) {
      Mt = s.rail(0);
      Ct = 0;
    } else if (openB && At > L - h && At < L + f) {
      Mt = s.rail(L);
      Ct = L;
    } else {
      return null;
    }
    let ot = Mt - 0.5;
    let J = Mt + Ht + 0.3;
    let ct = ht.map((Ft, he) => [Ft.v, Y[he][1]]);
    let vt = Math.min(...ct.map(Ft => Ft[0]));
    let Nt = Math.max(...ct.map(Ft => Ft[0]));
    let zt = Math.min(...ct.map(Ft => Ft[1]));
    let Yt = Math.max(...ct.map(Ft => Ft[1]));
    if (Nt <= -F || vt >= F || Yt <= ot || zt >= J) {
      return null;
    }
    let Jt = (ct[1][0] - ct[0][0]) * (ct[2][1] - ct[0][1]) - (ct[2][0] - ct[0][0]) * (ct[1][1] - ct[0][1]);
    if (Math.abs(Jt) < 0.001) {
      return null;
    }
    let ae = (Ft, fill) => {
      let ke = [];
      for (let ce = 0; ce < Ft.length; ce++) {
        let F = Ft[ce];
        let Sn = Ft[(ce + 1) % Ft.length];
        let u = fill(F);
        let it = fill(Sn);
        if (u >= 0) {
          ke.push(F);
        }
        if (u >= 0 != it >= 0) {
          let yt = u / (u - it);
          ke.push({
            v: F.v + (Sn.v - F.v) * yt,
            y: F.y + (Sn.y - F.y) * yt,
            w: F.w.map((It, Rt) => It + (Sn.w[Rt] - It) * yt)
          });
        }
      }
      return ke;
    };
    // 溝の中（壁の手前、翼壁の間）は、線路の床の高さより上に土を残さない（前に作った単線の坑門の盛り土など）。壁から離れると少しずつゆるめる
    let rt = ct.map((u, v) => ({
      v: u[0],
      y: u[1],
      w: [v === 0 ? 1 : 0, v === 1 ? 1 : 0, v === 2 ? 1 : 0]
    }));
    let Vt = [[Ft => -F - Ft.v], [Ft => Ft.v - F], [Ft => Ft.v + F, F2 => F - F2.v, Ft => Ft.y - J], [Ft => Ft.v + F, Ft => F - Ft.v, F => ot - F.y]];
    let Et = [col[q], col[q + 1], col[q + 2]];
    let Pt = [soup.nor[q], soup.nor[q + 1], soup.nor[q + 2]];
    let Ht2 = [];
    let jt = Ft => [0, 1, 2].map(he => Ft.w[0] * Y[0][he] + Ft.w[1] * Y[1][he] + Ft.w[2] * Y[2][he]);
    for (let Ft of Vt) {
      let he = rt;
      for (let ce of Ft) {
        he = ae(he, ce);
        if (he.length < 3) {
          break;
        }
      }
      if (he.length < 3) {
        continue;
      }
      let ke = he.map(jt);
      for (let ce = 1; ce + 1 < ke.length; ce++) {
        Ht2.push([ke[0], ke[ce], ke[ce + 1], Et, Pt]);
      }
    }
    return Ht2;
  };
  for (let t = 0; t < T; t++) {
    let o = t * 9;
    if (isStruct([col[o], col[o + 1], col[o + 2]])) {
      continue;
    }
    let ht = Math.min(pos[o], pos[o + 3], pos[o + 6]);
    let At = Math.max(pos[o], pos[o + 3], pos[o + 6]);
    let Mt = Math.min(pos[o + 2], pos[o + 5], pos[o + 8]);
    let Ct = Math.max(pos[o + 2], pos[o + 5], pos[o + 8]);
    if (At < L2 || ht > LF || Ct < N || Mt > Z) {
      continue;
    }
    let ot = pos[o + 3] - pos[o];
    let J = pos[o + 4] - pos[o + 1];
    let ct = pos[o + 5] - pos[o + 2];
    let vt = pos[o + 6] - pos[o];
    let Nt = pos[o + 7] - pos[o + 1];
    let zt = pos[o + 8] - pos[o + 2];
    let Yt = J * zt - ct * Nt;
    let Jt = ct * vt - ot * zt;
    let ae = ot * Nt - J * vt;
    if (Math.abs(Jt) / (Math.hypot(Yt, Jt, ae) || 1) >= 0.3 || !at(o)) {
      continue;
    }
    let Vt = s.toSV((pos[o] + pos[o + 3] + pos[o + 6]) / 3, (pos[o + 2] + pos[o + 5] + pos[o + 8]) / 3);
    if (Vt && Vt.s < L / 2) {
      x = true;
    } else {
      y2 = true;
    }
  }
  for (let f = 0; f < T; f++) {
    let Y = f * 9;
    let ht = isStruct([col[Y], col[Y + 1], col[Y + 2]]);
    let cu = Math.min(pos[Y], pos[Y + 3], pos[Y + 6]);
    let cu2 = Math.max(pos[Y], pos[Y + 3], pos[Y + 6]);
    let Ct = Math.min(pos[Y + 2], pos[Y + 5], pos[Y + 8]);
    let ot = Math.max(pos[Y + 2], pos[Y + 5], pos[Y + 8]);
    if (cu2 < L2 || cu > LF || ot < N || Ct > Z) {
      continue;
    }
    if (!ht) {
      let Nt = pos[Y + 3] - pos[Y];
      let zt = pos[Y + 4] - pos[Y + 1];
      let Yt = pos[Y + 5] - pos[Y + 2];
      let Jt = pos[Y + 6] - pos[Y];
      let ae = pos[Y + 7] - pos[Y + 1];
      let rt = pos[Y + 8] - pos[Y + 2];
      let Vt = zt * rt - Yt * ae;
      let cv = Yt * Jt - Nt * rt;
      let Pt = Nt * ae - zt * Jt;
      let Ht = Math.hypot(Vt, cv, Pt) || 1;
      if (Math.abs(cv) / Ht < 0.3) {
        let jt = at(Y);
        if (jt) {
          remove[f] = 1;
          j.push(...jt);
        }
        continue;
      }
    }
    let len = Math.max(Math.hypot(pos[Y + 3] - pos[Y], pos[Y + 5] - pos[Y + 2]), Math.hypot(pos[Y + 6] - pos[Y], pos[Y + 8] - pos[Y + 2]), Math.hypot(pos[Y + 6] - pos[Y + 3], pos[Y + 8] - pos[Y + 5]));
    let m = Math.min(48, Math.max(2, Math.ceil(len / 1)));
    let hit = false;
    for (let i = 0; i <= m && !hit; i++) {
      for (let j = 0; j <= m - i; j++) {
        let a = i / m;
        let b = j / m;
        let c = 1 - a - b;
        let x = pos[Y] * a + pos[Y + 3] * b + pos[Y + 6] * c;
        let y = pos[Y + 1] * a + pos[Y + 4] * b + pos[Y + 7] * c;
        let z2 = pos[Y + 2] * a + pos[Y + 5] * b + pos[Y + 8] * c;
        let F = s.toSV(x, z2);
        if (!F) {
          continue;
        }
        if (inChan(F.s, F.v)) {
          if (!ht && y > chanCap(F.s) + 0.05) {
            hit = true;
            break;
          }
          continue;
        }
        if (ht && F.s >= -0.5 && F.s <= L + 0.5 && Math.abs(F.v) < d.A + d.th && y < s.rail(F.s) + 1) {
          continue;
        }
        let y2 = z(F.s, F.v, y);
        if (y2 !== null && Math.abs(y2 - y) > 0.05) {
          hit = true;
          break;
        }
      }
    }
    if (hit) {
      remove[f] = 1;
      V.push(f);
    }
  }
  if (!V.length && !j.length) {
    return soup;
  }
  let vkey = (x, y, z) => `${Math.round(x * 1000)},${Math.round(y * 1000)},${Math.round(z * 1000)}`;
  let keptKeys = new Set();
  {
    let an = analyzeTerrain(soup);
    for (let t = 0; t < T; t++) {
      if (!remove[t] && an.comp[t] === an.ground) {
        for (let k = 0; k < 3; k++) {
          let o = t * 9 + k * 3;
          keptKeys.add(vkey(pos[o], pos[o + 1], pos[o + 2]));
        }
      }
    }
  }
  let out = new Out();
  let f2 = (W, u) => {
    let [x, z] = s.world(W, u);
    let y = idx.height(x, z, null);
    if (y === null) {
      return s.rail(W);
    } else {
      return y;
    }
  };
  // 土の色：外した三角形でいちばん多い自然の色
  let cnt = new Map();
  for (let t of V) {
    let c = [col[t * 9], col[t * 9 + 1], col[t * 9 + 2]];
    if (!isStruct(c)) {
      cnt.set(c.join(","), (cnt.get(c.join(",")) || 0) + 1);
    }
  }
  let earth = [77, 77, 62];
  let bn = 0;
  for (let [k, n] of cnt) {
    if (n > bn) {
      bn = n;
      earth = k.split(",").map(Number);
    }
  }
  for (let [q, Y, ht, At, Mt] of j) {
    out.triN(q, Y, ht, At, Mt);
  }
  // 外した三角形を細かく塗りつぶして、かかる格子を全部拾う（細長い三角形でも穴が開かないように）
  let cells = new Map();
  for (let t of V) {
    let Y = t * 9;
    let len = Math.max(Math.hypot(pos[Y + 3] - pos[Y], pos[Y + 5] - pos[Y + 2]), Math.hypot(pos[Y + 6] - pos[Y], pos[Y + 8] - pos[Y + 2]), Math.hypot(pos[Y + 6] - pos[Y + 3], pos[Y + 8] - pos[Y + 5]));
    let m = Math.max(1, Math.ceil(len / 0.5));
    for (let i = 0; i <= m; i++) {
      for (let j = 0; j <= m - i; j++) {
        let a = i / m;
        let b = j / m;
        let c = 1 - a - b;
        let u = s.toSV(pos[Y] * a + pos[Y + 3] * b + pos[Y + 6] * c, pos[Y + 2] * a + pos[Y + 5] * b + pos[Y + 8] * c);
        if (!u) {
          continue;
        }
        let key = Math.floor(u.s / cell) + "," + Math.floor(u.v / cell);
        if (!cells.has(key)) {
          cells.set(key, t);
        }
      }
    }
  }
  let seed = (q, Y, ht) => {
    let [At, Mt] = s.world(q, Y);
    let Ct = f2(q, Y);
    let ot;
    if (ht) {
      ot = Math.min(Ct, chanCap(Math.abs(q) < 0.000001 ? -0.001 : Math.abs(q - L) < 0.000001 ? L + 0.001 : q));
    } else {
      let J = z(q, Y, Ct);
      ot = J === null ? Ct : J;
    }
    return [At, ot, Mt];
  };
  let seed2 = null;
  for (let [key, t] of cells) {
    let [iu, iv] = key.split(",").map(Number);
    let Mt = iu * cell;
    let u = iv * cell;
    let ot = Mt + cell;
    let J = u + cell;
    let chan = inChan(Mt + cell / 2, u + cell / 2);
    let c = [col[t * 9], col[t * 9 + 1], col[t * 9 + 2]];
    if (!chan && isStruct(c)) {
      c = earth;
    }
    let p = seed(Mt, u, chan);
    let zt = seed(ot, u, chan);
    let Yt = seed(ot, J, chan);
    let Jt = seed(Mt, J, chan);
    out.tri(p, zt, Yt, c, c, c);
    out.tri(p, Yt, Jt, c, c, c);
    seed2 ||= {
      p,
      c
    };
  }
  for (let [x, z] of cells) {
    let [ht, At] = x.split(",").map(Number);
    let Mt = ht * cell;
    let Ct = At * cell;
    if (inChan(Mt + cell / 2, Ct + cell / 2)) {
      for (let [x, chan] of [[Ct + cell, 1], [Ct, -1]]) {
        if (Math.abs(Math.abs(x) - F) > 0.000001 || Math.sign(x) !== chan) {
          continue;
        }
        let ct = seed(Mt, x, true);
        let vt = seed(Mt + cell, x, true);
        let Nt = seed(Mt, x, false);
        let zt = seed(Mt + cell, x, false);
        if (Math.max(Nt[1] - ct[1], zt[1] - vt[1]) < 0.01) {
          continue;
        }
        let Yt = x + chan * 0.25;
        let [Jt, ae] = s.world(Mt, Yt);
        let [rt, Vt] = s.world(Mt + cell, Yt);
        let Et = [Jt, Math.min(ct[1], Nt[1]) - 0.05, ae];
        let Pt = [rt, Math.min(vt[1], zt[1]) - 0.05, Vt];
        let Ht = [rt, Math.max(vt[1], zt[1]), Vt];
        let jt = [Jt, Math.max(ct[1], Nt[1]), ae];
        let Ft = s.at(Mt + cell / 2);
        let he = [Ft.tz * chan, 0, -Ft.tx * chan];
        for (let ke of [he, he.map(ce => -ce)]) {
          out.triN(Et, Pt, Ht, earth, ke);
          out.triN(Et, Ht, jt, earth, ke);
        }
      }
    }
  }
  // 別の塊のままだと、あとで隣に道路・線路を引いたときに「岩」とみなされて丸ごと消えてしまう
  // 張り直した格子を、まわりの地面と同じ塊にする（細い三角形で、外した三角形の角＝残した地面の点とつなぐ）。
  let anc = null;
  for (let t0 of V) {
    for (let k = 0; k < 3 && !anc; k++) {
      let o = t0 * 9 + k * 3;
      if (keptKeys.has(vkey(pos[o], pos[o + 1], pos[o + 2]))) {
        anc = [pos[o], pos[o + 1], pos[o + 2]];
      }
    }
    if (anc) {
      break;
    }
  }
  if (anc && seed2) {
    out.tri(seed2.p, anc, [anc[0] + 0.002, anc[1], anc[2] + 0.002], seed2.c, seed2.c, seed2.c);
  }
  let keep = [];
  for (let t = 0; t < T; t++) {
    if (!remove[t]) {
      keep.push(t);
    }
  }
  let E = out.soup();
  let K2 = keep.length * 9;
  let P2 = new Float32Array(K2 + E.pos.length);
  let C2 = new Uint8Array(K2 + E.pos.length);
  let N2 = new Float32Array(K2 + E.pos.length);
  keep.forEach((t, i) => {
    P2.set(pos.subarray(t * 9, t * 9 + 9), i * 9);
    C2.set(col.subarray(t * 9, t * 9 + 9), i * 9);
    N2.set(soup.nor.subarray(t * 9, t * 9 + 9), i * 9);
  });
  P2.set(E.pos, K2);
  C2.set(E.col, K2);
  N2.set(E.nor, K2);
  return {
    pos: P2,
    col: C2,
    nor: N2
  };
}

function tunnelMesh(out, sp, prm, tIdx = null) {
  let T = TUNNEL;
  let {
    half,
    A,
    rise,
    hw,
    th
  } = tunnelDims(prm, sp.extra);
  let openA = sp.openA;
  let openB = sp.openB;
  let K = sp.core;
  // 断面（内側）：左の床の端 → 左の壁 → アーチ → 右の壁 → 右の床の端。w は左が +
  let prof = [[A, 0], [A, hw]];
  let NA = 10;
  for (let k = 1; k < NA; k++) {
    let ang = Math.PI * k / NA;
    prof.push([A * Math.cos(ang), hw + rise * Math.sin(ang)]);
  }
  prof.push([-A, hw], [-A, 0]);
  // 中心線の点（入口は覆いのぶん外へ延ばす）
  let C = [];
  let grade = (p, q) => (q.y - p.y) / Math.max(0.000001, Math.hypot(q.x - p.x, q.z - p.z));
  if (openA && K.length > 1) {
    let p = K[0];
    C.push({
      ...p,
      x: p.x - p.tx * T.hood,
      z: p.z - p.tz * T.hood,
      y: p.y - grade(K[0], K[1]) * T.hood,
      hood: true
    });
  }
  for (let p of K) {
    C.push(p);
  }
  if (openB && K.length > 1) {
    let p = K[K.length - 1];
    C.push({
      ...p,
      x: p.x + p.tx * T.hood,
      z: p.z + p.tz * T.hood,
      y: p.y + grade(K[K.length - 2], p) * T.hood,
      hood: true
    });
  }
  let W = (c, w, y, out = 0) => {
    let lx = -c.tz;
    let lz = c.tx;
    return [c.x + lx * w, c.y + y, c.z + lz * w];
  };
  let ring = (c, scale) => prof.map(([w, y]) => {
    if (!scale) {
      return W(c, w, y);
    }
    let k = (Math.hypot(w, y - hw) + th) / Math.max(0.000001, Math.hypot(w, y - hw));
    if (y <= hw) {
      return W(c, w + Math.sign(w) * th, y);
    } else {
      return W(c, w * k, hw + (y - hw) * k);
    }
  });
  let lamps = [];
  let acc = 0;
  for (let k = 0; k < C.length - 1; k++) {
    let c0 = C[k];
    let c1 = C[k + 1];
    let R0 = ring(c0);
    let R1 = ring(c1);
    for (let j = 0; j < prof.length - 1; j++) {
      let mid = [(prof[j][0] + prof[j + 1][0]) / 2, (prof[j][1] + prof[j + 1][1]) / 2];
      let cx = (c0.x + c1.x) / 2;
      let Z = (c0.z + c1.z) / 2;
      let lx = -c0.tz;
      let lz = c0.tx;
      // 内向き（おおよそ中心へ）
      let nIn = [-(lx * mid[0]), -(mid[1] - hw * 0.6), -(lz * mid[0])];
      let col = mid[1] < 1.2 ? T.colLow : T.colIn;
      out.quadN(R0[j], R1[j], R1[j + 1], R0[j + 1], col, nIn);
    }
    // 路面：道は舗装＋端の白線、線路は道床の色。壁ぎわに一段高い監査路
    let surf = prm.surface === "ballast" ? COL_BALLAST : prm.surface === "gravel" ? COL_GRAVEL : COL_ASPHALT;
    let walk = 0.8;
    let strip = (w0, w1, y, col) => out.quadN(W(c0, w0, y), W(c1, w0, y), W(c1, w1, y), W(c0, w1, y), col, [0, 1, 0]);
    strip(A - walk, -(A - walk), 0.02, surf);
    for (let sg of [1, -1]) {
      strip(sg * A, sg * (A - walk), 0.25, T.colWalk);
      out.quadN(W(c0, sg * (A - walk), 0.02), W(c1, sg * (A - walk), 0.02), W(c1, sg * (A - walk), 0.25), W(c0, sg * (A - walk), 0.25), T.colWalk, [-c0.tz * -sg, 0, c0.tx * -sg]);
      if (!sp.extra && prm.lines && prm.lines !== "none") {
        strip(sg * (prm.lane / 2), sg * (prm.lane / 2 - 0.15), 0.035, COL_LINE);
      }
    }
    if (!sp.extra && prm.lines === "std" && prm.lanes >= 2) {
      strip(0.08, -0.08, 0.035, COL_CENTER);
    }
    // 照明：両側の壁に 12 m ごと
    let seg = Math.hypot(c1.x - c0.x, c1.z - c0.z);
    acc += seg;
    if (!c0.hood && !c1.hood && acc >= 12) {
      acc = 0;
      lamps.push(c1);
    }
    {
      // 覆いの外側（埋まっていない所はコンクリのふたとして見える）
      // 入口の覆い：外側の面
      let O0 = ring(c0, true);
      let O1 = ring(c1, true);
      for (let j = 0; j < prof.length - 1; j++) {
        let mid = [(prof[j][0] + prof[j + 1][0]) / 2, (prof[j][1] + prof[j + 1][1]) / 2];
        out.quadN(O0[j], O1[j], O1[j + 1], O0[j + 1], T.colFace, [-c0.tz * mid[0], mid[1] - hw * 0.6, c0.tx * mid[0]]);
      }
    }
  }
  for (let c of lamps) {
    for (let sg of [1, -1]) {
      let lx = -c.tz;
      let lz = c.tx;
      let p = W(c, sg * (A - 0.06), hw - 0.2);
      out.box(p, [c.tx, 0, c.tz], [0, 1, 0], [lx, 0, lz], 0.6, 0.08, 0.06, T.colLamp);
    }
  }
  //   壁の上の辺は地面より 0.3 m 高い笠木。壁の両端から手前へ、線路の溝と外の盛り土の段差をふさぐ翼壁（三角形）を付ける
  // 入口：覆いの端の面と、坑門の壁。壁はシンプルな長方形（幅 ±Wp、上の辺は水平）。裏の地面は carveSpecs が壁の高さ Ht にそろえてある
  let v = tunnelFrame(sp, prm);
  let portal = (cEnd, cBase, dir) => {
    let cBase2 = (ring, cEnd, O) => {
      let ft = dir < 0 ? -ring : v.L + ring;
      let [nt, xt] = v.world(ft, cEnd);
      return [nt, cBase.y + O, xt];
    };
    let I = ring(cEnd);
    let O = ring(cEnd, true);
    let n = [cEnd.tx * dir, 0, cEnd.tz * dir];
    for (let j = 0; j < prof.length - 1; j++) {
      out.quadN(I[j], O[j], O[j + 1], I[j + 1], T.colRing, n);
    }
    let crown = hw + rise + th;
    let {
      Ht,
      Wp
    } = portalDims({
      A,
      th,
      crown
    });
    let AT = A + th;
    let y0 = -1.5;
    let top = Ht + 0.3;
    let off = dir * 0.25;
    let base = {
      ...cBase,
      x: cBase.x + cBase.tx * off,
      z: cBase.z + cBase.tz * off
    };
    let nb = [cBase.tx * dir, 0, cBase.tz * dir];
    let Pb = (w, y, o) => W({
      ...base,
      x: base.x - cBase.tx * dir * o,
      z: base.z - cBase.tz * dir * o
    }, w, y);
    let P = (w, y) => Pb(w, y, 0);
    let j = prof.map(([et, tt]) => {
      if (tt <= hw) {
        return [et + Math.sign(et) * th, tt];
      }
      let lt = (Math.hypot(et, tt - hw) + th) / Math.max(0.000001, Math.hypot(et, tt - hw));
      return [et * lt, hw + (tt - hw) * lt];
    }).filter(([et, tt]) => tt >= hw - 0.000001).sort((et, tt) => et[0] - tt[0]);
    let at = w => {
      if (Math.abs(w) >= AT - 0.000001) {
        return hw;
      }
      for (let tt = 0; tt < j.length - 1; tt++) {
        let [lt, AT] = j[tt];
        let [nt, xt] = j[tt + 1];
        if (w >= lt - 1e-9 && w <= nt + 1e-9) {
          return AT + (xt - AT) * ((w - lt) / (nt - lt || 1));
        }
      }
      return hw;
    };
    let cols = [-Wp, ...j.map(et => et[0]), Wp].sort((p, q) => p - q).filter((et, tt, lt) => tt === 0 || et - lt[tt - 1] > 0.0001);
    for (let q = 0; q < cols.length - 1; q++) {
      let wa = cols[q];
      let yOpen = cols[q + 1];
      let ft = Math.abs((wa + yOpen) / 2) > AT;
      let P2 = ft ? y0 : at(wa);
      let wb = ft ? y0 : at(yOpen);
      out.quadN(P(wa, P2), P(yOpen, wb), P(yOpen, top), P(wa, top), T.colFace, nb);
    }
    // 笠木の上
    out.quadN(Pb(-Wp, top, -0.05), Pb(Wp, top, -0.05), Pb(Wp, top, 0.65), Pb(-Wp, top, 0.65), T.colCap, [0, 1, 0]);
    // 笠木の前
    out.quadN(Pb(-Wp, top, -0.05), Pb(Wp, top, -0.05), Pb(Wp, top - 0.3, -0.05), Pb(-Wp, top - 0.3, -0.05), T.colCap, nb);
    // 笠木の裏（地面まで）
    out.quadN(Pb(-Wp, top, 0.65), Pb(Wp, top, 0.65), Pb(Wp, Ht - 0.3, 0.65), Pb(-Wp, Ht - 0.3, 0.65), T.colCap, nb.map(x => -x));
    {
      let Wp = A + th;
      let ys = -0.3;
      let yb = -1.8;
      let u0 = -6;
      let u1 = 4;
      let up = [0, 1, 0];
      let pt = (gt, mt, St) => {
        let Tt = dir < 0 ? gt : v.L - gt;
        let [Bt, Gt] = v.world(Tt, mt);
        return [Bt, v.rail(Tt) + St, Gt];
      };
      for (let A = u0; A < u1; A += PORTAL.cell) {
        let A2 = Math.min(u1, A + PORTAL.cell);
        out.quadN(pt(A, -Wp, ys), pt(A, Wp, ys), pt(A2, Wp, ys), pt(A2, -Wp, ys), T.colLow, up);
      }
      {
        // 先の小口
        let gt = pt(u0, 0, 0);
        let mt = pt(u0 + 1, 0, 0);
        let fw = [mt[0] - gt[0], 0, mt[2] - gt[2]];
        out.quadN(pt(u0, -Wp, yb), pt(u0, Wp, yb), pt(u0, Wp, ys), pt(u0, -Wp, ys), T.colLow, fw.map(Tt => -Tt));
      }
      for (let sg of [1, -1]) {
        for (let u02 = u0; u02 < 0; u02 += PORTAL.cell) {
          let St = Math.min(0, u02 + PORTAL.cell);
          let Tt = pt(u02, sg * Wp, 0);
          let Bt = pt(u02, sg * (Wp + 1), 0);
          out.quadN(pt(u02, sg * Wp, yb), pt(St, sg * Wp, yb), pt(St, sg * Wp, ys), pt(u02, sg * Wp, ys), T.colLow, [Bt[0] - Tt[0], 0, Bt[2] - Tt[2]]);
        }
      }
    }
    // 翼壁：壁の端（w=±Wp）から手前へ。格子の点ごとに、溝の側と外の側の地面の高さを測ってその間をふさぐ
    if (tIdx) {
      for (let sg of [1, -1]) {
        let at = (gt, mt) => {
          let z = cBase2(gt, mt, 0);
          let y = tIdx.height(z[0], z[2], null);
          if (y === null) {
            return null;
          } else {
            return y - cBase.y;
          }
        };
        let pt = (u, w, y) => cBase2(u, w, y);
        let rows = [];
        for (let u = 0; u <= PORTAL.wing + 0.000001; u += PORTAL.cell) {
          let inn = at(u + 0.02, sg * (Wp - 0.05));
          let outr = at(u + 0.02, sg * (Wp + 0.05));
          if (inn === null || outr === null || (rows.push({
            u,
            lo: Math.min(inn, u === 0 ? y0 : inn) - 0.3,
            hi: u === 0 ? top : outr + 0.3,
            gap: outr - inn
          }), u > 0 && outr - inn < 0.15)) {
            break;
          }
        }
        let nt = gt => {
          let mt = pt(gt, sg * Wp, 0);
          let St = pt(gt, sg * (Wp - 1), 0);
          return [St[0] - mt[0], 0, St[2] - mt[2]];
        };
        let w0 = sg * Wp;
        let w1 = sg * (Wp + 0.5);
        for (let q = 0; q < rows.length - 1; q++) {
          let r0 = rows[q];
          let r1 = rows[q + 1];
          let h1 = Math.max(r1.hi, r1.lo);
          let nIn = nt(r0.u);
          // 溝の側の面
          out.quadN(pt(r0.u, w0, r0.lo), pt(r1.u, w0, r1.lo), pt(r1.u, w0, h1), pt(r0.u, w0, r0.hi), T.colFace, nIn);
          // 上
          out.quadN(pt(r0.u, w0, r0.hi), pt(r1.u, w0, h1), pt(r1.u, w1, h1), pt(r0.u, w1, r0.hi), T.colCap, [0, 1, 0]);
          // 外の側（盛り土から出ている分）
          out.quadN(pt(r0.u, w1, r0.hi), pt(r1.u, w1, h1), pt(r1.u, w1, h1 - 0.6), pt(r0.u, w1, r0.hi - 0.6), T.colCap, nIn.map(x => -x));
        }
        // 先の小口
        if (rows.length > 1) {
          let e = rows[rows.length - 1];
          let h = Math.max(e.hi, e.lo);
          let St = pt(e.u, 0, 0);
          let Tt = pt(e.u - 1, 0, 0);
          out.quadN(pt(e.u, w0, e.lo), pt(e.u, w1, e.lo), pt(e.u, w1, h), pt(e.u, w0, h), T.colCap, [St[0] - Tt[0], 0, St[2] - Tt[2]]);
        }
      }
    }
  };
  if (openA) {
    portal(C[0], C[1], -1);
  }
  if (openB) {
    portal(C[C.length - 1], C[C.length - 2], 1);
  }
}

// 新しい高架の路面の上にかかる、既存のガードレール（支柱・ビーム）を撤去する（分岐・合流で道をふさがないように）
function removeGuardsOn(soup, samples, h, a, b, prm) {
  let W = prm.lane / 2 + prm.shoulder + 0.5 + 0.35;
  let p = soup.pos;
  let c = soup.col;
  let T = p.length / 9;
  let isG = o => colIs(c, o, COL_SHADOW) || c[o] === COL_RAIL[0] && c[o + 1] === COL_RAIL[1] && c[o + 2] === COL_RAIL[2] || c[o] === COL_POST[0] && c[o + 1] === COL_POST[1] && c[o + 2] === COL_POST[2];
  let drop = new Uint8Array(T);
  let nd = 0;
  for (let t = 0; t < T; t++) {
    let o = t * 9;
    if (!isG(o)) {
      continue;
    }
    let x = (p[o] + p[o + 3] + p[o + 6]) / 3;
    let y = (p[o + 1] + p[o + 4] + p[o + 7]) / 3;
    let z = (p[o + 2] + p[o + 5] + p[o + 8]) / 3;
    for (let i = a; i < b; i++) {
      let s0 = samples[i];
      let s1 = samples[i + 1];
      let vx = s1.x - s0.x;
      let vz = s1.z - s0.z;
      let l2 = vx * vx + vz * vz || 1;
      let u = ((x - s0.x) * vx + (z - s0.z) * vz) / l2;
      if (u < 0 || u > 1) {
        continue;
      }
      let cx = s0.x + vx * u;
      let cz = s0.z + vz * u;
      let hh = h[i] + (h[i + 1] - h[i]) * u;
      if (Math.hypot(x - cx, z - cz) < W && y > hh - 0.5 && y < hh + 2) {
        drop[t] = 1;
        nd++;
        break;
      }
    }
  }
  if (!nd) {
    return soup;
  }
  let keep = T - nd;
  let pos = new Float32Array(keep * 9);
  let col = new Uint8Array(keep * 9);
  let nor = new Float32Array(keep * 9);
  let k = 0;
  for (let t = 0; t < T; t++) {
    if (!drop[t]) {
      pos.set(p.subarray(t * 9, t * 9 + 9), k * 9);
      col.set(c.subarray(t * 9, t * 9 + 9), k * 9);
      nor.set(soup.nor.subarray(t * 9, t * 9 + 9), k * 9);
      k++;
    }
  }
  return {
    pos,
    col,
    nor
  };
}

// 新しい高架の路面の下に入る、既存の高架の地覆（縁石）と側面の上端を撤去する（分岐・合流部で段差にならないように）
function removeCurbsOn(soup, samples, h, a, b, prm) {
  let W = prm.lane / 2 + prm.shoulder + 0.5;
  let p = soup.pos;
  let c = soup.col;
  let T = p.length / 9;
  let drop = new Uint8Array(T);
  let nd = 0;
  for (let t = 0; t < T; t++) {
    let o = t * 9;
    if (c[o] !== COL_DECK[0] || c[o + 1] !== COL_DECK[1] || c[o + 2] !== COL_DECK[2]) {
      continue;
    }
    let ymax = Math.max(p[o + 1], p[o + 4], p[o + 7]);
    let x = (p[o] + p[o + 3] + p[o + 6]) / 3;
    let z = (p[o + 2] + p[o + 5] + p[o + 8]) / 3;
    for (let i = a; i < b; i++) {
      let s0 = samples[i];
      let s1 = samples[i + 1];
      let vx = s1.x - s0.x;
      let vz = s1.z - s0.z;
      let l2 = vx * vx + vz * vz || 1;
      let u = ((x - s0.x) * vx + (z - s0.z) * vz) / l2;
      if (u < -0.05 || u > 1.05) {
        continue;
      }
      let hh = h[i] + (h[i + 1] - h[i]) * Math.max(0, Math.min(1, u));
      if (Math.hypot(x - s0.x - vx * u, z - s0.z - vz * u) < W - 0.05 && ymax > hh + 0.1 && ymax < hh + 0.6) {
        drop[t] = 1;
        nd++;
        break;
      }
    }
  }
  if (!nd) {
    return soup;
  }
  let keep = T - nd;
  let pos = new Float32Array(keep * 9);
  let col = new Uint8Array(keep * 9);
  let nor = new Float32Array(keep * 9);
  let k = 0;
  for (let t = 0; t < T; t++) {
    if (!drop[t]) {
      pos.set(p.subarray(t * 9, t * 9 + 9), k * 9);
      col.set(c.subarray(t * 9, t * 9 + 9), k * 9);
      nor.set(soup.nor.subarray(t * 9, t * 9 + 9), k * 9);
      k++;
    }
  }
  return {
    pos,
    col,
    nor
  };
}

// 分岐・合流部：新しい道路の路面にかかる既存の道路の路肩（路側帯）と外側線をアスファルト色にする
function recolorJunction(soup, samples, h, a, b, prm) {
  let half = prm.lane / 2 + prm.shoulder;
  let p = soup.pos;
  let c = soup.col;
  let T = p.length / 9;
  let isCol = (o, C) => c[o] === C[0] && c[o + 1] === C[1] && c[o + 2] === C[2];
  let distLine = (r, x, z) => {
    let L = r.line;
    let m = L.length / 3;
    let best = Infinity;
    for (let k = 0; k < m - 1; k++) {
      let ax = L[k * 3];
      let az = L[k * 3 + 2];
      let vx = L[k * 3 + 3] - ax;
      let vz = L[k * 3 + 5] - az;
      let l2 = vx * vx + vz * vz || 1;
      if (Math.abs(x - ax) > 40 || Math.abs(z - az) > 40) {
        continue;
      }
      let u = Math.max(0, Math.min(1, ((x - ax) * vx + (z - az) * vz) / l2));
      best = Math.min(best, Math.hypot(x - ax - vx * u, z - az - vz * u));
    }
    return best;
  };
  for (let t = 0; t < T; t++) {
    let o = t * 9;
    let dk = isCol(o, deckVar(COL_SHOULDER)) || isCol(o, deckVar(COL_GRAVEL_S));
    let sh = dk || isCol(o, COL_SHOULDER) || isCol(o, COL_GRAVEL_S);
    let ln = isCol(o, COL_LINE);
    if (!sh && !ln) {
      continue;
    }
    let x = (p[o] + p[o + 3] + p[o + 6]) / 3;
    let y = (p[o + 1] + p[o + 4] + p[o + 7]) / 3;
    let z = (p[o + 2] + p[o + 5] + p[o + 8]) / 3;
    let inside = false;
    for (let i = a; i < b && !inside; i++) {
      let s0 = samples[i];
      let s1 = samples[i + 1];
      let vx = s1.x - s0.x;
      let vz = s1.z - s0.z;
      let l2 = vx * vx + vz * vz || 1;
      let u = ((x - s0.x) * vx + (z - s0.z) * vz) / l2;
      if (u < 0 || u > 1) {
        continue;
      }
      let hh = h[i] + (h[i + 1] - h[i]) * u;
      if (Math.hypot(x - s0.x - vx * u, z - s0.z - vz * u) < half && Math.abs(y - hh) < 0.4) {
        inside = true;
      }
    }
    // 線は外側線だけ（既存の道路の中心から車道の端あたりにあるもの）。車線の線は残す
    if (!inside || ln && !prm.avoid.some(r => {
      let d = distLine(r, x, z);
      return d > (r.lane ?? 7) / 2 - 0.6 && d < r.half + 0.1;
    })) {
      continue;
    }
    let C = sh && (isCol(o, COL_GRAVEL_S) || isCol(o, deckVar(COL_GRAVEL_S))) ? COL_GRAVEL : COL_ASPHALT;
    if (dk) {
      C = deckVar(C);
    }
    for (let q = 0; q < 3; q++) {
      c[o + q * 3] = C[0];
      c[o + q * 3 + 1] = C[1];
      c[o + q * 3 + 2] = C[2];
    }
  }
}

// 盛土の高い側（2m以上）の路肩にガードレール
function fillGuards(out, secs, samples, h, prm) {
  let half = prm.lane / 2 + prm.shoulder;
  let n = samples.length;
  for (let side of [1, -1]) {
    let key = side > 0 ? "Lday" : "Rday";
    // 盛土が 4m 以上の区間だけ。短い区間（15m 未満）はガードレールを付けない（ぽつんと浮くのを防ぐ）
    let need = secs.map((s, i) => h[i] - s[key].y > 4);
    for (let i = 0; i < n;) {
      if (!need[i]) {
        i++;
        continue;
      }
      let e = i;
      while (e + 1 < n && need[e + 1]) {
        e++;
      }
      if (Math.hypot(samples[e].x - samples[i].x, samples[e].z - samples[i].z) < 15) {
        for (let k = i; k <= e; k++) {
          need[k] = false;
        }
      }
      i = e + 1;
    }
    let off = side * (half - 0.3);
    guardLine(out, samples, h, 0, n - 1, off, side, need, 0);
  }
}

// ガードレール：支柱（4mおき）＋ビーム。need[i] が真の区間だけ。y0 は路面からの高さの底上げ
function guardLine(out, samples, h, a, b, off, side, need, y0) {
  let P = (i, y) => {
    let s = samples[i];
    return [s.x - s.tz * off, h[i] + y0 + y, s.z + s.tx * off];
  };
  let dist = (i, j) => Math.hypot(samples[i].x - samples[j].x, samples[i].z - samples[j].z);
  // 当たり判定：続いている区間を約 16m（向きの変化 6° まで）まとめた 1 枚の壁（シャドウ。三角形 2 枚）にする
  let angOf = (i, j) => {
    let d = Math.abs(Math.atan2(samples[j].tz, samples[j].tx) - Math.atan2(samples[i].tz, samples[i].tx));
    if (d > Math.PI) {
      d = Math.PI * 2 - d;
    }
    return d * 57.3;
  };
  for (let i = a; i < b;) {
    if (!need[i] || !need[i + 1]) {
      i++;
      continue;
    }
    let e = i + 1;
    while (e < b && need[e + 1] && dist(i, e + 1) <= 16.5 && angOf(i, e + 1) <= 6) {
      e++;
    }
    let s = samples[i];
    let sideV = [-s.tz * side, 0, s.tx * side];
    out.quadN(P(i, 0), P(e, 0), P(e, 0.9), P(i, 0.9), COL_SHADOW, sideV);
    i = e;
  }
  let up = [0, 1, 0];
  for (let i = a; i <= b; i++) {
    if (!need[i]) {
      continue;
    }
    let s = samples[i];
    let u = [s.tx, 0, s.tz];
    let w = [-s.tz * side, 0, s.tx * side];
    out.box(P(i, 0.4), u, up, w, 0.07, 0.4, 0.07, COL_POST);
    if (i < b && need[i + 1]) {
      // 区間が長いときは途中にも支柱（約 4m おき）
      let L = dist(i, i + 1);
      let k = Math.round(L / 4);
      for (let q = 1; q < k; q++) {
        let f = q / k;
        let A = P(i, 0.4);
        let B = P(i + 1, 0.4);
        out.box([A[0] + (B[0] - A[0]) * f, A[1] + (B[1] - A[1]) * f, A[2] + (B[2] - A[2]) * f], u, up, w, 0.07, 0.4, 0.07, COL_POST);
      }
      let sideV = [-s.tz * side, 0, s.tx * side];
      // 外側へ少しずらしたビーム（2段）
      let A = P(i, 0.72);
      let B = P(i + 1, 0.72);
      let A2 = P(i, 0.45);
      let B2 = P(i + 1, 0.45);
      let sh = p => [p[0] + sideV[0] * 0.1, p[1], p[2] + sideV[2] * 0.1];
      out.beam(sh(A), sh(B), sideV, 0.03, 0.12, COL_RAIL);
      out.beam(sh(A2), sh(B2), sideV, 0.03, 0.06, COL_RAIL);
    }
  }
}

// 高架の区間 [a,b]（全体のサンプル番号）
function bridgeRun(out, samples, h, a, b, prm, idx, openStart, openEnd, lift = 0, fine = null) {
  let ds = prm.step;
  let half = prm.lane / 2 + prm.shoulder;
  let halfA = prm.lane / 2;
  let W = half + 0.5;
  let t = prm.deckThick ?? 1.2;
  let curb = 0.25;
  let [cA, cS] = surfaceCols(prm, true);
  // 5mm 浮かせて、地上の道路と頂点を共有しない（共有すると桁が「地面」扱いになり、次の道路で削られる）
  let P = (i, d, y) => {
    let s = samples[i];
    return [s.x - s.tz * d, h[i] + y + 0.005 + lift, s.z + s.tx * d];
  };
  let sideN = (i, sg) => {
    let s = samples[i];
    return [-s.tz * sg, 0, s.tx * sg];
  };
  // 断面ごとに、既存の道路の路肩の端より外側の範囲 [lo, hi] だけ新しい路面を張る
  // 分岐・合流：つないだ既存の道路（prm.avoid）の路面と重なる部分は描かない。
  let avoid = prm.avoid || [];
  let coveredAt = (x, y, z, extra = 0) => {
    for (let r of avoid) {
      let L = r.line;
      let m = L.length / 3;
      for (let k = 0; k < m - 1; k++) {
        let ax = L[k * 3];
        let az = L[k * 3 + 2];
        let vx = L[k * 3 + 3] - ax;
        let vz = L[k * 3 + 5] - az;
        let l2 = vx * vx + vz * vz || 1;
        if (Math.abs(x - ax) > 60 || Math.abs(z - az) > 60) {
          continue;
        }
        let u = ((x - ax) * vx + (z - az) * vz) / l2;
        // 道路の端は丸めずに断面で切る
        if (u < 0.001 && k === 0 || u > 0.999 && k === m - 2) {
          continue;
        }
        u = Math.max(0, Math.min(1, u));
        if (Math.hypot(x - ax - vx * u, z - az - vz * u) < r.half + extra && Math.abs(y - (L[k * 3 + 1] * (1 - u) + L[k * 3 + 4] * u)) < 1.5) {
          return true;
        }
      }
    }
    return false;
  };
  let lo = new Float32Array(samples.length).fill(-W);
  let hi = new Float32Array(samples.length).fill(W);
  let anyCov = new Uint8Array(samples.length);
  if (avoid.length) {
    let nP = Math.round(W * 2 / 0.25);
    for (let i = a; i <= b; i++) {
      let sm = samples[i];
      let cov = [];
      for (let q = 0; q <= nP; q++) {
        let d = -W + q * 0.25;
        cov.push(coveredAt(sm.x - sm.tz * d, h[i], sm.z + sm.tx * d));
      }
      if (!cov.some(Boolean)) {
        continue;
      }
      anyCov[i] = 1;
      // いちばん長い「重ならない」範囲
      let bs = -1;
      let bl = 0;
      for (let q = 0; q <= nP;) {
        if (cov[q]) {
          q++;
          continue;
        }
        let e = q;
        while (e + 1 <= nP && !cov[e + 1]) {
          e++;
        }
        if (e - q + 1 > bl) {
          bl = e - q + 1;
          bs = q;
        }
        q = e + 1;
      }
      // 全部重なる
      if (bs < 0) {
        lo[i] = 1;
        hi[i] = 0;
        continue;
      }
      // dIn: 重ならない側, dOut: 重なる側
      let refine = (dIn, dOut) => {
        for (let k = 0; k < 8; k++) {
          let m = (dIn + dOut) / 2;
          if (coveredAt(sm.x - sm.tz * m, h[i], sm.z + sm.tx * m)) {
            dOut = m;
          } else {
            dIn = m;
          }
        }
        return dIn;
      };
      let s0 = -W + bs * 0.25;
      let s1 = -W + (bs + bl - 1) * 0.25;
      lo[i] = bs > 0 ? refine(s0, s0 - 0.25) : -W;
      hi[i] = bs + bl - 1 < nP ? refine(s1, s1 + 0.25) : W;
    }
  }
  let okAt = (i, d) => d >= lo[i] - 0.0001 && d <= hi[i] + 0.0001;
  let sideFree = (i, sg) => sg > 0 ? okAt(i, half) && okAt(i, W) : okAt(i, -half) && okAt(i, -W);
  for (let i = a; i < b; i++) {
    let j = i + 1;
    // 路面（重なる部分は切り詰める）
    let strip = (d0, d1, y, col) => {
      let a0 = Math.max(d0, lo[i]);
      let a1 = Math.min(d1, hi[i]);
      let b0 = Math.max(d0, lo[j]);
      let b1 = Math.min(d1, hi[j]);
      let ea = a0 >= a1 - 0.0001;
      let xt = b0 >= b1 - 0.0001;
      if (!ea || !xt) {
        if (ea) {
          a0 = a1 = Math.min(Math.max(d0, lo[i] > d0 ? lo[i] : hi[i]), d1);
        }
        if (xt) {
          b0 = b1 = Math.min(Math.max(d0, lo[j] > d0 ? lo[j] : hi[j]), d1);
        }
        // 既存の道路の範囲（地覆まで）に入る路肩はアスファルトにする（分岐・合流部の路側帯の重なりをなくす）
        if (col === cS && avoid.length) {
          let m0 = (a0 + a1) / 2;
          let m1 = (b0 + b1) / 2;
          let si = samples[i];
          let sj = samples[j];
          let mx = (si.x - si.tz * m0 + sj.x - sj.tz * m1) / 2;
          let mz = (si.z + si.tx * m0 + sj.z + sj.tx * m1) / 2;
          if (coveredAt(mx, (h[i] + h[j]) / 2, mz, 0.6)) {
            col = cA;
          }
        }
        out.tri(P(i, a0, y), P(j, b0, y), P(j, b1, y), col, col, col);
        out.tri(P(i, a0, y), P(j, b1, y), P(i, a1, y), col, col, col);
      }
    };
    strip(-halfA, halfA, 0, cA);
    strip(halfA, half, 0, cS);
    strip(-half, -halfA, 0, cS);
    for (let sg of [1, -1]) {
      if (sideFree(i, sg) && sideFree(j, sg)) {
        // 地覆（縁石）上面・内側の立ち上がり・外側の側面
        if (sg > 0) {
          strip(half, W, curb, COL_DECK);
        } else {
          strip(-W, -half, curb, COL_DECK);
        }
        out.quadN(P(i, sg * half, 0), P(j, sg * half, 0), P(j, sg * half, curb), P(i, sg * half, curb), COL_DECK, sideN(i, -sg));
        out.quadN(P(i, sg * W, -t), P(j, sg * W, -t), P(j, sg * W, curb), P(i, sg * W, curb), COL_DECK, sideN(i, sg));
      } else {
        // 既存の道路と重なる側：地覆を作らず路面をそのまま広げる（分岐・合流部）
        if (sg > 0) {
          strip(half, W, 0, cS);
        } else {
          strip(-W, -half, 0, cS);
        }
        if (!anyCov[i] && !anyCov[j]) {
          continue;
        }
        // 既存の道路から外れている区間だけ側面を付ける
        let ei = sg > 0 ? okAt(i, W) : okAt(i, -W);
        let ej = sg > 0 ? okAt(j, W) : okAt(j, -W);
        if (ei && ej) {
          out.quadN(P(i, sg * W, -t), P(j, sg * W, -t), P(j, sg * W, 0), P(i, sg * W, 0), COL_DECK, sideN(i, sg));
        }
      }
    }
    // 底面
    out.quadN(P(i, -W, -t), P(j, -W, -t), P(j, W, -t), P(i, W, -t), COL_DECK, [0, -1, 0]);
  }
  // 上面と左右の側面だけ（三角形 6 枚）。当たり判定は両面で効くので箱を閉じなくてよい
  // 当たり判定：桁を最大 5 区間（約 10m）ずつ 1 つの箱にまとめる（上面が路面の高さ）
  let angD = (i, j) => {
    let d = Math.abs(Math.atan2(samples[j].tz, samples[j].tx) - Math.atan2(samples[i].tz, samples[i].tx));
    if (d > Math.PI) {
      d = Math.PI * 2 - d;
    }
    return d * 57.3;
  };
  for (let i = a; i < b;) {
    let e = i + 1;
    while (e < b && Math.hypot(samples[e + 1].x - samples[i].x, samples[e + 1].z - samples[i].z) <= 16.5 && angD(i, e + 1) <= 6) {
      e++;
    }
    out.quadN(P(i, -W, 0), P(e, -W, 0), P(e, W, 0), P(i, W, 0), COL_SHADOW_DECK, [0, 1, 0]);
    for (let sg of [1, -1]) {
      out.quadN(P(i, sg * W, -t), P(e, sg * W, -t), P(e, sg * W, 0), P(i, sg * W, 0), COL_SHADOW_DECK, sideN(i, sg));
    }
    i = e;
  }
  // 端の面（既存の道路と重なる端は付けない）
  for (let [i, sg] of [[a, -1], [b, 1]]) {
    if (anyCov[i]) {
      continue;
    }
    let s = samples[i];
    let n = [s.tx * sg, 0, s.tz * sg];
    out.quadN(P(i, -W, -t), P(i, W, -t), P(i, W, 0), P(i, -W, 0), COL_DECK, n);
    out.quadN(P(i, half, 0), P(i, W, 0), P(i, W, curb), P(i, half, curb), COL_DECK, n);
    out.quadN(P(i, -W, 0), P(i, -half, 0), P(i, -half, curb), P(i, -W, curb), COL_DECK, n);
  }
  // 区画線（重なる部分は既存の道路の線を見せる）
  if (fine) {
    // 区画線は間引く前の細かい点で引く（破線の間隔をそろえるため）。重なりの判定はいちばん近い断面のもの
    let near = fine.map.map(j => j + a);
    paintLines(out, fine.samples, fine.h.map(v => v + 0.005 + lift), fine.off, prm, ds, (k, o) => okAt(near[k], o));
  } else {
    paintLines(out, samples.slice(a, b + 1), h.slice(a, b + 1).map(v => v + 0.005 + lift), a, prm, ds, (k, o) => okAt(k + a, o));
  }
  // ガードレール（地覆の上。既存の道路と重なる側は付けない）
  if (prm.guard !== "none") {
    for (let sg of [1, -1]) {
      let need = samples.map((_, i) => i >= a && i <= b && sideFree(i, sg));
      guardLine(out, samples, h.map(v => v + 0.005 + lift), a, b, sg * (W - 0.2), sg, need, curb);
    }
  }
  // 橋脚
  let cum = [0];
  for (let i = a + 1; i <= b; i++) {
    cum.push(cum[cum.length - 1] + Math.hypot(samples[i].x - samples[i - 1].x, samples[i].z - samples[i - 1].z));
  }
  let spacing = prm.pierSpacing ?? 25;
  let lenRun = cum[cum.length - 1];
  let m = Math.max(1, Math.round(lenRun / spacing));
  let at = [];
  for (let k = 1; k < m; k++) {
    let target = lenRun * k / m;
    let best = 0;
    for (let q = 0; q < cum.length; q++) {
      if (Math.abs(cum[q] - target) < Math.abs(cum[best] - target)) {
        best = q;
      }
    }
    if (!at.includes(a + best)) {
      at.push(a + best);
    }
  }
  if (openStart) {
    at.unshift(a + 1);
  }
  if (openEnd) {
    at.push(b - 1);
  }
  let piers = 0;
  let colHalf = half > 6 ? 1.2 : 0.8;
  let cols = half > 6 ? [half * -0.55, half * 0.55] : [0];
  if (prm.railSegs && prm.railSegs.length) {
    let U = ($, V, j) => {
      let at = j[3] - j[0];
      let st = j[5] - j[2];
      let et = at * at + st * st || 1;
      let tt = Math.max(0, Math.min(1, (($ - j[0]) * at + (V - j[2]) * st) / et));
      return Math.hypot($ - j[0] - at * tt, V - j[2] - st * tt);
    };
    let X = $ => cols.some(V => {
      let j = P($, V, 0);
      return prm.railSegs.some(at => U(j[0], j[2], at) < 7);
    });
    for (let i = 0; i < at.length; i++) {
      if (!X(at[i])) {
        continue;
      }
      let V = -1;
      for (let j = 1; j <= 12 && V < 0; j++) {
        for (let at2 of [1, -1]) {
          let s = at[i] + at2 * j;
          if (s > a && s < b && !at.includes(s) && !X(s)) {
            V = s;
            break;
          }
        }
      }
      at[i] = V;
    }
    for (let $ = at.length - 1; $ >= 0; $--) {
      if (at[$] < 0) {
        at.splice($, 1);
      }
    }
  }
  for (let i of at) {
    let s = samples[i];
    let u = [s.tx, 0, s.tz];
    let up = [0, 1, 0];
    let w = [-s.tz, 0, s.tx];
    let top = h[i] - t;
    let low = Infinity;
    for (let d of cols) {
      let q = P(i, d, 0);
      let g = idx.height(q[0], q[2], null);
      low = Math.min(low, g === null ? prm.seaBed ?? -40 : g - 1);
    }
    if (top - low < 1.5) {
      continue;
    }
    // 横梁
    let cb = P(i, 0, -t - 0.6);
    out.box(cb, u, up, w, colHalf * 1.1, 0.6, W * 0.92, COL_PIER);
    for (let d of cols) {
      let q = P(i, d, 0);
      let bot = low;
      let tp = top - 1.2;
      if (!(tp - bot < 0.3)) {
        out.box([q[0], (tp + bot) / 2, q[2]], u, up, w, colHalf, (tp - bot) / 2, colHalf, COL_PIER);
      }
    }
    piers++;
  }
  return {
    piers
  };
}

// ---------------------------------------------------------------------------
//  新しい道路は J から u の向きに Lj だけ離れた点から始まる（junctionPlan で決める）
//         HAo: 既存の車道の半幅, Ho: 既存の路肩（歩道）込みの半幅, R: 隅切りの半径, hOld(x,z): 既存の路面の高さ }
//  cap: { J:[x,z] 既存の道路の中心線上の点, t:[x,z] 既存の道路の向き, u:[x,z] 新しい道路が出ていく向き,
// 日本式の交差点（T 字。十字は両側の T 字の組み合わせ）
// ---------------------------------------------------------------------------
function jFrame(cap, ha) {
  let [ux, uz] = cap.u;
  let nu = [-uz, ux];
  let ns = [-cap.t[1], cap.t[0]];
  if (ns[0] * ux + ns[1] * uz < 0) {
    ns = [-ns[0], -ns[1]];
  }
  let k = ns[0] * ux + ns[1] * uz;
  // 既存の道路の中心線上で (x,z) にいちばん近い点の向き（曲がった道路でも角ごとに縁の向きを合わせる）
  let localT = (x, z) => {
    let L = cap.line;
    if (!L) {
      return {
        p: cap.J,
        t: cap.t
      };
    }
    let best = null;
    let m = L.length / 3;
    for (let q = 0; q < m - 1; q++) {
      let ax = L[q * 3];
      let az = L[q * 3 + 2];
      let vx = L[q * 3 + 3] - ax;
      let vz = L[q * 3 + 5] - az;
      let l2 = vx * vx + vz * vz || 1;
      let u = Math.max(0, Math.min(1, ((x - ax) * vx + (z - az) * vz) / l2));
      let d = Math.hypot(x - ax - vx * u, z - az - vz * u);
      if (!best || d < best.d) {
        let l = Math.sqrt(l2);
        best = {
          d,
          p: [ax + vx * u, az + vz * u],
          t: [vx / l, vz / l]
        };
      }
    }
    return best;
  };
  let sides = {};
  for (let sg of [1, -1]) {
    // 新しい車道の縁（±ha）と既存の車道の縁（HAo）が交わる角 C。既存の縁は、角の近くの中心線の向きで引き直す（2 回）
    let B0 = [cap.J[0] + nu[0] * sg * ha, cap.J[1] + nu[1] * sg * ha];
    let C = null;
    let tl = cap.t;
    let pl = cap.J;
    for (let it = 0; it < 3; it++) {
      let nl = [-tl[1], tl[0]];
      if (nl[0] * ns[0] + nl[1] * ns[1] < 0) {
        nl = [-nl[0], -nl[1]];
      }
      let A0 = [pl[0] + nl[0] * cap.HAo, pl[1] + nl[1] * cap.HAo];
      // B0 + u*s = A0 + tl*r を解く
      let den = ux * tl[1] - uz * tl[0];
      if (Math.abs(den) < 0.000001) {
        break;
      }
      let sC = ((A0[0] - B0[0]) * tl[1] - (A0[1] - B0[1]) * tl[0]) / den;
      C = [B0[0] + ux * sC, B0[1] + uz * sC];
      let lt = localT(C[0], C[1]);
      tl = lt.t;
      pl = lt.p;
    }
    if (!C) {
      let sC = (cap.HAo - sg * ha * (nu[0] * ns[0] + nu[1] * ns[1])) / k;
      C = [B0[0] + ux * sC, B0[1] + uz * sC];
    }
    let ts = (tl[0] * nu[0] + tl[1] * nu[1]) * sg >= 0 ? tl : [-tl[0], -tl[1]];
    let nl = [-tl[1], tl[0]];
    if (nl[0] * ns[0] + nl[1] * ns[1] < 0) {
      nl = [-nl[0], -nl[1]];
    }
    let cosf = Math.max(-0.999, Math.min(0.999, ux * ts[0] + uz * ts[1]));
    let phi = Math.acos(cosf);
    let Lt = cap.R / Math.tan(phi / 2);
    let bis = [ux + ts[0], uz + ts[1]];
    let bl = Math.hypot(...bis) || 1;
    let O = [C[0] + bis[0] / bl * (cap.R / Math.sin(phi / 2)), C[1] + bis[1] / bl * (cap.R / Math.sin(phi / 2))];
    let T1 = [C[0] + ux * Lt, C[1] + uz * Lt];
    let T2 = [C[0] + ts[0] * Lt, C[1] + ts[1] * Lt];
    let sC = (C[0] - cap.J[0]) * ux + (C[1] - cap.J[1]) * uz;
    sides[sg] = {
      C,
      O,
      T1,
      T2,
      sT1: sC + Lt,
      nl
    };
  }
  return {
    nu,
    ns,
    k,
    sides
  };
}

function junctionPlan(cap, ha) {
  let f = jFrame(cap, ha);
  let sT1 = Math.max(f.sides[1].sT1, f.sides[-1].sT1);
  // 隅切りの先に横断歩道（幅 4m）と停止線を置き、その先から新しい道路が始まる
  return {
    Lj: sT1 + 7.5,
    sT1,
    k: f.k
  };
}

function junctionGeom(cap, ha, hb, sec, dayFn = null) {
  let f = jFrame(cap, ha);
  let {
    nu,
    ns
  } = f;
  let [ux, uz] = cap.u;
  let E = [(sec.Ledge.xz[0] + sec.Redge.xz[0]) / 2, (sec.Ledge.xz[1] + sec.Redge.xz[1]) / 2];
  let hE = (sec.Ledge.y + sec.Redge.y) / 2;
  let sE = (E[0] - cap.J[0]) * ux + (E[1] - cap.J[1]) * uz;
  let sT1 = Math.max(f.sides[1].sT1, f.sides[-1].sT1);
  let Y = (x, z) => cap.hOld(x, z);
  // 横方向の位置はそのまま sT1 の線まで戻した点の高さを基準にするので、取り付け部の帯と横断歩道・停止線の高さが一致する
  // 交差点の高さ：隅切りの終わり（sT1）までは既存の路面の高さ、その先は新しい道路の端の高さへ直線的に。
  // 新しい道路側の高さ：隅切りの終わりから先は新しい道路の端の高さへなめらかに
  let Yb = (x, z) => {
    let sv = (x - cap.J[0]) * ux + (z - cap.J[1]) * uz;
    if (sv <= sT1) {
      return Y(x, z);
    }
    let f = Math.min(1, (sv - sT1) / Math.max(0.5, sE - sT1));
    let back = sv - sT1;
    return Y(x - ux * back, z - uz * back) * (1 - f) + hE * f;
  };
  let pt = (x, z, lift = 0) => ({
    xz: [x, z],
    y: Yb(x, z) + lift
  });
  let wsMain = cap.Ho - cap.HAo;
  let wsNew = hb - ha;
  let NA = 8;
  let arc = {};
  let arcOut = {};
  for (let sg of [1, -1]) {
    let S = f.sides[sg];
    let a1 = Math.atan2(S.T1[1] - S.O[1], S.T1[0] - S.O[0]);
    let a2 = Math.atan2(S.T2[1] - S.O[1], S.T2[0] - S.O[0]);
    let d = a2 - a1;
    while (d > Math.PI) {
      d -= Math.PI * 2;
    }
    while (d < -Math.PI) {
      d += Math.PI * 2;
    }
    arc[sg] = [];
    arcOut[sg] = [];
    for (let i = 0; i <= NA; i++) {
      let a = a1 + d * i / NA;
      let x = S.O[0] + Math.cos(a) * cap.R;
      let z = S.O[1] + Math.sin(a) * cap.R;
      let ws = wsNew + (wsMain - wsNew) * (i / NA);
      let r = Math.max(0.3, cap.R - ws);
      // 外側の円弧が既存の道路の路肩の端（Ho）より内側にはみ出さないように（最後の点は T2 から路肩の幅だけ外＝既存の路肩の端）
      let ox2 = S.O[0] + Math.cos(a) * r;
      let oz2 = S.O[1] + Math.sin(a) * r;
      let dd = (ox2 - S.T2[0]) * S.nl[0] + (oz2 - S.T2[1]) * S.nl[1];
      if (dd < wsMain) {
        ox2 += S.nl[0] * (wsMain - dd);
        oz2 += S.nl[1] * (wsMain - dd);
      }
      if (i === NA) {
        ox2 = S.T2[0] + S.nl[0] * wsMain;
        oz2 = S.T2[1] + S.nl[1] * wsMain;
      }
      arc[sg].push(pt(x, z));
      arcOut[sg].push(pt(ox2, oz2));
    }
  }
  // 新しい道路の端の断面で、どちらの角が Ledge 側か
  let sgL = (sec.Ledge.xz[0] - E[0]) * nu[0] + (sec.Ledge.xz[1] - E[1]) * nu[1] >= 0 ? 1 : -1;
  let sgR = -sgL;
  let atS = (sv, w, lift = 0) => pt(cap.J[0] + ux * sv + nu[0] * w, cap.J[1] + uz * sv + nu[1] * w, lift);
  // ---- 既存の道路の縁（曲がっていても沿うように、記録した中心線から作る） ----
  let T2a = f.sides[sgL].T2;
  let T2b = f.sides[sgR].T2;
  let L = cap.line || null;
  // 中心線上のいちばん近い点：区間番号 k と割合 u
  let near = (x, z) => {
    let best = null;
    let m = L.length / 3;
    for (let k = 0; k < m - 1; k++) {
      let ax = L[k * 3];
      let az = L[k * 3 + 2];
      let vx = L[k * 3 + 3] - ax;
      let vz = L[k * 3 + 5] - az;
      let l2 = vx * vx + vz * vz || 1;
      let u = Math.max(0, Math.min(1, ((x - ax) * vx + (z - az) * vz) / l2));
      let d = Math.hypot(x - ax - vx * u, z - az - vz * u);
      if (!best || d < best.d) {
        best = {
          d,
          k,
          u
        };
      }
    }
    return best;
  };
  // 中心線上の点（k,u）から、交わる道路の側へ off だけ離れた縁の点
  let edgePt = (k, u, offv, lift) => {
    let ax = L[k * 3];
    let az = L[k * 3 + 2];
    let vx = L[k * 3 + 3] - ax;
    let vz = L[k * 3 + 5] - az;
    let l = Math.hypot(vx, vz) || 1;
    let nx = -vz / l;
    let nz = vx / l;
    if (nx * ns[0] + nz * ns[1] < 0) {
      nx = -nx;
      nz = -nz;
    }
    let cx = ax + vx * u;
    let cz = az + vz * u;
    let cy = L[k * 3 + 1] + (L[k * 3 + 4] - L[k * 3 + 1]) * u;
    return {
      xz: [cx + nx * offv, cz + nz * offv],
      y: cy + lift
    };
  };
  // T2a から T2b まで、縁を off の位置でたどる点列（端は T2 そのものを off に合わせた点）
  let mainEdge = (offv, lift = 0) => {
    if (!L) {
      let o = P => pt(P[0] + ns[0] * (offv - cap.HAo), P[1] + ns[1] * (offv - cap.HAo), lift);
      return [o(T2a), o(T2b)];
    }
    let A = near(T2a[0], T2a[1]);
    let B = near(T2b[0], T2b[1]);
    let pa = A.k + A.u;
    let pb = B.k + B.u;
    let dir = pb >= pa ? 1 : -1;
    let pts = [edgePt(A.k, A.u, offv, lift)];
    // 間にある中心線の頂点
    if (dir > 0) {
      for (let k = Math.floor(pa) + 1; k < pb; k++) {
        pts.push(edgePt(Math.min(k, L.length / 3 - 2), k >= L.length / 3 - 1 ? 1 : 0, offv, lift));
      }
    } else {
      for (let k = Math.ceil(pa) - 1; k > pb; k--) {
        pts.push(edgePt(Math.min(k, L.length / 3 - 2), k >= L.length / 3 - 1 ? 1 : 0, offv, lift));
      }
    }
    pts.push(edgePt(B.k, B.u, offv, lift));
    return pts;
  };
  let edgeHA = mainEdge(cap.HAo);
  let edgeHo = mainEdge(cap.Ho);
  // 端は円弧の端そのものにそろえる（隙間を作らない）
  edgeHo[0] = arcOut[sgL][NA];
  edgeHo[edgeHo.length - 1] = arcOut[sgR][NA];
  // ---- 取り付け部の格子（横断歩道・停止線の区切りで分ける） ----
  let cw0j = sT1 + 0.8;
  let cw1j = cw0j + 4;
  let slj = cw1j + 1.5;
  let levels = [sT1, cw0j, cw1j, slj, slj + 0.45, sE].filter((v, i, a) => v >= sT1 && v <= sE && a.indexOf(v) === i).sort((a, b) => a - b);
  let leftSg0 = uz * nu[0] - ux * nu[1] >= 0 ? 1 : -1;
  let stripes = [];
  for (let w = -ha + 0.6; w + 0.45 <= ha - 0.4; w += 0.9) {
    stripes.push([w, w + 0.45]);
  }
  let wl = [-ha, ha, 0, leftSg0 * (ha - 0.3), ...stripes.flat()].map(v => +v.toFixed(4)).filter((v, i, a) => a.indexOf(v) === i).sort((a, b) => a - b);
  let approach = [];
  let grid = new Map();
  let G = (si, wi, lift = 0) => {
    let key = si + "," + wi;
    if (!grid.has(key)) {
      grid.set(key, atS(levels[si], wl[wi]));
    }
    let r = grid.get(key);
    if (lift) {
      return {
        xz: r.xz,
        y: r.y + lift
      };
    } else {
      return r;
    }
  };
  for (let i = 0; i < levels.length - 1; i++) {
    for (let j = 0; j < wl.length - 1; j++) {
      approach.push([G(i, j), G(i + 1, j), G(i + 1, j + 1), G(i, j + 1)]);
    }
  }
  let li = v => levels.indexOf(v);
  let wi = v => wl.indexOf(+v.toFixed(4));
  let paint = [];
  if (li(cw0j) >= 0 && li(cw1j) >= 0) {
    for (let [w0, w1] of stripes) {
      paint.push([G(li(cw0j), wi(w0), 0.03), G(li(cw1j), wi(w0), 0.03), G(li(cw1j), wi(w1), 0.03), G(li(cw0j), wi(w1), 0.03)]);
    }
  }
  if (li(slj) >= 0 && li(slj + 0.45) >= 0) {
    let a0 = wi(Math.min(0, leftSg0 * (ha - 0.3)));
    let a1 = wi(Math.max(0, leftSg0 * (ha - 0.3)));
    paint.push([G(li(slj), a0, 0.03), G(li(slj + 0.45), a0, 0.03), G(li(slj + 0.45), a1, 0.03), G(li(slj), a1, 0.03)]);
  }
  // ---- 車道のパッド（中心部）：sT1 の線（格子の頂点を含めて T 字の継ぎ目の隙間を作らない）→ 円弧 → 既存の車道の縁 → 反対の円弧 ----
  let iL = wi(sgL * ha);
  let iR = wi(sgR * ha);
  let step = iL < iR ? 1 : -1;
  // R 側から L 側へ（両端を除く）
  let sT1line = [];
  for (let j = iR - step; j !== iL; j -= step) {
    sT1line.push(G(0, j));
  }
  let pad = [G(0, iL), ...arc[sgL], ...edgeHA.slice(1, -1), ...[...arc[sgR]].reverse(), G(0, iR), ...sT1line];
  // sE → sT1
  // ---- 歩道（段差を付けず、隣と同じ高さでつなぐ）と角の法面 ----
  let lvDesc = [...levels].reverse();
  let walks = [];
  let slopes = {};
  let dayL = {};
  for (let sg of [sgL, sgR]) {
    let iw = wi(sg * ha);
    let inner = [...lvDesc.map(v => G(li(v), iw)), ...arc[sg]];
    let outer = [...lvDesc.map(v => atS(v, sg * hb)), ...arcOut[sg]];
    walks.push(inner.map((p, i) => [p, outer[i]]));
    let S = f.sides[sg];
    let secDay = sg === sgL ? sec.Lday : sec.Rday;
    let nStraight = lvDesc.length;
    let days = outer.map((P, i) => {
      if (i === 0) {
        return secDay || P;
      }
      let v;
      let maxD = Infinity;
      if (i < nStraight) {
        v = [nu[0] * sg, nu[1] * sg];
      } else {
        let dx = S.O[0] - P.xz[0];
        let dz = S.O[1] - P.xz[1];
        let Lc = Math.hypot(dx, dz) || 1;
        v = [dx / Lc, dz / Lc];
        maxD = Lc * 0.92;
      }
      if (i === outer.length - 1) {
        v = [ns[0], ns[1]];
      }
      return (dayFn ? dayFn(P, v, maxD) : null) || P;
    });
    slopes[sg] = outer.map((P, i) => [P, days[i]]);
    dayL[sg] = days;
  }
  // 地形を切り抜く外周：L 側の法尻 → 既存の道路の路肩の端（曲線に沿う）→ R 側の法尻
  let chain = [...dayL[sgL], ...edgeHo, ...[...dayL[sgR]].reverse()];
  // 帯の外側は、隅切りの円弧より内側（車道側）だけ。円弧が路肩の外端 Ho を越えるところまでは円弧に沿わせる（角の歩道を覆わない）
  // 既存の道路の口：隅切りの間の路肩と外側線をアスファルトで覆う（縁に沿った帯）
  let overlay = [];
  if (L) {
    let lineY = (k, u) => L[k * 3 + 1] + (L[k * 3 + 4] - L[k * 3 + 1]) * u;
    let ovPair = (k, u, outer) => [edgePt(k, u, cap.HAo - 0.45, 0.04), outer];
    // T2 → 円弧をさかのぼり Ho を越える点まで
    let sideRun = sg => {
      let A = [...arc[sg]].reverse();
      let res = [];
      for (let i = 0; i < A.length; i++) {
        let P = A[i];
        let nr = near(P.xz[0], P.xz[1]);
        if (nr.d <= cap.Ho) {
          res.push({
            par: nr.k + nr.u,
            pair: ovPair(nr.k, nr.u, {
              xz: P.xz,
              y: lineY(nr.k, nr.u) + 0.04
            })
          });
          continue;
        }
        if (i === 0) {
          res.push({
            par: nr.k + nr.u,
            pair: ovPair(nr.k, nr.u, edgePt(nr.k, nr.u, cap.Ho, 0.04))
          });
          break;
        }
        let Q = A[i - 1];
        let nq = near(Q.xz[0], Q.xz[1]);
        let w = (cap.Ho - nq.d) / (nr.d - nq.d || 1);
        let x = Q.xz[0] + (P.xz[0] - Q.xz[0]) * w;
        let z = Q.xz[1] + (P.xz[1] - Q.xz[1]) * w;
        let nx = near(x, z);
        res.push({
          par: nx.k + nx.u,
          pair: ovPair(nx.k, nx.u, edgePt(nx.k, nx.u, cap.Ho, 0.04))
        });
        break;
      }
      return res;
    };
    let Ls = sideRun(sgL);
    let Rs = sideRun(sgR).reverse();
    if (Ls.length && Rs.length) {
      let pa = Ls[Ls.length - 1].par;
      let pb = Rs[0].par;
      let mid = [];
      if (pb >= pa) {
        for (let k = Math.floor(pa) + 1; k < pb; k++) {
          if (k <= L.length / 3 - 1) {
            let kk = Math.min(k, L.length / 3 - 2);
            let uu = k > L.length / 3 - 2 ? 1 : 0;
            mid.push(ovPair(kk, uu, edgePt(kk, uu, cap.Ho, 0.04)));
          }
        }
      } else {
        for (let k = Math.ceil(pa) - 1; k > pb; k--) {
          let kk = Math.min(k, L.length / 3 - 2);
          let uu = k > L.length / 3 - 2 ? 1 : 0;
          mid.push(ovPair(kk, uu, edgePt(kk, uu, cap.Ho, 0.04)));
        }
      }
      overlay.push(...Ls.map(r => r.pair), ...mid, ...Rs.map(r => r.pair));
    }
  }
  if (!overlay.length) {
    let i0 = mainEdge(cap.HAo - 0.45, 0.04);
    let o0 = mainEdge(cap.Ho, 0.04);
    i0.forEach((p, i) => overlay.push([p, o0[i]]));
  }
  let ovIn = overlay.map(q => q[0]);
  let F = overlay.map(q => q[1]);
  return {
    chain,
    pad,
    approach,
    walks,
    overlay,
    paint,
    slopes: [slopes[sgL], slopes[sgR]]
  };
}

// 地上の1区間：samples/h はその区間だけ、off は全体での番号
function roadRun(soup, samples, h, off, prm, idxIn, fine = null, caps = {}) {
  let idx = idxIn || TerrainIndex.ground(soup);
  let an = idx.an;
  let rockMargin = prm.rockMargin ?? 3;
  let ds = prm.step;
  let halfA = prm.lane / 2;
  let half = halfA + prm.shoulder;
  let k = 1 / prm.slope;
  let n = samples.length;
  let [cA, cS] = surfaceCols(prm);
  // d>0 が左
  // 断面: 各サンプルで [L_day, L_edge, L_asph, R_asph, R_edge, R_day]
  let Pof = (i, d) => {
    let s = samples[i];
    return [s.x - s.tz * d, s.z + s.tx * d];
  };
  // （法面が隣の線路を埋めないように。切り通し・盛土を 2 本ぶんの幅で作る）
  // 複線：隣（prm.railWiden の間隔以内）に既存の線路があれば、その側の平らな所（道床）を隣の線路の向こう側まで広げる
  let HW = {
    1: new Float32Array(n).fill(half),
    [-1]: new Float32Array(n).fill(half)
  };
  for (let W = 0; W < n; W++) {
    if (samples[W].wid) {
      HW[1][W] = half + Math.max(0, samples[W].wid[0]);
      HW[-1][W] = half + Math.max(0, samples[W].wid[1]);
    }
  }
  if (prm.railWiden && prm.railSegs && prm.railSegs.length) {
    let lim = prm.railWiden;
    let raw = {
      1: new Float32Array(n),
      [-1]: new Float32Array(n)
    };
    for (let i = 0; i < n; i++) {
      let sm = samples[i];
      for (let g of prm.railSegs) {
        let mx = (g[0] + g[3]) / 2;
        let mz = (g[2] + g[5]) / 2;
        if (Math.abs(mx - sm.x) > lim + 30 || Math.abs(mz - sm.z) > lim + 30) {
          continue;
        }
        let vx = g[3] - g[0];
        let vz = g[5] - g[2];
        if (vx * vx + vz * vz < 0.000001) {
          continue;
        }
        // 線路の線分と、断面の横線（左向き）との交点
        let lx = -sm.tz;
        let lz = sm.tx;
        let den = lx * vz - lz * vx;
        if (Math.abs(den) < 0.000001) {
          continue;
        }
        let wx = g[0] - sm.x;
        let wz = g[2] - sm.z;
        let w = (wx * vz - wz * vx) / den;
        let u = (wx * lz - wz * lx) / den;
        if (u < -0.02 || u > 1.02 || Math.abs(w) < 0.05 || Math.abs(w) > lim) {
          continue;
        }
        let gy = g[1] + (g[4] - g[1]) * Math.max(0, Math.min(1, u));
        if (Math.abs(gy - (h[i] + (prm.railTop || 0.5))) > 2.5) {
          continue;
        }
        let side = w > 0 ? 1 : -1;
        raw[side][i] = Math.max(raw[side][i], Math.abs(w) + (prm.railBedHalf || 2.3) - half);
      }
    }
    // 個数でならすと、分岐で離れていく所に遠くの広い幅が移って、道床が線路の外へ大きくふくらむ
    // 隣の断面の値でならすのは、ごく近い断面（道のり 3 m 以内）だけ。断面は粗い所で 12 m おきなので、
    let cumS = new Float32Array(n);
    for (let i = 1; i < n; i++) {
      cumS[i] = cumS[i - 1] + Math.hypot(samples[i].x - samples[i - 1].x, samples[i].z - samples[i - 1].z);
    }
    for (let side of [1, -1]) {
      let a = raw[side];
      let m = new Float32Array(n);
      for (let i = 0; i < n; i++) {
        let v = a[i];
        for (let j = i - 1; j >= 0 && cumS[i] - cumS[j] <= 3; j--) {
          v = Math.max(v, a[j]);
        }
        for (let j = i + 1; j < n && cumS[j] - cumS[i] <= 3; j++) {
          v = Math.max(v, a[j]);
        }
        m[i] = v;
      }
      for (let i = 0; i < n; i++) {
        HW[side][i] = Math.max(HW[side][i], half + Math.max(0, m[i]));
      }
    }
  }
  // まず法尻（法面が地面に届く位置）までの距離を全断面で求める
  let dist = {
    1: new Float32Array(n),
    [-1]: new Float32Array(n)
  };
  let cutF = {
    1: new Int8Array(n),
    [-1]: new Int8Array(n)
  };
  for (let i = 0; i < n; i++) {
    for (let side of [1, -1]) {
      let hs = HW[side][i];
      let e = Pof(i, side * hs);
      let tgE = idx.height(e[0], e[1], prm.seaFloor);
      if (Math.abs(tgE - h[i]) < 0.05) {
        dist[side][i] = 0.3;
        cutF[side][i] = 0;
        continue;
      }
      let cut = tgE > h[i];
      cutF[side][i] = cut ? 1 : -1;
      let found = prm.maxDay;
      for (let d = 0.5; d <= prm.maxDay; d += 0.5) {
        let q = Pof(i, side * (hs + d));
        let tg = idx.height(q[0], q[1], prm.seaFloor);
        let yl = cut ? h[i] + d * k : h[i] - d * k;
        if (cut ? yl >= tg : yl <= tg) {
          found = d;
          break;
        }
      }
      dist[side][i] = found;
    }
  }
  // なめらかにする（近くの最大値 → 移動平均）。断面ごとのばらつきで法尻がギザギザになるのを防ぐ
  let smoothD = a => {
    let m = new Float32Array(n);
    let o = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      let v = 0;
      for (let j = Math.max(0, i - 2); j <= Math.min(n - 1, i + 2); j++) {
        v = Math.max(v, a[j]);
      }
      m[i] = v;
    }
    for (let i = 0; i < n; i++) {
      let v = 0;
      let c = 0;
      for (let j = Math.max(0, i - 4); j <= Math.min(n - 1, i + 4); j++) {
        v += m[j];
        c++;
      }
      o[i] = v / c;
    }
    return o;
  };
  let dS = {
    1: smoothD(dist[1]),
    [-1]: smoothD(dist[-1])
  };
  let secs = [];
  let maxCut = 0;
  let maxFill = 0;
  for (let i = 0; i < n; i++) {
    let sec = {};
    for (let side of [1, -1]) {
      let d = dS[side][i];
      let q = Pof(i, side * (HW[side][i] + d));
      let tg = idx.height(q[0], q[1], null);
      let c = cutF[side][i];
      // 地形があればその高さ、なければ（海の上など）法面をそのまま伸ばした高さ
      let y = tg !== null ? tg : c > 0 ? h[i] + d * k : h[i] - d * k;
      if (y > h[i]) {
        maxCut = Math.max(maxCut, y - h[i]);
      } else {
        maxFill = Math.max(maxFill, h[i] - y);
      }
      let key = side > 0 ? "L" : "R";
      sec[key + "day"] = {
        xz: q,
        y
      };
      sec[key + "edge"] = {
        xz: Pof(i, side * HW[side][i]),
        y: h[i]
      };
      sec[key + "asph"] = {
        xz: Pof(i, side * halfA),
        y: h[i]
      };
    }
    secs.push(sec);
  }
  // 法面の色：法尻の少し外側の地面を何か所か調べて、いちばん多い自然の色（道路や構造物の色は除く）
  let ROADISH = [COL_ASPHALT, COL_SHOULDER, COL_LINE, COL_CENTER, COL_GRAVEL, COL_GRAVEL_S, COL_DECK, COL_PIER, COL_RAIL, COL_POST, COL_SHADOW, COL_SHADOW_DECK, LEGACY.asphalt, LEGACY.shoulder, LEGACY.line, LEGACY.center, ...DECK_SURF, ...LEGACY_DECK, ...RAIL_COLS];
  let isRoadish = C => ROADISH.some(R => R[0] === C[0] && R[1] === C[1] && R[2] === C[2]);
  // 操車場（地形に描かれた道床・グレーに塗った道床・新しい線路の道床）の色。まわりがこれなら、法面も同じグレーにする（草の色が飛び出さないように）
  let YARD = [RAIL_COLS[0], RAIL_COLS[2], COL_BALLAST];
  let isYard = C => YARD.some(R => R[0] === C[0] && R[1] === C[1] && R[2] === C[2]);
  let natural = (i, side) => {
    let cnt = new Map();
    let yard = 0;
    let nat = 0;
    for (let extra of [0.5, 2, 4, 7, 10]) {
      let q = Pof(i, side * (HW[side][i] + dS[side][i] + extra));
      let hh = idx.hit(q[0], q[1]);
      if (!hh) {
        continue;
      }
      let c = idx.s.col;
      let o = hh.t * 9;
      for (let v = 0; v < 3; v++) {
        let C = [c[o + v * 3], c[o + v * 3 + 1], c[o + v * 3 + 2]];
        if (isYard(C)) {
          yard++;
          continue;
        }
        if (isRoadish(C)) {
          continue;
        }
        nat++;
        let k = C.join(",");
        cnt.set(k, (cnt.get(k) || 0) + 1);
      }
    }
    // 10 m 先まで全部が道床の色（広い操車場の中）のときだけグレー。隣の線路 1 本ぶんの道床に当たっただけなら、自然の色
    if (nat === 0 && yard >= 12) {
      return [...RAIL_COLS[2]];
    }
    let best = null;
    let bn = 0;
    for (let [k, v] of cnt) {
      if (v > bn) {
        bn = v;
        best = k;
      }
    }
    if (best) {
      return best.split(",").map(Number);
    } else {
      return null;
    }
  };
  let slopeCol = [];
  for (let i = 0; i < n; i++) {
    slopeCol.push({
      L: natural(i, 1),
      R: natural(i, -1)
    });
  }
  // 見つからない断面は前後の色で埋める（それもなければ草地の色）
  for (let k of ["L", "R"]) {
    let last = null;
    for (let i = 0; i < n; i++) {
      if (slopeCol[i][k]) {
        last = slopeCol[i][k];
      } else if (last) {
        slopeCol[i][k] = last;
      }
    }
    last = null;
    for (let i = n - 1; i >= 0; i--) {
      if (slopeCol[i][k]) {
        last = slopeCol[i][k];
      } else {
        slopeCol[i][k] = last || [77, 77, 62];
      }
    }
  }
  // 道路の占有範囲（多角形）: 左の法尻 → 終点の断面 → 右の法尻（逆順）→ 始点の断面
  let ring = [];
  for (let i = 0; i < n; i++) {
    ring.push(secs[i].Lday);
  }
  // 交差点の角の法面：点 P から向き v に、法面の勾配で地面に届く所を探す
  // 交差点（日本式）：隅切り（角の丸み）・歩道の回り込み・横断歩道・停止線
  let dayFn = (P, v, maxD) => {
    let tg0 = idx.height(P.xz[0], P.xz[1], null);
    if (tg0 === null) {
      return null;
    }
    if (Math.abs(tg0 - P.y) < 0.05) {
      return {
        xz: [P.xz[0] + v[0] * 0.3, P.xz[1] + v[1] * 0.3],
        y: P.y
      };
    }
    let cut = tg0 > P.y;
    let lim = Math.min(prm.maxDay, maxD);
    for (let d = 0.5; d <= lim; d += 0.5) {
      let x = P.xz[0] + v[0] * d;
      let z = P.xz[1] + v[1] * d;
      let tg = idx.height(x, z, null);
      if (tg === null) {
        return {
          xz: [x, z],
          y: cut ? P.y + d * k : P.y - d * k
        };
      }
      let yl = cut ? P.y + d * k : P.y - d * k;
      if (cut ? yl >= tg : yl <= tg) {
        return {
          xz: [x, z],
          y: tg
        };
      }
    }
    let x = P.xz[0] + v[0] * lim;
    let z = P.xz[1] + v[1] * lim;
    return {
      xz: [x, z],
      y: idx.height(x, z, P.y)
    };
  };
  let jEnd = caps.end && secs[n - 1] && secs[n - 1].Ledge ? junctionGeom(caps.end, halfA, half, secs[n - 1], dayFn) : null;
  let jStart = caps.start && secs[0] && secs[0].Ledge ? junctionGeom(caps.start, halfA, half, secs[0], dayFn) : null;
  let e = secs[n - 1];
  if (jEnd) {
    ring.push(...jEnd.chain);
  } else {
    ring.push(e.Ledge, e.Lasph, e.Rasph, e.Redge);
  }
  for (let i = n - 1; i >= 0; i--) {
    ring.push(secs[i].Rday);
  }
  let b = secs[0];
  if (jStart) {
    ring.push(...[...jStart.chain].reverse());
  } else {
    ring.push(b.Redge, b.Rasph, b.Lasph, b.Ledge);
  }
  let poly = ring.map(r => r.xz);
  if (polySelfIntersects(poly) && !prm.force) {
    throw new Error("道路の範囲が自分自身と交差しています。カーブが急すぎるか、点が近すぎます（中継点を増やしてカーブを緩くしてください）。");
  }
  // 地形から取り除く三角形
  let bb = [Infinity, Infinity, -Infinity, -Infinity];
  for (let [x, z] of poly) {
    bb[0] = Math.min(bb[0], x);
    bb[1] = Math.min(bb[1], z);
    bb[2] = Math.max(bb[2], x);
    bb[3] = Math.max(bb[3], z);
  }
  let p = soup.pos;
  let T = p.length / 9;
  let removed = new Uint8Array(T);
  // 三角形が道路範囲から m 以内にあるか
  let near = (t, m) => {
    let o = t * 9;
    let tri = [[p[o], p[o + 2]], [p[o + 3], p[o + 5]], [p[o + 6], p[o + 8]]];
    let bbm = [bb[0] - m, bb[1] - m, bb[2] + m, bb[3] + m];
    // 縁に接しているだけの三角形（つないだ道路の端など）は重なりとみなさない：三角形を少し縮めて調べる
    let cx = (tri[0][0] + tri[1][0] + tri[2][0]) / 3;
    let cz = (tri[0][1] + tri[1][1] + tri[2][1]) / 3;
    // 既存の道路の路面（アスファルト・路肩・線）は、端が少しかかるだけなら残す（つなぎ目で前の道路の最後の区間が消えるのを防ぐ）
    let roadSurf = ROAD_SURF.some(C => colIs(soup.col, o, C)) ? 0.8 : 0.005;
    let sh = tri.map(([x, z]) => {
      let dx = cx - x;
      let dz = cz - z;
      let L = Math.hypot(dx, dz) || 1;
      let k = Math.min(roadSurf, L * 0.5) / L;
      return [x + dx * k, z + dz * k];
    });
    if (triIntersectsPoly(sh, poly, bbm)) {
      return true;
    }
    if (!m) {
      return false;
    }
    let x0 = Math.min(tri[0][0], tri[1][0], tri[2][0]);
    let x1 = Math.max(tri[0][0], tri[1][0], tri[2][0]);
    let z0 = Math.min(tri[0][1], tri[1][1], tri[2][1]);
    let z1 = Math.max(tri[0][1], tri[1][1], tri[2][1]);
    if (x1 < bbm[0] || x0 > bbm[2] || z1 < bbm[1] || z0 > bbm[3]) {
      return false;
    } else {
      return tri.some(([x, z]) => distToPoly(x, z, poly) < m);
    }
  };
  // 隅切りの間の路肩は、上に重ねるアスファルトの帯（overlay）で覆う
  // 交差点でつなぐ既存の道路の路面（車道・路肩・線）は残す：長い区間の三角形ごと消すと、隅切りの外まで四角く欠けるため。
  let capLines = [caps.end, caps.start].filter(c => c && c.line);
  // 交差点でつなぐ既存の道路の中心線からの水平距離（高さが合うものだけ）
  let distMain = (x, y, z) => {
    let best = Infinity;
    for (let c of capLines) {
      if (Math.hypot(x - c.J[0], z - c.J[1]) > 60) {
        continue;
      }
      let L = c.line;
      let m = L.length / 3;
      for (let q = 0; q < m - 1; q++) {
        let ax = L[q * 3];
        let ay = L[q * 3 + 1];
        let az = L[q * 3 + 2];
        let vx = L[q * 3 + 3] - ax;
        let vy = L[q * 3 + 4] - ay;
        let vz = L[q * 3 + 5] - az;
        let l2 = vx * vx + vz * vz || 1;
        let u = Math.max(0, Math.min(1, ((x - ax) * vx + (z - az) * vz) / l2));
        if (Math.abs(y - (ay + vy * u)) < 1.2) {
          best = Math.min(best, Math.hypot(x - ax - vx * u, z - az - vz * u) - c.Ho);
        }
      }
    }
    return best;
  };
  let onMainSurf = t => {
    if (!capLines.length || !ROAD_SURF.some(C => colIs(soup.col, t * 9, C))) {
      return false;
    }
    let o = t * 9;
    let x = (p[o] + p[o + 3] + p[o + 6]) / 3;
    let y = (p[o + 1] + p[o + 4] + p[o + 7]) / 3;
    let z = (p[o + 2] + p[o + 5] + p[o + 8]) / 3;
    for (let c of capLines) {
      if (Math.hypot(x - c.J[0], z - c.J[1]) > 60) {
        continue;
      }
      let L = c.line;
      let m = L.length / 3;
      for (let q = 0; q < m - 1; q++) {
        let ax = L[q * 3];
        let ay = L[q * 3 + 1];
        let az = L[q * 3 + 2];
        let vx = L[q * 3 + 3] - ax;
        let vy = L[q * 3 + 4] - ay;
        let vz = L[q * 3 + 5] - az;
        let l2 = vx * vx + vz * vz || 1;
        let u = Math.max(0, Math.min(1, ((x - ax) * vx + (z - az) * vz) / l2));
        if (Math.hypot(x - ax - vx * u, z - az - vz * u) < c.Ho + 0.05 && Math.abs(y - (ay + vy * u)) < 1.2) {
          return true;
        }
      }
    }
    return false;
  };
  // 線路を保持するモード：RailPoint から割り出した線路の三角形は消さない（かかるならエラー。無理やり引くと線路を残したまま重ねる）
  let rail = prm.railKeep && prm.railSegs && prm.railSegs.length ? railMask(soup, prm.railSegs) : null;
  if (rail && !prm.force) {
    for (let t = 0; t < T; t++) {
      if (rail[t] && near(t, 0)) {
        throw new Error("道路（法面を含む）が線路にかかっています。線路メッシュを「保持しない」にするか、線路をよけて引いてください。踏切にするなら「無理やり引く」で線路を残したまま重ねます。");
      }
    }
  }
  let xt = TUNNEL_COLS();
  let H = [COL_ASPHALT, COL_SHOULDER, COL_LINE, COL_CENTER, COL_BALLAST, ...RAIL_COLS];
  let byKey = new Map();
  samples.forEach((W, it) => {
    let yt = Math.floor(W.x / 20) + "," + Math.floor(W.z / 20);
    if (!byKey.has(yt)) {
      byKey.set(yt, []);
    }
    byKey.get(yt).push(it);
  });
  let mt = (W, it) => {
    let yt = Infinity;
    let It = null;
    let Rt = Math.floor(W / 20);
    let Lt = Math.floor(it / 20);
    for (let _t = -2; _t <= 2; _t++) {
      for (let Ut = -2; Ut <= 2; Ut++) {
        for (let $t of byKey.get(Rt + _t + "," + (Lt + Ut)) || []) {
          let ee = Math.hypot(samples[$t].x - W, samples[$t].z - it);
          if (ee < yt) {
            yt = ee;
            It = h[$t];
          }
        }
      }
    }
    return It;
  };
  let St = W => {
    let it = W * 9;
    let yt = [soup.col[it], soup.col[it + 1], soup.col[it + 2]];
    if (xt.some(Rt => Rt[0] === yt[0] && Rt[1] === yt[1] && Rt[2] === yt[2])) {
      return true;
    }
    if (!H.some(Rt => Rt[0] === yt[0] && Rt[1] === yt[1] && Rt[2] === yt[2])) {
      return false;
    }
    let It = mt((p[it] + p[it + 3] + p[it + 6]) / 3, (p[it + 2] + p[it + 5] + p[it + 8]) / 3);
    return It !== null && Math.max(p[it + 1], p[it + 4], p[it + 7]) < It - 4;
  };
  // 地面：道路範囲にかかる三角形
  for (let t = 0; t < T; t++) {
    if (an.comp[t] === an.ground && !onMainSurf(t) && (!rail || !rail[t]) && !St(t) && near(t, 0)) {
      removed[t] = 1;
    }
  }
  // 岩など地面以外の塊：道路範囲から rockMargin 以内にかかれば塊ごと撤去
  let rockHit = new Set();
  // 前に作った高架の桁・橋脚は残す（ガードレールは撤去してよい＝合流部で邪魔になるため）
  let isStructure = t => {
    let c = soup.col;
    let o = t * 9;
    return colIs(c, o, COL_SHADOW_DECK) || c[o] === COL_DECK[0] && c[o + 1] === COL_DECK[1] && c[o + 2] === COL_DECK[2] || c[o] === COL_PIER[0] && c[o + 1] === COL_PIER[1] && c[o + 2] === COL_PIER[2];
  };
  let isGuard = t => {
    let c = soup.col;
    let o = t * 9;
    return colIs(c, o, COL_SHADOW) || c[o] === COL_RAIL[0] && c[o + 1] === COL_RAIL[1] && c[o + 2] === COL_RAIL[2] || c[o] === COL_POST[0] && c[o + 1] === COL_POST[1] && c[o + 2] === COL_POST[2];
  };
  let keepComp = new Set();
  let guardComp = new Set();
  // 前に引いた道路の区画線・路面（別の塊になっている）も岩とみなさない（つないだ道路の白線が丸ごと消えるのを防ぐ）
  for (let t = 0; t < T; t++) {
    if (an.comp[t] !== an.ground) {
      if (isStructure(t) || ROAD_SURF.some(C => colIs(soup.col, t * 9, C))) {
        keepComp.add(an.comp[t]);
      } else if (isGuard(t)) {
        guardComp.add(an.comp[t]);
      }
    }
  }
  for (let t = 0; t < T; t++) {
    if (an.comp[t] !== an.ground && !keepComp.has(an.comp[t]) && !rockHit.has(an.comp[t]) && near(t, guardComp.has(an.comp[t]) ? 0.5 : rockMargin)) {
      rockHit.add(an.comp[t]);
    }
  }
  let nRocks = 0;
  for (let c of rockHit) {
    if (!guardComp.has(c)) {
      nRocks++;
    }
  }
  {
    let seen = new Set();
    for (let t = 0; t < T; t++) {
      if (rockHit.has(an.comp[t]) && St(t)) {
        seen.add(an.comp[t]);
      }
    }
    for (let it of seen) {
      rockHit.delete(it);
    }
  }
  for (let t = 0; t < T; t++) {
    if (rockHit.has(an.comp[t]) && (!rail || !rail[t])) {
      removed[t] = 2;
    }
  }
  // 地面の崖・張り出し：道路の近くで横向き・下向きの面も撤去
  for (let t = 0; t < T; t++) {
    if (!removed[t] && an.comp[t] === an.ground && an.ny[t] < 0.2 && (!rail || !rail[t]) && !St(t) && near(t, rockMargin)) {
      removed[t] = 1;
    }
  }
  // 切り抜いた縁に上下の重なり（同じ位置に高さ違いの頂点）が残らなくなるまで広げる
  let vtx = v => [p[v * 3], p[v * 3 + 1], p[v * 3 + 2]];
  for (let iter = 0; iter < 12; iter++) {
    let ec = new Map();
    for (let t = 0; t < T; t++) {
      if (removed[t] === 1) {
        for (let q = 0; q < 3; q++) {
          let a = an.vid[t * 3 + q];
          let c = an.vid[t * 3 + (q + 1) % 3];
          let kk = a < c ? a * 4294967296 + c : c * 4294967296 + a;
          let ee = ec.get(kk);
          if (ee) {
            ee.n++;
          } else {
            ec.set(kk, {
              n: 1,
              a: t * 3 + q,
              c: t * 3 + (q + 1) % 3
            });
          }
        }
      }
    }
    let byXZ = new Map();
    let conflict = new Set();
    for (let ee of ec.values()) {
      if (ee.n === 1) {
        for (let v of [ee.a, ee.c]) {
          let [x, y, z] = vtx(v);
          let kk = `${Math.round(x * 20)},${Math.round(z * 20)}`;
          let prev = byXZ.get(kk);
          if (prev === undefined) {
            byXZ.set(kk, y);
          } else if (Math.abs(prev - y) > 0.1) {
            conflict.add(kk);
          }
        }
      }
    }
    if (!conflict.size) {
      break;
    }
    let grew = 0;
    for (let t = 0; t < T; t++) {
      if (!removed[t] && an.comp[t] === an.ground && (!rail || !rail[t]) && !St(t)) {
        for (let q = 0; q < 3; q++) {
          let [x,, z] = vtx(t * 3 + q);
          if (conflict.has(`${Math.round(x * 20)},${Math.round(z * 20)}`)) {
            removed[t] = 1;
            grew++;
            break;
          }
        }
      }
    }
    if (!grew) {
      break;
    }
  }
  let nRemoved = 0;
  for (let t = 0; t < T; t++) {
    if (removed[t]) {
      nRemoved++;
    }
  }
  // 穴の境界（同じ座標の頂点をまとめて、片側にしか三角形のない辺）
  let key = (x, y, z) => `${Math.round(x * 1000)},${Math.round(y * 1000)},${Math.round(z * 1000)}`;
  let vmap = new Map();
  let verts = [];
  let vid = o => {
    let kk = key(p[o], p[o + 1], p[o + 2]);
    let id = vmap.get(kk);
    if (id === undefined) {
      id = verts.length;
      vmap.set(kk, id);
      verts.push({
        x: p[o],
        y: p[o + 1],
        z: p[o + 2],
        c: [soup.col[o], soup.col[o + 1], soup.col[o + 2]]
      });
    }
    return id;
  };
  let edgeCount = new Map();
  for (let t = 0; t < T; t++) {
    if (removed[t] !== 1) {
      continue;
    }
    let o = t * 9;
    let ids = [vid(o), vid(o + 3), vid(o + 6)];
    for (let q = 0; q < 3; q++) {
      let a = ids[q];
      let c = ids[(q + 1) % 3];
      let ek = a < c ? `${a}_${c}` : `${c}_${a}`;
      edgeCount.set(ek, (edgeCount.get(ek) || 0) + 1);
    }
  }
  let holeEdges = [];
  for (let [ek, c] of edgeCount) {
    if (c === 1) {
      holeEdges.push(ek.split("_").map(Number));
    }
  }
  {
    // （寄せないと、境界の辺が環をわずかにまたいで使えなくなり、細い隙間が空く。端で古い道路とつなぐときに特に起きる）
    // 環の頂点のすぐ近く（35cm 以内）に穴の境界の頂点があれば、環の頂点をそこへ寄せる
    let hv = new Set();
    for (let [a, c] of holeEdges) {
      hv.add(a);
      hv.add(c);
    }
    let HG = new Map();
    let HC = 2;
    for (let v of hv) {
      let k = Math.floor(verts[v].x / HC) * 100003 + Math.floor(verts[v].z / HC);
      let arr = HG.get(k);
      if (!arr) {
        HG.set(k, arr = []);
      }
      arr.push(v);
    }
    let done = new Set();
    for (let r of ring) {
      if (done.has(r)) {
        continue;
      }
      done.add(r);
      let best = -1;
      let bd = 0.35;
      let gi = Math.floor(r.xz[0] / HC);
      let gj = Math.floor(r.xz[1] / HC);
      for (let i = gi - 1; i <= gi + 1; i++) {
        for (let j = gj - 1; j <= gj + 1; j++) {
          for (let v of HG.get(i * 100003 + j) || []) {
            let d = Math.hypot(verts[v].x - r.xz[0], verts[v].z - r.xz[1]);
            if (d < bd) {
              bd = d;
              best = v;
            }
          }
        }
      }
      if (best >= 0 && bd > 0.000001) {
        r.xz = [verts[best].x, verts[best].z];
        if (Math.abs(verts[best].y - r.y) < 0.5) {
          r.y = verts[best].y;
        }
      }
    }
    for (let i = 0; i < ring.length; i++) {
      poly[i] = ring[i].xz;
    }
  }
  // 制約付きドロネー：穴の境界 ＋ 道路の範囲
  let pts = [];
  let ptInfo = [];
  let pkey = new Map();
  let addPt = (x, z, y, c) => {
    let kk = `${Math.round(x * 1000)},${Math.round(z * 1000)}`;
    let i = pkey.get(kk);
    if (i === undefined) {
      i = pts.length;
      pkey.set(kk, i);
      pts.push([x, z]);
      ptInfo.push({
        y,
        c
      });
    }
    return i;
  };
  let holeMap = new Map();
  let edges = [];
  // 道路範囲と交差する／範囲内にある穴の境界辺は使わない（地形の縁が道路範囲の中を通る場合）
  let crossesRing = (A, B) => {
    let mx = (A[0] + B[0]) / 2;
    let mz = (A[1] + B[1]) / 2;
    if (pointInPoly(mx, mz, poly)) {
      return true;
    }
    for (let i = 0; i < poly.length; i++) {
      if (segX(A, B, poly[i], poly[(i + 1) % poly.length])) {
        return true;
      }
    }
    return false;
  };
  for (let [a, c] of holeEdges) {
    let A = [verts[a].x, verts[a].z];
    let B = [verts[c].x, verts[c].z];
    if (crossesRing(A, B)) {
      continue;
    }
    for (let v of [a, c]) {
      if (!holeMap.has(v)) {
        holeMap.set(v, addPt(verts[v].x, verts[v].z, verts[v].y, verts[v].c));
      }
    }
    let ia = holeMap.get(a);
    let ic = holeMap.get(c);
    if (ia !== ic) {
      edges.push([ia, ic]);
    }
  }
  // 環の頂点の色：法尻は外側の地面の色、端の断面（路肩・車道の点）はその側の法尻と同じ色（地形と混ざって白っぽくならないように）
  let ringCol = [];
  for (let i = 0; i < n; i++) {
    ringCol.push(slopeCol[i].L);
  }
  if (jEnd) {
    jEnd.chain.forEach((_, k) => ringCol.push(k < jEnd.chain.length / 2 ? slopeCol[n - 1].L : slopeCol[n - 1].R));
  } else {
    ringCol.push(slopeCol[n - 1].L, slopeCol[n - 1].L, slopeCol[n - 1].R, slopeCol[n - 1].R);
  }
  for (let i = n - 1; i >= 0; i--) {
    ringCol.push(slopeCol[i].R);
  }
  if (jStart) {
    jStart.chain.forEach((_, k) => ringCol.push(k < jStart.chain.length / 2 ? slopeCol[0].R : slopeCol[0].L));
  } else {
    ringCol.push(slopeCol[0].R, slopeCol[0].R, slopeCol[0].L, slopeCol[0].L);
  }
  let ringIdx = ring.map((r, k) => addPt(r.xz[0], r.xz[1], r.y, ringCol[k]));
  let ringSet = new Set(ringIdx);
  for (let i = 0; i < ringIdx.length; i++) {
    let a = ringIdx[i];
    let c = ringIdx[(i + 1) % ringIdx.length];
    if (a !== c) {
      edges.push([a, c]);
    }
  }
  let cells;
  try {
    cells = cdt2d(pts, edges, {
      exterior: true
    });
  } catch (err) {
    // 道路の環の辺は残し、ほかの辺と交わる穴の縁を外してやり直す。それでもだめなら環の辺だけで
    // 制約の辺どうしが交わっていると失敗する（操車場で、道床の縁と古い穴の縁が入り組んでいるときなど）。
    let ringE = edges.filter(([a, c]) => ringSet.has(a) && ringSet.has(c));
    let other = edges.filter(([a, c]) => !ringSet.has(a) || !ringSet.has(c));
    let P2 = i => pts[i];
    let hit = (e1, e2) => e1[0] === e2[0] || e1[0] === e2[1] || e1[1] === e2[0] || e1[1] === e2[1] ? false : segX(P2(e1[0]), P2(e1[1]), P2(e2[0]), P2(e2[1]));
    let keep = [];
    for (let e of other) {
      if (!ringE.some(r => hit(e, r)) && !keep.some(k => hit(e, k))) {
        keep.push(e);
      }
    }
    try {
      cells = cdt2d(pts, [...ringE, ...keep], {
        exterior: true
      });
    } catch {
      try {
        cells = cdt2d(pts, ringE, {
          exterior: true
        });
      } catch {
        if (prm.force) {
          cells = [];
        } else {
          throw new Error("地形の張り直しに失敗しました（" + err.message + "）。点の位置を少しずらして試してください。");
        }
      }
    }
  }
  // 出力
  let out = new Out();
  // 残す地形
  for (let t = 0; t < T; t++) {
    if (removed[t]) {
      continue;
    }
    let o = t * 9;
    for (let q = 0; q < 9; q++) {
      out.pos.push(p[o + q]);
      out.col.push(soup.col[o + q]);
      out.nor.push(soup.nor[o + q]);
    }
  }
  // 張り直した地形：「取り除いた地形の穴の中」かつ「道路の範囲の外」だけ（地形のない海の上には張らない）
  let remGrid = new Map();
  let RC = 16;
  for (let t = 0; t < T; t++) {
    if (removed[t] !== 1) {
      continue;
    }
    let o = t * 9;
    let x0 = Math.min(p[o], p[o + 3], p[o + 6]);
    let x1 = Math.max(p[o], p[o + 3], p[o + 6]);
    let z0 = Math.min(p[o + 2], p[o + 5], p[o + 8]);
    let z1 = Math.max(p[o + 2], p[o + 5], p[o + 8]);
    for (let i = Math.floor(x0 / RC); i <= Math.floor(x1 / RC); i++) {
      for (let j = Math.floor(z0 / RC); j <= Math.floor(z1 / RC); j++) {
        let kk = i * 100003 + j;
        let arr = remGrid.get(kk);
        if (!arr) {
          remGrid.set(kk, arr = []);
        }
        arr.push(t);
      }
    }
  }
  let insideHole = (x, z) => {
    for (let t of remGrid.get(Math.floor(x / RC) * 100003 + Math.floor(z / RC)) || []) {
      let o = t * 9;
      let ax = p[o];
      let az = p[o + 2];
      let bx = p[o + 3];
      let bz = p[o + 5];
      let cx = p[o + 6];
      let cz = p[o + 8];
      let d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz);
      if (Math.abs(d) < 1e-12) {
        continue;
      }
      let l1 = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / d;
      let l2 = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / d;
      if (l1 >= -0.000001 && l2 >= -0.000001 && 1 - l1 - l2 >= -0.000001) {
        return true;
      }
    }
    return false;
  };
  let nFill = 0;
  let jSurf = [];
  for (let jg of [jEnd, jStart]) {
    if (jg) {
      for (let st of jg.walks) {
        for (let i = 0; i < st.length - 1; i++) {
          jSurf.push([st[i][0].xz, st[i + 1][0].xz, st[i + 1][1].xz, st[i][1].xz]);
        }
      }
      for (let i = 0; i < jg.overlay.length - 1; i++) {
        jSurf.push([jg.overlay[i][0].xz, jg.overlay[i + 1][0].xz, jg.overlay[i + 1][1].xz, jg.overlay[i][1].xz]);
      }
    }
  }
  for (let [a, c, d] of cells) {
    let cxz = [(pts[a][0] + pts[c][0] + pts[d][0]) / 3, (pts[a][1] + pts[c][1] + pts[d][1]) / 3];
    // 交差点の歩道・路面の上に重なる三角形は張らない（既存の道路の帯の上は環の外になるため）
    if (pointInPoly(cxz[0], cxz[1], poly) || !insideHole(cxz[0], cxz[1]) || jSurf.length && jSurf.some(q => pointInPoly(cxz[0], cxz[1], q))) {
      continue;
    }
    let P3 = i => [pts[i][0], ptInfo[i].y, pts[i][1]];
    // 法尻（環）の頂点を含む三角形は法面の色で塗りつぶす（元の地形の色と混ざってグラデーションに溶けないように）
    let rv = [a, c, d].find(v => ringSet.has(v));
    if (rv !== undefined) {
      let C = ptInfo[rv].c;
      out.tri(P3(a), P3(c), P3(d), C, C, C);
    } else {
      out.tri(P3(a), P3(c), P3(d), ptInfo[a].c, ptInfo[c].c, ptInfo[d].c);
    }
    nFill++;
  }
  // 法面・路肩・路面
  let P3 = r => [r.xz[0], r.y, r.xz[1]];
  let quad = (a, b2, c, d, col) => {
    out.tri(P3(a), P3(b2), P3(c), col, col, col);
    out.tri(P3(a), P3(c), P3(d), col, col, col);
  };
  for (let i = 0; i < n - 1; i++) {
    let s0 = secs[i];
    let s1 = secs[i + 1];
    let gL = slopeCol[i].L;
    let gR = slopeCol[i].R;
    out.tri(P3(s0.Lday), P3(s1.Lday), P3(s1.Ledge), gL, gL, gL);
    out.tri(P3(s0.Lday), P3(s1.Ledge), P3(s0.Ledge), gL, gL, gL);
    out.tri(P3(s0.Rday), P3(s1.Rday), P3(s1.Redge), gR, gR, gR);
    out.tri(P3(s0.Rday), P3(s1.Redge), P3(s0.Redge), gR, gR, gR);
    quad(s0.Ledge, s1.Ledge, s1.Lasph, s0.Lasph, cS);
    quad(s0.Redge, s1.Redge, s1.Rasph, s0.Rasph, cS);
    quad(s0.Lasph, s1.Lasph, s1.Rasph, s0.Rasph, cA);
  }
  // 交差点の部品を出力
  for (let jg of [jEnd, jStart]) {
    if (!jg) {
      continue;
    }
    let P = r => [r.xz[0], r.y, r.xz[1]];
    // 多角形（凹んでいてもよい）を三角形に分けて出力
    let yt = (poly, col) => {
      let tri = THREE.ShapeUtils.triangulateShape(poly.map(r => new THREE.Vector2(r.xz[0], r.xz[1])), []);
      for (let [a, b2, c] of tri) {
        out.tri(P(poly[a]), P(poly[b2]), P(poly[c]), col, col, col);
      }
    };
    let padTri = THREE.ShapeUtils.triangulateShape(jg.pad.map(r => new THREE.Vector2(r.xz[0], r.xz[1])), []);
    let jn = [0, 0, 0];
    for (let [a, b2, c] of padTri) {
      let A = P(jg.pad[a]);
      let B = P(jg.pad[b2]);
      let C = P(jg.pad[c]);
      let ux = B[0] - A[0];
      let uy = B[1] - A[1];
      let uz = B[2] - A[2];
      let vx = C[0] - A[0];
      let vy = C[1] - A[1];
      let vz = C[2] - A[2];
      let cx = uy * vz - uz * vy;
      let cy = uz * vx - ux * vz;
      let cz = ux * vy - uy * vx;
      if (cy < 0) {
        cx = -cx;
        cy = -cy;
        cz = -cz;
      }
      jn = [jn[0] + cx, jn[1] + cy, jn[2] + cz];
    }
    if (!(jn[1] > 0)) {
      jn = [0, 1, 0];
    }
    for (let [a, b2, c] of padTri) {
      out.triN(P(jg.pad[a]), P(jg.pad[b2]), P(jg.pad[c]), cA, jn);
    }
    let quadJ = (a, b2, c, d, col) => out.quadN(P3(a), P3(b2), P3(c), P3(d), col, jn);
    for (let q of jg.approach) {
      quadJ(q[0], q[1], q[2], q[3], cA);
    }
    for (let i = 0; i < jg.overlay.length - 1; i++) {
      quadJ(jg.overlay[i][0], jg.overlay[i + 1][0], jg.overlay[i + 1][1], jg.overlay[i][1], cA);
    }
    for (let st of jg.walks) {
      for (let i = 0; i < st.length - 1; i++) {
        quad(st[i][0], st[i + 1][0], st[i + 1][1], st[i][1], cS);
      }
    }
    for (let q of jg.paint) {
      quadJ(q[0], q[1], q[2], q[3], COL_LINE);
    }
    // 角の法面（色は道路の法面と同じ自然の色）
    jg.slopes.forEach((st, si) => {
      let col = slopeCol[jg === jEnd ? n - 1 : 0][si === 0 ? "L" : "R"];
      for (let i = 0; i < st.length - 1; i++) {
        quad(st[i][0], st[i + 1][0], st[i + 1][1], st[i][1], col);
      }
    });
  }
  if (fine) {
    paintLines(out, fine.samples, fine.h, fine.off, prm, ds);
  } else {
    paintLines(out, samples, h, off, prm, ds);
  }
  return {
    soup: out.soup(),
    poly,
    secs,
    stats: {
      removed: nRemoved,
      fill: nFill,
      maxCut,
      maxFill,
      rocks: nRocks
    }
  };
}

// 木（_instances.xml の <p x y z>）のうち道路範囲にあるものを数える／取り除く
function filterInstances(text, poly) {
  let removed = 0;
  return {
    text: text.replace(/[\t ]*<T>\s*<p\b([^>]*)\/>\s*<\/T>\r?\n?/g, (m, attrs) => {
      let x = parseFloat((attrs.match(/\bx="([^"]*)"/) || [])[1]);
      let z = parseFloat((attrs.match(/\bz="([^"]*)"/) || [])[1]);
      if (Number.isFinite(x) && Number.isFinite(z) && pointInPoly(x, z, poly)) {
        removed++;
        return "";
      } else {
        return m;
      }
    }),
    removed
  };
}

// ---------------------------------------------------------------------------
// 書き出し（.mesh / .phys）
// ---------------------------------------------------------------------------
function writeMeshChunks(soup, maxVerts = 65520, raw = false) {
  if (!raw) {
    soup = visualSoup(soup);
  }
  let T = soup.pos.length / 9;
  let per = Math.floor(maxVerts / 3);
  let files = [];
  for (let t0 = 0; t0 < T; t0 += per) {
    let t1 = Math.min(T, t0 + per);
    let nv = (t1 - t0) * 3;
    let size = 14 + nv * 28 + 4 + nv * 2 + 2 + 12 + 24 + 4 + 3 + 12 + 2;
    let buf = new ArrayBuffer(size);
    let dv = new DataView(buf);
    let o = 0;
    for (let ch of "mesh") {
      dv.setUint8(o++, ch.charCodeAt(0));
    }
    dv.setUint16(o, 7, true);
    dv.setUint16(o + 2, 1, true);
    dv.setUint16(o + 4, nv, true);
    dv.setUint16(o + 6, 19, true);
    dv.setUint16(o + 8, 0, true);
    o += 10;
    let mn = [Infinity, Infinity, Infinity];
    let mx = [-Infinity, -Infinity, -Infinity];
    for (let v = t0 * 3; v < t1 * 3; v++) {
      let q = v * 3;
      for (let a = 0; a < 3; a++) {
        let val = soup.pos[q + a];
        dv.setFloat32(o + a * 4, val, true);
        mn[a] = Math.min(mn[a], val);
        mx[a] = Math.max(mx[a], val);
      }
      dv.setUint8(o + 12, soup.col[q]);
      dv.setUint8(o + 13, soup.col[q + 1]);
      dv.setUint8(o + 14, soup.col[q + 2]);
      dv.setUint8(o + 15, 255);
      for (let a = 0; a < 3; a++) {
        dv.setFloat32(o + 16 + a * 4, soup.nor[q + a], true);
      }
      o += 28;
    }
    dv.setUint32(o, nv, true);
    o += 4;
    for (let i = 0; i < nv; i++, o += 2) {
      dv.setUint16(o, i, true);
    }
    dv.setUint16(o, 1, true);
    o += 2;
    dv.setUint32(o, 0, true);
    dv.setUint32(o + 4, nv, true);
    dv.setUint16(o + 8, 0, true);
    dv.setUint16(o + 10, 0, true);
    o += 12;
    for (let v of [...mn, ...mx]) {
      dv.setFloat32(o, v, true);
      o += 4;
    }
    dv.setUint16(o, 0, true);
    dv.setUint16(o + 2, 3, true);
    o += 4;
    for (let ch of "ID1") {
      dv.setUint8(o++, ch.charCodeAt(0));
    }
    for (let a = 0; a < 3; a++) {
      dv.setFloat32(o, 1, true);
      o += 4;
    }
    dv.setUint16(o, 0, true);
    o += 2;
    files.push(buf);
  }
  return files;
}

// 当たり判定：128m 格子（X/Z は最小座標起点、Y は 24+128k）で三角形を切り分けてパーツにする
function clipPoly(poly, axis, val, keepBelow) {
  let out = [];
  for (let i = 0; i < poly.length; i++) {
    let a = poly[i];
    let b = poly[(i + 1) % poly.length];
    let ia = keepBelow ? a[axis] <= val : a[axis] >= val;
    let ib = keepBelow ? b[axis] <= val : b[axis] >= val;
    if (ia) {
      out.push(a);
    }
    if (ia !== ib) {
      let t = (val - a[axis]) / (b[axis] - a[axis]);
      out.push([0, 1, 2].map(q => a[q] + (b[q] - a[q]) * t));
    }
  }
  return out;
}

function writePhys(soup, cell = 128) {
  soup = physSoup(soup);
  let p = soup.pos;
  let T = p.length / 9;
  let mnx = Infinity;
  let mnz = Infinity;
  for (let i = 0; i < p.length; i += 3) {
    mnx = Math.min(mnx, p[i]);
    mnz = Math.min(mnz, p[i + 2]);
  }
  let origin = [mnx, 24 - cell * 100, mnz];
  let parts = new Map();
  for (let t = 0; t < T; t++) {
    let o = t * 9;
    let tri = [[p[o], p[o + 1], p[o + 2]], [p[o + 3], p[o + 4], p[o + 5]], [p[o + 6], p[o + 7], p[o + 8]]];
    let r = [0, 1, 2].map(a => {
      let lo = Math.min(tri[0][a], tri[1][a], tri[2][a]);
      let hi = Math.max(tri[0][a], tri[1][a], tri[2][a]);
      let i0 = Math.floor((lo - origin[a]) / cell);
      let i1 = Math.max(i0 + 1, Math.ceil((hi - origin[a]) / cell - 1e-9));
      return [i0, i1];
    });
    for (let i = r[0][0]; i < r[0][1]; i++) {
      for (let j = r[1][0]; j < r[1][1]; j++) {
        for (let k = r[2][0]; k < r[2][1]; k++) {
          let poly = tri;
          for (let [ax, id] of [[0, i], [1, j], [2, k]]) {
            let a = origin[ax] + id * cell;
            if (poly.length) {
              poly = clipPoly(poly, ax, a, false);
            }
            if (poly.length) {
              poly = clipPoly(poly, ax, a + cell, true);
            }
          }
          if (poly.length < 3) {
            continue;
          }
          let key = `${i},${j},${k}`;
          let arr = parts.get(key);
          if (!arr) {
            parts.set(key, arr = []);
          }
          for (let q = 1; q < poly.length - 1; q++) {
            let A = poly[0];
            let B = poly[q];
            let C = poly[q + 1];
            let ux = B[0] - A[0];
            let uy = B[1] - A[1];
            let uz = B[2] - A[2];
            let vx = C[0] - A[0];
            let vy = C[1] - A[1];
            let vz = C[2] - A[2];
            if (!((uy * vz - uz * vy) ** 2 + (uz * vx - ux * vz) ** 2 + (ux * vy - uy * vx) ** 2 < 1e-10)) {
              arr.push(A, B, C);
            }
          }
        }
      }
    }
  }
  let list = [];
  for (let arr of parts.values()) {
    for (let s = 0; s < arr.length; s += 65535) {
      let c = arr.slice(s, s + 65535 - 0);
      if (c.length) {
        list.push(c);
      }
    }
  }
  let size = 8;
  for (let c of list) {
    size += 2 + c.length * 12 + 2;
  }
  let buf = new ArrayBuffer(size);
  let dv = new DataView(buf);
  let o = 0;
  for (let ch of "phys") {
    dv.setUint8(o++, ch.charCodeAt(0));
  }
  dv.setUint16(o, 2, true);
  dv.setUint16(o + 2, list.length, true);
  o += 4;
  for (let c of list) {
    dv.setUint16(o, c.length, true);
    o += 2;
    for (let v of c) {
      dv.setFloat32(o, v[0], true);
      dv.setFloat32(o + 4, v[1], true);
      dv.setFloat32(o + 8, v[2], true);
      o += 12;
    }
    dv.setUint16(o, 0, true);
    o += 2;
  }
  let tris = 0;
  let maxPart = 0;
  for (let c of list) {
    tris += c.length / 3;
    maxPart = Math.max(maxPart, c.length / 3);
  }
  return {
    buf,
    parts: list.length,
    tris,
    maxPart
  };
}

//   strips: [{ q: [[x,z]×4]（凸の四角形）, a: [x,y,z], b: [x,y,z]（帯の中心線。y は道床の高さ）, col }]、bb: [x0, z0, x1, z1]（この範囲だけ）
// 線路を引いたあと、まわりの地形を張り直したせいで隣の線路の道床の色が欠けるのを直す（大きな三角形もきちんと帯の形に切る）
// 線路の下の道床を塗り直す：地形の三角形を、線路に沿った帯（strips）の形で切り分け、帯の中だけ道床の色にする。
function repaintBeds(soup, strips, bb) {
  let p = soup.pos;
  let c = soup.col;
  let nr = soup.nor;
  let T = p.length / 9;
  let out = new Out();
  let painted = 0;
  let SKIP = [COL_BALLAST, RAIL_COLS[0], RAIL_COLS[2], COL_ASPHALT, COL_SHOULDER, COL_LINE, COL_CENTER, COL_GRAVEL, COL_GRAVEL_S];
  let same = (C, R) => C[0] === R[0] && C[1] === R[1] && C[2] === R[2];
  let S = strips.map(st => {
    let q = st.q;
    let area = q.reduce((s2, v, i) => {
      let w = q[(i + 1) % 4];
      return s2 + v[0] * w[1] - w[0] * v[1];
    }, 0);
    return {
      ...st,
      sg: area >= 0 ? 1 : -1,
      x0: Math.min(...q.map(v => v[0])),
      x1: Math.max(...q.map(v => v[0])),
      z0: Math.min(...q.map(v => v[1])),
      z1: Math.max(...q.map(v => v[1]))
    };
  }).filter(st => st.x1 >= bb[0] && st.x0 <= bb[2] && st.z1 >= bb[1] && st.z0 <= bb[3]);
  let lerp = (u, w, f) => u.map((x, i) => x + (w[i] - x) * f);
  // 多角形 poly（[x,y,z,nx,ny,nz] の並び）を、直線 A→B の内側（sg 側）と外側に分ける
  let split = (poly, A, B, sg) => {
    let side = v => sg * ((B[0] - A[0]) * (v[2] - A[1]) - (B[1] - A[1]) * (v[0] - A[0]));
    let ins = [];
    let outs = [];
    for (let i = 0; i < poly.length; i++) {
      let u = poly[i];
      let w = poly[(i + 1) % poly.length];
      let du = side(u);
      let dw = side(w);
      if (du >= -0.000001) {
        ins.push(u);
      }
      if (du <= 0.000001) {
        outs.push(u);
      }
      if (du > 0.000001 && dw < -0.000001 || du < -0.000001 && dw > 0.000001) {
        let m = lerp(u, w, du / (du - dw));
        ins.push(m);
        outs.push(m);
      }
    }
    return [ins, outs];
  };
  let areaXZ = poly => {
    let s2 = 0;
    for (let i = 0; i < poly.length; i++) {
      let u = poly[i];
      let w = poly[(i + 1) % poly.length];
      s2 += u[0] * w[2] - w[0] * u[2];
    }
    return Math.abs(s2) / 2;
  };
  let emit = (poly, col) => {
    for (let i = 1; i + 1 < poly.length; i++) {
      let A = poly[0];
      let B = poly[i];
      let C = poly[i + 1];
      if (!(areaXZ([A, B, C]) < 0.00001)) {
        out.pos.push(A[0], A[1], A[2], B[0], B[1], B[2], C[0], C[1], C[2]);
        out.col.push(...col, ...col, ...col);
        out.nor.push(A[3], A[4], A[5], B[3], B[4], B[5], C[3], C[4], C[5]);
      }
    }
  };
  for (let t = 0; t < T; t++) {
    let o = t * 9;
    let col = [c[o], c[o + 1], c[o + 2]];
    let tx0 = Math.min(p[o], p[o + 3], p[o + 6]);
    let tx1 = Math.max(p[o], p[o + 3], p[o + 6]);
    let tz0 = Math.min(p[o + 2], p[o + 5], p[o + 8]);
    let tz1 = Math.max(p[o + 2], p[o + 5], p[o + 8]);
    let keep = () => {
      for (let k = 0; k < 9; k++) {
        out.pos.push(p[o + k]);
        out.col.push(c[o + k]);
        out.nor.push(nr[o + k]);
      }
    };
    if (tx1 < bb[0] || tx0 > bb[2] || tz1 < bb[1] || tz0 > bb[3] || Math.abs(nr[o + 1]) < 0.6 || SKIP.some(R => same(col, R))) {
      keep();
      continue;
    }
    let cand = S.filter(st => st.x1 >= tx0 && st.x0 <= tx1 && st.z1 >= tz0 && st.z0 <= tz1);
    if (!cand.length) {
      keep();
      continue;
    }
    let rest = [[0, 1, 2].map(v => [p[o + v * 3], p[o + v * 3 + 1], p[o + v * 3 + 2], nr[o + v * 3], nr[o + v * 3 + 1], nr[o + v * 3 + 2]])];
    let done = [];
    let any = false;
    for (let st of cand) {
      let next = [];
      for (let poly of rest) {
        let cur = poly;
        let outs = [];
        for (let e = 0; e < 4 && cur.length >= 3; e++) {
          let [i2, o2] = split(cur, st.q[e], st.q[(e + 1) % 4], st.sg);
          if (o2.length >= 3 && areaXZ(o2) > 0.00001) {
            outs.push(o2);
          }
          cur = i2;
        }
        if (cur.length < 3 || areaXZ(cur) < 0.001) {
          next.push(poly);
          continue;
        }
        // 高さ：道床の高さに近い所だけ（盛土の斜面・高架の下の地面などは塗らない）
        let cx = cur.reduce((s2, v) => s2 + v[0], 0) / cur.length;
        let cy = cur.reduce((s2, v) => s2 + v[1], 0) / cur.length;
        let cz = cur.reduce((s2, v) => s2 + v[2], 0) / cur.length;
        let vx = st.b[0] - st.a[0];
        let vz = st.b[2] - st.a[2];
        let u = Math.max(0, Math.min(1, ((cx - st.a[0]) * vx + (cz - st.a[2]) * vz) / (vx * vx + vz * vz || 1)));
        if (Math.abs(cy - (st.a[1] + (st.b[1] - st.a[1]) * u)) > 0.6) {
          next.push(poly);
          continue;
        }
        done.push([cur, st.col]);
        next.push(...outs);
        any = true;
      }
      rest = next;
    }
    if (!any) {
      keep();
      continue;
    }
    painted++;
    for (let [poly, cc] of done) {
      emit(poly, cc);
    }
    for (let poly of rest) {
      emit(poly, col);
    }
  }
  return {
    soup: out.soup(),
    painted
  };
}

// 2 つが同じ色ならその色、全部ちがえば道床・道路の色を優先。bb（[x0,z0,x1,z1]）を渡せばその範囲だけ
// にじみ直し：3 つの頂点の色がちがう三角形（道床・道路の色と草の色がまじってグラデーションになる）を、1 色にそろえる。
function unifyBleed(soup, bb = null) {
  let p = soup.pos;
  let c = soup.col;
  let T = p.length / 9;
  let SPECIAL = [COL_BALLAST, RAIL_COLS[0], RAIL_COLS[1], RAIL_COLS[2], COL_ASPHALT, COL_SHOULDER, COL_GRAVEL, COL_GRAVEL_S];
  let isSp = o => SPECIAL.some(R => c[o] === R[0] && c[o + 1] === R[1] && c[o + 2] === R[2]);
  let eq = (a, b) => c[a] === c[b] && c[a + 1] === c[b + 1] && c[a + 2] === c[b + 2];
  let changed = [];
  for (let t = 0; t < T; t++) {
    let o = t * 9;
    let A = o;
    let B = o + 3;
    let C = o + 6;
    // 自然な地面どうしのグラデーション（元の地形の色合い）はそのまま
    if (eq(A, B) && eq(B, C) || !isSp(A) && !isSp(B) && !isSp(C)) {
      continue;
    }
    if (bb) {
      let cx = (p[o] + p[o + 3] + p[o + 6]) / 3;
      let cz = (p[o + 2] + p[o + 5] + p[o + 8]) / 3;
      if (cx < bb[0] || cx > bb[2] || cz < bb[1] || cz > bb[3]) {
        continue;
      }
    }
    let src = eq(A, B) || eq(A, C) ? A : eq(B, C) ? B : isSp(A) ? A : isSp(B) ? B : C;
    for (let v of [A, B, C]) {
      if (v !== src) {
        c[v] = c[src];
        c[v + 1] = c[src + 1];
        c[v + 2] = c[src + 2];
      }
    }
    changed.push(t);
  }
  return changed;
}
export { COL_BALLAST, COL_SHADOW, COL_SHADOW_DECK, DETAIL, Out, PRESETS, RAIL_COLS, RAIL_GREY, TUNNEL, TerrainIndex, analyzeTerrain, buildRoad, checkRoad, decimate, filterInstances, filterSoup, heightProfile, isPhysSkipTri, isShadowTri, junctionGeom, junctionPlan, paintRails, parseRailSegs, physSoup, planRoad, portalDims, railMask, repaintBeds, runsOf, sampleCenterline, shadowSoup, soupCount, tunnelDims, tunnelFrame, tunnelMesh, unifyBleed, visualSoup, writeMeshChunks, writePhys };
