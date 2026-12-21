// トンネル：寸法・複線化・坑門まわりの地形の作り直し・覆いのメッシュ
import { COL_ASPHALT, COL_BALLAST, COL_CENTER, COL_DECK, COL_GRAVEL, COL_GRAVEL_S, COL_LINE, COL_PIER, COL_SHOULDER, Out, TerrainIndex, analyzeTerrain } from './road.js';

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
  se: 0.5,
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

// 三角形のいちばん長い辺（真上から見た長さ）
function longestEdge(pos, o) {
  return Math.max(Math.hypot(pos[o + 3] - pos[o], pos[o + 5] - pos[o + 2]), Math.hypot(pos[o + 6] - pos[o], pos[o + 8] - pos[o + 2]), Math.hypot(pos[o + 6] - pos[o + 3], pos[o + 8] - pos[o + 5]));
}

// touched(pos, o, 構造物か) が真になる三角形を、いちばん長い辺が maxLen m 以下になるまで 2 つずつに分ける。同じ面の中で分けるので形は変わらない
function splitTouched(soup, touched, isStruct, maxLen = 8) {
  const { pos, col, nor } = soup;
  const T = pos.length / 9;
  const outP = [];
  const from = [];
  const gone = new Uint8Array(T);
  for (let t = 0; t < T; t++) {
    const o = t * 9;
    if (longestEdge(pos, o) <= maxLen) {
      continue;
    }
    const struct = isStruct([col[o], col[o + 1], col[o + 2]]);
    if (struct || !touched(pos, o, struct)) {
      continue;
    }
    gone[t] = 1;
    const work = [[Array.from(pos.subarray(o, o + 9)), true]];
    while (work.length) {
      const [p, known] = work.pop();
      if (longestEdge(p, 0) <= maxLen || !known && !touched(p, 0, false)) {
        outP.push(p);
        from.push(t);
        continue;
      }
      let e = 0;
      let best = -1;
      for (let k = 0; k < 3; k++) {
        const a = k * 3;
        const b = (k + 1) % 3 * 3;
        const l = Math.hypot(p[b] - p[a], p[b + 2] - p[a + 2]);
        if (l > best) {
          best = l;
          e = k;
        }
      }
      const A = p.slice(e * 3, e * 3 + 3);
      const B = p.slice((e + 1) % 3 * 3, (e + 1) % 3 * 3 + 3);
      const C = p.slice((e + 2) % 3 * 3, (e + 2) % 3 * 3 + 3);
      const M = [(A[0] + B[0]) / 2, (A[1] + B[1]) / 2, (A[2] + B[2]) / 2];
      work.push([[...A, ...M, ...C], false], [[...M, ...B, ...C], false]);
    }
  }
  if (!outP.length) {
    return soup;
  }
  const keep = [];
  for (let t = 0; t < T; t++) {
    if (!gone[t]) {
      keep.push(t);
    }
  }
  const n = keep.length + outP.length;
  const P = new Float32Array(n * 9);
  const C = new Uint8Array(n * 9);
  const N = new Float32Array(n * 9);
  const put = (i, p, t) => {
    P.set(p, i * 9);
    C.set(col.subarray(t * 9, t * 9 + 9), i * 9);
    N.set(nor.subarray(t * 9, t * 9 + 9), i * 9);
  };
  keep.forEach((t, i) => put(i, pos.subarray(t * 9, t * 9 + 9), t));
  outP.forEach((p, i) => put(keep.length + i, p, from[i]));
  return {
    pos: P,
    col: C,
    nor: N
  };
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
  // 坑門の手前の溝。すぐ先に別のトンネルがあるときは、その坑口で止める（隣のトンネルの上の土を削らないように）
  let limit = v => v === undefined ? Infinity : Math.max(0, Math.floor(v / cell) - 1) * cell;
  let limA = limit(specs.limA);
  let limB = limit(specs.limB);
  // 坑門の手前で、斜面を作り直す範囲
  let fA = Math.min(f, limA);
  let fB = Math.min(f, limB);
  let inChan = (F2, u) => Math.abs(u) < F && (openA && F2 < 0 && F2 > -limA || openB && F2 > L && F2 < L + limB);
  // 溝の中の土の高さの上限：路面（道床）の下は路面より 0.25 m 低く、路面の外は路面の高さまで。壁から離れると少しずつゆるめる
  let bedHalf = d.half + 0.3;
  let chanCap = (q, v) => {
    let Y = q < 0 ? -q : q - L;
    let low = Math.abs(v) <= bedHalf + cell ? 0.25 : 0.05;
    // 路面のすぐ横は、溝の先までずっと低くおさえる（路肩に土がかぶさらないように）
    return s.rail(q) - low + Math.max(0, Y - (low > 0.1 ? f + 4 : 10)) * 0.4;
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
  // 線路の真上の地面が、線路より低いか（トンネルが谷の上に出る所。覆いのコンクリをそのまま見せる）
  let lowAt = new Map();
  let overValley = q => {
    let k = Math.round(q);
    let r = lowAt.get(k);
    if (r === undefined) {
      let [x, z] = s.world(k, 0);
      r = (idx.height(x, z, null) ?? -1e9) < s.rail(k) - 1;
      lowAt.set(k, r);
    }
    return r;
  };
  let z = (q, Y, ht) => {
    // 壁の線の上の点は、計算の誤差で外側とみなさない
    if (Math.abs(q) < 0.001) {
      q = 0;
    } else if (Math.abs(q - L) < 0.001) {
      q = L;
    }
    let At = Math.abs(Y);
    let Mt = Math.max(0, At - F);
    if (At > F + u) {
      return null;
    }
    if (q < 0) {
      if (!openA || q < -fA || x) {
        return null;
      } else {
        return I(q, Mt, y + Ht, ht);
      }
    }
    if (q > L) {
      if (!openB || q > L + fB || y2) {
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
    if (ht < s.rail(q) - 1 && overValley(q)) {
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
  // 切り取った急な面（崖）。坑門の幅の中は、あとで格子の地面を張ってふさぐ
  let steep = [];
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
    if (openA && At < h && At > -fA) {
      Mt = s.rail(0);
      Ct = 0;
    } else if (openB && At > L - h && At < L + fB) {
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
      // 線路の向きにまっすぐ立つ壁（前に作った坑門の溝の側面など）。坑門の中に収まっていれば丸ごと外す
      let inside = vt > -F - 0.01 && Nt < F + 0.01 && ht.every(q => openA && q.s > -f && q.s < h || openB && q.s > L - h && q.s < L + f);
      return inside ? [] : null;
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
  // 三角形（o から 9 個の数）のどこかで、地面の高さを変えることになるか
  let touches = (pos, o, struct) => {
    let len = longestEdge(pos, o);
    let m = Math.min(48, Math.max(2, Math.ceil(len)));
    for (let i = 0; i <= m; i++) {
      for (let j = 0; j <= m - i; j++) {
        let a = i / m;
        let b = j / m;
        let c = 1 - a - b;
        let y = pos[o + 1] * a + pos[o + 4] * b + pos[o + 7] * c;
        let F = s.toSV(pos[o] * a + pos[o + 3] * b + pos[o + 6] * c, pos[o + 2] * a + pos[o + 5] * b + pos[o + 8] * c);
        if (!F) {
          continue;
        }
        if (inChan(F.s, F.v)) {
          if (!struct && y > chanCap(F.s, F.v) + 0.05) {
            return true;
          }
          continue;
        }
        if (struct && F.s >= -0.5 && F.s <= L + 0.5 && Math.abs(F.v) < d.A + d.th && y < s.rail(F.s) + 1) {
          continue;
        }
        let y2 = z(F.s, F.v, y);
        if (y2 !== null && Math.abs(y2 - y) > 0.05) {
          return true;
        }
      }
    }
    return false;
  };
  // 大きな三角形は、変えるところだけを小さく分けておく（丸ごと外すと、張り直す範囲の外まで穴が開く）
  let split = splitTouched(soup, (pos, o, struct) => {
    let x0 = Math.min(pos[o], pos[o + 3], pos[o + 6]);
    let x1 = Math.max(pos[o], pos[o + 3], pos[o + 6]);
    let z0 = Math.min(pos[o + 2], pos[o + 5], pos[o + 8]);
    let z1 = Math.max(pos[o + 2], pos[o + 5], pos[o + 8]);
    return x1 >= L2 && x0 <= LF && z1 >= N && z0 <= Z && touches(pos, o, struct);
  }, isStruct);
  if (split !== soup) {
    soup = split;
    pos = soup.pos;
    col = soup.col;
    T = pos.length / 9;
    remove = new Uint8Array(T);
  }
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
          steep.push(f);
          j.push(...jt);
        }
        continue;
      }
    }
    let hit = touches(pos, Y, ht);
    if (hit) {
      remove[f] = 1;
      V.push(f);
    }
  }
  if (!V.length && !j.length && !steep.length) {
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
  // 奥行きの格子の線：始点側は 0 から、終点側は L から 2 m ごと（どちらの坑門の壁も格子の線にのせる）。端数は真ん中のマスで吸収する
  let sLines = [];
  {
    let mid = Math.floor(L / 2 / cell) * cell;
    let first = L - Math.floor((L - mid) / cell) * cell;
    for (let q = Math.floor((s.sMin - 160) / cell) * cell; q < first - 0.4; q += cell) {
      sLines.push(q);
    }
    for (let k = 0; first + k * cell < s.sMax + 160; k++) {
      sLines.push(first + k * cell);
    }
  }
  let sCell = q => {
    let a = 0;
    let b = sLines.length - 1;
    while (b - a > 1) {
      let m = a + b >> 1;
      if (sLines[m] <= q) {
        a = m;
      } else {
        b = m;
      }
    }
    return a;
  };
  // 外した三角形を細かく塗りつぶして、かかる格子を全部拾う（細長い三角形でも穴が開かないように）
  let cells = new Map();
  for (let [t, isSteep] of [...V.map(t => [t, false]), ...steep.map(t => [t, true])]) {
    let Y = t * 9;
    let len = Math.max(Math.hypot(pos[Y + 3] - pos[Y], pos[Y + 5] - pos[Y + 2]), Math.hypot(pos[Y + 6] - pos[Y], pos[Y + 8] - pos[Y + 2]), Math.hypot(pos[Y + 6] - pos[Y + 3], pos[Y + 8] - pos[Y + 5]));
    let m = Math.max(1, Math.ceil(len / 0.5));
    for (let i = 0; i <= m; i++) {
      for (let j = 0; j <= m - i; j++) {
        let a = i / m;
        let b = j / m;
        let c = 1 - a - b;
        let u = s.toSV(pos[Y] * a + pos[Y + 3] * b + pos[Y + 6] * c, pos[Y + 2] * a + pos[Y + 5] * b + pos[Y + 8] * c);
        if (!u || isSteep && Math.abs((Math.floor(u.v / cell) + 0.5) * cell) > F) {
          continue;
        }
        let key = sCell(u.s) + "," + Math.floor(u.v / cell);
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
      ot = Math.min(Ct, chanCap(Math.abs(q) < 0.000001 ? -0.001 : Math.abs(q - L) < 0.000001 ? L + 0.001 : q, Y));
    } else {
      let J = z(q, Y, Ct);
      ot = J === null ? Ct : J;
    }
    return [At, ot, Mt];
  };
  let seeds = [];
  for (let [key, t] of cells) {
    let [iu, iv] = key.split(",").map(Number);
    let Mt = sLines[iu];
    let u = iv * cell;
    let ot = sLines[iu + 1];
    let J = u + cell;
    let chan = inChan((Mt + ot) / 2, u + cell / 2);
    let c = [col[t * 9], col[t * 9 + 1], col[t * 9 + 2]];
    if (!chan && isStruct(c)) {
      c = earth;
    }
    let p = seed(Mt, u, chan);
    let zt = seed(ot, u, chan);
    let Yt = seed(ot, J, chan);
    let Jt = seed(Mt, J, chan);
    // 対角線は、マスの真ん中の本当の高さに近くなるほうを選ぶ（向きを固定すると、斜めの法面がギザギザに見える）
    let mid = seed((Mt + ot) / 2, u + cell / 2, chan)[1];
    if (Math.abs((p[1] + Yt[1]) / 2 - mid) <= Math.abs((zt[1] + Jt[1]) / 2 - mid)) {
      out.tri(p, zt, Yt, c, c, c);
      out.tri(p, Yt, Jt, c, c, c);
    } else {
      out.tri(p, zt, Jt, c, c, c);
      out.tri(zt, Yt, Jt, c, c, c);
    }
    if (!chan) {
      seeds.push({
        p,
        c
      });
    }
  }
  for (let [x, z] of cells) {
    let [ht, At] = x.split(",").map(Number);
    let Mt = sLines[ht];
    let Mt2 = sLines[ht + 1];
    let Ct = At * cell;
    if (inChan((Mt + Mt2) / 2, Ct + cell / 2)) {
      for (let [x, chan] of [[Ct + cell, 1], [Ct, -1]]) {
        if (Math.abs(Math.abs(x) - F) > 0.000001 || Math.sign(x) !== chan) {
          continue;
        }
        let ct = seed(Mt, x, true);
        let vt = seed(Mt2, x, true);
        let Nt = seed(Mt, x, false);
        let zt = seed(Mt2, x, false);
        if (Math.max(Nt[1] - ct[1], zt[1] - vt[1]) < 0.01) {
          continue;
        }
        let Yt = x + chan * 0.25;
        let [Jt, ae] = s.world(Mt, Yt);
        let [rt, Vt] = s.world(Mt2, Yt);
        let Et = [Jt, Math.min(ct[1], Nt[1]) - 0.05, ae];
        let Pt = [rt, Math.min(vt[1], zt[1]) - 0.05, Vt];
        let Ht = [rt, Math.max(vt[1], zt[1]), Vt];
        let jt = [Jt, Math.max(ct[1], Nt[1]), ae];
        let Ft = s.at((Mt + Mt2) / 2);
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
  //   離れた点どうしをつなぐと、細い三角形がトンネルの中を横切って見えるので、いちばん近い組を選ぶ
  if (seeds.length) {
    let best = null;
    let bd = Infinity;
    for (let t of [...V, ...steep]) {
      for (let k = 0; k < 3; k++) {
        let o = t * 9 + k * 3;
        if (!keptKeys.has(vkey(pos[o], pos[o + 1], pos[o + 2]))) {
          continue;
        }
        for (let sd of seeds) {
          let dd = (sd.p[0] - pos[o]) ** 2 + (sd.p[1] - pos[o + 1]) ** 2 + (sd.p[2] - pos[o + 2]) ** 2;
          if (dd < bd) {
            bd = dd;
            best = {
              sd,
              a: [pos[o], pos[o + 1], pos[o + 2]]
            };
          }
        }
      }
    }
    if (best) {
      let { sd, a } = best;
      out.tri(sd.p, a, [a[0] + 0.002, a[1], a[2] + 0.002], sd.c, sd.c, sd.c);
    }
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

export { TUNNEL, TUNNEL_APP, TUNNEL_COLS, carveSpecs, joinTunnel, portalDims, removeTunnelGeom, tunnelDims, tunnelFrame, tunnelMesh };
