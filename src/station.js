// 駅の文字（駅名）と小物（自動販売機・発車標・時計・ごみ箱・乗車位置）。
// 文字は、画面用のフォントを大きく描いて輪郭を取り、三角形にする（どの漢字でもよい）
import * as THREE from "three";
import { frameAt, quad, toTyped } from "./rail.js";

const cache = new Map();
// 1 文字 → { w: 送り幅, tris: [[x, y] × 3, …] }（高さ 1、左下が原点）
function glyph(ch) {
  if (cache.has(ch)) {
    return cache.get(ch);
  }
  let N = 112;
  let c = document.createElement("canvas");
  c.width = c.height = N;
  let g = c.getContext("2d", { willReadFrequently: true });
  g.font = `700 ${N * 0.86}px "Noto Sans CJK JP","Noto Sans JP","Yu Gothic","Hiragino Sans","Meiryo",sans-serif`;
  g.textBaseline = "alphabetic";
  let w = Math.min(N, g.measureText(ch).width);
  g.fillStyle = "#000";
  g.fillText(ch, 0, N * 0.86);
  let d = g.getImageData(0, 0, N, N).data;
  let on = (x, y) => x >= 0 && y >= 0 && x < N && y < N && d[(y * N + x) * 4 + 3] > 127;
  // 画素の境目をたどって輪にする（内側を右手に見る）
  let next = new Map();
  let put = (a, b) => {
    let k = a[0] + "," + a[1];
    if (!next.has(k)) {
      next.set(k, []);
    }
    next.get(k).push(b);
  };
  for (let y = 0; y < N; y++) {
    for (let x = 0; x < N; x++) {
      if (on(x, y)) {
        if (!on(x, y - 1)) put([x, y], [x + 1, y]);
        if (!on(x + 1, y)) put([x + 1, y], [x + 1, y + 1]);
        if (!on(x, y + 1)) put([x + 1, y + 1], [x, y + 1]);
        if (!on(x - 1, y)) put([x, y + 1], [x, y]);
      }
    }
  }
  let loops = [];
  for (let [k, L] of next) {
    while (L.length) {
      let s = k.split(",").map(Number);
      let P = [s];
      let q = L.pop();
      let guard = 0;
      while ((q[0] !== s[0] || q[1] !== s[1]) && guard++ < 20000) {
        P.push(q);
        let M = next.get(q[0] + "," + q[1]);
        let a = P[P.length - 2];
        // 角で触れ合う所は、右へ曲がるほうを選ぶ（別の輪にする）
        let i = M.length > 1 ? M.findIndex(r => (q[0] - a[0]) * (r[1] - q[1]) - (q[1] - a[1]) * (r[0] - q[0]) > 0) : 0;
        q = M.splice(Math.max(0, i), 1)[0];
      }
      if (P.length > 3) {
        loops.push(P);
      }
    }
  }
  let simp = P => {
    // いちばん離れた 2 点で割って Douglas–Peucker
    let far = 0;
    let fd = 0;
    P.forEach((p, i) => {
      let e = Math.hypot(p[0] - P[0][0], p[1] - P[0][1]);
      if (e > fd) {
        fd = e;
        far = i;
      }
    });
    let dp = A => {
      let [a, b] = [A[0], A[A.length - 1]];
      let l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
      let m = 0;
      let k = 0;
      for (let i = 1; i < A.length - 1; i++) {
        let e = Math.abs((A[i][0] - a[0]) * (b[1] - a[1]) - (A[i][1] - a[1]) * (b[0] - a[0])) / l;
        if (e > m) {
          m = e;
          k = i;
        }
      }
      return m > 1.15 ? [...dp(A.slice(0, k + 1)).slice(0, -1), ...dp(A.slice(k))] : [a, b];
    };
    return [...dp(P.slice(0, far + 1)).slice(0, -1), ...dp([...P.slice(far), P[0]]).slice(0, -1)];
  };
  let V = loops.map(simp).filter(P => P.length > 2).map(P => P.map(p => new THREE.Vector2(p[0], N - p[1])));
  let area = V.map(P => THREE.ShapeUtils.area(P));
  let sg = Math.sign(area.reduce((a, b) => Math.abs(b) > Math.abs(a) ? b : a, 0));
  let inside = (p, P) => {
    let r = false;
    for (let i = 0, j = P.length - 1; i < P.length; j = i++) {
      if (P[i].y > p.y !== P[j].y > p.y && p.x < (P[j].x - P[i].x) * (p.y - P[i].y) / (P[j].y - P[i].y) + P[i].x) {
        r = !r;
      }
    }
    return r;
  };
  let outs = V.map((P, i) => i).filter(i => Math.sign(area[i]) === sg && Math.abs(area[i]) > 6);
  let holes = V.map((P, i) => i).filter(i => Math.sign(area[i]) !== sg && Math.abs(area[i]) > 6);
  let tris = [];
  for (let i of outs) {
    let H = holes.filter(h => inside(V[h][0], V[i]) && !outs.some(o => o !== i && inside(V[h][0], V[o]) && Math.abs(area[o]) < Math.abs(area[i]))).map(h => V[h]);
    let all = [...V[i], ...H.flat()];
    for (let t of THREE.ShapeUtils.triangulateShape(V[i], H)) {
      tris.push(t.map(k => [all[k].x / N, (all[k].y - N * 0.02) / N]));
    }
  }
  let r = {
    w: w / N,
    tris
  };
  cache.set(ch, r);
  return r;
}

