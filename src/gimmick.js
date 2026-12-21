
// XML の id は「swe番号_役割」：_door（動くメッシュ）_phys _logic _closed _open _interact _light _multi
// 行列は three.js と同じ列優先の 16 要素（XML の属性 rc = te[r*4+c]。スタンプと同じ扱い）
// 仕掛け（ドア・シャッター・照明・スイッチ）を、タイル XML の要素に書き出す・読み戻す
const DOOR_MESHES = [["meshes/door_plain_handle.mesh", "室内ドア（取っ手）", "meshes/door_hospital_phys.phys"], ["meshes/door_exterior.mesh", "玄関ドア", "meshes/door_hospital_phys.phys"], ["meshes/door_cottages.mesh", "コテージのドア", "meshes/door_hospital_phys.phys"], ["meshes/door_cottage_boathouse.mesh", "ボートハウスのドア", "meshes/door_cottage_boathouse_phys.phys"], ["meshes/door_hospital.mesh", "病院のドア", "meshes/door_hospital_phys.phys"], ["meshes/door_research_base.mesh", "研究所のドア", "meshes/door_hospital_phys.phys"], ["meshes/door_research_base_mirrored.mesh", "研究所のドア（左右反転）", "meshes/door_research_base_mirrored_phys.phys"], ["meshes/door_church.mesh", "教会の扉", "meshes/door_church_phys.phys"], ["meshes/door_control_tower.mesh", "管制塔のドア", "meshes/door_control_tower_phys.phys"], ["meshes/door_oil_rig.mesh", "ガラスドア（石油リグ）", "meshes/door_glass_hospital_phys.phys"], ["meshes/door_sliding.mesh", "引き戸", "meshes/door_sliding_phys.phys"], ["meshes/mainland_assets/door_hangar_v2.mesh", "格納庫の扉", "meshes/mainland_assets/door_hangar_v2_phys.phys"]];
const BODIES = {
  lamp: {
    label: "小型ライト（25cm）",
    kinds: ["omni"],
    meshes: ["meshes/component_light_base.mesh", "meshes/component_light_glass.mesh"],
    base: -0.125,
    light: [0, 0.055, 0],
    mounts: ["ceiling", "wall", "floor"]
  },
  beacon: {
    label: "回転灯",
    kinds: ["omni"],
    meshes: ["meshes/component_warning_light.mesh"],
    base: 0.125,
    light: [0, 0.125, 0],
    mounts: ["ceiling", "wall", "floor"]
  },
  tubebox: {
    label: "直方体（蛍光灯）",
    kinds: ["tube"],
    gen: "tube",
    base: 0.03,
    light: [0, 0.03, 0],
    mounts: ["ceiling", "wall", "floor"]
  },
  strip: {
    label: "小型ライトを並べる",
    kinds: ["tube"],
    meshes: ["meshes/component_light_base.mesh", "meshes/component_light_glass.mesh"],
    base: -0.125,
    light: [0, 0.055, 0],
    repeat: 0.25,
    mounts: ["ceiling", "wall", "floor"]
  },
  flood: {
    label: "照明タワー（トレーラー型・高さ 13.7m）",
    kinds: ["spot"],
    meshes: ["meshes/floodlight.mesh"],
    base: 0,
    light: [-0.55, 13.15, 0.06],
    yaw: 90,
    mounts: ["floor"],
    glows: [-1.07, -0.395, 0.515, 1.19].flatMap(n => [[-0.47, 13.48, n], [-0.61, 12.81, n]]),
    panel: {
      p: [-1.72, 0.81, -0.12],
      size: [0.25, 0.4, 0.4],
      label: "Floodlight"
    }
  },
  button: {
    label: "押しボタン",
    kinds: ["switch"],
    meshes: ["meshes/component_button.mesh", "meshes/component_button_dynamic.mesh"],
    base: -0.145,
    size: [0.25, 0.25, 0.08],
    mounts: ["wall"]
  },
  toggle: {
    label: "トグルスイッチ",
    kinds: ["switch"],
    meshes: ["meshes/component_button_flip.mesh", "meshes/component_button_flip_dynamic1.mesh"],
    base: -0.145,
    size: [0.25, 0.25, 0.1],
    mounts: ["wall"]
  }
};
const TUBE_W = 0.12;
const TUBE_H = 0.06;
const tubeFile = n => `meshes/sw_editor/tube_${Math.round(n * 100)}.mesh`;
function tubeSoup(n, t = [235, 238, 230]) {
  let e = n / 2;
  let i = TUBE_H / 2;
  let s = TUBE_W / 2;
  let r = [];
  let o = [];
  let a = [];
  let l = [[[1, 0, 0], [[e, -i, -s], [e, i, -s], [e, i, s], [e, -i, s]]], [[-1, 0, 0], [[-e, -i, -s], [-e, -i, s], [-e, i, s], [-e, i, -s]]], [[0, 1, 0], [[-e, i, -s], [-e, i, s], [e, i, s], [e, i, -s]]], [[0, -1, 0], [[-e, -i, -s], [e, -i, -s], [e, -i, s], [-e, -i, s]]], [[0, 0, 1], [[-e, -i, s], [e, -i, s], [e, i, s], [-e, i, s]]], [[0, 0, -1], [[-e, -i, -s], [-e, i, -s], [e, i, -s], [e, -i, -s]]]];
  for (let [c, h] of l) {
    for (let f of [[h[0], h[1], h[2]], [h[0], h[2], h[3]]]) {
      let u = [0, 1, 2].map(m => f[1][m] - f[0][m]);
      let d = [0, 1, 2].map(m => f[2][m] - f[0][m]);
      let p = [u[1] * d[2] - u[2] * d[1], u[2] * d[0] - u[0] * d[2], u[0] * d[1] - u[1] * d[0]];
      let g = p[0] * c[0] + p[1] * c[1] + p[2] * c[2] > 0 ? [f[0], f[2], f[1]] : f;
      for (let m of g) {
        r.push(...m);
        o.push(...t);
        a.push(...c);
      }
    }
  }
  return {
    pos: new Float32Array(r),
    col: new Uint8Array(o),
    nor: new Float32Array(a)
  };
}

