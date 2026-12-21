
const REAL_DEFAULT = {
  cell: 20,
  exag: 2,
  landBase: 3,
  seaDepth: 30,
  shelf: 600,
  zoom: 10
};
const lon2px = (lon, z) => (lon + 180) / 360 * 256 * 2 ** z;
const lat2px = (lat, z) => {
  let r = lat * Math.PI / 180;
  return (1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2 * 256 * 2 ** z;
};
// 範囲（lon/lat）：西・東・南・北。北は、タイルの縦横比と横の縮尺から決める（歪まないように）
function realRegion(p) {
  let nx = p.X1 - p.X0 + 1;
  let ny = p.Y1 - p.Y0 + 1;
  if (p.rot != null) {
    let kmPerTile = p.kmPerTile;
    let d = p.rot * Math.PI / 180;
    let p2 = Math.cos(d);
    let g = Math.sin(d);
    let m = Math.cos((p.latRef ?? 35) * Math.PI / 180) * 111.32;
    let x = 110.9;
    let toLL = (E, R) => {
      let C = E / 1000 * kmPerTile;
      let P = R / 1000 * kmPerTile;
      return [p.oLon + (C * p2 - P * g) / m, p.oLat + (C * g + P * p2) / x];
    };
    let fromLL = (E, R) => {
      let C = (E - p.oLon) * m;
      let P = (R - p.oLat) * x;
      return [(C * p2 + P * g) / kmPerTile * 1000, (-C * g + P * p2) / kmPerTile * 1000];
    };
    let M = [toLL(0, 0), toLL(nx * 1000, 0), toLL(0, ny * 1000), toLL(nx * 1000, ny * 1000)];
    let west = Math.min(...M.map(E => E[0]));
    let east = Math.max(...M.map(E => E[0]));
    let south = Math.min(...M.map(E => E[1]));
    let north = Math.max(...M.map(E => E[1]));
    return {
      ...p,
      west,
      east,
      south,
      north,
      nx,
      ny,
      kmPerTile,
      scale: kmPerTile,
      toLL,
      fromLL,
      dirToFrame: (E, R) => [E * p2 + R * g, -E * g + R * p2]
    };
  }
  let latc = p.south + 0.75;
  let kmLon = Math.cos(latc * Math.PI / 180) * 111.32;
  let widthKm = (p.east - p.west) * kmLon;
  let kmPerTile = widthKm / nx;
  let north = p.south + kmPerTile * ny / 110.9;
  // 中央の緯度で取り直す
  let kmLon2 = Math.cos((p.south + north) / 2 * Math.PI / 180) * 111.32;
  let kmPerTile2 = (p.east - p.west) * kmLon2 / nx;
  north = p.south + kmPerTile2 * ny / 110.9;
  // 1 タイル（1 km）＝ kmPerTile km
  return {
    ...p,
    north,
    nx,
    ny,
    kmPerTile: kmPerTile2,
    scale: kmPerTile2,
    toLL: (u, d) => [p.west + u / (nx * 1000) * (p.east - p.west), p.south + d / (ny * 1000) * (north - p.south)],
    fromLL: (u, d) => [(u - p.west) / (p.east - p.west) * nx * 1000, (d - p.south) / (north - p.south) * ny * 1000],
    dirToFrame: (u, d) => [u, d]
  };
}

// 標高タイルを読み込み、lon/lat → 標高（m、海は null）を返す関数を作る
async function loadDem(R, z, onProgress = () => {}) {
  let px0 = Math.floor(lon2px(R.west, z));
  let px1 = Math.ceil(lon2px(R.east, z));
  let py0 = Math.floor(lat2px(R.north, z));
  let py1 = Math.ceil(lat2px(R.south, z));
  let tx0 = Math.floor(px0 / 256);
  let tx1 = Math.floor(px1 / 256);
  let ty0 = Math.floor(py0 / 256);
  let ty1 = Math.floor(py1 / 256);
  let W = (tx1 - tx0 + 1) * 256;
  let H = (ty1 - ty0 + 1) * 256;
  let data = new Float32Array(W * H).fill(NaN);
  let jobs = [];
  for (let ty = ty0; ty <= ty1; ty++) {
    for (let tx = tx0; tx <= tx1; tx++) {
      jobs.push([tx, ty]);
    }
  }
  let done = 0;
  let missing = 0;
  let ctx = (typeof OffscreenCanvas !== "undefined" ? new OffscreenCanvas(256, 256) : Object.assign(document.createElement("canvas"), {
    width: 256,
    height: 256
  })).getContext("2d", {
    willReadFrequently: true
  });
  let one = async ([tx, ty]) => {
    let img = null;
    for (let tr = 0; tr < 3 && !img; tr++) {
      try {
        let r = await fetch(`https://cyberjapandata.gsi.go.jp/xyz/dem_png/${z}/${tx}/${ty}.png`);
        if (r.status === 404) {
          break;
        }
        if (!r.ok) {
          throw new Error("HTTP " + r.status);
        }
        img = await createImageBitmap(await r.blob());
      } catch (e) {
        if (tr === 2) {
          throw e;
        }
        await new Promise(s => setTimeout(s, 500));
      }
    }
    // 海だけのタイルは無い（404）
    if (!img) {
      missing++;
      return;
    }
    ctx.clearRect(0, 0, 256, 256);
    ctx.drawImage(img, 0, 0);
    let d = ctx.getImageData(0, 0, 256, 256).data;
    let ox = (tx - tx0) * 256;
    let oy = (ty - ty0) * 256;
    for (let j = 0; j < 256; j++) {
      for (let i = 0; i < 256; i++) {
        let k = (j * 256 + i) * 4;
        let v = d[k] * 65536 + d[k + 1] * 256 + d[k + 2];
        data[(oy + j) * W + ox + i] = v === 8388608 ? NaN : v < 8388608 ? v * 0.01 : (v - 16777216) * 0.01;
      }
    }
  };
  // 6 本ずつ並べて取る
  for (let i = 0; i < jobs.length; i += 6) {
    await Promise.all(jobs.slice(i, i + 6).map(one));
    done = Math.min(jobs.length, i + 6);
    onProgress(done, jobs.length);
  }
  let at = (x, y) => x < 0 || y < 0 || x >= W || y >= H ? NaN : data[y * W + x];
  // 双一次補間（海の画素が混じるときは、陸の画素だけで。全部海なら null）
  return {
    tiles: jobs.length,
    missing,
    height(lon, lat) {
      let fx = lon2px(lon, z) - tx0 * 256 - 0.5;
      let fy = lat2px(lat, z) - ty0 * 256 - 0.5;
      let x = Math.floor(fx);
      let y = Math.floor(fy);
      let u = fx - x;
      let v = fy - y;
      let q = [[at(x, y), (1 - u) * (1 - v)], [at(x + 1, y), u * (1 - v)], [at(x, y + 1), (1 - u) * v], [at(x + 1, y + 1), u * v]];
      let s = 0;
      let w = 0;
      let sea = 0;
      for (let [h, k] of q) {
        if (Number.isNaN(h)) {
          sea += k;
        } else {
          s += h * k;
          w += k;
        }
      }
      if (sea > 0.5 || w === 0) {
        return null;
      } else {
        return s / w;
      }
    }
  };
}

// 全体の高さの格子（cell m ごと）を作る。陸＝ landBase＋標高×縦の倍率／縮尺、海＝海岸からの距離で深く
function buildHeightField(R, dem, opt) {
  let c = opt.cell;
  let NX = R.nx * 1000 / c + 1;
  let NY = R.ny * 1000 / c + 1;
  let raw = new Float32Array(NX * NY);
  let land = new Uint8Array(NX * NY);
  for (let j = 0; j < NY; j++) {
    for (let i = 0; i < NX; i++) {
      let [lon, lat] = R.toLL(i * c, j * c);
      let h = dem.height(lon, lat);
      if (h === null || h < -50) {
        raw[j * NX + i] = 0;
        land[j * NX + i] = 0;
      } else {
        raw[j * NX + i] = Math.max(0, h);
        land[j * NX + i] = 1;
      }
    }
  }
  // 海岸までの距離（m）：陸は海まで、海は陸まで。チャンファー距離（2 回なめる）
  let dist = new Float32Array(NX * NY).fill(1000000000);
  for (let k = 0; k < NX * NY; k++) {
    let i = k % NX;
    let j = (k - i) / NX;
    let me = land[k];
    if (i > 0 && land[k - 1] !== me || i < NX - 1 && land[k + 1] !== me || j > 0 && land[k - NX] !== me || j < NY - 1 && land[k + NX] !== me) {
      dist[k] = c / 2;
    }
  }
  let d1 = c;
  let d2 = c * Math.SQRT2;
  for (let j = 0; j < NY; j++) {
    for (let i = 0; i < NX; i++) {
      let k = j * NX + i;
      let v = dist[k];
      if (i > 0) {
        v = Math.min(v, dist[k - 1] + d1);
      }
      if (j > 0) {
        v = Math.min(v, dist[k - NX] + d1);
        if (i > 0) {
          v = Math.min(v, dist[k - NX - 1] + d2);
        }
        if (i < NX - 1) {
          v = Math.min(v, dist[k - NX + 1] + d2);
        }
      }
      dist[k] = v;
    }
  }
  for (let j = NY - 1; j >= 0; j--) {
    for (let i = NX - 1; i >= 0; i--) {
      let k = j * NX + i;
      let v = dist[k];
      if (i < NX - 1) {
        v = Math.min(v, dist[k + 1] + d1);
      }
      if (j < NY - 1) {
        v = Math.min(v, dist[k + NX] + d1);
        if (i < NX - 1) {
          v = Math.min(v, dist[k + NX + 1] + d2);
        }
        if (i > 0) {
          v = Math.min(v, dist[k + NX - 1] + d2);
        }
      }
      dist[k] = v;
    }
  }
  // 実際の 1 m → ゲームの m（横の縮尺 1/kmPerTile に、縦の倍率をかける）
  let k = opt.exag / R.kmPerTile;
  let H = new Float32Array(NX * NY);
  for (let q = 0; q < NX * NY; q++) {
    if (land[q]) {
      H[q] = opt.landBase * Math.min(1, 0.25 + dist[q] / 40) + raw[q] * k;
    } else {
      H[q] = -(1.5 + (opt.seaDepth - 1.5) * Math.min(1, dist[q] / opt.shelf));
    }
  }
  let exists = opt.exists || (() => true);
  let p = b => b * b * (3 - b * 2);
  let edgeSea = opt.edgeSea ?? 200;
  let edgeFade = opt.edgeFade ?? 350;
  let x = 900;
  let edgeWiggle = opt.edgeWiggle ?? 120;
  let edgeRound = opt.edgeRound ?? 500;
  let M = new Float32Array(NX * NY);
  for (let b = 0; b < NY; b++) {
    for (let E = 0; E < NX; E++) {
      let R2 = E * c;
      let C = b * c;
      let P = Math.min(R.nx - 1, Math.floor(R2 / 1000));
      let I = Math.min(R.ny - 1, Math.floor(C / 1000));
      let z = 1000000000;
      for (let L = -1; L <= 1; L++) {
        for (let k = -1; k <= 1; k++) {
          let N = P + k;
          let Z = I + L;
          if (!(N < 0) && !(Z < 0) && !(N >= R.nx) && !(Z >= R.ny) && !!exists(R.X0 + N, R.Y0 + Z)) {
            continue;
          }
          let U = Math.max(N * 1000 - R2, 0, R2 - (N + 1) * 1000);
          let X = Math.max(Z * 1000 - C, 0, C - (Z + 1) * 1000);
          z = Math.min(z, Math.hypot(U, X));
        }
      }
      M[b * NX + E] = z;
    }
  }
  let v = new Float32Array(NX * NY).fill(1000000000);
  for (let b = 0; b < NX * NY; b++) {
    if (M[b] >= edgeRound) {
      v[b] = 0;
    }
  }
  let w = c;
  let S = c * Math.SQRT2;
  for (let b = 0; b < NY; b++) {
    for (let E = 0; E < NX; E++) {
      let R = b * NX + E;
      let C = v[R];
      if (E > 0) {
        C = Math.min(C, v[R - 1] + w);
      }
      if (b > 0) {
        C = Math.min(C, v[R - NX] + w);
        if (E > 0) {
          C = Math.min(C, v[R - NX - 1] + S);
        }
        if (E < NX - 1) {
          C = Math.min(C, v[R - NX + 1] + S);
        }
      }
      v[R] = C;
    }
  }
  for (let b = NY - 1; b >= 0; b--) {
    for (let E = NX - 1; E >= 0; E--) {
      let R = b * NX + E;
      let C = v[R];
      if (E < NX - 1) {
        C = Math.min(C, v[R + 1] + w);
      }
      if (b < NY - 1) {
        C = Math.min(C, v[R + NX] + w);
        if (E < NX - 1) {
          C = Math.min(C, v[R + NX + 1] + S);
        }
        if (E > 0) {
          C = Math.min(C, v[R + NX - 1] + S);
        }
      }
      v[R] = C;
    }
  }
  let A = (b, E) => edgeWiggle * (Math.sin(b * 0.0041 + 1.3) * 0.6 * Math.sin(E * 0.0037 + 0.7) + Math.sin((b + E * 0.6) * 0.0063 + 2.1) * 0.4);
  for (let b = 0; b < NY; b++) {
    for (let E = 0; E < NX; E++) {
      let R = b * NX + E;
      let C = M[R];
      if (C >= x + edgeSea + edgeWiggle + edgeRound) {
        continue;
      }
      let P = E * c;
      let I = b * c;
      let z = C < edgeRound ? edgeRound - v[R] : C;
      let L = H[R];
      let k = Math.max(0, 1 - Math.abs(z - edgeSea) / 400) * Math.min(1, Math.max(0, C) / 150);
      let N = Math.max(0, z + A(P, I) * k);
      if (N < edgeSea) {
        let X = -opt.seaDepth + (opt.seaDepth - 1.5) * p(N / edgeSea);
        H[R] = Math.min(L, X);
        if (H[R] <= 0) {
          land[R] = 0;
        }
        continue;
      }
      if (!land[R]) {
        H[R] = Math.min(L, -1.5);
        continue;
      }
      let Z = Math.min(x, edgeFade + Math.max(0, L) * 1.6);
      let O = (N - edgeSea) / Z;
      if (O >= 1) {
        continue;
      }
      let U = 0.8;
      H[R] = U + (L - U) * p(O);
      if (O < 0.12) {
        raw[R] = Math.min(raw[R], 3);
      }
    }
  }
  return {
    NX,
    NY,
    cell: c,
    H,
    raw,
    land,
    k
  };
}

// タイル 1 枚の地形の三角形（タイルの座標：中心が原点）。gx, gy：範囲の中のタイルの位置（0 始まり、西・南から）
const COLS = {
  sea: [150, 140, 112],
  beach: [196, 182, 140],
  grass: [98, 120, 66],
  field: [118, 128, 76],
  forest: [62, 86, 50],
  rock: [112, 106, 94],
  snow: [236, 238, 240]
};
function tileSoup(F, gx, gy, opt = {}) {
  let c = F.cell;
  let n = 1000 / c;
  let i0 = gx * n;
  let j0 = gy * n;
  let pos = [];
  let col = [];
  let nor = [];
  let P = (a, b) => {
    let i = i0 + a;
    let j = j0 + b;
    let q = j * F.NX + i;
    return [-500 + a * c, F.H[q], -500 + b * c, q];
  };
  let colorOf = (A, B, C) => {
    let q = [A[3], B[3], C[3]];
    let landN = q.filter(x => F.land[x]).length;
    let raw = (F.raw[q[0]] + F.raw[q[1]] + F.raw[q[2]]) / 3;
    if (landN === 0) {
      return COLS.sea;
    }
    // おおよその傾き
    let hy = Math.max(A[1], B[1], C[1]) - Math.min(A[1], B[1], C[1]);
    let slope = hy / c;
    if (landN < 3 || Math.min(A[1], B[1], C[1]) < 1.2) {
      return COLS.beach;
    } else if (raw > 3000) {
      return COLS.snow;
    } else if (slope > 0.9 || raw > 2400) {
      return COLS.rock;
    } else if (raw < 25) {
      return COLS.field;
    } else if (raw < 120 && slope < 0.25) {
      return COLS.grass;
    } else {
      return COLS.forest;
    }
  };
  let tri = (A, B, C) => {
    let u = [B[0] - A[0], B[1] - A[1], B[2] - A[2]];
    let v = [C[0] - A[0], C[1] - A[1], C[2] - A[2]];
    let N = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
    let l = Math.hypot(...N) || 1;
    N = N.map(x => x / l);
    // 上向き
    let t = [A, B, C];
    if (N[1] < 0) {
      t = [A, C, B];
      N = N.map(x => -x);
    }
    // 左手系：表は cross(u,v) が法線と逆向き（road.js と同じ並び）→ 上向きの面は逆順に
    t = [t[0], t[2], t[1]];
    let cl = colorOf(A, B, C);
    for (let p of t) {
      pos.push(p[0], p[1], p[2]);
      col.push(...cl);
      nor.push(...N);
    }
  };
  for (let b = 0; b < n; b++) {
    for (let a = 0; a < n; a++) {
      let p00 = P(a, b);
      let p10 = P(a + 1, b);
      let p01 = P(a, b + 1);
      let p11 = P(a + 1, b + 1);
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
    pos: new Float32Array(pos),
    col: new Uint8Array(col),
    nor: new Float32Array(nor)
  };
}

// 範囲の外の砂漠のタイル：平らな海底
function seaSoup(depth = 30, cell = 100) {
  let pos = [];
  let col = [];
  let nor = [];
  let n = 1000 / cell;
  for (let b = 0; b < n; b++) {
    for (let a = 0; a < n; a++) {
      let x0 = -500 + a * cell;
      let z0 = -500 + b * cell;
      let x1 = x0 + cell;
      let z1 = z0 + cell;
      for (let t of [[[x0, z0], [x1, z1], [x1, z0]], [[x0, z0], [x0, z1], [x1, z1]]]) {
        for (let [x, z] of t) {
          pos.push(x, -depth, z);
          col.push(...COLS.sea);
          nor.push(0, 1, 0);
        }
      }
    }
  }
  return {
    pos: new Float32Array(pos),
    col: new Uint8Array(col),
    nor: new Float32Array(nor)
  };
}

function realTileXml(name) {
  return `<?xml version="1.0" encoding="UTF-8"?>
<definition is_island="true" tile_type="2">
	<meshes>
		<mesh id="mesh0" file_name="meshes/sw_real/${name}.mesh">
			<transform/>
		</mesh>
	</meshes>
	<physics_objects/>
	<physics_meshes>
		<physics_mesh id="physics_mesh0" file_name="meshes/sw_real/${name}.phys">
			<transform/>
		</physics_mesh>
	</physics_meshes>
	<physics_dynamics/>
	<lights_omni/>
	<lights_spot/>
	<lights_tube/>
	<screens/>
	<edit_areas/>
	<interactables/>
	<door_logic_nodes/>
	<light_logic_nodes/>
	<rotation_logic_nodes/>
	<hangar_door_logic_nodes/>
	<audio_logic_nodes/>
	<tile_markers/>
	<mission_zones/>
	<dynamic_markers/>
	<ladders/>
	<perches/>
	<fires/>
	<train_tracks/>
	<volcano_markers/>
	<mineral_rocks/>
</definition>
`;
}

// 縮小図（確認用）：高さを色で
function previewImage(F, R) {
  let s = Math.max(1, Math.round(F.NX / 1080));
  let W = Math.floor(F.NX / s);
  let Hh = Math.floor(F.NY / s);
  let img = new ImageData(W, Hh);
  for (let y = 0; y < Hh; y++) {
    for (let x = 0; x < W; x++) {
      let q = (F.NY - 1 - y * s) * F.NX + x * s;
      let o = (y * W + x) * 4;
      let h = F.raw[q];
      let c;
      if (F.apMask && F.apMask[q]) {
        c = [230, 60, 40];
      } else if (F.land[q]) {
        if (h > 3000) {
          c = [240, 240, 240];
        } else if (h > 1500) {
          c = [140, 120, 100];
        } else if (h > 400) {
          c = [70, 100, 60];
        } else if (h > 50) {
          c = [110, 140, 80];
        } else {
          c = [150, 170, 100];
        }
      } else {
        c = [40, 70, 120];
      }
      img.data[o] = c[0];
      img.data[o + 1] = c[1];
      img.data[o + 2] = c[2];
      img.data[o + 3] = 255;
    }
  }
  // タイルの境目
  let gx = Math.max(1, Math.round(W / 450));
  let o = o => {
    img.data[o] = img.data[o] * 0.6 + 80;
    img.data[o + 1] *= 0.6;
    img.data[o + 2] *= 0.6;
  };
  for (let gy = 0; gy <= R.nx; gy++) {
    let c = Math.round(gy * 1000 / F.cell / s);
    for (let x = Math.max(0, c - (gx >> 1)); x < Math.min(W, c - (gx >> 1) + gx); x++) {
      for (let f = 0; f < Hh; f++) {
        o((f * W + x) * 4);
      }
    }
  }
  for (let l = 0; l <= R.ny; l++) {
    let c = Math.round(Hh - 1 - l * 1000 / F.cell / s);
    for (let h = Math.max(0, c - (gx >> 1)); h < Math.min(Hh, c - (gx >> 1) + gx); h++) {
      for (let f = 0; f < W; f++) {
        o((h * W + f) * 4);
      }
    }
  }
  return img;
}

const real_Xu = "arid_island_19_11";
const real_i_ = {
  "mainland_runway.mesh": [0, 275.2, -581.8, 581.8],
  "ultimate_base_hangar.mesh": [-66.4, -8.7, 115, 173.2]
};
const seen = new Set(["train_tracks"]);
const real_OD = ["00", "01", "02", "03", "10", "11", "12", "13", "20", "21", "22", "23", "30", "31", "32", "33"];
function real_oS(n) {
  let t = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  for (let [, e, i] of (n || "").matchAll(/\b(\d\d)="([^"]*)"/g)) {
    t[+e[0] * 4 + +e[1]] = parseFloat(i);
  }
  return t;
}

function real_UD(n) {
  let t = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  let e = "";
  real_OD.forEach((i, s) => {
    if (Math.abs(n[s] - t[s]) > 1e-7) {
      e += ` ${i}="${+n[s].toFixed(6)}"`;
    }
  });
  return `<transform${e}/>`;
}

const real_Su = (n, t) => {
  let e = new Array(16).fill(0);
  for (let i = 0; i < 4; i++) {
    for (let s = 0; s < 4; s++) {
      let r = 0;
      for (let o = 0; o < 4; o++) {
        r += n[o * 4 + s] * t[i * 4 + o];
      }
      e[i * 4 + s] = r;
    }
  }
  return e;
};
const real_Bo = (n, t, e, i) => [n[0] * t + n[4] * e + n[8] * i + n[12], n[1] * t + n[5] * e + n[9] * i + n[13], n[2] * t + n[6] * e + n[10] * i + n[14]];
function real_aS(n) {
  if (!/mainland_runway\.mesh/.test(n)) {
    throw new Error("空港の元のタイル（" + real_Xu + "）に滑走路が見つかりません");
  }
  let t = (n.match(/<definition\b([^>]*)>/) || [, ""])[1];
  let items = [];
  let boxes = [];
  let pts = [];
  let r = null;
  for (let f of n.matchAll(/\n\t<(\w+)>([\s\S]*?)\n\t<\/\1>/g)) {
    let sec = f[1];
    if (!seen.has(sec)) {
      for (let d of f[2].matchAll(/\n\t\t<(\w+)\b[^>]*?(?:\/>|>[\s\S]*?\n\t\t<\/\1>)/g)) {
        let xml = d[0].trim();
        let g = (xml.match(/file_name="([^"]*)"/) || [])[1] || "";
        if (/^meshes\/arid_mainland\/arid_island_/.test(g)) {
          continue;
        }
        items.push({
          sec,
          xml
        });
        let m = xml.match(/<transform\b([^>]*?)\/?>/);
        if (!m) {
          continue;
        }
        let E = real_oS(m[1]);
        let y = g.split("/").pop();
        if (sec === "meshes" && real_i_[y]) {
          boxes.push({
            E,
            b: real_i_[y]
          });
          if (y === "mainland_runway.mesh") {
            r = E;
          }
        } else {
          pts.push(real_Bo(E, 0, 0, 0));
        }
      }
    }
  }
  if (!r) {
    throw new Error("滑走路のメッシュが読めません");
  }
  let o = real_i_["mainland_runway.mesh"];
  let pivot = real_Bo(r, (o[0] + o[1]) / 2, 0, 0);
  let l = real_Bo(r, 0, 0, 1);
  let axis = [l[0] - r[12], l[2] - r[14]];
  let h = f => (t.match(new RegExp(`\\b${f}="([^"]*)"`)) || [])[1];
  return {
    items,
    boxes,
    pts,
    pivot,
    axis,
    purchasable: h("is_purchasable"),
    cost: h("purchase_cost")
  };
}

function real_lS(n, t, e) {
  let i = n.apAdj && n.apAdj[e.key] || {};
  let [s, r] = n.fromLL(e.lon, e.lat);
  s += i.dW || 0;
  r += i.dN || 0;
  let o = e.hdg * Math.PI / 180;
  let a = n.dirToFrame(Math.sin(o), Math.cos(o));
  if (i.dRot) {
    let v = i.dRot * Math.PI / 180;
    a = [a[0] * Math.cos(v) - a[1] * Math.sin(v), a[0] * Math.sin(v) + a[1] * Math.cos(v)];
  }
  let l = Math.atan2(a[1], a[0]) - Math.atan2(t.axis[1], t.axis[0]);
  let c = Math.cos(l);
  let h = Math.sin(l);
  let f = [c, 0, h, 0, 0, 1, 0, 0, -h, 0, c, 0, 0, 0, 0, 1];
  let u = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -t.pivot[0], -t.pivot[1], -t.pivot[2], 1];
  let M = real_Su(f, u);
  let p = Infinity;
  let g = -Infinity;
  let m = Infinity;
  let x = -Infinity;
  for (let {
    E,
    b
  } of t.boxes) {
    let S = real_Su(M, E);
    for (let [A, b2] of [[b[0], b[2]], [b[1], b[2]], [b[0], b[3]], [b[1], b[3]]]) {
      let E = real_Bo(S, A, 0, b2);
      p = Math.min(p, E[0]);
      g = Math.max(g, E[0]);
      m = Math.min(m, E[2]);
      x = Math.max(x, E[2]);
    }
  }
  let y = 450;
  let W = Math.min(Math.max(s, y - p), n.nx * 1000 - y - g);
  let N = Math.min(Math.max(r, y - m), n.ny * 1000 - y - x);
  return {
    ...e,
    W,
    N,
    M,
    shifted: Math.round(Math.hypot(W - s, N - r))
  };
}

