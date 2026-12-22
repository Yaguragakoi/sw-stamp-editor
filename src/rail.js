
//   道床（砂利色 174,150,121）：中心から ±2.18 m
//   レール（暗い色 45,34,32）：中心から 0.74〜1.10 m（左右とも。幅 0.36 m）← ここに台車の車輪が乗る
// 寸法はバニラの線路（地形に描かれた線路）から測ったもの。RailPoint を結ぶ線が中心、高さは RailPoint の y − 0.03
// 線路メッシュ（鉄道モード用）
const RAIL = {
  inner: 0.74,
  outer: 1.1,
  bed: 2.18,
  top: -0.03
};
const COL = {
  ballast: [174, 150, 121],
  steel: [45, 34, 32],
  sleeper: [92, 78, 66]
};
// 面（四角形 q、外向きの法線 n）を三角形 2 枚で足す（左手系：表は cross(u,v) が法線と逆向き）
function quad(S, q, n, col) {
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

// 箱（x0..x1, y0..y1, z0..z1）。bottom=false なら底面を省く
function box(S, x0, x1, y0, y1, z0, z1, col, bottom = false) {
  quad(S, [[x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1]], [0, 1, 0], col);
  if (bottom) {
    quad(S, [[x0, y0, z0], [x0, y0, z1], [x1, y0, z1], [x1, y0, z0]], [0, -1, 0], col);
  }
  quad(S, [[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], [0, 0, 1], col);
  quad(S, [[x0, y0, z0], [x0, y1, z0], [x1, y1, z0], [x1, y0, z0]], [0, 0, -1], col);
  quad(S, [[x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [x1, y0, z1]], [1, 0, 0], col);
  quad(S, [[x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0]], [-1, 0, 0], col);
}

const norm2 = (dy, dz) => {
  let l = Math.hypot(dy, dz);
  return [0, dy / l, dz / l];
};
// style: 'flat' バニラと同じ平らな塗り分け / '3d' レール・枕木・道床を立体に
// 直線の線路（X 方向に長さ len、中心線 z=0、RailPoint の高さ y=0）
function straightRail(len, style = "3d", o = {}) {
  let S = {
    pos: [],
    col: [],
    nor: []
  };
  let R = {
    ...RAIL,
    ...o
  };
  let y0 = R.top;
  if (style === "flat") {
    // バニラと同じ：道床の帯に、レールの帯 2 本
    let strips = [[-R.bed, -R.outer, COL.ballast], [-R.outer, -R.inner, COL.steel], [-R.inner, R.inner, COL.ballast], [R.inner, R.outer, COL.steel], [R.outer, R.bed, COL.ballast]];
    for (let [z0, z1, c] of strips) {
      quad(S, [[0, y0, z0], [len, y0, z0], [len, y0, z1], [0, y0, z1]], [0, 1, 0], c);
    }
    return S;
  }
  // 立体：レールの上面をバニラの高さ（y0）にそろえる。枕木・道床はその下
  let railH = o.railH ?? 0.16;
  let slH = o.sleeperH ?? 0.12;
  let slTop = y0 - railH;
  let bedTop = slTop - 0.02;
  let bedBot = bedTop - (o.bedH ?? 0.35);
  // 道床の上面の半幅（ここから ±bed まで斜面）
  let bedFlat = o.bedFlat ?? 1.75;
  // 道床：上面＋左右の斜面（端は地面に埋まる高さまで）
  quad(S, [[0, bedTop, -bedFlat], [len, bedTop, -bedFlat], [len, bedTop, bedFlat], [0, bedTop, bedFlat]], [0, 1, 0], COL.ballast);
  for (let sg of [-1, 1]) {
    let a = bedFlat * sg;
    let b = R.bed * sg;
    quad(S, [[0, bedTop, a], [len, bedTop, a], [len, bedBot, b], [0, bedBot, b]], norm2(R.bed - bedFlat, (bedTop - bedBot) * sg), COL.ballast);
  }
  // 端の断面（台形）
  for (let [x, nx] of [[0, -1], [len, 1]]) {
    quad(S, [[x, bedBot, -R.bed], [x, bedTop, -bedFlat], [x, bedTop, bedFlat], [x, bedBot, R.bed]], [nx, 0, 0], COL.ballast);
  }
  // 枕木（0.6 m 間隔、幅 0.24、長さ ±1.30）
  let pitch = o.pitch ?? 0.6;
  let sw = 0.24;
  let sl = o.sleeperHalf ?? 1.3;
  let n = Math.max(1, Math.round(len / pitch));
  for (let i = 0; i < n; i++) {
    let xc = (i + 0.5) * (len / n);
    box(S, xc - sw / 2, xc + sw / 2, slTop - slH, slTop, -sl, sl, COL.sleeper);
  }
  // レール：上面 0.74〜1.10（台車が乗る幅そのまま）、下へ railH
  for (let sg of [-1, 1]) {
    let z0 = sg < 0 ? -R.outer : R.inner;
    let z1 = sg < 0 ? -R.inner : R.outer;
    box(S, 0, len, slTop, y0, z0, z1, COL.steel, false);
  }
  return S;
}

const SG = {
  g: 0.925,
  top: 0.04,
  headW: 0.14,
  head2W: 0.18,
  headY: 0.02,
  headBot: -0.03,
  webW: 0.06,
  webTop: -0.06,
  webBot: -0.29,
  footW: 0.34,
  footY: -0.34,
  slHalf: 1.445,
  slLen: 0.474,
  slPitch: 1,
  slTop: -0.34,
  slMid: -0.41,
  slMidHalf: 0.355,
  slSlopeHalf: 0.665,
  slBot: -0.55,
  bedTop: -0.5,
  bedHalf: 1.7,
  bedEdge: 2.73,
  bedBot: -1.03
};
const SG_COL = {
  top: [178, 178, 179],
  head: [77, 79, 78],
  rail: [78, 53, 51],
  sleeper: [79, 71, 71],
  sleeperMid: [101, 92, 91],
  ballast: [141, 139, 141]
};
function rail_P2(n, t, e, i, s = false) {
  for (let r = 0; r < e.length - (s ? 0 : 1); r++) {
    let [o, a] = e[r];
    let [l, c] = e[(r + 1) % e.length];
    let h = l - o;
    let f = c - a;
    let u = Math.hypot(h, f);
    if (u < 1e-9) {
      continue;
    }
    let d = [0, -h / u, f / u];
    quad(n, [[0, a, o], [t, a, o], [t, c, l], [0, c, l]], d, Array.isArray(i[0]) ? i[r] : i);
  }
}

function rail_I2(n, t, e, i, s) {
  for (let r = 1; r < e.length - 1; r++) {
    let o = [[t, e[0][1], e[0][0]], [t, e[r][1], e[r][0]], [t, e[r + 1][1], e[r + 1][0]]];
    quad(n, [o[0], o[1], o[2], o[2]], [s, 0, 0], i);
  }
}

function sgaugeRail(n) {
  let t = {
    pos: [],
    col: [],
    nor: []
  };
  let e = SG;
  let i = SG_COL;
  let s = [[e.bedEdge, e.bedBot], [e.bedHalf, e.bedTop], [-e.bedHalf, e.bedTop], [-e.bedEdge, e.bedBot]];
  rail_P2(t, n, s, i.ballast);
  for (let [a, l] of [[0, -1], [n, 1]]) {
    rail_I2(t, a, s, i.ballast, l);
  }
  let r = Math.max(1, Math.round(n / e.slPitch));
  let o = [[-e.slHalf, e.slTop], [-e.slSlopeHalf, e.slTop], [-e.slMidHalf, e.slMid], [e.slMidHalf, e.slMid], [e.slSlopeHalf, e.slTop], [e.slHalf, e.slTop]];
  for (let a = 0; a < r; a++) {
    let l = (a + 0.5) * (n / r);
    let c = l - e.slLen / 2;
    let h = l + e.slLen / 2;
    for (let u = 0; u < o.length - 1; u++) {
      let [d, p] = o[u];
      let [g, m] = o[u + 1];
      let x = g - d;
      let y = m - p;
      let _ = Math.hypot(x, y);
      quad(t, [[c, p, d], [h, p, d], [h, m, g], [c, m, g]], [0, x / _, -y / _], u === 2 ? i.sleeperMid : i.sleeper);
    }
    quad(t, [[c, e.slBot, e.slHalf], [h, e.slBot, e.slHalf], [h, e.slTop, e.slHalf], [c, e.slTop, e.slHalf]], [0, 0, 1], i.sleeper);
    quad(t, [[c, e.slBot, -e.slHalf], [c, e.slTop, -e.slHalf], [h, e.slTop, -e.slHalf], [h, e.slBot, -e.slHalf]], [0, 0, -1], i.sleeper);
    let f = [[-e.slHalf, e.slBot], ...o, [e.slHalf, e.slBot]];
    for (let [u, d] of [[c, -1], [h, 1]]) {
      rail_I2(t, u, f, i.sleeper, d);
    }
  }
  for (let a of [-1, 1]) {
    let l = a * e.g;
    let c = u => u / 2;
    let h = [[l - c(e.footW), e.footY], [l + c(e.footW), e.footY], [l + c(e.webW), e.webBot], [l + c(e.webW), e.webTop], [l + c(e.head2W), e.headBot], [l + c(e.head2W), e.headY], [l + c(e.headW), e.top], [l - c(e.headW), e.top], [l - c(e.head2W), e.headY], [l - c(e.head2W), e.headBot], [l - c(e.webW), e.webTop], [l - c(e.webW), e.webBot]];
    let f = h.map((u, d) => d === 6 ? i.top : d === 5 || d === 7 ? i.head : i.rail);
    rail_P2(t, n, h, f, true);
  }
  return t;
}

const toTyped = S => ({
  pos: new Float32Array(S.pos),
  col: new Uint8Array(S.col),
  nor: new Float32Array(S.nor)
});
function parseTrackGraph(n) {
  let t = {};
  let e = (n.match(/<train_tracks>([\s\S]*?)<\/train_tracks>/) || [])[1];
  if (!e) {
    return t;
  }
  for (let i of e.matchAll(/<track id="([^"]+)"[^>]*>([\s\S]*?)<\/track>/g)) {
    let s = (i[2].match(/<transform([^>]*)\/?>/) || [])[1] || "";
    let r = {};
    for (let o of s.matchAll(/(\d\d)="([-\d.eE+]+)"/g)) {
      r[o[1]] = parseFloat(o[2]);
    }
    t[i[1]] = {
      p: [r[30] || 0, r[31] || 0, r[32] || 0],
      links: [...((i[2].match(/<links>([\s\S]*?)<\/links>/) || [])[1] || "").matchAll(/id="([^"]+)"/g)].map(o => o[1])
    };
  }
  for (let [i, s] of Object.entries(t)) {
    s.links = s.links.filter(r => t[r] && r !== i);
  }
  for (let [i, s] of Object.entries(t)) {
    for (let r of s.links) {
      if (!t[r].links.includes(i)) {
        t[r].links.push(i);
      }
    }
  }
  return t;
}

const isNewTrack = n => /^swt\d+_/.test(n);
const NEWTRACK = {
  rpAboveBed: 0.5,
  meshDy: -0.05,
  bedHalf: 2.3,
  gap: 5
};
function isEdgeEnd(n, t = 500) {
  return n.links.length <= 1 && (Math.abs(n.p[0]) > t - 2 || Math.abs(n.p[2]) > t - 2);
}

function raiseMap(n, t, e = 50, i = 500, s = null) {
  let r = {};
  let o = [];
  for (let [l, c] of Object.entries(n)) {
    if (!isNewTrack(l) && isEdgeEnd(c, i) && (!s || !s.has(l))) {
      r[l] = 0;
      o.push(l);
    }
  }
  while (o.length) {
    o.sort((h, f) => r[h] - r[f]);
    let l = o.shift();
    let c = n[l];
    for (let h of c.links) {
      let f = r[l] + Math.hypot(n[h].p[0] - c.p[0], n[h].p[2] - c.p[2]);
      if (r[h] === undefined || f < r[h]) {
        if (r[h] === undefined) {
          o.push(h);
        }
        r[h] = f;
      }
    }
  }
  let a = {};
  for (let l of Object.keys(n)) {
    a[l] = isNewTrack(l) ? 0 : e > 0 && r[l] !== undefined ? t * Math.min(1, r[l] / e) : t;
  }
  return a;
}

function shiftTracks(n, t) {
  return n.replace(/<train_tracks>[\s\S]*?<\/train_tracks>/, e => e.replace(/(<track id="([^"]+)"[^>]*>\s*<transform)([^>]*?)(\/?>)/g, (i, s, r, o, a) => {
    let l = typeof t == "number" ? t : t[r] || 0;
    if (/\b31="/.test(o)) {
      return s + o.replace(/\b31="([-\d.eE+]+)"/, (c, h) => `31="${+(parseFloat(h) + l).toFixed(6)}"`) + a;
    } else {
      return `${s + o} 31="${+l.toFixed(6)}"${a}`;
    }
  }));
}

const encodeJoined = n => [...n].map(t => (t.match(/^train_(\d+)$/) || [])[1]).filter(Boolean).sort((t, e) => t - e).join("-");
const decodeJoined = n => new Set(n.split("-").filter(Boolean).map(t => `train_${t}`));
function stripRailMeshes(n) {
  let raise = 0;
  let ramp = 0;
  let joined = null;
  let meshDy = null;
  let text = n.replace(/[\t ]*<(mesh|physics_mesh)\s+id="swr_rail_r(-?\d+)(?:_m(\d+))?(?:_d(-?\d+))?(?:_j([\d-]+))?_\w+"[^>]*?(?:\/>|>[\s\S]*?<\/\1>)[\t ]*\r?\n?/g, (l, c, h, f, u, d) => {
    raise = parseInt(h, 10) / 100;
    ramp = f ? parseInt(f, 10) : 0;
    if (u !== undefined) {
      meshDy = parseInt(u, 10) / 100;
    }
    if (d) {
      joined = decodeJoined(d);
    }
    return "";
  });
  if (meshDy === null) {
    meshDy = raise ? -0.05 : 0;
  }
  if (!raise) {
    return {
      text,
      raise,
      ramp,
      joined,
      meshDy
    };
  }
  let o = raiseMap(parseTrackGraph(text), raise, ramp, 500, joined);
  let a = {};
  for (let l in o) {
    a[l] = -o[l];
  }
  return {
    text: shiftTracks(text, a),
    raise,
    ramp,
    joined,
    meshDy
  };
}

function trackChains(n) {
  let seen = new Set();
  let e = (r, o) => r < o ? r + "|" + o : o + "|" + r;
  let i = [];
  let s = (r, o) => {
    let a = [r, o];
    for (seen.add(e(r, o));;) {
      let l = a[a.length - 1];
      let c = n[l];
      if (c.links.length !== 2) {
        break;
      }
      let h = c.links.find(f => f !== a[a.length - 2]);
      if (!h || seen.has(e(l, h))) {
        if (h === a[0]) {
          a.push(h);
        }
        break;
      }
      seen.add(e(l, h));
      a.push(h);
    }
    return a;
  };
  for (let [r, o] of Object.entries(n)) {
    if (o.links.length !== 2) {
      for (let a of o.links) {
        if (!seen.has(e(r, a))) {
          i.push(s(r, a));
        }
      }
    }
  }
  for (let [r, o] of Object.entries(n)) {
    for (let a of o.links) {
      if (!seen.has(e(r, a))) {
        i.push(s(r, a));
      }
    }
  }
  return i.flatMap(r => splitSharp(n, r));
}

function splitSharp(n, t, e = 0.5) {
  let i = [];
  let s = [t[0]];
  for (let r = 1; r < t.length; r++) {
    s.push(t[r]);
    if (r < t.length - 1) {
      let p = n[t[r - 1]].p;
      let a = n[t[r]].p;
      let l = n[t[r + 1]].p;
      let c = a[0] - p[0];
      let h = a[2] - p[2];
      let f = l[0] - a[0];
      let u = l[2] - a[2];
      let d = Math.hypot(c, h);
      let p2 = Math.hypot(f, u);
      if (d > 0.000001 && p2 > 0.000001 && (c * f + h * u) / (d * p2) < e) {
        i.push(s);
        s = [t[r]];
      }
    }
  }
  i.push(s);
  return i.filter(r => r.length >= 2);
}

const rail_D0 = (n, t) => [n[0] - t[0], n[1] - t[1], n[2] - t[2]];
const rail_Gn = (n, t) => {
  let e = Math.hypot(n, t) || 1;
  return [n / e, t / e];
};
function cleanLine(n, t = 0.4) {
  let e = n.filter((i, s) => s === 0 || s === n.length - 1 || Math.hypot(i[0] - n[s - 1][0], i[2] - n[s - 1][2]) >= t);
  if (e.length >= 2 && Math.hypot(e[e.length - 1][0] - e[e.length - 2][0], e[e.length - 1][2] - e[e.length - 2][2]) < t && e.length > 2) {
    e.splice(e.length - 2, 1);
  }
  for (let i = 0; i < 4; i++) {
    let s = false;
    let r = [e[0]];
    for (let o = 1; o < e.length - 1; o++) {
      let a = r[r.length - 1];
      let l = e[o];
      let c = e[o + 1];
      let h = l[0] - a[0];
      let f = l[2] - a[2];
      let u = c[0] - l[0];
      let d = c[2] - l[2];
      if (h * u + f * d < 0) {
        s = true;
        continue;
      }
      r.push(l);
    }
    r.push(e[e.length - 1]);
    e = r;
    if (!s) {
      break;
    }
  }
  return e;
}

function railLine(P, t = {}) {
  let e = P.length > 2 && Math.hypot(...rail_D0(P[0], P[P.length - 1])) < 0.001;
  if (!e) {
    P = cleanLine(P);
  }
  if (t.smooth > 0 && P.length > 2) {
    let o = [];
    for (let a = 0; a < P.length - 1; a++) {
      let l = P[Math.max(0, a - 1)];
      let c = P[a];
      let h = P[a + 1];
      let f = P[Math.min(P.length - 1, a + 2)];
      let u = Math.hypot(h[0] - c[0], h[2] - c[2]);
      let d = Math.max(1, Math.ceil(u / t.smooth));
      for (let p = 0; p < d; p++) {
        let g = p / d;
        let m = g * g;
        let x = m * g;
        o.push([0, 1, 2].map(y => (c[y] * 2 + (-l[y] + h[y]) * g + (l[y] * 2 - c[y] * 5 + h[y] * 4 - f[y]) * m + (-l[y] + c[y] * 3 - h[y] * 3 + f[y]) * x) * 0.5));
      }
    }
    o.push(P[P.length - 1]);
    P = e ? o : cleanLine(o, 0.05);
  }
  let i = P => {
    let a = P.length;
    let closed = a > 2 && Math.hypot(...rail_D0(P[0], P[a - 1])) < 0.001;
    let seg = [];
    for (let f = 0; f < a - 1; f++) {
      seg.push(rail_Gn(P[f + 1][0] - P[f][0], P[f + 1][2] - P[f][2]));
    }
    let fr = P.map((f, u) => {
      let d = seg[Math.max(0, u - 1)];
      let p = seg[Math.min(a - 2, u)];
      if (closed && (u === 0 || u === a - 1)) {
        d = seg[a - 2];
        p = seg[0];
      }
      let g = rail_Gn(d[0] + p[0], d[1] + p[1]);
      let m = Math.min(1.6, 1 / Math.max(0.3, g[0] * p[0] + g[1] * p[1]));
      return {
        lat: [-g[1] * m, g[0] * m]
      };
    });
    return {
      P,
      seg,
      fr,
      closed
    };
  };
  if (P.length < 2) {
    return {
      P,
      seg: [],
      fr: [],
      closed: false
    };
  }
  let s = i(P);
  let halfW = t.halfW ?? SG.slHalf;
  for (let o = 0; o < 200 && !s.closed && s.P.length > 2; o++) {
    let a = -1;
    for (let c = 0; c < s.P.length - 1 && a < 0; c++) {
      for (let h of [-halfW, halfW]) {
        let f = s.P[c][0] + s.fr[c].lat[0] * h;
        let u = s.P[c][2] + s.fr[c].lat[1] * h;
        let d = s.P[c + 1][0] + s.fr[c + 1].lat[0] * h;
        let p = s.P[c + 1][2] + s.fr[c + 1].lat[1] * h;
        if ((d - f) * s.seg[c][0] + (p - u) * s.seg[c][1] <= 0.0001) {
          a = c;
          break;
        }
      }
    }
    if (a < 0) {
      break;
    }
    let l = s.P.slice();
    l.splice(a + 1 < l.length - 1 ? a + 1 : a, 1);
    s = i(l);
  }
  return s;
}