const MOUNTS = {
  ceiling: "天井",
  wall: "壁",
  floor: "床"
};
const gimmick_ay = n => n === "ceiling" ? rotX(Math.PI) : n === "wall" ? rotX(Math.PI / 2) : I();
function bodyParts(n) {
  let body = n.body && BODIES[n.body];
  if (!body) {
    return [];
  }
  let e = gimmick_ay(n.kind === "switch" ? "wall" : n.mount || body.mounts[0]);
  let i = [];
  let s = body.repeat ? Math.max(1, Math.round((n.length || 2) / body.repeat)) : 1;
  for (let r = 0; r < s; r++) {
    let o = body.repeat ? (r - (s - 1) / 2) * body.repeat : 0;
    if (body.gen === "tube") {
      let tube = Math.max(0.1, n.length || 2);
      i.push({
        file: tubeFile(tube),
        gen: {
          tube
        },
        m: mul(e, trans(0, body.base, 0))
      });
      continue;
    }
    for (let file of body.meshes) {
      i.push({
        file,
        m: mul(e, trans(o, body.base, 0))
      });
    }
  }
  return i;
}

function lightLocal(n) {
  let t = n.kind === "light" && n.body && BODIES[n.body];
  if (t) {
    return mul(mul(gimmick_ay(n.mount || t.mounts[0]), trans(...t.light)), rotY((t.yaw || 0) * Math.PI / 180));
  } else {
    return I();
  }
}

const physForDoor = file => {
  let t = DOOR_MESHES.find(x => x[0] === file);
  if (t) {
    return t[2];
  } else {
    return file.replace(/\.mesh$/i, "_phys.phys");
  }
};
// ---- 行列（列優先） ----
const I = () => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
function mul(a, b) {
  let o = new Array(16);
  for (let c = 0; c < 4; c++) {
    for (let r = 0; r < 4; r++) {
      let s = 0;
      for (let k = 0; k < 4; k++) {
        s += a[k * 4 + r] * b[c * 4 + k];
      }
      o[c * 4 + r] = s;
    }
  }
  return o;
}

