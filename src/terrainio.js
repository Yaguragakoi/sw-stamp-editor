
// OBJ：v x y z [r g b]（Blender の「カラー属性」付きの書き出しは頂点の後ろに色が付く）、f は多角形も三角形に分ける
// ---------- 読み込み ----------
//   ・張り出し（崖の裏・洞窟）は表せない。上から見て一番高い面を使う
//   ・どんなメッシュでもタイルの継ぎ目がぴったり合い、頂点の数も一定に収まる（重くならない）
// 取り込みは、メッシュを上から見た格子（cell m おき）で高さを拾い直し、タイルごとの地形の三角形を作る。
//
//   「Z が上」で書き出した OBJ は、ファイル (x, y, z) → ゲーム (x, z, y)。
//   ゲーム (x, y, z) ⇔ ファイル (x, y, -z)。Blender の中では X が東、Y が北、Z が上に見える。
// ファイルの座標：glTF・OBJ ともに右手系・y が上として読み書きする（Blender の既定の書き出し・読み込みと同じ）。
// ゲームの座標：x が東、y が上、z が北（左手系）。タイル 1 枚は 1000 m 四方で、中心が原点。
//
// Blender との地形のやり取り（取り込み・書き出し）
function parseOBJ(text) {
  let V = [];
  let VC = [];
  let pos = [];
  let col = [];
  let hasCol = false;
  for (let line of text.split(/\r?\n/)) {
    if (line.startsWith("v ")) {
      let a = line.trim().split(/\s+/).slice(1).map(Number);
      V.push([a[0], a[1], a[2]]);
      if (a.length >= 6) {
        hasCol = true;
        VC.push([a[3], a[4], a[5]]);
      } else {
        VC.push(null);
      }
    } else if (line.startsWith("f ")) {
      let idx = line.trim().split(/\s+/).slice(1).map(s => {
        let i = parseInt(s.split("/")[0], 10);
        if (i < 0) {
          return V.length + i;
        } else {
          return i - 1;
        }
      });
      for (let k = 1; k + 1 < idx.length; k++) {
        for (let i of [idx[0], idx[k], idx[k + 1]]) {
          let p = V[i];
          if (!p) {
            throw new Error("OBJ の面が、無い頂点を指しています");
          }
          pos.push(p[0], p[1], p[2]);
          let c = VC[i];
          col.push(...(c ? c.map(x => Math.round(Math.max(0, Math.min(1, x > 1 ? x / 255 : x)) * 255)) : [128, 128, 128]));
        }
      }
    }
  }
  if (!pos.length) {
    throw new Error("OBJ に面（f）がありません");
  }
  return {
    pos: new Float32Array(pos),
    col: hasCol ? new Uint8Array(col) : null
  };
}