// 面の上に文字を置く。p：文字列の中心、n：面の外向き（水平）、h：文字の高さ、max：これより長ければ横に縮める
function putText(S, text, p, n, h, col, max = 1e9, gap = 0) {
  let G = [...text].map(glyph);
  let W = G.reduce((a, g) => a + g.w, 0) + gap * (G.length - 1);
  let k = Math.min(1, max / (W * h));
  let r = [-n[2], 0, n[0]];   // 正面から見て右（左手系）
  let x = -W / 2;
  for (let g of G) {
    for (let t of g.tris) {
      let q = t.map(([a, b]) => [p[0] + r[0] * (x + a) * h * k, p[1] + (b - 0.44) * h, p[2] + r[2] * (x + a) * h * k]);
      let e = [q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2]];
      let f = [q[2][0] - q[0][0], q[2][1] - q[0][1], q[2][2] - q[0][2]];
      let c = [f[1] * e[2] - f[2] * e[1], f[2] * e[0] - f[0] * e[2], f[0] * e[1] - f[1] * e[0]];
      if (c[0] * n[0] + c[1] * n[1] + c[2] * n[2] < 0) {
        q = [q[0], q[2], q[1]];
      }
      for (let v of q) {
        S.pos.push(...v);
        S.col.push(...col);
        S.nor.push(...n);
      }
    }
    x += g.w + gap;
  }
  return W * h * k;
}

const box = (S, F, x0, x1, z0, z1, y0, y1, col, no = "") => {
  let P = (x, z, y) => F.P(x, z, y);
  let d = [F.d[0], 0, F.d[1]];
  let o = [F.o[0], 0, F.o[1]];
  let m = v => v.map(q => -q);
  if (!no.includes("t")) quad(S, [P(x0, z0, y1), P(x1, z0, y1), P(x1, z1, y1), P(x0, z1, y1)], [0, 1, 0], col);
  if (!no.includes("b")) quad(S, [P(x0, z0, y0), P(x0, z1, y0), P(x1, z1, y0), P(x1, z0, y0)], [0, -1, 0], col);
  quad(S, [P(x1, z0, y0), P(x1, z1, y0), P(x1, z1, y1), P(x1, z0, y1)], d, col);
  quad(S, [P(x0, z0, y0), P(x0, z0, y1), P(x0, z1, y1), P(x0, z1, y0)], m(d), col);
  quad(S, [P(x0, z1, y0), P(x0, z1, y1), P(x1, z1, y1), P(x1, z1, y0)], o, col);
  quad(S, [P(x0, z0, y0), P(x1, z0, y0), P(x1, z0, y1), P(x0, z0, y1)], m(o), col);
};
const empty = () => ({ pos: [], col: [], nor: [] });
const HIT = [100, 100, 100];