const rotX = t => {
  let c = Math.cos(t);
  let s = Math.sin(t);
  return [1, 0, 0, 0, 0, c, s, 0, 0, -s, c, 0, 0, 0, 0, 1];
};
const rotY = t => {
  let c = Math.cos(t);
  let s = Math.sin(t);
  return [c, 0, -s, 0, 0, 1, 0, 0, s, 0, c, 0, 0, 0, 0, 1];
};
const trans = (x, y, z) => {
  let m = I();
  m[12] = x;
  m[13] = y;
  m[14] = z;
  return m;
};
const AX = {
  x: [1, 0, 0],
  y: [0, 1, 0],
  z: [0, 0, 1]
};
// 点・向きを行列で変換
const xp = (m, p) => [m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12], m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13], m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14]];
// 開いた状態の行列
function openMatrix(g) {
  if (g.mode === "move") {
    let a = AX[g.axis || "x"];
    return mul(g.te, trans(a[0] * g.dist, a[1] * g.dist, a[2] * g.dist));
  }
  return mul(g.te, rotY((g.deg || 0) * Math.PI / 180));
}

// ライトの行列（スポットは下向きの角度を足す。光は +Z の向き）
function lightMatrix(g) {
  let t = mul(g.te, lightLocal(g));
  if (g.ltype === "spot") {
    return mul(t, rotX((g.pitch || 0) * Math.PI / 180));
  } else {
    return t;
  }
}

// 箱（ローカルの min/max）を行列で変換したときの、ワールドの軸にそろった箱 → {c, s}
function worldBox(te, min, max) {
  let lo = [Infinity, Infinity, Infinity];
  let hi = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < 8; i++) {
    let p = xp(te, [i & 1 ? max[0] : min[0], i & 2 ? max[1] : min[1], i & 4 ? max[2] : min[2]]);
    for (let k = 0; k < 3; k++) {
      lo[k] = Math.min(lo[k], p[k]);
      hi[k] = Math.max(hi[k], p[k]);
    }
  }
  return {
    c: [0, 1, 2].map(k => (lo[k] + hi[k]) / 2),
    s: [0, 1, 2].map(k => hi[k] - lo[k])
  };
}

const fmt = v => {
  let s = String(+(+v).toFixed(6));
  if (s === "-0") {
    return "0";
  } else {
    return s;
  }
};
function tfXml(te) {
  let parts = [];
  for (let r = 0; r < 4; r++) {
    for (let c = 0; c < 3; c++) {
      let v = te[r * 4 + c];
      if (Math.abs(v - (r === c ? 1 : 0)) > 1e-7) {
        parts.push(`${r}${c}="${fmt(v)}"`);
      }
    }
  }
  if (parts.length) {
    return `<transform ${parts.join(" ")}/>`;
  } else {
    return "<transform/>";
  }
}

const posXml = p => tfXml(trans(p[0], p[1], p[2]));
const esc = t => String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const shift = (te, ox, oz) => {
  let m = [...te];
  m[12] -= ox;
  m[14] -= oz;
  return m;
};
const logicId = g => `swe${g.uid}_logic`;
// スイッチの的（logic の id）→ スイッチが書き出す target
function switchTarget(g) {
  let t = (g.targets || []).filter(Boolean);
  if (t.length) {
    if (t.length === 1) {
      return t[0];
    } else {
      return `swe${g.uid}_multi`;
    }
  } else {
    return null;
  }
}

const TAGS = ["mesh", "physics_mesh", "interactable", "logic", "light", "markers", "edit_area"];
// 仕掛けの要素を取り除く
function stripGims(text) {
  let t = text;
  for (let tag of TAGS) {
    t = t.replace(new RegExp(`[\\t ]*<${tag}\\s+id="swe\\d+_[^"]*"[^>]*?(?:\\/>|>[\\s\\S]*?<\\/${tag}>)[\\t ]*\\r?\\n?`, "g"), "");
  }
  return t;
}