function railAlong(n, t, e = {}) {
  let i = SG;
  let s = SG_COL;
  let r = railLine(t, e);
  t = r.P;
  let o = t.length;
  if (o < 2) {
    return;
  }
  let closed = r.closed;
  let seg = r.seg;
  let fr = r.fr;
  let h = (x, y, _) => [t[x][0] + fr[x].lat[0] * y, t[x][1] + _, t[x][2] + fr[x].lat[1] * y];
  // まっすぐな所は長い 1 本に（弦からのずれ 7 mm まで、長さ 16 m まで）
  let unit = (a, b) => {
    let l = Math.hypot(b[0] - a[0], b[2] - a[2]) || 1;
    return [(b[0] - a[0]) / l, (b[2] - a[2]) / l];
  };
  let cuts = [0];
  while (cuts[cuts.length - 1] < o - 1) {
    let v = cuts[cuts.length - 1];
    let w = v + 1;
    for (; w < o - 1; w++) {
      let a = t[v];
      let d = [0, 1, 2].map(k => t[w + 1][k] - a[k]);
      let L = Math.hypot(...d);
      if (L > 16 || L < 1e-6) {
        break;
      }
      let far = false;
      for (let k = v + 1; k <= w && !far; k++) {
        let p = [0, 1, 2].map(q => t[k][q] - a[q]);
        let u = (p[0] * d[0] + p[1] * d[1] + p[2] * d[2]) / (L * L);
        far = Math.hypot(p[0] - d[0] * u, p[1] - d[1] * u, p[2] - d[2] * u) > 0.007;
      }
      if (far) {
        break;
      }
    }
    cuts.push(w);
  }
  for (let x of [-1, 1]) {
    let y = x * i.g;
    let _ = v => v / 2;
    let M = [[y - _(i.footW), i.footY], [y + _(i.footW), i.footY], [y + _(i.webW), i.webBot], [y + _(i.webW), i.webTop], [y + _(i.head2W), i.headBot], [y + _(i.head2W), i.headY], [y + _(i.headW), i.top], [y - _(i.headW), i.top], [y - _(i.head2W), i.headY], [y - _(i.head2W), i.headBot], [y - _(i.webW), i.webTop], [y - _(i.webW), i.webBot]];
    for (let q = 0; q < cuts.length - 1; q++) {
      let v = cuts[q];
      let v1 = cuts[q + 1];
      let w = v1 === v + 1 ? seg[v] : unit(t[v], t[v1]);
      let S = [-w[1], w[0]];
      for (let A = 0; A < M.length; A++) {
        // レールの底と頭の下は見えないので張らない
        if (A === 0 || A === 3 || A === 9) {
          continue;
        }
        let [b, E] = M[A];
        let [R, C] = M[(A + 1) % M.length];
        let P = R - b;
        let I = C - E;
        let z = Math.hypot(P, I);
        if (z < 1e-9) {
          continue;
        }
        let L = I / z;
        let k = -P / z;
        let N = [S[0] * L, k, S[1] * L];
        quad(n, [h(v, b, E), h(v1, b, E), h(v1, R, C), h(v, R, C)], N, A === 6 ? s.top : A === 5 || A === 7 ? s.head : s.rail);
      }
    }
    if (!closed) {
      for (let [v, w] of [[0, -1], [o - 1, 1]]) {
        let S = seg[Math.min(v, o - 2)];
        let A = [S[0] * w, 0, S[1] * w];
        for (let b = 1; b < M.length - 1; b++) {
          let E = h(v, ...M[0]);
          let R = h(v, ...M[b]);
          let C = h(v, ...M[b + 1]);
          quad(n, [E, R, C, C], A, s.rail);
        }
      }
    }
  }
  let f = [0];
  for (let x = 0; x < o - 1; x++) {
    f.push(f[x] + Math.hypot(t[x + 1][0] - t[x][0], t[x + 1][2] - t[x][2]));
  }
  let u = f[o - 1];
  let d = Math.max(1, Math.round(u / i.slPitch));
  // 枕木の上は 3 枚（端 → 真ん中のくぼみ → 端）
  let p = [[-i.slHalf, i.slTop], [-i.slMidHalf, i.slMid], [i.slMidHalf, i.slMid], [i.slHalf, i.slTop]];
  let sleeperBot = e.sleeperBot ?? i.slBot;
  let m = 0;
  for (let x = 0; x < d; x++) {
    let y = (x + 0.5) * (u / d);
    while (m < o - 2 && f[m + 1] < y) {
      m++;
    }
    let _ = (y - f[m]) / Math.max(1e-9, f[m + 1] - f[m]);
    let M = seg[m];
    let v = [-M[1], M[0]];
    let w = [0, 1, 2].map(R => t[m][R] + (t[m + 1][R] - t[m][R]) * _);
    let S = (R, C, P) => [w[0] + M[0] * R + v[0] * C, w[1] + P, w[2] + M[1] * R + v[1] * C];
    let A = -i.slLen / 2;
    let b = i.slLen / 2;
    for (let R = 0; R < p.length - 1; R++) {
      let [C, P] = p[R];
      let [I, z] = p[R + 1];
      let L = I - C;
      let k = z - P;
      let N = Math.hypot(L, k);
      let Z = [v[0] * (-k / N), L / N, v[1] * (-k / N)];
      quad(n, [S(A, C, P), S(b, C, P), S(b, I, z), S(A, I, z)], Z, R === 1 ? s.sleeperMid : s.sleeper);
    }
    quad(n, [S(A, i.slHalf, sleeperBot), S(b, i.slHalf, sleeperBot), S(b, i.slHalf, i.slTop), S(A, i.slHalf, i.slTop)], [v[0], 0, v[1]], s.sleeper);
    quad(n, [S(A, -i.slHalf, sleeperBot), S(A, -i.slHalf, i.slTop), S(b, -i.slHalf, i.slTop), S(b, -i.slHalf, sleeperBot)], [-v[0], 0, -v[1]], s.sleeper);
    let E = [[-i.slHalf, sleeperBot], ...p, [i.slHalf, sleeperBot]];
    for (let [R, C] of [[A, -1], [b, 1]]) {
      for (let P = 1; P < E.length - 1; P++) {
        let I = S(R, ...E[0]);
        let z = S(R, ...E[P]);
        let L = S(R, ...E[P + 1]);
        quad(n, [I, z, L, L], [M[0] * C, 0, M[1] * C], s.sleeper);
      }
    }
  }
}

function railCollision(n, t, e = true) {
  let i = [100, 100, 100];
  let s = 0;
  let r = (o, a, l, c, h, f) => {
    let u = rail_Gn(a[0] - o[0], a[2] - o[2]);
    let d = [-u[1], u[0]];
    let p = (S, A, b) => [S[0] + d[0] * A, S[1] + b, S[2] + d[1] * A];
    let g = p(o, l, h);
    let m = p(o, c, h);
    let x = p(o, c, f);
    let y = p(o, l, f);
    let _ = p(a, l, h);
    let M = p(a, c, h);
    let v = p(a, c, f);
    let w = p(a, l, f);
    quad(n, [y, x, v, w], [0, 1, 0], i);
    quad(n, [g, _, M, m], [0, -1, 0], i);
    quad(n, [m, M, v, x], [-u[1], 0, u[0]], i);
    quad(n, [g, y, w, _], [u[1], 0, -u[0]], i);
    quad(n, [g, m, x, y], [-u[0], 0, -u[1]], i);
    quad(n, [_, w, v, M], [u[0], 0, u[1]], i);
  };
  for (let o = 0; o < t.length - 1; o++) {
    let a = t[o];
    let l = t[o + 1];
    if (!(Math.hypot(l[0] - a[0], l[2] - a[2]) < 0.001) && (r(a, l, -SG.slHalf, SG.slHalf, SG.slBot, SG.slTop), s++, e)) {
      for (let c of [-1, 1]) {
        let h = c * SG.g;
        let f = SG.head2W / 2;
        r(a, l, h - f, h + f, SG.slTop, SG.top);
        s++;
      }
    }
  }
  return s;
}

const BED_SLAB = {
  half: 2.05,
  above: 0.02,
  col: [98, 96, 92]
};
function bedSlab(n, t, e = {}) {
  let half = e.half ?? BED_SLAB.half;
  let col = e.col ?? BED_SLAB.col;
  let r = -NEWTRACK.rpAboveBed + BED_SLAB.above;
  if (t.length < 2) {
    return;
  }
  let o = t.map((a, l) => {
    let c = t[Math.max(0, l - 1)];
    let h = t[Math.min(t.length - 1, l + 1)];
    let f = rail_Gn(h[0] - c[0], h[2] - c[2]);
    let u = l > 0 ? rail_Gn(t[l][0] - t[l - 1][0], t[l][2] - t[l - 1][2]) : f;
    let d = Math.max(0.6, u[0] * f[0] + u[1] * f[1]);
    return [-f[1] / d, f[0] / d];
  });
  for (let a = 0; a < t.length - 1; a++) {
    let l = t[a];
    let c = t[a + 1];
    let h = o[a];
    let f = o[a + 1];
    let u = [l[0] - h[0] * half, l[1] + r, l[2] - h[1] * half];
    let d = [l[0] + h[0] * half, l[1] + r, l[2] + h[1] * half];
    let p = [c[0] - f[0] * half, c[1] + r, c[2] - f[1] * half];
    let g = [c[0] + f[0] * half, c[1] + r, c[2] + f[1] * half];
    quad(n, [u, d, g, p], [0, 1, 0], col);
  }
}

function fillGap(n, t, e) {
  let i = -NEWTRACK.rpAboveBed + BED_SLAB.above - 0.005;
  let s = BED_SLAB.half - 0.05;
  let r = o => {
    let a = t[o];
    let l = e[o];
    let c = rail_Gn(l[0] - a[0], l[2] - a[2]);
    return [[a[0] + c[0] * s, a[1] + i, a[2] + c[1] * s], [l[0] - c[0] * s, l[1] + i, l[2] - c[1] * s]];
  };
  for (let o = 0; o < t.length - 1; o++) {
    if (!e[o] || !e[o + 1]) {
      continue;
    }
    let [a, l] = r(o);
    let [c, h] = r(o + 1);
    quad(n, [a, l, h, c], [0, 1, 0], BED_SLAB.col);
  }
}

function newTrackMesh(n, t = {}) {
  let meshDy = t.meshDy ?? NEWTRACK.meshDy;
  let i = n.map(a => [a[0], a[1] + meshDy, a[2]]);
  let s = {
    pos: [],
    col: [],
    nor: []
  };
  let r = {
    pos: [],
    col: [],
    nor: []
  };
  if (t.slab !== false) {
    bedSlab(s, n);
    if (t.fill) {
      fillGap(s, n, t.fill);
    }
  }
  railAlong(s, i, t);
  let boxes = railCollision(r, i, t.railCol !== false);
  return {
    soup: toTyped(s),
    phys: toTyped(r),
    boxes
  };
}

function buildTileRails(n, t, e = {}) {
  let i = parseTrackGraph(n);
  let s = trackChains(i).filter(u => !u.some(isNewTrack));
  let r = {
    pos: [],
    col: [],
    nor: []
  };
  let o = raiseMap(i, t, e.ramp ?? 50, 500, e.joined || null);
  let meshDy = e.meshDy || 0;
  let length = 0;
  let c = {
    pos: [],
    col: [],
    nor: []
  };
  let boxes = 0;
  for (let u of s) {
    let d = u.map(p => {
      let g = i[p].p;
      return [g[0], g[1] + o[p] + meshDy, g[2]];
    });
    if (!(d.length > 2) || !(Math.hypot(...rail_D0(d[0], d[d.length - 1])) < 0.001)) {
      d = cleanLine(d);
    }
    for (let p = 0; p < d.length - 1; p++) {
      length += Math.hypot(d[p + 1][0] - d[p][0], d[p + 1][2] - d[p][2]);
    }
    railAlong(r, d, e);
    boxes += railCollision(c, d, e.railCol !== false);
  }
  let edgeEnds = Object.keys(o).filter(u => o[u] === 0 && !isNewTrack(u)).length;
  return {
    soup: toTyped(r),
    phys: toTyped(c),
    nodes: Object.keys(i).length,
    chains: s.length,
    length,
    raiseMap: o,
    edgeEnds,
    boxes
  };
}

const XING = {
  bedGap: 1.5,
  overlap: 0.3,
  band: 0.4,
  grade: 0.08,
  rampMin: 1.5,
  rampMax: 12,
  merge: 10,
  gateOut: 0.9,
  signBack: 1.3,
  below: 0.012,
  physBelow: 0.04
};
const XING_COL = {
  ramp: [112, 112, 110],
  band: [152, 150, 143],
  mid: [128, 127, 121],
  edge: [205, 165, 45],
  skirt: [100, 100, 98],
  groove: [40, 40, 42],
  steel: [168, 170, 172],
  joint: [92, 92, 90],
  mid2: [136, 135, 129],
  stop: [236, 236, 232],
  curb: [186, 184, 178]
};
function rail_F2(n, t, e, i, s, r, o, a) {
  let l = e - n;
  let c = i - t;
  let h = o - s;
  let f = a - r;
  let u = l * f - c * h;
  if (Math.abs(u) < 1e-9) {
    return null;
  }
  let d = s - n;
  let p = r - t;
  let g = (d * f - p * h) / u;
  let m = (d * c - p * l) / u;
  if (g >= 0 && g < 1 && m >= 0 && m <= 1) {
    return {
      t: g,
      u: m
    };
  } else {
    return null;
  }
}

function countRailHits(n, t) {
  let e = 0;
  for (let i = 0; i < n.length - 1; i++) {
    for (let s of t) {
      if (rail_F2(n[i][0], n[i][1], n[i + 1][0], n[i + 1][1], s[0], s[2], s[3], s[5])) {
        e++;
      }
    }
  }
  return e;
}

function findCrossings(n, t, e, i, s) {
  let r = n.length;
  let cum = [0];
  for (let c = 0; c < r - 1; c++) {
    cum.push(cum[c] + Math.hypot(n[c + 1].x - n[c].x, n[c + 1].z - n[c].z));
  }
  let a = [];
  for (let c = 0; c < r - 1; c++) {
    if (e && (e[c] || e[c + 1])) {
      continue;
    }
    let h = n[c];
    let f = n[c + 1];
    let u = cum[c + 1] - cum[c];
    if (u < 0.000001) {
      continue;
    }
    let d = (f.x - h.x) / u;
    let p = (f.z - h.z) / u;
    for (let g of i) {
      let m = rail_F2(h.x, h.z, f.x, f.z, g.a[0], g.a[2], g.b[0], g.b[2]);
      if (!m) {
        continue;
      }
      let x = Math.hypot(g.b[0] - g.a[0], g.b[2] - g.a[2]) || 1;
      let ex = (g.b[0] - g.a[0]) / x;
      let ez = (g.b[2] - g.a[2]) / x;
      let sin = Math.max(0.17, Math.abs(d * ez - p * ex));
      let v = Math.abs(d * ex + p * ez);
      let w = cum[c] + m.t * u;
      let S = g.a[1] + m.u * (g.b[1] - g.a[1]);
      let band = Math.min(30, (SG.slHalf + XING.band) / sin + s * v / sin);
      if (!a.some(b => Math.abs(b.s - w) < 0.3)) {
        a.push({
          s: w,
          top: S + g.topOff,
          under: g.ua !== undefined ? g.ua + m.u * (g.ub - g.ua) : S + RAIL.top - 0.05,
          bed: g.ba !== undefined ? g.ba + m.u * (g.bb - g.ba) : S + RAIL.top,
          band,
          x: h.x + (f.x - h.x) * m.t,
          z: h.z + (f.z - h.z) * m.t,
          sin,
          ex,
          ez
        });
      }
    }
  }
  a.sort((c, h) => c.s - h.s);
  let l = [];
  for (let c of a) {
    let h = l[l.length - 1];
    if (h && c.s - c.band - h.sb < XING.merge) {
      h.hits.push(c);
      h.sb = Math.max(h.sb, c.s + c.band);
    } else {
      l.push({
        hits: [c],
        sa: c.s - c.band,
        sb: c.s + c.band
      });
    }
  }
  for (let c of l) {
    c.cum = cum;
  }
  return l;
}