// 駅名標：両面・大きめ（幅 2.6 m）。st = { name, kana, prev, next, color }
function nameSignMesh(L, t, side, s, st) {
  let F = frameAt(L, t - 0.6, side, s);
  let A = empty();
  let B = empty();
  let fr = [52, 56, 62];
  let wh = [244, 244, 240];
  let ink = [30, 32, 36];
  let bar = st.color || [240, 120, 20];
  for (let x of [-1.2, 1.2]) {
    box(A, F, x - 0.045, x + 0.045, -0.045, 0.045, 0, 2.55, fr);
    box(B, F, x - 0.05, x + 0.05, -0.05, 0.05, 0, 2.55, HIT);
  }
  box(A, F, -1.35, 1.35, -0.05, 0.05, 1.45, 2.5, fr);
  box(A, F, -1.4, 1.4, -0.11, 0.11, 2.5, 2.6, [150, 152, 156]);
  for (let k of [-1, 1]) {
    let n = [F.o[0] * k, 0, F.o[1] * k];
    let z = k * 0.058;
    let face = (x0, x1, y0, y1, c, e) => quad(A, [F.P(x0, z + k * e, y0), F.P(x1, z + k * e, y0), F.P(x1, z + k * e, y1), F.P(x0, z + k * e, y1)], n, c);
    face(-1.3, 1.3, 1.5, 2.45, wh, 0);
    face(-1.3, 1.3, 1.72, 1.8, bar, 0.006);
    face(-0.1, 0.1, 1.7, 1.82, bar, 0.01);
    let at = (x, y) => F.P(x, z + k * 0.014, y);
    putText(A, st.name, at(0, 2.2), n, 0.4, ink, 2.3, 0.12);
    if (st.kana) {
      putText(A, st.kana, at(0, 1.89), n, 0.13, [80, 84, 90], 1.8);
    }
    // 隣の駅は、線路の進む向きに合わせて書く（L の始まり側＝prev）
    if (st.prev) {
      putText(A, st.prev, at(-0.85, 1.61), n, 0.14, ink, 0.75);
    }
    if (st.next) {
      putText(A, st.next, at(0.85, 1.61), n, 0.14, ink, 0.75);
    }
  }
  return { soup: toTyped(A), phys: toTyped(B), boxes: 2 };
}

// 建物に付ける駅名の板。c：板の中心、n：外向き、w×h
function nameBoard(S, c, n, w, h, text, bg = [34, 70, 140], ink = [250, 250, 250]) {
  let r = [-n[2], 0, n[0]];
  let F = { P: (x, z, y) => [c[0] + r[0] * x + n[0] * z, c[1] + y, c[2] + r[2] * x + n[2] * z], d: [r[0], r[2]], o: [n[0], n[2]] };
  box(S, F, -w / 2, w / 2, -0.12, 0, -h / 2, h / 2, bg);
  putText(S, text, [c[0] + n[0] * 0.02, c[1], c[2] + n[2] * 0.02], n, h * 0.72, ink, w * 0.9, 0.08);
}