// 仕掛けのリストから、セクションごとの行を作る（ox, oz：タイルの原点。te は全体の座標）
function gimLines(gims, ox = 0, oz = 0, opts = {}) {
  let L = {
    edit_areas: [],
    meshes: [],
    physics_meshes: [],
    interactables: [],
    door_logic_nodes: [],
    light_logic_nodes: [],
    hangar_door_logic_nodes: [],
    lights_omni: [],
    lights_spot: [],
    lights_tube: [],
    tile_markers: []
  };
  let warn = [];
  let blk = (tag, attrs, inner) => `		<${tag} ${attrs}>
${inner.map(s => "\t\t\t" + s).join(`
`)}
		</${tag}>`;
  for (let g of [...gims].sort((l, c) => l.uid - c.uid)) {
    let id = `swe${g.uid}`;
    let te = shift(g.te, ox, oz);
    let p = [te[12], te[13], te[14]];
    bodyParts(g).forEach((f, u) => L.meshes.push(blk("mesh", `id="${id}_body_${g.body}_${g.kind === "switch" ? "wall" : g.mount || BODIES[g.body].mounts[0]}_${u}" file_name="${esc(f.file)}"`, [tfXml(mul(te, f.m))])));
    if (g.kind === "door") {
      let tf = tfXml(te);
      let to = tfXml(shift(openMatrix(g), ox, oz));
      L.meshes.push(blk("mesh", `id="${id}_door" file_name="${esc(g.file)}"`, [tf]));
      let ph = g.phys === undefined ? physForDoor(g.file) : g.phys;
      if (ph && (!opts.hasFile || opts.hasFile(ph))) {
        L.physics_meshes.push(blk("physics_mesh", `id="${id}_phys" parent_id="${id}_door" file_name="${esc(ph)}"`, [tf]));
      } else {
        warn.push(`${id}\uFF1A\u5F53\u305F\u308A\u5224\u5B9A ${ph || "（なし）"} \u304C\u898B\u3064\u304B\u3089\u306A\u3044\u306E\u3067\u3001\u5F53\u305F\u308A\u5224\u5B9A\u306A\u3057\u3067\u66F8\u304D\u51FA\u3057\u307E\u3059`);
      }
      L.tile_markers.push(blk("markers", `id="${id}_closed" marker_type="8" icon="1"`, [tf]));
      L.tile_markers.push(blk("markers", `id="${id}_open" marker_type="8" icon="1"`, [to]));
      L.door_logic_nodes.push(blk("logic", `id="${id}_logic" target_a="${id}_closed" target_b="${id}_open" target_movable="${id}_door" anim_duration="${Math.max(1, Math.round(g.anim || 50))}"`, [posXml(p)]));
      if (g.self) {
        let b = worldBox(te, g.lmin || [-0.5, 0, -0.1], g.lmax || [0.5, 2, 0.1]);
        let s = b.s.map(v => Math.max(0.2, v));
        L.interactables.push(blk("interactable", `id="${id}_interact" parent_id="${id}_door" target_object_id="${id}_logic" label="${esc(g.label || "Door")}"`, [posXml(b.c), `<size x="${fmt(s[0])}" y="${fmt(s[1])}" z="${fmt(s[2])}"/>`]));
      }
    } else if (g.kind === "light") {
      let col = (g.color || [1, 1, 1]).map(v => v * (g.power ?? 1));
      let colXml = `<color x="${fmt(col[0])}" y="${fmt(col[1])}" z="${fmt(col[2])}"/>`;
      let tf = tfXml(shift(lightMatrix(g), ox, oz));
      if (g.ltype === "spot") {
        L.lights_spot.push(blk("light", `id="${id}_light" range="${fmt(g.range ?? 25)}" fov="${fmt((g.fov ?? 40) * Math.PI / 180)}" texture="graphics/ies/ies_default.txtr"`, [tf, colXml]));
      } else if (g.ltype === "tube") {
        L.lights_tube.push(blk("light", `id="${id}_light" length="${fmt(g.length ?? 2)}" radius="${fmt(g.radius ?? 6)}"`, [tf, colXml]));
      } else {
        L.lights_omni.push(blk("light", `id="${id}_light" radius="${fmt(g.radius ?? 4)}"${g.halo === false ? "" : " is_render_halo=\"true\""}`, [tf, colXml]));
      }
      let body = g.body && BODIES[g.body];
      let g2 = (id, x) => blk("logic", `id="${id}" target="${x}"${g.on === false ? "" : " is_on=\"true\""}${g.flicker > 0 ? ` flicker_duration="${Math.round(g.flicker)}"` : ""} flash_on_duration="30" flash_off_duration="30"`, [posXml(p)]);
      if (body && body.glows) {
        let m = mul(te, mul(gimmick_ay(g.mount || body.mounts[0]), I()));
        let x = [`${id}_spotlogic`];
        L.light_logic_nodes.push(g2(`${id}_spotlogic`, `${id}_light`));
        body.glows.forEach((y, _) => {
          L.lights_omni.push(blk("light", `id="${id}_glow${_}" radius="0.25" is_render_halo="true"`, [posXml(xp(m, y)), colXml]));
          L.light_logic_nodes.push(g2(`${id}_glowlogic${_}`, `${id}_glow${_}`));
          x.push(`${id}_glowlogic${_}`);
        });
        L.hangar_door_logic_nodes.push(blk("logic", `id="${id}_logic" ${x.map((y, _) => `target_id_${_}="${y}"`).join(" ")}`, [posXml(p)]));
        if (g.self !== false && body.panel) {
          let y = xp(m, body.panel.p);
          let s = worldBox(m, body.panel.size.map(M => -M / 2), body.panel.size.map(M => M / 2)).s;
          L.interactables.push(blk("interactable", `id="${id}_interact" target_object_id="${id}_logic" label="${esc(body.panel.label)}"`, [posXml(y), `<size x="${fmt(s[0])}" y="${fmt(s[1])}" z="${fmt(s[2])}"/>`]));
        }
      } else {
        L.light_logic_nodes.push(g2(`${id}_logic`, `${id}_light`));
      }
    } else if (g.kind === "bench") {
      let f = tfXml(te);
      L.meshes.push(blk("mesh", `id="${id}_bench" file_name="${esc(g.file)}"`, [f]));
      let u = g.file.replace(/\.mesh$/i, "_phys.phys");
      if (!opts.hasFile || opts.hasFile(u)) {
        L.physics_meshes.push(blk("physics_mesh", `id="${id}_benchphys" file_name="${esc(u)}"`, [f]));
      }
      if (g.target) {
        let d = worldBox(te, g.lmin || [-0.6, 0, -0.5], g.lmax || [0.6, 1.2, 0.5]);
        L.interactables.push(blk("interactable", `id="${id}_interact" target_object_id="${esc(g.target)}" label="${esc(g.label || "Workbench")}" interact_type="2"`, [posXml(d.c), `<size x="${fmt(d.s[0])}" y="${fmt(d.s[1])}" z="${fmt(d.s[2])}"/>`]));
      } else {
        warn.push(`${id}\uFF1A\u30EF\u30FC\u30AF\u30D9\u30F3\u30C1\u306B\u4F5C\u696D\u30A8\u30EA\u30A2\u304C\u306A\u3044\u306E\u3067\u3001\u62BC\u3057\u3066\u3082\u4F55\u3082\u8D77\u304D\u307E\u305B\u3093`);
      }
    } else if (g.kind === "spawn") {
      L.tile_markers.push(blk("markers", `id="${id}_spawn" marker_type="5" icon="1"`, [tfXml(te)]));
    } else if (g.kind === "area") {
      let f = Object.entries(g.extra || {}).map(([u, d]) => ` ${u}="${esc(d)}"`).join("");
      L.edit_areas.push(blk("edit_area", `id="${id}_edit"${g.grid !== undefined && g.grid !== "" ? ` grid_size="${g.grid}"` : ""}${g.static ? " is_static=\"true\"" : ""}${f}`, [tfXml(te), `<size x="${fmt(g.size[0])}" y="${fmt(g.size[1])}" z="${fmt(g.size[2])}"/>`]));
    } else if (g.kind === "switch") {
      let tg = switchTarget(g);
      if (!tg) {
        warn.push(`${id}\uFF1A\u30B9\u30A4\u30C3\u30C1\u306E\u5BFE\u8C61\u304C\u306A\u3044\u306E\u3067\u66F8\u304D\u51FA\u3057\u307E\u305B\u3093`);
        continue;
      }
      if (g.targets.length > 1) {
        let at = g.targets.map((t, i) => `target_id_${i}="${esc(t)}"`).join(" ");
        L.hangar_door_logic_nodes.push(blk("logic", `id="${id}_multi" ${at}`, [posXml(p)]));
      }
      let hs = (g.size || [0.15, 0.2, 0.08]).map(v => v / 2);
      let b = worldBox(te, hs.map(v => -v), hs);
      L.interactables.push(blk("interactable", `id="${id}_interact" target_object_id="${esc(tg)}" label="${esc(g.label || "Light")}"`, [posXml(b.c), `<size x="${fmt(b.s[0])}" y="${fmt(b.s[1])}" z="${fmt(b.s[2])}"/>`]));
    }
  }
  return {
    lines: L,
    warn
  };
}