function real_cS(n, t, e, i, s) {
  let cell = n.cell;
  let o = 12;
  let a = 260;
  let l = [];
  for (let {
    E,
    b
  } of e.boxes) {
    let w = real_Su(i.M, E);
    let S = real_Bo(w, (b[0] + b[1]) / 2, 0, (b[2] + b[3]) / 2);
    let A = real_Bo(w, 1, 0, 0);
    let b2 = real_Bo(w, 0, 0, 1);
    let u = [A[0] - w[12], A[2] - w[14]];
    let v = [b2[0] - w[12], b2[2] - w[14]];
    l.push({
      cx: i.W + S[0],
      cz: i.N + S[2],
      u,
      v,
      hu: (b[1] - b[0]) / 2,
      hv: (b[3] - b[2]) / 2
    });
  }
  for (let M of e.pts) {
    let v = real_Bo(i.M, M[0], M[1], M[2]);
    l.push({
      cx: i.W + v[0],
      cz: i.N + v[2],
      r: 18
    });
  }
  let c = (M, v) => {
    let w = Infinity;
    for (let S of l) {
      let A = M - S.cx;
      let b = v - S.cz;
      if (S.r) {
        w = Math.min(w, Math.max(0, Math.hypot(A, b) - S.r));
      } else {
        let E = Math.abs(A * S.u[0] + b * S.u[1]) - S.hu;
        let R = Math.abs(A * S.v[0] + b * S.v[1]) - S.hv;
        w = Math.min(w, Math.hypot(Math.max(E, 0), Math.max(R, 0)));
      }
    }
    return w;
  };
  let h = 900 + o + a;
  let f = Math.max(0, Math.floor((i.W - h) / cell));
  let u = Math.min(n.NX - 1, Math.ceil((i.W + h) / cell));
  let d = Math.max(0, Math.floor((i.N - h) / cell));
  let p = Math.min(n.NY - 1, Math.ceil((i.N + h) / cell));
  let g = [];
  let byKey = new Map();
  for (let M = d; M <= p; M++) {
    for (let v = f; v <= u; v++) {
      let w = c(v * cell, M * cell);
      if (w < o + a) {
        byKey.set(M * n.NX + v, w);
      }
      if (w <= o) {
        g.push(n.H[M * n.NX + v]);
      }
    }
  }
  g.sort((M, v) => M - v);
  let x = Math.max(s.landBase + 1, g.length ? g[g.length >> 1] : 0);
  n.apMask ||= new Uint8Array(n.NX * n.NY);
  let y = M => M * M * (3 - M * 2);
  let _ = x - 0.1;
  for (let [M, v] of byKey) {
    if (v <= o) {
      n.H[M] = _;
      n.apMask[M] = 1;
    } else {
      let w = y((v - o) / a);
      n.H[M] = _ + (n.H[M] - _) * w;
    }
    if (n.H[M] > 0.3 && !n.land[M]) {
      n.land[M] = 1;
      n.raw[M] = 10;
    }
    if (v <= o) {
      n.raw[M] = Math.min(n.raw[M], 20);
    }
  }
  return x;
}

