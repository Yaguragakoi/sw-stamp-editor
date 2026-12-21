
// 見た目 S と当たり判定 P（どちらも {pos, col, nor} の三角形の並び）を返す
// どれも「足もと中央が原点」、正面が +Z、上が +Y。少し下まで基礎があるので、多少の坂にも置ける
// 街の建物アセット（外観だけ・中身なし）
const soup = () => ({
  pos: [],
  col: [],
  nor: []
});
// 面（四角形 q、外向きの法線 n）を三角形 2 枚で足す
function townQuad(S, q, n, col) {
  for (let tri of [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]) {
    let u = [0, 1, 2].map(k => tri[1][k] - tri[0][k]);
    let v = [0, 1, 2].map(k => tri[2][k] - tri[0][k]);
    let c = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
    if (Math.hypot(...c) < 1e-9) {
      continue;
    }
    let t = c[0] * n[0] + c[1] * n[1] + c[2] * n[2] > 0 ? [tri[0], tri[2], tri[1]] : tri;
    for (let P of t) {
      S.pos.push(...P);
      S.col.push(...col);
      S.nor.push(...n);
    }
  }
}

function tri(S, a, b, c, n, col) {
  townQuad(S, [a, b, c, c], n, col);
}

const nrm = v => {
  let l = Math.hypot(...v) || 1;
  return v.map(x => x / l);
};
function townBox(S, x0, x1, y0, y1, z0, z1, col, bottom = false) {
  townQuad(S, [[x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1]], [0, 1, 0], col);
  if (bottom) {
    townQuad(S, [[x0, y0, z0], [x0, y0, z1], [x1, y0, z1], [x1, y0, z0]], [0, -1, 0], col);
  }
  townQuad(S, [[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], [0, 0, 1], col);
  townQuad(S, [[x0, y0, z0], [x0, y1, z0], [x1, y1, z0], [x1, y0, z0]], [0, 0, -1], col);
  townQuad(S, [[x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [x1, y0, z1]], [1, 0, 0], col);
  townQuad(S, [[x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0]], [-1, 0, 0], col);
}

// 当たり判定にも入れる箱
function solid(B, x0, x1, y0, y1, z0, z1, col) {
  townBox(B.S, x0, x1, y0, y1, z0, z1, col);
  townBox(B.P, x0, x1, y0, y1, z0, z1, col, true);
}

// 箱の 4 面（u：壁に沿う向き、n：外向き）。f: 'F' 正面(+Z) 'B' 背面 'R' 右(+X) 'L' 左
function face(x0, x1, z0, z1, f) {
  if (f === "F") {
    return {
      o: [x0, 0, z1],
      u: [1, 0, 0],
      n: [0, 0, 1],
      w: x1 - x0
    };
  } else if (f === "B") {
    return {
      o: [x1, 0, z0],
      u: [-1, 0, 0],
      n: [0, 0, -1],
      w: x1 - x0
    };
  } else if (f === "R") {
    return {
      o: [x1, 0, z1],
      u: [0, 0, -1],
      n: [1, 0, 0],
      w: z1 - z0
    };
  } else {
    return {
      o: [x0, 0, z0],
      u: [0, 0, 1],
      n: [-1, 0, 0],
      w: z1 - z0
    };
  }
}

const fp = (F, u, v, d) => [0, 1, 2].map(k => F.o[k] + F.u[k] * u + (k === 1 ? v : 0) + F.n[k] * d);
// 壁から出っ張る板（u0..u1 × v0..v1、壁からの距離 d0..d1）
function panel(S, F, u0, u1, v0, v1, d0, d1, col) {
  townQuad(S, [fp(F, u0, v0, d1), fp(F, u1, v0, d1), fp(F, u1, v1, d1), fp(F, u0, v1, d1)], F.n, col);
  if (!(d1 - d0 < 0.001)) {
    townQuad(S, [fp(F, u0, v1, d0), fp(F, u1, v1, d0), fp(F, u1, v1, d1), fp(F, u0, v1, d1)], [0, 1, 0], col);
    townQuad(S, [fp(F, u0, v0, d0), fp(F, u1, v0, d0), fp(F, u1, v0, d1), fp(F, u0, v0, d1)], [0, -1, 0], col);
    townQuad(S, [fp(F, u1, v0, d0), fp(F, u1, v1, d0), fp(F, u1, v1, d1), fp(F, u1, v0, d1)], F.u, col);
    townQuad(S, [fp(F, u0, v0, d0), fp(F, u0, v1, d0), fp(F, u0, v1, d1), fp(F, u0, v0, d1)], F.u.map(x => -x), col);
  }
}

// 窓：枠・ガラス・水切り。cross=true なら十字の桟
function windowAt(S, F, uc, v0, w, h, C, opt = {}) {
  let u0 = uc - w / 2;
  let u1 = uc + w / 2;
  panel(S, F, u0, u1, v0, v0 + h, 0, 0.02, C.glass);
  panel(S, F, u0 - 0.07, u1 + 0.07, v0 + h, v0 + h + 0.07, 0, 0.07, C.frame);
  panel(S, F, u0 - 0.07, u1 + 0.07, v0 - 0.07, v0, 0, 0.07, C.frame);
  panel(S, F, u0 - 0.07, u0, v0, v0 + h, 0, 0.07, C.frame);
  panel(S, F, u1, u1 + 0.07, v0, v0 + h, 0, 0.07, C.frame);
  if (opt.mull !== false && w > 1) {
    for (let k = 1; k < Math.round(w / 0.9); k++) {
      let u = u0 + w * k / Math.round(w / 0.9);
      panel(S, F, u - 0.025, u + 0.025, v0, v0 + h, 0, 0.05, C.frame);
    }
  }
  if (opt.cross) {
    panel(S, F, u0, u1, v0 + h * 0.5 - 0.02, v0 + h * 0.5 + 0.02, 0, 0.05, C.frame);
  }
  if (opt.sill !== false) {
    panel(S, F, u0 - 0.1, u1 + 0.1, v0 - 0.07 - 0.05, v0 - 0.07, 0, 0.16, C.sill || C.frame);
  }
  if (opt.shutter) {
    panel(S, F, u1 + 0.07, u1 + 0.07 + w * 0.5, v0 - 0.05, v0 + h + 0.05, 0, 0.06, opt.shutter);
  }
}

function doorAt(S, F, uc, w, h, C, col, panel2 = 0) {
  panel(S, F, uc - w / 2, uc + w / 2, panel2 + 0.02, panel2 + h, 0, 0.03, col || C.door);
  panel(S, F, uc - w / 2 - 0.08, uc + w / 2 + 0.08, panel2 + h, panel2 + h + 0.08, 0, 0.08, C.frame);
  panel(S, F, uc - w / 2 - 0.08, uc - w / 2, panel2, panel2 + h, 0, 0.08, C.frame);
  panel(S, F, uc + w / 2, uc + w / 2 + 0.08, panel2, panel2 + h, 0, 0.08, C.frame);
  // 取っ手
  panel(S, F, uc + w / 2 - 0.18, uc + w / 2 - 0.12, panel2 + h * 0.45, panel2 + h * 0.52, 0.03, 0.09, [190, 180, 150]);
}

// シャッター（横すじ入り）
function shutterAt(S, F, u0, u1, v0, v1, col) {
  panel(S, F, u0, u1, v0, v1, 0, 0.04, col);
  let dk = col.map(c => Math.round(c * 0.8));
  for (let v = v0 + 0.15; v < v1 - 0.05; v += 0.15) {
    panel(S, F, u0 + 0.02, u1 - 0.02, v, v + 0.03, 0.04, 0.06, dk);
  }
  // シャッターボックス
  panel(S, F, u0 - 0.1, u1 + 0.1, v1, v1 + 0.45, 0, 0.3, col.map(c => Math.round(c * 0.9)));
}

// 切妻屋根（棟は X 向き）。x0..x1, z0..z1 は壁の外側、ye は軒の高さ、h は棟までの高さ、o は軒の出、t は厚み
function gable(B, x0, x1, z0, z1, ye, h, o, C, t = 0.18) {
  let S = B.S;
  let D = (z1 - z0) / 2;
  let zc = (z0 + z1) / 2;
  let k = h / D;
  let X0 = x0 - o;
  let X1 = x1 + o;
  let yr = ye + h;
  for (let s of [1, -1]) {
    let ze = s > 0 ? z1 + o : z0 - o;
    let yo = ye - k * o;
    let n = nrm([0, 1, k * s]);
    townQuad(S, [[X0, yo, ze], [X1, yo, ze], [X1, yr, zc], [X0, yr, zc]], n, C.roof);
    townQuad(S, [[X0, yo - t, ze], [X1, yo - t, ze], [X1, yr - t, zc], [X0, yr - t, zc]], n.map(x => -x), C.soffit);
    townQuad(S, [[X0, yo - t, ze], [X1, yo - t, ze], [X1, yo, ze], [X0, yo, ze]], [0, 0, s], C.fascia);
    for (let X of [X0, X1]) {
      townQuad(S, [[X, yo - t, ze], [X, yr - t, zc], [X, yr, zc], [X, yo, ze]], [X === X0 ? -1 : 1, 0, 0], C.fascia);
    }
    townQuad(B.P, [[X0, yo, ze], [X1, yo, ze], [X1, yr, zc], [X0, yr, zc]], n, C.roof);
    // 小屋裏のふた
    townQuad(S, [[x0, ye, s > 0 ? z1 : z0], [x1, ye, s > 0 ? z1 : z0], [x1, yr - t * 1.5, zc], [x0, yr - t * 1.5, zc]], n, C.soffit);
  }
  // 棟包み
  townBox(S, X0, X1, yr - 0.02, yr + 0.12, zc - 0.16, zc + 0.16, C.ridge || C.roof);
  // 妻壁（三角）
  for (let X of [x0, x1]) {
    let n = [X === x0 ? -1 : 1, 0, 0];
    tri(S, [X, ye, z0], [X, ye, z1], [X, yr - t, zc], n, C.gableWall || C.wall);
    tri(B.P, [X, ye, z0], [X, ye, z1], [X, yr, zc], n, C.wall);
  }
}

// 寄棟屋根（棟は長い辺の向き）
function hip(B, x0, x1, z0, z1, ye, h, o, C) {
  let S = B.S;
  let X0 = x0 - o;
  let X1 = x1 + o;
  let Z0 = z0 - o;
  let Z1 = z1 + o;
  let alongX = X1 - X0 >= Z1 - Z0;
  let D = (alongX ? Z1 - Z0 : X1 - X0) / 2;
  let yr = ye + h;
  let yo = ye - h / ((alongX ? z1 - z0 : x1 - x0) / 2) * o;
  let H = yr - yo;
  let cx = (X0 + X1) / 2;
  let cz = (Z0 + Z1) / 2;
  let r0 = alongX ? [X0 + D, yr, cz] : [cx, yr, Z0 + D];
  let r1 = alongX ? [X1 - D, yr, cz] : [cx, yr, Z1 - D];
  let c00 = [X0, yo, Z0];
  let c10 = [X1, yo, Z0];
  let c11 = [X1, yo, Z1];
  let c01 = [X0, yo, Z1];
  let sl = H / D;
  let faces = alongX ? [[[c01, c11, r1, r0], [0, 1, sl]], [[c10, c00, r0, r1], [0, 1, -sl]], [[c00, c01, r0, r0], [-sl, 1, 0]], [[c11, c10, r1, r1], [sl, 1, 0]]] : [[[c11, c10, r0, r1], [sl, 1, 0]], [[c00, c01, r1, r0], [-sl, 1, 0]], [[c10, c00, r0, r0], [0, 1, -sl]], [[c01, c11, r1, r1], [0, 1, sl]]];
  for (let [q, n] of faces) {
    townQuad(S, q, nrm(n), C.roof);
    townQuad(B.P, q, nrm(n), C.roof);
  }
  townQuad(S, [[X0, yo - 0.2, Z0], [X1, yo - 0.2, Z0], [X1, yo - 0.2, Z1], [X0, yo - 0.2, Z1]], [0, -1, 0], C.soffit);
  for (let f of ["F", "B", "R", "L"]) {
    let F = face(X0, X1, Z0, Z1, f);
    panel(S, F, 0, F.w, yo - 0.2, yo, 0, 0.001, C.fascia);
  }
  townBox(S, Math.min(r0[0], r1[0]) - 0.15, Math.max(r0[0], r1[0]) + 0.15, yr - 0.02, yr + 0.1, Math.min(r0[2], r1[2]) - 0.15, Math.max(r0[2], r1[2]) + 0.15, C.ridge || C.roof);
}

// 片流れ屋根（+Z 側が低い）
function shed(B, x0, x1, z0, z1, yLow, yHigh, o, C) {
  let S = B.S;
  let X0 = x0 - o;
  let X1 = x1 + o;
  let k = (yHigh - yLow) / (z1 - z0);
  let Z0 = z0 - o;
  let Z1 = z1 + o;
  let y0 = yHigh + k * o;
  let y1 = yLow - k * o;
  let n = nrm([0, 1, k]);
  townQuad(S, [[X0, y1, Z1], [X1, y1, Z1], [X1, y0, Z0], [X0, y0, Z0]], n, C.roof);
  townQuad(B.P, [[X0, y1, Z1], [X1, y1, Z1], [X1, y0, Z0], [X0, y0, Z0]], n, C.roof);
  townQuad(S, [[X0, y1 - 0.15, Z1], [X1, y1 - 0.15, Z1], [X1, y0 - 0.15, Z0], [X0, y0 - 0.15, Z0]], n.map(x => -x), C.soffit);
  townQuad(S, [[X0, y1 - 0.15, Z1], [X1, y1 - 0.15, Z1], [X1, y1, Z1], [X0, y1, Z1]], [0, 0, 1], C.fascia);
  townQuad(S, [[X0, y0 - 0.15, Z0], [X0, y0, Z0], [X1, y0, Z0], [X1, y0 - 0.15, Z0]], [0, 0, -1], C.fascia);
  for (let X of [X0, X1]) {
    townQuad(S, [[X, y1 - 0.15, Z1], [X, y0 - 0.15, Z0], [X, y0, Z0], [X, y1, Z1]], [X === X0 ? -1 : 1, 0, 0], C.fascia);
  }
  for (let X of [x0, x1]) {
    townQuad(S, [[X, yLow, z1], [X, yLow, z0], [X, yHigh, z0], [X, yLow, z1]], [X === x0 ? -1 : 1, 0, 0], C.wall);
  }
  townQuad(S, [[x0, yLow, z0], [x0, yHigh, z0], [x1, yHigh, z0], [x1, yLow, z0]], [0, 0, -1], C.wall);
}

// 陸屋根のパラペット（立ち上がり）
function parapet(B, x0, x1, z0, z1, y, h, C, t = 0.25) {
  let col = C.parapet || C.wall;
  solid(B, x0, x1, y, y + h, z0, z0 + t, col);
  solid(B, x0, x1, y, y + h, z1 - t, z1, col);
  solid(B, x0, x0 + t, y, y + h, z0, z1, col);
  solid(B, x1 - t, x1, y, y + h, z0, z1, col);
  townBox(B.S, x0 - 0.03, x1 + 0.03, y + h, y + h + 0.06, z0 - 0.03, z1 + 0.03, C.cap || [200, 200, 196]);
  townBox(B.S, x0 + t, x1 - t, y - 0.02, y + 0.02, z0 + t, z1 - t, C.roofTop || [120, 122, 118]);
}

// 手すり壁つきのバルコニー（壁 F の u0..u1、床の高さ v、出 d）
function balcony(B, F, u0, u1, v, d, C, glass = false) {
  let a = fp(F, u0, v - 0.18, 0);
  let b = fp(F, u1, v, d);
  let mn = [0, 1, 2].map(k => Math.min(a[k], b[k]));
  let mx = [0, 1, 2].map(k => Math.max(a[k], b[k]));
  solid(B, mn[0], mx[0], mn[1], mx[1], mn[2], mx[2], C.slab || [190, 188, 182]);
  let rail = glass ? C.railGlass || [150, 165, 172] : C.rail || C.slab || [205, 203, 196];
  let th = 0.1;
  let hgt = 1.1;
  let p0 = fp(F, u0, v, d - th);
  let p1 = fp(F, u1, v + hgt, d);
  solid(B, Math.min(p0[0], p1[0]), Math.max(p0[0], p1[0]), v, v + hgt, Math.min(p0[2], p1[2]), Math.max(p0[2], p1[2]), rail);
  for (let u of [u0, u1 - th]) {
    let q0 = fp(F, u, v, 0);
    let q1 = fp(F, u + th, v + hgt, d);
    solid(B, Math.min(q0[0], q1[0]), Math.max(q0[0], q1[0]), v, v + hgt, Math.min(q0[2], q1[2]), Math.max(q0[2], q1[2]), rail);
  }
  if (glass) {
    let c0 = fp(F, u0, v + hgt, d - th - 0.02);
    let c1 = fp(F, u1, v + hgt + 0.06, d + 0.02);
    townBox(B.S, Math.min(c0[0], c1[0]), Math.max(c0[0], c1[0]), v + hgt, v + hgt + 0.06, Math.min(c0[2], c1[2]), Math.max(c0[2], c1[2]), [90, 92, 95]);
  }
}

// 庇（ひさし）
function canopy(B, F, u0, u1, v, d, col, t = 0.12) {
  let a = fp(F, u0, v, 0);
  let b = fp(F, u1, v + t, d);
  solid(B, Math.min(a[0], b[0]), Math.max(a[0], b[0]), v, v + t, Math.min(a[2], b[2]), Math.max(a[2], b[2]), col);
}

// 室外機
function acUnit(S, F, u, v, d = 0) {
  let a = fp(F, u - 0.4, v, d);
  let b = fp(F, u + 0.4, v + 0.6, d + 0.3);
  townBox(S, Math.min(a[0], b[0]), Math.max(a[0], b[0]), v, v + 0.6, Math.min(a[2], b[2]), Math.max(a[2], b[2]), [212, 212, 206]);
  let c = fp(F, u - 0.12, v + 0.3, d + 0.301);
  panel(S, {
    o: c,
    u: F.u,
    n: F.n
  }, -0.22, 0.22, -0.22, 0.22, 0, 0.005, [70, 72, 74]);
}

// 基礎（地面より下まで）
function base(B, x0, x1, z0, z1, top, col = [150, 148, 142]) {
  solid(B, x0 - 0.05, x1 + 0.05, -1.5, top, z0 - 0.05, z1 + 0.05, col);
}

// 乱数（同じ名前なら毎回同じ形）
function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = a + 1831565813 | 0;
    let t = Math.imul(a ^ a >>> 15, a | 1);
    t = t + Math.imul(t ^ t >>> 7, t | 61) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}

const pick = (r, a) => a[Math.floor(r() * a.length)];
const shade = (c, f) => c.map(x => Math.max(0, Math.min(255, Math.round(x * f))));
const GLASS = [62, 78, 92];
const FRAME_AL = [172, 174, 172];
const FRAME_DK = [70, 66, 62];
const WALLS = {
  siding: [[226, 220, 204], [196, 205, 208], [214, 196, 168], [236, 234, 228], [178, 160, 140], [205, 214, 196]],
  mortar: [[232, 228, 218], [218, 210, 196], [240, 238, 232]],
  tile: [[176, 150, 128], [200, 190, 172], [150, 140, 132]],
  concrete: [[188, 186, 180], [206, 202, 194], [170, 168, 164]]
};
const ROOFS = {
  kawara: [[78, 82, 90], [60, 62, 66], [92, 96, 104]],
  slate: [[90, 70, 62], [62, 74, 92], [74, 74, 72], [120, 70, 56]],
  metal: [[120, 128, 130], [90, 110, 120], [140, 92, 70]]
};
// 木造 2 階建て（切妻）
// ---------- 建物 ----------
function houseGable(B, r) {
  let W = 7.3 + r() * 1.8;
  let D = 7 + r() * 1.5;
  let x0 = -W / 2;
  let x1 = W / 2;
  let z0 = -D / 2;
  let z1 = D / 2;
  let fl = 0.5;
  let h2 = fl + 2.9;
  let ye = fl + 5.7;
  let C = {
    wall: pick(r, WALLS.siding),
    roof: pick(r, ROOFS.kawara),
    glass: GLASS,
    frame: FRAME_AL,
    door: pick(r, [[110, 80, 56], [80, 66, 56], [150, 118, 82]]),
    soffit: [210, 206, 198],
    fascia: [235, 235, 230]
  };
  C.ridge = shade(C.roof, 0.85);
  base(B, x0, x1, z0, z1, fl);
  solid(B, x0, x1, fl, ye, z0, z1, C.wall);
  // 1 階と 2 階の境の帯
  for (let f of ["F", "B", "R", "L"]) {
    let F = face(x0, x1, z0, z1, f);
    panel(B.S, F, -0.05, F.w + 0.05, h2 - 0.12, h2, 0, 0.06, shade(C.wall, 0.82));
  }
  gable(B, x0, x1, z0, z1, ye, D / 2 * (0.45 + r() * 0.15), 0.6, C);
  let F = face(x0, x1, z0, z1, "F");
  let Bk = face(x0, x1, z0, z1, "B");
  let R = face(x0, x1, z0, z1, "R");
  let L = face(x0, x1, z0, z1, "L");
  let dU = 1 + r() * 0.6;
  doorAt(B.S, F, dU, 0.9, 2.1, C, C.door, fl);
  canopy(B, F, dU - 0.8, dU + 0.8, fl + 2.35, 0.9, [90, 92, 94]);
  // 玄関ポーチ
  townBox(B.S, x0 + dU - 0.8, x0 + dU + 0.8, 0, fl, z1, z1 + 0.9, [168, 166, 160]);
  windowAt(B.S, F, W * 0.62, fl + 0.3, 2.6, 1.8, C);
  windowAt(B.S, F, W * 0.3, h2 + 0.9, 1.6, 1.1, C);
  windowAt(B.S, F, W * 0.75, h2 + 0.9, 1.6, 1.1, C);
  if (r() < 0.6) {
    balcony(B, F, W * 0.5, W - 0.3, h2, 0.9, {
      slab: [200, 198, 192],
      rail: shade(C.wall, 0.9)
    });
  }
  for (let Fc of [R, L]) {
    windowAt(B.S, Fc, D * 0.35, fl + 0.9, 0.8, 1.1, C);
    windowAt(B.S, Fc, D * 0.65, h2 + 0.9, 0.8, 1.1, C);
  }
  windowAt(B.S, Bk, W * 0.3, fl + 1.1, 1.6, 1, C);
  windowAt(B.S, Bk, W * 0.7, h2 + 0.9, 1.6, 1.1, C);
  windowAt(B.S, Bk, W * 0.75, fl + 1.4, 0.6, 0.6, C, {
    sill: false
  });
  acUnit(B.S, Bk, W * 0.5, 0.05);
}

// 平屋（寄棟）
function houseHip(B, r) {
  let W = 10 + r() * 3;
  let D = 7.5 + r() * 1.5;
  let x0 = -W / 2;
  let x1 = W / 2;
  let z0 = -D / 2;
  let z1 = D / 2;
  let fl = 0.5;
  let ye = fl + 2.8;
  let C = {
    wall: pick(r, WALLS.mortar),
    roof: pick(r, ROOFS.kawara),
    glass: GLASS,
    frame: FRAME_AL,
    door: [96, 72, 52],
    soffit: [205, 200, 190],
    fascia: [80, 76, 70]
  };
  base(B, x0, x1, z0, z1, fl);
  solid(B, x0, x1, fl, ye, z0, z1, C.wall);
  hip(B, x0, x1, z0, z1, ye, 2.2, 0.75, C);
  let F = face(x0, x1, z0, z1, "F");
  let Bk = face(x0, x1, z0, z1, "B");
  doorAt(B.S, F, 1.4, 1.6, 2.1, C, [150, 120, 84], fl);
  townBox(B.S, x0 + 0.4, x0 + 2.4, 0, fl, z1, z1 + 1, [168, 166, 160]);
  for (let u = 3.4; u < W - 1.2; u += 2.9) {
    windowAt(B.S, F, u + 0.9, fl + 0.3, 2, 1.8, C, {
      shutter: [130, 130, 128]
    });
  }
  for (let u = 1.6; u < W - 1; u += 3.2) {
    windowAt(B.S, Bk, u, fl + 1, 1.4, 1, C);
  }
  for (let f of ["R", "L"]) {
    windowAt(B.S, face(x0, x1, z0, z1, f), D / 2, fl + 1, 1.2, 1, C);
  }
  acUnit(B.S, Bk, W - 1.5, 0.05);
}

// 洋風キューブの家（片流れ）＋車庫
function houseModern(B, r) {
  let C = {
    wall: pick(r, [[238, 238, 234], [60, 62, 64], [210, 204, 194]]),
    roof: [70, 72, 74],
    glass: [52, 64, 74],
    frame: FRAME_DK,
    soffit: [180, 170, 150],
    fascia: [70, 72, 74]
  };
  base(B, -4.25, 4.25, -3.75, 3.75, 0.4);
  solid(B, -4.25, 4.25, 0.4, 6.2, -3.75, 3.75, C.wall);
  shed(B, -4.25, 4.25, -3.75, 3.75, 6.2, 7.2, 0.3, C);
  let acc = pick(r, [[150, 112, 76], [120, 90, 64], [200, 196, 188]]);
  let F = face(-4.25, 4.25, -3.75, 3.75, "F");
  // 板張りのアクセント
  panel(B.S, F, 4.675000000000001, 8.5, 0.4, 6.2, 0, 0.05, acc);
  doorAt(B.S, F, 1.2, 1, 2.3, C, [50, 50, 52], 0.4);
  windowAt(B.S, F, 6.375, 0.5, 2.8, 2.3, C, {
    sill: false
  });
  windowAt(B.S, F, 2.3800000000000003, 3.6999999999999997, 3, 0.8, C, {
    sill: false
  });
  windowAt(B.S, F, 6.63, 3.9, 1, 1.6, C, {
    sill: false
  });
  for (let f of ["R", "L", "B"]) {
    let Fc = face(-4.25, 4.25, -3.75, 3.75, f);
    windowAt(B.S, Fc, Fc.w * 0.3, 1.4, 1, 1, C, {
      sill: false
    });
    windowAt(B.S, Fc, Fc.w * 0.7, 4.3, 1.4, 1, C, {
      sill: false
    });
  }
  let gx0 = 4.25;
  // 車庫（右側）
  let gx1 = 7.65;
  let gz0 = -2.25;
  let gz1 = 4.55;
  townBox(B.S, gx0, gx1, -0.4, 0.05, gz0, gz1, [160, 158, 152]);
  townBox(B.P, gx0, gx1, -0.4, 0.05, gz0, gz1, [160, 158, 152], true);
  solid(B, gx1 - 0.2, gx1, 0, 2.6, gz0, gz1, C.wall);
  solid(B, gx0, gx1, 2.6, 2.85, gz0, gz1 + 0.2, C.fascia);
}

// アパート（3 階、外廊下）
function apartment(B, r) {
  let n = 4 + Math.floor(r() * 2);
  let unit = 4.2;
  let W = n * unit;
  let D = 7.5;
  let x0 = -W / 2;
  let x1 = W / 2;
  let z0 = -D / 2;
  let z1 = D / 2;
  let fh = 2.85;
  let fl = 0.3;
  let nf = 3;
  let C = {
    wall: pick(r, WALLS.tile),
    glass: GLASS,
    frame: FRAME_AL,
    door: pick(r, [[120, 96, 72], [70, 86, 100], [150, 150, 146]]),
    slab: [196, 194, 188],
    parapet: null,
    roof: [96, 98, 100],
    soffit: [200, 200, 196],
    fascia: [200, 200, 196]
  };
  let top = fl + nf * fh;
  base(B, x0, x1, z0, z1, fl);
  solid(B, x0, x1, fl, top, z0, z1, C.wall);
  parapet(B, x0, x1, z0, z1, top, 0.8, {
    ...C,
    parapet: shade(C.wall, 0.95)
  });
  let F = face(x0, x1, z0, z1, "F");
  let Bk = face(x0, x1, z0, z1, "B");
  for (let f = 0; f < nf; f++) {
    let v = fl + f * fh;
    for (let i = 0; i < n; i++) {
      let uc = (i + 0.5) * unit;
      windowAt(B.S, F, uc, v + 0.1, 2.4, 2, C, {
        sill: false
      });
      // 1 階の庭
      if (f > 0) {
        balcony(B, F, i * unit + 0.05, (i + 1) * unit - 0.05, v, 1.2, {
          slab: C.slab,
          rail: [214, 212, 206]
        });
      } else {
        townBox(B.S, x0 + i * unit + 0.3, x0 + (i + 1) * unit - 0.3, 0, fl + 0.05, z1, z1 + 1.5, [160, 170, 140]);
      }
      // 廊下側：玄関と小窓
      doorAt(B.S, Bk, uc - 0.8, 0.85, 2, C, C.door, v);
      windowAt(B.S, Bk, uc + 0.7, v + 1.1, 0.9, 0.8, C, {
        cross: true
      });
      acUnit(B.S, F, (i + 1) * unit - 0.7, v + (f > 0, 0.05), (f > 0, 0.05));
    }
    // 外廊下
    if (f > 0) {
      solid(B, x0, x1, v - 0.18, v, z0 - 1.3, z0, C.slab);
      solid(B, x0, x1, v, v + 1.1, z0 - 1.3, z0 - 1.15, shade(C.wall, 1.05));
    }
  }
  // 1 階の玄関は Bk の高さ 0 のまま（2 階以上の扉は v に合わせて足す）
  let f = x1;
  let top2 = x1 + 2.6;
  let sz0 = z0 - 1.3;
  let v = z0 + 3.2;
  let v2 = shade(C.wall, 0.92);
  solid(B, f, top2, fl, top + 0.8, sz0, v, v2);
  townBox(B.S, f - 0.05, top2 + 0.05, top + 0.8, top + 0.9, sz0 - 0.05, v + 0.05, [200, 200, 196]);
  let f2 = face(f, top2, sz0, v, "R");
  for (let k = 0; k < nf; k++) {
    windowAt(B.S, f2, (v - sz0) / 2, fl + k * fh + 1.6, 0.6, 1.2, C, {
      sill: false,
      mull: false
    });
  }
  doorAt(B.S, face(f, top2, sz0, v, "B"), 1.3, 0.9, 2.1, C, [150, 150, 150], fl);
}

// マンション（8〜10 階）
function mansion(B, r) {
  let nf = 8 + Math.floor(r() * 3);
  let n = 6;
  let unit = 5.4;
  let W = n * unit;
  let D = 11;
  let x0 = -W / 2;
  let x1 = W / 2;
  let z0 = -D / 2;
  let z1 = D / 2;
  let fh = 3;
  let fl = 0.3;
  let C = {
    wall: pick(r, WALLS.tile),
    glass: GLASS,
    frame: FRAME_AL,
    door: [90, 96, 104],
    slab: [214, 212, 206]
  };
  let top = fl + nf * fh;
  base(B, x0, x1, z0, z1, fl);
  solid(B, x0, x1, fl, top, z0, z1, C.wall);
  parapet(B, x0, x1, z0, z1, top, 1, {
    ...C,
    parapet: shade(C.wall, 0.95)
  });
  // 塔屋
  solid(B, -3, 3, top, top + 3.2, z0 + 1, z0 + 5, shade(C.wall, 0.95));
  // 受水槽
  townBox(B.S, 6, 9, top, top + 2.4, z0 + 2, z0 + 4.5, [180, 182, 184]);
  let F = face(x0, x1, z0, z1, "F");
  let Bk = face(x0, x1, z0, z1, "B");
  for (let f = 0; f < nf; f++) {
    let v = fl + f * fh;
    for (let i = 0; i < n; i++) {
      let uc = (i + 0.5) * unit;
      if (f !== 0 || i !== 2 && i !== 3) {
        windowAt(B.S, F, uc, v + 0.1, 3.4, 2.1, C, {
          sill: false
        });
        if (f > 0) {
          balcony(B, F, i * unit, (i + 1) * unit, v, 1.6, {
            slab: C.slab,
            railGlass: [140, 156, 166]
          }, true);
          panel(B.S, F, (i + 1) * unit - 0.06, (i + 1) * unit + 0.06, v, v + fh - 0.2, 0, 1.6, [222, 220, 214]);
        }
        if (f > 0) {
          doorAt(B.S, Bk, uc - 0.95, 0.85, 2.1, C, C.door, v);
          windowAt(B.S, Bk, uc + 0.9, v + 1, 1.4, 0.9, C, {
            cross: true
          });
        }
      }
    }
    if (f > 0) {
      solid(B, x0, x1, v - 0.2, v, z0 - 1.5, z0, C.slab);
      solid(B, x0, x1, v, v + 1.15, z0 - 1.5, z0 - 1.35, shade(C.wall, 1.05));
    }
  }
  // エントランス
  windowAt(B.S, F, unit * 3, fl, 7, 2.6, C, {
    sill: false
  });
  canopy(B, F, unit * 2 - 0.5, unit * 4 + 0.5, fl + 3, 2.5, [200, 198, 192], 0.3);
  townBox(B.S, x0 + unit * 2 - 0.5, x0 + unit * 4 + 0.5, 0, fl + 0.02, z1, z1 + 2.5, [176, 170, 160]);
}

// 店舗併用住宅（1 階が店）
function shopHouse(B, r) {
  let W = 6.5 + r() * 2;
  let D = 9;
  let x0 = -W / 2;
  let x1 = W / 2;
  let z0 = -D / 2;
  let z1 = D / 2;
  let fl = 0.15;
  let h2 = fl + 3.3;
  let ye = h2 + 2.8;
  let C = {
    wall: pick(r, WALLS.mortar),
    roof: pick(r, ROOFS.slate),
    glass: GLASS,
    frame: FRAME_AL,
    soffit: [200, 196, 188],
    fascia: [230, 230, 226],
    door: [110, 84, 60]
  };
  base(B, x0, x1, z0, z1, fl);
  solid(B, x0, x1, fl, ye, z0, z1, C.wall);
  gable(B, x0, x1, z0, z1, ye, 2, 0.5, C);
  let F = face(x0, x1, z0, z1, "F");
  // 看板の壁（切妻を隠す「看板建築」ふう）
  solid(B, x0, x1, ye, ye + 1.6, z1, z1 + 0.25, shade(C.wall, 0.95));
  townBox(B.S, x0 - 0.05, x1 + 0.05, ye + 1.6, ye + 1.7, z1 - 0.05, z1 + 0.32, [110, 110, 108]);
  let sign = pick(r, [[180, 50, 40], [40, 90, 150], [60, 120, 70], [220, 170, 40], [235, 235, 230]]);
  panel(B.S, F, 0.4, W - 0.4, h2 + 0.15, h2 + 0.95, 0.25, 0.32, sign);
  if (r() < 0.5) {
    shutterAt(B.S, F, 0.3, W - 0.3, fl, fl + 2.6, [178, 180, 182]);
  } else {
    windowAt(B.S, F, W * 0.35, fl + 0.05, W * 0.55, 2.5, C, {
      sill: false
    });
    doorAt(B.S, F, W * 0.82, 0.9, 2.3, C, [60, 60, 62], fl);
  }
  let awn = pick(r, [[170, 40, 40], [40, 100, 60], [40, 70, 140], [200, 120, 40]]);
  let a0 = fp(F, 0.2, fl + 2.9, 0);
  let a1 = fp(F, W - 0.2, fl + 2.9, 1.4);
  townQuad(B.S, [[a0[0], fl + 3.2, z1], [a1[0], fl + 3.2, z1], [a1[0], fl + 2.7, z1 + 1.4], [a0[0], fl + 2.7, z1 + 1.4]], nrm([0, 1, 0.36]), awn);
  townQuad(B.S, [[a0[0], fl + 3.2 - 0.01, z1], [a1[0], fl + 3.2 - 0.01, z1], [a1[0], fl + 2.7 - 0.01, z1 + 1.4], [a0[0], fl + 2.7 - 0.01, z1 + 1.4]], nrm([0, -1, -0.36]), shade(awn, 0.7));
  panel(B.S, F, 0.2, W - 0.2, fl + 2.45, fl + 2.7, 1.4, 1.42, awn);
  windowAt(B.S, F, W * 0.3, h2 + 1.1, 1.4, 1.1, C);
  windowAt(B.S, F, W * 0.72, h2 + 1.1, 1.4, 1.1, C);
  for (let f of ["R", "L"]) {
    let Fc = face(x0, x1, z0, z1, f);
    windowAt(B.S, Fc, D * 0.7, h2 + 1, 0.8, 1, C);
  }
  acUnit(B.S, face(x0, x1, z0, z1, "R"), D * 0.3, h2 + 0.2, 0);
}

// コンビニ風の平屋店舗（ロゴなし）
function store(B, r) {
  let stripes = pick(r, [[[40, 90, 170], [235, 235, 235], [60, 150, 80]], [[220, 120, 40], [245, 245, 240], [200, 40, 40]], [[30, 140, 120], [240, 240, 236], [240, 200, 40]]]);
  let C = {
    wall: [228, 226, 220],
    glass: [70, 90, 104],
    frame: FRAME_AL
  };
  base(B, -8, 8, -6, 6, 0.2);
  solid(B, -8, 8, 0.2, 4.2, -6, 6, C.wall);
  parapet(B, -8, 8, -6, 6, 4.2, 0.6, {
    parapet: C.wall
  });
  let F = face(-8, 8, -6, 6, "F");
  let R = face(-8, 8, -6, 6, "R");
  for (let [Fc, w] of [[F, 16], [R, 7.199999999999999]]) {
    windowAt(B.S, Fc, w / 2, 0.5, w - 0.6, 2.4, C, {
      sill: false
    });
  }
  // 自動ドア
  panel(B.S, F, 7, 9, 0.22, 2.6, 0.05, 0.06, [96, 112, 122]);
  // 帯（3 色）
  for (let [Fc, w] of [[F, 16], [R, 12], [face(-8, 8, -6, 6, "L"), 12]]) {
    stripes.forEach((c, k) => panel(B.S, Fc, -0.02, w + 0.02, 4.8 - (k + 1) * 0.42, 4.8 - k * 0.42, 0, 0.12, c));
  }
  canopy(B, F, 0, 16, 3.0500000000000003, 1.3, [210, 210, 206], 0.2);
  // 駐車場
  townBox(B.S, -9, 9, -0.6, 0.05, 6, 20, [92, 92, 92]);
  townBox(B.P, -9, 9, -0.6, 0.05, 6, 20, [92, 92, 92], true);
  for (let k = 0; k < 6; k++) {
    townBox(B.S, -7 + k * 2.6, -6.88 + k * 2.6, 0.05, 0.06, 14.5, 19.5, [235, 235, 230]);
  }
  let Bk = face(-8, 8, -6, 6, "B");
  for (let k = 0; k < 4; k++) {
    acUnit(B.S, Bk, 2 + k * 1.2, 0.05);
  }
  doorAt(B.S, Bk, 14, 0.9, 2.1, C, [150, 150, 150], 0.2);
}

// オフィスビル（6〜8 階、横連窓）
function office(B, r) {
  let nf = 6 + Math.floor(r() * 3);
  let W = 18;
  let D = 16;
  let x0 = -W / 2;
  let x1 = W / 2;
  let z0 = -D / 2;
  let z1 = D / 2;
  let fh = 3.6;
  let fl = 0.3;
  let C = {
    wall: pick(r, WALLS.concrete),
    glass: pick(r, [[56, 74, 90], [70, 96, 110], [48, 60, 70]]),
    frame: [150, 154, 158]
  };
  let top = fl + nf * fh;
  base(B, x0, x1, z0, z1, fl);
  solid(B, x0, x1, fl, top, z0, z1, C.wall);
  parapet(B, x0, x1, z0, z1, top, 1.1, {
    parapet: C.wall
  });
  for (let f of ["F", "B", "R", "L"]) {
    let Fc = face(x0, x1, z0, z1, f);
    for (let k = 1; k < nf; k++) {
      let v = fl + k * fh;
      windowAt(B.S, Fc, Fc.w / 2, v + 0.85, Fc.w - 1.2, 2.2, C, {
        sill: false
      });
      panel(B.S, Fc, 0.4, Fc.w - 0.4, v + 3.15, v + 3.35, 0, 0.12, shade(C.wall, 1.06));
    }
    // 角の柱型
    for (let u of [0, Fc.w - 0.6]) {
      panel(B.S, Fc, u, u + 0.6, fl, top, 0, 0.15, shade(C.wall, 0.92));
    }
  }
  let F = face(x0, x1, z0, z1, "F");
  windowAt(B.S, F, W / 2, fl, W - 3, 3, C, {
    sill: false
  });
  canopy(B, F, W / 2 - 4, W / 2 + 4, fl + 3.3, 3, [100, 104, 108], 0.35);
  for (let u of [W / 2 - 3.8, W / 2 + 3.6]) {
    let p = fp(F, u, 0, 2.8);
    solid(B, p[0], p[0] + 0.2, fl, fl + 3.3, p[2], p[2] + 0.2, [100, 104, 108]);
  }
  townBox(B.S, x0 + 2, x0 + 7, top, top + 2, z0 + 2, z0 + 6, [170, 172, 174]);
  for (let k = 0; k < 3; k++) {
    townBox(B.S, x0 + 9 + k * 2.2, x0 + 10.6 + k * 2.2, top, top + 1.6, z0 + 3, z0 + 4.6, [200, 200, 196]);
  }
  solid(B, x1 - 6, x1 - 2, top, top + 3.5, z1 - 6, z1 - 2, shade(C.wall, 0.95));
}

// 雑居ビル（細長い 5 階）
function zakkyo(B, r) {
  let nf = 4 + Math.floor(r() * 3);
  let W = 6.5;
  let D = 14;
  let x0 = -W / 2;
  let x1 = W / 2;
  let z0 = -D / 2;
  let z1 = D / 2;
  let fh = 3.2;
  let fl = 0.15;
  let C = {
    wall: pick(r, [[190, 160, 140], [210, 206, 196], [160, 164, 168], [200, 186, 160]]),
    glass: GLASS,
    frame: FRAME_AL
  };
  let top = fl + nf * fh;
  base(B, x0, x1, z0, z1, fl);
  solid(B, x0, x1, fl, top, z0, z1, C.wall);
  parapet(B, x0, x1, z0, z1, top, 0.9, {
    parapet: C.wall
  });
  let F = face(x0, x1, z0, z1, "F");
  let R = face(x0, x1, z0, z1, "R");
  let L = face(x0, x1, z0, z1, "L");
  windowAt(B.S, F, W * 0.4, fl, W * 0.62, 2.6, C, {
    sill: false
  });
  doorAt(B.S, F, W * 0.86, 0.8, 2.3, C, [80, 80, 82], fl);
  for (let k = 1; k < nf; k++) {
    let v = fl + k * fh;
    windowAt(B.S, F, W / 2, v + 0.6, W - 1.4, 1.9, C, {
      sill: false
    });
    for (let j = 0; j < 3; j++) {
      windowAt(B.S, L, 2.5 + j * 4, v + 1, 1, 1.2, C);
    }
    acUnit(B.S, R, 3 + k % 3 * 3, v + 0.3);
  }
  // 縦の袖看板（文字なし）
  let sc = pick(r, [[230, 230, 220], [240, 210, 60], [210, 60, 50], [60, 120, 200]]);
  let a = fp(F, W - 0.1, fl + fh, 0);
  townBox(B.S, a[0] - 0.25, a[0] + 0.25, fl + fh + 0.3, top - 0.3, z1 + 0.15, z1 + 1.15, sc);
  for (let k = 1; k < nf; k++) {
    townBox(B.S, a[0] - 0.27, a[0] + 0.27, fl + k * fh + 0.3 + 0, fl + k * fh + 0.35, z1 + 0.13, z1 + 1.17, [60, 60, 62]);
  }
  canopy(B, F, 0, W, fl + 2.8, 0.8, [80, 80, 82]);
  // 給水タンク
  townBox(B.S, -1.2, 1.2, top, top + 1.8, z0 + 1, z0 + 3, [200, 200, 202]);
  townBox(B.S, -0.9, 0.9, top + 1.8, top + 3, z0 + 1.3, z0 + 2.7, [150, 160, 170]);
}

// 倉庫・工場（低い切妻の鉄板屋根）
function warehouse(B, r) {
  let W = 20 + r() * 6;
  let D = 28 + r() * 8;
  let x0 = -W / 2;
  let x1 = W / 2;
  let z0 = -D / 2;
  let z1 = D / 2;
  let fl = 0.2;
  let ye = 7.5;
  let C = {
    wall: pick(r, [[180, 186, 186], [200, 196, 186], [150, 166, 176], [176, 150, 130]]),
    roof: pick(r, ROOFS.metal),
    glass: [80, 92, 100],
    frame: [160, 160, 160],
    soffit: [160, 160, 160],
    fascia: [140, 140, 140]
  };
  base(B, x0, x1, z0, z1, fl, [140, 140, 136]);
  solid(B, x0, x1, fl, ye, z0, z1, C.wall);
  // 波板のすじ
  let dk = shade(C.wall, 0.88);
  for (let f of ["R", "L"]) {
    let Fc = face(x0, x1, z0, z1, f);
    for (let u = 0.3; u < Fc.w; u += 0.6) {
      panel(B.S, Fc, u, u + 0.1, fl + 0.6, ye, 0, 0.04, dk);
    }
  }
  // 棟を Z 向きにするため、X と Z を入れ替えた屋根を作る
  let G = {
    S: {
      pos: [],
      col: [],
      nor: []
    },
    P: {
      pos: [],
      col: [],
      nor: []
    }
  };
  gable(G, z0, z1, x0, x1, ye, W * 0.1, 0.4, C);
  for (let [src, dst] of [[G.S, B.S], [G.P, B.P]]) {
    for (let i = 0; i < src.pos.length; i += 9) {
      for (let y of [0, 2, 1]) {
        let i2 = i + y * 3;
        dst.pos.push(src.pos[i2 + 2], src.pos[i2 + 1], src.pos[i2]);
        dst.nor.push(src.nor[i2 + 2], src.nor[i2 + 1], src.nor[i2]);
        dst.col.push(src.col[i2], src.col[i2 + 1], src.col[i2 + 2]);
      }
    }
  }
  let F = face(x0, x1, z0, z1, "F");
  let R = face(x0, x1, z0, z1, "R");
  shutterAt(B.S, F, 2, 7, fl, fl + 5, [196, 198, 200]);
  shutterAt(B.S, F, W - 7, W - 2, fl, fl + 5, [196, 198, 200]);
  doorAt(B.S, F, W / 2, 0.9, 2.1, C, [120, 124, 128], fl);
  for (let u = 3; u < D - 2; u += 5) {
    windowAt(B.S, R, u, ye - 2.2, 2.6, 1, C, {
      sill: false
    });
  }
  // 荷さばき場
  townBox(B.S, x0 - 0.5, x1 + 0.5, -0.5, fl, z1, z1 + 4, [150, 150, 146]);
  townBox(B.P, x0 - 0.5, x1 + 0.5, -0.5, fl, z1, z1 + 4, [150, 150, 146], true);
}

// 物置・車庫
function shedSmall(B, r) {
  let W = 3 + r();
  let D = 5.5;
  let x0 = -W / 2;
  let x1 = W / 2;
  let z0 = -D / 2;
  let z1 = D / 2;
  let C = {
    wall: pick(r, [[190, 196, 198], [170, 180, 170], [200, 190, 170]]),
    roof: [110, 116, 120],
    soffit: [150, 150, 150],
    fascia: [110, 116, 120],
    glass: GLASS,
    frame: FRAME_AL
  };
  base(B, x0, x1, z0, z1, 0.1);
  solid(B, x0, x1, 0.1, 2.4, z0, z1, C.wall);
  shed(B, x0, x1, z0, z1, 2.4, 2.8, 0.15, C);
  shutterAt(B.S, face(x0, x1, z0, z1, "F"), 0.2, W - 0.2, 0.1, 2.1, [200, 202, 204]);
}

const TOWN = [["house_gable_a", "木造 2 階建て（切妻）A", houseGable, 11], ["house_gable_b", "木造 2 階建て（切妻）B", houseGable, 27], ["house_gable_c", "木造 2 階建て（切妻）C", houseGable, 93], ["house_hip_a", "平屋（寄棟）A", houseHip, 5], ["house_hip_b", "平屋（寄棟）B", houseHip, 41], ["house_modern_a", "片流れの家＋車庫 A", houseModern, 3], ["house_modern_b", "片流れの家＋車庫 B", houseModern, 8], ["apartment_a", "アパート（3 階）A", apartment, 2], ["apartment_b", "アパート（3 階）B", apartment, 19], ["mansion_a", "マンション", mansion, 4], ["shop_a", "店舗併用住宅 A", shopHouse, 6], ["shop_b", "店舗併用住宅 B", shopHouse, 13], ["shop_c", "店舗併用住宅 C", shopHouse, 31], ["store_a", "コンビニ風の店舗", store, 7], ["office_a", "オフィスビル", office, 9], ["zakkyo_a", "雑居ビル A", zakkyo, 1], ["zakkyo_b", "雑居ビル B", zakkyo, 22], ["warehouse_a", "倉庫", warehouse, 12], ["shed_a", "物置・車庫", shedSmall, 15]];
function buildTown(name) {
  let e = TOWN.find(t => t[0] === name);
  if (!e) {
    return null;
  }
  let B = {
    S: soup(),
    P: soup()
  };
  e[2](B, rng(e[3] * 7919 + 13));
  deflicker(B.S);
  return B;
}

function deflicker(n, t = 0.006) {
  let e = n.pos.length / 9;
  let byKey = new Map();
  for (let r = 0; r < e; r++) {
    let o = [n.nor[r * 9], n.nor[r * 9 + 1], n.nor[r * 9 + 2]];
    let a = o[0] * n.pos[r * 9] + o[1] * n.pos[r * 9 + 1] + o[2] * n.pos[r * 9 + 2];
    let l = o.map(h => Math.round(h * 500)).join(",") + "|" + Math.round(a / 0.004);
    let c = byKey.get(l);
    if (!c) {
      byKey.set(l, c = {
        n: o,
        tris: []
      });
    }
    c.tris.push(r);
  }
  let s = 0;
  for (let {
    n: r,
    tris
  } of byKey.values()) {
    if (tris.length < 2) {
      continue;
    }
    let a = M => n.col[M * 9] << 16 | n.col[M * 9 + 1] << 8 | n.col[M * 9 + 2];
    let l = [];
    for (let M of tris) {
      let v = a(M);
      if (!l.includes(v)) {
        l.push(v);
      }
    }
    if (l.length < 2) {
      continue;
    }
    let c = Math.abs(r[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0];
    let h = [r[1] * c[2] - r[2] * c[1], r[2] * c[0] - r[0] * c[2], r[0] * c[1] - r[1] * c[0]];
    let f = Math.hypot(...h);
    h = h.map(M => M / f);
    let u = [r[1] * h[2] - r[2] * h[1], r[2] * h[0] - r[0] * h[2], r[0] * h[1] - r[1] * h[0]];
    let d = tris.map(M => [0, 1, 2].map(v => {
      let w = [n.pos[M * 9 + v * 3], n.pos[M * 9 + v * 3 + 1], n.pos[M * 9 + v * 3 + 2]];
      return [w[0] * h[0] + w[1] * h[1] + w[2] * h[2], w[0] * u[0] + w[1] * u[1] + w[2] * u[2]];
    }));
    let p = d.map(M => [Math.min(M[0][0], M[1][0], M[2][0]), Math.max(M[0][0], M[1][0], M[2][0]), Math.min(M[0][1], M[1][1], M[2][1]), Math.max(M[0][1], M[1][1], M[2][1])]);
    let g = tris.map((M, v) => v);
    let m = M => g[M] === M ? M : g[M] = m(g[M]);
    let byKey = new Map();
    let y = M => Math.round(M[0] * 1000) + "," + Math.round(M[1] * 1000);
    tris.forEach((M, v) => {
      let w = a(M);
      let S = d[v].map(y);
      for (let A = 0; A < 3; A++) {
        let b = w + "|" + [S[A], S[(A + 1) % 3]].sort().join("|");
        let E = byKey.get(b);
        if (E === undefined) {
          byKey.set(b, v);
        } else {
          g[m(v)] = m(E);
        }
      }
    });
    let seen = new Set();
    for (let M = 0; M < tris.length; M++) {
      for (let v = M + 1; v < tris.length; v++) {
        if (a(tris[M]) === a(tris[v])) {
          continue;
        }
        let w = p[M];
        let S = p[v];
        if (!(w[1] <= S[0] + 0.0001) && !(S[1] <= w[0] + 0.0001) && !(w[3] <= S[2] + 0.0001) && !(S[3] <= w[2] + 0.0001)) {
          if (town_zD(d[M], d[v]) > 0.0001) {
            seen.add(m(M));
            seen.add(m(v));
          }
        }
      }
    }
    if (seen.size) {
      tris.forEach((M, v) => {
        if (!seen.has(m(v))) {
          return;
        }
        let w = l.indexOf(a(M));
        if (w) {
          s++;
          for (let S = 0; S < 3; S++) {
            for (let A = 0; A < 3; A++) {
              n.pos[M * 9 + S * 3 + A] += r[A] * t * w;
            }
          }
        }
      });
    }
  }
  return s;
}

function town_zD(n, t) {
  let e = s => {
    let r = 0;
    for (let o = 0; o < s.length; o++) {
      let a = s[o];
      let l = s[(o + 1) % s.length];
      r += a[0] * l[1] - a[1] * l[0];
    }
    return r / 2;
  };
  if (e(t) < 0) {
    t = [t[0], t[2], t[1]];
  }
  let i = n.slice();
  for (let s = 0; s < 3 && i.length; s++) {
    let r = t[s];
    let o = t[(s + 1) % 3];
    let a = c => (o[0] - r[0]) * (c[1] - r[1]) - (o[1] - r[1]) * (c[0] - r[0]);
    let l = [];
    for (let c = 0; c < i.length; c++) {
      let h = i[c];
      let f = i[(c + 1) % i.length];
      let u = a(h);
      let d = a(f);
      if (u >= 0) {
        l.push(h);
      }
      if (u >= 0 != d >= 0) {
        let p = u / (u - d);
        l.push([h[0] + (f[0] - h[0]) * p, h[1] + (f[1] - h[1]) * p]);
      }
    }
    i = l;
  }
  if (i.length < 3) {
    return 0;
  } else {
    return Math.abs(e(i));
  }
}

const PRIM_RE = /sw_prim\/(box|prism(\d+))_([\d.]+)x([\d.]+)x([\d.]+)_([0-9a-f]{6})\.mesh$/i;
const town_Yy = n => String(+(+n).toFixed(2));
function primName(n, t, e, i, s) {
  return `meshes/sw_prim/${n}_${town_Yy(t)}x${town_Yy(e)}x${town_Yy(i)}_${s.replace("#", "").toLowerCase()}.mesh`;
}

function parsePrim(n) {
  let t = PRIM_RE.exec(n || "");
  if (t) {
    return {
      kind: t[1].toLowerCase(),
      n: t[2] ? +t[2] : 4,
      w: +t[3],
      h: +t[4],
      d: +t[5],
      hex: t[6].toLowerCase()
    };
  } else {
    return null;
  }
}

function primSoup(n) {
  let t = parsePrim(n);
  if (!t) {
    return null;
  }
  let e = [0, 2, 4].map(l => parseInt(t.hex.slice(l, l + 2), 16));
  let S = soup();
  let P = soup();
  let r = Math.max(0.05, t.w);
  let o = Math.max(0.05, t.h);
  let a = Math.max(0.05, t.d);
  if (t.kind === "box") {
    townBox(S, -r / 2, r / 2, 0, o, -a / 2, a / 2, e, true);
    townBox(P, -r / 2, r / 2, 0, o, -a / 2, a / 2, e, true);
  } else {
    let l = Math.max(3, Math.min(48, t.n));
    let c = l % 2 ? Math.PI / 2 : Math.PI / l;
    let h = [];
    for (let m = 0; m < l; m++) {
      h.push([Math.cos(c + Math.PI * 2 * m / l), Math.sin(c + Math.PI * 2 * m / l)]);
    }
    let f = Math.min(...h.map(m => m[0]));
    let u = Math.max(...h.map(m => m[0]));
    let d = Math.min(...h.map(m => m[1]));
    let p = Math.max(...h.map(m => m[1]));
    let g = (m, x) => {
      let y = h[(m % l + l) % l];
      return [(y[0] - (f + u) / 2) / (u - f) * r, x, (y[1] - (d + p) / 2) / (p - d) * a];
    };
    for (let m of [S, P]) {
      for (let x = 0; x < l; x++) {
        let y = g(x, 0);
        let _ = g(x + 1, 0);
        let M = g(x + 1, o);
        let v = g(x, o);
        let w = nrm([_[2] - y[2], 0, y[0] - _[0]]);
        if (w[0] * (y[0] + _[0]) + w[2] * (y[2] + _[2]) < 0) {
          w = w.map(S => -S);
        }
        townQuad(m, [y, _, M, v], w, e);
        tri(m, [0, o, 0], v, M, [0, 1, 0], e);
        tri(m, [0, 0, 0], y, _, [0, -1, 0], e);
      }
    }
  }
  return {
    S,
    P
  };
}

function flatIslandSoup(n, t, e, i, s, r, o = 10, a = [77, 77, 62], l = [112, 108, 98], c = [150, 146, 136]) {
  let h = soup();
  let f = Math.max(1, Math.ceil((t - n) / o));
  let u = Math.max(1, Math.ceil((i - e) / o));
  let d = m => n + (t - n) * m / f;
  let p = m => e + (i - e) * m / u;
  for (let m = 0; m < f; m++) {
    for (let x = 0; x < u; x++) {
      let y = m === 0 || x === 0 || m === f - 1 || x === u - 1;
      townQuad(h, [[d(m), s, p(x)], [d(m + 1), s, p(x)], [d(m + 1), s, p(x + 1)], [d(m), s, p(x + 1)]], [0, 1, 0], (y && o >= 4, a));
    }
  }
  let g = s - 0.6;
  for (let m = 0; m < f; m++) {
    for (let [x, y] of [[e, [0, 0, -1]], [i, [0, 0, 1]]]) {
      townQuad(h, [[d(m), g, x], [d(m + 1), g, x], [d(m + 1), s, x], [d(m), s, x]], y, c);
      townQuad(h, [[d(m), r, x], [d(m + 1), r, x], [d(m + 1), g, x], [d(m), g, x]], y, l);
    }
  }
  for (let m = 0; m < u; m++) {
    for (let [x, y] of [[n, [-1, 0, 0]], [t, [1, 0, 0]]]) {
      townQuad(h, [[x, g, p(m)], [x, g, p(m + 1)], [x, s, p(m + 1)], [x, s, p(m)]], y, c);
      townQuad(h, [[x, r, p(m)], [x, r, p(m + 1)], [x, g, p(m + 1)], [x, g, p(m)]], y, l);
    }
  }
  townQuad(h, [[n, r, e], [t, r, e], [t, r, i], [n, r, i]], [0, -1, 0], l);
  return {
    pos: new Float32Array(h.pos),
    col: new Uint8Array(h.col),
    nor: new Float32Array(h.nor)
  };
}

const town_Z2 = `#!/usr/bin/env python3
# Stormworks \u30DE\u30C3\u30D7\u30A8\u30C7\u30A3\u30BF\u7528\u306E MCP \u30B5\u30FC\u30D0\u30FC\uFF08\u6A19\u6E96\u30E9\u30A4\u30D6\u30E9\u30EA\u3060\u3051\u3067\u52D5\u304F\u30FBstdio\uFF09
#
# \u3057\u304F\u307F\uFF1A\u30A8\u30C7\u30A3\u30BF\uFF08\u30D6\u30E9\u30A6\u30B6\uFF09\u304C\u898B\u5F35\u3063\u3066\u3044\u308B\u4F5C\u696D\u30D5\u30A9\u30EB\u30C0 sw_llm \u306B commands.json \u3092\u66F8\u304D\u3001
#         \u30A8\u30C7\u30A3\u30BF\u304C\u66F8\u3044\u305F result.json \u3092\u8AAD\u3093\u3067\u8FD4\u3059\u3002\u753B\u50CF\uFF08shots/*.png\uFF09\u306F\u305D\u306E\u307E\u307E\u753B\u50CF\u3068\u3057\u3066\u8FD4\u3059\u3002
#
# \u4F7F\u3044\u65B9\uFF08Claude Desktop \u306E claude_desktop_config.json \u306E\u4F8B\uFF09\uFF1A
#   "mcpServers": {
#     "stormworks-editor": {
#       "command": "python",
#       "args": ["D:\\\\SteamLibrary\\\\steamapps\\\\common\\\\Stormworks\\\\rom\\\\sw_llm\\\\sw_editor_mcp.py"]
#     }
#   }
#   \u4F5C\u696D\u30D5\u30A9\u30EB\u30C0\u306F\u3001\u3053\u306E\u30D5\u30A1\u30A4\u30EB\u3068\u540C\u3058\u30D5\u30A9\u30EB\u30C0\uFF08sw_llm\uFF09\u3092\u4F7F\u3046\u3002\u5225\u306E\u5834\u6240\u306A\u3089 --dir \u304B\u74B0\u5883\u5909\u6570 SW_LLM_DIR \u3067\u6307\u5B9A
import base64, json, os, sys, time, uuid

VERSION = "1.0.0"
DIR = os.environ.get("SW_LLM_DIR") or os.path.dirname(os.path.abspath(__file__))
if "--dir" in sys.argv:
    DIR = sys.argv[sys.argv.index("--dir") + 1]
TIMEOUT = float(os.environ.get("SW_LLM_TIMEOUT", "120"))


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def run_ops(ops, timeout=TIMEOUT):
    """commands.json \u306B\u66F8\u3044\u3066\u3001\u540C\u3058 id \u306E result.json \u304C\u51FA\u308B\u307E\u3067\u5F85\u3064"""
    cid = "mcp-" + uuid.uuid4().hex[:10]
    cmd_path, res_path = os.path.join(DIR, "commands.json"), os.path.join(DIR, "result.json")
    if not os.path.isdir(DIR):
        raise RuntimeError(f"\u4F5C\u696D\u30D5\u30A9\u30EB\u30C0 {DIR} \u304C\u3042\u308A\u307E\u305B\u3093\uFF08\u30A8\u30C7\u30A3\u30BF\u306E\u300C\u{1F916} LLM\u300D\u3067\u4F5C\u3063\u3066\u304F\u3060\u3055\u3044\uFF09")
    tmp = cmd_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"id": cid, "ops": ops}, f, ensure_ascii=False)
    os.replace(tmp, cmd_path)  # \u66F8\u304D\u304B\u3051\u3092\u8AAD\u307E\u308C\u306A\u3044\u3088\u3046\u306B\u3001\u307E\u3068\u3081\u3066\u7F6E\u304D\u63DB\u3048\u308B
    t0 = time.time()
    while time.time() - t0 < timeout:
        time.sleep(0.3)
        try:
            with open(res_path, encoding="utf-8") as f:
                r = json.load(f)
        except Exception:
            continue
        if r.get("id") == cid:
            return r
    raise RuntimeError(f"{int(timeout)} \u79D2\u5F85\u3063\u3066\u3082\u3001\u30A8\u30C7\u30A3\u30BF\u304B\u3089\u8FD4\u4E8B\u304C\u3042\u308A\u307E\u305B\u3093\u3002\u30A8\u30C7\u30A3\u30BF\uFF08\u30D6\u30E9\u30A6\u30B6\uFF09\u3092\u958B\u3044\u3066\u3044\u3066\u3001\u30C4\u30FC\u30EB\u30D0\u30FC\u304C\u300C\u{1F916} LLM\uFF1A\u5F85\u6A5F\u4E2D\u300D\u306B\u306A\u3063\u3066\u3044\u308B\u304B\u78BA\u304B\u3081\u3066\u304F\u3060\u3055\u3044")


def text(s):
    return {"type": "text", "text": s if isinstance(s, str) else json.dumps(s, ensure_ascii=False, indent=1)}


def image_content(rel):
    p = os.path.join(DIR, rel.replace("/", os.sep))
    with open(p, "rb") as f:
        return {"type": "image", "data": base64.b64encode(f.read()).decode(), "mimeType": "image/png"}


def result_contents(r):
    out = [text({k: v for k, v in r.items() if k != "time"})]
    for it in r.get("results") or []:
        if it.get("op") == "screenshot" and it.get("file"):
            try:
                out.append(image_content(it["file"]))
            except Exception as e:
                out.append(text(f"\u753B\u50CF\u3092\u8AAD\u3081\u307E\u305B\u3093\u3067\u3057\u305F: {e}"))
    return out


TOOLS = [
    {
        "name": "sw_help",
        "description": "Stormworks \u30DE\u30C3\u30D7\u30A8\u30C7\u30A3\u30BF\u3067\u4F7F\u3048\u308B\u64CD\u4F5C\uFF08op\uFF09\u3068\u3001\u5EA7\u6A19\u306E\u6C7A\u307E\u308A\u30FB\u5F15\u6570\u306E\u8AAC\u660E\u3092\u8FD4\u3059\u3002\u6700\u521D\u306B 1 \u56DE\u547C\u3076\u3002",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "sw_describe",
        "description": "\u30A8\u30C7\u30A3\u30BF\u306E\u4ECA\u306E\u72B6\u614B\uFF1A\u958B\u3044\u3066\u3044\u308B\u30BF\u30A4\u30EB\u3001\u7F6E\u3044\u305F\u30B9\u30BF\u30F3\u30D7\uFF08id\u30FB\u4F4D\u7F6E\u30FB\u56DE\u8EE2\uFF09\u3001\u7DDA\u8DEF\u3001\u30DB\u30FC\u30E0\u3001\u4FDD\u5B58\u3057\u3066\u3044\u306A\u3044\u5909\u66F4\u3002",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "sw_screenshot",
        "description": "\u30A8\u30C7\u30A3\u30BF\u306E\u753B\u9762\u3092\u753B\u50CF\u3067\u8FD4\u3059\u3002view: top\uFF08\u771F\u4E0A\uFF09/ oblique\uFF08\u659C\u3081\u4E0A\uFF09/ current\uFF08\u4ECA\u306E\u8996\u70B9\uFF09\u3002x, z \u3092\u4E2D\u5FC3\u306B size m \u306E\u7BC4\u56F2\u3092\u5199\u3059\u3002",
        "inputSchema": {
            "type": "object",
            "properties": {
                "view": {"type": "string", "enum": ["top", "oblique", "current"]},
                "x": {"type": "number"}, "z": {"type": "number"}, "size": {"type": "number", "description": "\u5199\u3059\u7BC4\u56F2\u306E\u76EE\u5B89\uFF08m\uFF09"},
            },
        },
    },
    {
        "name": "sw_run",
        "description": "\u30A8\u30C7\u30A3\u30BF\u306E\u64CD\u4F5C\uFF08op\uFF09\u3092\u307E\u3068\u3081\u3066\u4E0A\u304B\u3089\u9806\u306B\u5B9F\u884C\u3059\u308B\u3002\u4F8B: [{\\"op\\":\\"placeStamp\\",\\"file\\":\\"meshes/sw_town/house_gable_a.mesh\\",\\"x\\":10,\\"z\\":-20,\\"rotY\\":90}]\u3002"
                       "\u4F7F\u3048\u308B op \u306F sw_help \u3067\u78BA\u304B\u3081\u308B\uFF08describe\u30FBfindPlace\u30FBlistPlaces\u30FBground\u30FBlistTiles\u30FBlistAssets\u30FBopenTile\u30FBplaceStamp\u30FBplacePrim\u30FBmoveStamp\u30FBdeleteStamp\u30FBundo\u30FBclearExisting\u30FBplaceWorkbench\u30FBplaceSpawn\u30FBsetPoles\u30FBrealTerrain\u30FBrealLocate\u30FBexportTilesToMod\u30FBrebuildMaps\u30FBdrawTrack\u30FBdrawRoad\u30FBplacePlatform\u30FBplatformPart\u30FBflatIsland\u30FBfixBleed\u30FBsave\u30FBscreenshot \u306A\u3069\uFF09\u3002"
                       "\u9014\u4E2D\u3067\u5931\u6557\u3057\u305F\u3089\u305D\u3053\u3067\u6B62\u307E\u308A\u3001\u30A8\u30E9\u30FC\u3092\u8FD4\u3059\u3002screenshot \u306E\u753B\u50CF\u3082\u4E00\u7DD2\u306B\u8FD4\u3059\u3002",
        "inputSchema": {
            "type": "object",
            "properties": {"ops": {"type": "array", "items": {"type": "object"}, "description": "\u64CD\u4F5C\u306E\u4E26\u3073\u3002\u5404\u8981\u7D20\u306F {\\"op\\": \u540D\u524D, ...\u5F15\u6570}"}},
            "required": ["ops"],
        },
    },
]


def call_tool(name, args):
    if name == "sw_help":
        r = run_ops([{"op": "help"}])
        res = (r.get("results") or [{}])[0]
        return [text(res.get("readme") or r)]
    if name == "sw_describe":
        return result_contents(run_ops([{"op": "describe"}]))
    if name == "sw_screenshot":
        op = {"op": "screenshot", "name": "mcp_" + time.strftime("%H%M%S"), "view": args.get("view", "oblique")}
        for k in ("x", "z", "size"):
            if k in args:
                op[k] = args[k]
        return result_contents(run_ops([op]))
    if name == "sw_run":
        ops = args.get("ops")
        if not isinstance(ops, list) or not ops:
            raise RuntimeError("ops\uFF08\u64CD\u4F5C\u306E\u914D\u5217\uFF09\u304C\u5FC5\u8981\u3067\u3059")
        return result_contents(run_ops(ops))
    raise RuntimeError(f"\u77E5\u3089\u306A\u3044\u30C4\u30FC\u30EB: {name}")


def send(msg):
    sys.stdout.write(json.dumps(msg, ensure_ascii=False) + "\\n")
    sys.stdout.flush()


def main():
    # Windows \u3067\u3082 UTF-8 \u3067\u8AAD\u307F\u66F8\u304D\u3059\u308B
    try:
        sys.stdin.reconfigure(encoding="utf-8")
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    log(f"sw_editor_mcp {VERSION}: \u4F5C\u696D\u30D5\u30A9\u30EB\u30C0 {DIR}")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:
            continue
        mid, method, params = req.get("id"), req.get("method"), req.get("params") or {}
        if mid is None:  # \u901A\u77E5\uFF08initialized \u306A\u3069\uFF09\u306F\u8FD4\u4E8B\u306A\u3057
            continue
        try:
            if method == "initialize":
                res = {"protocolVersion": params.get("protocolVersion", "2025-06-18"),
                       "capabilities": {"tools": {}},
                       "serverInfo": {"name": "stormworks-editor", "version": VERSION},
                       "instructions": "Stormworks \u30DE\u30C3\u30D7\u30A8\u30C7\u30A3\u30BF\uFF08\u30D6\u30E9\u30A6\u30B6\uFF09\u3092\u64CD\u4F5C\u3059\u308B\u3002\u307E\u305A sw_help \u3067\u64CD\u4F5C\u306E\u4E00\u89A7\u3092\u8AAD\u307F\u3001sw_describe \u3067\u72B6\u614B\u3092\u898B\u3066\u304B\u3089 sw_run \u3067\u64CD\u4F5C\u3057\u3001sw_screenshot \u3067\u78BA\u304B\u3081\u308B\u3002\u4FDD\u5B58\uFF08save\uFF09\u3059\u308B\u307E\u3067\u30B2\u30FC\u30E0\u306B\u306F\u53CD\u6620\u3055\u308C\u306A\u3044\u3002"}
            elif method == "tools/list":
                res = {"tools": TOOLS}
            elif method == "tools/call":
                try:
                    res = {"content": call_tool(params.get("name"), params.get("arguments") or {}), "isError": False}
                except Exception as e:
                    res = {"content": [text(f"\u30A8\u30E9\u30FC: {e}")], "isError": True}
            elif method == "ping":
                res = {}
            else:
                send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}})
                continue
            send({"jsonrpc": "2.0", "id": mid, "result": res})
        except Exception as e:
            send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32603, "message": str(e)}})


if __name__ == "__main__":
    main()
`;
export { PRIM_RE, TOWN, buildTown, deflicker, flatIslandSoup, parsePrim, primName, primSoup, town_Z2 };