// glb（glTF のバイナリ）：全部のメッシュを、ノードの位置・回転・拡大をかけて三角形の並びにする。色は COLOR_0
function parseGLB(buf) {
  let dv = new DataView(buf);
  if (dv.getUint32(0, true) !== 1179937895) {
    throw new Error("glb ではありません（.gltf は「glTF バイナリ（.glb）」で書き出してください）");
  }
  let o = 12;
  let json = null;
  let bin = null;
  while (o < buf.byteLength) {
    let len = dv.getUint32(o, true);
    let type = dv.getUint32(o + 4, true);
    if (type === 1313821514) {
      json = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, o + 8, len)));
    } else if (type === 5130562) {
      bin = new DataView(buf, o + 8, len);
    }
    o += 8 + len;
  }
  if (!json || !bin) {
    throw new Error("glb の中身が読めません");
  }
  let NC = {
    SCALAR: 1,
    VEC2: 2,
    VEC3: 3,
    VEC4: 4,
    MAT4: 16
  };
  let read = ai => {
    let a = json.accessors[ai];
    let bv = json.bufferViews[a.bufferView];
    let n = NC[a.type];
    let cnt = a.count;
    let base = (bv.byteOffset || 0) + (a.byteOffset || 0);
    let size = {
      5120: 1,
      5121: 1,
      5122: 2,
      5123: 2,
      5125: 4,
      5126: 4
    }[a.componentType];
    let stride = bv.byteStride || size * n;
    let out = new Float32Array(cnt * n);
    let get = {
      5126: p => bin.getFloat32(p, true),
      5125: p => bin.getUint32(p, true),
      5123: p => bin.getUint16(p, true),
      5121: p => bin.getUint8(p),
      5122: p => bin.getInt16(p, true),
      5120: p => bin.getInt8(p)
    }[a.componentType];
    let norm = a.normalized && {
      5121: 255,
      5123: 65535,
      5120: 127,
      5122: 32767
    }[a.componentType] || 1;
    for (let i = 0; i < cnt; i++) {
      for (let k = 0; k < n; k++) {
        out[i * n + k] = get(base + i * stride + k * size) / norm;
      }
    }
    return {
      data: out,
      n
    };
  };
  let mul = (A, B) => {
    let C = new Array(16).fill(0);
    for (let r = 0; r < 4; r++) {
      for (let c = 0; c < 4; c++) {
        for (let k = 0; k < 4; k++) {
          C[c * 4 + r] += A[k * 4 + r] * B[c * 4 + k];
        }
      }
    }
    return C;
  };
  let local = nd => {
    if (nd.matrix) {
      return nd.matrix.slice();
    }
    let [tx, ty, tz] = nd.translation || [0, 0, 0];
    let [qx, qy, qz, qw] = nd.rotation || [0, 0, 0, 1];
    let [sx, sy, sz] = nd.scale || [1, 1, 1];
    let R = [1 - (qy * qy + qz * qz) * 2, (qx * qy + qz * qw) * 2, (qx * qz - qy * qw) * 2, 0, (qx * qy - qz * qw) * 2, 1 - (qx * qx + qz * qz) * 2, (qy * qz + qx * qw) * 2, 0, (qx * qz + qy * qw) * 2, (qy * qz - qx * qw) * 2, 1 - (qx * qx + qy * qy) * 2, 0, 0, 0, 0, 1];
    for (let k = 0; k < 3; k++) {
      R[k] *= sx;
      R[4 + k] *= sy;
      R[8 + k] *= sz;
    }
    R[12] = tx;
    R[13] = ty;
    R[14] = tz;
    return R;
  };
  let pos = [];
  let col = [];
  let hasCol = false;
  let visit = (ni, parent) => {
    let nd = json.nodes[ni];
    let M = mul(parent, local(nd));
    if (nd.mesh !== undefined) {
      for (let pr of json.meshes[nd.mesh].primitives) {
        // 三角形だけ
        if (pr.mode !== undefined && pr.mode !== 4) {
          continue;
        }
        let P = read(pr.attributes.POSITION);
        let C = pr.attributes.COLOR_0 !== undefined ? read(pr.attributes.COLOR_0) : null;
        if (C) {
          hasCol = true;
        }
        let I = pr.indices !== undefined ? read(pr.indices).data : null;
        let cnt = I ? I.length : P.data.length / 3;
        for (let k = 0; k < cnt; k++) {
          let i = I ? I[k] : k;
          let x = P.data[i * 3];
          let y = P.data[i * 3 + 1];
          let z = P.data[i * 3 + 2];
          pos.push(M[0] * x + M[4] * y + M[8] * z + M[12], M[1] * x + M[5] * y + M[9] * z + M[13], M[2] * x + M[6] * y + M[10] * z + M[14]);
          if (C) {
            for (let a = 0; a < 3; a++) {
              col.push(Math.round(Math.max(0, Math.min(1, C.data[i * C.n + a])) * 255));
            }
          } else {
            col.push(128, 128, 128);
          }
        }
      }
    }
    for (let c of nd.children || []) {
      visit(c, M);
    }
  };
  let I4 = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  let scene = json.scenes ? json.scenes[json.scene || 0] : {
    nodes: json.nodes.map((_, i) => i)
  };
  for (let ni of scene.nodes) {
    visit(ni, I4);
  }
  if (!pos.length) {
    throw new Error("glb に三角形のメッシュがありません");
  }
  // glTF の色は線形。ゲームの色（sRGB）に直す
  let toS = c => {
    let x = c / 255;
    let s = x <= 0.0031308 ? x * 12.92 : Math.pow(x, 1 / 2.4) * 1.055 - 0.055;
    return Math.round(s * 255);
  };
  return {
    pos: new Float32Array(pos),
    col: hasCol ? Uint8Array.from(col, toS) : null
  };
}

// ファイルの座標 → ゲームの座標（その場で書き換える）
function toGame(m, zUp = false) {
  let P = m.pos;
  for (let i = 0; i < P.length; i += 3) {
    let x = P[i];
    let y = P[i + 1];
    let z = P[i + 2];
    if (zUp) {
      P[i] = x;
      P[i + 1] = z;
      P[i + 2] = y;
    } else {
      P[i] = x;
      P[i + 1] = y;
      P[i + 2] = -z;
    }
  }
  return m;
}