function real_hS(n, t, e, i, s, r, o = "") {
  let a = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, e.W - s, i, e.N - r, 1];
  let l = real_Su(a, e.M);
  let c = {};
  for (let {
    sec,
    xml
  } of t.items) {
    let d = xml.replace(/<transform\b([^>]*?)\/>|<transform\b([^>]*?)>\s*<\/transform>/g, (p, g, m) => real_UD(real_Su(l, real_oS(g || m))));
    if (o) {
      d = d.replace(/\b(id|parent_id|target_object_id|logic_id|[\w]*_id)="([^"]+)"/g, (p, g, m) => `${g}="${m}${o}"`);
    }
    (c[sec] = c[sec] || []).push("\t\t" + d);
  }
  let h = n;
  for (let [f, u] of Object.entries(c)) {
    let d = u.join(`
`);
    if (new RegExp(`<${f}/>`).test(h)) {
      h = h.replace(`<${f}/>`, `<${f}>
${d}
	</${f}>`);
    } else if (new RegExp(`</${f}>`).test(h)) {
      h = h.replace(`	</${f}>`, `${d}
	</${f}>`);
    } else {
      h = h.replace("</definition>", `	<${f}>
${d}
	</${f}>
</definition>`);
    }
  }
  if (t.purchasable === "true" && !/is_purchasable=/.test(h)) {
    h = h.replace(/<definition\b/, `<definition is_purchasable="true"${t.cost ? ` purchase_cost="${t.cost}"` : ""}`);
  }
  return h;
}
export { REAL_DEFAULT, buildHeightField, loadDem, previewImage, realRegion, realTileXml, real_Xu, real_aS, real_cS, real_hS, real_lS, seaSoup, tileSoup };