function buildCrossing(n, t, e, halfW, s = null, r = {}) {
  let cum = n.cum;
  let a = t.length;
  let l = cum[a - 1];
  let c = ot => {
    let J = 0;
    while (J < a - 2 && cum[J + 1] < ot) {
      J++;
    }
    return [J, Math.max(0, Math.min(1, (ot - cum[J]) / Math.max(1e-9, cum[J + 1] - cum[J])))];
  };
  let h = ot => {
    ot = Math.max(0, Math.min(l, ot));
    let [J, ct] = c(ot);
    return e[J] + (e[J + 1] - e[J]) * ct;
  };
  let hits = n.hits;
  let u = (n.sa + n.sb) / 2;
  let [d, p] = c(u);
  let g = t[d];
  let m = t[d + 1];
  let center = [g.x + (m.x - g.x) * p, g.z + (m.z - g.z) * p];
  let ux = g.tx + (m.tx - g.tx) * p;
  let uz = g.tz + (m.tz - g.tz) * p;
  {
    let ot = Math.hypot(ux, uz) || 1;
    ux /= ot;
    uz /= ot;
  }
  let lx = -uz;
  let lz = ux;
  let w = 0;
  let S = 0;
  for (let ot of hits) {
    let J = ot.ex * hits[0].ex + ot.ez * hits[0].ez < 0 ? -1 : 1;
    w += ot.ex * J;
    S += ot.ez * J;
  }
  {
    let ot = Math.hypot(w, S) || 1;
    w /= ot;
    S /= ot;
  }
  let nx = -S;
  let nz = w;
  if (nx * ux + nz * uz < 0) {
    nx = -nx;
    nz = -nz;
  }
  let un = Math.max(0.17, nx * ux + nz * uz);
  let R = lx * nx + lz * nz;
  let C = (ot, J) => {
    let ct = (ot - J * R) / un;
    return {
      x: center[0] + ux * ct + lx * J,
      z: center[1] + uz * ct + lz * J,
      s: u + ct
    };
  };
  let P = SG.slHalf + XING.band;
  let I = hits.map(ot => ({
    t: (ot.x - center[0]) * nx + (ot.z - center[1]) * nz,
    top: ot.top
  })).sort((ot, J) => ot.t - J.t);
  let z = I[0].t - P;
  let L = I[I.length - 1].t + P;
  let k = ot => {
    let J = null;
    for (let ct of I) {
      if (Math.abs(ot - ct.t) <= P + 0.000001) {
        J = J === null ? ct.top : Math.max(J, ct.top);
      }
    }
    if (J !== null) {
      return J;
    }
    for (let ct = 0; ct < I.length - 1; ct++) {
      let vt = I[ct].t + P;
      let Nt = I[ct + 1].t - P;
      if (ot > vt && ot < Nt) {
        return I[ct].top + (I[ct + 1].top - I[ct].top) * (ot - vt) / (Nt - vt);
      }
    }
    if (ot < z) {
      return I[0].top;
    } else {
      return I[I.length - 1].top;
    }
  };
  let N = (ot, J) => h(C(ot, J).s);
  let Z = (ot, J) => Math.max(k(ot) - XING.below, N(ot, J) + 0.04);
  let O = Math.max(Z(z, -halfW) - N(z, -halfW), Z(z, halfW) - N(z, halfW));
  let U = Math.max(Z(L, -halfW) - N(L, -halfW), Z(L, halfW) - N(L, halfW));
  let X = Math.min(XING.rampMax, Math.max(XING.rampMin, O / XING.grade)) * un;
  let $ = Math.min(XING.rampMax, Math.max(XING.rampMin, U / XING.grade)) * un;
  let Ts = z - X;
  let Te = L + $;
  if (r.cutBed) {
    Ts = Math.min(Ts, I[0].t - RAIL.bed - XING.bedGap);
    Te = Math.max(Te, I[I.length - 1].t + RAIL.bed + XING.bedGap);
  }
  let at = z - Ts;
  let st = Te - L;
  let et = (ot, J) => {
    if (ot < z) {
      let ct = (ot - Ts) / at;
      let vt = N(ot, J);
      return Math.max(vt + 0.02, vt + 0.02 + (Z(z, J) - N(z, J) - 0.02) * ct);
    }
    if (ot > L) {
      let ct = (Te - ot) / st;
      let vt = N(ot, J);
      return Math.max(vt + 0.02, vt + 0.02 + (Z(L, J) - N(L, J) - 0.02) * ct);
    }
    return Z(ot, J);
  };
  let tt = 0.18;
  let lt = ot => ot < z || ot > L ? "ramp" : ot < z + tt || ot > L - tt ? "edge" : I.some(J => Math.abs(ot - J.t) <= P) ? "band" : "mid";
  let seen = new Set([Ts, z, z + tt, L - tt, L, Te]);
  for (let ot of I) {
    for (let J of [ot.t - P, ot.t + P]) {
      if (J > z && J < L) {
        seen.add(J);
      }
    }
  }
  for (let ot = Ts; ot < z; ot += un * 1) {
    seen.add(ot);
  }
  for (let ot = L; ot < Te; ot += un * 1) {
    seen.add(ot);
  }
  for (let ot = z; ot < L; ot += 1) {
    seen.add(ot);
  }
  let nt = [...seen].sort((ot, J) => ot - J).filter((ot, J, ct) => J === 0 || ot - ct[J - 1] > 0.0001);
  let xt = 4;
  let H = Array.from({
    length: xt + 1
  }, (ot, J) => -halfW + halfW * 2 * J / xt);
  let gt = (ot, J, ct) => {
    let vt = C(ot, J);
    return [vt.x, ct, vt.z];
  };
  let mt = {
    pos: [],
    col: [],
    nor: []
  };
  let St = {
    pos: [],
    col: [],
    nor: []
  };
  for (let ot = 0; ot < nt.length - 1; ot++) {
    let J = nt[ot];
    let ct = nt[ot + 1];
    let vt = XING_COL[lt((J + ct) / 2)];
    for (let Nt = 0; Nt < xt; Nt++) {
      let zt = H[Nt];
      let Yt = H[Nt + 1];
      quad(mt, [gt(J, zt, et(J, zt)), gt(ct, zt, et(ct, zt)), gt(ct, Yt, et(ct, Yt)), gt(J, Yt, et(J, Yt))], [0, 1, 0], vt);
    }
    for (let Nt of [-1, 1]) {
      let zt = Nt * halfW;
      quad(mt, [gt(J, zt, et(J, zt)), gt(ct, zt, et(ct, zt)), gt(ct, zt, Math.min(N(ct, zt), et(ct, zt)) - 0.15), gt(J, zt, Math.min(N(J, zt), et(J, zt)) - 0.15)], [lx * Nt, 0, lz * Nt], XING_COL.skirt);
    }
  }
  let Tt = (ot, J, ct, vt, Nt, zt = 0.004) => {
    if (J - ot < 0.0001 || vt - ct < 0.0001) {
      return;
    }
    let Yt = Math.max(1, Math.ceil((J - ot) / 1));
    for (let Jt = 0; Jt < Yt; Jt++) {
      let ae = ot + (J - ot) * Jt / Yt;
      let rt = ot + (J - ot) * (Jt + 1) / Yt;
      quad(mt, [gt(ae, ct, et(ae, ct) + zt), gt(rt, ct, et(rt, ct) + zt), gt(rt, vt, et(rt, vt) + zt), gt(ae, vt, et(ae, vt) + zt)], [0, 1, 0], Nt);
    }
  };
  for (let ot of I) {
    for (let J of [-1, 1]) {
      let ct = ot.t + J * SG.g;
      let vt = [ct - J * 0.07, ct - J * 0.15].sort((zt, Yt) => zt - Yt);
      let Nt = [ct + J * 0.07, ct + J * 0.14].sort((zt, Yt) => zt - Yt);
      Tt(vt[0], vt[1], -halfW, halfW, XING_COL.groove);
      Tt(Nt[0], Nt[1], -halfW, halfW, XING_COL.steel);
    }
  }
  for (let ot = -halfW + 1.2; ot < halfW - 0.3; ot += 1.2) {
    for (let J of I) {
      Tt(J.t - P, J.t + P, ot - 0.02, ot + 0.02, XING_COL.joint, 0.005);
    }
  }
  for (let ot = 0; ot < I.length - 1; ot++) {
    let J = I[ot].t + P;
    let ct = I[ot + 1].t - P;
    let vt = 0;
    for (let Nt = J; Nt < ct - 0.0001; Nt += 1, vt++) {
      if (vt % 2) {
        Tt(Nt, Math.min(ct, Nt + 1), -halfW, halfW, XING_COL.mid2, 0.003);
      }
    }
  }
  Tt(z - 0.25, z, -halfW, halfW, XING_COL.curb, 0.006);
  Tt(L, L + 0.25, -halfW, halfW, XING_COL.curb, 0.006);
  let Bt = Math.max(Ts + 0.3, z - 0.7 - 1.6);
  let Gt = Math.min(Te - 0.3, L + 0.7 + 1.6);
  if (Bt < z - 0.8) {
    Tt(Bt - 0.45, Bt, 0.15, halfW - 0.2, XING_COL.stop, 0.006);
  }
  if (Gt > L + 0.8) {
    Tt(Gt, Gt + 0.45, -halfW + 0.2, -0.15, XING_COL.stop, 0.006);
  }
  let K = [Ts, z, ...I.flatMap(ot => [ot.t - P, ot.t + P]).filter(ot => ot > z && ot < L), L, Te].sort((ot, J) => ot - J);
  let boxes = 0;
  let Q = [100, 100, 100];
  for (let ot = 0; ot < K.length - 1; ot++) {
    let J = K[ot];
    let ct = K[ot + 1];
    if (ct - J < 0.05) {
      continue;
    }
    let vt = Math.max(1, Math.ceil((ct - J) / un / 5));
    for (let Nt = 0; Nt < vt; Nt++) {
      let zt = J + (ct - J) * Nt / vt;
      let Yt = J + (ct - J) * (Nt + 1) / vt;
      let Jt = zt >= z - 0.000001 && Yt <= L + 0.000001;
      let ae = Jt ? XING.physBelow : 0;
      let rt = (ce, de, Sn) => {
        let W = et(ce, de) - ae;
        return gt(ce, de, Sn ? W : Math.min(N(ce, de), W) - 0.3);
      };
      let Vt = rt(zt, -halfW, 0);
      let Et = rt(zt, halfW, 0);
      let Pt = rt(zt, halfW, 1);
      let Ht = rt(zt, -halfW, 1);
      let jt = rt(Yt, -halfW, 0);
      let Ft = rt(Yt, halfW, 0);
      let he = rt(Yt, halfW, 1);
      let ke = rt(Yt, -halfW, 1);
      quad(St, [Ht, Pt, he, ke], [0, 1, 0], Q);
      quad(St, [Vt, jt, Ft, Et], [0, -1, 0], Q);
      quad(St, [Et, Ft, he, Pt], [lx, 0, lz], Q);
      quad(St, [Vt, Ht, ke, jt], [-lx, 0, -lz], Q);
      quad(St, [Vt, Et, Pt, Ht], [-nx, 0, -nz], Q);
      quad(St, [jt, ke, he, Ft], [nx, 0, nz], Q);
      boxes++;
    }
  }
  let objs = [];
  let Y = (ot, J, ct) => {
    let vt = C(ot, J);
    let Nt = s ? s(vt.x, vt.z) ?? h(vt.s) : h(vt.s);
    return [ct[0], 0, ct[1], 0, 0, 1, 0, 0, -ct[1], 0, ct[0], 0, vt.x, Nt, vt.z, 1];
  };
  let ht = halfW + XING.gateOut;
  objs.push({
    kind: "gate",
    te: Y(z - 0.7, ht, [-lx, -lz])
  });
  objs.push({
    kind: "gate",
    te: Y(L + 0.7, -ht, [lx, lz])
  });
  let At = halfW * Math.abs(R) / un;
  let sCut0 = C(Ts, 0).s + At + XING.overlap;
  let sCut1 = C(Te, 0).s - At - XING.overlap;
  return {
    soup: toTyped(mt),
    phys: toTyped(St),
    boxes,
    objs,
    center,
    tracks: hits.length,
    length: (Te - Ts) / un,
    sCut0,
    sCut1,
    area: {
      C: center,
      nx,
      nz,
      ux,
      uz,
      lx,
      lz,
      Ts,
      Te,
      halfW,
      un
    }
  };
}

function rail_fy(n, t, e, i, s, r, o) {
  let a = Math.cos(r);
  let l = Math.sin(r);
  let c = (u, d, p) => [t[0] + u * a - d * l, t[1] + u * l + d * a, t[2] + p];
  let h = [[-e, -i, -s], [e, -i, -s], [e, i, -s], [-e, i, -s], [-e, -i, s], [e, -i, s], [e, i, s], [-e, i, s]].map(u => c(...u));
  let f = (u, d, p) => [u * a - d * l, u * l + d * a, p];
  quad(n, [h[3], h[2], h[6], h[7]], f(0, 1, 0), o);
  quad(n, [h[0], h[4], h[5], h[1]], f(0, -1, 0), o);
  quad(n, [h[1], h[5], h[6], h[2]], f(1, 0, 0), o);
  quad(n, [h[0], h[3], h[7], h[4]], f(-1, 0, 0), o);
  quad(n, [h[4], h[7], h[6], h[5]], f(0, 0, 1), o);
  quad(n, [h[0], h[1], h[2], h[3]], f(0, 0, -1), o);
}

function rail_Sr(n, t, e, i, s, r, o, a = 12, l = true, c = 0, h = Math.PI * 2) {
  let f = h - c >= Math.PI * 2 - 0.000001;
  let u = (p, g) => t === "y" ? [e[0] + Math.cos(p) * i, g, e[1] + Math.sin(p) * i] : [e[0] + Math.cos(p) * i, e[1] + Math.sin(p) * i, g];
  let d = p => t === "y" ? [Math.cos(p), 0, Math.sin(p)] : [Math.cos(p), Math.sin(p), 0];
  for (let p = 0; p < a; p++) {
    let g = c + (h - c) * p / a;
    let m = c + (h - c) * (p + 1) / a;
    let x = (g + m) / 2;
    quad(n, [u(g, s), u(m, s), u(m, r), u(g, r)], d(x), o);
    if (!f) {
      quad(n, [u(g, s), u(g, r), u(m, r), u(m, s)], d(x).map(y => -y), o);
    }
    if (l && f) {
      let y = t === "y" ? [0, 1, 0] : [0, 0, 1];
      let _ = t === "y" ? [e[0], s, e[1]] : [e[0], e[1], s];
      let M = t === "y" ? [e[0], r, e[1]] : [e[0], e[1], r];
      let v = r >= s ? 1 : -1;
      quad(n, [M, M, u(m, r), u(g, r)], y.map(w => w * v), o);
      quad(n, [_, _, u(g, s), u(m, s)], y.map(w => -w * v), o);
    }
  }
}

function gateSoup(n) {
  let t = {
    pos: [],
    col: [],
    nor: []
  };
  let e = [236, 190, 24];
  let i = [24, 24, 26];
  let s = [150, 150, 146];
  let r = [235, 30, 25];
  let o = [235, 235, 235];
  let a = [52, 54, 58];
  box(t, -0.45, 1, 0, 0.15, -0.4, 0.4, s, true);
  for (let l = 0.15, c = 0; l < 1.5999990000000002; l += 0.2, c++) {
    rail_Sr(t, "y", [0, 0], 0.075, l, Math.min(1.6, l + 0.2), c % 2 ? i : e, 12, false);
  }
  rail_Sr(t, "y", [0, 0], 0.06, 1.6, 3.72, i, 10, false);
  rail_Sr(t, "y", [0, 0], 0.13, 3.72, 3.86, a, 12);
  rail_Sr(t, "y", [0, 0], 0.08, 3.86, 3.92, a, 10);
  box(t, -0.3, 0.3, 1.98, 2.26, -0.07, 0.07, i);
  for (let l of [-0.076, 0.076]) {
    for (let c of [-1, 1]) {
      rail_fy(t, [c * 0.14, 2.15, l], 0.07, 0.014, 0.004, -c * 0.6, o);
      rail_fy(t, [c * 0.14, 2.09, l], 0.07, 0.014, 0.004, c * 0.6, o);
    }
  }
  box(t, -0.58, 0.58, 2.6, 2.66, -0.035, 0.035, i);
  for (let l of [-0.42, 0.42]) {
    rail_Sr(t, "z", [l, 2.63], 0.22, -0.03, 0.03, i, 14);
    for (let c of [-1, 1]) {
      rail_Sr(t, "z", [l, 2.63], 0.13, c * 0.03, c * 0.07, r, 12);
      rail_Sr(t, "z", [l, 2.63], 0.16, c * 0.03, c * 0.26, i, 8, false, 0.15, Math.PI - 0.15);
    }
  }
  for (let l of [0.6, -0.6]) {
    for (let c = -3; c <= 3; c++) {
      rail_fy(t, [Math.cos(l) * c * 0.16, 3.32 + Math.sin(l) * c * 0.16, 0], 0.08, 0.09, 0.03, l, (c + 10) % 2 ? i : e);
    }
  }
  box(t, 0.42, 0.88, 0.15, 1.05, -0.24, 0.24, e);
  box(t, 0.41, 0.89, 0.55, 0.62, -0.25, 0.25, i);
  box(t, 0.42, 0.88, 1.05, 1.12, -0.26, 0.26, i);
  rail_Sr(t, "z", [0.65, 0.95], 0.07, 0.24, 0.4, a, 10);
  box(t, 0.88, 1.02, 0.7, 1.2, 0.26, 0.4, i);
  for (let l = 1.15, c = 0; l < 1.15 + n - 0.000001; l += 0.45, c++) {
    rail_Sr(t, "y", [0.65, 0.32], 0.045, l, Math.min(1.15 + n, l + 0.45), c % 2 ? i : e, 8, false);
  }
  box(t, 0.6, 0.7, 1.15 + n - 0.25, 1.15 + n, 0.27, 0.37, r);
  return toTyped(t);
}

function gatePhysSoup() {
  let n = {
    pos: [],
    col: [],
    nor: []
  };
  box(n, -0.45, 1, 0, 1.15, -0.4, 0.4, [100, 100, 100], true);
  box(n, -0.1, 0.1, 1.15, 3.8, -0.1, 0.1, [100, 100, 100], true);
  return toTyped(n);
}

function paintCrossingBeds(n, t, e, i = () => false) {
  let pos = n.pos;
  let col = n.col;
  let o = pos.length / 9;
  let a = 0;
  let l = (f, u) => {
    let d = f - t.C[0];
    let p = u - t.C[1];
    return Math.abs(d * t.nx + p * t.nz) < Math.max(Math.abs(t.Ts), Math.abs(t.Te)) + 25 && Math.abs(d * t.lx + p * t.lz) < t.halfW + 40;
  };
  let c = (f, u, d) => {
    let p = d.b[0] - d.a[0];
    let g = d.b[2] - d.a[2];
    let m = p * p + g * g || 1;
    let x = Math.max(0, Math.min(1, ((f - d.a[0]) * p + (u - d.a[2]) * g) / m));
    return Math.hypot(f - d.a[0] - p * x, u - d.a[2] - g * x);
  };
  let h = e.filter(f => l((f.a[0] + f.b[0]) / 2, (f.a[2] + f.b[2]) / 2) || l(f.a[0], f.a[2]) || l(f.b[0], f.b[2]));
  if (!h.length) {
    return 0;
  }
  for (let f = 0; f < o; f++) {
    let u = f * 9;
    let d = (pos[u] + pos[u + 3] + pos[u + 6]) / 3;
    let p = (pos[u + 2] + pos[u + 5] + pos[u + 8]) / 3;
    if (!l(d, p) || i(f)) {
      continue;
    }
    let g = null;
    for (let x of h) {
      let y = [0, 3, 6].map(_ => c(pos[u + _], pos[u + _ + 2], x));
      if (y.every(_ => _ <= RAIL.bed)) {
        g = y;
        break;
      }
    }
    if (!g) {
      continue;
    }
    let m = g.every(x => x >= RAIL.inner && x <= RAIL.outer) ? COL.steel : COL.ballast;
    if (col[u] !== m[0] || col[u + 1] !== m[1] || col[u + 2] !== m[2]) {
      for (let x = 0; x < 3; x++) {
        col[u + x * 3] = m[0];
        col[u + x * 3 + 1] = m[1];
        col[u + x * 3 + 2] = m[2];
      }
      a++;
    }
  }
  return a;
}

const SIGN_MESH = "meshes/arid_mainland_assets/railway_crossing.mesh";
const SIGN_PHYS = "meshes/arid_mainland_assets/railway_crossing_phys.phys";
function stripCrossing(n, t) {
  return n.replace(new RegExp(`[\\t ]*<(mesh|physics_mesh)\\s+id="swx${t}_[^"]*"[^>]*?(?:\\/>|>[\\s\\S]*?<\\/\\1>)[\\t ]*\\r?\\n?`, "g"), "");
}