function bbox(P) {
  let b = {
    x0: Infinity,
    x1: -Infinity,
    y0: Infinity,
    y1: -Infinity,
    z0: Infinity,
    z1: -Infinity
  };
  for (let i = 0; i < P.length; i += 3) {
    let x = P[i];
    let y = P[i + 1];
    let z = P[i + 2];
    if (x < b.x0) {
      b.x0 = x;
    }
    if (x > b.x1) {
      b.x1 = x;
    }
    if (y < b.y0) {
      b.y0 = y;
    }
    if (y > b.y1) {
      b.y1 = y;
    }
    if (z < b.z0) {
      b.z0 = z;
    }
    if (z > b.z1) {
      b.z1 = z;
    }
  }
  return b;
}

//   rect：選んだ範囲（ゲームの座標。タイルの外枠）。hMul：高さの倍率。結果の座標はその場で書き換える
// 置き方：mode = 'center'（原寸で、選んだ範囲の真ん中に）・'fit'（選んだ範囲に合わせて拡大縮小）・'abs'（座標そのまま：書き出したものを戻す）
function place(m, mode, rect, hMul = 1) {
  let P = m.pos;
  let b = bbox(P);
  let s = 1;
  let dx = 0;
  let dz = 0;
  if (mode === "fit") {
    s = Math.min((rect.x1 - rect.x0) / Math.max(0.000001, b.x1 - b.x0), (rect.z1 - rect.z0) / Math.max(0.000001, b.z1 - b.z0));
  }
  if (mode !== "abs") {
    dx = (rect.x0 + rect.x1) / 2 - (b.x0 + b.x1) / 2 * s;
    dz = (rect.z0 + rect.z1) / 2 - (b.z0 + b.z1) / 2 * s;
  }
  for (let i = 0; i < P.length; i += 3) {
    P[i] = P[i] * s + dx;
    P[i + 1] = P[i + 1] * s * hMul;
    P[i + 2] = P[i + 2] * s + dz;
  }
  return {
    scale: s,
    bbox: bbox(P)
  };
}

// rect（ゲームの座標）の中を cell m おきの格子にして、上から見て一番高い面の高さと色を拾う
// ---------- 格子で高さを拾い直す ----------
function rasterize(m, rect, cell) {
  let NX = Math.round((rect.x1 - rect.x0) / cell) + 1;
  let NZ = Math.round((rect.z1 - rect.z0) / cell) + 1;
  let H = new Float32Array(NX * NZ).fill(NaN);
  let C = new Uint8Array(NX * NZ * 3);
  let P = m.pos;
  let K = m.col;
  for (let t = 0; t < P.length; t += 9) {
    let ax = P[t];
    let ay = P[t + 1];
    let az = P[t + 2];
    let bx = P[t + 3];
    let by = P[t + 4];
    let bz = P[t + 5];
    let cx = P[t + 6];
    let cy = P[t + 7];
    let cz = P[t + 8];
    let det = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz);
    // 真横から見た面
    if (Math.abs(det) < 1e-9) {
      continue;
    }
    let i0 = Math.max(0, Math.ceil((Math.min(ax, bx, cx) - rect.x0) / cell - 0.000001));
    let i1 = Math.min(NX - 1, Math.floor((Math.max(ax, bx, cx) - rect.x0) / cell + 0.000001));
    let j0 = Math.max(0, Math.ceil((Math.min(az, bz, cz) - rect.z0) / cell - 0.000001));
    let j1 = Math.min(NZ - 1, Math.floor((Math.max(az, bz, cz) - rect.z0) / cell + 0.000001));
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        let x = rect.x0 + i * cell;
        let z = rect.z0 + j * cell;
        let u = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / det;
        let v = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / det;
        let w = 1 - u - v;
        if (u < -0.000001 || v < -0.000001 || w < -0.000001) {
          continue;
        }
        let y = u * ay + v * by + w * cy;
        let q = j * NX + i;
        if (!(y <= H[q]) && (H[q] = y, K)) {
          for (let a = 0; a < 3; a++) {
            C[q * 3 + a] = Math.round(u * K[t + a] + v * K[t + 3 + a] + w * K[t + 6 + a]);
          }
        }
      }
    }
  }
  return {
    NX,
    NZ,
    cell,
    x0: rect.x0,
    z0: rect.z0,
    H,
    C,
    hasCol: !!K
  };
}

