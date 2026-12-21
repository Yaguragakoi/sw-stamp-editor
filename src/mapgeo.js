
//   座標はタイルの中心が原点（x 東・z 北、メッシュと同じ）
//     4 頂点で 1 本の線分（始点 v1・始点 v0・終点 v0・終点 v1）。0・12・24 … 108 m の 10 本＋空 2 本
//   等高線 × 12：u16 頂点数 → 頂点（float x, y=0, z, w=線に沿った長さ, v=0/1 線の左右）×数
//     何も塗られていないところが深い海
//     0：陸（高さ 0 m 以上）／7・8・9・10：浅い海の帯（-10・-20・-30・-40 m より浅い）／1〜6：地面の種類など（ここでは空）
//   面の層 × 11：u16 頂点数 → 頂点（float x, y=0, z）×数 → u16 添字数 → u16 添字（三角形）×数
// ファイルの形（ゲームの元のファイルを読んで調べたもの）：
//
// ゲーム内の地図（data/tiles/<タイル>_map_geometry.bin）を地形の高さから作る
const FILL_LEVELS = {
  0: 0,
  7: -10,
  8: -20,
  9: -30,
  10: -40
};
const mapgeo_HD = [[[98, 120, 66], 1], [[118, 128, 76], 1], [[62, 86, 50], 1], [[54, 64, 7], 1], [[196, 182, 140], 2], [[190, 145, 98], 2], [[137, 118, 51], 2], [[112, 106, 94], 5], [[88, 62, 45], 5], [[66, 11, 5], 5], [[108, 18, 9], 5], [[155, 75, 34], 5], [[29, 5, 2], 6], [[41, 31, 29], 6]];
function mapgeo_VD(n, t, e) {
  for (let [i, s] of mapgeo_HD) {
    if (Math.abs(i[0] - n) + Math.abs(i[1] - t) + Math.abs(i[2] - e) <= 6) {
      return s;
    }
  }
  return 0;
}

const CONTOURS = [0, 12, 24, 36, 48, 60, 72, 84, 96, 108];
const HALF_W = 2;
// heightAt(x, z)：タイルの座標での地面の高さ（取れなければ null → 深い海あつかい）
// 等高線の太さの半分（m）
function sampleGrid(heightAt, cell = 20) {
  let n = Math.round(1000 / cell);
  let N = n + 1;
  let H = new Float32Array(N * N);
  for (let j = 0; j < N; j++) {
    for (let i = 0; i < N; i++) {
      let h = heightAt(-500 + i * cell, -500 + j * cell);
      H[j * N + i] = h == null || !isFinite(h) ? -1000 : h;
    }
  }
  return {
    n,
    N,
    cell,
    H
  };
}