function nextCrossingNo(n) {
  let t = 0;
  for (let e of n.matchAll(/id="swx(\d+)_/g)) {
    t = Math.max(t, +e[1]);
  }
  return t + 1;
}

function refineNear(n, t, e = 2, i = 8, s = null) {
  let r = Array.from(n.pos);
  let o = Array.from(n.col);
  let a = Array.from(n.nor);
  let l = (h, f, u) => `${Math.round(h * 200)},${Math.round(f * 200)},${Math.round(u * 200)}`;
  let split = 0;
  for (let h = 0; h < i; h++) {
    let f = r.length / 9;
    let u = (y, _) => {
      let M = y * 9 + _ * 3;
      let v = y * 9 + (_ + 1) % 3 * 3;
      let w = l(r[M], r[M + 1], r[M + 2]);
      let S = l(r[v], r[v + 1], r[v + 2]);
      if (w < S) {
        return w + "|" + S;
      } else {
        return S + "|" + w;
      }
    };
    let seen = new Set();
    for (let y = 0; y < f; y++) {
      for (let _ = 0; _ < 3; _++) {
        if (s && !s(o, y)) {
          continue;
        }
        let M = y * 9 + _ * 3;
        let v = y * 9 + (_ + 1) % 3 * 3;
        let w = Math.hypot(r[v] - r[M], r[v + 1] - r[M + 1], r[v + 2] - r[M + 2]);
        if (w <= e) {
          continue;
        }
        let S = Math.min(40, Math.ceil(w / 2));
        for (let A = 0; A <= S; A++) {
          let b = A / S;
          if (t(r[M] + (r[v] - r[M]) * b, r[M + 2] + (r[v + 2] - r[M + 2]) * b)) {
            seen.add(u(y, _));
            break;
          }
        }
      }
    }
    if (!seen.size) {
      break;
    }
    for (let y = true; y;) {
      y = false;
      for (let _ = 0; _ < f; _++) {
        let M = [0, 1, 2].map(w => seen.has(u(_, w)));
        if (M.filter(Boolean).length === 2) {
          for (let w = 0; w < 3; w++) {
            if (!M[w]) {
              seen.add(u(_, w));
            }
          }
          y = true;
        }
      }
    }
    let p = [];
    let g = [];
    let m = [];
    let x = (y, _) => {
      for (let M of _) {
        p.push(...M.p);
        g.push(...o.slice(y * 9, y * 9 + 3));
        m.push(...M.n);
      }
    };
    for (let y = 0; y < f; y++) {
      let _ = [0, 1, 2].map(S => ({
        p: r.slice(y * 9 + S * 3, y * 9 + S * 3 + 3),
        n: a.slice(y * 9 + S * 3, y * 9 + S * 3 + 3)
      }));
      let M = (S, A) => ({
        p: S.p.map((b, E) => (b + A.p[E]) / 2),
        n: S.n
      });
      let v = [0, 1, 2].map(S => seen.has(u(y, S)));
      let w = v.filter(Boolean).length;
      if (!w) {
        for (let S = 0; S < 3; S++) {
          p.push(..._[S].p);
          g.push(...o.slice(y * 9 + S * 3, y * 9 + S * 3 + 3));
          m.push(..._[S].n);
        }
        continue;
      }
      if (w === 3) {
        let S = M(_[0], _[1]);
        let A = M(_[1], _[2]);
        let b = M(_[2], _[0]);
        x(y, [_[0], S, b]);
        x(y, [S, _[1], A]);
        x(y, [b, A, _[2]]);
        x(y, [S, A, b]);
      } else {
        let S = v.indexOf(true);
        let A = _[S];
        let b = _[(S + 1) % 3];
        let E = _[(S + 2) % 3];
        let R = M(A, b);
        x(y, [A, R, E]);
        x(y, [R, b, E]);
      }
      split++;
    }
    r = p;
    o = g;
    a = m;
  }
  return {
    soup: {
      pos: new Float32Array(r),
      col: new Uint8Array(o),
      nor: new Float32Array(a)
    },
    split
  };
}

function paintTrackBeds(n, t, e) {
  let pos = n.pos;
  let col = n.col;
  let r = pos.length / 9;
  let o = 0;
  let a = (l, c, h) => {
    let f = h.b[0] - h.a[0];
    let u = h.b[2] - h.a[2];
    let d = f * f + u * u || 1;
    let p = Math.max(0, Math.min(1, ((l - h.a[0]) * f + (c - h.a[2]) * u) / d));
    return {
      d: Math.hypot(l - h.a[0] - f * p, c - h.a[2] - u * p),
      y: h.a[1] + (h.b[1] - h.a[1]) * p
    };
  };
  for (let l = 0; l < r; l++) {
    let c = l * 9;
    let h = (pos[c] + pos[c + 3] + pos[c + 6]) / 3;
    let f = (pos[c + 2] + pos[c + 5] + pos[c + 8]) / 3;
    let u = (pos[c + 1] + pos[c + 4] + pos[c + 7]) / 3;
    if (e(h, f) && !(Math.max(Math.hypot(pos[c] - pos[c + 3], pos[c + 2] - pos[c + 5]), Math.hypot(pos[c + 3] - pos[c + 6], pos[c + 5] - pos[c + 8]), Math.hypot(pos[c + 6] - pos[c], pos[c + 8] - pos[c + 2])) > 8)) {
      for (let d of t) {
        if (![0, 3, 6].every(g => a(pos[c + g], pos[c + g + 2], d).d <= d.half) || Math.abs(u - a(h, f, d).y) > 0.6) {
          continue;
        }
        let p = d.col;
        if (col[c] === p[0] && col[c + 1] === p[1] && col[c + 2] === p[2]) {
          break;
        }
        for (let g = 0; g < 3; g++) {
          col[c + g * 3] = p[0];
          col[c + g * 3 + 1] = p[1];
          col[c + g * 3 + 2] = p[2];
        }
        o++;
        break;
      }
    }
  }
  return o;
}

const PLAT_COL = {
  top: [176, 173, 166],
  inner: [140, 138, 132],
  edge: [235, 235, 230],
  tactile: [232, 192, 40],
  side: [128, 126, 120],
  coping: [214, 212, 205],
  recess: [74, 74, 72],
  line: [244, 206, 52]
};
function platformMesh(n, t = {}) {
  let e = (t.width || 4) / 2;
  let trackSide = t.trackSide ?? 0;
  let ground = t.ground || (() => null);
  let r = {
    pos: [],
    col: [],
    nor: []
  };
  let o = {
    pos: [],
    col: [],
    nor: []
  };
  let a = n.length;
  let l = n.map((y, _) => {
    let M = n[Math.max(0, _ - 1)];
    let v = n[Math.min(a - 1, _ + 1)];
    let w = rail_Gn(v[0] - M[0], v[2] - M[2]);
    let S = _ > 0 ? rail_Gn(y[0] - n[_ - 1][0], y[2] - n[_ - 1][2]) : w;
    let A = Math.max(0.6, S[0] * w[0] + S[1] * w[1]);
    return [-w[1] / A, w[0] / A];
  });
  let c = (y, _, M) => [n[y][0] + l[y][0] * _, M ?? n[y][1], n[y][2] + l[y][1] * _];
  let h = [];
  let f = 0.04;
  let u = y => [[y * (e + f), y * (e - 0.1), PLAT_COL.edge, 0.02], [y * (e - 0.1), y * (e - 0.35), PLAT_COL.coping, 0.01], [y * (e - 0.35), y * (e - 0.8), PLAT_COL.top, 0], [y * (e - 0.8), y * (e - 1.1), PLAT_COL.tactile, 0.008], [y * (e - 1.1), y * (e - 1.15), PLAT_COL.line, 0.012]];
  let d = trackSide ? [trackSide] : [1, -1];
  let p = [e, -e];
  for (let y of d) {
    if (e > 1.3) {
      h.push(...u(y));
    }
  }
  let g = d.includes(-1) && e > 1.3 ? -(e - 1.15) : -e;
  let m = d.includes(1) && e > 1.3 ? e - 1.15 : e;
  h.push([m, g, trackSide ? PLAT_COL.inner : PLAT_COL.top, 0]);
  let x = y => d.includes(y) && e > 1.3;
  for (let y = 0; y < a - 1; y++) {
    for (let [C, P, I, z] of h) {
      quad(r, [c(y, C, n[y][1] + z), c(y, P, n[y][1] + z), c(y + 1, P, n[y + 1][1] + z), c(y + 1, C, n[y + 1][1] + z)], [0, 1, 0], I);
    }
    let _ = rail_Gn(l[y][0] + l[y + 1][0], l[y][1] + l[y + 1][1]);
    for (let C = 0; C < h.length - 1; C++) {
      let [, P,, I] = h[C];
      let z = h[C + 1][3];
      if (Math.abs(I - z) < 0.0001 || h[C + 1][0] !== P) {
        continue;
      }
      let L = Math.sign(P) || 1;
      let k = Math.max(I, z);
      let N = Math.min(I, z);
      let Z = I > z ? -L : L;
      quad(r, [c(y, P, n[y][1] + N), c(y + 1, P, n[y + 1][1] + N), c(y + 1, P, n[y + 1][1] + k), c(y, P, n[y][1] + k)], [_[0] * Z, 0, _[1] * Z], h[C][2]);
    }
    for (let C of [1, -1]) {
      let P = c(y, C * e);
      let I = c(y + 1, C * e);
      let z = ground(P[0], P[2]);
      let L = ground(I[0], I[2]);
      let k = Math.min(P[1] - 0.3, (z ?? P[1] - 1.5) - 0.3);
      let N = Math.min(I[1] - 0.3, (L ?? I[1] - 1.5) - 0.3);
      let Z = [_[0] * C, 0, _[1] * C];
      if (x(C)) {
        let O = c(y, C * (e + f));
        let U = c(y + 1, C * (e + f));
        quad(r, [[O[0], O[1] + 0.02, O[2]], [U[0], U[1] + 0.02, U[2]], [U[0], U[1] - 0.15, U[2]], [O[0], O[1] - 0.15, O[2]]], Z, PLAT_COL.edge);
        quad(r, [[O[0], O[1] - 0.15, O[2]], [U[0], U[1] - 0.15, U[2]], [I[0], I[1] - 0.15, I[2]], [P[0], P[1] - 0.15, P[2]]], [0, -1, 0], PLAT_COL.side);
        let X = Math.max(k, P[1] - 0.45);
        let $ = Math.max(N, I[1] - 0.45);
        quad(r, [[P[0], P[1] - 0.15, P[2]], [I[0], I[1] - 0.15, I[2]], [I[0], $, I[2]], [P[0], X, P[2]]], Z, PLAT_COL.side);
        if (X > k || $ > N) {
          quad(r, [[P[0], X, P[2]], [I[0], $, I[2]], [I[0], N, I[2]], [P[0], k, P[2]]], Z, PLAT_COL.recess);
        }
      } else {
        quad(r, [P, I, [I[0], N, I[2]], [P[0], k, P[2]]], Z, PLAT_COL.side);
      }
    }
    let M = c(y, -e);
    let v = c(y, e);
    let w = c(y + 1, -e);
    let S = c(y + 1, e);
    let A = Math.min(...[M, v, w, S].map(C => ground(C[0], C[2]) ?? C[1] - 1.5)) - 0.3;
    let b = C => [C[0], Math.min(C[1] - 0.3, A), C[2]];
    let E = rail_Gn(n[y + 1][0] - n[y][0], n[y + 1][2] - n[y][2]);
    let R = [100, 100, 100];
    quad(o, [M, v, S, w], [0, 1, 0], R);
    quad(o, [b(M), b(w), b(S), b(v)], [0, -1, 0], R);
    quad(o, [v, S, b(S), b(v)], [-E[1], 0, E[0]], R);
    quad(o, [M, b(M), b(w), w], [E[1], 0, -E[0]], R);
    quad(o, [M, b(M), b(v), v], [-E[0], 0, -E[1]], R);
    quad(o, [w, S, b(S), b(w)], [E[0], 0, E[1]], R);
  }
  for (let [y, _] of [[0, -1], [a - 1, 1]]) {
    let M = c(y, -e);
    let v = c(y, e);
    let w = ground(M[0], M[2]);
    let S = ground(v[0], v[2]);
    let A = rail_Gn(n[Math.min(a - 1, y + 1)][0] - n[Math.max(0, y - 1)][0], n[Math.min(a - 1, y + 1)][2] - n[Math.max(0, y - 1)][2]);
    quad(r, [M, v, [v[0], Math.min(v[1] - 0.3, (S ?? v[1] - 1.5) - 0.3), v[2]], [M[0], Math.min(M[1] - 0.3, (w ?? M[1] - 1.5) - 0.3), M[2]]], [A[0] * _, 0, A[1] * _], PLAT_COL.side);
  }
  return {
    soup: toTyped(r),
    phys: toTyped(o),
    boxes: a - 1
  };
}

function platEdgePath(n, t, e, i) {
  let s = n.length;
  let r = n.map((u, d) => {
    let p = n[Math.max(0, d - 1)];
    let g = n[Math.min(s - 1, d + 1)];
    let m = rail_Gn(g[0] - p[0], g[2] - p[2]);
    let x = d > 0 ? rail_Gn(u[0] - n[d - 1][0], u[2] - n[d - 1][2]) : m;
    let y = Math.max(0.6, x[0] * m[0] + x[1] * m[1]);
    return [-m[1] / y, m[0] / y];
  });
  let o = n.map((u, d) => [u[0] + r[d][0] * t, u[1], u[2] + r[d][1] * t]);
  let a = [0];
  for (let u = 1; u < s; u++) {
    a.push(a[u - 1] + Math.hypot(o[u][0] - o[u - 1][0], o[u][2] - o[u - 1][2]));
  }
  let at = u => {
    u = Math.max(0, Math.min(a[s - 1], u));
    let d = 0;
    while (d < s - 2 && a[d + 1] < u) {
      d++;
    }
    let p = (u - a[d]) / Math.max(1e-9, a[d + 1] - a[d]);
    return [o[d][0] + (o[d + 1][0] - o[d][0]) * p, o[d][1] + (o[d + 1][1] - o[d][1]) * p, o[d][2] + (o[d + 1][2] - o[d][2]) * p];
  };
  let c = Math.max(0, Math.min(e, i));
  let h = Math.min(a[s - 1], Math.max(e, i));
  let pts = [];
  for (let u = c; u < h; u += 1) {
    pts.push(at(u));
  }
  pts.push(at(h));
  return {
    pts,
    total: a[s - 1],
    at
  };
}

function rail_ti(n, t, e, i, s, r, o) {
  let a = rail_Gn(e[0] - t[0], e[2] - t[2]);
  let l = -a[1] * r;
  let c = a[0] * r;
  let h = [t[0] - l, t[1] + i, t[2] - c];
  let f = [t[0] + l, t[1] + i, t[2] + c];
  let u = [t[0] + l, t[1] + s, t[2] + c];
  let d = [t[0] - l, t[1] + s, t[2] - c];
  let p = [e[0] - l, e[1] + i, e[2] - c];
  let g = [e[0] + l, e[1] + i, e[2] + c];
  let m = [e[0] + l, e[1] + s, e[2] + c];
  let x = [e[0] - l, e[1] + s, e[2] - c];
  quad(n, [d, u, m, x], [0, 1, 0], o);
  quad(n, [h, p, g, f], [0, -1, 0], o);
  quad(n, [f, g, m, u], [-a[1], 0, a[0]], o);
  quad(n, [h, d, x, p], [a[1], 0, -a[0]], o);
  quad(n, [h, f, u, d], [-a[0], 0, -a[1]], o);
  quad(n, [p, x, m, g], [a[0], 0, a[1]], o);
}

const FENCE = {
  h: 1.2,
  post: 2,
  col: [196, 200, 204],
  postCol: [120, 124, 128]
};
function fenceMesh(n, t, e, i, s) {
  let {
    pts
  } = platEdgePath(n, e * (t - 0.15), i, s);
  let o = {
    pos: [],
    col: [],
    nor: []
  };
  let a = {
    pos: [],
    col: [],
    nor: []
  };
  for (let c = 0; c < pts.length - 1; c++) {
    let h = pts[c];
    let f = pts[c + 1];
    rail_ti(o, h, f, 0.57, 0.63, 0.025, FENCE.col);
    rail_ti(o, h, f, 1.12, 1.2, 0.03, FENCE.col);
    rail_ti(a, h, f, 0, FENCE.h, 0.04, [100, 100, 100]);
  }
  let l = 0;
  for (let c = 0; c < pts.length; c++) {
    if (c) {
      l += Math.hypot(pts[c][0] - pts[c - 1][0], pts[c][2] - pts[c - 1][2]);
    }
    if (c === 0 || c === pts.length - 1 || l >= FENCE.post - 0.000001) {
      l = 0;
      let h = pts[c];
      let f = pts[Math.min(pts.length - 1, c + 1)] === h ? pts[c - 1] : pts[Math.min(pts.length - 1, c + 1)];
      let u = rail_Gn(f[0] - h[0], f[2] - h[2]);
      rail_ti(o, [h[0] - u[0] * 0.04, h[1], h[2] - u[1] * 0.04], [h[0] + u[0] * 0.04, h[1], h[2] + u[1] * 0.04], 0, FENCE.h, 0.04, FENCE.postCol);
    }
  }
  return {
    soup: toTyped(o),
    phys: toTyped(a),
    boxes: pts.length - 1
  };
}

function stationSignMesh(n, t, e, i) {
  let s = platEdgePath(n, e * (t - 0.6), 0, 1000000000);
  let r = s.at(i);
  let o = s.at(i - 1);
  let a = s.at(i + 1);
  let l = rail_Gn(a[0] - o[0], a[2] - o[2]);
  let c = {
    pos: [],
    col: [],
    nor: []
  };
  let h = {
    pos: [],
    col: [],
    nor: []
  };
  let f = [40, 46, 60];
  let u = [240, 240, 236];
  let d = [40, 140, 80];
  let p = g => [r[0] + l[0] * g, r[1], r[2] + l[1] * g];
  for (let g of [-0.85, 0.85]) {
    rail_ti(c, p(g - 0.04), p(g + 0.04), 0, 2.25, 0.04, f);
    rail_ti(h, p(g - 0.05), p(g + 0.05), 0, 2.25, 0.05, [100, 100, 100]);
  }
  rail_ti(c, p(-1), p(1), 1.55, 2.25, 0.035, f);
  rail_ti(c, p(-0.96), p(0.96), 1.75, 2.21, 0.045, u);
  rail_ti(c, p(-0.96), p(0.96), 1.59, 1.75, 0.045, d);
  rail_ti(c, p(-0.42), p(0.42), 1.93, 2.08, 0.05, f);
  rail_ti(c, p(-0.24), p(0.24), 1.82, 1.88, 0.05, [90, 96, 110]);
  for (let g of [-0.62, 0.62]) {
    rail_ti(c, p(g - 0.22), p(g + 0.22), 1.64, 1.7, 0.05, u);
  }
  rail_ti(c, p(-0.08), p(0.08), 1.62, 1.72, 0.05, u);
  rail_ti(c, p(-1.03), p(1.03), 2.25, 2.37, 0.09, [150, 152, 156]);
  rail_ti(c, p(-0.95), p(0.95), 2.24, 2.26, 0.07, [250, 250, 240]);
  return {
    soup: toTyped(c),
    phys: toTyped(h),
    boxes: 2
  };
}

let rail_js = null;
function beginLights() {
  rail_js = {
    list: [],
    sw: null
  };
}

function endLights() {
  let n = rail_js || {
    list: [],
    sw: null
  };
  rail_js = null;
  return n;
}

function rail_lo(n, kind, e, i, s, r = {}) {
  if (rail_js) {
    rail_js.list.push({
      kind,
      p: n.P(e, i, s),
      d: [n.d[0], n.d[1]],
      ...r
    });
  }
}

function rail_B2(n, t, e, i, s) {
  if (!!rail_js && !rail_js.sw) {
    rail_js.sw = {
      p: t.P(e, i, s),
      d: [t.d[0], t.d[1]],
      o: [t.o[0], t.o[1]]
    };
    rail_Dt(n, t, e - 0.1, e + 0.1, i - 0.04, i + 0.04, s - 0.15, s + 0.15, [210, 205, 190]);
    rail_Dt(n, t, e - 0.03, e + 0.03, i - 0.06, i + 0.06, s - 0.04, s + 0.06, [60, 60, 62]);
  }
}

function frameAt(n, t, e, i) {
  return rail_Ki(n, t, e, i);
}

function rail_Ki(n, t, e, i) {
  let s = platEdgePath(n, e * t, 0, 1000000000);
  let c = s.at(i);
  let o = s.at(i - 1);
  let a = s.at(i + 1);
  let d = rail_Gn(a[0] - o[0], a[2] - o[2]);
  let c2 = [-d[1] * e, d[0] * e];
  return {
    c,
    d,
    o: c2,
    P: (f, u, d2) => [c[0] + d[0] * f + c2[0] * u, c[1] + d2, c[2] + d[1] * f + c2[1] * u],
    total: s.total
  };
}

function rail_Dt(n, t, e, i, s, r, o, a, l) {
  let c = [t.P(e, s, o), t.P(i, s, o), t.P(i, s, a), t.P(e, s, a), t.P(e, r, o), t.P(i, r, o), t.P(i, r, a), t.P(e, r, a)];
  let h = [t.d[0], 0, t.d[1]];
  let f = [t.o[0], 0, t.o[1]];
  let u = d => d.map(p => -p);
  quad(n, [c[3], c[2], c[6], c[7]], [0, 1, 0], l);
  quad(n, [c[0], c[4], c[5], c[1]], [0, -1, 0], l);
  quad(n, [c[1], c[5], c[6], c[2]], h, l);
  quad(n, [c[0], c[3], c[7], c[4]], u(h), l);
  quad(n, [c[4], c[7], c[6], c[5]], f, l);
  quad(n, [c[0], c[1], c[2], c[3]], u(f), l);
}

const HOUSE_COL = {
  wall: [222, 214, 196],
  base: [120, 118, 112],
  roof: [66, 76, 90],
  door: [70, 52, 40],
  glass: [150, 190, 214],
  sign: [240, 240, 236],
  band: [40, 90, 170],
  step: [150, 148, 142],
  rail: [90, 94, 100]
};
function rail_H2(n, t, e, end, s, r) {
  let l = 0;
  let c = 0;
  for (let u = 0; u < 3; u++) {
    let d = r(...(p => [p[0], p[2]])(e.P(0, end + c * 0.3, 0)));
    l = d == null ? 0 : e.c[1] - d;
    c = Math.max(0, Math.min(40, Math.ceil(l / 0.18)));
  }
  if (c < 1) {
    return {
      n: 0,
      end
    };
  }
  let h = l / c;
  let f = -l - 0.3;
  for (let u = 0; u < c; u++) {
    let d = end + u * 0.3;
    let p = d + 0.3;
    let g = -(u + 1) * h;
    rail_Dt(n, e, -s, s, d, p, f, g, HOUSE_COL.step);
    rail_Dt(t, e, -s, s, d, p, f, g, [100, 100, 100]);
  }
  for (let u of [-s - 0.05, s + 0.05]) {
    for (let d = 0; d < c; d++) {
      let p = end + d * 0.3;
      let g = -(d + 1) * h;
      rail_Dt(n, e, u - 0.03, u + 0.03, p, p + 0.3, g + 0.85, g + 0.9, HOUSE_COL.rail);
    }
    rail_Dt(n, e, u - 0.03, u + 0.03, end, end + 0.06, 0, 0.9, HOUSE_COL.rail);
    rail_Dt(n, e, u - 0.03, u + 0.03, end + c * 0.3 - 0.06, end + c * 0.3, -l, -l + 0.9, HOUSE_COL.rail);
  }
  return {
    n: c,
    end: end + c * 0.3
  };
}

function stationHouseMesh(n, t, e, i, s = {}) {
  let len = s.len || 8;
  let dep = s.dep || 5;
  let a = 3.2;
  let l = 0.2;
  let c = 0.9;
  let h = 2.4;
  let ground = s.ground || (() => null);
  let u = rail_Ki(n, t, e, i);
  let d = {
    pos: [],
    col: [],
    nor: []
  };
  let p = {
    pos: [],
    col: [],
    nor: []
  };
  let g = [100, 100, 100];
  let m = HOUSE_COL;
  let x = [[-len / 2, 0], [len / 2, 0], [-len / 2, dep], [len / 2, dep]].map(([v, w]) => {
    let S = u.P(v, w, 0);
    return ground(S[0], S[2]) ?? u.c[1] - 1.5;
  });
  let y = Math.min(...x) - u.c[1] - 0.3;
  let _ = (v, w, S, A, b, E, R, C = true) => {
    rail_Dt(d, u, v, w, S, A, b, E, R);
    if (C) {
      rail_Dt(p, u, v, w, S, A, b, E, g);
    }
  };
  _(-len / 2, len / 2, 0, dep, y, 0, m.base);
  for (let [v, w] of [[0, l], [dep - l, dep]]) {
    _(-len / 2, -c, v, w, 0, a, m.wall);
    _(c, len / 2, v, w, 0, a, m.wall);
    _(-c, c, v, w, h, a, m.wall);
    rail_Dt(d, u, -c - 0.08, -c, v - 0.02, w + 0.02, 0, h, m.door);
    rail_Dt(d, u, c, c + 0.08, v - 0.02, w + 0.02, 0, h, m.door);
  }
  _(-len / 2, -len / 2 + l, l, dep - l, 0, a, m.wall);
  _(len / 2 - l, len / 2, l, dep - l, 0, a, m.wall);
  for (let v of [-(len / 2 + c) / 2, (len / 2 + c) / 2]) {
    if (len / 2 - c > 1.6) {
      rail_Dt(d, u, v - 0.7, v + 0.7, dep - 0.02, dep + 0.03, 1, 2.1, m.glass);
    }
  }
  _(-len / 2 - 0.5, len / 2 + 0.5, -0.6, dep + 0.6, a, a + 0.25, m.roof);
  rail_Dt(d, u, -1.8, 1.8, dep + 0.6, dep + 0.68, a - 0.55, a - 0.05, m.sign);
  rail_Dt(d, u, -1.8, 1.8, dep + 0.6, dep + 0.7, a - 0.55, a - 0.42, m.band);
  let M = rail_H2(d, p, u, dep, c + 0.1, ground);
  return {
    soup: toTyped(d),
    phys: toTyped(p),
    boxes: 12 + M.n,
    range: [i - len / 2 - 0.3, i + len / 2 + 0.3]
  };
}

function entranceMesh(n, t, e, i, s = {}) {
  let ground = s.ground || (() => null);
  let a = rail_Ki(n, t, e, i);
  let l = {
    pos: [],
    col: [],
    nor: []
  };
  let c = {
    pos: [],
    col: [],
    nor: []
  };
  let h = HOUSE_COL;
  let f = rail_H2(l, c, a, 0, 1, ground);
  rail_Dt(l, a, -1.3, 1.3, -0.6, Math.max(1.5, f.end * 0.5), 2.6, 2.75, h.roof);
  for (let u of [-1.2, 1.2]) {
    rail_Dt(l, a, u - 0.05, u + 0.05, -0.5, -0.4, 0, 2.6, h.rail);
  }
  return {
    soup: toTyped(l),
    phys: toTyped(c),
    boxes: f.n,
    range: [i - 1 - 0.4, i + 1 + 0.4]
  };
}

const STN_COL = {
  seat: [46, 98, 170],
  frame: [120, 124, 130],
  pole: [150, 152, 150],
  lamp: [246, 246, 236],
  roof: [92, 98, 104],
  under: [200, 200, 196],
  post: [110, 116, 124],
  wall: [226, 222, 212],
  glass: [150, 190, 214],
  step: [150, 148, 142],
  deck: [138, 136, 130],
  girder: [70, 80, 96]
};
const rail_Si = () => ({
  pos: [],
  col: [],
  nor: []
});
const rail_en = [100, 100, 100];
function rail_dy(n, t, e, i, s, r) {
  let o = STN_COL;
  let a = (u, d) => [s + r * u, s + r * d].sort((p, g) => p - g);
  for (let u of [-0.8, 0.8]) {
    let [d, p] = a(0.05, 0.4);
    rail_Dt(n, e, i + u - 0.03, i + u + 0.03, d, p, 0, 0.4, o.frame);
  }
  {
    let [u, d] = a(0, 0.45);
    rail_Dt(n, e, i - 0.9, i + 0.9, u, d, 0.36, 0.4, o.frame);
  }
  for (let u of [-1, 0, 1]) {
    let [d, p] = a(0.04, 0.44);
    rail_Dt(n, e, i + u * 0.6 - 0.27, i + u * 0.6 + 0.27, d, p, 0.4, 0.46, o.seat);
    let [g, m] = a(0, 0.06);
    rail_Dt(n, e, i + u * 0.6 - 0.27, i + u * 0.6 + 0.27, g, m, 0.5, 0.85, o.seat);
  }
  {
    let [u, d] = a(-0.02, 0);
    rail_Dt(n, e, i - 0.9, i + 0.9, u, d, 0.36, 0.85, o.frame);
  }
  let [l, c] = a(0, 0.45);
  rail_Dt(t, e, i - 0.9, i + 0.9, l, c, 0, 0.46, rail_en);
  let [h, f] = a(0, 0.06);
  rail_Dt(t, e, i - 0.9, i + 0.9, h, f, 0.46, 0.85, rail_en);
}

function benchMesh(n, t, e, i, s) {
  let r = rail_Ki(n, t, e, i);
  let o = rail_Si();
  let a = rail_Si();
  if (s.seam) {
    rail_dy(o, a, r, 0, -0.05, -1);
    rail_dy(o, a, r, 0, 0.05, 1);
  } else {
    rail_dy(o, a, r, 0, s.z1 - 0.1, -1);
  }
  return {
    soup: toTyped(o),
    phys: toTyped(a),
    boxes: s.seam ? 4 : 2
  };
}

function lampMesh(n, t, e, i, s) {
  let r = rail_Ki(n, t, e, i);
  let o = rail_Si();
  let a = rail_Si();
  let l = STN_COL;
  let c = 4.2;
  let h = s.seam ? 0 : s.z1 - 0.15;
  rail_Dt(o, r, -0.08, 0.08, h - 0.08, h + 0.08, 0, c, l.pole);
  rail_Dt(a, r, -0.1, 0.1, h - 0.1, h + 0.1, 0, c, rail_en);
  for (let f of s.seam ? [-1, 1] : [-1]) {
    let u = h + f * Math.min(1.6, Math.abs((f < 0 ? s.z0 : s.z1) - h) + 0.6);
    let [d, p] = [h, u].sort((g, m) => g - m);
    rail_Dt(o, r, -0.04, 0.04, d, p, c - 0.12, c - 0.04, l.pole);
    rail_Dt(o, r, -0.65, 0.65, u - 0.12, u + 0.12, c - 0.3, c - 0.1, l.frame);
    rail_Dt(o, r, -0.6, 0.6, u - 0.09, u + 0.09, c - 0.33, c - 0.3, l.lamp);
    rail_lo(r, "tube", 0, u, c - 0.36, {
      len: 1.2
    });
  }
  rail_B2(o, r, 0, h + (s.seam ? 0.1 : -0.1), 1.3);
  rail_Dt(o, r, -0.15, 0.15, h - 0.15, h + 0.15, 0, 0.3, l.frame);
  return {
    soup: toTyped(o),
    phys: toTyped(a),
    boxes: 1
  };
}

function waitingMesh(n, t, e, i, s) {
  let r = rail_Ki(n, t, e, i);
  let o = rail_Si();
  let a = rail_Si();
  let l = STN_COL;
  let c = 2.5;
  let h = 0.1;
  let f = 2;
  let u;
  let d;
  if (s.seam) {
    u = -1.2;
    d = 1.2;
  } else {
    d = s.z1;
    u = Math.max(s.z0, d - 2.4);
  }
  let p = 0.55;
  let g = (m, x, y, _, M) => {
    let v = M ? [[m, -p], [p, x]] : [[m, x]];
    for (let [w, S] of v) {
      rail_Dt(o, r, w, S, y, _, 0, 0.45, l.wall);
      rail_Dt(o, r, w, S, y + 0.02, _ - 0.02, 0.45, 2.15, l.glass);
      rail_Dt(a, r, w, S, y, _, 0, c, rail_en);
    }
    rail_Dt(o, r, m, x, y, _, 2.15, c, l.wall);
    if (M) {
      rail_Dt(a, r, -p, p, y, _, 2.15, c, rail_en);
    }
    for (let w of M ? [m, -p - 0.06, p, x - 0.06] : [m, (m + x) / 2 - 0.03, x - 0.06]) {
      rail_Dt(o, r, w, w + 0.06, y - 0.01, _ + 0.01, 0, c, l.frame);
    }
  };
  g(-f, f, u, u + h, true);
  g(-f, f, d - h, d, !!s.seam);
  g(-f, -f + h, u + h, d - h, false);
  g(f - h, f, u + h, d - h, false);
  rail_Dt(o, r, -f - 0.25, f + 0.25, u - 0.3, d + 0.3, c, c + 0.15, l.roof);
  rail_Dt(a, r, -f - 0.25, f + 0.25, u - 0.3, d + 0.3, c, c + 0.15, rail_en);
  rail_lo(r, "omni", 0, (u + d) / 2, c - 0.25, {
    radius: 4,
    color: [6, 6, 5.5]
  });
  for (let m of [-1, 1]) {
    let x = m * (f - h - 0.45);
    let y = m * (f - h);
    rail_Dt(o, r, Math.min(x, y), Math.max(x, y), u + 0.4, d - 0.4, 0, 0.45, l.seat);
  }
  return {
    soup: toTyped(o),
    phys: toTyped(a),
    boxes: 10
  };
}

const ROOF = {
  h: 4.8,
  over: 1
};
function partObstacles(n, t, e, i) {
  let s = rail_Ki(n, t, e, i.s);
  let r = [];
  let o = 0.47;
  let a = (xa, xb, ya, yb, d, p, dn, up) => r.push({
    c: s.c,
    d: s.d,
    o: s.o,
    xa,
    xb,
    ya,
    yb,
    z0: Math.min(d, p),
    z1: Math.max(d, p),
    dn,
    up
  });
  let l = (c, h, f, u, d, p) => a(c + (c < h ? -0.4 : 0.4), h, f + (u - f) * (c < h ? -0.4 : 0.4) / (h - c), u, d - o, p + o, 0.45, 2.8);
  if (i.kind === "stairs") {
    let c = rail_Cc(i.hb);
    let dir = i.dir || 1;
    l(-dir * c, 0, 0, i.hb, i.zc - 0.95, i.zc + 0.95);
  } else if (i.kind === "bridge") {
    let f = i.zc - i.span;
    l(-rail_Cc(i.hb), 0, 0, i.hb, i.zc - 0.85, i.zc + 0.85);
    l(-rail_Cc(i.drop), 0, i.hb - i.drop, i.hb, f - 0.85, f + 0.85);
    a(-0.4, 3.1999999999999997, i.hb, i.hb, f - 0.85 - 0.9, i.zc + 0.85 + 0.9, 0.75, 2.9);
    for (let [u, d] of [[i.zc + 0.85 + 0.15, 0], [f - 0.85 - 0.15, i.hb - i.drop]]) {
      a(2.25, 2.65, d, d, u - 0.2, u + 0.2, 0, i.hb - 0.75 - d);
    }
  } else if (i.kind === "concourse") {
    a(-0.8, i.len + 0.8, i.hb, i.hb, i.z0 - 0.8, i.z1 + 0.8, 1.3, 3.9);
    for (let c of i.exits || []) {
      let h = c.end === "z0" ? -1 : 1;
      let f = c.end === "z0" ? i.z0 : i.z1;
      let u = f + h * 0.3;
      let d = f + h * 2.3;
      let p = rail_Cc(c.drop);
      a(0.1, 2.7, i.hb, i.hb, Math.min(f, d) - 0.3, Math.max(f, d) + 0.3, 0.6, 2.9);
      l(2.6 + p, 2.6, i.hb - c.drop, i.hb, Math.min(u, d), Math.max(u, d));
    }
  }
  return r;
}

function rail_L2(n, t, e, i, s, r = 0) {
  for (let o of n) {
    let a = t - o.c[0];
    let l = e - o.c[2];
    let c = a * o.d[0] + l * o.d[1];
    let h = a * o.o[0] + l * o.o[1];
    if (h < o.z0 - r || h > o.z1 + r || c < Math.min(o.xa, o.xb) - r || c > Math.max(o.xa, o.xb) + r) {
      continue;
    }
    let f = o.c[1] + o.ya;
    let u = o.c[1] + o.yb;
    let d = (u - f) / (o.xb - o.xa || 1);
    let p = Math.min(o.xa, o.xb);
    let g = Math.max(o.xa, o.xb);
    let m = Math.max(p, c - r);
    let x = Math.min(g, c + r);
    let y = f + d * (m - o.xa);
    let _ = f + d * (x - o.xa);
    if (Math.max(y, _) + o.up >= i && Math.min(y, _) - o.dn <= s) {
      return true;
    }
  }
  return false;
}

function rail_yD(n, t, e, i, s, r) {
  let o = [];
  for (let a of n) {
    let l = a.c[1] + a.ya;
    let c = a.c[1] + a.yb;
    let h = 0;
    let f = 1;
    if (Math.abs(c - l) < 0.000001) {
      if (l + a.up < i || l - a.dn > s) {
        continue;
      }
    } else {
      let x = (i - a.up - l) / (c - l);
      let y = (s + a.dn - l) / (c - l);
      h = Math.max(0, Math.min(x, y));
      f = Math.min(1, Math.max(x, y));
      if (f <= h) {
        continue;
      }
    }
    let u = [a.xa + (a.xb - a.xa) * h, a.xa + (a.xb - a.xa) * f].sort((x, y) => x - y);
    let d = u[0] - r;
    let p = u[1] + r;
    let g = [[d, a.z0 - r], [p, a.z0 - r], [p, a.z1 + r], [d, a.z1 + r]].map(([x, y]) => {
      let _ = a.c[0] + a.d[0] * x + a.o[0] * y - t.c[0];
      let M = a.c[2] + a.d[1] * x + a.o[1] * y - t.c[2];
      return [_ * t.d[0] + M * t.d[1], _ * t.o[0] + M * t.o[1]];
    });
    for (let [x, y] of [[-e, 1], [e, -1]]) {
      let _ = [];
      for (let M = 0; M < g.length; M++) {
        let v = g[M];
        let w = g[(M + 1) % g.length];
        let S = (v[0] - x) * y >= 0;
        let A = (w[0] - x) * y >= 0;
        if (S) {
          _.push(v);
        }
        if (S !== A) {
          let b = (x - v[0]) / (w[0] - v[0]);
          _.push([x, v[1] + (w[1] - v[1]) * b]);
        }
      }
      g = _;
      if (!g.length) {
        break;
      }
    }
    if (g.length < 3) {
      continue;
    }
    let m = [Math.min(...g.map(x => x[0])), Math.max(...g.map(x => x[0])), Math.min(...g.map(x => x[1])), Math.max(...g.map(x => x[1]))];
    if (m[1] - m[0] > 0.02 && m[3] - m[2] > 0.02) {
      o.push(m);
    }
  }
  return o;
}

function roofMesh(n, t, e, i, s, r, o = {}) {
  let over = o.over ?? ROOF.over;
  let l = {
    ...r,
    r0: r.r0 - 0.15 - over,
    r1: r.seam ? r.r1 + 0.15 + over : r.r1
  };
  let c = rail_Si();
  let h = rail_Si();
  let f = STN_COL;
  let u = (o.h ?? ROOF.h) + 0.35;
  let total = platEdgePath(n, e * t, 0, 1000000000).total;
  let p = Math.max(0.5, Math.min(i, s));
  let g = Math.min(total - 0.5, Math.max(i, s));
  let m = l.seam ? 0 : l.z1 - 0.3;
  let x = l.seam ? [l.r0 / 2, l.r1 / 2] : [(l.r0 + m) / 2];
  let y = 0.3;
  let _ = O => l.seam ? u + 0.14 + y * (1 - Math.abs(O) / Math.max(0.000001, O < 0 ? -l.r0 : l.r1)) : u + 0.14 + y * (l.r1 - O) / (l.r1 - l.r0);
  let M = l.seam ? [l.r0, 0, l.r1] : [l.r0, l.r1];
  let cuts = o.cuts || [];
  let w = 0.12;
  let S = u - 0.5;
  let A = u + 0.14 + y + 0.1;
  let b = (O, U, X) => [O.c[0] + O.d[0] * U + O.o[0] * X, O.c[2] + O.d[1] * U + O.o[1] * X];
  let E = (O, U, X) => cuts.length > 0 && rail_L2(cuts, ...b(O, U, X), O.c[1] + S, O.c[1] + A, w);
  let R = (O, U, X, $ = 0.25) => cuts.length > 0 && rail_L2(cuts, ...b(O, U, X), O.c[1] + 0.3, O.c[1] + u, $);
  let boxes = 0;
  let cutPanels = 0;
  let I = (O, U) => {
    rail_Dt(c, O, U - 0.1, U + 0.1, m - 0.1, m + 0.1, 0.02, u - 0.35, f.post);
    rail_Dt(c, O, U - 0.2, U + 0.2, m - 0.2, m + 0.2, 0, 0.05, f.frame);
    for (let X of l.seam ? [-1, 1] : [-1]) {
      let $ = m + X * 1.3;
      if (!R(O, U, $, 0.05) && !R(O, U, m + X * 0.7, 0.05)) {
        rail__D(c, O, [U, m + X * 0.1, u - 1.25], [U, $, u - 0.38], 0.05, f.post);
      }
    }
    rail_Dt(h, O, U - 0.15, U + 0.15, m - 0.15, m + 0.15, 0, u, rail_en);
    boxes++;
    rail_B2(c, O, U, m - 0.12, 1.3);
  };
  let z = [];
  let L = O => {
    let U = rail_Ki(n, t, e, O);
    return !R(U, 0, m);
  };
  let k = O => {
    if (O >= p - 0.000001 && O <= g + 0.000001 && !z.some(U => Math.abs(U - O) < 1.2)) {
      z.push(O);
    }
  };
  let N = [];
  for (let O = p; O < g - 0.000001; O += 6) {
    N.push(O);
  }
  if (g - N[N.length - 1] > 2.5) {
    N.push(g - 0.3);
  }
  for (let O of N) {
    if (!cuts.length || L(O)) {
      k(O);
      continue;
    }
    for (let U of [-1, 1]) {
      for (let X = 1; X <= 40; X++) {
        let $ = O + U * X * 0.5;
        if ($ < p || $ > g) {
          break;
        }
        if (L($)) {
          k($);
          break;
        }
      }
    }
  }
  for (let O of z) {
    I(rail_Ki(n, t, e, O), 0);
  }
  let Z = -1000000000;
  for (let O = p; O < g - 0.000001; O += 2) {
    let U = Math.min(2, g - O);
    let X = rail_Ki(n, t, e, O + U / 2);
    let $ = U / 2 + 0.06;
    let V = cuts.length ? rail_yD(cuts, X, $, X.c[1] + S, X.c[1] + A, w).filter(tt => tt[3] > l.r0 && tt[2] < l.r1) : [];
    for (let tt of V) {
      if (tt[2] - l.r0 < 0.4) {
        tt[2] = l.r0 - 1;
      }
      if (l.r1 - tt[3] < 0.4) {
        tt[3] = l.r1 + 1;
      }
    }
    let j = (tt, lt) => V.some(ft => tt > ft[0] && tt < ft[1] && lt > ft[2] && lt < ft[3]);
    let at = tt => tt.sort((lt, ft) => lt - ft).filter((lt, ft, nt) => ft === 0 || lt - nt[ft - 1] > 0.02);
    let st = at([-$, $, ...V.flatMap(tt => [tt[0], tt[1]]).filter(tt => tt > -$ + 0.02 && tt < $ - 0.02)]);
    let et = at([...M, ...V.flatMap(tt => [tt[2], tt[3]]).filter(tt => tt > l.r0 + 0.02 && tt < l.r1 - 0.02)]);
    if (V.length) {
      cutPanels++;
    }
    for (let tt = 0; tt < st.length - 1; tt++) {
      let lt = st[tt];
      let ft = st[tt + 1];
      let nt = (lt + ft) / 2;
      for (let xt = 0; xt < et.length - 1; xt++) {
        let H = et[xt];
        let gt = et[xt + 1];
        let mt = (H + gt) / 2;
        if (!j(nt, mt) && (rail_ci(c, X, [[lt, H, _(H)], [ft, H, _(H)], [ft, gt, _(gt)], [lt, gt, _(gt)]], f.roof, true), rail_ci(c, X, [[lt, H, _(H) - 0.16], [ft, H, _(H) - 0.16], [ft, gt, _(gt) - 0.16], [lt, gt, _(gt) - 0.16]], f.under, true), V.length)) {
          let St = Bt => rail_ci(c, X, [[lt, Bt, _(Bt) + 0.03], [ft, Bt, _(Bt) + 0.03], [ft, Bt, _(Bt) - 0.3], [lt, Bt, _(Bt) - 0.3]], f.under, true);
          let Tt = Bt => rail_ci(c, X, [[Bt, H, _(H) + 0.03], [Bt, gt, _(gt) + 0.03], [Bt, gt, _(gt) - 0.3], [Bt, H, _(H) - 0.3]], f.under, true);
          if (j(nt, H - 0.03)) {
            St(H);
          }
          if (j(nt, gt + 0.03)) {
            St(gt);
          }
          if (j(lt - 0.03, mt)) {
            Tt(lt);
          }
          if (j(ft + 0.03, mt)) {
            Tt(ft);
          }
          rail_Dt(h, X, lt, ft, H, gt, u - 0.02, u + 0.14 + y, rail_en);
          boxes++;
        }
      }
      for (let xt of l.seam ? [l.r0, l.r1] : [l.r0]) {
        let H = xt < 0 ? -1 : 1;
        if (!j(nt, xt - H * 0.05)) {
          rail_Dt(c, X, lt, ft, xt - (H < 0 ? 0 : 0.05), xt + (H < 0 ? 0.05 : 0), _(xt) - 0.3, _(xt) + 0.03, f.under);
        }
      }
      if (!l.seam && !j(nt, l.r1 - 0.05)) {
        rail_Dt(c, X, lt, ft, l.r1, l.r1 + 0.14, _(l.r1) - 0.16, _(l.r1) - 0.04, f.post);
      }
      if (!j(nt, m)) {
        rail_Dt(c, X, lt, ft, m - 0.12, m + 0.12, u - 0.38, u - 0.02, f.post);
      }
    }
    if (!V.length) {
      rail_Dt(h, X, -$, $, l.r0, l.r1, u - 0.02, u + 0.14 + y, rail_en);
      boxes++;
    }
    for (let tt = O; tt < O + U + 0.000001; tt += 0.5) {
      let lt = tt - (O + U / 2);
      if (tt - Z >= 3.999999) {
        let ft = false;
        for (let nt of x) {
          if (![-0.62, 0, 0.62].some(xt => E(X, lt + xt, nt))) {
            ft = true;
            rail_Dt(c, X, lt - 0.62, lt + 0.62, nt - 0.09, nt + 0.09, _(nt) - 0.24, _(nt) - 0.16, f.frame);
            rail_Dt(c, X, lt - 0.6, lt + 0.6, nt - 0.07, nt + 0.07, _(nt) - 0.26, _(nt) - 0.24, f.lamp);
            rail_lo(X, "tube", lt, nt, _(nt) - 0.29, {
              len: 1.2
            });
          }
        }
        if (ft) {
          Z = tt;
        }
      }
    }
  }
  return {
    soup: toTyped(c),
    phys: toTyped(h),
    boxes,
    cutPanels
  };
}

function rail__D(n, t, e, i, s, r) {
  let o = t.P(e[0], e[1], e[2]);
  let a = t.P(i[0], i[1], i[2]);
  let l = [a[0] - o[0], a[1] - o[1], a[2] - o[2]];
  let c = Math.hypot(...l) || 1;
  let h = l.map(x => x / c);
  let f = Math.abs(h[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0];
  let u = [h[1] * f[2] - h[2] * f[1], h[2] * f[0] - h[0] * f[2], h[0] * f[1] - h[1] * f[0]];
  let d = Math.hypot(...u);
  u = u.map(x => x / d);
  let p = [h[1] * u[2] - h[2] * u[1], h[2] * u[0] - h[0] * u[2], h[0] * u[1] - h[1] * u[0]];
  let g = (x, y, _) => [x[0] + (u[0] * y + p[0] * _) * s, x[1] + (u[1] * y + p[1] * _) * s, x[2] + (u[2] * y + p[2] * _) * s];
  let m = [[1, 1], [-1, 1], [-1, -1], [1, -1]];
  for (let x = 0; x < 4; x++) {
    let [y, _] = m[x];
    let [M, v] = m[(x + 1) % 4];
    let w = [u[0] * (y + M) + p[0] * (_ + v), u[1] * (y + M) + p[1] * (_ + v), u[2] * (y + M) + p[2] * (_ + v)];
    let S = Math.hypot(...w);
    quad(n, [g(o, y, _), g(a, y, _), g(a, M, v), g(o, M, v)], w.map(A => A / S), r);
  }
}

const BRIDGE_COL = {
  wall: [228, 226, 216],
  roof: [152, 147, 132],
  rib: [112, 109, 100],
  fascia: [92, 90, 86],
  steel: [58, 60, 64],
  glass: [72, 80, 90],
  frame: [205, 205, 200],
  step: [150, 148, 142],
  soffit: [176, 174, 166],
  floor: [128, 126, 120]
};
function rail_ci(n, t, e, i, s = true) {
  let r = e.map(([h, f, u]) => t.P(h, f, u));
  let o = [0, 1, 2].map(h => r[1][h] - r[0][h]);
  let a = [0, 1, 2].map(h => r[2][h] - r[0][h]);
  let l = [o[1] * a[2] - o[2] * a[1], o[2] * a[0] - o[0] * a[2], o[0] * a[1] - o[1] * a[0]];
  let c = Math.hypot(...l);
  if (!(c < 1e-9)) {
    l = l.map(h => -h / c);
    quad(n, r, l, i);
    if (s) {
      quad(n, [r[0], r[3], r[2], r[1]], l.map(h => -h), i);
    }
  }
}

function rail_MD(n, t, e, i, s, r, o) {
  rail_Dt(n, t, e - 0.02, e + 0.02, i - o / 2 - 0.06, i + o / 2 + 0.06, s - 0.06, r + 0.06, BRIDGE_COL.frame);
  rail_Dt(n, t, e - 0.03, e + 0.03, i - o / 2, i + o / 2, s, r, BRIDGE_COL.glass);
}

function rail_V2(n, t, e, i, s, r, o) {
  rail_Dt(n, t, i - o / 2 - 0.06, i + o / 2 + 0.06, e - 0.02, e + 0.02, s - 0.06, r + 0.06, BRIDGE_COL.frame);
  rail_Dt(n, t, i - o / 2, i + o / 2, e - 0.03, e + 0.03, s, r, BRIDGE_COL.glass);
}

function rail_N0(n, t, e, i, s, r, o, a, l) {
  let c = BRIDGE_COL;
  let h = Math.abs(o - r);
  let f = Math.max(1, Math.ceil(h / 0.18));
  let u = (s - i) / f;
  let d = (o - r) / f;
  let p = P => r + (o - r) * (P - i) / (s - i);
  let g = 2.4;
  let m = 0.12;
  let x = (a + l) / 2;
  for (let P = 0; P < f; P++) {
    let I = Math.min(i + P * u, i + (P + 1) * u);
    let z = Math.max(i + P * u, i + (P + 1) * u);
    let L = r + (P + 1) * d;
    rail_Dt(n, e, I, z, a, l, L - 0.18, L, c.step);
    rail_Dt(t, e, I, z, a, l, L - 0.45, L, rail_en);
  }
  let y = 0.45;
  rail_ci(n, e, [[i, a, r - y], [s, a, o - y], [s, l, o - y], [i, l, r - y]], c.soffit);
  let _ = Math.min(i, s);
  let M = Math.max(i, s);
  for (let [P, I] of [[a - m, a], [l, l + m]]) {
    for (let L of [P, I]) {
      rail_ci(n, e, [[i, L, r - y], [s, L, o - y], [s, L, o + g], [i, L, r + g]], c.wall);
    }
    rail_ci(n, e, [[i, P, r + g], [s, P, o + g], [s, I, o + g], [i, I, r + g]], c.wall);
    rail_ci(n, e, [[i, P, r - y], [s, P, o - y], [s, I, o - y], [i, I, r - y]], c.wall);
    rail_ci(n, e, [[i, P, r - y], [i, I, r - y], [i, I, r + g], [i, P, r + g]], c.wall);
    let z = P < a ? P : I;
    for (let L = _ + 1.2; L < M - 0.8; L += 1.8) {
      let k = p(L) + 1;
      rail_V2(n, e, z, L, k, k + 0.8, 0.8);
    }
    for (let L = 0; L < f; L++) {
      let k = Math.min(i + L * u, i + (L + 1) * u);
      let N = Math.max(i + L * u, i + (L + 1) * u);
      let Z = r + (L + 1) * d;
      rail_Dt(t, e, k, N, P, I, Z - 0.45, Z + g, rail_en);
    }
  }
  let v = 0.35;
  let w = i + (i < s ? -0.4 : 0.4);
  let S = P => p(P) + g;
  let A = 0.35;
  let b = [a - m - v, l + m + v];
  for (let P of b) {
    rail_ci(n, e, [[w, P, S(w) - 0.05], [s, P, S(s) - 0.05], [s, x, S(s) + A], [w, x, S(w) + A]], c.roof);
    for (let I = Math.min(w, s) + 0.3; I < Math.max(w, s) - 0.2; I += 0.9) {
      rail_ci(n, e, [[I, P, S(I) - 0.01], [I + 0.08, P, S(I + 0.08) - 0.01], [I + 0.08, x, S(I + 0.08) + A + 0.04], [I, x, S(I) + A + 0.04]], c.rib);
    }
    rail_ci(n, e, [[w, P, S(w) - 0.05], [s, P, S(s) - 0.05], [s, P, S(s) - 0.2], [w, P, S(w) - 0.2]], c.fascia);
  }
  rail_ci(n, e, [[w, b[0], S(w) - 0.05], [w, x, S(w) + A], [w, x, S(w) + A], [w, b[1], S(w) - 0.05]], c.fascia);
  rail_Dt(t, e, Math.min(w, s), Math.max(w, s), b[0], b[1], Math.min(S(w), S(s)), Math.max(S(w), S(s)) + A, rail_en);
  let E = (i + s) / 2;
  let R = p(E) - y;
  let C = Math.min(r, o);
  if (R - C > 1.2) {
    for (let P of [a + 0.1, l - 0.1]) {
      rail_Dt(n, e, E - 0.1, E + 0.1, P - 0.1, P + 0.1, C, R, c.steel);
      rail_Dt(t, e, E - 0.12, E + 0.12, P - 0.12, P + 0.12, C, R, rail_en);
    }
  }
  return f;
}

function bridgeMesh(n, t, e, i, s) {
  let r = rail_Ki(n, t, e, i);
  let o = rail_Si();
  let a = rail_Si();
  let l = BRIDGE_COL;
  let hb = s.hb;
  let zc = s.zc;
  let f = zc - s.span;
  let u = 2.8;
  let d = 0.85;
  let p = 2.4;
  let g = P => Math.max(1, Math.ceil(P / 0.18)) * 0.3;
  let m = rail_N0(o, a, r, -g(hb), 0, 0, hb, zc - d, zc + d);
  m += rail_N0(o, a, r, -g(s.drop), 0, hb - s.drop, hb, f - d, f + d);
  let x = f - d - 0.5;
  let y = zc + d + 0.5;
  let _ = 0.15;
  rail_Dt(o, r, 0, u, x, y, hb - 0.2, hb, l.floor);
  rail_Dt(a, r, 0, u, x, y, hb - 0.55, hb, rail_en);
  for (let P of [0, u - 0.3]) {
    rail_Dt(o, r, P, P + 0.3, x, y, hb - 0.75, hb - 0.2, l.steel);
  }
  let M = [[zc - d - 0.12, zc + d + 0.12], [f - d - 0.12, f + d + 0.12]];
  let v = (P, I, z) => {
    let L = [[x, y]];
    for (let [k, N] of z) {
      L = L.flatMap(([Z, O]) => N <= Z || k >= O ? [[Z, O]] : [[Z, k], [N, O]].filter(([U, X]) => X - U > 0.05));
    }
    for (let [k, N] of L) {
      rail_Dt(o, r, P, I, k, N, hb, hb + p, l.wall);
      rail_Dt(a, r, P, I, k, N, hb, hb + p, rail_en);
      let Z = P === 0 ? P : I;
      for (let O = k + 0.9; O < N - 0.6; O += 1.6) {
        rail_MD(o, r, Z, O, hb + 1, hb + 1.9, 0.9);
      }
    }
    rail_Dt(o, r, P, I, x, y, hb + p - 0.3, hb + p, l.wall);
  };
  v(0, _, M);
  v(u - _, u, []);
  for (let [P, I] of [[x, x + _], [y - _, y]]) {
    rail_Dt(o, r, 0, u, P, I, hb, hb + p, l.wall);
    rail_Dt(a, r, 0, u, P, I, hb, hb + p, rail_en);
    rail_V2(o, r, P === x ? P : I, u / 2, hb + 1, hb + 1.9, 0.9);
  }
  rail_Dt(o, r, _, u - _, x + _, y - _, hb + p - 0.05, hb + p, l.soffit);
  for (let P = x + 1.5; P < y - 1; P += 4) {
    rail_lo(r, "omni", u / 2, P, hb + p - 0.2, {
      radius: 4,
      color: [5, 5, 4.6]
    });
  }
  let w = 0.4;
  let S = 0.45;
  let A = hb + p - 0.05;
  let b = hb + p + S;
  let E = u / 2;
  let R = x - w;
  let C = y + w;
  for (let P of [-w, u + w]) {
    rail_ci(o, r, [[P, R, A], [P, C, A], [E, C, b], [E, R, b]], l.roof);
    for (let I = R + 0.3; I < C - 0.2; I += 0.9) {
      rail_ci(o, r, [[P, I, A + 0.01], [P, I + 0.08, A + 0.01], [E, I + 0.08, b + 0.04], [E, I, b + 0.04]], l.rib);
    }
    rail_ci(o, r, [[P, R, A], [P, C, A], [P, C, A - 0.18], [P, R, A - 0.18]], l.fascia);
  }
  for (let P of [x, y]) {
    rail_ci(o, r, [[0, P, hb + p], [u, P, hb + p], [E, P, b - 0.02], [E, P, b - 0.02]], l.wall);
  }
  rail_Dt(a, r, -w, u + w, R, C, A, b, rail_en);
  for (let [P, I] of [[y - 0.35, 0], [x + 0.35, hb - s.drop]]) {
    for (let z of [u - 0.35]) {
      rail_Dt(o, r, z - 0.15, z + 0.15, P - 0.15, P + 0.15, I, hb - 0.75, l.steel);
      rail_Dt(a, r, z - 0.17, z + 0.17, P - 0.17, P + 0.17, I, hb - 0.75, rail_en);
    }
  }
  return {
    soup: toTyped(o),
    phys: toTyped(a),
    boxes: m * 3 + 20
  };
}

function endFenceMesh(n, t) {
  let e = {
    pos: [],
    col: [],
    nor: []
  };
  let i = {
    pos: [],
    col: [],
    nor: []
  };
  let s = Math.hypot(t[0] - n[0], t[2] - n[2]);
  let r = Math.max(1, Math.round(s / 1.2));
  rail_ti(e, n, t, 0.57, 0.63, 0.025, FENCE.col);
  rail_ti(e, n, t, 1.12, 1.2, 0.03, FENCE.col);
  rail_ti(i, n, t, 0, FENCE.h, 0.04, [100, 100, 100]);
  let o = rail_Gn(t[0] - n[0], t[2] - n[2]);
  for (let a = 0; a <= r; a++) {
    let l = a / r;
    let c = [n[0] + (t[0] - n[0]) * l, n[1] + (t[1] - n[1]) * l, n[2] + (t[2] - n[2]) * l];
    rail_ti(e, [c[0] - o[0] * 0.04, c[1], c[2] - o[1] * 0.04], [c[0] + o[0] * 0.04, c[1], c[2] + o[1] * 0.04], 0, FENCE.h, 0.04, FENCE.postCol);
  }
  return {
    soup: toTyped(e),
    phys: toTyped(i),
    boxes: 1
  };
}

function taperMesh(n, t, e = {}) {
  let i = {
    pos: [],
    col: [],
    nor: []
  };
  let s = {
    pos: [],
    col: [],
    nor: []
  };
  let ground = e.ground || (() => null);
  let boxes = Math.min(n.length, t.length);
  let a = (d, p, g) => [d[0] + (p[0] - d[0]) * g, d[1] + (p[1] - d[1]) * g, d[2] + (p[2] - d[2]) * g];
  let l = (d, p) => {
    let g = Math.hypot(t[d][0] - n[d][0], t[d][2] - n[d][2]) || 0.000001;
    return a(n[d], t[d], Math.min(1, p / g));
  };
  for (let d = 0; d < boxes - 1; d++) {
    let p = [0, 0.1, 0.8, 1.1, 1000000000];
    let g = [PLAT_COL.edge, PLAT_COL.top, PLAT_COL.tactile, PLAT_COL.inner];
    for (let m = 0; m < 4; m++) {
      let x = l(d, p[m]);
      let y = l(d, p[m + 1]);
      let _ = l(d + 1, p[m]);
      let M = l(d + 1, p[m + 1]);
      if (!(Math.hypot(y[0] - x[0], y[2] - x[2]) < 0.01) || !(Math.hypot(M[0] - _[0], M[2] - _[2]) < 0.01)) {
        quad(i, [x, _, M, y], [0, 1, 0], g[m]);
        quad(s, [x, _, M, y], [0, 1, 0], [100, 100, 100]);
      }
    }
    for (let [m, x] of [[n, true], [t, false]]) {
      let y = m[d];
      let _ = m[d + 1];
      let M = ground(y[0], y[2]);
      let v = ground(_[0], _[2]);
      let w = Math.min(y[1] - 0.3, (M ?? y[1] - 1.5) - 0.3);
      let S = Math.min(_[1] - 0.3, (v ?? _[1] - 1.5) - 0.3);
      let A = rail_Gn(_[0] - y[0], _[2] - y[2]);
      let b = m === n ? t : n;
      let E = [(b[d][0] + b[d + 1][0]) / 2 - (y[0] + _[0]) / 2, (b[d][2] + b[d + 1][2]) / 2 - (y[2] + _[2]) / 2];
      let R = [-A[1], 0, A[0]];
      if (R[0] * E[0] + R[2] * E[1] > 0) {
        R = R.map(C => -C);
      }
      if (x) {
        let C = Math.max(w, y[1] - 0.45);
        let P = Math.max(S, _[1] - 0.45);
        quad(i, [y, _, [_[0], P, _[2]], [y[0], C, y[2]]], R, PLAT_COL.side);
        quad(i, [[y[0], C, y[2]], [_[0], P, _[2]], [_[0], S, _[2]], [y[0], w, y[2]]], R, PLAT_COL.recess);
      } else {
        quad(i, [y, _, [_[0], S, _[2]], [y[0], w, y[2]]], R, PLAT_COL.side);
      }
      quad(s, [y, _, [_[0], S, _[2]], [y[0], w, y[2]]], R, [100, 100, 100]);
    }
  }
  let c = n[boxes - 1];
  let h = t[boxes - 1];
  let f = ground(c[0], c[2]);
  let u = Math.min(c[1] - 0.3, (f ?? c[1] - 1.5) - 0.3);
  if (Math.hypot(h[0] - c[0], h[2] - c[2]) > 0.02) {
    let d = n[boxes - 2];
    let p = rail_Gn(c[0] - d[0], c[2] - d[2]);
    quad(i, [c, h, [h[0], u, h[2]], [c[0], u, c[2]]], [p[0], 0, p[1]], PLAT_COL.side);
  }
  return {
    soup: toTyped(i),
    phys: toTyped(s),
    boxes
  };
}

const CONC_COL = {
  soffit: [200, 202, 202],
  floor: [150, 148, 142],
  steel: [70, 76, 86],
  wall: [226, 224, 216],
  spandrel: [190, 192, 194],
  glass: [96, 128, 150],
  mull: [150, 154, 160],
  roof: [120, 124, 128],
  fascia: [235, 235, 232],
  band: [34, 70, 140],
  gate: [205, 205, 200],
  gateTop: [60, 62, 66],
  machine: [70, 120, 170],
  ceiling: [215, 214, 208],
  landing: [140, 138, 132]
};
const rail_Cc = n => Math.max(1, Math.ceil(n / 0.18)) * 0.3;
function stairsMesh(n, t, e, i, s) {
  let r = rail_Ki(n, t, e, i);
  let o = rail_Si();
  let a = rail_Si();
  let l = rail_Cc(s.hb);
  let dir = s.dir || 1;
  let h = rail_N0(o, a, r, -dir * l, 0, 0, s.hb, s.zc - 0.95, s.zc + 0.95);
  rail_lo(r, "omni", -dir * l * 0.5, s.zc, s.hb * 0.5 + 2.2, {
    radius: 4,
    color: [4, 4, 3.6]
  });
  return {
    soup: toTyped(o),
    phys: toTyped(a),
    boxes: h * 3
  };
}

function rail_Rc(n, t, e, i, s, r, o, a, l, c, h, f) {
  let u = [[r, o]];
  for (let [g, m] of h) {
    u = u.flatMap(([x, y]) => m <= x || g >= y ? [[x, y]] : [[x, g], [m, y]].filter(([_, M]) => M - _ > 0.05));
  }
  let d = (g, m, x, y, _, M = c) => {
    if (!(m - g < 0.001)) {
      if (i === "x") {
        rail_Dt(n, e, s - M / 2, s + M / 2, g, m, x, y, _);
      } else {
        rail_Dt(n, e, g, m, s - M / 2, s + M / 2, x, y, _);
      }
    }
  };
  let p = (g, m, x, y) => {
    if (i === "x") {
      rail_Dt(t, e, s - c / 2, s + c / 2, g, m, x, y, rail_en);
    } else {
      rail_Dt(t, e, g, m, s - c / 2, s + c / 2, x, y, rail_en);
    }
  };
  for (let [g, m] of u) {
    d(g, m, a, a + 0.9, f.spandrel);
    d(g, m, a + 0.9, a + l - 0.5, f.glass, c * 0.5);
    p(g, m, a, a + l - 0.5);
    d(g, m, a + 0.88, a + 0.94, f.mull, c + 0.05);
    d(g, m, a + 2.2, a + 2.25, f.mull, c + 0.05);
    let x = Math.max(1, Math.round((m - g) / 1.5));
    let y = (m - g) / x;
    for (let _ = 0; _ <= x; _++) {
      let M = g + _ * y;
      d(Math.max(g, M - 0.05), Math.min(m, M + 0.05), a + 0.9, a + l - 0.5, f.mull, c + 0.04);
    }
  }
  d(r, o, a + l - 0.5, a + l, f.wall, c + 0.02);
  p(r, o, a + l - 0.5, a + l);
  for (let [g, m] of h) {
    if (g > r && g < o) {
      d(g - 0.1, g, a, a + l - 0.5, f.mull, c + 0.06);
    }
    if (m > r && m < o) {
      d(m, m + 0.1, a, a + l - 0.5, f.mull, c + 0.06);
    }
  }
}

function concourseMesh(n, t, e, i, s, r = {}) {
  let o = rail_Ki(n, t, e, i);
  let a = rail_Si();
  let l = rail_Si();
  let c = CONC_COL;
  let hb = s.hb;
  let len = s.len;
  let z0 = s.z0;
  let z1 = s.z1;
  let p = 3.4;
  let ground = r.ground || (() => null);
  let m = (C, P, I) => {
    let z = o.P(C, P, 0);
    let L = ground(z[0], z[2]);
    if (L == null) {
      return I;
    } else {
      return L - o.c[1];
    }
  };
  let boxes = 0;
  rail_Dt(a, o, 0, len, z0, z1, hb - 0.3, hb, c.floor);
  rail_Dt(l, o, 0, len, z0, z1, hb - 0.6, hb, rail_en);
  boxes++;
  let y = [];
  for (let C = 0.3; C < len; C += Math.max(4, len / Math.max(1, Math.round(len / 6)))) {
    y.push(C);
  }
  y.push(len - 0.3);
  for (let C of y) {
    rail_Dt(a, o, C - 0.25, C + 0.25, z0, z1, hb - 1.3, hb - 0.3, c.steel);
  }
  for (let C of [z0 + 0.3, z1 - 0.3]) {
    rail_Dt(a, o, 0, len, C - 0.25, C + 0.25, hb - 1.3, hb - 0.3, c.steel);
  }
  rail_Dt(a, o, 0.05, len - 0.05, z0 + 0.05, z1 - 0.05, hb - 1.38, hb - 1.3, c.soffit || [196, 198, 198]);
  for (let C = 2; C < len - 1; C += 2) {
    rail_Dt(a, o, C - 0.02, C + 0.02, z0 + 0.1, z1 - 0.1, hb - 1.4, hb - 1.38, [170, 172, 174]);
  }
  rail_Dt(a, o, -0.05, len + 0.05, z0 - 0.08, z0 + 0.05, hb - 1.4, hb + 0.02, c.spandrel);
  rail_Dt(a, o, -0.05, len + 0.05, z1 - 0.05, z1 + 0.08, hb - 1.4, hb + 0.02, c.spandrel);
  rail_Dt(a, o, len - 0.05, len + 0.08, z0 - 0.08, z1 + 0.08, hb - 1.4, hb + 0.02, c.spandrel);
  let _ = (r.openings || []).map(z => typeof z == "number" ? {
    z,
    back: 1,
    base: 0,
    room: 1.65
  } : z).filter(C => C.z > z0 + 1 && C.z < z1 - 1);
  let M = _.map(C => C.z);
  let v = [[z0 + 0.5, null, 0.3], [z1 - 0.5, null, 0.3], ..._.filter(C => C.room >= 1.6).map(C => [C.z + C.back * 1.34, C.base, 0.22])];
  let w = (C, P) => {
    if (!r.clear) {
      return true;
    }
    let I = o.P(C, P, 0);
    return r.clear(I[0], I[2]);
  };
  for (let [C, P, I] of v) {
    for (let z of [0.6, len - 0.6]) {
      let L = C;
      if (P === null && !w(z, L)) {
        L = null;
        for (let N = 1; N <= 12 && L === null; N++) {
          for (let Z of [1, -1]) {
            let O = C + Z * N * 0.5;
            if (O > z0 + 0.3 && O < z1 - 0.3 && w(z, O) && !M.some(U => Math.abs(U - O) < 1.6)) {
              L = O;
              break;
            }
          }
        }
        if (L === null) {
          continue;
        }
      }
      let k = P === null ? m(z, L, -1.2) : P;
      if (!(hb - 1.3 - k < 0.3)) {
        rail_Dt(a, o, z - I, z + I, L - I, L + I, k - (P === null ? 0.3 : 0), hb - 1.3, c.steel);
        rail_Dt(l, o, z - I, z + I, L - I, L + I, k - (P === null ? 0.3 : 0), hb - 1.3, rail_en);
        boxes++;
        if (P !== null) {
          rail_Dt(a, o, z - I - 0.1, z + I + 0.1, L - I - 0.1, L + I + 0.1, k, k + 0.06, c.mull);
        }
      }
    }
  }
  let exits = s.exits || [];
  let A = C => exits.some(P => P.end === C) ? [[0.4, 2.4]] : [];
  rail_Rc(a, l, o, "x", 0.1, z0, z1, hb, p, 0.2, M.map(C => [C - 1, C + 1]), c);
  rail_Rc(a, l, o, "x", len - 0.1, z0, z1, hb, p, 0.2, [], c);
  rail_Rc(a, l, o, "z", z0 + 0.1, 0, len, hb, p, 0.2, A("z0"), c);
  rail_Rc(a, l, o, "z", z1 - 0.1, 0, len, hb, p, 0.2, A("z1"), c);
  rail_Dt(a, o, 0.2, len - 0.2, z0 + 0.2, z1 - 0.2, hb + p - 0.06, hb + p, c.ceiling);
  rail_Dt(a, o, -0.8, len + 0.8, z0 - 0.8, z1 + 0.8, hb + p, hb + p + 0.35, c.roof);
  rail_Dt(l, o, -0.8, len + 0.8, z0 - 0.8, z1 + 0.8, hb + p, hb + p + 0.35, rail_en);
  boxes++;
  for (let [C, P] of [[z0 - 0.8, z0 - 0.7], [z1 + 0.7, z1 + 0.8]]) {
    rail_Dt(a, o, -0.8, len + 0.8, C, P, hb + p - 0.1, hb + p + 0.5, c.fascia);
    rail_Dt(a, o, len * 0.25, len * 0.75, C + (C < z0 ? -0.02 : 0.02), P + (C < z0 ? -0.02 : 0.02), hb + p, hb + p + 0.4, c.band);
  }
  for (let [C, P] of [[-0.8, -0.7], [len + 0.7, len + 0.8]]) {
    rail_Dt(a, o, C, P, z0 - 0.8, z1 + 0.8, hb + p - 0.1, hb + p + 0.5, c.fascia);
  }
  let b = Math.min(z1 - 2.5, Math.max(z0 + 2.5, (z0 + z1) / 2));
  let E = len * 0.5;
  let R = Math.max(3, Math.min(7, Math.floor((z1 - z0 - 4) / 1.2)));
  for (let C = 0; C <= R; C++) {
    let P = b + (C - R / 2) * 1.15;
    rail_Dt(a, o, E - 0.9, E + 0.9, P - 0.13, P + 0.13, hb, hb + 1, c.gate);
    rail_Dt(a, o, E - 0.9, E + 0.9, P - 0.13, P + 0.13, hb + 1, hb + 1.05, c.gateTop);
    rail_Dt(l, o, E - 0.9, E + 0.9, P - 0.13, P + 0.13, hb, hb + 1.05, rail_en);
  }
  for (let C = 0; C < 4; C++) {
    let P = z1 - 2 - C * 1;
    if (P < z0 + 1) {
      break;
    }
    rail_Dt(a, o, len - 0.9, len - 0.25, P - 0.4, P + 0.4, hb, hb + 1.7, c.machine);
    rail_Dt(a, o, len - 0.92, len - 0.9, P - 0.3, P + 0.3, hb + 0.9, hb + 1.4, [30, 34, 40]);
  }
  for (let C = 2.5; C < len - 1; C += 5) {
    for (let P = z0 + 2.5; P < z1 - 1; P += 5) {
      rail_lo(o, "omni", C, P, hb + p - 0.2, {
        radius: 6,
        color: [7, 7, 6.5]
      });
    }
  }
  for (let C of exits) {
    let P = C.end === "z0" ? -1 : 1;
    let I = C.end === "z0" ? z0 : z1;
    let z = I + P * 0.3;
    let L = I + P * 2.3;
    let k = Math.min(z, L);
    let N = Math.max(z, L);
    let Z = rail_Cc(C.drop);
    let O = I + P * 2.55;
    let U = Math.min(I, O);
    let X = Math.max(I, O);
    rail_Dt(a, o, 0, 2.6, U, X, hb - 0.3, hb, c.floor);
    rail_Dt(l, o, 0, 2.6, U, X, hb - 0.6, hb, rail_en);
    rail_Dt(a, o, 0, 2.6, U, X, hb - 1.4, hb - 0.3, c.spandrel);
    rail_Rc(a, l, o, "x", 0.1, U, X, hb, p, 0.2, [], c);
    rail_Rc(a, l, o, "z", O - P * 0.1, 0, 2.6, hb, p, 0.2, [], c);
    rail_Dt(a, o, -0.8, 3, Math.min(I, O + P * 0.6), Math.max(I, O + P * 0.6), hb + p - 0.02, hb + p + 0.33, c.roof);
    rail_Dt(l, o, -0.8, 3, U, X, hb + p - 0.02, hb + p + 0.33, rail_en);
    rail_Dt(a, o, 0.2, 2.6, U + 0.2, X - 0.2, hb + p - 0.08, hb + p - 0.02, c.ceiling);
    rail_Dt(a, o, 2.55, 2.68, k - 0.25, N + 0.25, hb + 2.4, hb + p, c.wall);
    rail_Dt(l, o, 2.55, 2.68, k - 0.25, N + 0.25, hb + 2.4, hb + p, rail_en);
    for (let [$, V] of [[U, k - 0.1], [N + 0.1, X]]) {
      if (V - $ > 0.02) {
        rail_Dt(a, o, 2.55, 2.68, $, V, hb, hb + 2.4, c.wall);
        rail_Dt(l, o, 2.55, 2.68, $, V, hb, hb + 2.4, rail_en);
      }
    }
    boxes += rail_N0(a, l, o, 2.6 + Z, 2.6, hb - C.drop, hb, k, N) * 3;
    rail_lo(o, "omni", 1.3, (U + X) / 2, hb + p - 0.2, {
      radius: 4,
      color: [5, 5, 4.6]
    });
  }
  rail_vD(a, o, len - 0.3, z1 - 1, hb + 1.3);
  return {
    soup: toTyped(a),
    phys: toTyped(l),
    boxes
  };
}

function rail_vD(n, t, e, i, s) {
  if (!!rail_js && !rail_js.sw) {
    rail_js.sw = {
      p: t.P(e, i, s),
      d: [t.d[0], t.d[1]],
      o: [t.o[0], t.o[1]]
    };
    rail_Dt(n, t, e - 0.04, e + 0.04, i - 0.1, i + 0.1, s - 0.15, s + 0.15, [210, 205, 190]);
  }
}

const EKIBIRU_COL = {
  wall: [214, 210, 200],
  wall2: [168, 160, 150],
  glass: [84, 112, 132],
  mull: [140, 144, 150],
  base: [110, 108, 104],
  awning: [150, 40, 40],
  awning2: [40, 90, 150],
  sign: [245, 245, 240],
  band: [34, 70, 140],
  roof: [130, 132, 134]
};
function ekibiruMesh(n, t, e, i, s = {}) {
  let len = s.len || 24;
  let dep = s.dep || 16;
  let floors = s.floors || 5;
  let l = 4.2;
  let ground = s.ground || (() => null);
  let h = rail_Ki(n, t, e, i);
  let f = rail_Si();
  let u = rail_Si();
  let d = EKIBIRU_COL;
  let p = 0.6;
  let g = -len / 2;
  let m = len / 2;
  let x = [[g, p], [m, p], [g, dep], [m, dep]].map(([w, S]) => {
    let A = h.P(w, S, 0);
    return ground(A[0], A[2]) ?? h.c[1] - 1.2;
  });
  let y = Math.min(...x) - h.c[1];
  let _ = y + 0.3 + floors * l;
  let M = (w, S, A, b, E, R, C, P = true) => {
    rail_Dt(f, h, w, S, A, b, E, R, C);
    if (P) {
      rail_Dt(u, h, w, S, A, b, E, R, rail_en);
    }
  };
  M(g, m, p, dep, y - 1, y + 0.3, d.base);
  M(g, m, p, dep, y + 0.3, _, d.wall);
  for (let w = 1; w < floors; w++) {
    let S = y + 0.3 + w * l;
    rail_Dt(f, h, g + 0.6, m - 0.6, dep - 0.02, dep + 0.06, S + 0.9, S + l - 0.7, d.glass);
    rail_Dt(f, h, g + 0.6, m - 0.6, p - 0.06, p + 0.02, S + 0.9, S + l - 0.7, d.glass);
    for (let A of [g - 0.06, m - 0.02]) {
      rail_Dt(f, h, A, A + 0.08, p + 0.6, dep - 0.6, S + 0.9, S + l - 0.7, d.glass);
    }
    for (let A = g + 0.6; A <= m - 0.6 + 0.000001; A += 1.8) {
      rail_Dt(f, h, A - 0.05, A + 0.05, dep - 0.02, dep + 0.1, S + 0.9, S + l - 0.7, d.mull);
      rail_Dt(f, h, A - 0.05, A + 0.05, p - 0.1, p + 0.02, S + 0.9, S + l - 0.7, d.mull);
    }
    rail_Dt(f, h, g - 0.05, m + 0.05, dep, dep + 0.15, S + l - 0.7, S + l - 0.4, d.wall2);
  }
  let v = Math.max(2, Math.floor(len / 6));
  for (let w = 0; w < v; w++) {
    let S = g + 0.5 + w * (len - 1) / v;
    let A = g + 0.5 + (w + 1) * (len - 1) / v - 0.4;
    let b = y + 0.3;
    rail_Dt(f, h, S, A, dep - 0.02, dep + 0.05, b + 0.1, b + 2.8, d.glass);
    let E = w % 2 ? d.awning2 : d.awning;
    rail_ci(f, h, [[S, dep, b + 3.4], [A, dep, b + 3.4], [A, dep + 1.4, b + 2.9], [S, dep + 1.4, b + 2.9]], E);
    rail_Dt(f, h, S, A, dep + 0.02, dep + 0.1, b + 3.4, b + 4, d.sign);
  }
  M(g, m, p, p + 0.25, _, _ + 1, d.wall2);
  M(g, m, dep - 0.25, dep, _, _ + 1, d.wall2);
  M(g, g + 0.25, p, dep, _, _ + 1, d.wall2);
  M(m - 0.25, m, p, dep, _, _ + 1, d.wall2);
  rail_Dt(f, h, -len * 0.3, len * 0.3, dep - 1.2, dep - 0.9, _ + 1, _ + 3.6, d.sign);
  rail_Dt(f, h, -len * 0.3 - 0.1, len * 0.3 + 0.1, dep - 1.25, dep - 1.2, _ + 1, _ + 3.7, d.band);
  rail_Dt(f, h, g + 2, g + 7, p + 2, p + 6, _, _ + 2.2, d.roof);
  M(-2.5, 2.5, 0, p + 0.05, -0.3, 0, d.base);
  rail_Dt(f, h, -2.2, 2.2, p - 0.06, p + 0.01, 0.02, 2.6, [70, 90, 104]);
  rail_Dt(f, h, -2.4, 2.4, -1.4, p, 2.9, 3.1, d.roof);
  rail_Dt(f, h, -2.4, 2.4, -1.45, -1.35, 2.5, 3.1, d.band);
  rail_lo(h, "omni", 0, -0.6, 2.7, {
    radius: 5,
    color: [6, 6, 5.5]
  });
  rail_lo(h, "omni", 0, dep + 1, y + 3, {
    radius: 6,
    color: [7, 7, 6.5]
  });
  return {
    soup: toTyped(f),
    phys: toTyped(u),
    boxes: 12,
    range: [i - len / 2 - 0.3, i + len / 2 + 0.3]
  };
}

const POLE = {
  off: 3.2,
  spacing: 50,
  curve: 30,
  group: 8,
  reach: 18,
  junction: 14,
  wire: 5.2,
  beam: 7.6,
  base: 2,
  col: [146, 150, 152],
  dark: [96, 100, 104],
  ins: [92, 58, 42],
  trolley: [96, 70, 54],
  cable: [66, 68, 70]
};
function rail_ys(n, t, e, i, s, r = i) {
  let o = rail_D0(e, t);
  let a = Math.hypot(...o);
  if (a < 0.000001) {
    return;
  }
  let l = o.map(x => x / a);
  let c = Math.abs(l[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0];
  let h = [l[1] * c[2] - l[2] * c[1], l[2] * c[0] - l[0] * c[2], l[0] * c[1] - l[1] * c[0]];
  let f = Math.hypot(...h);
  h = h.map(x => x / f);
  let u = [h[1] * l[2] - h[2] * l[1], h[2] * l[0] - h[0] * l[2], h[0] * l[1] - h[1] * l[0]];
  let d = (x, y, _) => [x[0] + h[0] * y * i + u[0] * _ * r, x[1] + h[1] * y * i + u[1] * _ * r, x[2] + h[2] * y * i + u[2] * _ * r];
  let p = [d(t, -1, -1), d(t, 1, -1), d(t, 1, 1), d(t, -1, 1)];
  let g = [d(e, -1, -1), d(e, 1, -1), d(e, 1, 1), d(e, -1, 1)];
  let m = [[0, 1, u.map(x => -x)], [1, 2, h], [2, 3, u], [3, 0, h.map(x => -x)]];
  for (let [x, y, _] of m) {
    quad(n, [p[x], p[y], g[y], g[x]], _, s);
  }
  quad(n, [p[0], p[3], p[2], p[1]], l.map(x => -x), s);
  quad(n, [g[0], g[1], g[2], g[3]], l, s);
}

function rail_z2(n, t, e, i, s, r, o) {
  rail_Sr(n, "y", [t, e], r, i, s, o, 10, true);
}

function rail_wD(n, t, e, i, s, r) {
  let o = i - t;
  let a = s - e;
  let l = Math.hypot(o, a);
  let c = o / l;
  let h = a / l;
  let f = l + 0.6;
  let u = [t + c * 0.2, r + POLE.wire + 1.5, e + h * 0.2];
  let d = [t + c * f, r + POLE.wire + 1.05, e + h * f];
  let p = [t + c * 0.2, r + POLE.wire + 0.3, e + h * 0.2];
  let g = [t + c * (f - 0.4), r + POLE.wire + 0.25, e + h * (f - 0.4)];
  rail_ys(n, u, d, 0.05, POLE.col);
  rail_ys(n, p, g, 0.045, POLE.col);
  rail_ys(n, [g[0], g[1], g[2]], [d[0] - c * 0.4, d[1], d[2] - h * 0.4], 0.035, POLE.col);
  for (let m of [u, p]) {
    rail_ys(n, m, [m[0] + c * 0.35, m[1] - (m === u ? 0.03 : 0), m[2] + h * 0.35], 0.08, POLE.ins);
  }
}

function rail_bD(n, t, e, i, s, r) {
  let o = r ? 1 : 0.6;
  let a = r ? 0.45 : 0.3;
  let l = i[0] - e[0];
  let c = i[2] - e[2];
  let h = Math.hypot(l, c);
  let f = l / h;
  let u = c / h;
  let d = -u;
  let p = f;
  for (let x of [e, i]) {
    let y = r ? 0.24 : 0.2;
    box(n, x[0] - y, x[0] + y, x[1] - 0.3, s + o + 0.15, x[2] - y, x[2] + y, POLE.col);
    box(t, x[0] - y, x[0] + y, x[1] - 0.3, Math.min(x[1] + POLE.base, s), x[2] - y, x[2] + y, POLE.col, true);
  }
  let g = (x, y, _) => [e[0] + f * x + d * a * y, s + (_ ? o : 0), e[2] + u * x + p * a * y];
  {
    let x = r ? 0.24 : 0.2;
    let y = s + o / 2;
    rail_ys(t, [e[0] - f * x, y, e[2] - u * x], [i[0] + f * x, y, i[2] + u * x], a + 0.06, POLE.col, o / 2 + 0.15);
  }
  for (let x of [-1, 1]) {
    for (let y of [0, 1]) {
      rail_ys(n, g(0, x, y), g(h, x, y), 0.06, POLE.col);
    }
  }
  let m = Math.max(2, Math.round(h / (r ? 1.6 : 1.3)));
  for (let x = 0; x <= m; x++) {
    let y = h * x / m;
    for (let _ of [-1, 1]) {
      rail_ys(n, g(y, _, 0), g(y, _, 1), 0.035, POLE.col);
    }
    rail_ys(n, g(y, -1, 1), g(y, 1, 1), 0.03, POLE.col);
    rail_ys(n, g(y, -1, 0), g(y, 1, 0), 0.03, POLE.col);
    if (x < m) {
      let _ = h * (x + 1) / m;
      for (let M of [-1, 1]) {
        rail_ys(n, g(x % 2 ? y : _, M, 0), g(x % 2 ? _ : y, M, 1), 0.03, POLE.col);
      }
    }
  }
}

function rail_SD(n, t, e, i, s, r) {
  let o = [t[0] - e * 1.1, s, t[2] - i * 1.1];
  let a = [o[0], r + POLE.wire + 0.9, o[2]];
  rail_ys(n, o, a, 0.05, POLE.col);
  rail_ys(n, a, [t[0] + e * 0.5, r + POLE.wire + 0.75, t[2] + i * 0.5], 0.045, POLE.col);
  rail_ys(n, [a[0], a[1] + 0.05, a[2]], [a[0] + e * 0.3, a[1], a[2] + i * 0.3], 0.075, POLE.ins);
}

// 細い線（三角断面・ふたなし）。架線・ちょう架線・ハンガー
function wireSeg(S, a, b, r, col) {
  let d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
  let l = Math.hypot(...d);
  if (l < 0.01) {
    return;
  }
  d = d.map(x => x / l);
  let e = Math.abs(d[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0];
  let u = [d[1] * e[2] - d[2] * e[1], d[2] * e[0] - d[0] * e[2], d[0] * e[1] - d[1] * e[0]];
  let k = Math.hypot(...u);
  u = u.map(x => x / k);
  let v = [u[1] * d[2] - u[2] * d[1], u[2] * d[0] - u[0] * d[2], u[0] * d[1] - u[1] * d[0]];
  let R = [0, 1, 2].map(i => {
    let q = Math.PI * 2 * i / 3 + Math.PI / 2;
    return [0, 1, 2].map(j => (u[j] * Math.cos(q) + v[j] * Math.sin(q)) * r);
  });
  let at = (p, o) => [p[0] + o[0], p[1] + o[1], p[2] + o[2]];
  for (let i = 0; i < 3; i++) {
    let A = R[i];
    let B = R[(i + 1) % 3];
    let n = [A[0] + B[0], A[1] + B[1], A[2] + B[2]];
    let m = Math.hypot(...n) || 1;
    quad(S, [at(a, A), at(a, B), at(b, B), at(b, A)], n.map(x => x / m), col);
  }
}

// 架線（トロリ線）・ちょう架線・ハンガー。線路の真上を通し、支えの所で吊り、あいだはゆるくたるませる。
// トンネルや駅舎の下（ceil＝レールから天井までの高さ）では低くして、天井から吊る
function wireLine(S, g, at, sup, ceilAt) {
  let W = POLE.wire;
  let st = 4;
  let n = Math.max(2, Math.ceil(g.len / st));
  let Q = [];
  for (let i = 0; i <= n; i++) {
    let s = g.len * i / n;
    let q = at(g, s);
    let c = Infinity;
    for (let o of [0, -0.5, 0.5]) {
      c = Math.min(c, ceilAt(q.x - q.tz * o, q.z + q.tx * o, q.y));
    }
    Q.push({ ...q, s, c });
  }
  // 天井の低い所の手前から、ゆるい勾配（1/30）で下げる
  let h = Q.map((q, i) => Math.min(W, Q[Math.max(0, i - 1)].c - 0.4, q.c - 0.4, Q[Math.min(n, i + 1)].c - 0.4));
  h = h.map(x => Math.max(4.4, x));
  let dl = g.len / n / 30;
  for (let i = 1; i <= n; i++) {
    h[i] = Math.min(h[i], h[i - 1] + dl);
  }
  for (let i = n - 1; i >= 0; i--) {
    h[i] = Math.min(h[i], h[i + 1] + dl);
  }
  // 支えのあいだのたるみ。線の端（分岐・タイルの境目）は、となりとそろうよう決まった高さにする
  let K = [...sup].sort((a, b) => a - b);
  let top = 1.05;
  let low = 0.4;
  let end = 0.55;
  let M = Q.map((q, i) => {
    let a = -1;
    while (a + 1 < K.length && K[a + 1] <= q.s) {
      a++;
    }
    let s0 = a < 0 ? 0 : K[a];
    let s1 = a + 1 < K.length ? K[a + 1] : g.len;
    let y0 = a < 0 ? end : top;
    let y1 = a + 1 < K.length ? top : end;
    let u = s1 > s0 ? (q.s - s0) / (s1 - s0) : 0;
    let sag = Math.max(0, Math.min((y0 + y1) / 2 - low, (s1 - s0) * 0.015));
    let m = y0 + (y1 - y0) * u - sag * 4 * u * (1 - u);
    if (i === 0 || i === n) {
      return end;
    }
    return Math.max(0.12, Math.min(m, q.c - h[i] - 0.15));
  });
  let p = (i, y) => [Q[i].x, Q[i].y + h[i] + y, Q[i].z];
  let hang = [];
  for (let i = 0; i < n; i++) {
    wireSeg(S, p(i, 0), p(i + 1, 0), 0.028, POLE.trolley);
    wireSeg(S, p(i, M[i]), p(i + 1, M[i + 1]), 0.022, POLE.cable);
    if (i && i % 2 === 0 && M[i] > 0.2) {
      wireSeg(S, p(i, 0), p(i, M[i]), 0.01, POLE.cable);
    }
    // 天井からの吊り金具（トンネル・駅舎の下）
    if (Q[i].c < 8.4 && i && (!hang.length || Q[i].s - hang[hang.length - 1] >= 12)) {
      hang.push(Q[i].s);
      let b = p(i, 0.02);
      let c = [Q[i].x, Q[i].y + Q[i].c + 0.05, Q[i].z];
      rail_ys(S, c, [b[0], Math.max(b[1], c[1] - 0.3), b[2]], 0.09, POLE.ins);
      if (c[1] - 0.3 > b[1] + 0.05) {
        rail_ys(S, [c[0], c[1] - 0.3, c[2]], b, 0.035, POLE.col);
      }
    }
  }
}

function catenarySoup(n, t = {}) {
  let e = {
    pos: [],
    col: [],
    nor: []
  };
  let i = {
    pos: [],
    col: [],
    nor: []
  };
  let half = t.half ?? 500;
  // レール面 y から見た天井の高さ（無ければ Infinity）／ホームに当たるか
  let ceilAt = t.ceilAt || (() => Infinity);
  let onPlat = t.onPlat || (() => false);
  let heightAt = t.heightAt || (() => null);
  let junctions = t.junctions || [];
  let a = n.map(g => {
    let P = g.P.filter((y, _) => _ === 0 || Math.hypot(y[0] - g.P[_ - 1][0], y[2] - g.P[_ - 1][2]) > 0.05);
    let s = [0];
    for (let y = 1; y < P.length; y++) {
      s.push(s[y - 1] + Math.hypot(P[y][0] - P[y - 1][0], P[y][2] - P[y - 1][2]));
    }
    return {
      P,
      s,
      len: s[s.length - 1]
    };
  }).filter(g => g.P.length > 1 && g.len > 4);
  let l = (g, m) => {
    let x = 1;
    while (x < g.P.length - 1 && g.s[x] < m) {
      x++;
    }
    let y = g.P[x - 1];
    let _ = g.P[x];
    let M = Math.max(0, Math.min(1, (m - g.s[x - 1]) / (g.s[x] - g.s[x - 1] || 1)));
    let v = _[0] - y[0];
    let w = _[2] - y[2];
    let S = Math.hypot(v, w) || 1;
    return {
      x: y[0] + v * M,
      y: y[1] + (_[1] - y[1]) * M,
      z: y[2] + w * M,
      tx: v / S,
      tz: w / S
    };
  };
  let c = (g, m, x) => {
    let y = null;
    for (let _ = 1; _ < g.P.length; _++) {
      let M = g.P[_ - 1];
      let v = g.P[_];
      let w = v[0] - M[0];
      let S = v[2] - M[2];
      let A = w * w + S * S || 1;
      let b = Math.max(0, Math.min(1, ((m - M[0]) * w + (x - M[2]) * S) / A));
      let E = M[0] + w * b;
      let z = M[2] + S * b;
      let d = Math.hypot(m - E, x - z);
      if (!y || d < y.d) {
        let P = Math.sqrt(A);
        y = {
          d,
          x: E,
          z,
          y: M[1] + (v[1] - M[1]) * b,
          tx: w / P,
          tz: S / P
        };
      }
    }
    return y;
  };
  let h = (g, m) => {
    let x = l(g, Math.max(0, m - 15));
    let y = l(g, Math.min(g.len, m + 15));
    return Math.acos(Math.max(-1, Math.min(1, x.tx * y.tx + x.tz * y.tz))) * 180 / Math.PI;
  };
  let f = [];
  let count = {
    single: 0,
    double: 0,
    multi: 0
  };
  let d = (g, m) => Math.abs(g) < half - 1.5 && Math.abs(m) < half - 1.5;
  let p = (g, m, x) => {
    let y = heightAt(g, m);
    if (y == null || !isFinite(y)) {
      return x - 0.6;
    } else if (x - y > 4.6) {
      // 高架：柱は桁の横に付ける
      return x - 1.2;
    } else {
      return Math.min(y, x - 0.2);
    }
  };
  // 柱を立てられるか：隣の線路・ホーム・頭上の物をよける
  let clear = (x, z, y, own) => d(x, z) && !onPlat(x, z) && ceilAt(x, z, y - 1) > POLE.beam + 2.4 && a.every((L, k) => {
    let N = c(L, x, z);
    return !N || N.d > (own.has(k) ? 2.6 : 2.2);
  });
  // o から向き (wx, wz) の外側へ、立てられる所まで少しずつ離す
  let place = (o, wx, wz, y, own) => {
    // 高架・橋の上では、高欄に刺さらないよう少し外から探す
    let g = heightAt(o.x + wx * 5, o.z + wz * 5);
    let r0 = g == null || !isFinite(g) || y - g > 2 ? POLE.off + 0.6 : POLE.off;
    for (let r = r0; r <= 9.4; r += 0.3) {
      if (clear(o.x + wx * r, o.z + wz * r, y, own)) {
        return [o.x + wx * r, 0, o.z + wz * r];
      }
    }
    return null;
  };
  let sup = a.map(() => []);
  a.forEach((g, ci) => {
    let x = Math.min(8, g.len / 2);
    while (x <= g.len - 2) {
      let y = l(g, x);
      let _ = h(g, x);
      let M = _ > 12 ? t.curve ?? POLE.curve : _ > 6 ? (POLE.spacing + POLE.curve) / 2 : t.spacing ?? POLE.spacing;
      let v = () => {
        x += M;
      };
      // 頭上に物がある所（トンネル・高架駅舎の下）は柱を立てない
      if (junctions.some(L => Math.hypot(L[0] - y.x, L[1] - y.z) < POLE.junction) || ceilAt(y.x, y.z, y.y) < POLE.beam + 1.4) {
        x += 4;
        continue;
      }
      if (f.some(L => L.chains.has(ci) && Math.hypot(L.x - y.x, L.z - y.z) < M * 0.6)) {
        v();
        continue;
      }
      let w = -y.tz;
      let tx = y.tx;
      let A = [{
        ci,
        d: 0,
        x: y.x,
        y: y.y,
        z: y.z
      }];
      a.forEach((L, k) => {
        if (k === ci) {
          return;
        }
        let N = c(L, y.x, y.z);
        if (!N || N.d > POLE.reach) {
          return;
        }
        let Z = (N.x - y.x) * y.tx + (N.z - y.z) * y.tz;
        let d = (N.x - y.x) * w + (N.z - y.z) * tx;
        if (!(Math.abs(Z) > 3) && !(Math.abs(N.tx * y.tx + N.tz * y.tz) < 0.94)) {
          A.push({
            ci: k,
            d,
            x: N.x,
            y: N.y,
            z: N.z
          });
        }
      });
      A.sort((L, k) => L.d - k.d);
      let b = A.findIndex(L => L.ci === ci);
      let E = b;
      let R = b;
      while (E > 0 && A[E].d - A[E - 1].d <= POLE.group && A[E].d - A[E - 1].d > 1.5) {
        E--;
      }
      while (R < A.length - 1 && A[R + 1].d - A[R].d <= POLE.group && A[R + 1].d - A[R].d > 1.5) {
        R++;
      }
      let C = A.slice(E, R + 1);
      let P = Math.max(...C.map(L => L.y));
      let I = C[0];
      let z = C[C.length - 1];
      let own = new Set(C.map(L => L.ci));
      if (C.length === 1) {
        let q = place(y, w, tx, P, own) || place(y, -w, -tx, P, own);
        if (!q) {
          x += 4;
          continue;
        }
        let k = q[0];
        let N = q[2];
        let Z = p(k, N, P);
        rail_z2(e, k, N, Z - 0.3, P + POLE.wire + 2.1, 0.17, POLE.col);
        rail_z2(e, k, N, P + POLE.wire + 2.1, P + POLE.wire + 2.25, 0.2, POLE.dark);
        box(i, k - 0.17, k + 0.17, Z - 0.3, Math.min(Z + POLE.base, P + POLE.wire + 2.1), N - 0.17, N + 0.17, POLE.col, true);
        rail_wD(e, k, N, y.x, y.z, P);
        if (Z === P - 1.2) {
          rail_ys(e, [k, P - 1.25, N], [k + (y.x - k) * 0.35, P - 1.25, N + (y.z - N) * 0.35], 0.2, [128, 128, 124]);
        }
        count.single++;
      } else {
        let L = place(I, -w, -tx, P, own);
        let k = place(z, w, tx, P, own);
        if (!L || !k) {
          x += 4;
          continue;
        }
        L[1] = p(L[0], L[2], P);
        k[1] = p(k[0], k[2], P);
        let N = C.length >= 3;
        let Z = P + POLE.beam;
        rail_bD(e, i, L, k, Z, N);
        for (let [u, v] of [[L, k], [k, L]]) {
          if (u[1] === P - 1.2) {
            let l = Math.hypot(v[0] - u[0], v[2] - u[2]);
            rail_ys(e, [u[0], P - 1.25, u[2]], [u[0] + (v[0] - u[0]) / l * 1.2, P - 1.25, u[2] + (v[2] - u[2]) / l * 1.2], 0.2, [128, 128, 124]);
          }
        }
        for (let O of C) {
          rail_SD(e, [O.x, O.y, O.z], w, tx, Z, O.y);
        }
        if (N) {
          count.multi++;
        } else {
          count.double++;
        }
      }
      f.push({
        x: y.x,
        z: y.z,
        chains: own
      });
      for (let O of C) {
        let L = a[O.ci];
        let best = null;
        for (let k = 1; k < L.P.length; k++) {
          let A0 = L.P[k - 1];
          let B0 = L.P[k];
          let l2 = (B0[0] - A0[0]) ** 2 + (B0[2] - A0[2]) ** 2 || 1;
          let u = Math.max(0, Math.min(1, ((O.x - A0[0]) * (B0[0] - A0[0]) + (O.z - A0[2]) * (B0[2] - A0[2])) / l2));
          let r = Math.hypot(A0[0] + (B0[0] - A0[0]) * u - O.x, A0[2] + (B0[2] - A0[2]) * u - O.z);
          if (!best || r < best[0]) {
            best = [r, L.s[k - 1] + (L.s[k] - L.s[k - 1]) * u];
          }
        }
        sup[O.ci].push(best[1]);
      }
      v();
    }
  });
  if (t.wires !== false) {
    a.forEach((g, ci) => wireLine(e, g, l, sup[ci], ceilAt));
  }
  return {
    soup: toTyped(e),
    phys: toTyped(i),
    count,
    sections: f.length
  };
}
// 分岐で 2 本の線路がほとんど重なったまま長く続く所を見つける（見た目が崩れ、列車も振り分けに迷う）。
// 戻り値：[{ id, x, z, overlap }]（overlap：1 m 離れるまでの長さ m）
function flatBranches(nodes, limit = 30, reach = 80) {
  let out = [];
  let walk = (a, b) => {
    let o = [nodes[a].p, nodes[b].p];
    let len = Math.hypot(o[1][0] - o[0][0], o[1][2] - o[0][2]);
    let seen = new Set([a, b]);
    while (len < reach) {
      let p = nodes[a].p;
      let q = nodes[b].p;
      let best = null;
      for (let c of nodes[b].links) {
        if (seen.has(c)) {
          continue;
        }
        let r = nodes[c].p;
        let l = Math.hypot(r[0] - q[0], r[2] - q[2]) || 1e-9;
        let s = ((r[0] - q[0]) * (q[0] - p[0]) + (r[2] - q[2]) * (q[2] - p[2])) / l;
        if (!best || s > best.s) {
          best = { c, s, l };
        }
      }
      if (!best || best.s <= 0) {
        break;
      }
      len += best.l;
      seen.add(best.c);
      a = b;
      b = best.c;
      o.push(nodes[b].p);
    }
    return o;
  };
  let near = (x, z, L) => {
    let d = Infinity;
    for (let i = 1; i < L.length; i++) {
      let [ax, , az] = L[i - 1];
      let [bx, , bz] = L[i];
      let dx = bx - ax;
      let dz = bz - az;
      let t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1)));
      d = Math.min(d, Math.hypot(x - ax - dx * t, z - az - dz * t));
    }
    return d;
  };
  for (let [id, n] of Object.entries(nodes)) {
    if (n.links.length < 3) {
      continue;
    }
    let worst = 0;
    for (let i = 0; i < n.links.length; i++) {
      for (let j = i + 1; j < n.links.length; j++) {
        let a = nodes[n.links[i]].p;
        let b = nodes[n.links[j]].p;
        if ((a[0] - n.p[0]) * (b[0] - n.p[0]) + (a[2] - n.p[2]) * (b[2] - n.p[2]) <= 0) {
          continue;
        }
        let A = walk(id, n.links[i]);
        let B = walk(id, n.links[j]);
        let s = 0;
        let hit = null;
        for (let k = 1; k < A.length && hit === null; k++) {
          let l = Math.hypot(A[k][0] - A[k - 1][0], A[k][2] - A[k - 1][2]);
          for (let u = Math.min(2, l); u <= l + 1e-6; u += 2) {
            let t = u / (l || 1);
            if (near(A[k - 1][0] + (A[k][0] - A[k - 1][0]) * t, A[k - 1][2] + (A[k][2] - A[k - 1][2]) * t, B) > 1) {
              hit = s + u;
              break;
            }
          }
          s += l;
        }
        worst = Math.max(worst, hit === null ? s : hit);
      }
    }
    if (worst > limit) {
      out.push({ id, x: n.p[0], z: n.p[2], overlap: Math.round(worst) });
    }
  }
  return out;
}

export { quad, BED_SLAB, BRIDGE_COL, COL, CONC_COL, EKIBIRU_COL, FENCE, HOUSE_COL, NEWTRACK, PLAT_COL, POLE, RAIL, ROOF, SG, SG_COL, SIGN_MESH, SIGN_PHYS, STN_COL, XING, XING_COL, bedSlab, beginLights, benchMesh, bridgeMesh, buildCrossing, buildTileRails, catenarySoup, cleanLine, concourseMesh, countRailHits, decodeJoined, ekibiruMesh, encodeJoined, endFenceMesh, endLights, entranceMesh, fenceMesh, fillGap, flatBranches, findCrossings, frameAt, gatePhysSoup, gateSoup, isEdgeEnd, isNewTrack, lampMesh, newTrackMesh, nextCrossingNo, paintCrossingBeds, paintTrackBeds, parseTrackGraph, partObstacles, platEdgePath, platformMesh, railAlong, railCollision, railLine, raiseMap, refineNear, roofMesh, sgaugeRail, shiftTracks, splitSharp, stairsMesh, stationHouseMesh, stationSignMesh, straightRail, stripCrossing, stripRailMeshes, taperMesh, toTyped, trackChains, waitingMesh };