// ---------- タイルの三角形 ----------
const terrainioCOLS = {
  sea: [150, 140, 112],
  beach: [196, 182, 140],
  grass: [98, 120, 66],
  field: [118, 128, 76],
  forest: [62, 86, 50],
  rock: [112, 106, 94],
  snow: [236, 238, 240]
};
// 高さと傾きから地面の種類を決める（実在の地形と同じ色）。高さはゲームの m
function autoColor(ys, c) {
  let lo = Math.min(...ys);
  let hi = Math.max(...ys);
  let slope = (hi - lo) / c;
  let avg = (ys[0] + ys[1] + ys[2]) / 3;
  if (hi < 0) {
    return terrainioCOLS.sea;
  } else if (lo < 1.2) {
    return terrainioCOLS.beach;
  } else if (avg > 900) {
    return terrainioCOLS.snow;
  } else if (slope > 0.9 || avg > 600) {
    return terrainioCOLS.rock;
  } else if (avg < 8) {
    return terrainioCOLS.field;
  } else if (avg < 40 && slope < 0.25) {
    return terrainioCOLS.grass;
  } else {
    return terrainioCOLS.forest;
  }
}

//   colorMode：'auto'（高さと傾きから塗る）・'keep'（ファイルの色のまま）。拾えなかった所は seaDepth の深さの海底にする
// 格子 G から、中心が (cx, cz) のタイル 1 枚の三角形を作る（タイルの座標：中心が原点）
function terrainioTileSoup(G, cx, cz, {
  colorMode = "auto",
  seaDepth = 30
} = {}) {
  let c = G.cell;
  let n = Math.round(1000 / c);
  let i0 = Math.round((cx - 500 - G.x0) / c);
  let j0 = Math.round((cz - 500 - G.z0) / c);
  let pos = [];
  let col = [];
  let nor = [];
  let covered = 0;
  let Pt = (a, b) => {
    let i = i0 + a;
    let j = j0 + b;
    let q = j * G.NX + i;
    let h = G.H[q];
    let ok = Number.isFinite(h);
    if (ok) {
      covered++;
    }
    return [-500 + a * c, ok ? h : -seaDepth, -500 + b * c, q, ok];
  };
  let keep = colorMode === "keep" && G.hasCol;
  let tri = (A, B, C) => {
    let u = [B[0] - A[0], B[1] - A[1], B[2] - A[2]];
    let v = [C[0] - A[0], C[1] - A[1], C[2] - A[2]];
    let N = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
    let l = Math.hypot(...N) || 1;
    N = N.map(x => x / l);
    let t = [A, B, C];
    if (N[1] < 0) {
      t = [A, C, B];
      N = N.map(x => -x);
    }
    // 左手系：上向きの面は逆順に（real.js・road.js と同じ並び）
    t = [t[0], t[2], t[1]];
    let cl;
    if (!A[4] && !B[4] && !C[4]) {
      cl = terrainioCOLS.sea;
    } else if (keep) {
      cl = [0, 1, 2].map(k => Math.round((G.C[A[3] * 3 + k] + G.C[B[3] * 3 + k] + G.C[C[3] * 3 + k]) / 3));
    } else {
      cl = autoColor([A[1], B[1], C[1]], c);
    }
    for (let p of t) {
      pos.push(p[0], p[1], p[2]);
      col.push(...cl);
      nor.push(...N);
    }
  };
  let row = [];
  for (let b = 0; b <= n; b++) {
    let r = [];
    for (let a = 0; a <= n; a++) {
      r.push(Pt(a, b));
    }
    row.push(r);
  }
  for (let b = 0; b < n; b++) {
    for (let a = 0; a < n; a++) {
      let p00 = row[b][a];
      let p10 = row[b][a + 1];
      let p01 = row[b + 1][a];
      let p11 = row[b + 1][a + 1];
      if ((a + b) % 2) {
        tri(p00, p10, p11);
        tri(p00, p11, p01);
      } else {
        tri(p00, p10, p01);
        tri(p10, p11, p01);
      }
    }
  }
  return {
    soup: {
      pos: new Float32Array(pos),
      col: new Uint8Array(col),
      nor: new Float32Array(nor)
    },
    covered: covered / ((n + 1) * (n + 1))
  };
}