// マスを 2 枚の三角形に分けて、高さ L 以上のところを塗る三角形（中が全部 L 以上の行は長い四角にまとめる）
function fillLayer(G, L) {
  let {
    n,
    N,
    cell,
    H
  } = G;
  let V = [];
  let I = [];
  let key = new Map();
  let vtx = (x, z) => {
    let k = x.toFixed(2) + "," + z.toFixed(2);
    let id = key.get(k);
    if (id === undefined) {
      id = V.length;
      V.push([x, z]);
      key.set(k, id);
    }
    return id;
  };
  let P = (i, j) => [-500 + i * cell, -500 + j * cell, H[j * N + i]];
  // 上から見て時計回り（ゲームのメッシュと同じ向き）
  let tri = (a, b, c) => {
    let cr = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
    if (Math.abs(cr) < 0.000001) {
      return;
    }
    let A = vtx(a[0], a[1]);
    let C = vtx(b[0], b[1]);
    let B = vtx(c[0], c[1]);
    if (cr > 0) {
      I.push(A, C, B);
    } else {
      I.push(A, B, C);
    }
  };
  // 三角形（[x,z,h]×3）の L 以上の部分（凸多角形）
  let clip = t => {
    let out = [];
    for (let k = 0; k < 3; k++) {
      let p = t[k];
      let q = t[(k + 1) % 3];
      let pin = p[2] >= L;
      let qin = q[2] >= L;
      if (pin) {
        out.push([p[0], p[1]]);
      }
      if (pin !== qin) {
        let u = (L - p[2]) / (q[2] - p[2]);
        out.push([p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u]);
      }
    }
    for (let k = 1; k + 1 < out.length; k++) {
      tri(out[0], out[k], out[k + 1]);
    }
  };
  for (let j = 0; j < n; j++) {
    let run = -1;
    let flush = end => {
      if (run < 0) {
        return;
      }
      let x0 = -500 + run * cell;
      let x1 = -500 + end * cell;
      let z0 = -500 + j * cell;
      let z1 = z0 + cell;
      tri([x0, z0], [x1, z0], [x1, z1]);
      tri([x0, z0], [x1, z1], [x0, z1]);
      run = -1;
    };
    for (let i = 0; i < n; i++) {
      let a = P(i, j);
      let b = P(i + 1, j);
      let c = P(i, j + 1);
      let d = P(i + 1, j + 1);
      if (a[2] >= L && b[2] >= L && c[2] >= L && d[2] >= L) {
        if (run < 0) {
          run = i;
        }
        continue;
      }
      flush(i);
      if (!(a[2] < L) || !(b[2] < L) || !(c[2] < L) || !(d[2] < L)) {
        clip([a, b, d]);
        clip([a, d, c]);
      }
    }
    flush(n);
  }
  return {
    V,
    I
  };
}

function mapgeo_WD(n, t, e) {
  let {
    n: i,
    N,
    cell,
    H
  } = n;
  let V = [];
  let I = [];
  let c = (h, f, u, d) => {
    let p = V.length;
    V.push([h, u], [f, u], [f, d], [h, d]);
    I.push(p, p + 1, p + 2, p, p + 2, p + 3);
  };
  for (let h = 0; h < i; h++) {
    let f = -1;
    let u = d => {
      if (f >= 0) {
        c(-500 + f * cell, -500 + d * cell, -500 + h * cell, -500 + (h + 1) * cell);
      }
      f = -1;
    };
    for (let d = 0; d < i; d++) {
      if (H[h * N + d] >= 0 && H[h * N + d + 1] >= 0 && H[(h + 1) * N + d] >= 0 && H[(h + 1) * N + d + 1] >= 0 && t(-500 + (d + 0.5) * cell, -500 + (h + 0.5) * cell) === e) {
        if (f < 0) {
          f = d;
        }
      } else {
        u(d);
      }
    }
    u(i);
  }
  for (let h = 0; h < I.length; h += 3) {
    let f = V[I[h]];
    let u = V[I[h + 1]];
    let d = V[I[h + 2]];
    if ((u[0] - f[0]) * (d[1] - f[1]) - (u[1] - f[1]) * (d[0] - f[0]) < 0) {
      let p = I[h + 1];
      I[h + 1] = I[h + 2];
      I[h + 2] = p;
    }
  }
  return {
    V,
    I
  };
}