// 小物。b＝ホームの使える幅 { seam, z0, z1 }（z：線路側が負）
function propMesh(kind, L, t, side, s, b) {
  let F = frameAt(L, t, side, s);
  let A = empty();
  let B = empty();
  let hit = (x0, x1, z0, z1, y0, y1) => box(B, F, x0, x1, z0, z1, y0, y1, HIT);
  let zb = b.seam ? 0.42 : b.z1 - 0.1;
  if (kind === "vending") {
    [[-1.05, [196, 44, 40]], [0.03, [40, 92, 168]]].forEach(([x, col]) => {
      box(A, F, x, x + 1.02, zb - 0.72, zb, 0.06, 1.86, col);
      box(A, F, x + 0.04, x + 0.98, zb - 0.68, zb - 0.04, 0, 0.06, [50, 52, 56]);
      let z = zb - 0.72;
      let n = [-F.o[0], 0, -F.o[1]];
      let face = (x0, x1, y0, y1, c, e) => quad(A, [F.P(x + x0, z - e, y0), F.P(x + x1, z - e, y0), F.P(x + x1, z - e, y1), F.P(x + x0, z - e, y1)], n, c);
      face(0.07, 0.95, 0.85, 1.74, [236, 240, 242], 0.01);
      let C = [[210, 60, 50], [60, 130, 70], [40, 80, 160], [226, 180, 60], [120, 70, 40], [230, 230, 226]];
      for (let r = 0; r < 3; r++) {
        for (let i = 0; i < 7; i++) {
          face(0.12 + i * 0.115, 0.2 + i * 0.115, 0.95 + r * 0.27, 1.13 + r * 0.27, C[(i * 5 + r * 3 + (x > 0 ? 2 : 0)) % 6], 0.02);
        }
      }
      face(0.12, 0.72, 0.22, 0.46, [34, 36, 40], 0.01);
      face(0.76, 0.92, 0.56, 0.76, [60, 64, 70], 0.01);
    });
    hit(-1.05, 1.05, zb - 0.72, zb, 0, 1.86);
  } else if (kind === "trash") {
    [[60, 110, 170], [70, 130, 80], [150, 152, 154]].forEach((c, i) => {
      let x = -0.75 + i * 0.5;
      box(A, F, x, x + 0.46, zb - 0.45, zb, 0, 0.92, [196, 198, 200]);
      box(A, F, x, x + 0.46, zb - 0.46, zb + 0.01, 0.8, 0.98, c);
      box(A, F, x + 0.13, x + 0.33, zb - 0.475, zb - 0.46, 0.84, 0.94, [30, 32, 34]);
    });
    hit(-0.75, 0.75, zb - 0.46, zb, 0, 0.98);
  } else if (kind === "led") {
    // 発車標：屋根から吊る。ホームの前後から読める
    let z = b.seam ? 0 : (b.z0 + b.z1) / 2;
    let w = 1.15;
    for (let q of [-0.8, 0.8]) {
      box(A, F, -0.03, 0.03, z + q - 0.03, z + q + 0.03, 3.45, 4.75, [96, 100, 106]);
    }
    box(A, F, -0.13, 0.13, z - w, z + w, 2.85, 3.45, [38, 40, 44]);
    for (let k of [-1, 1]) {
      let n = [F.d[0] * k, 0, F.d[1] * k];
      let x = k * 0.14;
      let face = (z0, z1, y0, y1, c, e) => quad(A, [F.P(x + k * e, z + z0, y0), F.P(x + k * e, z + z1, y0), F.P(x + k * e, z + z1, y1), F.P(x + k * e, z + z0, y1)], n, c);
      face(-w + 0.06, w - 0.06, 2.92, 3.38, [14, 15, 17], 0);
      // 正面から見て右＝r。左から 種別・時刻・行先
      let r = [-n[2], n[0]];
      let sg = r[0] * F.o[0] + r[1] * F.o[1] > 0 ? 1 : -1;
      [["普通", "9:15", [230, 160, 40]], ["快速", "9:28", [90, 200, 110]]].forEach(([a, h, c], i) => {
        let y = 3.27 - i * 0.22;
        putText(A, a, F.P(x + k * 0.01, z - sg * 0.75, y), n, 0.17, c);
        putText(A, h, F.P(x + k * 0.01, z - sg * 0.15, y), n, 0.17, [236, 170, 50]);
        face(...(sg > 0 ? [0.2, 0.95] : [-0.95, -0.2]), y - 0.045, y + 0.045, [150, 100, 30], 0.008);
      });
    }
  } else if (kind === "clock") {
    let z = b.seam ? 0 : (b.z0 + b.z1) / 2;
    box(A, F, -0.025, 0.025, z - 0.025, z + 0.025, 3.55, 4.75, [96, 100, 106]);
    box(A, F, -0.08, 0.08, z - 0.32, z + 0.32, 2.91, 3.55, [60, 64, 70]);
    for (let k of [-1, 1]) {
      let n = [F.d[0] * k, 0, F.d[1] * k];
      let x = k * 0.088;
      let p = (a, r, e = 0) => F.P(x + k * e, z + Math.sin(a) * r, 3.23 + Math.cos(a) * r);
      for (let i = 0; i < 12; i++) {
        let a = i * Math.PI / 6;
        quad(A, [p(0, 0), p(a, 0.28), p(a + Math.PI / 12, 0.28), p(a + Math.PI / 6, 0.28)], n, [246, 246, 242]);
        quad(A, [p(a - 0.03, 0.22, 0.004), p(a + 0.03, 0.22, 0.004), p(a + 0.03, 0.26, 0.004), p(a - 0.03, 0.26, 0.004)], n, [40, 42, 46]);
      }
      let r = [-n[2], n[0]];
      let sg = r[0] * F.o[0] + r[1] * F.o[1] > 0 ? 1 : -1;
      for (let [a, l, w] of [[sg * 0.3 * Math.PI * 2 / 1.2, 0.2, 0.012], [-sg * 1.45, 0.14, 0.018]]) {
        let u = [Math.sin(a), Math.cos(a)];
        let q = (f, g) => F.P(x + k * 0.008, z + u[0] * f - u[1] * g, 3.23 + u[1] * f + u[0] * g);
        quad(A, [q(-0.03, -w), q(l, -w), q(l, w), q(-0.03, w)], n, [24, 26, 30]);
      }
    }
  }
  return { soup: toTyped(A), phys: toTyped(B), boxes: B.pos.length ? 1 : 0 };
}

// 乗車位置の白線：ホームの線路側、3.2 m おきに 2 本ずつ
function boardMarks(L, t, side) {
  let A = empty();
  let F0 = frameAt(L, t, side, 0);
  for (let s = 5; s < F0.total - 4; s += 6.4) {
    let F = frameAt(L, t, side, s);
    for (let x of [-0.75, 0.75]) {
      let z0 = -(2 * t) + 1.28;
      quad(A, [F.P(x - 0.05, z0, 0.016), F.P(x + 0.05, z0, 0.016), F.P(x + 0.05, z0 + 0.7, 0.016), F.P(x - 0.05, z0 + 0.7, 0.016)], [0, 1, 0], [238, 238, 234]);
    }
  }
  return { soup: toTyped(A), phys: toTyped(empty()), boxes: 0 };
}

const PROPS = ["vending", "trash", "led", "clock"];
export { PROPS, boardMarks, nameBoard, nameSignMesh, propMesh, putText };