//   同じ位置の頂点はつなげる（Blender で引っ張っても裂けないように）。色は頂点ごと（最初に出てきた面の色）
// parts：[{ pos, col（三角形の並び。タイルの座標）, ox, oz（タイルの中心のゲーム座標）}]
// ---------- 書き出し（glb） ----------
function exportGLB(parts, {
  name = "terrain"
} = {}) {
  let key = new Map();
  let V = [];
  let K = [];
  let I = [];
  // 1 cm 単位でまとめる
  let q = x => Math.round(x * 100);
  for (let pt of parts) {
    let P = pt.pos;
    let C = pt.col;
    for (let t = 0; t < P.length; t += 9) {
      let tri = [];
      for (let k = 0; k < 3; k++) {
        let x = P[t + k * 3] + pt.ox;
        let y = P[t + k * 3 + 1];
        let z = P[t + k * 3 + 2] + pt.oz;
        let s = q(x) + "," + q(y) + "," + q(z);
        let id = key.get(s);
        if (id === undefined) {
          id = V.length / 3;
          key.set(s, id);
          V.push(x, y, -z);
          K.push(C[t + k * 3], C[t + k * 3 + 1], C[t + k * 3 + 2], 255);
        }
        tri.push(id);
      }
      if (tri[0] !== tri[1] && tri[1] !== tri[2] && tri[0] !== tri[2]) {
        // ゲームは左手系（表は時計回り）。z を反転したので、右手系の反時計回りにそのままなる
        I.push(tri[0], tri[1], tri[2]);
      }
    }
  }
  let nv = V.length / 3;
  let pos = new Float32Array(V);
  let col = new Uint8Array(K);
  let idx = new Uint32Array(I);
  let b = bbox(pos);
  let pad4 = n => n + 3 & -4;
  let oPos = 0;
  let oCol = pad4(pos.byteLength);
  let oIdx = oCol + pad4(col.byteLength);
  let total = oIdx + pad4(idx.byteLength);
  let bin = new Uint8Array(total);
  bin.set(new Uint8Array(pos.buffer), oPos);
  bin.set(col, oCol);
  bin.set(new Uint8Array(idx.buffer), oIdx);
  let json = {
    asset: {
      version: "2.0",
      generator: "SW マップエディタ（地形の書き出し）"
    },
    scene: 0,
    scenes: [{
      nodes: [0]
    }],
    nodes: [{
      name,
      mesh: 0,
      extras: {
        sw_editor: "terrain",
        coords: "game x = X, game z = -Z (file)"
      }
    }],
    meshes: [{
      name,
      primitives: [{
        attributes: {
          POSITION: 0,
          COLOR_0: 1
        },
        indices: 2,
        mode: 4
      }]
    }],
    buffers: [{
      byteLength: total
    }],
    bufferViews: [{
      buffer: 0,
      byteOffset: oPos,
      byteLength: pos.byteLength,
      target: 34962
    }, {
      buffer: 0,
      byteOffset: oCol,
      byteLength: col.byteLength,
      target: 34962
    }, {
      buffer: 0,
      byteOffset: oIdx,
      byteLength: idx.byteLength,
      target: 34963
    }],
    accessors: [{
      bufferView: 0,
      componentType: 5126,
      count: nv,
      type: "VEC3",
      min: [b.x0, b.y0, b.z0],
      max: [b.x1, b.y1, b.z1]
    }, {
      bufferView: 1,
      componentType: 5121,
      normalized: true,
      count: nv,
      type: "VEC4"
    }, {
      bufferView: 2,
      componentType: 5125,
      count: idx.length,
      type: "SCALAR"
    }]
  };
  // 色は sRGB のまま入れている。glTF の色は線形なので、ゲームの色に近く見えるよう線形に直す
  for (let i = 0; i < col.length; i++) {
    if (i % 4 !== 3) {
      let s = col[i] / 255;
      let l = s <= 0.04045 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
      bin[oCol + i] = Math.round(l * 255);
    }
  }
  let js = new TextEncoder().encode(JSON.stringify(json));
  let jl = pad4(js.length);
  let jb = new Uint8Array(jl).fill(32);
  jb.set(js);
  js = jb;
  let out = new ArrayBuffer(20 + jl + 8 + total);
  let dv = new DataView(out);
  let u8 = new Uint8Array(out);
  dv.setUint32(0, 1179937895, true);
  dv.setUint32(4, 2, true);
  dv.setUint32(8, out.byteLength, true);
  dv.setUint32(12, jl, true);
  dv.setUint32(16, 1313821514, true);
  u8.set(js, 20);
  dv.setUint32(20 + jl, total, true);
  dv.setUint32(24 + jl, 5130562, true);
  u8.set(bin, 28 + jl);
  return {
    buf: out,
    vertices: nv,
    triangles: idx.length / 3
  };
}
export { bbox, exportGLB, parseGLB, parseOBJ, place, rasterize, terrainioTileSoup, toGame, terrainioTileSoup as tileSoup };