// ---- 読み戻す ----
const attrs = s => {
  let o = {};
  for (let m of s.matchAll(/([\w:.-]+)="([^"]*)"/g)) {
    o[m[1]] = m[2];
  }
  return o;
};
const teOf = inner => {
  let te = I();
  let m = (inner || "").match(/<transform\b([^>]*?)\/?>/);
  if (m) {
    for (let q of m[1].matchAll(/\b([0-3])([0-3])="([^"]*)"/g)) {
      te[+q[1] * 4 + +q[2]] = parseFloat(q[3]) || 0;
    }
  }
  return te;
};
function sections(text) {
  let out = [];
  for (let sec of ["edit_areas", "meshes", "physics_meshes", "interactables", "door_logic_nodes", "light_logic_nodes", "hangar_door_logic_nodes", "rotation_logic_nodes", "audio_logic_nodes", "lights_omni", "lights_spot", "lights_tube", "tile_markers"]) {
    let m = text.match(new RegExp(`<${sec}>([\\s\\S]*?)<\\/${sec}>`));
    if (m) {
      for (let e of m[1].matchAll(/<(\w+)\b([^>]*?)(?:\/>|>([\s\S]*?)<\/\1>)/g)) {
        let a = attrs(e[2]);
        let col = (e[3] || "").match(/<color\b([^>]*?)\/?>/);
        out.push({
          sec,
          a,
          te: teOf(e[3]),
          color: col ? attrs(col[1]) : null,
          size: ((e[3] || "").match(/<size\b([^>]*?)\/?>/) || [])[1]
        });
      }
    }
  }
  return out;
}

