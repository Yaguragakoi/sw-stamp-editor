
// 動かさない三角形の色（道路・線路・構造物・シャドウなど）
// ---------------------------------------------------------------------------
//  三角形スープ（9 floats / 三角形）を「同じ座標の頂点」でまとめて扱い、ブラシで高さ（Y）だけを動かす
//  地形編集（頂点だけを動かす。三角形の数は変えない）
// ---------------------------------------------------------------------------
const LOCK_COLS = [[45, 41, 45], [96, 90, 84], [240, 240, 240], [214, 136, 0], [62, 62, 66], [128, 122, 110], [235, 235, 230], [230, 180, 45], [45, 41, 46], [96, 90, 85], [168, 168, 162], [142, 142, 136], [210, 210, 205], [150, 150, 150], [255, 0, 255], [255, 0, 254]];
const terrainRAIL_COLS = [[174, 150, 121], [45, 34, 32]];
const terrainColIs = (c, o, C) => c[o] === C[0] && c[o + 1] === C[1] && c[o + 2] === C[2];
// (x,z) の高さ：いちばん近い頂点の高さ（スポイト用）
// 動かした頂点をスープに書き戻し、まわりの三角形の法線（面の向き）を付け直す
// ブラシを 1 回かける。kind: raise / lower / flatten / smooth、rate: 強さ、dt: 秒、target: 平坦にする高さ
// (cx,cz) から r 以内の頂点と重み
// soup: 地形のスープ / an: analyzeTerrain の結果（comp, ground） / opts.lockRail: 線路も動かさない / opts.edgeLocked(x,z): タイルの外周で動かさない点
const Sculpt = class {
  constructor(soup, an, opts = {}) {
    this.soup = soup;
    let p = soup.pos;
    let c = soup.col;
    let T = p.length / 9;
    let key = new Map();
    let vx = [];
    let vy = [];
    let vz = [];
    let refs = [];
    let triV = new Int32Array(T * 3);
    for (let t = 0; t < T; t++) {
      for (let q = 0; q < 3; q++) {
        let o = t * 9 + q * 3;
        let k = `${Math.round(p[o] * 1000)},${Math.round(p[o + 1] * 1000)},${Math.round(p[o + 2] * 1000)}`;
        let id = key.get(k);
        if (id === undefined) {
          id = vx.length;
          key.set(k, id);
          vx.push(p[o]);
          vy.push(p[o + 1]);
          vz.push(p[o + 2]);
          refs.push([]);
        }
        refs[id].push(o + 1);
        triV[t * 3 + q] = id;
      }
    }
    let n = vx.length;
    this.n = n;
    this.x = Float64Array.from(vx);
    this.y = Float64Array.from(vy);
    this.z = Float64Array.from(vz);
    this.y0 = Float64Array.from(vy);
    this.refs = refs;
    this.triV = triV;
    this.T = T;
    // 動かさない頂点
    let lock = new Uint8Array(n);
    let triLock = new Uint8Array(T);
    let lock2 = new Uint8Array(n);
    for (let t = 0; t < T; t++) {
      let o = t * 9;
      if (an && an.comp[t] !== an.ground || LOCK_COLS.some(C => terrainColIs(c, o, C)) || opts.lockRail && terrainRAIL_COLS.some(C => terrainColIs(c, o, C))) {
        triLock[t] = 1;
        for (let q = 0; q < 3; q++) {
          lock[triV[t * 3 + q]] = 1;
        }
      }
    }
    if (opts.edgeLocked) {
      for (let i = 0; i < n; i++) {
        if (opts.edgeLocked(this.x[i], this.z[i])) {
          lock2[i] = 1;
          lock[i] = 1;
        }
      }
    }
    this.triLock = triLock;
    this.vEdge = lock2;
    this.lock = lock;
    // となりの頂点（ならす用）と、頂点を含む三角形
    let nb = Array.from({
      length: n
    }, () => new Set());
    let vt = Array.from({
      length: n
    }, () => []);
    for (let t = 0; t < T; t++) {
      let a = triV[t * 3];
      let b = triV[t * 3 + 1];
      let d = triV[t * 3 + 2];
      nb[a].add(b);
      nb[a].add(d);
      nb[b].add(a);
      nb[b].add(d);
      nb[d].add(a);
      nb[d].add(b);
      vt[a].push(t);
      vt[b].push(t);
      vt[d].push(t);
    }
    this.nb = nb.map(s => Int32Array.from(s));
    this.vt = vt;
    // 頂点の格子（16m）
    this.cell = 16;
    this.grid = new Map();
    for (let i = 0; i < n; i++) {
      let k = Math.floor(this.x[i] / 16) * 100003 + Math.floor(this.z[i] / 16);
      let a = this.grid.get(k);
      if (!a) {
        this.grid.set(k, a = []);
      }
      a.push(i);
    }
    this.touched = new Set();
  }
  setVertex(t, e, i, s) {
    let pos = this.soup.pos;
    let o = Math.floor(e / 16) !== Math.floor(this.x[t] / 16) || Math.floor(s / 16) !== Math.floor(this.z[t] / 16);
    if (o) {
      let a = Math.floor(this.x[t] / 16) * 100003 + Math.floor(this.z[t] / 16);
      let l = this.grid.get(a);
      if (l) {
        l.splice(l.indexOf(t), 1);
      }
    }
    this.x[t] = e;
    this.y[t] = i;
    this.z[t] = s;
    if (o) {
      let a = Math.floor(e / 16) * 100003 + Math.floor(s / 16);
      let l = this.grid.get(a);
      if (!l) {
        this.grid.set(a, l = []);
      }
      l.push(t);
    }
    for (let a of this.refs[t]) {
      pos[a - 1] = e;
      pos[a] = i;
      pos[a + 1] = s;
    }
    this.touched.add(t);
    this.commit();
  }
  edgeTris(t, e) {
    return this.vt[t].filter(i => [this.triV[i * 3], this.triV[i * 3 + 1], this.triV[i * 3 + 2]].includes(e));
  }
  within(cx, cz, r) {
    let out = [];
    let C = this.cell;
    for (let i = Math.floor((cx - r) / C); i <= Math.floor((cx + r) / C); i++) {
      for (let j = Math.floor((cz - r) / C); j <= Math.floor((cz + r) / C); j++) {
        for (let v of this.grid.get(i * 100003 + j) || []) {
          let d = Math.hypot(this.x[v] - cx, this.z[v] - cz);
          if (d >= r) {
            continue;
          }
          let u = d / r;
          let w = (1 - u * u) ** 2;
          out.push([v, w]);
        }
      }
    }
    return out;
  }
  apply(kind, cx, cz, r, rate, dt, target = 0) {
    let vs = this.within(cx, cz, r);
    let moved = 0;
    if (kind === "smooth") {
      let ny = new Map();
      for (let [v, w] of vs) {
        if (this.lock[v]) {
          continue;
        }
        let nbs = this.nb[v];
        if (!nbs.length) {
          continue;
        }
        let s = 0;
        for (let u of nbs) {
          s += this.y[u];
        }
        let avg = s / nbs.length;
        ny.set(v, this.y[v] + (avg - this.y[v]) * Math.min(1, w * rate * 0.6 * dt));
      }
      for (let [v, y] of ny) {
        if (Math.abs(y - this.y[v]) > 0.00001) {
          this.y[v] = y;
          this.touched.add(v);
          moved++;
        }
      }
      return moved;
    }
    for (let [v, w] of vs) {
      if (this.lock[v]) {
        continue;
      }
      let y = this.y[v];
      if (kind === "raise") {
        y += rate * w * dt;
      } else if (kind === "lower") {
        y -= rate * w * dt;
      } else if (kind === "flatten") {
        y += (target - y) * Math.min(1, w * rate * 0.5 * dt);
      }
      if (Math.abs(y - this.y[v]) > 0.00001) {
        this.y[v] = y;
        this.touched.add(v);
        moved++;
      }
    }
    return moved;
  }
  commit() {
    let p = this.soup.pos;
    let nor = this.soup.nor;
    let tris = new Set();
    for (let v of this.touched) {
      for (let o of this.refs[v]) {
        p[o] = this.y[v];
      }
      for (let t of this.vt[v]) {
        tris.add(t);
      }
    }
    for (let t of tris) {
      let o = t * 9;
      let ux = p[o + 3] - p[o];
      let uy = p[o + 4] - p[o + 1];
      let uz = p[o + 5] - p[o + 2];
      let wx = p[o + 6] - p[o];
      let wy = p[o + 7] - p[o + 1];
      let wz = p[o + 8] - p[o + 2];
      // 時計回り（左手系）：法線 = -(u × w)、上向きの面なら y > 0
      let nx = -(uy * wz - uz * wy);
      let ny = -(uz * wx - ux * wz);
      let nz = -(ux * wy - uy * wx);
      // 元の法線と向きをそろえる
      if (nx * nor[o] + ny * nor[o + 1] + nz * nor[o + 2] < 0) {
        nx = -nx;
        ny = -ny;
        nz = -nz;
      }
      let L = Math.hypot(nx, ny, nz) || 1;
      for (let q = 0; q < 3; q++) {
        nor[o + q * 3] = nx / L;
        nor[o + q * 3 + 1] = ny / L;
        nor[o + q * 3 + 2] = nz / L;
      }
    }
    let n = this.touched.size;
    this.touched.clear();
    return n;
  }
  heightNear(x, z, r = 30) {
    let best = null;
    let bd = Infinity;
    for (let [v] of this.within(x, z, r)) {
      let d = Math.hypot(this.x[v] - x, this.z[v] - z);
      if (d < bd) {
        bd = d;
        best = v;
      }
    }
    if (best === null) {
      return null;
    } else {
      return this.y[best];
    }
  }
};
// 木などのインスタンス（<T><p x y z/></T>）の高さを、地面の変化に合わせてずらす。dy(x,z) が null なら動かさない
function shiftInstancesY(text, dy) {
  let moved = 0;
  return {
    text: text.replace(/<p\b([^>]*)\/>/g, (m, attrs) => {
      let x = parseFloat((attrs.match(/\bx="([^"]*)"/) || [])[1]);
      let z = parseFloat((attrs.match(/\bz="([^"]*)"/) || [])[1]);
      let ym = attrs.match(/\by="([^"]*)"/);
      if (!Number.isFinite(x) || !Number.isFinite(z) || !ym) {
        return m;
      }
      let d = dy(x, z);
      if (d === null || Math.abs(d) < 0.005) {
        return m;
      } else {
        moved++;
        return m.replace(/\by="[^"]*"/, `y="${(parseFloat(ym[1]) + d).toFixed(3)}"`);
      }
    }),
    moved
  };
}

function splitEdge(n, t, e, i) {
  let soup = n.soup;
  let r = n.edgeTris(t, e);
  if (!r.length) {
    return null;
  }
  let seen = new Set(r);
  let a = soup.pos.length / 9;
  let l = a + r.length;
  let pos = new Float32Array(l * 9);
  let col = new Uint8Array(l * 9);
  let nor = new Float32Array(l * 9);
  let u = 0;
  let d = (p, g, m) => {
    for (let x = 0; x < 3; x++) {
      pos.set(p[x], u * 9 + x * 3);
      col.set(g, u * 9 + x * 3);
    }
    nor.set(m, u * 9);
    u++;
  };
  for (let p = 0; p < a; p++) {
    if (!seen.has(p)) {
      pos.set(soup.pos.subarray(p * 9, p * 9 + 9), u * 9);
      col.set(soup.col.subarray(p * 9, p * 9 + 9), u * 9);
      nor.set(soup.nor.subarray(p * 9, p * 9 + 9), u * 9);
      u++;
      continue;
    }
    let g = [n.triV[p * 3], n.triV[p * 3 + 1], n.triV[p * 3 + 2]];
    let m = [0, 1, 2].map(S => [soup.pos[p * 9 + S * 3], soup.pos[p * 9 + S * 3 + 1], soup.pos[p * 9 + S * 3 + 2]]);
    let x = [soup.col[p * 9], soup.col[p * 9 + 1], soup.col[p * 9 + 2]];
    let y = soup.nor.subarray(p * 9, p * 9 + 9);
    let _ = -1;
    let M = -1;
    for (let S = 0; S < 3; S++) {
      let A = (S + 1) % 3;
      if (g[S] === t && g[A] === e || g[S] === e && g[A] === t) {
        _ = S;
        M = A;
      }
    }
    let v = m.slice();
    let w = m.slice();
    v[M] = i;
    w[_] = i;
    d(v, x, y);
    d(w, x, y);
  }
  return {
    pos,
    col,
    nor
  };
}

function fillTri(n, t, e, i, s = [77, 77, 62]) {
  let soup = n.soup;
  let o = soup.pos.length / 9;
  let a = null;
  let l = null;
  let c = null;
  for (let [x, y, _] of [[t, e, i], [e, i, t], [i, t, e]]) {
    for (let M of n.edgeTris(x, y)) {
      let v = [n.triV[M * 3], n.triV[M * 3 + 1], n.triV[M * 3 + 2]];
      for (let w = 0; w < 3; w++) {
        if (v[w] === x && v[(w + 1) % 3] === y) {
          a = [y, x, _];
          break;
        } else if (v[w] === y && v[(w + 1) % 3] === x) {
          a = [x, y, _];
          break;
        }
      }
      if (a) {
        l = [soup.col[M * 9], soup.col[M * 9 + 1], soup.col[M * 9 + 2]];
        c = [soup.nor[M * 9], soup.nor[M * 9 + 1], soup.nor[M * 9 + 2]];
        break;
      }
    }
    if (a) {
      break;
    }
  }
  let h = x => [n.x[x], n.y[x], n.z[x]];
  if (!a) {
    a = [t, e, i];
    let x = h(t);
    let y = h(e);
    let _ = h(i);
    if ((y[2] - x[2]) * (_[0] - x[0]) - (y[0] - x[0]) * (_[2] - x[2]) > 0) {
      a = [t, i, e];
    }
  }
  let pos = new Float32Array((o + 1) * 9);
  let col = new Uint8Array((o + 1) * 9);
  let nor = new Float32Array((o + 1) * 9);
  pos.set(soup.pos);
  col.set(soup.col);
  nor.set(soup.nor);
  a.forEach((x, y) => {
    pos.set(h(x), o * 9 + y * 3);
    col.set(l || s, o * 9 + y * 3);
  });
  let p = {
    pos,
    col,
    nor
  };
  terrain_oD(p, o, o + 1);
  let g = o * 9;
  if ((c ? nor[g] * c[0] + nor[g + 1] * c[1] + nor[g + 2] * c[2] : nor[g + 1]) < 0) {
    for (let x = 0; x < 9; x++) {
      nor[g + x] = -nor[g + x];
    }
  }
  return p;
}

function terrain_oD(n, t, e) {
  let pos = n.pos;
  let nor = n.nor;
  for (let r = t; r < e; r++) {
    let o = r * 9;
    let a = pos[o + 3] - pos[o];
    let l = pos[o + 4] - pos[o + 1];
    let c = pos[o + 5] - pos[o + 2];
    let h = pos[o + 6] - pos[o];
    let f = pos[o + 7] - pos[o + 1];
    let u = pos[o + 8] - pos[o + 2];
    let d = -(l * u - c * f);
    let p = -(c * h - a * u);
    let g = -(a * f - l * h);
    let m = Math.hypot(d, p, g) || 1;
    for (let x = 0; x < 3; x++) {
      nor[o + x * 3] = d / m;
      nor[o + x * 3 + 1] = p / m;
      nor[o + x * 3 + 2] = g / m;
    }
  }
}
export { Sculpt, fillTri, shiftInstancesY, splitEdge, terrainRAIL_COLS as RAIL_COLS };