// 高さ L の等高線（つないだ折れ線の列）
function contourLines(G, L) {
  let {
    n,
    N,
    cell,
    H
  } = G;
  let segs = [];
  let P = (i, j) => [-500 + i * cell, -500 + j * cell, H[j * N + i], j * N + i];
  let ek = (p, q) => p[3] < q[3] ? p[3] + "_" + q[3] : q[3] + "_" + p[3];
  let cross = t => {
    let pts = [];
    for (let k = 0; k < 3; k++) {
      let p = t[k];
      let q = t[(k + 1) % 3];
      if (p[2] >= L != q[2] >= L) {
        let u = (L - p[2]) / (q[2] - p[2]);
        pts.push({
          x: p[0] + (q[0] - p[0]) * u,
          z: p[1] + (q[1] - p[1]) * u,
          k: ek(p, q)
        });
      }
    }
    if (pts.length === 2) {
      segs.push(pts);
    }
  };
  for (let j = 0; j < n; j++) {
    for (let i = 0; i < n; i++) {
      let a = P(i, j);
      let b = P(i + 1, j);
      let c = P(i, j + 1);
      let d = P(i + 1, j + 1);
      cross([a, b, d]);
      cross([a, d, c]);
    }
  }
  // 辺の名前でつなぐ
  let at = new Map();
  segs.forEach((s, si) => {
    for (let e of s) {
      if (!at.has(e.k)) {
        at.set(e.k, []);
      }
      at.get(e.k).push(si);
    }
  });
  let used = new Uint8Array(segs.length);
  let lines = [];
  for (let s0 = 0; s0 < segs.length; s0++) {
    if (used[s0]) {
      continue;
    }
    used[s0] = 1;
    let line = [segs[s0][0], segs[s0][1]];
    // 後ろへ、それから前へのばす
    for (let dir of [1, 0]) {
      while (true) {
        let end = dir ? line[line.length - 1] : line[0];
        let nx = (at.get(end.k) || []).find(q => !used[q]);
        if (nx === undefined) {
          break;
        }
        used[nx] = 1;
        let s = segs[nx];
        let o = s[0].k === end.k ? s[1] : s[0];
        if (dir) {
          line.push(o);
        } else {
          line.unshift(o);
        }
      }
    }
    lines.push(line);
  }
  return lines;
}

function lineQuads(lines) {
  let out = [];
  for (let L of lines) {
    let s = 0;
    for (let k = 0; k + 1 < L.length; k++) {
      let a = L[k];
      let b = L[k + 1];
      let dx = b.x - a.x;
      let dz = b.z - a.z;
      let len = Math.hypot(dx, dz);
      if (len < 0.0001) {
        continue;
      }
      let nx = -dz / len * HALF_W;
      let nz = dx / len * HALF_W;
      let s1 = s + len;
      out.push([a.x - nx, a.z - nz, s, 1], [a.x + nx, a.z + nz, s, 0], [b.x + nx, b.z + nz, s1, 0], [b.x - nx, b.z - nz, s1, 1]);
      s = s1;
    }
  }
  return out;
}

// 1 タイル分の map_geometry.bin（ArrayBuffer）
function mapGeometry(heightAt, opt = {}) {
  let G = sampleGrid(heightAt, opt.cell || 20);
  let parts = [];
  let s = opt.kindAt || heightAt.kindAt || null;
  for (let k = 0; k < 11; k++) {
    let lv = FILL_LEVELS[k];
    let V = [];
    let I = [];
    if (lv !== undefined) {
      ({
        V,
        I
      } = fillLayer(G, lv));
    } else if (s && [1, 2, 5, 6].includes(k)) {
      ({
        V,
        I
      } = mapgeo_WD(G, s, k));
    }
    // 入りきらないときは描かない（ふつうは起きない）
    if (V.length > 65535 || I.length > 65535) {
      V = [];
      I = [];
    }
    let b = new ArrayBuffer(2 + V.length * 12 + 2 + I.length * 2);
    let dv = new DataView(b);
    let o = 0;
    dv.setUint16(o, V.length, true);
    o += 2;
    for (let [x, z] of V) {
      dv.setFloat32(o, x, true);
      dv.setFloat32(o + 4, 0, true);
      dv.setFloat32(o + 8, z, true);
      o += 12;
    }
    dv.setUint16(o, I.length, true);
    o += 2;
    for (let i of I) {
      dv.setUint16(o, i, true);
      o += 2;
    }
    parts.push(b);
  }
  for (let k = 0; k < 12; k++) {
    let Q = k < CONTOURS.length ? lineQuads(contourLines(G, CONTOURS[k])) : [];
    if (Q.length > 65532) {
      Q = Q.slice(0, 65532);
    }
    let b = new ArrayBuffer(2 + Q.length * 20);
    let dv = new DataView(b);
    let o = 0;
    dv.setUint16(o, Q.length, true);
    o += 2;
    for (let [x, z, w, v] of Q) {
      dv.setFloat32(o, x, true);
      dv.setFloat32(o + 4, 0, true);
      dv.setFloat32(o + 8, z, true);
      dv.setFloat32(o + 12, w, true);
      dv.setFloat32(o + 16, v, true);
      o += 20;
    }
    parts.push(b);
  }
  let total = parts.reduce((s, b) => s + b.byteLength, 0);
  let out = new Uint8Array(total);
  let o = 0;
  for (let b of parts) {
    out.set(new Uint8Array(b), o);
    o += b.byteLength;
  }
  return out.buffer;
}