// 逆行列（剛体：回転＋平行移動のみ）
function invRigid(m) {
  let o = I();
  for (let r = 0; r < 3; r++) {
    for (let c = 0; c < 3; c++) {
      o[c * 4 + r] = m[r * 4 + c];
    }
  }
  for (let r = 0; r < 3; r++) {
    o[12 + r] = -(o[r] * m[12] + o[4 + r] * m[13] + o[8 + r] * m[14]);
  }
  return o;
}

// タイル XML から仕掛けを読み戻す（ox, oz を足して全体の座標に）。vanilla：元からあるロジック（スイッチの的に使える）
function parseGims(text, ox = 0, oz = 0) {
  let i = sections(text);
  let by = new Map();
  let vanilla = [];
  let vlights = [];
  let graph = {
    inter: [],
    logic: {},
    lights: {},
    meshes: {},
    areas: {}
  };
  for (let e of i) {
    let m = /^swe(\d+)_(\w+)$/.exec(e.a.id || "");
    if (!m && e.a.id) {
      let p = [e.te[12] + ox, e.te[13], e.te[14] + oz];
      if (e.sec === "interactables") {
        let g = e.size ? attrs(e.size) : {};
        graph.inter.push({
          id: e.a.id,
          p,
          size: [+g.x || 0.3, +g.y || 0.3, +g.z || 0.3],
          label: e.a.label || "",
          type: +e.a.interact_type || 0,
          target: e.a.target_object_id || ""
        });
      } else if (/_logic_nodes$/.test(e.sec)) {
        graph.logic[e.a.id] = {
          sec: e.sec,
          a: e.a,
          p
        };
      } else if (/^lights_/.test(e.sec)) {
        graph.lights[e.a.id] = {
          p,
          type: e.sec.slice(7)
        };
      } else if (e.sec === "meshes") {
        graph.meshes[e.a.id] = {
          p,
          file: e.a.file_name
        };
      } else if (e.sec === "edit_areas") {
        let g = e.size ? attrs(e.size) : {};
        let te = [...e.te];
        te[12] += ox;
        te[14] += oz;
        graph.areas[e.a.id] = {
          te,
          size: [+g.x || 1, +g.y || 1, +g.z || 1],
          grid: e.a.grid_size ?? "",
          a: e.a
        };
      }
    }
    if (!m) {
      if ((/_logic_nodes$/.test(e.sec) || e.sec === "edit_areas") && e.a.id) {
        vanilla.push({
          id: e.a.id,
          sec: e.sec,
          p: [e.te[12] + ox, e.te[13], e.te[14] + oz],
          target: e.a.target || e.a.target_movable || ""
        });
      }
      if (/^lights_/.test(e.sec)) {
        vlights.push([e.te[12] + ox, e.te[13], e.te[14] + oz]);
      }
      continue;
    }
    let u = +m[1];
    if (!by.has(u)) {
      by.set(u, {});
    }
    by.get(u)[m[2]] = e;
  }
  let add = te => {
    let t = [...te];
    t[12] += ox;
    t[14] += oz;
    return t;
  };
  let gims = [];
  let h = (f, u) => {
    let d = Object.keys(u).find(m => /^body_\w+_0$/.test(m));
    if (!d) {
      return false;
    }
    let p = /^body_(\w+?)_(ceiling|wall|floor)_0$/.exec(d);
    if (!p || !BODIES[p[1]]) {
      return false;
    }
    f.body = p[1];
    if (f.kind !== "switch") {
      f.mount = p[2];
    }
    let g = bodyParts(f)[0];
    f.te = mul(add(u[d].te), invRigid(g.m));
    return true;
  };
  for (let [uid, r] of by) {
    if (r.bench) {
      let d = {
        uid,
        kind: "bench",
        file: r.bench.a.file_name,
        te: add(r.bench.te),
        target: r.interact && r.interact.a.target_object_id || ""
      };
      if (r.interact && r.interact.a.label && r.interact.a.label !== "Workbench") {
        d.label = r.interact.a.label;
      }
      gims.push(d);
      continue;
    }
    if (r.spawn) {
      gims.push({
        uid,
        kind: "spawn",
        te: add(r.spawn.te)
      });
      continue;
    }
    if (r.edit) {
      let a = r.edit.a;
      let p = r.edit.size ? attrs(r.edit.size) : {};
      let extra = {};
      for (let [m, x] of Object.entries(a)) {
        if (!["id", "grid_size", "is_static"].includes(m)) {
          extra[m] = x;
        }
      }
      gims.push({
        uid,
        kind: "area",
        te: add(r.edit.te),
        grid: a.grid_size === undefined ? "" : a.grid_size,
        static: a.is_static === "true",
        size: [+p.x || 10, +p.y || 10, +p.z || 10],
        extra
      });
      continue;
    }
    if (r.door) {
      let g = {
        uid,
        kind: "door",
        file: r.door.a.file_name,
        te: add(r.door.te),
        anim: +(r.logic && r.logic.a.anim_duration) || 50,
        self: !!r.interact,
        phys: r.phys ? r.phys.a.file_name : null
      };
      if (r.interact && r.interact.a.label && r.interact.a.label !== "Door") {
        g.label = r.interact.a.label;
      }
      let c = r.closed ? r.closed.te : r.door.te;
      let o = r.open ? r.open.te : c;
      // 閉じた状態から見た、開いた状態
      let rel = mul(invRigid(c), o);
      let d = [rel[12], rel[13], rel[14]];
      if (Math.hypot(...d) > 0.001) {
        let k = [0, 1, 2].reduce((a, b) => Math.abs(d[b]) > Math.abs(d[a]) ? b : a, 0);
        g.mode = "move";
        g.axis = "xyz"[k];
        g.dist = +d[k].toFixed(4);
      } else {
        g.mode = "rot";
        g.deg = +(Math.atan2(-rel[2], rel[0]) * 180 / Math.PI).toFixed(3);
      }
      gims.push(g);
    } else if (r.light) {
      let L = r.light;
      let a = L.a;
      let ltype = L.sec === "lights_spot" ? "spot" : L.sec === "lights_tube" ? "tube" : "omni";
      let c = L.color || {};
      let col = [+(c.x || 0), +(c.y || 0), +(c.z || 0)];
      let pw = Math.max(...col, 0.000001) > 1 ? Math.max(...col) : 1;
      let r2 = r.spotlogic || r.logic;
      let g = {
        uid,
        kind: "light",
        ltype,
        color: col.map(v => +(v / pw).toFixed(4)),
        power: +pw.toFixed(4),
        on: !!r2 && r2.a.is_on === "true",
        flicker: +(r2 && r2.a.flicker_duration) || 0
      };
      if (r.spotlogic) {
        g.self = !!r.interact;
      }
      let te = L.te;
      // 向き：ヨー（te）＋ 下向きの角度
      if (ltype === "spot") {
        let f = [te[8], te[9], te[10]];
        let yaw = Math.atan2(f[0], f[2]);
        let pitch = Math.atan2(-f[1], Math.hypot(f[0], f[2]));
        let fl = Math.hypot(f[0], f[2]);
        g.pitch = +(pitch * 180 / Math.PI).toFixed(3);
        te = mul(trans(te[12], te[13], te[14]), rotY(fl > 0.000001 ? yaw : 0));
        g.range = +a.range || 25;
        g.fov = +((+a.fov || 0.7) * 180 / Math.PI).toFixed(3);
      } else if (ltype === "tube") {
        g.length = +a.length || 2;
        g.radius = +a.radius || 6;
      } else {
        g.radius = +a.radius || 4;
        g.halo = a.is_render_halo === "true";
      }
      g.te = add(te);
      if (h(g, r) && ltype === "spot") {
        let w = mul(invRigid(mul(g.te, lightLocal(g))), add(L.te));
        g.pitch = +(Math.atan2(w[6], w[5]) * 180 / Math.PI).toFixed(3);
      }
      gims.push(g);
    } else if (r.interact) {
      let I0 = r.interact;
      let targets = [I0.a.target_object_id || ""];
      if (r.multi) {
        targets = Object.keys(r.multi.a).filter(k => /^target_id_\d+$/.test(k)).sort((x, y) => +x.slice(10) - +y.slice(10)).map(k => r.multi.a[k]);
      }
      let s = I0.size ? attrs(I0.size) : {};
      let x = {
        uid,
        kind: "switch",
        te: add(I0.te),
        label: I0.a.label || "Light",
        size: [+s.x || 0.15, +s.y || 0.2, +s.z || 0.08],
        targets
      };
      if (h(x, r)) {
        x.size = [...BODIES[x.body].size];
      }
      gims.push(x);
    }
  }
  return {
    gims,
    vanilla,
    vlights,
    graph
  };
}

function resolveVanilla(n, id, e = new Set(), via = []) {
  if (!id || e.has(id)) {
    return [];
  }
  e.add(id);
  if (n.lights[id]) {
    return [{
      kind: "light",
      id,
      p: n.lights[id].p,
      via
    }];
  }
  if (n.areas[id]) {
    let te = n.areas[id].te;
    return [{
      kind: "area",
      id,
      p: [te[12], te[13], te[14]],
      via
    }];
  }
  let s = n.logic[id];
  if (!s) {
    return [];
  }
  let a = s.a;
  let o = [...via, id];
  if (s.sec === "door_logic_nodes") {
    let c = n.meshes[a.target_movable];
    return [{
      kind: "door",
      id: a.target_movable || id,
      p: c ? c.p : s.p,
      via: o
    }];
  }
  if (s.sec === "light_logic_nodes") {
    let c = n.lights[a.target];
    return [{
      kind: "light",
      id: a.target || id,
      p: c ? c.p : s.p,
      via: o
    }];
  }
  if (s.sec === "hangar_door_logic_nodes") {
    return Object.keys(a).filter(c => /^target_id_\d+$/.test(c)).flatMap(c => resolveVanilla(n, a[c], e, o));
  }
  let target = a.target || a.target_movable;
  let l = target && n.meshes[target];
  return [{
    kind: s.sec === "rotation_logic_nodes" ? "rotate" : "other",
    id: target || id,
    p: l ? l.p : s.p,
    via: o
  }];
}
export { BODIES, DOOR_MESHES, MOUNTS, TUBE_H, TUBE_W, bodyParts, gimLines, lightLocal, lightMatrix, logicId, mul, openMatrix, parseGims, physForDoor, resolveVanilla, rotX, rotY, stripGims, switchTarget, trans, tubeFile, tubeSoup, worldBox };