function mapgeo_Yu(n, t = 20) {
  let e = Math.round(1000 / t);
  let i = e + 1;
  let s = new Float32Array(i * i).fill(-1000);
  let r = new Uint8Array(i * i);
  for (let a of n) {
    let pos = a.pos;
    let idx = a.idx;
    let col = a.col;
    let dx = a.dx || 0;
    let dy = a.dy || 0;
    let dz = a.dz || 0;
    let p = idx ? idx.length : pos.length / 3;
    for (let g = 0; g + 2 < p; g += 3) {
      let m = (idx ? idx[g] : g) * 3;
      let x = (idx ? idx[g + 1] : g + 1) * 3;
      let y = (idx ? idx[g + 2] : g + 2) * 3;
      let _ = pos[m] + dx;
      let M = pos[m + 2] + dz;
      let v = pos[x] + dx;
      let w = pos[x + 2] + dz;
      let S = pos[y] + dx;
      let A = pos[y + 2] + dz;
      let b = pos[m + 1] + dy;
      let E = pos[x + 1] + dy;
      let R = pos[y + 1] + dy;
      let C = (w - A) * (_ - S) + (S - v) * (M - A);
      if (Math.abs(C) < 1e-9) {
        continue;
      }
      let P = Math.max(0, Math.ceil((Math.min(_, v, S) + 500) / t));
      let I = Math.min(e, Math.floor((Math.max(_, v, S) + 500) / t));
      let z = Math.max(0, Math.ceil((Math.min(M, w, A) + 500) / t));
      let L = Math.min(e, Math.floor((Math.max(M, w, A) + 500) / t));
      for (let k = z; k <= L; k++) {
        for (let N = P; N <= I; N++) {
          let Z = -500 + N * t;
          let O = -500 + k * t;
          let U = ((w - A) * (Z - S) + (S - v) * (O - A)) / C;
          let X = ((A - M) * (Z - S) + (_ - S) * (O - A)) / C;
          let $ = 1 - U - X;
          if (U < -0.000001 || X < -0.000001 || $ < -0.000001) {
            continue;
          }
          let V = U * b + X * E + $ * R;
          let j = k * i + N;
          if (V > s[j]) {
            s[j] = V;
            r[j] = col ? mapgeo_VD(col[m], col[m + 1], col[m + 2]) : 0;
          }
        }
      }
    }
  }
  let o = (a, l) => {
    let c = Math.round((a + 500) / t);
    let h = Math.round((l + 500) / t);
    if (c < 0 || h < 0 || c > e || h > e) {
      return null;
    }
    let f = s[h * i + c];
    if (f <= -999) {
      return null;
    } else {
      return f;
    }
  };
  o.kindAt = (a, l) => {
    let c = Math.round((a + 500) / t);
    let h = Math.round((l + 500) / t);
    if (c < 0 || h < 0 || c > e || h > e) {
      return 0;
    } else {
      return r[h * i + c];
    }
  };
  return o;
}
export { mapGeometry, mapgeo_Yu };
