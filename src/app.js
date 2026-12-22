import { putText, PROPS, boardMarks, nameBoard, nameSignMesh, propMesh } from "./station.js";
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { TransformControls } from 'three/addons/controls/TransformControls.js';
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import * as Road from './road.js';
import * as Terra from './terrain.js';
import * as Gim from './gimmick.js';
import * as Rail from './rail.js';
import * as Town from './town.js';
import * as TerrainIO from './terrainio.js';
import { COL_BALLAST, DETAIL, PRESETS, RAIL_COLS, RAIL_GREY, TerrainIndex, buildRoad, checkRoad, filterInstances, filterSoup, junctionPlan, paintRails, parseRailSegs, planRoad, railMask, repaintBeds, shadowSoup, tunnelDims, unifyBleed, visualSoup, writeMeshChunks, writePhys } from './road.js';
import { Sculpt, fillTri, shiftInstancesY, splitEdge } from './terrain.js';
import { BODIES, DOOR_MESHES, MOUNTS, bodyParts, gimLines, lightLocal, lightMatrix, logicId, openMatrix, parseGims, resolveVanilla, stripGims, tubeSoup } from './gimmick.js';
import { BED_SLAB, NEWTRACK, RAIL, ROOF, SG, SIGN_MESH, SIGN_PHYS, beginLights, benchMesh, bridgeMesh, buildCrossing, buildTileRails, catenarySoup, concourseMesh, countRailHits, ekibiruMesh, encodeJoined, endFenceMesh, endLights, entranceMesh, fenceMesh, findCrossings, flatBranches, frameAt, gatePhysSoup, gateSoup, isEdgeEnd, isNewTrack, lampMesh, newTrackMesh, nextCrossingNo, parseTrackGraph, partObstacles, platEdgePath, platformMesh, raiseMap, roofMesh, shiftTracks, stairsMesh, stationHouseMesh, stationSignMesh, stripRailMeshes, taperMesh, toTyped, trackChains, waitingMesh } from './rail.js';
import { PRIM_RE, TOWN, buildTown, deflicker, flatIslandSoup, parsePrim, primName, primSoup } from './town.js';
import { Llm, llm_K2 } from './llm.js';
import { Places, REAL_PRESETS, placesPlaces, places_Q2, places_t_ } from './places.js';
import { REAL_DEFAULT, buildHeightField, loadDem, previewImage, realRegion, realTileXml, real_Xu, real_aS, real_cS, real_hS, real_lS, seaSoup, tileSoup } from './real.js';
import { mapGeometry, mapgeo_Yu } from './mapgeo.js';
import { exportGLB, parseGLB, parseOBJ, place, rasterize, terrainioTileSoup, toGame } from './terrainio.js';

var $ = id => document.getElementById(id);
const statusEl = $("status");
const setStatus = t => {
  statusEl.textContent = t;
  statusEl.title = t;
};
let index = null;
// Map<lowerPath, {path, get: () => Promise<File>}>
async function walkDir(handle, prefix, out, src = "rom") {
  for await (let [name, h] of handle.entries()) {
    let p = prefix + "/" + name;
    if (h.kind === "directory") {
      await walkDir(h, p, out, src);
    } else {
      out.set(p.toLowerCase(), {
        path: p,
        get: () => h.getFile(),
        src
      });
    }
  }
}

let romDir = null;
let gameDir = null;
// ---------------------------------------------------------------------------
// 実在の地形から砂漠のタイル一式を作る（real.js）
// ---------------------------------------------------------------------------
// ---- ホームの部品（「＋」のメニューから）----
// 点を打って引くモード：道路モード、または鉄道モードの「線路を引く」
// 書き込み先（MOD または ROM）
// 書き込み先の MOD フォルダ
// Stormworks フォルダ（rom の親。バックアップの置き場所）
// rom フォルダの参照（ROM に直接書き出すときに使う）
// ---------------------------------------------------------------------------
// ファイル索引（rom/meshes と rom/data/tiles を大文字小文字無視で引ける）
// ---------------------------------------------------------------------------
// 長くて切れたときは、マウスを乗せると全文が出る
async function indexFromHandle(picked) {
  let rom = picked;
  gameDir = null;
  // 選んだのが rom 自体 
  try {
    rom = await picked.getDirectoryHandle("rom");
    gameDir = picked;
  } catch {}
  romDir = rom;
  let out = new Map();
  let let2;
  let tilesDir;
  try {
    let2 = await rom.getDirectoryHandle("meshes");
  } catch {}
  try {
    tilesDir = await (await rom.getDirectoryHandle("data")).getDirectoryHandle("tiles");
  } catch {}
  if (!let2 || !tilesDir) {
    throw new Error("meshes フォルダか data/tiles フォルダが見つかりません。Stormworks か rom フォルダを選んでください。");
  }
  setStatus("ファイル一覧を作成中…");
  await walkDir(let2, "meshes", out);
  await walkDir(tilesDir, "data/tiles", out);
  return out;
}

function indexFromFileList(files) {
  romDir = null;
  let out = new Map();
  for (let get of files) {
    let parts = get.webkitRelativePath.split("/");
    let i = parts.findIndex(s => s.toLowerCase() === "rom");
    let rel = (i >= 0 ? parts.slice(i + 1) : parts.slice(1)).join("/");
    let low = rel.toLowerCase();
    if (low.startsWith("meshes/") || low.startsWith("data/tiles/")) {
      out.set(low, {
        path: rel,
        get: async () => get,
        src: "rom"
      });
    }
  }
  if (![...out.keys()].some(k => k.startsWith("data/tiles/"))) {
    throw new Error("data/tiles が見つかりません。Stormworks か rom フォルダを選んでください。");
  }
  return out;
}

const getEntry = path => index && index.get(path.replace(/\\/g, "/").toLowerCase());
// ---------------------------------------------------------------------------
//  ※ Stormworks は左手系（三角形は時計回りが表）
//  u16 サブメッシュ数, 各: u32 start, u32 count, u16, u16 shader, f32x3 min, f32x3 max, u16 0, u16 len, name, f32x3
//  u32 index数, u16 index...
//  頂点 28byte: pos f32x3, color u8x4, normal f32x3
//  "mesh" u16 7, u16 1, u16 頂点数, u16 0x13, u16 0
// .mesh パーサ（検証済みレイアウト）
// ---------------------------------------------------------------------------
const SRGB2LIN = new Float32Array(256);
for (let n = 0; n < 256; n++) {
  let c = n / 255;
  SRGB2LIN[n] = Math.pow(c, 1.6);
}

// ゲームの見た目に近づけるため、やや明るめに変換
function parseMesh(buf) {
  let dv = new DataView(buf);
  if (dv.getUint32(0, true) !== 1752393069) {
    throw new Error("mesh ファイルではありません");
  }
  let nv = dv.getUint16(8, true);
  let pos = new Float32Array(nv * 3);
  let col = new Float32Array(nv * 3);
  let nor = new Float32Array(nv * 3);
  let o = 14;
  for (let i = 0; i < nv; i++, o += 28) {
    let j = i * 3;
    pos[j] = dv.getFloat32(o, true);
    pos[j + 1] = dv.getFloat32(o + 4, true);
    pos[j + 2] = dv.getFloat32(o + 8, true);
    col[j] = SRGB2LIN[dv.getUint8(o + 12)];
    col[j + 1] = SRGB2LIN[dv.getUint8(o + 13)];
    col[j + 2] = SRGB2LIN[dv.getUint8(o + 14)];
    nor[j] = dv.getFloat32(o + 16, true);
    nor[j + 1] = dv.getFloat32(o + 20, true);
    nor[j + 2] = dv.getFloat32(o + 24, true);
  }
  let ni = dv.getUint32(o, true);
  o += 4;
  let idx = new Uint16Array(buf.slice(o, o + ni * 2));
  o += ni * 2;
  // Stormworks は時計回りが表。three.js は Z 反転を自動補正するので、ここで巻き順を反時計回りに直す
  for (let i = 0; i + 2 < idx.length; i += 3) {
    let t = idx[i + 1];
    idx[i + 1] = idx[i + 2];
    idx[i + 2] = t;
  }
  let g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  g.setAttribute("color", new THREE.BufferAttribute(col, 3));
  g.setAttribute("normal", new THREE.BufferAttribute(nor, 3));
  g.setIndex(new THREE.BufferAttribute(idx, 1));
  try {
    let ns = dv.getUint16(o, true);
    o += 2;
    for (let s = 0; s < ns; s++) {
      let start = dv.getUint32(o, true);
      let count = dv.getUint32(o + 4, true);
      let shader = dv.getUint16(o + 10, true);
      o += 38;
      let len = dv.getUint16(o, true);
      o += 2 + len + 12;
      g.addGroup(start, count, shader === 0 ? 0 : 1);
    }
  } catch {
    g.clearGroups();
  }
  if (!g.groups.length) {
    g.addGroup(0, ni, 0);
  }
  g.computeBoundingBox();
  g.computeBoundingSphere();
  return g;
}

// サムネイル描画（別レンダラーで1枚ずつ）
const geomCache = new Map();
// path(lower) -> Promise<BufferGeometry>
function getGeometry(path) {
  let key = path.toLowerCase();
  let tm = /^meshes\/sw_town\/([a-z0-9_]+)\.mesh$/i.exec(path);
  // 街の建物（オリジナルアセット）：その場で作る
  if (!geomCache.has(key) && tm && TOWN.some(t => t[0] === tm[1].toLowerCase())) {
    let B = buildTown(tm[1].toLowerCase());
    geomCache.set(key, Promise.resolve(parseMesh(writeMeshChunks(toTyped(B.S), 65520, true)[0])));
  }
  // 図形：名前から作る
  if (!geomCache.has(key) && PRIM_RE.test(path)) {
    let r = primSoup(path);
    if (r) {
      let p = Promise.resolve(parseMesh(writeMeshChunks(toTyped(r.S), 65520, true)[0]));
      geomCache.set(key, p);
    }
  }
  if (!geomCache.has(key)) {
    let e = getEntry(path);
    let p = e ? e.get().then(f => f.arrayBuffer()).then(parseMesh) : Promise.reject(new Error("見つかりません: " + path));
    geomCache.set(key, p);
    p.catch(() => geomCache.delete(key));
  }
  return geomCache.get(key);
}

// ---------------------------------------------------------------------------
// three.js シーン
// ---------------------------------------------------------------------------
const canvas = $("c");
canvas.addEventListener("pointerdown", () => {
  let a = document.activeElement;
  if (a && ["INPUT", "SELECT", "TEXTAREA"].includes(a.tagName)) {
    a.blur();
  }
}, true);
const renderer = new THREE.WebGLRenderer({
  canvas,
  antialias: true
});
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
const scene = new THREE.Scene();
scene.background = new THREE.Color(10467529);
scene.fog = new THREE.Fog(10467529, 3000, 9000);
const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 20000);
camera.position.set(400, 350, 400);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.15;
controls.screenSpacePanning = true;
scene.add(new THREE.HemisphereLight(16777215, 4871520, 1.6));
const app_kS = new THREE.DirectionalLight(16777215, 1.6);
app_kS.position.set(0.5, 1, 0.3);
scene.add(app_kS);
let root = new THREE.Group();
root.scale.set(1, 1, -1);
scene.add(root);
const tileGroup = new THREE.Group();
root.add(tileGroup);
const placedGroup = new THREE.Group();
root.add(placedGroup);
const app_Mm = new THREE.Group();
root.add(app_Mm);
let sea = new THREE.Mesh(new THREE.PlaneGeometry(6000, 6000).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({
  color: 2846614,
  transparent: true,
  opacity: 0.38,
  depthWrite: false,
  side: THREE.DoubleSide
}));
app_Mm.add(sea);
let grid = new THREE.GridHelper(1000, 20, 2240570, 3954022);
grid.position.y = 0.05;
app_Mm.add(grid);
{
  let e = [-500, 0.1, -500, 500, 0.1, -500, 500, 0.1, -500, 500, 0.1, 500, 500, 0.1, 500, -500, 0.1, 500, -500, 0.1, 500, -500, 0.1, -500];
  let i = new THREE.BufferGeometry();
  i.setAttribute("position", new THREE.Float32BufferAttribute(e, 3));
  app_Mm.add(new THREE.LineSegments(i, new THREE.LineBasicMaterial({
    color: 15901498
  })));
}

const matOpaque = new THREE.MeshLambertMaterial({
  vertexColors: true
});
const matGlass = new THREE.MeshLambertMaterial({
  vertexColors: true,
  transparent: true,
  opacity: 0.35,
  depthWrite: false
});
const MATS = [matOpaque, matGlass];
// 等高線：地形（編集用にまとめた地形メッシュ）にだけ、高さ 5m ごとの細線・25m ごとの太線・海面（0m）の線を重ねる
const contourU = {
  uOn: {
    value: 0
  }
};
const matTerrain = new THREE.MeshLambertMaterial({
  vertexColors: true
});
matTerrain.onBeforeCompile = sh => {
  sh.uniforms.uOn = contourU.uOn;
  sh.vertexShader = sh.vertexShader.replace("#include <common>", `#include <common>
varying float vWY;`).replace("#include <worldpos_vertex>", `#include <worldpos_vertex>
vWY = (modelMatrix * vec4(transformed, 1.0)).y;`);
  sh.fragmentShader = sh.fragmentShader.replace("#include <common>", `#include <common>
varying float vWY;
uniform float uOn;
float cline(float y, float sp, float w){ float f = y / sp; float d = abs(fract(f - 0.5) - 0.5) / max(fwidth(f), 1e-4); return 1.0 - clamp(d / w, 0.0, 1.0); }`).replace("#include <dithering_fragment>", `#include <dithering_fragment>
if (uOn > 0.5) { float a = cline(vWY, 5.0, 0.9) * 0.45; a = max(a, cline(vWY, 25.0, 1.6) * 0.85); vec3 lc = vec3(0.10, 0.08, 0.05); gl_FragColor.rgb = mix(gl_FragColor.rgb, lc, a); float s = 1.0 - clamp(abs(vWY) / max(fwidth(vWY), 1e-4) / 1.6, 0.0, 1.0); gl_FragColor.rgb = mix(gl_FragColor.rgb, vec3(0.1, 0.55, 0.95), s); }`);
};
const ghostMats = [new THREE.MeshLambertMaterial({
  vertexColors: true,
  transparent: true,
  opacity: 0.6,
  emissive: 5583616,
  depthWrite: false
}), new THREE.MeshLambertMaterial({
  vertexColors: true,
  transparent: true,
  opacity: 0.25,
  emissive: 5583616,
  depthWrite: false
})];
const tcProxy = new THREE.Object3D();
root.add(tcProxy);
const tcLast = new THREE.Vector3();
const tc = new TransformControls(camera, canvas);
tc.setSpace("world");
scene.add(tc.getHelper ? tc.getHelper() : tc);
tc.addEventListener("dragging-changed", e => {
  controls.enabled = !e.value;
  if (e.value) {
    pushUndo();
    return;
  }
  for (let o of state.sel) {
    syncBaseItem(o);
  }
  markDirty();
});
tc.addEventListener("objectChange", () => {
  if (!state.sel.length) {
    return;
  }
  let d = tcProxy.position.clone().sub(tcLast);
  // 連結タイルの入れ物は回転していないので、そのまま足せる
  for (let o of state.sel) {
    o.position.add(d);
  }
  tcLast.copy(tcProxy.position);
  updateSelectionBox();
  refreshInspector();
});
// ---------------------------------------------------------------------------
// タイルの連結：隣のタイルを「＋」で追加して、道路をまたいで引けるようにする
// ---------------------------------------------------------------------------
// 線路の位置（RailPoint）の線：道路・地形モードで表示
// ---------------------------------------------------------------------------
// 道路の点とプレビュー
// ---------------------------------------------------------------------------
// 当たり判定の表示：シャドウの箱（ピンク）を半透明で重ねる
// カーソルのまわりの平行線（水色）と、吸着先の目印
// トレインタグ（RailPoint）を鉄道モードで表示：点＋つながりの線。色：上げた点＝水色、なじませ中＝黄、上げていない端＝赤、隣と一緒に上げた端＝緑
// ---------------------------------------------------------------------------
// 鉄道：既存の線路（RailPoint）に Sgauge 形の線路を敷く
// ---------------------------------------------------------------------------
// ---- 元からある仕掛けの見える化（押すところ・つながり・作業エリア） ----
// ---------------------------------------------------------------------------
// 仕掛け（ドア・シャッター・照明・スイッチ）：ロジックごとまとめて置くスタンプ
// ---------------------------------------------------------------------------
// 選んだ高架の点の横に、高さの操作キーを出す
// 点やひし形は、画面上でほぼ同じ大きさに見えるようにする
// 選んでいるものすべての見た目の箱（ルートの座標）
// Stormworks 座標系（左手系）を Z 反転でそのまま表示する。root の子の position = ゲーム内座標。
function app_JD() {
  let bb = new THREE.Box3();
  let inv = new THREE.Matrix4().copy(root.matrixWorld).invert();
  for (let o of state.sel) {
    o.updateMatrixWorld(true);
    bb.union(new THREE.Box3().setFromObject(o).applyMatrix4(inv));
  }
  return bb;
}

function selCenter() {
  if (state.sel.length === 1) {
    return visualCenter(state.sel[0]);
  } else {
    return app_JD().getCenter(new THREE.Vector3());
  }
}

function syncProxy() {
  if (state.sel.length) {
    tcProxy.position.copy(selCenter());
    tcLast.copy(tcProxy.position);
  }
}

const selBox = new THREE.BoxHelper(undefined, 15901498);
selBox.visible = false;
scene.add(selBox);
const selBoxes = new THREE.Group();
scene.add(selBoxes);
// 複数選択のとき、1 つずつの枠
function resize() {
  let r = canvas.parentElement.getBoundingClientRect();
  renderer.setSize(r.width, r.height, false);
  camera.aspect = r.width / Math.max(1, r.height);
  camera.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(canvas.parentElement);
renderer.setAnimationLoop(() => {
  controls.update();
  scaleMarkers();
  renderer.render(scene, camera);
  updatePtHint();
  if (typeof updatePlusButtons == "function") {
    updatePlusButtons();
  }
});
const _mv = new THREE.Vector3();
function scaleMarkers() {
  if (roadGroup.visible) {
    for (let o of roadGroup.children) {
      if (o.userData.marker) {
        o.getWorldPosition(_mv);
        o.scale.setScalar(Math.max(0.3, camera.position.distanceTo(_mv) / 90));
      }
    }
  }
}

const _hv = new THREE.Vector3();
function updatePtHint() {
  let el = document.getElementById("ptHint");
  if (!el) {
    return;
  }
  let p = state.mode === "road" && state.roadPoints ? state.roadPoints[state.roadSel] : null;
  if (!p || p.type !== "elevated") {
    el.hidden = true;
    return;
  }
  _hv.set(p.x, p.y, p.z);
  root.localToWorld(_hv);
  _hv.project(camera);
  if (_hv.z > 1) {
    el.hidden = true;
    return;
  }
  let w = canvas.clientWidth;
  let h = canvas.clientHeight;
  el.style.left = canvas.offsetLeft + (_hv.x + 1) / 2 * w + "px";
  el.style.top = canvas.offsetTop + (1 - _hv.y) / 2 * h + "px";
  let g = state.terrain && state.terrain.idx ? state.terrain.idx.height(p.x, p.z, null) : null;
  let txt = `<b>\u2191 PgUp</b> / <b>\u2193 PgDn</b>\u3000\u9AD8\u3055 ${p.y.toFixed(1)} m${g !== null ? `\uFF08\u5730\u9762\u304B\u3089 ${(p.y - g).toFixed(1)} m\uFF09` : ""}<br><span style="opacity:.75">Shift: ±5m　Ctrl: 続きの高架ごと</span>`;
  if (el._t !== txt) {
    el.innerHTML = txt;
    el._t = txt;
  }
  el.hidden = false;
}

// ---------------------------------------------------------------------------
//  XML は行ベクトル式（平行移動が 30/31/32）。属性 rc = elements[r*4+c]
// 変換行列（XML の transform 属性 "rc" ⇔ three.js）
// ---------------------------------------------------------------------------
function attrsToElements(attrText) {
  let te = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  for (let m of (attrText || "").matchAll(/\b([0-3])([0-3])="([^"]*)"/g)) {
    te[+m[1] * 4 + +m[2]] = parseFloat(m[3]) || 0;
  }
  return te;
}

function appFmt(v) {
  let s = String(+v.toFixed(6));
  if (s === "-0") {
    return "0";
  } else {
    return s;
  }
}

function elementsToTransformXml(te) {
  let parts = [];
  for (let r = 0; r < 4; r++) {
    for (let c = 0; c < 3; c++) {
      let v = te[r * 4 + c];
      if (Math.abs(v - (r === c ? 1 : 0)) > 1e-7) {
        parts.push(`${r}${c}="${appFmt(v)}"`);
      }
    }
  }
  if (parts.length) {
    return `<transform ${parts.join(" ")}/>`;
  } else {
    return "<transform/>";
  }
}

function parseAttrs(s) {
  let o = {};
  for (let m of s.matchAll(/([\w:.-]+)="([^"]*)"/g)) {
    o[m[1]] = m[2];
  }
  return o;
}

function applyElements(obj, te) {
  obj.rotation.order = "YXZ";
  new THREE.Matrix4().fromArray(te).decompose(obj.position, obj.quaternion, obj.scale);
}

// ---------------------------------------------------------------------------
// 状態
// ---------------------------------------------------------------------------
let state = {
  // {path, name, text}
  tile: null,
  // {path, ghost}
  stamp: null,
  // ラジアン
  stampRot: 0,
  selected: null,
  dirty: false,
  undo: [],
  nextId: 1,
  loadToken: 0
};
function markDirty() {
  state.dirty = true;
  if (typeof fillShownTiles == "function") {
    fillShownTiles();
  }
  document.title = "* " + (state.tile ? state.tile.name + " - " : "") + "Stormworks スタンプエディタ";
}

function clearDirty() {
  state.dirty = false;
  if (typeof fillShownTiles == "function") {
    setTimeout(fillShownTiles, 0);
  }
  document.title = (state.tile ? state.tile.name + " - " : "") + "Stormworks スタンプエディタ";
}
window.addEventListener("beforeunload", e => {
  if (state.dirty) {
    e.preventDefault();
    e.returnValue = "";
  }
});
// ---------------------------------------------------------------------------
// 前回のフォルダを覚える（IndexedDB にフォルダの参照を保存）
// ---------------------------------------------------------------------------
const kv = {
  db: null,
  async open() {
    if (this.db) {
      return this.db;
    } else {
      this.db = await new Promise((res, rej) => {
        let r = indexedDB.open("sw-map-editor", 1);
        r.onupgradeneeded = () => r.result.createObjectStore("kv");
        r.onsuccess = () => res(r.result);
        r.onerror = () => rej(r.error);
      });
      return this.db;
    }
  },
  async get(k) {
    try {
      let db = await this.open();
      return await new Promise(res => {
        let q = db.transaction("kv").objectStore("kv").get(k);
        q.onsuccess = () => res(q.result);
        q.onerror = () => res(undefined);
      });
    } catch {
      return;
    }
  },
  async set(k, v) {
    try {
      let db = await this.open();
      await new Promise(res => {
        let t = db.transaction("kv", "readwrite");
        t.objectStore("kv").put(v, k);
        t.oncomplete = res;
        t.onerror = res;
      });
    } catch {}
  },
  async keys() {
    try {
      let db = await this.open();
      return await new Promise(res => {
        let q = db.transaction("kv").objectStore("kv").getAllKeys();
        q.onsuccess = () => res(q.result || []);
        q.onerror = () => res([]);
      });
    } catch {
      return [];
    }
  },
  async del(k) {
    try {
      let db = await this.open();
      await new Promise(res => {
        let t = db.transaction("kv", "readwrite");
        t.objectStore("kv").delete(k);
        t.oncomplete = res;
        t.onerror = res;
      });
    } catch {}
  }
};
async function hasPerm(h, mode) {
  try {
    return (await h.queryPermission({
      mode
    })) === "granted";
  } catch {
    return false;
  }
}

async function askPerm(h, mode) {
  try {
    return (await h.requestPermission({
      mode
    })) === "granted";
  } catch {
    return false;
  }
}

async function openRomHandle(h) {
  await useIndex(await indexFromHandle(h));
  kv.set("rom", h);
  await restoreMod();
  let last = localStorage.getItem("sw-last-tile");
  if (last && getEntry(last)) {
    await loadTile(getEntry(last).path);
  }
}

async function restoreMod() {
  let h = await kv.get("mod");
  if (!!h && !mod.handle) {
    if (await hasPerm(h, "readwrite")) {
      try {
        await useMod(h);
      } catch {}
    } else {
      let b = $("btnModResume");
      b.hidden = false;
      b.textContent = `\u{1F4E6} \u524D\u56DE\u306EMOD\u300C${h.name}\u300D\u3092\u958B\u304F`;
      b.onclick = async () => {
        if (await askPerm(h, "readwrite")) {
          b.hidden = true;
          try {
            await useMod(h);
          } catch (e) {
            alert(e.message);
          }
        }
      };
    }
  }
}

// 起動時：前回の Stormworks フォルダを自動で開く（許可が切れていれば 1 クリックで再開）
(async () => {
  if (!window.showDirectoryPicker) {
    return;
  }
  let h = await kv.get("rom");
  if (!h) {
    return;
  }
  if (await hasPerm(h, "read")) {
    try {
      await openRomHandle(h);
      return;
    } catch (e) {
      console.warn(e);
    }
  }
  let b = $("btnResume");
  b.hidden = false;
  b.textContent = `\u{1F4C2} \u524D\u56DE\u306E\u30D5\u30A9\u30EB\u30C0\u300C${h.name}\u300D\u3092\u958B\u304F`;
  b.onclick = async () => {
    if (await askPerm(h, "read")) {
      try {
        await openRomHandle(h);
      } catch (e) {
        alert(`${e.message}
\u300C\u30D5\u30A9\u30EB\u30C0\u3092\u958B\u304F\u300D\u304B\u3089\u9078\u3073\u76F4\u3057\u3066\u304F\u3060\u3055\u3044\u3002`);
        kv.del("rom");
      }
    }
  };
  $("btnOpen2").classList.remove("primary");
})();
// ---------------------------------------------------------------------------
// フォルダを開く
// ---------------------------------------------------------------------------
async function openWithPicker() {
  if (!window.showDirectoryPicker) {
    return $("dirInput").click();
  }
  let h;
  try {
    h = await window.showDirectoryPicker({
      id: "stormworks",
      mode: "read"
    });
  } catch (e) {
    if (e.name === "AbortError") {
      return;
    }
    console.warn(e);
    $("dirInput").click();
    return;
  }
  try {
    await openRomHandle(h);
  } catch (e) {
    alert(e.message);
    setStatus(e.message);
  }
}
$("btnOpen").onclick = openWithPicker;
$("btnOpen2").onclick = openWithPicker;
$("btnOpen3").onclick = () => $("dirInput").click();
$("dirInput").onchange = async e => {
  if (e.target.files.length) {
    try {
      await useIndex(indexFromFileList(e.target.files));
    } catch (err) {
      alert(err.message);
      setStatus(err.message);
    }
  }
};
let tilePaths = [];
let meshPaths = [];
let romIndex = null;
const mod = {
  handle: null,
  name: "",
  index: new Map()
};
async function useIndex(n) {
  romIndex = n;
  applyIndex();
}

// rom の上に MOD を重ねる（同じパスは MOD が優先＝ゲームと同じ）
function applyIndex() {
  if (!romIndex) {
    return;
  }
  index = new Map(romIndex);
  for (let [k, e] of mod.index) {
    index.set(k, e);
  }
  geomCache.clear();
  thumbCache.clear();
  tilePaths = [];
  meshPaths = [];
  for (let e of index.values()) {
    let low = e.path.toLowerCase();
    if (low.startsWith("data/tiles/") && low.endsWith(".xml") && !low.endsWith("_instances.xml")) {
      tilePaths.push(e.path);
    } else if (low.startsWith("meshes/") && low.endsWith(".mesh")) {
      meshPaths.push(e.path);
    }
  }
  // オリジナルアセット（街の建物）：ファイルが無くても一覧に出す。メッシュはその場で作り、置いて保存したときに書き出す
  for (let [name] of TOWN) {
    let f = `meshes/sw_town/${name}.mesh`;
    if (!meshPaths.some(p => p.toLowerCase() === f)) {
      meshPaths.push(f);
    }
  }
  let byName = (a, b) => a.localeCompare(b, "en", {
    numeric: true
  });
  tilePaths.sort(byName);
  meshPaths.sort(byName);
  $("welcome").style.display = "none";
  buildCategoryOptions();
  renderTileList();
  renderAssetGrid();
  updateModUi();
  loadStock();
  setStatus(`\u30BF\u30A4\u30EB ${tilePaths.length} \u4EF6 / \u30E2\u30C7\u30EB ${meshPaths.length} \u4EF6\u3092\u8AAD\u307F\u8FBC\u307F\u307E\u3057\u305F${mod.handle ? `\uFF08MOD\u300C${mod.name}\u300D\u3092\u91CD\u306D\u3066\u8868\u793A\u4E2D\uFF09` : ""}。左からタイルを選んでください。`);
}

// ---------------------------------------------------------------------------
//  mod.xml + data/tiles/<タイル>.xml（同名で rom を差し替え）+ meshes/...
// MOD フォルダ（%AppData%\Stormworks\data\mods\<名前>）
// ---------------------------------------------------------------------------
const xmlEsc = t => String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
async function tryDir(h, ...names) {
  try {
    for (let n of names) {
      h = await h.getDirectoryHandle(n);
    }
    return h;
  } catch {
    return null;
  }
}

// 吸着しない（自由に点を打つ）：チェックボックス、または Alt を押しているあいだ
// 平行グリッド：カーソルの位置を、近くの線路から 線路の間隔×k（k=1〜3）の平行線へ吸着。線路の上（k=0）は分岐
// 取り付け方が変わったら、置く前のゴーストを作り直す
async function useMod(handle) {
  let name = handle.name;
  let hasXml = false;
  try {
    let t = await (await (await handle.getFileHandle("mod.xml")).getFile()).text();
    hasXml = true;
    let m = t.match(/<mod\b[^>]*\bname="([^"]*)"/);
    if (m) {
      name = m[1];
    }
  } catch {}
  if (!hasXml) {
    if ((await tryDir(handle, "rom")) || (await tryDir(handle, "steamapps"))) {
      throw new Error("ゲーム本体のフォルダが選ばれています。MOD用のフォルダを選んでください。");
    }
    let n = prompt(`\u300C${handle.name}\u300D\u306B\u306F mod.xml \u304C\u3042\u308A\u307E\u305B\u3093\u3002
\u65B0\u3057\u3044MOD\u3068\u3057\u3066\u4F7F\u3044\u307E\u3059\u3002MOD\u306E\u540D\u524D\u3092\u5165\u529B\u3057\u3066\u304F\u3060\u3055\u3044\u3002`, handle.name);
    if (n === null) {
      return false;
    }
    name = n.trim() || handle.name;
    let w = await (await handle.getFileHandle("mod.xml", {
      create: true
    })).createWritable();
    await w.write(`<?xml version="1.0" encoding="UTF-8"?>
<mod name="${xmlEsc(name)}" author="" desc="Stormworks \u30B9\u30BF\u30F3\u30D7\u30A8\u30C7\u30A3\u30BF\u3067\u4F5C\u6210"/>
`);
    await w.close();
  }
  let idx = new Map();
  let meshes = await tryDir(handle, "meshes");
  if (meshes) {
    await walkDir(meshes, "meshes", idx, "mod");
  }
  let tiles = await tryDir(handle, "data", "tiles");
  if (tiles) {
    await walkDir(tiles, "data/tiles", idx, "mod");
  }
  Object.assign(mod, {
    handle,
    name,
    index: idx
  });
  kv.set("mod", handle);
  let rb = $("btnModResume");
  if (rb) {
    rb.hidden = true;
  }
  let cur = state.tile && state.tile.path;
  applyIndex();
  if (cur && !state.dirty) {
    await loadTile(cur);
  }
  return true;
}

async function openMod() {
  if (!window.showDirectoryPicker) {
    alert("このブラウザでは MOD フォルダへの保存ができません。Chrome か Edge で開いてください。");
    return;
  }
  if (!romIndex) {
    alert("先に「フォルダを開く」で Stormworks のフォルダを開いてください。");
    return;
  }
  let h;
  try {
    h = await window.showDirectoryPicker({
      id: "swmod",
      mode: "readwrite"
    });
  } catch (e) {
    if (e.name !== "AbortError") {
      alert("フォルダを開けませんでした: " + e.message);
    }
    return;
  }
  try {
    await useMod(h);
  } catch (e) {
    alert(e.message);
    setStatus(e.message);
  }
}

async function app_GS() {
  if (!mod.handle || state.dirty && !confirm("保存していない変更があります。MOD を外すと、開いているタイルを ROM から読み直します。よろしいですか？")) {
    return;
  }
  let tile = state.tile && state.tile.path;
  Object.assign(mod, {
    handle: null,
    name: "",
    index: new Map()
  });
  await kv.del("mod");
  let elBtnModResume = $("btnModResume");
  if (elBtnModResume) {
    elBtnModResume.hidden = true;
  }
  applyIndex();
  if (tile && getEntry(tile)) {
    await loadTile(getEntry(tile).path);
  }
  setStatus("MOD を外しました。ROM のタイルを表示しています（保存は「ROMに直接書き出す」か、XML の書き出し）");
}

function updateModUi() {
  let has = !!mod.handle;
  $("modName").textContent = has ? `MOD: ${mod.name}` : "MOD未選択";
  $("modName").classList.toggle("on", has);
  if ($("btnModClose")) {
    $("btnModClose").hidden = !has;
  }
  $("btnSave").textContent = has ? "💾 MODに保存" : "💾 XMLを書き出す";
  $("btnSave").title = has ? `MOD\u300C${mod.name}\u300D\u306E data/tiles \u306B\u76F4\u63A5\u4FDD\u5B58\u3057\u307E\u3059` : "保存先を選んで XML を書き出します";
}

let tgt = null;
const targetMod = () => ({
  kind: "mod",
  handle: mod.handle,
  index: mod.index,
  src: "mod",
  label: `MOD\u300C${mod.name}\u300D`
});
const targetRom = () => ({
  kind: "rom",
  handle: romDir,
  index: romIndex,
  src: "rom",
  label: "ROM"
});
async function ensureWritable(t) {
  if ((await t.handle.queryPermission({
    mode: "readwrite"
  })) !== "granted" && (await t.handle.requestPermission({
    mode: "readwrite"
  })) !== "granted") {
    throw new Error(`${t.label} \u3078\u306E\u66F8\u304D\u8FBC\u307F\u304C\u8A31\u53EF\u3055\u308C\u307E\u305B\u3093\u3067\u3057\u305F`);
  }
}

async function saveToMod(text, fileName) {
  await ensureWritable(tgt);
  await writeModFile("data/tiles/" + fileName, text);
}

// ---------------------------------------------------------------------------
// タイル一覧と読み込み
// ---------------------------------------------------------------------------
const baseName = p => p.split("/").pop().replace(/\.(xml|mesh)$/i, "");
const TILE_CATS = [["mainland", "メインランド", /^(mega_island|mainland)/i], ["megaland", "メガランド（乾燥大陸）", /^arid_island/i], ["arctic", "北極", /^(arctic|ice_shelf)/i], ["moon", "月面", /^moon/i], ["islands", "島しょ", /^island/i], ["other", "海・その他", /./]];
const catOpen = new Set(["mainland"]);
function tileCat(n) {
  return TILE_CATS.find(c => c[2].test(n))[0];
}

function renderTileList() {
  let q = $("tileSearch").value.trim().toLowerCase();
  let list = $("tileList");
  list.textContent = "";
  let groups = new Map(TILE_CATS.map(c => [c[0], []]));
  let byPlace = q ? new Set(places_t_(q).map(x => x.tile)) : null;
  for (let p of tilePaths) {
    let n = baseName(p);
    if (!q || n.toLowerCase().includes(q) || byPlace.has(n)) {
      groups.get(tileCat(n)).push(p);
    }
  }
  for (let [key, label] of TILE_CATS) {
    let arr = groups.get(key);
    if (!arr.length) {
      continue;
    }
    let det = document.createElement("details");
    det.className = "cat";
    det.open = !!q || catOpen.has(key) || arr.some(p => state.tile && state.tile.path === p);
    det.ontoggle = () => {
      if (det.open) {
        catOpen.add(key);
      } else {
        catOpen.delete(key);
      }
    };
    let sum = document.createElement("summary");
    let nMod = arr.filter(p => getEntry(p)?.src === "mod").length;
    sum.innerHTML = `${label} <span>${arr.length}${nMod ? ` \u30FB\u25CF${nMod}` : ""}</span>`;
    det.appendChild(sum);
    renderTileItems(det, arr);
    list.appendChild(det);
  }
}

function renderTileItems(container, arr) {
  let frag = document.createDocumentFragment();
  for (let p of arr) {
    let n = baseName(p);
    let d = document.createElement("div");
    let modded = getEntry(p)?.src === "mod";
    d.className = "tile" + (state.tile && state.tile.path === p ? " active" : "") + (modded ? " modded" : "");
    let pl = placesPlaces(n);
    d.textContent = (modded ? "● " : "") + n;
    if (pl) {
      let sp = document.createElement("span");
      sp.className = "plabel";
      sp.textContent = " " + pl;
      d.appendChild(sp);
    }
    d.title = (modded ? `${p}\uFF08MOD\u3067\u5DEE\u3057\u66FF\u3048\u4E2D\uFF09` : p) + (pl ? `
${pl}` : "");
    d.onclick = () => loadTile(p);
    frag.appendChild(d);
  }
  container.appendChild(frag);
}
$("tileSearch").oninput = renderTileList;
function disposeChildren(group) {
  while (group.children.length) {
    group.remove(group.children[0]);
  }
}

// ブラウザ（localStorage）に保存し、MOD／ROM に保存するときは meshes/sw_roads/<タイル>_roads.json にも書く
// ---- 生成した道路の記録（タイルごと）：既存の道路につなぐときの吸着に使う ----
async function loadTile(path) {
  if (state.dirty && !confirm("書き出していない変更があります。破棄して別のタイルを開きますか？")) {
    return;
  }
  let token = ++state.loadToken;
  exitStamp();
  select(null);
  if (state.railDraw) {
    setRailDraw(false);
  }
  if (state.platDraw) {
    setPlatDraw(false);
  }
  disposeChildren(tileGroup);
  disposeChildren(placedGroup);
  clearGims();
  clearRailPreview();
  state.railFiles.clear();
  state.undo = [];
  state.nextId = 1;
  clearParts();
  state.terrain = null;
  state.trees = null;
  state.roadPoints = [];
  state.roadSel = -1;
  state.trackPts = [];
  state.roadPtsStash = [];
  chainCache = null;
  state.platPts = [];
  state.platHist = [];
  state.platforms = [];
  state.roadLog = [];
  updateRoadPreview();
  let text = await (await getEntry(path).get()).text();
  state.tile = {
    path,
    name: baseName(path),
    text
  };
  {
    let pf = polesFlags(text);
    if (pf) {
      $("railPoles").checked = pf.n;
      $("railPolesOld").checked = pf.o;
    }
  }
  try {
    localStorage.setItem("sw-last-tile", path);
  } catch {}
  clearDirty();
  renderTileList();
  $("btnSave").disabled = false;
  $("btnSaveRom").disabled = !romDir;
  $("btnRomBackup").disabled = false;
  let block = text.match(/<meshes>([\s\S]*?)<\/meshes>/);
  let items = [];
  if (block) {
    for (let m of block[1].matchAll(/<mesh\b([^>]*?)(?:\/>|>([\s\S]*?)<\/mesh>)/g)) {
      let a = parseAttrs(m[1]);
      let tf = (m[2] || "").match(/<transform\b([^>]*?)\/?>/);
      items.push({
        id: a.id || "",
        file: a.file_name || "",
        te: attrsToElements(tf ? tf[1] : "")
      });
    }
  }
  let done = 0;
  let missing = 0;
  setStatus(`${state.tile.name} \u3092\u8AAD\u307F\u8FBC\u307F\u4E2D\u2026 0/${items.length}`);
  await Promise.all(items.map(async it => {
    // 仕掛けのメッシュ（あとでまとめて読み戻す）
    if (!/^swe\d+_/.test(it.id)) {
      if (it.id.startsWith("stamp_")) {
        await addPlaced(it.file, it.te, it.id, token, stampHadLogic(text, it));
        let n = parseInt(it.id.slice(6), 10);
        if (n >= state.nextId) {
          state.nextId = n + 1;
        }
      } else {
        try {
          let g = await getGeometry(it.file);
          if (token !== state.loadToken) {
            return;
          }
          let mesh = new THREE.Mesh(g, MATS);
          applyElements(mesh, it.te);
          mesh.userData = {
            id: it.id,
            file: it.file,
            te0: [...it.te],
            existing: true
          };
          tileGroup.add(mesh);
        } catch {
          missing++;
        }
      }
      done++;
      if (token === state.loadToken) {
        setStatus(`${state.tile.name} \u3092\u8AAD\u307F\u8FBC\u307F\u4E2D\u2026 ${done}/${items.length}`);
      }
    }
  }));
  if (token !== state.loadToken) {
    return;
  }
  let nGim = await loadGimsFrom(text);
  if (token === state.loadToken) {
    await loadTrees(path, token);
    await loadRoadLog(token);
    identifyTerrain(items);
    fitView();
    updateRailUi();
    if ($("wireOn").checked) {
      updateWire();
    }
    if (state.mode === "road" || $("contourOn").checked) {
      refreshTerrainView();
    }
    setStatus(`${state.tile.name}\uFF1A\u30E1\u30C3\u30B7\u30E5 ${tileGroup.children.length} \u500B${placedGroup.children.length ? ` \uFF0F \u914D\u7F6E\u6E08\u307F\u30B9\u30BF\u30F3\u30D7 ${placedGroup.children.length} \u500B` : ""}${nGim ? ` \uFF0F \u4ED5\u639B\u3051 ${nGim} \u500B` : ""}${missing ? ` \uFF0F \u898B\u3064\u304B\u3089\u306A\u3044\u30E1\u30C3\u30B7\u30E5 ${missing} \u500B` : ""}`);
  }
}

async function loadTrees(tilePath, token) {
  let e = getEntry(tilePath.replace(/\.xml$/i, "_instances.xml"));
  if (!e) {
    return;
  }
  let t = await (await e.get()).text();
  if (token === state.loadToken) {
    state.trees = {
      text: t,
      orig: t,
      changed: false
    };
    renderTrees(t);
  }
}

function renderTrees(t) {
  tileGroup.children.filter(c => c.userData.trees).forEach(c => tileGroup.remove(c));
  let pts = [];
  for (let m of t.matchAll(/<p\b([^>]*)\/?>/g)) {
    let a = parseAttrs(m[1]);
    pts.push(+a.x || 0, (+a.y || 0) + 2, +a.z || 0);
  }
  if (!pts.length) {
    return;
  }
  let g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
  let p = new THREE.Points(g, new THREE.PointsMaterial({
    color: 3112242,
    size: 4
  }));
  p.userData.trees = true;
  p.raycast = () => {};
  tileGroup.add(p);
}

function fitView(obj) {
  let box = new THREE.Box3().setFromObject(obj || tileGroup);
  if (box.isEmpty()) {
    controls.target.set(0, 0, 0);
    camera.position.set(400, 350, -400);
    return;
  }
  let c = box.getCenter(new THREE.Vector3());
  let s = box.getSize(new THREE.Vector3());
  let d = Math.max(s.x, s.y, s.z, obj ? 4 : 50);
  controls.target.copy(c);
  camera.position.copy(c).add(new THREE.Vector3(0.55, 0.5, 0.65).multiplyScalar(d * 1.1));
}

// ---------------------------------------------------------------------------
// アセットパレット（サムネイル付き）
// ---------------------------------------------------------------------------
const PART_RE = /^(component_|arrow_|equipment_|animal_|fx_|axis_|grid_|lightning|cloud_|dynamic_|modular_|geiger|meteor|ash_)/i;
const SKIP_DIRS = new Set(["clouds", "fish"]);
function categoryOf(n) {
  let t = n.split("/");
  if (t.length > 2) {
    return t[1];
  } else {
    return "(meshes 直下)";
  }
}

function buildCategoryOptions() {
  let cats = new Map();
  for (let p of meshPaths) {
    let c = categoryOf(p);
    cats.set(c, (cats.get(c) || 0) + 1);
  }
  let sel = $("assetCat");
  sel.textContent = "";
  sel.add(new Option(`\u3059\u3079\u3066 (${meshPaths.length})`, ""));
  for (let [c, n] of [...cats].sort((x, y) => x[0] === "sw_town" ? -1 : y[0] === "sw_town" ? 1 : x[0].localeCompare(y[0]))) {
    sel.add(new Option(c === "sw_town" ? `\u{1F3E0} \u30AA\u30EA\u30B8\u30CA\u30EB\uFF1A\u8857\u306E\u5EFA\u7269 (${n})` : `${c} (${n})`, c));
  }
}

const PAGE = 240;
let assetShown = PAGE;
let assetFiltered = [];
function filterAssets() {
  let q = $("assetSearch").value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  let cat = $("assetCat").value;
  let hide = $("hideParts").checked;
  return meshPaths.filter(p => {
    let c = categoryOf(p);
    let n = baseName(p).toLowerCase();
    if (cat && c !== cat || hide && (PART_RE.test(n) || SKIP_DIRS.has(c))) {
      return false;
    } else {
      return q.every(w => n.includes(w));
    }
  });
}

function renderAssetGrid(keepCount) {
  if (!keepCount) {
    assetShown = PAGE;
  }
  assetFiltered = filterAssets();
  let gridEl = $("assetGrid");
  gridEl.textContent = "";
  thumbObserver.disconnect();
  let frag = document.createDocumentFragment();
  for (let p of assetFiltered.slice(0, assetShown)) {
    frag.appendChild(makeCard(p));
  }
  if (assetFiltered.length > assetShown) {
    let b = document.createElement("button");
    b.id = "assetMore";
    b.textContent = `\u3055\u3089\u306B\u8868\u793A\uFF08\u6B8B\u308A ${assetFiltered.length - assetShown} \u4EF6\uFF09`;
    b.onclick = () => {
      assetShown += PAGE;
      renderAssetGrid(true);
    };
    frag.appendChild(b);
  }
  if (!assetFiltered.length) {
    let d = document.createElement("div");
    d.className = "muted";
    d.style.gridColumn = "1/-1";
    d.textContent = "該当するモデルがありません";
    frag.appendChild(d);
  }
  gridEl.appendChild(frag);
}

function makeCard(p) {
  let d = document.createElement("div");
  d.className = "card" + (state.stamp && state.stamp.path === p ? " active" : "");
  d.dataset.path = p;
  d.title = p;
  let cv = document.createElement("canvas");
  cv.width = cv.height = 184;
  let cached = thumbCache.get(p);
  if (cached) {
    cv.getContext("2d").drawImage(cached, 0, 0);
  } else {
    thumbObserver.observe(d);
  }
  let s = document.createElement("span");
  let tn = townName(p);
  let tt = tn && TOWN.find(t => t[0] === tn);
  s.textContent = tt ? tt[1] : baseName(p);
  if (tt) {
    d.title = `${tt[1]}\uFF08\u30AA\u30EA\u30B8\u30CA\u30EB\u30A2\u30BB\u30C3\u30C8\uFF1A${p}\uFF09`;
  }
  d.append(cv, s);
  d.onclick = () => startStamp(p);
  return d;
}

let assetTimer = 0;
$("assetSearch").oninput = () => {
  clearTimeout(assetTimer);
  assetTimer = setTimeout(() => renderAssetGrid(), 150);
};
$("assetCat").onchange = () => renderAssetGrid();
$("hideParts").onchange = () => renderAssetGrid();
const thumbCache = new Map();
// path -> canvas
const thumbRenderer = new THREE.WebGLRenderer({
  antialias: true,
  alpha: true,
  preserveDrawingBuffer: true
});
thumbRenderer.setSize(184, 184, false);
const thumbScene = new THREE.Scene();
thumbScene.add(new THREE.HemisphereLight(16777215, 4871520, 1.8));
const tsun = new THREE.DirectionalLight(16777215, 1.4);
tsun.position.set(0.6, 1, 0.8);
thumbScene.add(tsun);
const thumbCam = new THREE.PerspectiveCamera(30, 1, 0.01, 50000);
const thumbQueue = [];
let thumbBusy = false;
const thumbObserver = new IntersectionObserver(entries => {
  for (let en of entries) {
    if (en.isIntersecting) {
      thumbObserver.unobserve(en.target);
      thumbQueue.push(en.target);
    }
  }
  pumpThumbs();
}, {
  root: $("assetGrid"),
  rootMargin: "200px"
});
async function pumpThumbs() {
  if (!thumbBusy) {
    for (thumbBusy = true; thumbQueue.length;) {
      let card = thumbQueue.shift();
      if (!card.isConnected) {
        continue;
      }
      let p = card.dataset.path;
      try {
        let key = p.toLowerCase();
        let wasCached = geomCache.has(key);
        let g = await getGeometry(p);
        let m = new THREE.Mesh(g, MATS);
        m.scale.z = -1;
        thumbScene.add(m);
        let sph = g.boundingSphere;
        let r = Math.max(sph.radius, 0.05);
        let c = sph.center.clone();
        c.z *= -1;
        thumbCam.position.copy(c).add(new THREE.Vector3(1, 0.75, 1.1).normalize().multiplyScalar(r / Math.sin(THREE.MathUtils.degToRad(15)) * 1.05));
        thumbCam.near = r / 100;
        thumbCam.far = r * 100;
        thumbCam.updateProjectionMatrix();
        thumbCam.lookAt(c);
        thumbRenderer.render(thumbScene, thumbCam);
        thumbScene.remove(m);
        let store = document.createElement("canvas");
        store.width = store.height = 184;
        store.getContext("2d").drawImage(thumbRenderer.domElement, 0, 0);
        thumbCache.set(p, store);
        card.querySelector("canvas").getContext("2d").drawImage(store, 0, 0);
        // 大きいものはメモリ節約
        if (!wasCached && g.attributes.position.count > 20000) {
          geomCache.delete(key);
          g.dispose();
        }
      } catch {
        let ctx = card.querySelector("canvas").getContext("2d");
        ctx.fillStyle = "#7a3a33";
        ctx.font = "22px sans-serif";
        ctx.fillText("読込失敗", 40, 100);
      }
      await new Promise(r => setTimeout(r, 0));
    }
    thumbBusy = false;
  }
}

// ---------------------------------------------------------------------------
// スタンプ配置
// ---------------------------------------------------------------------------
async function startStamp(path) {
  if (!state.tile) {
    setStatus("先に左の一覧からタイルを開いてください");
    return;
  }
  exitStamp();
  select(null);
  let g = await getGeometry(path).catch(e => {
    setStatus(e.message);
    return null;
  });
  if (!g) {
    return;
  }
  let ghost = new THREE.Mesh(g, ghostMats);
  ghost.rotation.order = "YXZ";
  ghost.rotation.y = state.stampRot;
  ghost.visible = false;
  ghost.raycast = () => {};
  root.add(ghost);
  state.stamp = {
    path,
    ghost
  };
  document.querySelectorAll(".card.active").forEach(c => c.classList.remove("active"));
  let card = document.querySelector(`.card[data-path="${CSS.escape(path)}"]`);
  if (card) {
    card.classList.add("active");
  }
  let badge = $("modeBadge");
  badge.style.display = "block";
  badge.textContent = `\u30B9\u30BF\u30F3\u30D7: ${baseName(path)}\uFF08\u30AF\u30EA\u30C3\u30AF\u3067\u914D\u7F6E\uFF0FEsc\u3067\u7D42\u4E86\uFF09`;
  canvas.focus();
  updateHover();
}

function exitStamp() {
  if (state.stamp) {
    root.remove(state.stamp.ghost);
    state.stamp = null;
    $("modeBadge").style.display = "none";
    document.querySelectorAll(".card.active").forEach(c => c.classList.remove("active"));
    // ギズモを再表示
    if (state.selected) {
      select(state.selected);
    }
  }
}

// モデルの基準点と見た目の中心のずれ（回転込み、XZのみ）
function centerOffset(geom, quat) {
  let bb = geom.boundingBox;
  return new THREE.Vector3((bb.min.x + bb.max.x) / 2, 0, (bb.min.z + bb.max.z) / 2).applyQuaternion(quat);
}

function visualCenter(obj) {
  let bb = obj.geometry.boundingBox;
  return obj.localToWorld(bb.getCenter(new THREE.Vector3())).applyMatrix4(new THREE.Matrix4().copy(root.matrixWorld).invert());
}

const raycaster = new THREE.Raycaster();
const mouse = new THREE.Vector2();
let mouseInside = false;
let app_of = false;
const snapVal = () => $("snapOn").checked ? parseFloat($("snapSize").value) : 0;
let snap = (v, s) => s ? Math.round(v / s) * s : v;
function pickSurface() {
  raycaster.setFromCamera(mouse, camera);
  let targets = [tileGroup, placedGroup];
  if (sea.visible) {
    targets.push(sea);
  }
  let hits = raycaster.intersectObjects(targets, true);
  if (hits.length) {
    return root.worldToLocal(hits[0].point.clone());
  }
  // 何もない場合は高さ0の平面
  let plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
  let p = new THREE.Vector3();
  if (raycaster.ray.intersectPlane(plane, p)) {
    return root.worldToLocal(p);
  } else {
    return null;
  }
}

let chainCache = null;
// 線路を引くときの、既存の線路の鎖（worldChains）の控え
const drawing = () => state.mode === "road" || state.mode === "rail" && !!state.railDraw;
const railDrawing = () => state.mode === "rail" && !!state.railDraw;
const platDrawing = () => state.mode === "rail" && !!state.platDraw;
function updateHover() {
  app_of = false;
  if (!mouseInside || !state.tile) {
    return;
  }
  let p = pickSurface();
  $("coords").textContent = p ? `X ${p.x.toFixed(2)}  Y ${p.y.toFixed(2)}  Z ${p.z.toFixed(2)}` : "—";
  if (platDrawing()) {
    updatePlatCursor(p);
  } else if (railDrawing()) {
    updateRailCursor(p);
  } else {
    updateSnapGhost(p);
  }
  if (state.mode === "terrain" && !stroke && !isRepair()) {
    updateBrushCursor(p);
  }
  if (state.mode === "terrain" && isRepair() && !vdrag) {
    repairHover();
  }
  if (state.gimPlace) {
    updateGimGhost();
    return;
  }
  if (!state.stamp) {
    return;
  }
  let gh = state.stamp.ghost;
  if (!p) {
    gh.visible = false;
    return;
  }
  let s = snapVal();
  // セット：基準点（底の中心）をカーソルに
  if (state.stamp.prefab) {
    gh.position.set(snap(p.x, s), p.y, snap(p.z, s));
    gh.visible = true;
    return;
  }
  let off = centerOffset(gh.geometry, gh.quaternion);
  gh.position.set(snap(p.x - off.x, s), p.y, snap(p.z - off.z, s));
  if ($("groundOn").checked) {
    gh.position.y = p.y - gh.geometry.boundingBox.min.y;
  }
  gh.visible = true;
}

let hoverShift = false;
canvas.addEventListener("pointermove", e => {
  hoverShift = e.shiftKey && state.mode === "road";
  let r = canvas.getBoundingClientRect();
  mouse.set((e.clientX - r.left) / r.width * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  mouseInside = true;
  if (!app_of) {
    app_of = true;
    requestAnimationFrame(updateHover);
  }
});
canvas.addEventListener("pointerleave", () => {
  mouseInside = false;
  snapGhost.visible = false;
  if (state.stamp) {
    state.stamp.ghost.visible = false;
  }
  if (state.gimPlace) {
    state.gimPlace.ghost.visible = false;
  }
});
controls.addEventListener("change", () => {
  if ((state.stamp || state.gimPlace || drawing() || platDrawing() || state.mode === "terrain") && mouseInside && !app_of) {
    app_of = true;
    requestAnimationFrame(updateHover);
  }
});
// ---------------------------------------------------------------------------
// 地形の編集（頂点の高さだけを動かすブラシ）
// ---------------------------------------------------------------------------
state.brush = "raise";
const brushCursor = new THREE.LineLoop(new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute(new Float32Array(195), 3)), new THREE.LineBasicMaterial({
  color: 16765773,
  depthTest: false,
  transparent: true
}));
brushCursor.renderOrder = 10;
brushCursor.visible = false;
brushCursor.frustumCulled = false;
root.add(brushCursor);
const REPAIR = ["vmove", "split", "fill", "paint", "collapse"];
const isRepair = (b = state.brush) => REPAIR.includes(b);
// ---------------------------------------------------------------------------
// 補修：頂点を動かす・辺を分割・面を埋める・面を塗る
// ---------------------------------------------------------------------------
function setBrush(b) {
  state.brush = b;
  document.querySelectorAll(".tbrush").forEach(el => el.classList.toggle("on", el.dataset.b === b));
  state.rep = {
    selV: -1,
    edges: [],
    hover: null
  };
  if (isRepair(b)) {
    brushCursor.visible = false;
    if (!$("wireOn").checked) {
      $("wireOn").checked = true;
      updateWire();
    }
  }
  $("tPaintRow").style.display = b === "paint" ? "" : "none";
  $("tVert").hidden = true;
  if (b === "paint") {
    buildPalette();
  }
  let tip = {
    vmove: "頂点をクリックで選択 → ドラッグで上下（Shift＋ドラッグで水平）、PageUp/PageDown で ±0.5m",
    split: "辺をクリックすると、その位置で辺を分けます",
    fill: "穴の縁（赤）の辺を 3 本選ぶと面を張ります。隣り合う 2 本を選んで Enter でも張れます",
    collapse: "飛び出した辺をクリック：クリックした側の端点（緑）に寄せて辺をつぶします。Shift＋クリック：その辺に接する面を消します（穴は「面を埋める」で張れます）",
    paint: "面をクリック・ドラッグで塗ります。Alt＋クリックで面の色を拾います"
  }[b];
  $("tRepInfo").hidden = !tip;
  if (tip) {
    $("tRepInfo").textContent = tip;
  }
  drawRepair();
}
document.querySelectorAll(".tbrush").forEach(el => {
  el.onclick = () => setBrush(el.dataset.b);
});
$("tRate").oninput = () => {
  $("tRateV").textContent = $("tRate").value;
};
$("tPick").onclick = () => {
  state.pickFlat = true;
  setStatus("地形をクリックすると、その場所の高さを「平坦にする高さ」にします");
};
$("tUndo").onclick = () => undoRoad();
function updateBrushCursor(p) {
  let T = state.terrain;
  if (state.mode !== "terrain" || !p || !T || !T.idx) {
    brushCursor.visible = false;
    return;
  }
  let r = +$("tRadius").value || 30;
  let a = brushCursor.geometry.attributes.position;
  for (let i = 0; i <= 64; i++) {
    let th = i / 64 * Math.PI * 2;
    let x = p.x + Math.cos(th) * r;
    let z = p.z + Math.sin(th) * r;
    a.setXYZ(i, x, T.idx.height(x, z, p.y) + 0.4, z);
  }
  a.needsUpdate = true;
  brushCursor.visible = true;
  brushCursor.material.color.set(state.brush === "lower" ? 6730751 : state.brush === "flatten" ? 16777215 : state.brush === "smooth" ? 9305994 : 16765773);
}

// 隣のタイルとの境目（タイルの外周）の頂点は動かさない（隙間ができないように）
function edgeLockedFn() {
  let T = state.terrain;
  return (x, z) => T.parts.some(pt => {
    let lx = Math.abs(x - pt.ox);
    let lz = Math.abs(z - pt.oz);
    return Math.abs(lx - TILE / 2) < 0.5 && lz <= TILE / 2 + 0.5 || Math.abs(lz - TILE / 2) < 0.5 && lx <= TILE / 2 + 0.5;
  });
}

function getSculpt() {
  let T = state.terrain;
  if (!state.sculpt || state.sculpt.soup !== T.soup || state.sculpt.railKeep !== ($("rRail").value === "keep")) {
    if (!T.idx || !T.idx.an) {
      T.idx = TerrainIndex.ground(T.soup);
    }
    state.sculpt = new Sculpt(T.soup, T.idx.an, {
      lockRail: $("rRail").value === "keep",
      edgeLocked: edgeLockedFn()
    });
    state.sculpt.railKeep = $("rRail").value === "keep";
  }
  return state.sculpt;
}

function updateTerrInfo() {
  let T = state.terrain;
  let el = $("tInfo");
  if (!el) {
    return;
  }
  if (!T || !T.soup) {
    el.textContent = "頂点: —";
    return;
  }
  let S = state.mode === "terrain" ? getSculpt() : null;
  let nl = 0;
  if (S) {
    for (let i = 0; i < S.n; i++) {
      nl += S.lock[i];
    }
  }
  el.textContent = S ? `\u9802\u70B9 ${S.n}\uFF08\u52D5\u304B\u305B\u306A\u3044\u9802\u70B9 ${nl}\uFF09\uFF0F \u4E09\u89D2\u5F62 ${S.T}` : "";
  updateUndoBtn();
}

let stroke = null;
canvas.addEventListener("pointerdown", async e => {
  if (state.mode !== "terrain" || e.button !== 0 || e.ctrlKey || e.metaKey) {
    return;
  }
  let T = state.terrain;
  if (!T || !T.soup) {
    return;
  }
  let r = canvas.getBoundingClientRect();
  mouse.set((e.clientX - r.left) / r.width * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  if (isRepair()) {
    repairDown(e);
    return;
  }
  let p = pickSurface();
  if (!p) {
    return;
  }
  // 視点は動かさない（Ctrl＋ドラッグで回す）
  controls.enabled = false;
  if (e.altKey || state.pickFlat) {
    state.pickFlat = false;
    $("tFlatY").value = p.y.toFixed(1);
    setBrush("flatten");
    setStatus(`\u5E73\u5766\u306B\u3059\u308B\u9AD8\u3055\u3092 ${p.y.toFixed(1)} m \u306B\u3057\u307E\u3057\u305F`);
    stroke = {
      pickOnly: true
    };
    return;
  }
  let S = getSculpt();
  // 取り消し用：今の地形を写して履歴へ（この後はその場で書き換える）
  let old = cloneSoup(T.soup);
  T.hist = T.hist || [];
  T.hist.push({
    label: "terrain",
    soup: old,
    trees: state.trees ? {
      ...state.trees
    } : null,
    ptrees: T.parts.map(pt => pt.trees ? {
      ...pt.trees
    } : null),
    log: JSON.stringify(state.roadLog),
    tun: JSON.stringify(state.tunnels || []),
    points: JSON.parse(JSON.stringify(state.roadPoints))
  });
  if (T.hist.length > 30) {
    T.hist.shift();
  }
  stroke = {
    S,
    old,
    last: performance.now(),
    bb: [Infinity, Infinity, -Infinity, -Infinity],
    moved: 0
  };
  try {
    canvas.setPointerCapture(e.pointerId);
  } catch {}
  requestAnimationFrame(strokeTick);
}, {
  capture: true
});
function strokeTick() {
  if (!stroke || stroke.pickOnly) {
    return;
  }
  let now = performance.now();
  let dt = Math.min(0.06, (now - stroke.last) / 1000);
  stroke.last = now;
  let p = pickSurface();
  if (p) {
    let r = +$("tRadius").value || 30;
    let rate = +$("tRate").value || 6;
    let n = stroke.S.apply(state.brush, p.x, p.z, r, rate, dt, +$("tFlatY").value || 0);
    if (n) {
      stroke.moved += n;
      stroke.S.commit();
      let bb = stroke.bb;
      bb[0] = Math.min(bb[0], p.x - r);
      bb[1] = Math.min(bb[1], p.z - r);
      bb[2] = Math.max(bb[2], p.x + r);
      bb[3] = Math.max(bb[3], p.z + r);
      showTerrain();
    }
    updateBrushCursor(p);
  }
  requestAnimationFrame(strokeTick);
}
window.addEventListener("pointerup", () => {
  if (!stroke) {
    return;
  }
  let st = stroke;
  stroke = null;
  controls.enabled = true;
  if (st.pickOnly) {
    return;
  }
  let T = state.terrain;
  if (!st.moved) {
    T.hist.pop();
    updateUndoBtn();
    return;
  }
  let oldIdx = new TerrainIndex(st.old, 16, t => T.idx.an.comp[t] === T.idx.an.ground && T.idx.an.ny[t] > 0.05);
  T.idx = TerrainIndex.ground(T.soup);
  T.modified = true;
  // 頂点の対応は変わらない（作り直さない）
  state.sculpt.soup = T.soup;
  let bb = st.bb;
  // 木の高さを地面の変化に合わせる
  let treeN = 0;
  if ($("tTrees").checked) {
    for (let pt of T.parts) {
      let tr = pt.primary ? state.trees : pt.trees;
      if (!tr) {
        continue;
      }
      let g = shiftInstancesY(tr.text, (x, z) => {
        let wx = x + pt.ox;
        let wz = z + pt.oz;
        if (wx < bb[0] || wx > bb[2] || wz < bb[1] || wz > bb[3]) {
          return null;
        }
        let h0 = oldIdx.height(wx, wz, null);
        let h1 = T.idx.height(wx, wz, null);
        if (h0 === null || h1 === null) {
          return null;
        } else {
          return h1 - h0;
        }
      });
      if (g.moved) {
        tr.text = g.text;
        tr.changed = true;
        treeN += g.moved;
        if (pt.primary) {
          renderTrees(g.text);
        } else {
          renderPartTrees(pt);
        }
      }
    }
  }
  T.dirtyParts = T.dirtyParts || new Set();
  for (let pt of T.parts) {
    if (bb[2] > pt.ox - TILE / 2 && bb[0] < pt.ox + TILE / 2 && bb[3] > pt.oz - TILE / 2 && bb[1] < pt.oz + TILE / 2) {
      T.dirtyParts.add(pt.name);
    }
  }
  markDirty();
  updateMeshStats();
  updateUndoBtn();
  setStatus(`\u5730\u5F62\u3092\u7DE8\u96C6\u3057\u307E\u3057\u305F\uFF08\u9802\u70B9\u3092\u52D5\u304B\u3057\u305F\u56DE\u6570 ${st.moved}${treeN ? `\u3001\u6728 ${treeN} \u672C\u306E\u9AD8\u3055\u3092\u5408\u308F\u305B\u307E\u3057\u305F` : ""}\uFF09\u3002\u4FDD\u5B58\u3059\u308B\u3068\u53CD\u6620\u3055\u308C\u307E\u3059`);
});
state.rep = {
  selV: -1,
  edges: [],
  hover: null
};
state.paintCol = [77, 77, 62];
const repairGroup = new THREE.Group();
root.add(repairGroup);
const MAT_RP = (c, size) => new THREE.PointsMaterial({
  color: c,
  size,
  sizeAttenuation: false,
  depthTest: false,
  transparent: true
});
const MAT_RL = c => new THREE.LineBasicMaterial({
  color: c,
  depthTest: false,
  transparent: true
});
let vdrag = null;
let painting = false;
let repairQueued = false;
const _sv = new THREE.Vector3();
function toScreen(x, y, z) {
  _sv.set(x, y, z);
  root.localToWorld(_sv);
  _sv.project(camera);
  return [(_sv.x + 1) / 2 * canvas.clientWidth, (1 - _sv.y) / 2 * canvas.clientHeight, _sv.z];
}

function mousePx() {
  return [(mouse.x + 1) / 2 * canvas.clientWidth, (1 - mouse.y) / 2 * canvas.clientHeight];
}

function repairCands(S) {
  let p = pickSurface();
  if (!p) {
    return [];
  }
  let R = Math.max(25, camera.position.distanceTo(controls.target) * 0.12);
  return S.within(p.x, p.z, R).map(([v]) => v);
}

function pickV(S) {
  let [mx, my] = mousePx();
  let best = -1;
  let bd = 14;
  for (let v of repairCands(S)) {
    let [sx, sy, sz] = toScreen(S.x[v], S.y[v], S.z[v]);
    if (sz > 1) {
      continue;
    }
    let d = Math.hypot(sx - mx, sy - my);
    if (d < bd) {
      bd = d;
      best = v;
    }
  }
  return best;
}

function pickE(S) {
  let [mx, my] = mousePx();
  let seen = new Set();
  let best = null;
  let bd = 10;
  for (let v of repairCands(S)) {
    for (let t of S.vt[v]) {
      for (let q = 0; q < 3; q++) {
        let a = S.triV[t * 3 + q];
        let b = S.triV[t * 3 + (q + 1) % 3];
        let k = a < b ? a + "_" + b : b + "_" + a;
        if (seen.has(k)) {
          continue;
        }
        seen.add(k);
        let A = toScreen(S.x[a], S.y[a], S.z[a]);
        let B = toScreen(S.x[b], S.y[b], S.z[b]);
        if (A[2] > 1 || B[2] > 1) {
          continue;
        }
        let vx = B[0] - A[0];
        let vy = B[1] - A[1];
        let l2 = vx * vx + vy * vy || 1;
        let u = Math.max(0, Math.min(1, ((mx - A[0]) * vx + (my - A[1]) * vy) / l2));
        let d = Math.hypot(mx - A[0] - vx * u, my - A[1] - vy * u);
        if (d < bd) {
          bd = d;
          best = {
            a,
            b,
            u
          };
        }
      }
    }
  }
  return best;
}

// 穴の縁（三角形が片側にしかない辺）。タイルの外周は除く
function openEdges(S) {
  if (S._open) {
    return S._open;
  }
  let cnt = new Map();
  for (let t = 0; t < S.T; t++) {
    for (let q = 0; q < 3; q++) {
      let a = S.triV[t * 3 + q];
      let b = S.triV[t * 3 + (q + 1) % 3];
      let k = a < b ? a * 10000000 + b : b * 10000000 + a;
      cnt.set(k, (cnt.get(k) || 0) + 1);
    }
  }
  let out = [];
  for (let [k, n] of cnt) {
    if (n === 1) {
      let a = Math.floor(k / 10000000);
      let b = k % 10000000;
      if (!S.vEdge[a] || !S.vEdge[b]) {
        out.push([a, b]);
      }
    }
  }
  return S._open = out;
}

function addLines(pairs, S, color) {
  if (!pairs.length) {
    return;
  }
  let L = [];
  for (let [a, b] of pairs) {
    L.push(S.x[a], S.y[a] + 0.15, S.z[a], S.x[b], S.y[b] + 0.15, S.z[b]);
  }
  let g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(L, 3));
  let l = new THREE.LineSegments(g, MAT_RL(color));
  l.renderOrder = 11;
  l.raycast = () => {};
  repairGroup.add(l);
}

function addPoints(vs, S, color, size = 10) {
  if (!vs.length) {
    return;
  }
  let L = [];
  for (let v of vs) {
    L.push(S.x[v], S.y[v] + 0.15, S.z[v]);
  }
  let g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(L, 3));
  let pt = new THREE.Points(g, MAT_RP(color, size));
  pt.renderOrder = 12;
  pt.raycast = () => {};
  repairGroup.add(pt);
}

function drawRepair() {
  repairGroup.children.forEach(c => {
    c.geometry.dispose();
    c.material.dispose();
  });
  disposeChildren(repairGroup);
  let T = state.terrain;
  if (state.mode !== "terrain" || !isRepair() || !T || !T.soup) {
    return;
  }
  let S = getSculpt();
  let r = state.rep;
  let h = r.hover;
  if (state.brush === "fill") {
    addLines(openEdges(S), S, 16728128);
    addLines(r.edges, S, 16752672);
  }
  if (h && h.e && (addLines([[h.e.a, h.e.b]], S, 16777056), state.brush === "split")) {
    let u = Math.max(0.1, Math.min(0.9, h.e.u));
    let r = [S.x[h.e.a] + (S.x[h.e.b] - S.x[h.e.a]) * u, S.y[h.e.a] + (S.y[h.e.b] - S.y[h.e.a]) * u + 0.15, S.z[h.e.a] + (S.z[h.e.b] - S.z[h.e.a]) * u];
    let g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(r, 3));
    let pt = new THREE.Points(g, MAT_RP(16777056, 9));
    pt.renderOrder = 12;
    repairGroup.add(pt);
  }
  if (h && h.e && state.brush === "collapse") {
    let keep = h.e.u < 0.5 ? h.e.a : h.e.b;
    addPoints([keep], S, 6356864, 12);
    addLines([[h.e.a, h.e.b]], S, 16736320);
  }
  if (h && h.v >= 0) {
    addPoints([h.v], S, S.lock[h.v] ? 16728128 : 16777056, 11);
  }
  if (r.selV >= 0) {
    addPoints([r.selV], S, 16747040, 13);
  }
}

function repairHover() {
  if (!repairQueued) {
    repairQueued = true;
    requestAnimationFrame(() => {
      repairQueued = false;
      let T = state.terrain;
      if (!T || !T.soup || !isRepair()) {
        return;
      }
      let S = getSculpt();
      let b = state.brush;
      state.rep.hover = b === "vmove" ? {
        v: pickV(S)
      } : b === "split" || b === "fill" || b === "collapse" ? {
        e: pickE(S)
      } : null;
      drawRepair();
    });
  }
}

// 三角形の集まり（soup）から、番号の集合 rm の三角形を除く
function removeTris(q, rm) {
  let T = q.pos.length / 9;
  let n = T - rm.size;
  let pos = new Float32Array(n * 9);
  let col = new Uint8Array(n * 9);
  let nor = new Float32Array(n * 9);
  let o = 0;
  for (let t = 0; t < T; t++) {
    if (!rm.has(t)) {
      pos.set(q.pos.subarray(t * 9, t * 9 + 9), o);
      col.set(q.col.subarray(t * 9, t * 9 + 9), o);
      nor.set(q.nor.subarray(t * 9, t * 9 + 9), o);
      o += 9;
    }
  }
  return {
    ...q,
    pos,
    col,
    nor
  };
}

// 位置 D の頂点を位置 K に寄せる（辺をつぶす）。つぶれた三角形は除き、動いた三角形の法線は向きを保って計算し直す
function collapseVertex(q, D, K) {
  let pos = q.pos.slice();
  let nor = q.nor.slice();
  let T = pos.length / 9;
  let rm = new Set();
  let eq = (o, P) => Math.abs(pos[o] - P[0]) < 0.0001 && Math.abs(pos[o + 1] - P[1]) < 0.0001 && Math.abs(pos[o + 2] - P[2]) < 0.0001;
  for (let t = 0; t < T; t++) {
    let o = t * 9;
    let moved = false;
    for (let k = 0; k < 3; k++) {
      if (eq(o + k * 3, D)) {
        pos[o + k * 3] = K[0];
        pos[o + k * 3 + 1] = K[1];
        pos[o + k * 3 + 2] = K[2];
        moved = true;
      }
    }
    if (!moved) {
      continue;
    }
    let ax = pos[o + 3] - pos[o];
    let ay = pos[o + 4] - pos[o + 1];
    let az = pos[o + 5] - pos[o + 2];
    let bx = pos[o + 6] - pos[o];
    let by = pos[o + 7] - pos[o + 1];
    let bz = pos[o + 8] - pos[o + 2];
    let nx = ay * bz - az * by;
    let ny = az * bx - ax * bz;
    let nz = ax * by - ay * bx;
    let l = Math.hypot(nx, ny, nz);
    if (l < 0.000001) {
      rm.add(t);
      continue;
    }
    nx /= l;
    ny /= l;
    nz /= l;
    if (nx * nor[o] + ny * nor[o + 1] + nz * nor[o + 2] < 0) {
      nx = -nx;
      ny = -ny;
      nz = -nz;
    }
    for (let k = 0; k < 3; k++) {
      nor[o + k * 3] = nx;
      nor[o + k * 3 + 1] = ny;
      nor[o + k * 3 + 2] = nz;
    }
  }
  return {
    soup: removeTris({
      ...q,
      pos,
      nor
    }, rm),
    removed: rm.size
  };
}

const cloneSoup = q => ({
  pos: q.pos.slice(),
  col: q.col.slice(),
  nor: q.nor.slice()
});
function pushTerrHist(label, soup) {
  let T = state.terrain;
  T.hist = T.hist || [];
  T.hist.push({
    label,
    soup,
    trees: state.trees ? {
      ...state.trees
    } : null,
    ptrees: T.parts.map(pt => pt.trees ? {
      ...pt.trees
    } : null),
    log: JSON.stringify(state.roadLog),
    tun: JSON.stringify(state.tunnels || []),
    points: JSON.parse(JSON.stringify(state.roadPoints))
  });
  if (T.hist.length > 30) {
    T.hist.shift();
  }
}

function markDirtyAt(x, z) {
  let T = state.terrain;
  T.dirtyParts = T.dirtyParts || new Set();
  for (let pt of T.parts) {
    if (Math.abs(x - pt.ox) <= TILE / 2 + 1 && Math.abs(z - pt.oz) <= TILE / 2 + 1) {
      T.dirtyParts.add(pt.name);
    }
  }
}

function afterTerrainEdit(x, z, topo) {
  let T = state.terrain;
  if (topo) {
    state.sculpt = null;
  }
  T.idx = TerrainIndex.ground(T.soup);
  T.modified = true;
  if (state.sculpt) {
    state.sculpt.soup = T.soup;
  }
  if (x !== null) {
    markDirtyAt(x, z);
  }
  showTerrain();
  markDirty();
  updateMeshStats();
  updateUndoBtn();
  updateTerrInfo();
  drawRepair();
}

function showVertPanel() {
  let S = getSculpt();
  let v = state.rep.selV;
  $("tVert").hidden = v < 0;
  if (!(v < 0)) {
    $("tvx").value = S.x[v].toFixed(2);
    $("tvy").value = S.y[v].toFixed(2);
    $("tvz").value = S.z[v].toFixed(2);
  }
}

function moveSelVertex(x, y, z) {
  let S = getSculpt();
  let v = state.rep.selV;
  if (!(v < 0)) {
    pushTerrHist("repair", cloneSoup(state.terrain.soup));
    S.setVertex(v, x, y, z);
    afterTerrainEdit(x, z, false);
    showVertPanel();
    setStatus(`\u9802\u70B9\u3092 (${x.toFixed(2)}, ${y.toFixed(2)}, ${z.toFixed(2)}) \u306B\u52D5\u304B\u3057\u307E\u3057\u305F`);
  }
}

function nudgeVertex(dy) {
  let S = getSculpt();
  let v = state.rep.selV;
  if (v >= 0) {
    moveSelVertex(S.x[v], S.y[v] + dy, S.z[v]);
  }
}
for (let n of ["tvx", "tvy", "tvz"]) {
  $(n).onchange = () => moveSelVertex(+$("tvx").value, +$("tvy").value, +$("tvz").value);
}

function repairDown(e) {
  let T = state.terrain;
  let S = getSculpt();
  let b = state.brush;
  let r = canvas.getBoundingClientRect();
  mouse.set((e.clientX - r.left) / r.width * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  let grab = () => {
    controls.enabled = false;
    stroke = {
      pickOnly: true
    };
  };
  if (b === "vmove") {
    // 何もないところは視点の回転
    let v = pickV(S);
    if (v < 0) {
      return;
    }
    grab();
    if (S.lock[v]) {
      setStatus("この頂点は動かせません（道路・線路・構造物・タイルの外周など）");
      return;
    }
    state.rep.selV = v;
    showVertPanel();
    drawRepair();
    vdrag = {
      v,
      sy: e.clientY,
      x0: S.x[v],
      y0: S.y[v],
      z0: S.z[v],
      moved: false,
      old: cloneSoup(T.soup)
    };
    return;
  }
  if (b === "split") {
    let ed = pickE(S);
    if (!ed) {
      return;
    }
    grab();
    let tris = S.edgeTris(ed.a, ed.b);
    if (tris.some(t => S.triLock[t])) {
      setStatus("道路・線路・構造物の辺は分けられません");
      return;
    }
    if (S.vEdge[ed.a] && S.vEdge[ed.b]) {
      setStatus("タイルの外周の辺は分けられません（隣のタイルと隙間ができるため）");
      return;
    }
    let u = Math.max(0.1, Math.min(0.9, ed.u));
    let P = [S.x[ed.a] + (S.x[ed.b] - S.x[ed.a]) * u, S.y[ed.a] + (S.y[ed.b] - S.y[ed.a]) * u, S.z[ed.a] + (S.z[ed.b] - S.z[ed.a]) * u];
    let ns = splitEdge(S, ed.a, ed.b, P);
    if (!ns) {
      return;
    }
    pushTerrHist("repair", T.soup);
    T.soup = ns;
    afterTerrainEdit(P[0], P[2], true);
    setStatus(`\u8FBA\u3092\u5206\u3051\u307E\u3057\u305F\uFF08\u4E09\u89D2\u5F62 +${tris.length}\uFF09`);
    return;
  }
  if (b === "collapse") {
    let ed = pickE(S);
    if (!ed) {
      return;
    }
    grab();
    let tris = S.edgeTris(ed.a, ed.b);
    if (tris.some(t => S.triLock[t])) {
      setStatus("道路・線路・構造物の辺は消せません");
      return;
    }
    if (e.shiftKey) {
      // その辺に接する面を消す
      let ns = removeTris(T.soup, new Set(tris));
      pushTerrHist("repair", T.soup);
      T.soup = ns;
      afterTerrainEdit(S.x[ed.a], S.z[ed.a], true);
      setStatus(`\u8FBA\u306B\u63A5\u3059\u308B\u9762 ${tris.length} \u679A\u3092\u6D88\u3057\u307E\u3057\u305F\uFF08\u7A74\u306F\u300C\u9762\u3092\u57CB\u3081\u308B\u300D\u3067\u5F35\u308C\u307E\u3059\uFF09`);
      return;
    }
    // クリックした側の端点（keep）に、もう一方（drop）を寄せる。drop がタイルの外周や動かせない頂点なら逆にする
    let keep = ed.u < 0.5 ? ed.a : ed.b;
    let drop = keep === ed.a ? ed.b : ed.a;
    let stuck = v => S.vEdge[v] || S.lock[v];
    if (stuck(drop)) {
      if (stuck(keep)) {
        setStatus("両端とも動かせない頂点なので、この辺はつぶせません（Shift＋クリックで面を消せます）");
        return;
      }
      [keep, drop] = [drop, keep];
    }
    let r = collapseVertex(T.soup, [S.x[drop], S.y[drop], S.z[drop]], [S.x[keep], S.y[keep], S.z[keep]]);
    pushTerrHist("repair", T.soup);
    T.soup = r.soup;
    afterTerrainEdit(S.x[keep], S.z[keep], true);
    setStatus(`\u8FBA\u3092\u3064\u3076\u3057\u307E\u3057\u305F\uFF08\u4E09\u89D2\u5F62 \u2212${r.removed}\uFF09`);
    return;
  }
  if (b === "fill") {
    let ed = pickE(S);
    if (!ed) {
      return;
    }
    grab();
    let k = state.rep.edges.findIndex(([a2, b2]) => a2 === ed.a && b2 === ed.b || a2 === ed.b && b2 === ed.a);
    if (k >= 0) {
      state.rep.edges.splice(k, 1);
    } else {
      state.rep.edges.push([ed.a, ed.b]);
      if (state.rep.edges.length > 3) {
        state.rep.edges.shift();
      }
    }
    if (state.rep.edges.length === 3) {
      tryFill(false);
    } else {
      drawRepair();
    }
    return;
  }
  if (b === "paint") {
    let p = pickSurface();
    if (!p) {
      return;
    }
    grab();
    if (e.altKey) {
      let hh = T.idx.hit(p.x, p.z);
      if (hh) {
        let o = hh.t * 9;
        setPaintCol([T.soup.col[o], T.soup.col[o + 1], T.soup.col[o + 2]]);
        setStatus(`\u8272\u3092\u62FE\u3044\u307E\u3057\u305F\uFF08${state.paintCol.join(",")}\uFF09`);
      }
      return;
    }
    pushTerrHist("repair", cloneSoup(T.soup));
    painting = {
      n: 0,
      bb: [p.x, p.z]
    };
    paintAt(p);
  }
}

function paintAt(p) {
  let T = state.terrain;
  let S = getSculpt();
  let hh = T.idx.hit(p.x, p.z);
  if (!hh || S.triLock[hh.t]) {
    return;
  }
  let o = hh.t * 9;
  let c = T.soup.col;
  let C = state.paintCol;
  if (c[o] !== C[0] || c[o + 1] !== C[1] || c[o + 2] !== C[2]) {
    for (let q = 0; q < 3; q++) {
      c[o + q * 3] = C[0];
      c[o + q * 3 + 1] = C[1];
      c[o + q * 3 + 2] = C[2];
    }
    painting.n++;
    markDirtyAt(p.x, p.z);
    if (!repairQueuedPaint) {
      repairQueuedPaint = true;
      requestAnimationFrame(() => {
        repairQueuedPaint = false;
        showTerrain();
      });
    }
  }
}

let repairQueuedPaint = false;
function setPaintCol(C) {
  state.paintCol = C;
  $("tPaintSw").style.background = `rgb(${C.join(",")})`;
}

function buildPalette() {
  let T = state.terrain;
  let el = $("tPalette");
  el.textContent = "";
  if (!T || !T.soup) {
    return;
  }
  let S = getSculpt();
  let cnt = new Map();
  let c = T.soup.col;
  for (let t = 0; t < S.T; t++) {
    if (S.triLock[t]) {
      continue;
    }
    let k = c[t * 9] + "," + c[t * 9 + 1] + "," + c[t * 9 + 2];
    cnt.set(k, (cnt.get(k) || 0) + 1);
  }
  for (let [k] of [...cnt].sort((a, b) => b[1] - a[1]).slice(0, 10)) {
    let sw = document.createElement("button");
    sw.title = k;
    sw.style.cssText = `width:20px;height:16px;padding:0;border:1px solid #666;background:rgb(${k})`;
    sw.onclick = () => setPaintCol(k.split(",").map(Number));
    el.appendChild(sw);
  }
}

function tryFill(two) {
  let S = getSculpt();
  let E = state.rep.edges;
  let T = state.terrain;
  let vs = [...new Set(E.flat())];
  if ((E.length !== 3 || vs.length !== 3) && (!two || E.length !== 2 || vs.length !== 3)) {
    if (E.length === 3) {
      setStatus("選んだ 3 本の辺が三角形になっていません。選び直してください");
      state.rep.edges = [];
      drawRepair();
    } else if (two) {
      setStatus("隣り合う（頂点を共有する）2 本の辺を選んでから Enter を押してください");
    }
    return;
  }
  let [a, b, c] = vs;
  if (S.edgeTris(a, b).some(t => [0, 1, 2].some(q => S.triV[t * 3 + q] === c))) {
    setStatus("そこにはもう面があります");
    state.rep.edges = [];
    drawRepair();
    return;
  }
  pushTerrHist("repair", T.soup);
  T.soup = fillTri(S, a, b, c);
  state.rep.edges = [];
  afterTerrainEdit((S.x[a] + S.x[b] + S.x[c]) / 3, (S.z[a] + S.z[b] + S.z[c]) / 3, true);
  setStatus("面を張りました");
}
window.addEventListener("pointermove", e => {
  if (vdrag) {
    let S = getSculpt();
    let d = vdrag;
    let x = d.x0;
    let y = d.y0;
    let z = d.z0;
    if (e.shiftKey) {
      raycaster.setFromCamera(mouse, camera);
      let pl = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
      let w = new THREE.Vector3(0, d.y0, 0);
      root.localToWorld(w);
      pl.constant = -w.y;
      let hit = new THREE.Vector3();
      if (raycaster.ray.intersectPlane(pl, hit)) {
        root.worldToLocal(hit);
        x = hit.x;
        z = hit.z;
      }
    } else {
      let o = camera.position.distanceTo(controls.target);
      let mpp = o * 2 * Math.tan(camera.fov * Math.PI / 360) / canvas.clientHeight;
      y = d.y0 - (e.clientY - d.sy) * mpp;
    }
    if (!d.moved && Math.abs(e.clientY - d.sy) < 2 && !e.shiftKey) {
      return;
    }
    if (!d.moved) {
      d.moved = true;
      pushTerrHist("repair", d.old);
    }
    S.setVertex(d.v, x, y, z);
    showVertPanel();
    if (!repairQueuedPaint) {
      repairQueuedPaint = true;
      requestAnimationFrame(() => {
        repairQueuedPaint = false;
        showTerrain();
        drawRepair();
      });
    }
  } else if (painting) {
    let p = pickSurface();
    if (p) {
      paintAt(p);
    }
  }
});
window.addEventListener("pointerup", () => {
  if (vdrag) {
    let d = vdrag;
    vdrag = null;
    if (d.moved) {
      let S = getSculpt();
      afterTerrainEdit(S.x[d.v], S.z[d.v], false);
      setStatus("頂点を動かしました");
    }
  }
  if (painting) {
    let n = painting.n;
    painting = false;
    if (n) {
      afterTerrainEdit(null, null, false);
      setStatus(`\u9762\u3092 ${n} \u679A\u5857\u308A\u307E\u3057\u305F`);
    } else {
      state.terrain.hist.pop();
      updateUndoBtn();
    }
  }
});
// ---------------------------------------------------------------------------
// 矩形選択（スタンプモードで Shift＋左ドラッグ）
// ---------------------------------------------------------------------------
const rectEl = document.createElement("div");
rectEl.style.cssText = "position:fixed;border:1px dashed #f2a33a;background:rgba(242,163,58,.12);pointer-events:none;display:none;z-index:20";
document.body.appendChild(rectEl);
let rectSel = null;
canvas.addEventListener("pointerdown", e => {
  if ((state.mode === "stamp" || state.mode === "gim") && !state.stamp && !state.gimPlace && e.button === 0 && !!e.shiftKey && tc.axis === null) {
    controls.enabled = false;
    rectSel = {
      x0: e.clientX,
      y0: e.clientY,
      x1: e.clientX,
      y1: e.clientY
    };
  }
}, {
  capture: true
});
window.addEventListener("pointermove", e => {
  if (!rectSel) {
    return;
  }
  rectSel.x1 = e.clientX;
  rectSel.y1 = e.clientY;
  let l = Math.min(rectSel.x0, rectSel.x1);
  let t = Math.min(rectSel.y0, rectSel.y1);
  let w = Math.abs(rectSel.x1 - rectSel.x0);
  let h = Math.abs(rectSel.y1 - rectSel.y0);
  if (w + h > 6) {
    Object.assign(rectEl.style, {
      display: "block",
      left: l + "px",
      top: t + "px",
      width: w + "px",
      height: h + "px"
    });
  }
});
window.addEventListener("pointerup", () => {
  if (!rectSel) {
    return;
  }
  let r = rectSel;
  rectSel = null;
  rectEl.style.display = "none";
  controls.enabled = true;
  // ただのクリック（Shift＋クリックは別に処理）
  if (Math.abs(r.x1 - r.x0) + Math.abs(r.y1 - r.y0) <= 6) {
    return;
  }
  let cr = canvas.getBoundingClientRect();
  let l = Math.min(r.x0, r.x1) - cr.left;
  let rr = Math.max(r.x0, r.x1) - cr.left;
  let t = Math.min(r.y0, r.y1) - cr.top;
  let b = Math.max(r.y0, r.y1) - cr.top;
  let vis = o => {
    for (let q = o; q; q = q.parent) {
      if (!q.visible) {
        return false;
      }
    }
    return true;
  };
  let got = (state.mode === "gim" ? [...gimObjs()] : [...placedGroup.children, ...allExisting().filter(o => !isBaseMesh(o))]).filter(vis).filter(o => {
    o.updateMatrixWorld(true);
    let [sx, sy, sz] = toScreen(...visualCenter(o).toArray());
    return sz < 1 && sx >= l && sx <= rr && sy >= t && sy <= b;
  });
  select(got, true);
  setStatus(got.length ? `${got.length} \u500B\u3092\u56F2\u307F\u307E\u3057\u305F\uFF08\u9078\u629E\u4E2D ${state.sel.length} \u500B\uFF09\u3002\u30AE\u30BA\u30E2\u30FB\u77E2\u5370\u30AD\u30FC\u30FB\u56DE\u8EE2\u3067\u307E\u3068\u3081\u3066\u52D5\u304B\u305B\u307E\u3059` : "囲んだ範囲にメッシュがありません");
});
let app_Xo = null;
let app_y_ = 0;
canvas.addEventListener("pointerdown", n => {
  if (!drawing() || platDrawing() || n.button !== 0 || n.shiftKey) {
    return;
  }
  let k = pickRoadPoint();
  if (k < 0) {
    return;
  }
  let e = state.roadPoints[k];
  state.roadSel = k;
  if (e.joint) {
    updateRoadPreview();
    setStatus("既存の道路・線路につないだ点は動かせません（消して打ち直してください）");
    return;
  }
  let i = groundAt(e.x, e.z);
  app_Xo = {
    k,
    dy: e.type === "elevated" && i !== null ? e.y - i : 0,
    moved: false
  };
  controls.enabled = false;
}, {
  capture: true
});
window.addEventListener("pointermove", () => {
  if (!app_Xo) {
    return;
  }
  let n = pickSurface();
  if (!n) {
    return;
  }
  let t = state.roadPoints[app_Xo.k];
  if (t) {
    t.x = n.x;
    t.z = n.z;
    t.surfY = n.y;
    t.y = t.type === "elevated" ? (groundAt(n.x, n.z) ?? n.y) + app_Xo.dy : n.y;
    app_Xo.moved = true;
    app_y_ ||= requestAnimationFrame(() => {
      app_y_ = 0;
      updateRoadPreview();
    });
  }
});
window.addEventListener("pointerup", () => {
  if (!app_Xo) {
    return;
  }
  let n = app_Xo;
  app_Xo = null;
  controls.enabled = true;
  if (n.moved) {
    updateRoadPreview();
    setStatus(`\u70B9 ${n.k + 1} \u3092\u52D5\u304B\u3057\u307E\u3057\u305F\uFF08\u300C\u751F\u6210\u300D\u3067\u9053\u8DEF\u30FB\u7DDA\u8DEF\u3092\u4F5C\u308A\u307E\u3059\uFF09`);
  } else {
    updateRoadPreview();
  }
});
let downAt = null;
canvas.addEventListener("pointerdown", e => {
  if (platMenuAt) {
    closePlatMenu();
  }
  downAt = {
    x: e.clientX,
    y: e.clientY,
    b: e.button,
    onGizmo: tc.axis !== null
  };
});
canvas.addEventListener("pointerup", e => {
  if (!downAt) {
    return;
  }
  let moved = Math.hypot(e.clientX - downAt.x, e.clientY - downAt.y) > 5;
  let b = downAt.b;
  let onGizmo = downAt.onGizmo;
  downAt = null;
  if (moved || onGizmo || state.mode === "terrain") {
    return;
  }
  if (platDrawing()) {
    if (b === 2) {
      removePlatPoint();
      return;
    }
    if (b !== 0) {
      return;
    }
    raycaster.setFromCamera(mouse, camera);
    let hit = raycaster.intersectObjects(platGroup.children.filter(o => o.userData.plus), false)[0];
    if (hit) {
      openPlatMenu(hit.object.userData.plus, e.clientX, e.clientY);
      return;
    }
    addPlatPoint(pickSurface());
    return;
  }
  if (drawing()) {
    if (b === 2) {
      if (state.roadSel >= 0 && state.roadSel !== state.roadPoints.length - 1) {
        state.roadSel = -1;
        updateRoadPreview();
      } else {
        removeRoadPoint();
      }
    } else if (b === 0) {
      let k = pickRoadPoint();
      if (k >= 0) {
        state.roadSel = k;
        updateRoadPreview();
        return;
      }
      if (railDrawing()) {
        let p = pickSurface();
        if (p) {
          addTrackPointX(p, e.altKey);
        }
        return;
      }
      if (state.splitMode || e.shiftKey) {
        let p = pickSurface();
        if (p && splitRoadAt(p) && state.splitMode) {
          $("rSplit").click();
        }
        return;
      }
      let end = pickLogEnd();
      if (end) {
        addRoadPoint(end, null, {
          snap: true
        });
        return;
      }
      let p = pickSurface();
      if (p) {
        addRoadPoint(p, null, {
          snap: true
        });
      }
    }
    return;
  }
  if (state.mode === "gim") {
    if (b === 2) {
      if (state.gimPlace) {
        exitGimPlace();
      } else {
        select(null);
      }
      return;
    }
    if (b !== 0) {
      return;
    }
    if (state.gimPlace) {
      placeGim();
      return;
    }
    gimClick(e);
    return;
  }
  if (b === 2) {
    if (state.stamp) {
      exitStamp();
    } else {
      select(null);
    }
    return;
  }
  if (b !== 0) {
    return;
  }
  if (state.stamp) {
    if (state.stamp.ghost.visible) {
      if (state.stamp.prefab) {
        placePrefab();
      } else {
        placeFromGhost();
      }
    }
    return;
  }
  raycaster.setFromCamera(mouse, camera);
  // スタンプ・元からあるメッシュ（連結したタイルのものも）のうち、いちばん手前。土台（地形）は選ばない
  let vis = o => {
    for (let q = o; q; q = q.parent) {
      if (!q.visible) {
        return false;
      }
    }
    return true;
  };
  let r = raycaster.intersectObjects([placedGroup, tileGroup, partsGroup], true).filter(x => x.object.isMesh && !x.object.userData.wire && vis(x.object));
  // 手前から順に、選べるもの（地形・土台に当たったらそこまで）。選んでいるものは通り抜ける
  let cands = [];
  for (let x of r) {
    let q = x.object;
    if (q.userData.terrain || isBaseMesh(q)) {
      break;
    }
    if ((q.parent === placedGroup || q.userData.existing) && !cands.includes(q)) {
      cands.push(q);
    }
  }
  let o = pickPass(cands, e.shiftKey);
  if (!o) {
    if (!e.shiftKey) {
      select(null);
    }
    return;
  }
  select(o, e.shiftKey);
  if (state.sel.length > 1) {
    setStatus(`${state.sel.length} \u500B\u3092\u9078\u629E\u4E2D\uFF08\u30AE\u30BA\u30E2\u30FB\u77E2\u5370\u30AD\u30FC\u30FB\u56DE\u8EE2\u3067\u307E\u3068\u3081\u3066\u52D5\u304B\u305B\u307E\u3059\uFF09`);
    return;
  }
  if (o.userData.existing) {
    setStatus(`\u5143\u304B\u3089\u3042\u308B\u30E1\u30C3\u30B7\u30E5 ${o.userData.file} \u3092\u9078\u3073\u307E\u3057\u305F${o.userData.part ? `\uFF08${o.userData.part}\uFF09` : ""}\u3002\u79FB\u52D5\u30FB\u56DE\u8EE2\u3067\u304D\u307E\u3059`);
  }
});
// すべての「元からあるメッシュ」（開いているタイルと、連結したタイル）
function allExisting() {
  let out = tileGroup.children.filter(m => m.userData.existing);
  for (let g of partsGroup.children) {
    for (let m of g.children) {
      if (m.userData.existing) {
        out.push(m);
      }
    }
  }
  return out;
}

// 土台（地形）のメッシュか
function isBaseMesh(o) {
  return !!o && !!o.userData.existing && !!state.terrain && !!state.terrain.items.some(i => i.id === o.userData.id);
}

// 土台のメッシュを動かす前の確認（選んでいる間は 1 回だけ）
function confirmBaseMove(o = state.selected) {
  if (!isBaseMesh(o) || o.userData.baseOk) {
    return true;
  }
  let ok = confirm(`\u26A0 \u571F\u53F0\uFF08\u5730\u5F62\uFF09\u306E\u30E1\u30C3\u30B7\u30E5\u300C${o.userData.file}\u300D\u3092\u52D5\u304B\u305D\u3046\u3068\u3057\u3066\u3044\u307E\u3059\u3002

\u30FB\u5730\u5F62\u305D\u306E\u3082\u306E\u304C\u305A\u308C\u308B\u306E\u3067\u3001\u9053\u8DEF\u30FB\u7DDA\u8DEF\u30FB\u5EFA\u7269\u30FB\u6728\u3068\u5408\u308F\u306A\u304F\u306A\u308A\u307E\u3059\u3002
\u30FB\u5F53\u305F\u308A\u5224\u5B9A\uFF08.phys\uFF09\u3082\u540C\u3058\u3060\u3051\u52D5\u304B\u3057\u307E\u3059\u3002

\u672C\u5F53\u306B\u52D5\u304B\u3057\u307E\u3059\u304B\uFF1F`);
  if (ok) {
    o.userData.baseOk = true;
  }
  return ok;
}

// 土台を動かしたら、地形の編集用の情報（items の te）も合わせる
function syncBaseItem(o) {
  if (!isBaseMesh(o)) {
    return;
  }
  o.updateMatrix();
  let it = state.terrain.items.find(i => i.id === o.userData.id);
  if (it) {
    it.te = [...o.matrix.elements];
  }
}
canvas.addEventListener("contextmenu", e => e.preventDefault());
canvas.addEventListener("dblclick", () => {
  let p = pickSurface();
  if (!p) {
    return;
  }
  let w = root.localToWorld(p.clone());
  let d = w.clone().sub(controls.target);
  controls.target.copy(w);
  camera.position.add(d);
});
// withLogic：建物ストックの扉・照明などのロジックも一緒に置くか（省略したら、今のチェックボックスのとおり）
async function addPlaced(file, te, id, token, withLogic) {
  let g;
  try {
    g = await getGeometry(file);
  } catch {
    return null;
  }
  if (token !== undefined && token !== state.loadToken) {
    return null;
  }
  let m = new THREE.Mesh(g, MATS);
  applyElements(m, te);
  m.userData = {
    id,
    file,
    withLogic: typeof withLogic == "boolean" ? withLogic : $("stockLogic") ? $("stockLogic").checked : true
  };
  placedGroup.add(m);
  attachBundle(m);
  return m;
}

// 建物ストックの扉・シャッターなど（ロジックの束）のうち、動くメッシュを子として見せる（相対座標で追従）
async function attachBundle(m) {
  let st = stockOf(m.userData.file);
  if (!!st && !!st.bundle && m.userData.withLogic !== false) {
    for (let el of st.bundle) {
      if (el.sec === "meshes" && !!el.file) {
        try {
          let c = new THREE.Mesh(await getGeometry(el.file), MATS);
          applyElements(c, el.te);
          c.raycast = () => {};
          c.userData = {
            bundleChild: true
          };
          m.add(c);
        } catch {}
      }
    }
  }
}

function newId() {
  return "stamp_" + state.nextId++;
}

// 読み込んだスタンプ：建物ストック（id つきのロジックの束がある）で、タイルの XML にその束（id の末尾が __stamp_番号）が無ければ「ロジックなし」で置いたもの
function stampHadLogic(text, it) {
  let st = stockOf(it.file);
  if (!!st && !!st.bundle && !!st.bundle.some(b => b.id)) {
    return (text || "").includes(`__${it.id}"`);
  }
}

function placeFromGhost() {
  pushUndo();
  let gh = state.stamp.ghost;
  let m = new THREE.Mesh(gh.geometry, MATS);
  m.rotation.order = "YXZ";
  m.position.copy(gh.position);
  m.quaternion.copy(gh.quaternion);
  m.userData = {
    id: newId(),
    file: state.stamp.path,
    withLogic: $("stockLogic") ? $("stockLogic").checked : true
  };
  // 建物ストックなら、扉・シャッターなどを子として見せる（チェックボックスのとおり）
  placedGroup.add(m);
  attachBundle(m);
  markDirty();
  select(m, true);
  setStatus(`${m.userData.id} \u3092\u7F6E\u304D\u307E\u3057\u305F\uFF08${baseName(m.userData.file)}\uFF09\uFF0F \u914D\u7F6E\u6570 ${placedGroup.children.length}`);
}

// ---------------------------------------------------------------------------
//   基準点：選んだものの範囲の底の中心（XZ は中心、Y は一番下）。te は基準点からの行列
//   記録：kv 'prefabs' = [{ id, name, time, items:[{file, te}], gims:[仕掛けの記録（te は基準点から）] }]
// セット（複数のメッシュと仕掛けのロジックをまとめて登録し、スタンプのように置く）
// ---------------------------------------------------------------------------
const toRootMatrix = o => {
  o.updateMatrixWorld(true);
  return new THREE.Matrix4().copy(root.matrixWorld).invert().multiply(o.matrixWorld);
};
async function loadPrefabs() {
  return (await kv.get("prefabs")) || [];
}

async function renderPrefabs() {
  let el = $("prefabList");
  let list = await loadPrefabs();
  el.textContent = "";
  if (!list.length) {
    let m = document.createElement("span");
    m.className = "muted";
    m.style.fontSize = "12px";
    m.textContent = "メッシュを複数選んで「＋ 選択を登録」を押すと、ここからまとめて置けます";
    el.appendChild(m);
    return;
  }
  for (let pf of list) {
    let row = document.createElement("div");
    row.style.cssText = "display:flex;gap:4px";
    let b = document.createElement("button");
    b.style.cssText = "flex:1;text-align:left";
    b.className = "card-pf" + (state.stamp && state.stamp.prefab && state.stamp.prefab.id === pf.id ? " on" : "");
    b.innerHTML = `${pf.name}<br><span class="muted" style="font-size:11px">\u30E1\u30C3\u30B7\u30E5 ${pf.items.length}${pf.gims.length ? `\u30FB\u4ED5\u639B\u3051 ${pf.gims.length}\uFF08\u30ED\u30B8\u30C3\u30AF\u3064\u304D\uFF09` : ""}</span>`;
    b.onclick = () => startPrefab(pf);
    let ren = document.createElement("button");
    ren.textContent = "✎";
    ren.title = "名前を変える";
    ren.onclick = async () => {
      let n = prompt("セットの名前", pf.name);
      if (!n) {
        return;
      }
      let L = await loadPrefabs();
      let q = L.find(x => x.id === pf.id);
      if (q) {
        q.name = n;
        await kv.set("prefabs", L);
        renderPrefabs();
      }
    };
    let del = document.createElement("button");
    del.textContent = "✕";
    del.title = "このセットを削除";
    del.onclick = async () => {
      if (confirm(`\u30BB\u30C3\u30C8\u300C${pf.name}\u300D\u3092\u524A\u9664\u3057\u307E\u3059\u304B\uFF1F\uFF08\u7F6E\u3044\u305F\u3082\u306E\u306F\u305D\u306E\u307E\u307E\u3067\u3059\uFF09`)) {
        await kv.set("prefabs", (await loadPrefabs()).filter(x => x.id !== pf.id));
        if (state.stamp && state.stamp.prefab && state.stamp.prefab.id === pf.id) {
          exitStamp();
        }
        renderPrefabs();
      }
    };
    row.append(b, ren, del);
    el.appendChild(row);
  }
}

function updatePrefabBtn() {
  let b = $("prefabAdd");
  if (b) {
    b.disabled = !state.sel.some(o => !isBaseMesh(o) && o.parent !== gimGroup);
  }
  let c = $("stockSplit");
  if (c) {
    c.disabled = state.sel.length !== 1 || !state.sel[0].userData.file || !!isBaseMesh(state.sel[0]) || state.sel[0].parent === gimGroup;
  }
}

async function registerPrefab() {
  let src = state.sel.filter(o => !isBaseMesh(o) && o.parent !== gimGroup && o.userData.file);
  if (!src.length) {
    setStatus("登録するメッシュを選んでください（Shift＋クリック・Shift＋ドラッグで複数選べます）");
    return;
  }
  let Ms = src.map(toRootMatrix);
  // 範囲（ゲーム座標＝root の中）
  let bb = new THREE.Box3();
  let inv = new THREE.Matrix4().copy(root.matrixWorld).invert();
  for (let o of src) {
    bb.union(new THREE.Box3().setFromObject(o).applyMatrix4(inv));
  }
  // ロジック：範囲（0.5 m 広げる）の中にある仕掛け（ドア・照明・スイッチ・ベンチ・エリア）も一緒に
  let big = bb.clone().expandByScalar(0.5);
  let gims = [];
  for (let o of gimObjs()) {
    gimSync(o);
    let g = gimOf(o);
    if (big.containsPoint(new THREE.Vector3(g.te[12], g.te[13], g.te[14]))) {
      gims.push(JSON.parse(JSON.stringify(g)));
    }
  }
  let c = bb.getCenter(new THREE.Vector3());
  let A = new THREE.Matrix4().makeTranslation(-c.x, -bb.min.y, -c.z);
  let items = src.map((o, i) => ({
    file: o.userData.file,
    te: [...new THREE.Matrix4().multiplyMatrices(A, Ms[i]).elements]
  }));
  for (let g of gims) {
    g.te = [...new THREE.Matrix4().multiplyMatrices(A, new THREE.Matrix4().fromArray(g.te)).elements];
  }
  let def = `\u30BB\u30C3\u30C8 ${new Date().toLocaleString()}`;
  let name = prompt(`\u30BB\u30C3\u30C8\u306E\u540D\u524D\uFF08\u30E1\u30C3\u30B7\u30E5 ${items.length} \u500B${gims.length ? `\u30FB\u4ED5\u639B\u3051 ${gims.length} \u500B\uFF08\u30ED\u30B8\u30C3\u30AF\u3064\u304D\uFF09` : ""}\uFF09`, def);
  if (name === null) {
    return;
  }
  let list = await loadPrefabs();
  list.unshift({
    id: Date.now().toString(36),
    name: name || def,
    time: new Date().toISOString(),
    items,
    gims,
    size: bb.getSize(new THREE.Vector3()).toArray()
  });
  await kv.set("prefabs", list);
  renderPrefabs();
  let ext = gims.filter(g => g.kind === "switch" && g.targets.some(t => !gims.some(q => logicId(q) === t))).length;
  setStatus(`\u30BB\u30C3\u30C8\u300C${name || def}\u300D\u3092\u767B\u9332\u3057\u307E\u3057\u305F\uFF08\u30E1\u30C3\u30B7\u30E5 ${items.length} \u500B\u30FB\u4ED5\u639B\u3051 ${gims.length} \u500B\uFF09${ext ? `\u3000\u203B\u30BB\u30C3\u30C8\u306E\u5916\u306E\u3082\u306E\u3092\u64CD\u4F5C\u3059\u308B\u30B9\u30A4\u30C3\u30C1\u304C ${ext} \u500B\u3042\u308A\u307E\u3059\u3002\u7F6E\u304F\u3068\u304D\u306F\u3001\u30BB\u30C3\u30C8\u306E\u5916\u3078\u306E\u63A5\u7D9A\u306F\u5916\u3057\u307E\u3059` : ""}`);
}

async function startPrefab(pf) {
  if (!state.tile) {
    setStatus("先に左の一覧からタイルを開いてください");
    return;
  }
  exitStamp();
  select(null);
  let ghost = new THREE.Group();
  ghost.rotation.order = "YXZ";
  ghost.rotation.y = state.stampRot;
  ghost.visible = false;
  let miss = 0;
  for (let it of pf.items) {
    try {
      let m = new THREE.Mesh(await getGeometry(it.file), ghostMats);
      applyElements(m, it.te);
      m.raycast = () => {};
      ghost.add(m);
    } catch {
      miss++;
    }
  }
  for (let g0 of pf.gims) {
    try {
      let o = await makeGimObj(JSON.parse(JSON.stringify(g0)));
      o.traverse(q => {
        if (q.isMesh) {
          q.material = ghostMats;
          q.raycast = () => {};
        }
      });
      o.visible = true;
      ghost.add(o);
    } catch {}
  }
  root.add(ghost);
  state.stamp = {
    prefab: pf,
    ghost
  };
  let badge = $("modeBadge");
  badge.style.display = "block";
  badge.textContent = `\u30BB\u30C3\u30C8: ${pf.name}\uFF08\u30AF\u30EA\u30C3\u30AF\u3067\u914D\u7F6E\uFF0FR\u30FBQ\u30FBE:\u56DE\u8EE2\uFF0FEsc\u3067\u7D42\u4E86\uFF09`;
  renderPrefabs();
  canvas.focus();
  updateHover();
  if (miss) {
    setStatus(`\u26A0 \u30BB\u30C3\u30C8\u306E\u30E1\u30C3\u30B7\u30E5 ${miss} \u500B\u304C\u898B\u3064\u304B\u308A\u307E\u305B\u3093\uFF08\u3053\u306E\u30D5\u30A9\u30EB\u30C0\u30FBMOD \u306B\u7121\u3044\u30D5\u30A1\u30A4\u30EB\uFF09`);
  }
}

async function placePrefab() {
  let {
    prefab: pf,
    ghost
  } = state.stamp;
  pushUndo();
  ghost.updateMatrix();
  let G = ghost.matrix.clone();
  let made = [];
  for (let it of pf.items) {
    let M = new THREE.Matrix4().multiplyMatrices(G, new THREE.Matrix4().fromArray(it.te));
    let m = await addPlaced(it.file, [...M.elements], newId());
    if (m) {
      m.rotation.order = "YXZ";
      made.push(m);
    }
  }
  // 仕掛け：番号を振り直し、セットの中どうしのスイッチの接続は新しい番号へ。セットの外への接続は外す
  let used = new Set(gimObjs().map(o => gimOf(o).uid));
  let ren = new Map();
  let gs = [];
  for (let g0 of pf.gims) {
    let g = JSON.parse(JSON.stringify(g0));
    let n = Math.max(state.nextGim, ...used, 0) + 1;
    used.add(n);
    state.nextGim = n + 1;
    ren.set(logicId(g0), `swe${n}_logic`);
    g.uid = n;
    g.te = [...new THREE.Matrix4().multiplyMatrices(G, new THREE.Matrix4().fromArray(g0.te)).elements];
    gs.push(g);
  }
  let cut = 0;
  for (let g of gs) {
    if (g.kind === "switch") {
      let t0 = g.targets.length;
      g.targets = g.targets.map(t => ren.get(t)).filter(Boolean);
      cut += t0 - g.targets.length;
    }
    if (g.kind === "bench" && g.target) {
      let t = ren.get(g.target);
      if (!t) {
        cut++;
      }
      g.target = t || "";
    }
    let o = await makeGimObj(g);
    gimGroup.add(o);
    made.push(o);
  }
  if (gs.length) {
    drawGimAux();
  }
  markDirty();
  setStatus(`\u30BB\u30C3\u30C8\u300C${pf.name}\u300D\u3092\u7F6E\u304D\u307E\u3057\u305F\uFF08\u30E1\u30C3\u30B7\u30E5 ${pf.items.length} \u500B\u30FB\u4ED5\u639B\u3051 ${gs.length} \u500B\uFF09${cut ? `\u3000\u203B\u30BB\u30C3\u30C8\u306E\u5916\u306B\u3064\u306A\u304C\u3063\u3066\u3044\u305F\u63A5\u7D9A ${cut} \u672C\u306F\u5916\u3057\u307E\u3057\u305F` : ""}`);
}
$("prefabAdd").onclick = registerPrefab;
// 街の建物（外観だけ）を作って meshes/sw_town/ に書く
async function makeTownAssets() {
  let t0 = mod.handle ? targetMod() : romDir ? targetRom() : null;
  if (!t0) {
    setStatus("建物の保存先がありません（「フォルダを開く」で開くか、MOD フォルダを選んでください）");
    return;
  }
  if (confirm(`\u4FDD\u5B58\u5148\uFF1A${t0.kind === "rom" ? "ROM（ゲームのフォルダ）" : "MOD フォルダ"}
\u8857\u306E\u5EFA\u7269 ${TOWN.length} \u7A2E\u985E\u3092 meshes/sw_town/ \u306B\u4F5C\u308A\u307E\u3059\u3002\u3088\u308D\u3057\u3044\u3067\u3059\u304B\uFF1F`)) {
    tgt = t0;
    await ensureWritable(tgt);
    for (let [name] of TOWN) {
      setStatus(`\u5EFA\u7269\u3092\u4F5C\u3063\u3066\u3044\u307E\u3059\u2026 ${name}`);
      await new Promise(r => setTimeout(r, 0));
      let B = buildTown(name);
      let file = `meshes/sw_town/${name}.mesh`;
      await writeModFile(file, new Uint8Array(writeMeshChunks(toTyped(B.S), 65520, true)[0]));
      await writeModFile(`meshes/sw_town/${name}_phys.phys`, new Uint8Array(writePhys(toTyped(B.P)).buf));
      if (!meshPaths.includes(file)) {
        meshPaths.push(file);
      }
    }
    geomCache.clear();
    buildCategoryOptions();
    $("assetCat").value = "sw_town";
    renderAssetGrid();
    setStatus(`\u8857\u306E\u5EFA\u7269 ${TOWN.length} \u7A2E\u985E\u3092\u3001\u30A2\u30BB\u30C3\u30C8\u306E\u300Csw_town\u300D\u306B\u4F5C\u308A\u307E\u3057\u305F\uFF08\u6B63\u9762\u306F +Z \u5411\u304D\u3002R\u30FBQ\u30FBE \u3067\u56DE\u305B\u307E\u3059\uFF09`);
  }
}
$("townMake").onclick = () => {
  $("assetSearch").value = "";
  $("assetCat").value = "sw_town";
  renderAssetGrid();
  setStatus(`\u8857\u306E\u5EFA\u7269 ${TOWN.length} \u7A2E\u985E\u3092\u4E00\u89A7\u306B\u51FA\u3057\u307E\u3057\u305F\uFF08\u30AF\u30EA\u30C3\u30AF\u3067\u7F6E\u3051\u307E\u3059\u3002R\u30FBQ\u30FBE \u3067\u56DE\u8EE2\u3002\u30E1\u30C3\u30B7\u30E5\u306F\u4FDD\u5B58\u3057\u305F\u3068\u304D\u306B\u66F8\u304D\u51FA\u3057\u307E\u3059\uFF09`);
};
$("stockSplit").onclick = () => splitToStock().catch(e => {
  console.error(e);
  setStatus("ばらせませんでした: " + e.message);
});
renderPrefabs();
// ---------------------------------------------------------------------------
//   ファイル：meshes/sw_stock/<元の名前>_b<k>.mesh ・ _phys.phys、一覧：meshes/sw_stock/stock.json
// 建物の基準点からの相対座標で記録する（置くと一緒に書き出す）
// 扉・シャッター・照明などのロジック（タイル XML の要素）は、建物の範囲にあるものと、そこから id でたどれるものを束にして、
// 建物ストック：複数の建物が 1 つになったメッシュを、1 棟ずつのメッシュ（と当たり判定）にばらして登録する。
// ---------------------------------------------------------------------------
state.stock = new Map();
const STOCK_JSON = "meshes/sw_stock/stock.json";
const stockOf = file => state.stock.get((file || "").toLowerCase());
async function loadStock() {
  state.stock = new Map();
  let e = getEntry(STOCK_JSON);
  if (e) {
    try {
      for (let r of JSON.parse(await (await e.get()).text())) {
        state.stock.set(r.file.toLowerCase(), r);
      }
    } catch (err) {
      console.warn(err);
    }
  }
}

function readPhysRaw(buf) {
  let dv = new DataView(buf);
  if (String.fromCharCode(dv.getUint8(0), dv.getUint8(1), dv.getUint8(2), dv.getUint8(3)) !== "phys") {
    return null;
  }
  let np = dv.getUint16(6, true);
  let out = [];
  let o = 8;
  for (let p = 0; p < np; p++) {
    let nv = dv.getUint16(o, true);
    o += 2;
    for (let v = 0; v < nv; v++, o += 12) {
      out.push(dv.getFloat32(o, true), dv.getFloat32(o + 4, true), dv.getFloat32(o + 8, true));
    }
    o += 2;
  }
  return out;
}

// 下位メッシュ（シェーダー別）つきで書く：tris = [{p:[9], c:[9], n:[9], sh}]
function writeMeshShaded(tris) {
  let by = new Map();
  for (let t of tris) {
    if (!by.has(t.sh)) {
      by.set(t.sh, []);
    }
    by.get(t.sh).push(t);
  }
  let groups = [...by.entries()];
  // 同じ頂点（位置・色・向き）はまとめる（頂点は 65535 個まで）
  let vk = new Map();
  let verts = [];
  let idx = [];
  for (let [, g] of groups) {
    for (let t of g) {
      for (let v of [0, 2, 1]) {
        let p = t.p.slice(v * 3, v * 3 + 3);
        let c = t.c.slice(v * 3, v * 3 + 3);
        let n = t.n.slice(v * 3, v * 3 + 3);
        let k = p.map(x => Math.round(x * 1000)).join(",") + "|" + c.join(",") + "|" + n.map(x => Math.round(x * 100)).join(",");
        let i = vk.get(k);
        if (i === undefined) {
          i = verts.length;
          verts.push({
            p,
            c,
            n
          });
          vk.set(k, i);
        }
        idx.push(i);
      }
    }
  }
  if (verts.length > 65535) {
    throw new Error("too many vertices");
  }
  let nv = verts.length;
  let ni = idx.length;
  let size = 14 + nv * 28 + 4 + ni * 2 + 2 + groups.length * 55 + 2;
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
  for (let v of verts) {
    for (let a = 0; a < 3; a++) {
      dv.setFloat32(o + a * 4, v.p[a], true);
      mn[a] = Math.min(mn[a], v.p[a]);
      mx[a] = Math.max(mx[a], v.p[a]);
    }
    dv.setUint8(o + 12, v.c[0]);
    dv.setUint8(o + 13, v.c[1]);
    dv.setUint8(o + 14, v.c[2]);
    dv.setUint8(o + 15, 255);
    for (let a = 0; a < 3; a++) {
      dv.setFloat32(o + 16 + a * 4, v.n[a], true);
    }
    o += 28;
  }
  // 巻き順は元のまま（読み込みで反転しているので、上で 0,2,1 の順に戻してある）
  dv.setUint32(o, ni, true);
  o += 4;
  for (let i of idx) {
    dv.setUint16(o, i, true);
    o += 2;
  }
  dv.setUint16(o, groups.length, true);
  o += 2;
  let start = 0;
  for (let [sh, g] of groups) {
    dv.setUint32(o, start, true);
    dv.setUint32(o + 4, g.length * 3, true);
    dv.setUint16(o + 8, 0, true);
    dv.setUint16(o + 10, sh, true);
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
    start += g.length * 3;
  }
  dv.setUint16(o, 0, true);
  o += 2;
  return buf;
}

// メッシュを読み、三角形（メッシュの座標・元の巻き順）とシェーダーの一覧にする
function meshTris(buf) {
  let dv = new DataView(buf);
  let nv = dv.getUint16(8, true);
  let o = 14;
  let P = new Float32Array(nv * 3);
  let C = new Uint8Array(nv * 3);
  let N = new Float32Array(nv * 3);
  for (let i = 0; i < nv; i++, o += 28) {
    for (let a = 0; a < 3; a++) {
      P[i * 3 + a] = dv.getFloat32(o + a * 4, true);
      N[i * 3 + a] = dv.getFloat32(o + 16 + a * 4, true);
      C[i * 3 + a] = dv.getUint8(o + 12 + a);
    }
  }
  let ni = dv.getUint32(o, true);
  o += 4;
  let idx = new Uint16Array(buf.slice(o, o + ni * 2));
  o += ni * 2;
  let shOf = new Uint16Array(ni / 3);
  try {
    let ns = dv.getUint16(o, true);
    o += 2;
    for (let s2 = 0; s2 < ns; s2++) {
      let st = dv.getUint32(o, true);
      let cnt = dv.getUint32(o + 4, true);
      let sh = dv.getUint16(o + 10, true);
      o += 38;
      let len = dv.getUint16(o, true);
      o += 2 + len + 12;
      for (let k = st / 3; k < (st + cnt) / 3 && k < shOf.length; k++) {
        shOf[k] = sh;
      }
    }
  } catch {}
  let tris = [];
  for (let k = 0; k < ni / 3; k++) {
    // 元の巻き順を「読み込み時に反転した後」と同じ向きで持つ（書くときに戻す）
    let vi = [idx[k * 3], idx[k * 3 + 2], idx[k * 3 + 1]];
    let p = [];
    let c = [];
    let n = [];
    for (let v of vi) {
      p.push(P[v * 3], P[v * 3 + 1], P[v * 3 + 2]);
      c.push(C[v * 3], C[v * 3 + 1], C[v * 3 + 2]);
      n.push(N[v * 3], N[v * 3 + 1], N[v * 3 + 2]);
    }
    tris.push({
      p,
      c,
      n,
      sh: shOf[k]
    });
  }
  return tris;
}

// 1 つにつながった長屋（並んだ格納庫など）を、間の「二重の仕切り壁」で切り分ける
function triClip(t, a, c, keepLess) {
  let V = [0, 1, 2].map(k => ({
    p: t.p.slice(k * 3, k * 3 + 3),
    c: t.c.slice(k * 3, k * 3 + 3),
    n: t.n.slice(k * 3, k * 3 + 3)
  }));
  let ins = v => keepLess ? v.p[a] <= c : v.p[a] >= c;
  let out = [];
  let lerp = (u, w) => {
    let f = (c - u.p[a]) / (w.p[a] - u.p[a]);
    let m = (x, y) => x.map((q, i) => q + (y[i] - q) * f);
    let p = m(u.p, w.p);
    p[a] = c;
    return {
      p,
      c: m(u.c, w.c).map(Math.round),
      n: m(u.n, w.n)
    };
  };
  for (let i = 0; i < 3; i++) {
    let u = V[i];
    let w = V[(i + 1) % 3];
    if (ins(u)) {
      out.push(u);
    }
    if (ins(u) !== ins(w)) {
      out.push(lerp(u, w));
    }
  }
  let res = [];
  for (let i = 1; i + 1 < out.length; i++) {
    let q = [out[0], out[i], out[i + 1]];
    res.push({
      p: q.flatMap(v => v.p),
      c: q.flatMap(v => v.c),
      n: q.flatMap(v => v.n),
      sh: t.sh
    });
  }
  return res;
}

function findBayCuts(tris, b) {
  let e = b.mx[1] - b.mn[1];
  let cuts = [];
  for (let a of [0, 2]) {
    let o = 2 - a;
    let W = b.mx[o] - b.mn[o];
    if (b.mx[a] - b.mn[a] < 24 || W < 8) {
      continue;
    }
    let bins = new Map();
    for (let i of b.tris) {
      let p = tris[i].p;
      let ux = p[3] - p[0];
      let uy = p[4] - p[1];
      let uz = p[5] - p[2];
      let vx = p[6] - p[0];
      let vy = p[7] - p[1];
      let vz = p[8] - p[2];
      let nx = uy * vz - uz * vy;
      let ny = uz * vx - ux * vz;
      let nz = ux * vy - uy * vx;
      let ar = Math.hypot(nx, ny, nz);
      if (ar < 0.000001) {
        continue;
      }
      let na = (a === 0 ? nx : nz) / ar;
      if (Math.abs(na) < 0.95) {
        continue;
      }
      let pos = (p[a] + p[a + 3] + p[a + 6]) / 3;
      if (pos < b.mn[a] + 8 || pos > b.mx[a] - 8) {
        continue;
      }
      let k = Math.round(pos * 4);
      let e = bins.get(k);
      if (!e) {
        bins.set(k, e = {
          pos: k / 4,
          o0: Infinity,
          o1: -Infinity,
          y0: Infinity,
          y1: -Infinity,
          ar: 0
        });
      }
      e.o0 = Math.min(e.o0, p[o], p[o + 3], p[o + 6]);
      e.o1 = Math.max(e.o1, p[o], p[o + 3], p[o + 6]);
      e.y0 = Math.min(e.y0, p[1], p[4], p[7]);
      e.y1 = Math.max(e.y1, p[1], p[4], p[7]);
      e.ar += ar / 2;
    }
    // 幅いっぱい・高さの半分以上・面としてある程度うまっている壁
    let walls = [...bins.values()].filter(e2 => e2.o1 - e2.o0 > W * 0.85 && e2.y1 - e2.y0 > e * 0.5 && e2.ar > (e2.o1 - e2.o0) * 0.05 * (e2.y1 - e2.y0));
    // 2 枚の壁が 0.5〜2.5 m 離れて並ぶ（厚い仕切り）＝ 2 つの建物の境目
    let cs = [];
    for (let w1 of walls) {
      for (let w2 of walls) {
        if (w2.pos > w1.pos && w2.pos - w1.pos >= 0.5 && w2.pos - w1.pos <= 2.5) {
          cs.push((w1.pos + w2.pos) / 2);
        }
      }
    }
    cs.sort((x, y) => x - y);
    let uniq = [];
    for (let c of cs) {
      if (!uniq.length || c - uniq.at(-1) > 3) {
        uniq.push(c);
      }
    }
    // どの区画も 10 m 以上
    let ok = [];
    let prev = b.mn[a];
    for (let c of uniq) {
      if (c - prev >= 10 && b.mx[a] - c >= 10) {
        ok.push(c);
        prev = c;
      }
    }
    if (ok.length) {
      cuts.push({
        a,
        cs: ok
      });
    }
  }
  if (cuts.length) {
    // 区切りが多い向き 1 つだけ
    return cuts.sort((x, y) => y.cs.length - x.cs.length)[0];
  } else {
    return null;
  }
}

function cutBy(tris, idxs, cut) {
  let n = cut.cs.length + 1;
  let parts = Array.from({
    length: n
  }, () => []);
  for (let i of idxs) {
    let cur = [tris[i]];
    for (let k = 0; k < cut.cs.length; k++) {
      let c = cut.cs[k];
      let next = [];
      for (let t of cur) {
        let v = [t.p[cut.a], t.p[cut.a + 3], t.p[cut.a + 6]];
        if (Math.max(...v) <= c + 0.0001) {
          parts[k].push(t);
        } else if (Math.min(...v) >= c - 0.0001) {
          next.push(t);
        } else {
          parts[k].push(...triClip(t, cut.a, c, true));
          next.push(...triClip(t, cut.a, c, false));
        }
      }
      cur = next;
    }
    parts[n - 1].push(...cur);
  }
  return parts.map(ts => {
    let c = {
      tris: [],
      mn: [Infinity, Infinity, Infinity],
      mx: [-Infinity, -Infinity, -Infinity]
    };
    for (let t of ts) {
      c.tris.push(tris.length);
      tris.push(t);
      for (let v = 0; v < 3; v++) {
        for (let q = 0; q < 3; q++) {
          c.mn[q] = Math.min(c.mn[q], t.p[v * 3 + q]);
          c.mx[q] = Math.max(c.mx[q], t.p[v * 3 + q]);
        }
      }
    }
    return c;
  }).filter(c => c.tris.length);
}

// 三角形の塊（建物ごと）を作る：つながり → XZ の範囲が重なる塊どうしをまとめる。平らで広い塊（土台）は別にする。小さな塊は近くの建物へ
function clusterTris(tris) {
  let key = (x, y, z) => `${Math.round(x * 200)},${Math.round(y * 200)},${Math.round(z * 200)}`;
  let vmap = new Map();
  let parent = [];
  let find = a => {
    while (parent[a] !== a) {
      parent[a] = parent[parent[a]];
      a = parent[a];
    }
    return a;
  };
  let vid = (x, y, z) => {
    let k = key(x, y, z);
    let i = vmap.get(k);
    if (i === undefined) {
      i = parent.length;
      parent.push(i);
      vmap.set(k, i);
    }
    return i;
  };
  let tv = tris.map(t => [vid(t.p[0], t.p[1], t.p[2]), vid(t.p[3], t.p[4], t.p[5]), vid(t.p[6], t.p[7], t.p[8])]);
  // いちばん下の平らな面（共通の土台）は、建物どうしをつなげてしまうので、つなぐときには数えない
  let y0 = Infinity;
  for (let t of tris) {
    y0 = Math.min(y0, t.p[1], t.p[4], t.p[7]);
  }
  let flatLow = tris.map(t => Math.max(t.p[1], t.p[4], t.p[7]) - y0 < 0.6 && Math.max(t.p[1], t.p[4], t.p[7]) - Math.min(t.p[1], t.p[4], t.p[7]) < 0.05);
  // 土台の三角形は、土台どうしだけでつなぐ
  let gid = new Map();
  let gv = i => {
    let g = gid.get(i);
    if (g === undefined) {
      g = parent.length;
      parent.push(g);
      gid.set(i, g);
    }
    return g;
  };
  tv.forEach((v, i) => {
    if (flatLow[i]) {
      tv[i] = v.map(gv);
    }
  });
  for (let [a, b, c] of tv) {
    parent[find(b)] = find(a);
    parent[find(c)] = find(a);
  }
  let comps = new Map();
  tris.forEach((t, i) => {
    let r = find(tv[i][0]);
    let c = comps.get(r);
    if (!c) {
      comps.set(r, c = {
        tris: [],
        mn: [Infinity, Infinity, Infinity],
        mx: [-Infinity, -Infinity, -Infinity]
      });
    }
    c.tris.push(i);
    for (let v = 0; v < 3; v++) {
      for (let a = 0; a < 3; a++) {
        c.mn[a] = Math.min(c.mn[a], t.p[v * 3 + a]);
        c.mx[a] = Math.max(c.mx[a], t.p[v * 3 + a]);
      }
    }
  });
  let list = [...comps.values()];
  let isFlat = c => c.mx[1] - c.mn[1] < 0.6 && (c.mx[0] - c.mn[0]) * (c.mx[2] - c.mn[2]) > 4;
  let flats = list.filter(isFlat);
  list = list.filter(c => !isFlat(c));
  // XZ の範囲が重なる（0.3 m 以内）ものをまとめる
  let ov = (a, b, m) => a.mn[0] - m <= b.mx[0] && b.mn[0] - m <= a.mx[0] && a.mn[2] - m <= b.mx[2] && b.mn[2] - m <= a.mx[2];
  let merge = (a, b) => {
    a.tris.push(...b.tris);
    for (let k = 0; k < 3; k++) {
      a.mn[k] = Math.min(a.mn[k], b.mn[k]);
      a.mx[k] = Math.max(a.mx[k], b.mx[k]);
    }
  };
  let changed = true;
  while (changed) {
    changed = false;
    for (let i = 0; i < list.length && !changed; i++) {
      for (let j = i + 1; j < list.length; j++) {
        if (ov(list[i], list[j], 0.3)) {
          merge(list[i], list[j]);
          list.splice(j, 1);
          changed = true;
          break;
        }
      }
    }
  }
  // 小さな塊（いちばん長い辺が 2.5 m 未満）は、6 m 以内のいちばん近い大きな塊へ
  let size = c => Math.max(c.mx[0] - c.mn[0], c.mx[2] - c.mn[2]);
  let big = list.filter(c => size(c) >= 2.5);
  let small = list.filter(c => size(c) < 2.5);
  for (let c of small) {
    let best = null;
    let bd = 6;
    for (let b of big) {
      let dx = Math.max(0, b.mn[0] - c.mx[0], c.mn[0] - b.mx[0]);
      let dz = Math.max(0, b.mn[2] - c.mx[2], c.mn[2] - b.mx[2]);
      let d = Math.hypot(dx, dz);
      if (d < bd) {
        bd = d;
        best = b;
      }
    }
    if (best) {
      merge(best, c);
    } else {
      big.push(c);
    }
  }
  // 長屋の切り分け（床・土台の板も、同じ建物の中なら同じ所で切る）
  let cutList = [];
  for (let b of [...big]) {
    let cut = findBayCuts(tris, b);
    if (!cut) {
      continue;
    }
    let box = {
      mn: [...b.mn],
      mx: [...b.mx]
    };
    let ps = cutBy(tris, b.tris, cut);
    if (!(ps.length < 2)) {
      big.splice(big.indexOf(b), 1, ...ps);
      cutList.push({
        box,
        cut,
        ps
      });
    }
  }
  for (let {
    box,
    cut,
    ps
  } of cutList) {
    for (let f of [...flats]) {
      let ix = Math.min(f.mx[0], box.mx[0]) - Math.max(f.mn[0], box.mn[0]);
      let iz = Math.min(f.mx[2], box.mx[2]) - Math.max(f.mn[2], box.mn[2]);
      if (ix > 0 && iz > 0 && ix * iz > (f.mx[0] - f.mn[0]) * 0.8 * (f.mx[2] - f.mn[2])) {
        flats.splice(flats.indexOf(f), 1);
        cutBy(tris, f.tris, cut).forEach(q => {
          let c0 = (q.mn[cut.a] + q.mx[cut.a]) / 2;
          let tgtB = ps.find(p => c0 >= p.mn[cut.a] - 0.01 && c0 <= p.mx[cut.a] + 0.01) || ps[0];
          merge(tgtB, q);
        });
      }
    }
  }
  // 平らな板：1 棟の中に収まる床は、その建物へ。何棟にもまたがるもの・どこにも乗らないものは「土台」として別に
  let inside = (f, b) => {
    let ix = Math.min(f.mx[0], b.mx[0]) - Math.max(f.mn[0], b.mn[0]);
    let iz = Math.min(f.mx[2], b.mx[2]) - Math.max(f.mn[2], b.mn[2]);
    return ix > 0 && iz > 0 && ix * iz > (f.mx[0] - f.mn[0]) * 0.6 * (f.mx[2] - f.mn[2]);
  };
  let hits = f => big.filter(b => ov(f, b, -0.5));
  let pads = [];
  for (let f of flats) {
    let h = hits(f);
    let own = big.find(b => inside(f, b));
    if (h.length === 1 && own) {
      merge(own, f);
    } else if (h.length === 0 && (f.mx[0] - f.mn[0]) * (f.mx[2] - f.mn[2]) < 100) {
      let best = null;
      let bd = 3;
      for (let b of big) {
        let d = Math.hypot(Math.max(0, b.mn[0] - f.mx[0], f.mn[0] - b.mx[0]), Math.max(0, b.mn[2] - f.mx[2], f.mn[2] - b.mx[2]));
        if (d < bd) {
          bd = d;
          best = b;
        }
      }
      if (best) {
        merge(best, f);
      } else {
        pads.push(f);
      }
    } else {
      pads.push(f);
    }
  }
  // 土台どうしで重なるもの（同じ高さの板の分割など）はまとめる
  for (changed = true; changed;) {
    changed = false;
    for (let i = 0; i < pads.length && !changed; i++) {
      for (let j = i + 1; j < pads.length; j++) {
        if (ov(pads[i], pads[j], 0.05) && Math.abs(pads[i].mn[1] - pads[j].mn[1]) < 0.3) {
          merge(pads[i], pads[j]);
          pads.splice(j, 1);
          changed = true;
          break;
        }
      }
    }
  }
  return {
    buildings: big,
    pads,
    cuts: cutList
  };
}

// タイル XML から、範囲（タイルの座標の箱）にある扉・シャッター・照明などの要素と、id でつながる要素を集める
const LOGIC_SECS = ["meshes", "physics_meshes", "lights_omni", "lights_spot", "lights_tube", "screens", "edit_areas", "interactables", "door_logic_nodes", "light_logic_nodes", "rotation_logic_nodes", "hangar_door_logic_nodes", "audio_logic_nodes", "tile_markers", "ladders", "perches", "fires"];
// boxes：建物ごとの範囲（タイルの座標）。要素はいちばん深く入っている建物 1 つにだけ入れる
function collectBundles(text, boxes, srcId, propSize = new Map()) {
  let els = [];
  for (let sec of LOGIC_SECS) {
    let m = text.match(new RegExp(`<${sec}>([\\s\\S]*?)<\\/${sec}>`));
    if (m) {
      for (let e of m[1].matchAll(/<(\w+)\b([^>]*?)(?:\/>|>([\s\S]*?)<\/\1>)/g)) {
        let a = parseAttrs(e[2]);
        let tm = (e[3] || "").match(/<transform\b([^>]*?)\/?>/);
        els.push({
          sec,
          xml: e[0],
          id: a.id || "",
          a,
          te: attrsToElements(tm ? tm[1] : "")
        });
      }
    }
  }
  let byId = new Map(els.filter(e => e.id).map(e => [e.id, e]));
  let refs = e => Object.entries(e.a).filter(([k, v]) => k !== "id" && byId.has(v)).map(([, v]) => byId.get(v));
  let referenced = new Set();
  for (let e of els) {
    for (let r of refs(e)) {
      referenced.add(r);
    }
  }
  // 持ち主：XZ でいちばん深く入っている建物（外なら 4 m まで）
  let owner = e => {
    let x = e.te[12];
    let y = e.te[13];
    let z = e.te[14];
    let best = -1;
    let bd = -4;
    boxes.forEach((b, k) => {
      if (!b || y < b.mn[1] - 2 || y > b.mx[1] + 2) {
        return;
      }
      let d = Math.min(x - b.mn[0], b.mx[0] - x, z - b.mn[2], b.mx[2] - z);
      if (d > bd) {
        bd = d;
        best = k;
      }
    });
    return {
      k: best,
      d: bd
    };
  };
  let own = new Map(els.map(e => [e, owner(e)]));
  let picks = boxes.map(() => new Set());
  // 種：建物の中のロジック・照明・印など（ただのメッシュ・当たり判定は「どこかから参照される動く物」だけ）
  for (let e of els) {
    // ただのメッシュは、小さな置き物（ワークベンチ・ロッカー・ベッドなど、8 m 以下）だけ
    if (e.id === srcId || (e.sec === "meshes" || e.sec === "physics_meshes") && !referenced.has(e) && (!e.a.parent_id || !byId.has(e.a.parent_id) || !referenced.has(byId.get(e.a.parent_id))) && (e.sec !== "meshes" || !((propSize.get((e.a.file_name || "").toLowerCase()) || 99) <= 8))) {
      continue;
    }
    let w = own.get(e);
    if (w.k >= 0 && w.d >= 0) {
      picks[w.k].add(e);
    }
  }
  // 置き物の当たり判定：同じ建物で、置き物とほぼ同じ位置にあるもの
  for (let e of els) {
    if (e.sec !== "physics_meshes" || e.id === srcId) {
      continue;
    }
    let w = own.get(e);
    if (w.k < 0 || picks[w.k].has(e)) {
      continue;
    }
    if ([...picks[w.k]].some(p => p.sec === "meshes" && Math.hypot(p.te[12] - e.te[12], p.te[13] - e.te[13], p.te[14] - e.te[14]) < 0.6 && /(.*)\.mesh$/i.test(p.a.file_name || "") && (e.a.file_name || "").toLowerCase().startsWith((p.a.file_name || "").toLowerCase().replace(/\.mesh$/, "")))) {
      picks[w.k].add(e);
    }
  }
  // id でつながるもの（参照先・参照元・親子）を足す。ただし同じ建物の近くにあるものだけ
  picks.forEach((pick, k) => {
    let grew = true;
    while (grew) {
      grew = false;
      for (let e of els) {
        if (pick.has(e) || e.id === srcId || own.get(e).k !== k) {
          continue;
        }
        if (refs(e).some(r => pick.has(r)) || [...pick].some(p => refs(p).includes(e))) {
          pick.add(e);
          grew = true;
        }
      }
    }
  });
  return picks.map(p => [...p]);
}

async function splitToStock() {
  let o = state.selected;
  if (!o || !o.userData.file || isBaseMesh(o) || o.parent === gimGroup) {
    setStatus("ばらすメッシュを 1 つ選んでください（建物がまとまったメッシュ）");
    return;
  }
  let t0 = mod.handle ? targetMod() : romDir ? targetRom() : null;
  if (!t0) {
    setStatus("ばらしたメッシュの保存先がありません（「フォルダを開く」で開くか、MOD フォルダを選んでください）");
    return;
  }
  tgt = t0;
  await ensureWritable(tgt);
  let ent = getEntry(o.userData.file);
  if (!ent) {
    setStatus("メッシュのファイルが見つかりません");
    return;
  }
  setStatus("メッシュをばらしています…");
  await new Promise(r => setTimeout(r, 20));
  let tris = meshTris(await (await ent.get()).arrayBuffer());
  let {
    buildings,
    pads,
    cuts
  } = clusterTris(tris);
  let phE = getEntry(physPathFor(o.userData.file) || "");
  let phys = phE ? readPhysRaw(await (await phE.get()).arrayBuffer()) : null;
  // 元のメッシュの置き場所（タイルの座標）と、そのタイルの XML
  let part = o.userData.part ? state.terrain && state.terrain.parts.find(q => q.name === o.userData.part) : null;
  let ox = part ? part.ox : 0;
  let oz = part ? part.oz : 0;
  let text = part ? part.text : state.tile.text;
  o.updateMatrix();
  let Mw = o.matrix.clone();
  let Mt = Mw.clone();
  Mt.elements[12] -= ox;
  Mt.elements[14] -= oz;
  let src = baseName(o.userData.file).replace(/\.mesh$/i, "");
  let items = [...buildings.map(c => ({
    c,
    pad: false
  })), ...pads.map(c => ({
    c,
    pad: true
  }))];
  if (items.length < 2) {
    setStatus("ばらせる建物が 1 つしか見つかりませんでした（つながった 1 棟のメッシュです）");
    return;
  }
  if (!confirm(`\u4FDD\u5B58\u5148\uFF1A${tgt.kind === "rom" ? "ROM（ゲームのフォルダ）" : "MOD フォルダ"}
\u300C${baseName(o.userData.file)}\u300D\u3092 ${buildings.length} \u68DF${pads.length ? `\u3068\u571F\u53F0 ${pads.length} \u679A` : ""}\u306B\u3070\u3089\u3057\u3066\u3001\u5EFA\u7269\u30B9\u30C8\u30C3\u30AF\uFF08meshes/sw_stock/\uFF09\u306B\u767B\u9332\u3057\u307E\u3059\u3002\u3088\u308D\u3057\u3044\u3067\u3059\u304B\uFF1F`)) {
    return;
  }
  let k = 0;
  let nLogic = 0;
  let made = [];
  let boxOf = c => {
    let corners = [];
    for (let x of [c.mn[0], c.mx[0]]) {
      for (let y of [c.mn[1], c.mx[1]]) {
        for (let z of [c.mn[2], c.mx[2]]) {
          corners.push(new THREE.Vector3(x, y, z).applyMatrix4(Mt));
        }
      }
    }
    return {
      mn: [0, 1, 2].map(a => Math.min(...corners.map(v => v.getComponent(a))) - 0.5),
      mx: [0, 1, 2].map(a => Math.max(...corners.map(v => v.getComponent(a))) + 0.5)
    };
  };
  // タイルにある小さな置き物の大きさ（メッシュを読んで調べる）
  let propSize = new Map();
  let ms = (text.match(/<meshes>([\s\S]*?)<\/meshes>/) || ["", ""])[1];
  for (let f of new Set([...ms.matchAll(/file_name="([^"]+\.mesh)"/gi)].map(m => m[1]))) {
    if (f.toLowerCase() !== o.userData.file.toLowerCase()) {
      try {
        let bb = (await getGeometry(f)).boundingBox;
        propSize.set(f.toLowerCase(), Math.max(bb.max.x - bb.min.x, bb.max.y - bb.min.y, bb.max.z - bb.min.z));
      } catch {}
    }
  }
  let bundles = collectBundles(text, items.map(({
    c,
    pad
  }) => pad ? null : boxOf(c)), o.userData.id, propSize);
  // 当たり判定も、建物を切った所で同じように切る
  let ptris = null;
  if (phys) {
    ptris = [];
    for (let q = 0; q < phys.length; q += 9) {
      ptris.push({
        p: [...phys.slice(q, q + 9)],
        c: [0, 0, 0, 0, 0, 0, 0, 0, 0],
        n: [0, 0, 0, 0, 0, 0, 0, 0, 0],
        sh: 0
      });
    }
    for (let {
      box,
      cut
    } of cuts) {
      let out = [];
      for (let t of ptris) {
        let cx = (t.p[0] + t.p[3] + t.p[6]) / 3;
        let cz = (t.p[2] + t.p[5] + t.p[8]) / 3;
        if (cx < box.mn[0] - 1 || cx > box.mx[0] + 1 || cz < box.mn[2] - 1 || cz > box.mx[2] + 1) {
          out.push(t);
          continue;
        }
        let tmp = [t];
        let ps = cutBy(tmp, [0], cut);
        for (let pc of ps) {
          for (let i of pc.tris) {
            out.push(tmp[i]);
          }
        }
      }
      ptris = out;
    }
  }
  // 当たり判定の三角形の持ち主（建物）：重心がいちばん深く入っている 1 棟だけ（となりの建物の壁が二重に付かないように）。土台は範囲で拾う
  let physOwner = ptris ? ptris.map(t => {
    let q = t.p;
    let cx = (q[0] + q[3] + q[6]) / 3;
    let cy = (q[1] + q[4] + q[7]) / 3;
    let cz = (q[2] + q[5] + q[8]) / 3;
    let best = -1;
    let bd = -0.5;
    items.forEach(({
      c,
      pad
    }, i) => {
      if (pad) {
        return;
      }
      let d = Math.min(cx - c.mn[0], c.mx[0] - cx, cz - c.mn[2], c.mx[2] - cz, cy - c.mn[1], c.mx[1] - cy);
      if (d > bd) {
        bd = d;
        best = i;
      }
    });
    return best;
  }) : null;
  for (let {
    c,
    pad
  } of items) {
    k++;
    let org = [(c.mn[0] + c.mx[0]) / 2, c.mn[1], (c.mn[2] + c.mx[2]) / 2];
    let T = c.tris.map(i => {
      let t = tris[i];
      return {
        ...t,
        p: t.p.map((v, j) => v - org[j % 3])
      };
    });
    let file = `meshes/sw_stock/${src}_${pad ? "pad" : "b"}${k}.mesh`;
    await writeModFile(file, new Uint8Array(writeMeshShaded(T)));
    // 当たり判定：重心がこの塊の範囲（0.5 m 広げる）に入る三角形
    let hasPhys = false;
    if (ptris) {
      let pp = [];
      ptris.forEach((t, ti) => {
        let q = t.p;
        let cx = (q[0] + q[3] + q[6]) / 3;
        let cy = (q[1] + q[4] + q[7]) / 3;
        let cz = (q[2] + q[5] + q[8]) / 3;
        if (pad ? cx >= c.mn[0] - 0.5 && cx <= c.mx[0] + 0.5 && cz >= c.mn[2] - 0.5 && cz <= c.mx[2] + 0.5 && cy >= c.mn[1] - 0.5 && cy <= c.mx[1] + 0.5 : physOwner[ti] === k - 1) {
          for (let j = 0; j < 9; j++) {
            pp.push(q[j] - org[j % 3]);
          }
        }
      });
      if (pp.length) {
        await writeModFile(file.replace(/\.mesh$/, "_phys.phys"), new Uint8Array(writePhys({
          pos: new Float32Array(pp),
          col: new Uint8Array(pp.length),
          nor: new Float32Array(pp.length)
        }).buf));
        hasPhys = true;
      }
    }
    // ロジックの束：この塊の範囲（タイルの座標）にある扉など。基準点（塊の底の中心）からの相対座標で持つ
    let O = Mt.clone().multiply(new THREE.Matrix4().makeTranslation(org[0], org[1], org[2]));
    let Oi = O.clone().invert();
    let bundle = pad ? [] : bundles[k - 1].map(e => ({
      sec: e.sec,
      id: e.id,
      file: e.a.file_name || "",
      xml: e.xml,
      te: [...new THREE.Matrix4().multiplyMatrices(Oi, new THREE.Matrix4().fromArray(e.te)).elements].map(v => +v.toFixed(5))
    }));
    nLogic += bundle.length;
    let rec = {
      file,
      src: o.userData.file,
      pad,
      size: [c.mx[0] - c.mn[0], c.mx[1] - c.mn[1], c.mx[2] - c.mn[2]].map(v => +v.toFixed(2)),
      phys: hasPhys,
      bundle,
      where: [...O.elements].map(v => +v.toFixed(5))
    };
    state.stock.set(file.toLowerCase(), rec);
    made.push(rec);
    if (!meshPaths.includes(file)) {
      meshPaths.push(file);
    }
  }
  await writeModFile(STOCK_JSON, JSON.stringify([...state.stock.values()]));
  geomCache.clear();
  buildCategoryOptions();
  $("assetCat").value = "sw_stock";
  renderAssetGrid();
  setStatus(`${made.filter(r => !r.pad).length} \u68DF${pads.length ? `\u3068\u571F\u53F0 ${pads.length} \u679A` : ""}\u306B\u5206\u3051\u3066\u3001\u5EFA\u7269\u30B9\u30C8\u30C3\u30AF\uFF08\u30A2\u30BB\u30C3\u30C8\u306E\u300Csw_stock\u300D\uFF09\u306B\u767B\u9332\u3057\u307E\u3057\u305F${nLogic ? `\u3002\u6249\u30FB\u30B7\u30E3\u30C3\u30BF\u30FC\u30FB\u7167\u660E\u306A\u3069\u306E\u30ED\u30B8\u30C3\u30AF ${nLogic} \u500B\u3082\u3001\u5EFA\u7269\u3054\u3068\u306B\u4E00\u7DD2\u306B\u767B\u9332\u3057\u307E\u3057\u305F` : ""}（元のメッシュはそのままです）`);
}

// 選択：add=true（Shift）なら追加・外す。objs に配列を渡すとまとめて選ぶ
// ---------------------------------------------------------------------------
// 選択・インスペクタ
// ---------------------------------------------------------------------------
state.sel = [];
function select(obj, add = false) {
  if (Array.isArray(obj)) {
    state.sel = add ? [...new Set([...state.sel, ...obj])] : [...obj];
  } else if (add && obj) {
    let k = state.sel.indexOf(obj);
    if (k >= 0) {
      state.sel.splice(k, 1);
    } else {
      state.sel.push(obj);
    }
  } else {
    state.sel = obj ? [obj] : [];
  }
  state.selected = state.sel[state.sel.length - 1] || null;
  try {
    updatePrefabBtn();
  } catch {}
  let on = state.sel.length > 0;
  if (on) {
    syncProxy();
    tc.attach(tcProxy);
    updateTcSnap();
  } else {
    tc.detach();
  }
  tc.enabled = on && !state.stamp;
  if (tc.getHelper) {
    tc.getHelper().visible = on && !state.stamp;
  }
  if (!tc.getHelper) {
    tc.visible = on && !state.stamp;
  }
  updateSelectionBox();
  refreshInspector();
  renderGimProps();
}

function updateSelectionBox() {
  selBoxes.children.forEach(c => c.geometry.dispose());
  disposeChildren(selBoxes);
  if (!state.sel.length) {
    selBox.visible = false;
    return;
  }
  if (state.sel.length === 1) {
    selBox.setFromObject(state.sel[0]);
    selBox.visible = true;
  } else {
    selBox.visible = false;
    for (let o of state.sel) {
      let b = new THREE.BoxHelper(o, 15901498);
      selBoxes.add(b);
    }
  }
  if (!tc.dragging) {
    syncProxy();
  }
  if (state.mode === "gim") {
    drawGimAux();
  }
}

function updateTcSnap() {
  let s = snapVal();
  tc.setTranslationSnap(s || null);
}
$("snapOn").onchange = updateTcSnap;
$("snapSize").onchange = updateTcSnap;
$("seaOn").onchange = () => {
  sea.visible = $("seaOn").checked;
};
let ins = {
  x: $("ix"),
  y: $("iy"),
  z: $("iz"),
  r: $("ir")
};
function refreshInspector() {
  let o = state.selected;
  $("insEmpty").hidden = !!o;
  $("insBody").hidden = !o;
  if (!o) {
    return;
  }
  ins.r.disabled = state.sel.length > 1;
  $("insName").textContent = state.sel.length > 1 ? `${state.sel.length} \u500B\u3092\u9078\u629E\u4E2D\uFF08\u6570\u5024\u306F\u6700\u5F8C\u306B\u9078\u3093\u3060 ${o.userData.id} \u306E\u3082\u306E\u3002\u5909\u3048\u308B\u3068\u5168\u90E8\u3092\u540C\u3058\u3060\u3051\u52D5\u304B\u3057\u307E\u3059\uFF09` : `${o.userData.id}\u3000${o.userData.file}${isBaseMesh(o) ? "（土台・地形）" : o.userData.existing ? "（元からあるメッシュ）" : ""}`;
  let act = document.activeElement;
  if (act !== ins.x) {
    ins.x.value = appFmt(o.position.x);
  }
  if (act !== ins.y) {
    ins.y.value = appFmt(o.position.y);
  }
  if (act !== ins.z) {
    ins.z.value = appFmt(o.position.z);
  }
  if (act !== ins.r) {
    ins.r.value = appFmt(+THREE.MathUtils.radToDeg(o.rotation.y).toFixed(3));
  }
  let pr = state.sel.length === 1 ? parsePrim(o.userData.file) : null;
  $("insPrim").hidden = !pr;
  $("insPrim").style.display = pr ? "flex" : "none";
  if (pr) {
    if (act !== $("ipW")) {
      $("ipW").value = pr.w;
    }
    if (act !== $("ipH")) {
      $("ipH").value = pr.h;
    }
    if (act !== $("ipD")) {
      $("ipD").value = pr.d;
    }
    $("ipCol").value = "#" + pr.hex;
  }
}

// 図形：置く・選んだものの大きさと色を変える
$("primPlace").onclick = () => {
  let v = (id, d) => Math.max(0.05, +$(id).value || d);
  startStamp(primName($("primKind").value, v("primW", 4), v("primH", 3), v("primD", 4), $("primCol").value));
};
async function changePrim() {
  let o = state.selected;
  let pr = o && parsePrim(o.userData.file);
  if (!pr) {
    return;
  }
  let v = (id, d) => Math.max(0.05, +$(id).value || d);
  let f = primName(pr.kind, v("ipW", pr.w), v("ipH", pr.h), v("ipD", pr.d), $("ipCol").value);
  if (f === o.userData.file) {
    return;
  }
  // 作っている間に選択が変わったら何もしない
  let g = await getGeometry(f);
  if (state.selected === o) {
    // 選択の枠も新しい大きさに合わせる
    pushUndo();
    o.geometry = g;
    o.userData.file = f;
    markDirty();
    updateSelectionBox();
    refreshInspector();
    setStatus(`\u56F3\u5F62\u3092 ${f.split("/").pop()} \u306B\u3057\u307E\u3057\u305F`);
  }
}
for (let n of ["ipW", "ipH", "ipD", "ipCol"]) {
  $(n).addEventListener("change", () => changePrim().catch(e => setStatus(e.message)));
}

function applyInspector() {
  let o = state.selected;
  if (!o) {
    return;
  }
  if (isBaseMesh(o) && !o.userData.baseOk && !confirmBaseMove(o)) {
    refreshInspector();
    return;
  }
  let num = (el, def) => {
    let v = parseFloat(el.value);
    if (Number.isFinite(v)) {
      return v;
    } else {
      return def;
    }
  };
  if (document.activeElement === ins.r) {
    if (state.sel.length > 1) {
      return;
    }
    setRotY(o, THREE.MathUtils.degToRad(num(ins.r, THREE.MathUtils.radToDeg(o.rotation.y))));
  } else {
    let d = new THREE.Vector3(num(ins.x, o.position.x), num(ins.y, o.position.y), num(ins.z, o.position.z)).sub(o.position);
    for (let q of state.sel) {
      q.position.add(d);
    }
  }
  for (let q of state.sel) {
    syncBaseItem(q);
  }
  updateSelectionBox();
  markDirty();
}
for (let n of Object.values(ins)) {
  n.addEventListener("focus", pushUndo);
  n.addEventListener("input", applyInspector);
  n.addEventListener("change", () => {
    applyInspector();
    refreshInspector();
  });
}
$("nudge").onchange = () => {
  let s = $("nudge").value;
  ins.x.step = ins.y.step = ins.z.step = s;
};
ins.r.step = $("rotStep").value;
$("rotStep").onchange = () => {
  ins.r.step = $("rotStep").value;
};
document.querySelectorAll("#inspector button[data-ax]").forEach(b => {
  b.onclick = () => {
    let d = +b.dataset.d;
    if (b.dataset.ax === "r") {
      rotateSel(d);
    } else {
      nudge(b.dataset.ax, d);
    }
  };
});
// 見た目の中心を軸に Y 回転する（基準点が離れたモデルでも振り回されない）
function setRotY(o, rad) {
  let before = visualCenter(o);
  o.rotation.y = rad;
  o.updateMatrixWorld(true);
  let after = visualCenter(o);
  o.position.x += before.x - after.x;
  o.position.z += before.z - after.z;
}

function nudge(ax, dir) {
  if (state.sel.length) {
    pushUndo();
    for (let o of state.sel) {
      o.position[ax] += dir * parseFloat($("nudge").value);
      o.position[ax] = +o.position[ax].toFixed(6);
      syncBaseItem(o);
    }
    updateSelectionBox();
    refreshInspector();
    markDirty();
  }
}

function rotateSel(dir) {
  let step = THREE.MathUtils.degToRad(parseFloat($("rotStep").value)) * dir;
  let step2 = i => {
    let s = Math.abs(step);
    let r = i / s;
    return (dir > 0 ? Math.floor(r + 0.000001) + 1 : Math.ceil(r - 0.000001) - 1) * s;
  };
  if (state.stamp) {
    state.stampRot = step2(state.stampRot);
    state.stamp.ghost.rotation.y = state.stampRot;
    updateHover();
    return;
  }
  if (state.gimPlace) {
    state.stampRot = step2(state.stampRot);
    updateHover();
    return;
  }
  if (state.sel.length) {
    pushUndo();
    if (state.sel.length === 1) {
      setRotY(state.sel[0], step2(state.sel[0].rotation.y));
    } else {
      // まとめて：全体の中心を軸に回す（並びごと回る）
      let C = selCenter();
      let c = Math.cos(step);
      let sn = Math.sin(step);
      for (let o of state.sel) {
        let a = o.parent && o.parent !== placedGroup && o.parent !== tileGroup ? o.parent.position : new THREE.Vector3();
        let vc = visualCenter(o);
        let dx = vc.x - C.x;
        let dz = vc.z - C.z;
        // three.js の Y 回転（x' = x cos + z sin, z' = -x sin + z cos）で中心ごと回す
        let nx = C.x + dx * c + dz * sn;
        let nz = C.z - dx * sn + dz * c;
        setRotY(o, o.rotation.y + step);
        let vc2 = visualCenter(o);
        o.position.x += nx - vc2.x;
        o.position.z += nz - vc2.z;
      }
    }
    for (let o of state.sel) {
      syncBaseItem(o);
    }
    updateSelectionBox();
    refreshInspector();
    markDirty();
  }
}

function deleteSel() {
  if (!state.sel.length) {
    return;
  }
  let gd = state.sel.filter(o => o.parent === gimGroup);
  if (gd.length) {
    pushUndo();
    select(null);
    let ids = new Set(gd.flatMap(o => [logicId(gimOf(o)), `swe${gimOf(o).uid}_edit`]));
    for (let o of gd) {
      gimGroup.remove(o);
      if (!["door", "bench"].includes(gimOf(o).kind)) {
        o.geometry.dispose();
      }
    }
    for (let o of gimObjs()) {
      let g = gimOf(o);
      if (g.kind === "switch") {
        g.targets = g.targets.filter(t => !ids.has(t));
      }
      if (g.kind === "bench" && ids.has(g.target)) {
        g.target = "";
      }
    }
    markDirty();
    drawGimAux();
    setStatus(`\u4ED5\u639B\u3051\u3092 ${gd.length} \u500B\u6D88\u3057\u307E\u3057\u305F\uFF08\u30B9\u30A4\u30C3\u30C1\u306E\u5BFE\u8C61\u304B\u3089\u3082\u5916\u3057\u307E\u3057\u305F\uFF09`);
    return;
  }
  let del = state.sel.filter(o => o.parent === placedGroup);
  let ex = state.sel.filter(o => o.userData.existing && !isBaseMesh(o));
  let base = state.sel.length - del.length - ex.length;
  if (!del.length && !ex.length) {
    setStatus("土台（地形）のメッシュは消せません");
    return;
  }
  if (!ex.length || !!confirm(`\u5143\u304B\u3089\u3042\u308B\u30E1\u30C3\u30B7\u30E5 ${ex.length} \u500B\u3092\u6D88\u3057\u307E\u3059\uFF08\u4FDD\u5B58\u3059\u308B\u3068\u30BF\u30A4\u30EB\u306E XML \u304B\u3089\u53D6\u308A\u9664\u304D\u307E\u3059\u3002\u540C\u3058\u4F4D\u7F6E\u306E\u5F53\u305F\u308A\u5224\u5B9A\u3082\u5916\u3057\u307E\u3059\uFF09\u3002
\u3088\u308D\u3057\u3044\u3067\u3059\u304B\uFF1F\uFF08Ctrl+Z \u3067\u623B\u305B\u307E\u3059\uFF09`)) {
    pushUndo();
    select(null);
    for (let o of del) {
      placedGroup.remove(o);
    }
    for (let o of ex) {
      o.userData.deleted = true;
      o.visible = false;
      o.userData.rc0 ||= o.raycast;
      o.raycast = () => {};
    }
    markDirty();
    setStatus(`${del.length + ex.length} \u500B\u3092\u524A\u9664\u3057\u307E\u3057\u305F${ex.length ? `\uFF08\u3046\u3061\u5143\u304B\u3089\u3042\u308B\u30E1\u30C3\u30B7\u30E5 ${ex.length} \u500B\uFF1A\u4FDD\u5B58\u3067\u53CD\u6620\uFF09` : ""}${base ? `\uFF08\u571F\u53F0 ${base} \u500B\u306F\u6D88\u305B\u306A\u3044\u306E\u3067\u6B8B\u3057\u307E\u3057\u305F\uFF09` : ""} \uFF0F \u914D\u7F6E\u6570 ${placedGroup.children.length}`);
  }
}

async function duplicateGims(src) {
  pushUndo();
  let s = snapVal() || 1;
  let made = [];
  for (let o of src) {
    gimSync(o);
    let g = JSON.parse(JSON.stringify(gimOf(o)));
    g.uid = state.nextGim++;
    g.te[12] += s;
    let q = await makeGimObj(g);
    gimGroup.add(q);
    made.push(q);
  }
  select(made);
  markDirty();
  setStatus(`\u4ED5\u639B\u3051\u3092 ${made.length} \u500B\u8907\u88FD\u3057\u307E\u3057\u305F\uFF08\u30B9\u30A4\u30C3\u30C1\u306E\u5BFE\u8C61\u306F\u305D\u306E\u307E\u307E\u3002\u8907\u88FD\u3057\u305F\u6249\u30FB\u7167\u660E\u306F\u3001\u307E\u3060\u3069\u306E\u30B9\u30A4\u30C3\u30C1\u306B\u3082\u3064\u306A\u304C\u3063\u3066\u3044\u307E\u305B\u3093\uFF09`);
}

function duplicateSel() {
  let gsrc = state.sel.filter(o => o.parent === gimGroup);
  if (gsrc.length) {
    duplicateGims(gsrc);
    return;
  }
  let src = state.sel.filter(o => !isBaseMesh(o));
  if (!src.length) {
    return;
  }
  pushUndo();
  let s = snapVal() || 1;
  let made = [];
  for (let o of src) {
    let m = new THREE.Mesh(o.geometry, MATS);
    m.rotation.order = "YXZ";
    m.position.copy(o.position);
    m.quaternion.copy(o.quaternion);
    m.scale.copy(o.scale);
    // 連結したタイルのメッシュ（タイルの座標）→ 全体の座標
    if (o.parent && o.parent !== placedGroup && o.parent !== tileGroup) {
      m.position.add(o.parent.position);
    }
    m.position.x += s;
    m.userData = {
      id: newId(),
      file: o.userData.file,
      withLogic: o.userData.withLogic !== false
    };
    placedGroup.add(m);
    attachBundle(m);
    made.push(m);
  }
  select(made);
  markDirty();
  if (made.length > 1) {
    setStatus(`${made.length} \u500B\u3092\u8907\u88FD\u3057\u307E\u3057\u305F`);
  }
}
$("btnDel").onclick = deleteSel;
$("btnDup").onclick = duplicateSel;
// カメラの向きに合わせて矢印キーの移動方向を決める（ゲーム座標の X/Z どちらか）
function camAxis(forward) {
  let v = new THREE.Vector3();
  camera.getWorldDirection(v);
  if (!forward) {
    v.cross(camera.up);
  }
  // ゲーム座標へ
  v.z *= -1;
  if (Math.abs(v.x) > Math.abs(v.z)) {
    return ["x", Math.sign(v.x)];
  } else {
    return ["z", Math.sign(v.z)];
  }
}
window.addEventListener("keydown", e => {
  let t = e.target;
  if (t && (t.tagName === "INPUT" || t.tagName === "SELECT" || t.tagName === "TEXTAREA")) {
    if (e.key === "Enter" || e.key === "Escape") {
      t.blur();
    }
    return;
  }
  let k = e.key;
  if (state.mode === "terrain") {
    if ((e.ctrlKey || e.metaKey) && k.toLowerCase() === "s") {
      e.preventDefault();
      saveXml(false);
      return;
    }
    if ((e.ctrlKey || e.metaKey) && k.toLowerCase() === "z") {
      e.preventDefault();
      undoRoad();
      return;
    }
    if (k === "[" || k === "]") {
      let r = $("tRadius");
      r.value = Math.max(2, Math.round((+r.value || 30) * (k === "]" ? 1.25 : 0.8)));
      updateHover();
      return;
    }
    if ("123456789".includes(k) && k.length === 1) {
      setBrush(["raise", "lower", "flatten", "smooth", "vmove", "split", "fill", "paint", "collapse"][+k - 1]);
      return;
    }
    if (k === "Escape") {
      state.rep = {
        selV: -1,
        edges: [],
        hover: null
      };
      $("tVert").hidden = true;
      drawRepair();
      return;
    }
    if (k === "Enter" && state.brush === "fill") {
      e.preventDefault();
      tryFill(true);
      return;
    }
    if ((k === "PageUp" || k === "PageDown") && state.brush === "vmove" && state.rep.selV >= 0) {
      e.preventDefault();
      nudgeVertex((k === "PageUp" ? 1 : -1) * (e.shiftKey ? 5 : e.altKey ? 0.1 : 0.5));
      return;
    }
    return;
  }
  if (platDrawing()) {
    if ((e.ctrlKey || e.metaKey) && k.toLowerCase() === "s") {
      e.preventDefault();
      saveXml(false);
      return;
    }
    if (k === "Backspace" || k === "Delete") {
      e.preventDefault();
      removePlatPoint();
    } else if (k === "Enter") {
      e.preventDefault();
      buildPlatform();
    } else if ((e.ctrlKey || e.metaKey) && k.toLowerCase() === "z") {
      e.preventDefault();
      undoPlatform();
    } else if (k === "Escape") {
      if (platMenuAt) {
        closePlatMenu();
      } else {
        clearPlatPoints();
      }
    }
    return;
  }
  // 鉄道モード（線路を引いていないとき）：Ctrl+Z は線路・地形の取り消し（スタンプの取り消しではない）
  if (state.mode === "rail" && !drawing() && (e.ctrlKey || e.metaKey) && k.toLowerCase() === "z") {
    e.preventDefault();
    let T = state.terrain;
    if (T && T.hist && T.hist.length) {
      undoRoad();
    } else {
      setStatus("取り消せる線路・地形の操作はありません（既存の線路の置き換えは「置き換えを取り消す」で戻します）");
    }
    return;
  }
  if (drawing()) {
    if ((e.ctrlKey || e.metaKey) && k.toLowerCase() === "s") {
      e.preventDefault();
      saveXml(false);
      return;
    }
    if (k === "Backspace" || k === "Delete") {
      e.preventDefault();
      removeRoadPoint();
    } else if (k === "Enter") {
      e.preventDefault();
      generateRoad();
    } else if ((e.ctrlKey || e.metaKey) && k.toLowerCase() === "z") {
      e.preventDefault();
      undoRoad();
    } else if (k === "Escape") {
      if (state.roadSel >= 0) {
        state.roadSel = -1;
        updateRoadPreview();
      } else {
        clearRoadPoints();
      }
    } else if (k === "PageUp" || k === "PageDown") {
      e.preventDefault();
      moveRoadPoint((k === "PageUp" ? 1 : -1) * (e.shiftKey ? 5 : 1), e.ctrlKey || e.metaKey);
    } else if (k === "t" || k === "T") {
      if (state.roadSel >= 0) {
        let p = state.roadPoints[state.roadSel];
        setPointType(state.roadSel, p.type === "elevated" ? "ground" : "elevated");
        setNextType(state.roadPoints[state.roadSel].type);
      } else {
        setNextType(state.nextPointType === "elevated" ? "ground" : "elevated");
      }
    }
    return;
  }
  if ((e.ctrlKey || e.metaKey) && k.toLowerCase() === "z") {
    e.preventDefault();
    doUndo();
    return;
  }
  if ((e.ctrlKey || e.metaKey) && k.toLowerCase() === "d") {
    e.preventDefault();
    duplicateSel();
    return;
  }
  if ((e.ctrlKey || e.metaKey) && k.toLowerCase() === "s") {
    e.preventDefault();
    saveXml(false);
    return;
  }
  if (k === "Escape") {
    if (state.gimPlace) {
      exitGimPlace();
    } else if (state.stamp) {
      exitStamp();
    } else {
      select(null);
    }
    return;
  }
  if (k === "Delete" || k === "Backspace") {
    e.preventDefault();
    deleteSel();
    return;
  }
  if (k === "r" || k === "R" || k === "e" || k === "E") {
    rotateSel(1);
    return;
  }
  if (k === "q" || k === "Q") {
    rotateSel(-1);
    return;
  }
  if (k === "f" || k === "F") {
    if (state.selected) {
      fitView(state.selected);
    }
    return;
  }
  if (!state.selected) {
    return;
  }
  let ax = null;
  let dir = 0;
  if (k === "ArrowUp") {
    [ax, dir] = camAxis(true);
  } else if (k === "ArrowDown") {
    [ax, dir] = camAxis(true);
    dir = -dir;
  } else if (k === "ArrowRight") {
    [ax, dir] = camAxis(false);
  } else if (k === "ArrowLeft") {
    [ax, dir] = camAxis(false);
    dir = -dir;
  } else if (k === "PageUp") {
    [ax, dir] = ["y", 1];
  } else if (k === "PageDown") {
    [ax, dir] = ["y", -1];
  }
  if (ax) {
    e.preventDefault();
    nudge(ax, dir * (e.shiftKey ? 10 : 1));
  }
});
// ---------------------------------------------------------------------------
// 元に戻す
// ---------------------------------------------------------------------------
function snapshot() {
  let placed = placedGroup.children.map(m => {
    m.updateMatrix();
    return {
      id: m.userData.id,
      file: m.userData.file,
      te: [...m.matrix.elements],
      wl: m.userData.withLogic !== false
    };
  });
  let existing = allExisting().map(m => {
    m.updateMatrix();
    return {
      obj: m,
      te: [...m.matrix.elements],
      del: !!m.userData.deleted
    };
  });
  let gims = gimObjs().map(o => {
    gimSync(o);
    return JSON.parse(JSON.stringify(gimOf(o)));
  });
  return {
    placed,
    existing,
    gims
  };
}

function pushUndo() {
  state.undo.push(snapshot());
  if (state.undo.length > 100) {
    state.undo.shift();
  }
}

async function doUndo() {
  let snap = state.undo.pop();
  if (!snap) {
    setStatus("これ以上戻せません");
    return;
  }
  select(null);
  disposeChildren(placedGroup);
  let placed = Array.isArray(snap) ? snap : snap.placed;
  for (let s of placed) {
    await addPlaced(s.file, s.te, s.id, undefined, typeof s.wl == "boolean" ? s.wl : undefined);
  }
  if (!Array.isArray(snap)) {
    for (let {
      obj,
      te,
      del
    } of snap.existing) {
      applyElements(obj, te);
      syncBaseItem(obj);
      obj.userData.deleted = !!del;
      obj.visible = !del;
      if (!del && obj.userData.rc0) {
        obj.raycast = obj.userData.rc0;
      }
    }
  }
  if (snap.gims) {
    for (let o of gimObjs()) {
      if (!["door", "bench"].includes(gimOf(o).kind)) {
        o.geometry.dispose();
      }
    }
    disposeChildren(gimGroup);
    for (let g of snap.gims) {
      gimGroup.add(await makeGimObj(g));
    }
    drawGimAux();
    renderGimProps(true);
  }
  markDirty();
  setStatus(`\u5143\u306B\u623B\u3057\u307E\u3057\u305F \uFF0F \u914D\u7F6E\u6570 ${placedGroup.children.length}`);
}

// ---------------------------------------------------------------------------
// XML 書き出し（元の XML はそのまま残し、stamp_ のメッシュだけ差し替える）
// ---------------------------------------------------------------------------
const townName = f => {
  let m = /^meshes\/sw_town\/([a-z0-9_]+)\.mesh$/i.exec(f || "");
  if (m && TOWN.some(t => t[0] === m[1].toLowerCase())) {
    return m[1].toLowerCase();
  } else {
    return null;
  }
};
function physPathFor(file) {
  let p = file.replace(/\.mesh$/i, "_phys.phys");
  if (PRIM_RE.test(file) || townName(file)) {
    return p;
  }
  let e = getEntry(p);
  if (e) {
    return e.path;
  } else {
    return null;
  }
}

function insertInto(text, tag, lines) {
  if (!lines.length) {
    return text;
  }
  let body = `${lines.join(`
`)}
`;
  let selfClose = new RegExp(`([\\t ]*)<${tag}\\/>`);
  if (selfClose.test(text)) {
    return text.replace(selfClose, (m, ind) => `${ind}<${tag}>
${body}${ind}</${tag}>`);
  }
  let close = new RegExp(`([\\t ]*)<\\/${tag}>`);
  if (close.test(text)) {
    return text.replace(close, (m, ind) => `${body}${ind}</${tag}>`);
  } else {
    return text.replace(/(<definition\b[^>]*>)/, `$1
	<${tag}>
${body}	</${tag}>`);
  }
}

// 位置 (x,z) を含む連結タイル（開いているタイルなら null）
function partAt(x, z) {
  let T = state.terrain;
  if (!T || !T.parts) {
    return null;
  }
  for (let pt of T.parts) {
    if (!pt.primary && Math.abs(x - pt.ox) <= TILE / 2 && Math.abs(z - pt.oz) <= TILE / 2) {
      return pt;
    }
  }
  return null;
}

const STRIP_SECS = ["physics_objects", "lights_omni", "lights_spot", "lights_tube", "edit_areas", "interactables", "door_logic_nodes", "light_logic_nodes", "rotation_logic_nodes", "hangar_door_logic_nodes", "audio_logic_nodes", "ladders", "perches"];
// 「元からあるものを全部消す」をしたタイル：照明・扉・作業エリア・はしごなどの元からある要素を XML から取り除く
function stripVanillaXml(text) {
  let t = text;
  for (let sec of STRIP_SECS) {
    t = t.replace(new RegExp(`<${sec}>[\\s\\S]*?<\\/${sec}>`), `<${sec}/>`);
  }
  return t;
}

function buildXml() {
  return buildTileXml(state.stripVanilla && state.stripVanilla === state.tile.name ? stripVanillaXml(state.tile.text) : state.tile.text, placedGroup.children.filter(m => !partAt(m.position.x, m.position.z)), 0, 0, tileGroup.children.filter(m => m.userData.existing), gimsFor(null));
}

function buildPartXml(pt) {
  return buildTileXml(pt.text, placedGroup.children.filter(m => partAt(m.position.x, m.position.z) === pt), pt.ox, pt.oz, pt.group ? pt.group.children.filter(m => m.userData.existing) : [], gimsFor(pt));
}

// タイル XML を作る：stamps（スタンプ、座標は ox,oz を引いてタイルの座標へ）と、動かした元からあるメッシュ existing を反映
function buildTileXml(text, stamps, ox, oz, existing, gims = []) {
  let t = stripGims(text);
  t = t.replace(/\r?\n[\t ]*<mesh\s+id="stamp_[^"]*"[^>]*?(?:\/>|>[\s\S]*?<\/mesh>)/g, "");
  t = t.replace(/\r?\n[\t ]*<physics_mesh\s+id="stamp_[^"]*"[^>]*?(?:\/>|>[\s\S]*?<\/physics_mesh>)/g, "");
  let meshLines = [];
  let physLines = [];
  let withPhys = $("physOn").checked;
  for (let m of stamps) {
    m.updateMatrix();
    let el = [...m.matrix.elements];
    el[12] -= ox;
    el[14] -= oz;
    let tf = elementsToTransformXml(el);
    let {
      id,
      file
    } = m.userData;
    meshLines.push(`		<mesh id="${id}" file_name="${file}">
			${tf}
		</mesh>`);
    let ph = withPhys && physPathFor(file);
    if (ph) {
      physLines.push(`		<physics_mesh id="${id}_phys" file_name="${ph}">
			${tf}
		</physics_mesh>`);
    }
  }
  // 建物ストックの扉・シャッターなどのロジック（id に __stamp_ が付いたもの）：毎回取り除いてから書き直す
  t = t.replace(/\r?\n[\t ]*<(\w+)\b[^>]*\bid="[^"]*__stamp_[^"]*"[^>]*?(?:\/>|>[\s\S]*?<\/\1>)/g, "");
  let bundleLines = {};
  for (let m of stamps) {
    let st = stockOf(m.userData.file);
    if (!st || !st.bundle || !st.bundle.length || m.userData.withLogic === false) {
      continue;
    }
    let el = [...m.matrix.elements];
    el[12] -= ox;
    el[14] -= oz;
    let M = new THREE.Matrix4().fromArray(el);
    let suf = "__" + m.userData.id;
    let ids = new Set(st.bundle.map(b => b.id).filter(Boolean));
    for (let b of st.bundle) {
      let x = b.xml.replace(/(\b[\w:.-]+)="([^"]*)"/g, (all, k, v) => ids.has(v) ? `${k}="${v}${suf}"` : all);
      let te = new THREE.Matrix4().multiplyMatrices(M, new THREE.Matrix4().fromArray(b.te)).elements;
      x = x.replace(/<transform\b[^>]*?\/>|<transform\b[^>]*?>\s*<\/transform>/, elementsToTransformXml([...te]));
      (bundleLines[b.sec] = bundleLines[b.sec] || []).push("\t\t" + x.trim());
    }
  }
  for (let [sec, lines] of Object.entries(bundleLines)) {
    t = insertInto(t, sec, lines);
  }
  t = insertInto(t, "meshes", meshLines);
  t = insertInto(t, "physics_meshes", physLines);
  // スポーン地点を置いたタイル：元からあるスポーン地点（marker_type 5）は外す（1 タイル 1 つ）
  if (gims.some(g => g.kind === "spawn")) {
    t = t.replace(/\r?\n[\t ]*<markers\b(?![^>]*\bid="swe\d+_)[^>]*\bmarker_type="5"[^>]*?(?:\/>|>[\s\S]*?<\/markers>)/g, "");
  }
  let gl = gimLines(gims, ox, oz, {
    hasFile: p => !!getEntry(p)
  });
  for (let [tag, lines] of Object.entries(gl.lines)) {
    t = insertInto(t, tag, lines);
  }
  // 元からあるメッシュを動かしていたら、その transform（と同じ位置にある当たり判定）を書き換える
  let moved = 0;
  let baseName2 = f => (f || "").replace(/\.[^./]+$/, "").replace(/_phys(ics)?$/i, "").toLowerCase();
  let removedN = 0;
  for (let m of existing.filter(q => q.userData.deleted)) {
    // 消した元からあるメッシュ：<mesh> と、同じ名前で元の位置にいちばん近い（2 m 以内）当たり判定を取り除く
    let id = m.userData.id;
    let te0 = m.userData.te0;
    t = t.replace(new RegExp(`\\r?\\n[\\t ]*<mesh\\b[^>]*\\bid="${id.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}"[^>]*?(?:\\/>|>[\\s\\S]*?<\\/mesh>)`), "");
    if (te0) {
      let best = null;
      let bd = 2;
      for (let mm of t.matchAll(/<physics_mesh\b([^>]*?)(?:\/>|>([\s\S]*?)<\/physics_mesh>)/g)) {
        let a = parseAttrs(mm[1]);
        if (baseName2(a.file_name) !== baseName2(m.userData.file)) {
          continue;
        }
        let tm = (mm[2] || "").match(/<transform\b([^>]*?)\/?>/);
        let te1 = attrsToElements(tm ? tm[1] : "");
        let d = Math.hypot(te1[12] - te0[12], te1[13] - te0[13], te1[14] - te0[14]);
        if (d < bd) {
          bd = d;
          best = mm[0];
        }
      }
      if (best) {
        t = t.replace(new RegExp("\\r?\\n[\\t ]*" + best.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")), "");
      }
    }
    removedN++;
  }
  for (let m of existing.filter(q => !q.userData.deleted)) {
    m.updateMatrix();
    let te = [...m.matrix.elements];
    let te0 = m.userData.te0;
    if (te0 && te.every((v, i) => Math.abs(v - te0[i]) < 0.00001)) {
      continue;
    }
    let tf = elementsToTransformXml(te);
    t = setBlockTransform(t, "mesh", a => a.id === m.userData.id, tf);
    let base = f => (f || "").replace(/\.[^./]+$/, "").replace(/_phys(ics)?$/i, "").toLowerCase();
    // 当たり判定：同じ名前のファイルで、元の位置にいちばん近いもの（2m 以内）を、メッシュと同じだけ動かす
    if (te0) {
      let best = null;
      let bd = 2;
      let k = 0;
      for (let mm of t.matchAll(/<physics_mesh\b([^>]*?)(?:\/>|>([\s\S]*?)<\/physics_mesh>)/g)) {
        let a = parseAttrs(mm[1]);
        k++;
        if (base(a.file_name) !== base(m.userData.file)) {
          continue;
        }
        let tm = (mm[2] || "").match(/<transform\b([^>]*?)\/?>/);
        let te1 = attrsToElements(tm ? tm[1] : "");
        let d = Math.hypot(te1[12] - te0[12], te1[13] - te0[13], te1[14] - te0[14]);
        if (d < bd) {
          bd = d;
          best = {
            id: a.id,
            te1
          };
        }
      }
      if (best) {
        let M = new THREE.Matrix4().fromArray(te).multiply(new THREE.Matrix4().fromArray(te0).invert()).multiply(new THREE.Matrix4().fromArray(best.te1));
        t = setBlockTransform(t, "physics_mesh", a => a.id === best.id, elementsToTransformXml(M.elements));
      }
    }
    moved++;
  }
  return {
    text: t,
    meshes: meshLines.length,
    phys: physLines.length,
    moved,
    removed: removedN,
    gims: gims.length,
    gimWarn: gl.warn
  };
}

// <tag ...>（または <tag .../>）のうち、条件に合うものの transform を差し替える
function setBlockTransform(text, tag, match, tf) {
  let re = new RegExp(`<${tag}\\b([^>]*?)(\\/>|>([\\s\\S]*?)<\\/${tag}>)`, "g");
  return text.replace(re, (all, attrs, rest, inner) => {
    let a = parseAttrs(attrs);
    let tm = (inner || "").match(/<transform\b([^>]*?)\/?>/);
    let te1 = attrsToElements(tm ? tm[1] : "");
    if (match(a, te1)) {
      if (rest === "/>") {
        return `<${tag}${attrs}>
			${tf}
		</${tag}>`;
      } else if (tm) {
        return all.replace(/<transform\b[^>]*?\/?>(?:<\/transform>)?/, tf);
      } else {
        return `<${tag}${attrs}>
			${tf}${inner}</${tag}>`;
      }
    } else {
      return all;
    }
  });
}

async function app_zk(n) {
  await ensureTerrainSoup();
  let terrain = state.terrain;
  if (!terrain || !terrain.idx) {
    return 0;
  }
  let e = 0;
  for (let i of terrain.parts) {
    let s = `data/tiles/${i.name}_map_geometry.bin`;
    let soup = terrain.soup;
    let pos = soup.pos;
    let col = soup.col;
    let l = p => {
      let g = (pos[p] + pos[p + 3] + pos[p + 6]) / 3 - i.ox;
      let m = (pos[p + 2] + pos[p + 5] + pos[p + 8]) / 3 - i.oz;
      return Math.abs(g) <= 520 && Math.abs(m) <= 520;
    };
    let c = 0;
    for (let p = 0; p < pos.length; p += 9) {
      if (l(p)) {
        c++;
      }
    }
    let h = new Float32Array(c * 9);
    let f = new Uint8Array(c * 9);
    let u = 0;
    for (let p = 0; p < pos.length; p += 9) {
      if (l(p)) {
        for (let g = 0; g < 9; g++) {
          h[u] = pos[p + g];
          f[u] = col[p + g];
          u++;
        }
      }
    }
    let d = mapGeometry(mapgeo_Yu([{
      pos: h,
      col: f,
      idx: null,
      dx: -i.ox,
      dz: -i.oz
    }]));
    if (n) {
      let p = false;
      try {
        await romFile(s + ".bak");
        p = true;
      } catch {}
      if (!p) {
        try {
          let g = await romFile(s);
          await writeModFile(s + ".bak", await g.arrayBuffer());
        } catch {}
      }
    }
    await writeModFile(s, d);
    e++;
    await new Promise(p => setTimeout(p, 0));
  }
  return e;
}

const app_Zu = n => {
  console.log("SAVE " + n);
  (state.saveTimes = state.saveTimes || []).push(n);
};
async function saveXml(toRom = false) {
  if (!state.tile) {
    return;
  }
  state.saveTimes = [];
  let t = performance.now();
  let gw = app_Qk();
  if (gw.length && !confirm(`\u4ED5\u639B\u3051\u306B\u3064\u3044\u3066\u306E\u6CE8\u610F:
\u30FB${gw.slice(0, 12).join(`
\u30FB`)}${gw.length > 12 ? `
\u2026\u307B\u304B ${gw.length - 12} \u4EF6` : ""}

\u3053\u306E\u307E\u307E\u66F8\u304D\u51FA\u3057\u307E\u3059\u304B\uFF1F`)) {
    return;
  }
  if (toRom) {
    if (!romDir) {
      alert("「別の方法で開く」で読み込んだ場合は ROM に書き込めません。「フォルダを開く」から開き直してください。");
      return;
    }
    tgt = targetRom();
  } else {
    tgt = mod.handle ? targetMod() : null;
  }
  if (tgt) {
    try {
      await ensureWritable(tgt);
      let names = [state.tile.name, ...(state.terrain && state.terrain.dirtyParts ? [...state.terrain.dirtyParts].filter(n => n !== state.tile.name) : [])];
      // メッシュ・スタンプを変えた連結タイルも
      if (state.terrain && state.terrain.parts) {
        for (let pt of state.terrain.parts) {
          if (!pt.primary && !names.includes(pt.name) && (pt.railChanged || buildPartXml(pt).text !== pt.text)) {
            names.push(pt.name);
          }
        }
      }
      let grp = stampName();
      let c = performance.now();
      for (let n of names) {
        if (toRom) {
          await backupRomTile(n, "書き出しの前", grp, names);
        } else {
          await backupModTile(n, "保存の前", grp, names);
        }
      }
      app_Zu(`backup ${names.length} tiles ${((performance.now() - c) / 1000).toFixed(1)}s`);
    } catch (e) {
      if (!confirm("バックアップを作れませんでした（" + e.message + "）。バックアップなしで書き出しますか？")) {
        return;
      }
    }
  }
  if (tgt) {
    setStatus(`${tgt.label} \u306B\u66F8\u304D\u8FBC\u307F\u4E2D\u2026\uFF08\u9053\u8DEF\u304C\u3042\u308B\u3068\u6570\u79D2\u304B\u304B\u308A\u307E\u3059\uFF09`);
  }
  // 線路のメッシュ（鉄道モードで作ったもの）
  if (state.railFiles && state.railFiles.size) {
    if (!tgt) {
      alert("線路のメッシュは、MOD フォルダか ROM に保存したときだけ書き出せます。");
      return;
    }
    let a = performance.now();
    try {
      let l = await app_K5();
      app_Zu(`rail files ${state.railFiles.size}\u2192${l} ${((performance.now() - a) / 1000).toFixed(1)}s`);
    } catch (e) {
      alert("線路のメッシュを書き出せませんでした: " + e.message);
      return;
    }
  }
  // 図形（直方体・多角柱）のメッシュ：置いてある分を名前から作って書き出す
  let prims = new Set();
  for (let o of placedGroup.children) {
    if (PRIM_RE.test(o.userData.file || "") || townName(o.userData.file)) {
      prims.add(o.userData.file);
    }
  }
  if (state.terrain && state.terrain.parts) {
    for (let pt of state.terrain.parts) {
      for (let o of pt.group ? pt.group.children : []) {
        if (PRIM_RE.test(o.userData && o.userData.file || "")) {
          prims.add(o.userData.file);
        }
      }
    }
  }
  if (prims.size) {
    if (!tgt) {
      alert("図形のメッシュは、MOD フォルダか ROM に保存したときだけ書き出せます（XML だけを書き出すとゲームでは表示されません）。");
    } else {
      try {
        for (let f of prims) {
          let tn = townName(f);
          let r = tn ? buildTown(tn) : primSoup(f);
          await writeModFile(f, writeMeshChunks(toTyped(r.S), 65520, true)[0]);
          await writeModFile(f.replace(/\.mesh$/i, "_phys.phys"), writePhys(toTyped(r.P)).buf);
        }
      } catch (e) {
        alert("図形のメッシュを書き出せませんでした: " + e.message);
        return;
      }
    }
  }
  // 仕掛けの本体で作るメッシュ（蛍光灯の直方体）を書き出す
  let gen = new Map();
  for (let o of gimObjs()) {
    for (let bp of bodyParts(gimOf(o))) {
      if (bp.gen) {
        gen.set(bp.file, bp.gen);
      }
    }
  }
  if (gen.size) {
    if (!tgt) {
      alert("蛍光灯の直方体のメッシュは、MOD フォルダか ROM に保存したときだけ書き出せます（XML だけを書き出すとゲームでは表示されません）。");
    } else {
      try {
        for (let [f, gq] of gen) {
          await writeModFile(f, writeMeshChunks(tubeSoup(gq.tube), 65520, true)[0]);
        }
      } catch (e) {
        alert("蛍光灯のメッシュを書き出せませんでした: " + e.message);
        return;
      }
    }
  }
  if (state.terrain && state.terrain.modified) {
    if (!tgt) {
      alert("道路（地形の変更）を保存するには、先に「📦 MODフォルダ」で保存先のMODを選ぶか、「ROMに直接書き出す」を使ってください。");
      return;
    }
    let a = performance.now();
    try {
      await saveTerrainToMod();
      app_Zu(`terrain ${((performance.now() - a) / 1000).toFixed(1)}s`);
    } catch (e) {
      alert("地形を保存できませんでした: " + e.message);
      console.error(e);
      return;
    }
  }
  let out = buildXml();
  let name = state.tile.path.split("/").pop();
  if (tgt) {
    try {
      await saveToMod(out.text, name);
    } catch (e) {
      alert(`${tgt.label} \u306B\u4FDD\u5B58\u3067\u304D\u307E\u305B\u3093\u3067\u3057\u305F: ${e.message}`);
      return;
    }
    state.tile.text = out.text;
    // 連結したタイル：メッシュを動かした・スタンプを置いたものも、それぞれのタイル XML に書き出す
    let partMsg = [];
    if (state.terrain && state.terrain.parts) {
      for (let pt of state.terrain.parts) {
        if (pt.primary) {
          continue;
        }
        let po = buildPartXml(pt);
        if (po.text !== pt.text || !!pt.railChanged) {
          try {
            await saveToMod(po.text, pt.name + ".xml");
            pt.text = po.text;
            partMsg.push(`${pt.name}\uFF08\u30B9\u30BF\u30F3\u30D7 ${po.meshes}\u30FB\u52D5\u304B\u3057\u305F\u30E1\u30C3\u30B7\u30E5 ${po.moved}${po.gims ? `\u30FB\u4ED5\u639B\u3051 ${po.gims}` : ""}\uFF09`);
          } catch (e) {
            alert(`${pt.name} \u3092\u4FDD\u5B58\u3067\u304D\u307E\u305B\u3093\u3067\u3057\u305F: ${e.message}`);
          }
        }
      }
    }
    let l = "";
    if (state.terrain && state.terrain.parts && $("saveMap").checked) {
      let h = performance.now();
      try {
        let f = await app_zk(toRom);
        l = f ? `\u3000\u{1F5FA} \u5730\u56F3 ${f} \u679A` : "";
        app_Zu(`map ${f} ${((performance.now() - h) / 1000).toFixed(1)}s`);
      } catch (e) {
        console.error(e);
        l = "\u3000⚠ 地図を書き出せませんでした（" + e.message + "）";
      }
    }
    for (let m of allExisting()) {
      m.updateMatrix();
      m.userData.te0 = [...m.matrix.elements];
    }
    if (state.terrain && state.terrain.parts) {
      for (let pt of state.terrain.parts) {
        pt.railChanged = false;
      }
    }
    if (state.railFiles) {
      state.railFiles.clear();
    }
    clearDirty();
    renderTileList();
    // 書き込んだ内容をディスクから読み直して確認（参照しているメッシュ・当たり判定のファイルがあるか）
    let verify = "";
    try {
      let rd = async rel => {
        let d = tgt.handle;
        let ps = rel.split("/");
        for (let q of ps.slice(0, -1)) {
          d = await d.getDirectoryHandle(q);
        }
        return (await d.getFileHandle(ps.at(-1))).getFile();
      };
      let disk = await (await rd("data/tiles/" + name)).text();
      if (disk !== out.text) {
        throw new Error("タイルXMLの中身が保存した内容と一致しません");
      }
      let r = [...disk.matchAll(/file_name="(meshes\/sw_roads\/[^"]+)"/g)].map(m => m[1]);
      for (let r2 of r) {
        if (!(await rd(r2)).size) {
          throw new Error(r2 + " が空です");
        }
      }
      verify = `\u3000\u2714 \u66F8\u304D\u8FBC\u307F\u3092\u78BA\u8A8D\uFF08\u9053\u8DEF\u306E\u30D5\u30A1\u30A4\u30EB ${r.length} \u500B\u3001${new Date().toLocaleTimeString()}\uFF09`;
    } catch (e) {
      alert("保存したファイルを読み直して確認したところ、問題がありました: " + e.message);
      verify = "\u3000⚠ 確認に失敗";
    }
    setStatus(`${tgt.label} \u306E data/tiles/${name} \u306B\u4FDD\u5B58\u3057\u307E\u3057\u305F\uFF08\u30B9\u30BF\u30F3\u30D7 ${out.meshes} \u500B\u3001\u5F53\u305F\u308A\u5224\u5B9A ${out.phys} \u500B${out.gims ? `\u3001\u4ED5\u639B\u3051 ${out.gims} \u500B` : ""}\uFF09${out.gimWarn.length ? `\u3000\u26A0 ${out.gimWarn.join(" / ")}` : ""}${partMsg.length ? `\u3000\u9023\u7D50\u30BF\u30A4\u30EB: ${partMsg.join("、")}` : ""}${verify}${l}${tgt.kind === "rom" ? "\u3000※元のファイルは .bak に残しています。ゲームに反映するにはゲームの再起動が必要です" : ""}${tgt.kind === "rom" && mod.index.has(state.tile.path.toLowerCase()) ? "\u3000※同じタイルを MOD も差し替えているため、ゲームでは MOD 側が優先されます" : ""}`);
    app_Zu(`total ${((performance.now() - t) / 1000).toFixed(1)}s`);
    return;
  }
  try {
    if (window.showSaveFilePicker) {
      let w = await (await window.showSaveFilePicker({
        id: "sw-save",
        suggestedName: name,
        types: [{
          description: "タイルXML",
          accept: {
            "application/xml": [".xml"]
          }
        }]
      })).createWritable();
      await w.write(out.text);
      await w.close();
    } else {
      let a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([out.text], {
        type: "application/xml"
      }));
      a.download = name;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    }
  } catch (e) {
    if (e.name === "AbortError") {
      return;
    }
    // 保存ダイアログが使えない環境ではダウンロードで保存
    let a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([out.text], {
      type: "application/xml"
    }));
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  }
  clearDirty();
  setStatus(`${name} \u3092\u66F8\u304D\u51FA\u3057\u307E\u3057\u305F\uFF08\u30B9\u30BF\u30F3\u30D7 ${out.meshes} \u500B\u3001\u5F53\u305F\u308A\u5224\u5B9A ${out.phys} \u500B\uFF09`);
}
$("btnSave").onclick = () => saveXml(false);
$("btnSaveRom").onclick = () => {
  if (!localStorage.getItem("sw-rom-ok")) {
    if (!confirm(`\u30C6\u30B9\u30C8\u7528\uFF1A\u30B2\u30FC\u30E0\u672C\u4F53\u306E rom \u30D5\u30A9\u30EB\u30C0\u306B\u76F4\u63A5\u66F8\u304D\u8FBC\u307F\u307E\u3059\u3002

\u30FB\u4E0A\u66F8\u304D\u3059\u308B\u30BF\u30A4\u30EBXML\u306F\u3001\u6700\u521D\u306E1\u56DE\u3060\u3051\u300C.bak\u300D\u3068\u3057\u3066\u5143\u306E\u30D5\u30A1\u30A4\u30EB\u3092\u6B8B\u3057\u307E\u3059
\u30FBSteam \u306E\u300C\u30D5\u30A1\u30A4\u30EB\u306E\u6574\u5408\u6027\u3092\u78BA\u8A8D\u300D\u3084\u3001\u30B2\u30FC\u30E0\u306E\u30A2\u30C3\u30D7\u30C7\u30FC\u30C8\u3067\u5143\u306B\u623B\u308A\u307E\u3059

\u7D9A\u3051\u307E\u3059\u304B\uFF1F\uFF08\u6B21\u56DE\u304B\u3089\u3053\u306E\u78BA\u8A8D\u306F\u51FA\u307E\u305B\u3093\uFF09`)) {
      return;
    }
    localStorage.setItem("sw-rom-ok", "1");
  }
  saveXml(true);
};
$("btnMod").onclick = openMod;
// ---------------------------------------------------------------------------
// ROM のバックアップ：書き出すたびに、その直前のファイルを <Stormworks>/sw_editor_backups/<タイル>/<日時>/ に残す
// ---------------------------------------------------------------------------
const BK_FILES = tile => [["tile.xml", `data/tiles/${tile}.xml`], ["instances.xml", `data/tiles/${tile}_instances.xml`], ["roads.json", roadsJsonFor(tile)], ["platforms.json", `meshes/sw_rails/${tile}_platforms.json`]];
async function romFile(rel) {
  let d = romDir;
  let ps = rel.split("/");
  for (let q of ps.slice(0, -1)) {
    d = await d.getDirectoryHandle(q);
  }
  return (await d.getFileHandle(ps.at(-1))).getFile();
}

async function romWrite(rel, data) {
  let d = romDir;
  let ps = rel.split("/");
  for (let q of ps.slice(0, -1)) {
    d = await d.getDirectoryHandle(q, {
      create: true
    });
  }
  let w = await (await d.getFileHandle(ps.at(-1), {
    create: true
  })).createWritable();
  await w.write(data);
  await w.close();
}

// タイル XML が参照するファイルのうち、一覧に無いものを ROM から探して入れる
async function indexRomRefs(tiles) {
  let added = 0;
  for (let t of tiles) {
    let text;
    try {
      text = await (await romFile(`data/tiles/${t}.xml`)).text();
    } catch {
      continue;
    }
    for (let m of text.matchAll(/file_name="([^"]+)"/g)) {
      let rel = m[1].replace(/\\/g, "/");
      let key = rel.toLowerCase();
      if (!index.has(key)) {
        try {
          let d = romDir;
          let ps = rel.split("/");
          for (let q of ps.slice(0, -1)) {
            d = await d.getDirectoryHandle(q);
          }
          let fh = await d.getFileHandle(ps.at(-1));
          let e = {
            path: rel,
            get: () => fh.getFile(),
            src: "rom"
          };
          romIndex.set(key, e);
          if (!mod.index.has(key)) {
            index.set(key, e);
          }
          added++;
        } catch {}
      }
    }
  }
  return added;
}

async function backupRoot(create) {
  let base = gameDir || romDir;
  if (gameDir && (await gameDir.queryPermission({
    mode: "readwrite"
  })) !== "granted" && (await gameDir.requestPermission({
    mode: "readwrite"
  })) !== "granted") {
    throw new Error("Stormworks フォルダへの書き込みが許可されませんでした");
  }
  return base.getDirectoryHandle("sw_editor_backups", {
    create
  });
}

const stampName = (d = new Date()) => `${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, "0")}${String(d.getDate()).padStart(2, "0")}-${String(d.getHours()).padStart(2, "0")}${String(d.getMinutes()).padStart(2, "0")}${String(d.getSeconds()).padStart(2, "0")}`;
async function backupRomTile(tile, note, group = null, tiles = null) {
  let o = await (await (await backupRoot(true)).getDirectoryHandle(tile, {
    create: true
  })).getDirectoryHandle(group || stampName(), {
    create: true
  });
  let n = {};
  let files = 0;
  for (let [name, rel] of BK_FILES(tile)) {
    try {
      n[name] = await (await romFile(rel)).text();
      files++;
    } catch {}
  }
  let meta = {
    tile,
    note,
    time: new Date().toISOString(),
    files,
    group,
    tiles: tiles || [tile]
  };
  let w = await (await o.getFileHandle("bundle.json", {
    create: true
  })).createWritable();
  await w.write(JSON.stringify({
    meta,
    files: n
  }));
  await w.close();
}

async function appAwait(n, t) {
  try {
    let e = JSON.parse(await (await (await n.getFileHandle("bundle.json")).getFile()).text());
    if (t in e.files) {
      return e.files[t];
    } else {
      return null;
    }
  } catch {}
  try {
    return await (await (await n.getFileHandle(t)).getFile()).text();
  } catch {
    return null;
  }
}

async function listBackups(tile) {
  let out = [];
  let td;
  try {
    td = await (await backupRoot(false)).getDirectoryHandle(tile);
  } catch {
    return out;
  }
  for await (let [name, h] of td.entries()) {
    if (h.kind !== "directory") {
      continue;
    }
    let meta = {};
    try {
      meta = JSON.parse(await (await (await h.getFileHandle("meta.json")).getFile()).text());
    } catch {
      try {
        meta = JSON.parse(await (await (await h.getFileHandle("bundle.json")).getFile()).text()).meta || {};
      } catch {}
    }
    out.push({
      name,
      dir: h,
      meta
    });
  }
  return out.sort((a, b) => a.name < b.name ? 1 : -1);
}

// 道路の記録（マップ全体で 1 ファイル）を「このタイルだけ」戻す：このタイルにかかる道路だけをバックアップの内容に入れ替える
function mergeRoadLogText(curText, bkText, tile) {
  if (!gridOf(tile)) {
    return bkText ?? curText;
  }
  let [ox, oz] = tileOff(tile);
  let H = TILE / 2;
  let touches = r => {
    for (let k = 0; k < r.line.length; k += 3) {
      if (Math.abs(r.line[k] - ox) <= H && Math.abs(r.line[k + 2] - oz) <= H) {
        return true;
      }
    }
    return false;
  };
  let cur = [];
  let bk = [];
  try {
    cur = JSON.parse(curText || "[]");
  } catch {}
  try {
    bk = JSON.parse(bkText || "[]");
  } catch {}
  return JSON.stringify([...cur.filter(r => !touches(r)), ...bk.filter(touches)]);
}

async function restoreBackup(tile, bk, only = false, group = null, tiles = null) {
  await ensureWritable(targetRom());
  // 戻す操作も取り消せるように
  await backupRomTile(tile, `\u300C${bk ? bk.name : "ゲームの元の状態"}\u300D\u306B\u623B\u3059\u524D`, group, tiles);
  if (bk) {
    for (let [name, rel] of BK_FILES(tile)) {
      let f = await appAwait(bk.dir, name);
      if (f !== null) {
        if (name === "roads.json" && only) {
          let cur = null;
          try {
            cur = await (await romFile(rel)).text();
          } catch {}
          await romWrite(rel, mergeRoadLogText(cur, f, tile));
          continue;
        }
        await romWrite(rel, f);
      }
    }
  } else {
    // ゲームの元の状態：最初に残した .bak から戻す。道路の記録は空にする
    for (let [, rel] of BK_FILES(tile).slice(0, 2)) {
      let f;
      try {
        f = await romFile(rel + ".bak");
      } catch {
        continue;
      }
      await romWrite(rel, await f.arrayBuffer());
    }
    try {
      await romFile(BK_FILES(tile)[2][1]);
      await romWrite(BK_FILES(tile)[2][1], "[]");
    } catch {}
    try {
      await romFile(BK_FILES(tile)[3][1]);
      await romWrite(BK_FILES(tile)[3][1], "[]");
    } catch {}
  }
  // ブラウザ側の道路の記録も戻した内容に合わせる
  let log = [];
  try {
    log = JSON.parse(await (await romFile(BK_FILES(tile)[2][1])).text()).map(r => ({
      ...r,
      saved: true
    }));
  } catch {}
  try {
    localStorage.setItem(logKeyFor(tile), JSON.stringify(log));
  } catch {}
}

// MOD のバックアップ：ブラウザ（IndexedDB）に残す（MOD フォルダに置くとワークショップに一緒に上がってしまうため）
const modBkKey = tile => `bk:mod:${mod.name}:${tile}`;
async function modFileText(rel) {
  try {
    let d = mod.handle;
    let ps = rel.split("/");
    for (let q of ps.slice(0, -1)) {
      d = await d.getDirectoryHandle(q);
    }
    return await (await (await d.getFileHandle(ps.at(-1))).getFile()).text();
  } catch {
    return null;
  }
}

async function backupModTile(tile, note, group = null, tiles = null) {
  let files = {};
  // null = MOD にはまだなかった
  for (let [name, rel] of BK_FILES(tile)) {
    files[name] = await modFileText(rel);
  }
  let list = (await kv.get(modBkKey(tile))) || [];
  list.unshift({
    name: group || stampName(),
    note,
    time: new Date().toISOString(),
    files,
    group,
    tiles: tiles || [tile]
  });
  await kv.set(modBkKey(tile), list.slice(0, 30));
}

async function restoreModBackup(tile, bk, only = false, group = null, tiles = null) {
  await ensureWritable(targetMod());
  await backupModTile(tile, `\u300C${bk.name}\u300D\u306B\u623B\u3059\u524D`, group, tiles);
  for (let [name, rel] of BK_FILES(tile)) {
    // 前の版のバックアップには無い種類のファイル：今のまま
    if (!(name in bk.files)) {
      continue;
    }
    let text = bk.files[name];
    if (name === "roads.json" && only) {
      text = mergeRoadLogText(await modFileText(rel), text, tile);
    }
    let d = mod.handle;
    let ps = rel.split("/");
    if (text == null) {
      try {
        // その時点では MOD に無かったファイル：消して ROM の内容に戻す
        for (let q of ps.slice(0, -1)) {
          d = await d.getDirectoryHandle(q);
        }
        await d.removeEntry(ps.at(-1));
      } catch {}
    } else {
      for (let q of ps.slice(0, -1)) {
        d = await d.getDirectoryHandle(q, {
          create: true
        });
      }
      let w = await (await d.getFileHandle(ps.at(-1), {
        create: true
      })).createWritable();
      await w.write(text);
      await w.close();
    }
  }
  let log = [];
  try {
    log = JSON.parse(bk.files["roads.json"] || "[]").map(r => ({
      ...r,
      saved: true
    }));
  } catch {}
  try {
    localStorage.setItem(logKeyFor(tile), JSON.stringify(log));
  } catch {}
}

// 同じ時に書き出したタイルのバックアップを探す（印 group があればそれで。前の版のバックアップは、同じ説明で 10 秒以内のもの）
async function romGroupMembers(tile, bk, lister = listBackups) {
  let out = [{
    tile,
    bk
  }];
  let root;
  try {
    root = await backupRoot(false);
  } catch {
    return out;
  }
  let t0 = Date.parse(bk.meta.time || "") || 0;
  let names = bk.meta.group && bk.meta.tiles ? bk.meta.tiles.filter(t => t !== tile) : [];
  if (!bk.meta.group) {
    if (!gridOf(tile)) {
      return out;
    }
    for await (let [n, h] of root.entries()) {
      if (h.kind === "directory" && n !== tile && gridOf(n) && gridOf(n).fam === gridOf(tile).fam) {
        names.push(n);
      }
    }
  }
  for (let t of names) {
    let list = await lister(t);
    let m = bk.meta.group ? list.find(x => x.meta.group === bk.meta.group) : list.find(x => x.meta.note === bk.meta.note && Math.abs((Date.parse(x.meta.time || "") || 0) - t0) < 10000);
    if (m) {
      out.push({
        tile: t,
        bk: m
      });
    }
  }
  return out;
}

async function openBackupDialog() {
  if (!state.tile) {
    alert("先にタイルを開いてください。");
    return;
  }
  let tile = state.tile.name;
  let shown = $("bkList");
  shown.textContent = "";
  // ボタンはいったんここに作り、全部そろってから表示する
  let list = document.createElement("div");
  $("bkTile").textContent = `\u30BF\u30A4\u30EB: ${tile}\u3000\uFF08MOD \u306E\u30D0\u30C3\u30AF\u30A2\u30C3\u30D7\u306F\u3053\u306E\u30D6\u30E9\u30A6\u30B6\u306B\u3001ROM \u306E\u30D0\u30C3\u30AF\u30A2\u30C3\u30D7\u306F ${gameDir ? "Stormworks" : "rom"}/sw_editor_backups/ \u306B\u4FDD\u5B58\uFF09`;
  $("bkDialog").showModal();
  // 読み込みは時間がかかるので、全部そろうまで「読み込み中…」を出す。同じタイルの一覧は一度だけ読む
  let loading = document.createElement("div");
  loading.className = "muted";
  loading.textContent = "バックアップを読み込み中…（全部そろうまでお待ちください）";
  shown.appendChild(loading);
  let bkCache = new Map();
  let listCached = async t => {
    if (!bkCache.has(t)) {
      bkCache.set(t, await listBackups(t));
    }
    return bkCache.get(t);
  };
  let fmt = n => n.replace(/^(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)(\d\d)$/, "$1/$2/$3 $4:$5:$6");
  let head = t => {
    let h = document.createElement("div");
    h.style.cssText = "font-weight:600;margin-top:6px";
    h.textContent = t;
    list.appendChild(h);
  };
  let none = t => {
    let d = document.createElement("div");
    d.className = "muted";
    d.textContent = t;
    list.appendChild(d);
  };
  // members: 同じ時に書き出したタイル [{tile, bk}]（自分を含む）。2 枚以上なら「このタイルだけ」「全部」を選べる
  let add = (label, sub, where, run, cls, members = null, runAll = null) => {
    if (members && members.length > 1) {
      let row = document.createElement("div");
      row.style.cssText = "display:flex;gap:6px";
      let others = members.filter(m => m.tile !== tile).map(m => m.tile).join("、");
      let b1 = document.createElement("button");
      b1.style.flex = "1";
      b1.innerHTML = `${label}<br><span class="muted" style="font-size:11.5px">${sub}\uFF0F\u3053\u306E\u30BF\u30A4\u30EB\u3060\u3051\u623B\u3059\uFF08${others} \u306F\u305D\u306E\u307E\u307E\u3002\u9053\u8DEF\u306E\u8A18\u9332\u306F\u3053\u306E\u30BF\u30A4\u30EB\u306E\u5206\u3060\u3051\u623B\u3059\uFF09</span>`;
      let b2 = document.createElement("button");
      b2.style.flex = "1";
      b2.innerHTML = `${label}<br><span class="muted" style="font-size:11.5px">\u5168\u90E8\u623B\u3059\uFF1A\u3053\u306E\u3068\u304D\u4E00\u7DD2\u306B\u66F8\u304D\u51FA\u3057\u305F ${members.length} \u679A\uFF08${members.map(m => m.tile).join("、")}\uFF09</span>`;
      b1.onclick = () => go(label, where, () => run(true), `\u300C${tile}\u300D\u3060\u3051`);
      b2.onclick = () => go(label, where, runAll, `${members.length} \u679A\u306E\u30BF\u30A4\u30EB\uFF08${members.map(m => m.tile).join("、")}\uFF09`);
      row.append(b1, b2);
      list.appendChild(row);
      return;
    }
    let b = document.createElement("button");
    b.innerHTML = `${label}<br><span class="muted" style="font-size:11.5px">${sub}</span>`;
    if (cls) {
      b.className = cls;
    }
    b.onclick = () => go(label, where, () => run(false), `\u300C${tile}\u300D`);
    list.appendChild(b);
  };
  let go = async (label, where, run, what) => {
    {
      let msg = `\u26A0 ${where} \u306E${what}\u3092\u300C${label}\u300D\u306E\u6642\u70B9\u306B\u623B\u3057\u307E\u3059\u3002

\u30FB\u4ECA\u30A8\u30C7\u30A3\u30BF\u3067\u7DE8\u96C6\u3057\u3066\u3044\u308B\u5185\u5BB9\uFF08\u4FDD\u5B58\u3057\u3066\u3044\u306A\u3044\u5909\u66F4\u3082\u542B\u3080\uFF09\u3068\u3001${where} \u306E\u30BF\u30A4\u30EB\u306E\u30D5\u30A1\u30A4\u30EB\u304C\u3001\u9078\u3093\u3060\u6642\u70B9\u306E\u5185\u5BB9\u306B\u7F6E\u304D\u63DB\u308F\u308A\u307E\u3059\u3002
\u30FB\u30B2\u30FC\u30E0\u306B\u53CD\u6620\u3059\u308B\u306B\u306F\u30B2\u30FC\u30E0\u306E\u518D\u8D77\u52D5\u304C\u5FC5\u8981\u3067\u3059\u3002
\u30FB\u5FF5\u306E\u305F\u3081\u3001\u623B\u3059\u76F4\u524D\u306E\u72B6\u614B\u3082\u81EA\u52D5\u3067\u30D0\u30C3\u30AF\u30A2\u30C3\u30D7\u3057\u307E\u3059\u3002

\u623B\u3057\u307E\u3059\u304B\uFF1F`;
      if (!confirm(msg)) {
        return;
      }
      // 連結していたタイル（開いているタイルからのずれ）を覚えておき、読み直したあとにつなぎ直す
      let linked = state.terrain && state.terrain.parts ? state.terrain.parts.filter(p => !p.primary).map(p => [p.name, Math.round(p.ox / TILE), Math.round(p.oz / TILE)]) : [];
      $("bkDialog").close();
      setStatus(`${where} \u306E${what}\u3092\u623B\u3057\u3066\u3044\u307E\u3059\u2026`);
      try {
        await run();
      } catch (e) {
        alert("戻せませんでした: " + e.message);
        setStatus("戻せませんでした: " + e.message);
        return;
      }
      clearDirty();
      // 戻したタイルが参照するファイルを、ファイルの一覧に入れ直す（一覧は開いたときに作るので、あとから作ったファイルが漏れていることがある）。古いメッシュの控えも捨てる
      // ファイルの一覧を作り直す（戻したタイルが参照するファイルを確実に見つけ、古いメッシュの控えも捨てる）
      if (where.startsWith("ROM")) {
        setStatus("戻したタイルのファイルを確かめています…");
        try {
          await indexRomRefs([state.tile.name, ...linked.map(q => q[0])]);
        } catch (e) {
          console.warn(e);
        }
      }
      geomCache.clear();
      // 保存していない線路・ホームなどのファイルは捨てる（戻した XML が参照しないため）
      state.railFiles = new Map();
      setStatus("戻した内容を読み込み直しています…");
      // MOD の一覧を読み直す
      if (where.startsWith("MOD")) {
        await useMod(mod.handle);
      }
      await loadTile(state.tile.path);
      if (linked.length) {
        try {
          await ensureTerrainSoup();
        } catch {}
        for (let [nm, dx, dz] of linked) {
          setStatus(`\u9023\u7D50\u3057\u3066\u3044\u305F\u30BF\u30A4\u30EB ${nm} \u3092\u3064\u306A\u304E\u76F4\u3057\u3066\u3044\u307E\u3059\u2026`);
          try {
            await addNeighborTile(state.tile.name, dx, dz);
            await loadPlatforms();
          } catch (e) {
            console.error(e);
          }
        }
      }
      if (state.mode !== "stamp") {
        await refreshTerrainView();
      }
      let shadowed = where.startsWith("ROM") && mod.handle ? [state.tile.name, ...linked.map(q => q[0])].filter(t => mod.index.has(`data/tiles/${t}.xml`.toLowerCase())) : [];
      setStatus(`${where} \u306E${what}\u3092\u300C${label}\u300D\u306E\u6642\u70B9\u306B\u623B\u3057\u307E\u3057\u305F\u3002\u30B2\u30FC\u30E0\u306B\u53CD\u6620\u3059\u308B\u306B\u306F\u30B2\u30FC\u30E0\u306E\u518D\u8D77\u52D5\u304C\u5FC5\u8981\u3067\u3059${shadowed.length ? `\u3000\u26A0 MOD\u300C${mod.name}\u300D\u306B\u3082 ${shadowed.join("、")} \u304C\u3042\u308B\u306E\u3067\u3001\u30A8\u30C7\u30A3\u30BF\u3068\u30B2\u30FC\u30E0\u3067\u306F MOD \u306E\u5185\u5BB9\u304C\u512A\u5148\u3055\u308C\u307E\u3059` : ""}`);
    }
  };
  // MOD
  if (mod.handle) {
    head(`MOD\u300C${mod.name}\u300D`);
    let items = (await kv.get(modBkKey(tile))) || [];
    if (!items.length) {
      none("まだバックアップはありません（MOD に保存するたびに自動で作られます）");
    }
    for (let it of items) {
      let members = [{
        tile,
        bk: it
      }];
      if (it.group && it.tiles) {
        for (let t of it.tiles) {
          if (t !== tile) {
            let o = ((await kv.get(modBkKey(t))) || []).find(x => x.group === it.group);
            if (o) {
              members.push({
                tile: t,
                bk: o
              });
            }
          }
        }
      }
      let grp = stampName();
      add(fmt(it.name), `${it.note}\u306E\u72B6\u614B${it.files["tile.xml"] === null ? "（MOD にこのタイルがなかった＝ゲームの元のタイル）" : ""}`, `MOD\u300C${mod.name}\u300D`, only => restoreModBackup(tile, it, only), null, members, async () => {
        let i = 0;
        for (let m of members) {
          setStatus(`\u623B\u3057\u3066\u3044\u307E\u3059\u2026\uFF08${++i}/${members.length}\uFF1A${m.tile}\uFF09`);
          await restoreModBackup(m.tile, m.bk, false, grp, members.map(x => x.tile));
        }
      });
    }
  }
  // ROM
  if (romDir) {
    head("ROM（ゲーム本体）");
    let items = [];
    try {
      items = await listCached(tile);
    } catch (e) {
      none("バックアップを読めませんでした: " + e.message);
    }
    if (!items.length) {
      none("まだバックアップはありません（ROM に書き出すたびに自動で作られます）");
    }
    for (let it of items) {
      let members = await romGroupMembers(tile, it, listCached);
      let grp = stampName();
      add(fmt(it.name), it.meta.note ? `${it.meta.note}\u306E\u72B6\u614B` : "", "ROM", only => restoreBackup(tile, it, only), null, members, async () => {
        let i = 0;
        for (let m of members) {
          setStatus(`\u623B\u3057\u3066\u3044\u307E\u3059\u2026\uFF08${++i}/${members.length}\uFF1A${m.tile}\uFF09`);
          await restoreBackup(m.tile, m.bk, false, grp, members.map(x => x.tile));
        }
      });
    }
    let hasBak = false;
    try {
      await romFile(`data/tiles/${tile}.xml.bak`);
      hasBak = true;
    } catch {}
    // 書き換えたタイル（.bak があるもの）を全部探す
    let bakTiles = [];
    try {
      let td = await (await romDir.getDirectoryHandle("data")).getDirectoryHandle("tiles");
      for await (let [n, h] of td.entries()) {
        let m = h.kind === "file" && n.match(/^(.+)\.xml\.bak$/);
        if (m && !m[1].endsWith("_instances")) {
          bakTiles.push(m[1]);
        }
      }
    } catch (e) {
      console.warn(e);
    }
    bakTiles.sort();
    if (hasBak || bakTiles.length) {
      head("ゲームの元の状態（最初に ROM へ書き出す前のファイル .bak）");
      let row = document.createElement("div");
      row.style.cssText = "display:flex;gap:6px";
      if (hasBak) {
        let b1 = document.createElement("button");
        b1.style.flex = "1";
        b1.className = "orig";
        b1.innerHTML = `\u3053\u306E\u30BF\u30A4\u30EB\u3060\u3051\u5143\u306B\u623B\u3059<br><span class="muted" style="font-size:11.5px">${tile} \u3060\u3051\u3002\u9053\u8DEF\u30FB\u30DB\u30FC\u30E0\u306E\u8A18\u9332\u3082\u6D88\u3048\u307E\u3059</span>`;
        b1.onclick = () => go("ゲームの元の状態", "ROM", () => restoreBackup(tile, null), `\u300C${tile}\u300D\u3060\u3051`);
        row.appendChild(b1);
      }
      if (bakTiles.length > (hasBak ? 1 : 0)) {
        let b2 = document.createElement("button");
        b2.style.flex = "1";
        b2.className = "orig";
        b2.innerHTML = `\u66F8\u304D\u63DB\u3048\u305F\u30BF\u30A4\u30EB\u3092\u5168\u90E8\u5143\u306B\u623B\u3059\uFF08${bakTiles.length} \u679A\uFF09<br><span class="muted" style="font-size:11.5px">${bakTiles.join("、")}</span>`;
        let grp = stampName();
        b2.onclick = () => go("ゲームの元の状態", "ROM", async () => {
          let i = 0;
          for (let t of bakTiles) {
            setStatus(`\u5143\u306B\u623B\u3057\u3066\u3044\u307E\u3059\u2026\uFF08${++i}/${bakTiles.length}\uFF1A${t}\uFF09`);
            await restoreBackup(t, null, false, grp, bakTiles);
          }
        }, `\u66F8\u304D\u63DB\u3048\u305F ${bakTiles.length} \u679A\u306E\u30BF\u30A4\u30EB\uFF08${bakTiles.join("、")}\uFF09`);
        row.appendChild(b2);
      }
      list.appendChild(row);
    }
  }
  for (shown.textContent = ""; list.firstChild;) {
    shown.appendChild(list.firstChild);
  }
}
$("btnRomBackup").onclick = openBackupDialog;
$("bkClose").onclick = () => $("bkDialog").close();
// バックアップを全部削除（ROM：sw_editor_backups フォルダごと／MOD：このブラウザに残したもの全部）。すべてのタイルが対象
async function deleteAllBackups() {
  let romTiles = 0;
  let romGroups = 0;
  let root = null;
  try {
    root = await backupRoot(false);
    for await (let [, h] of root.entries()) {
      if (h.kind === "directory") {
        romTiles++;
        for await (let [, g] of h.entries()) {
          if (g.kind === "directory") {
            romGroups++;
          }
        }
      }
    }
  } catch {
    root = null;
  }
  let modKeys = (await kv.keys()).filter(k => typeof k == "string" && k.startsWith("bk:mod:"));
  let modItems = 0;
  for (let k of modKeys) {
    modItems += ((await kv.get(k)) || []).length;
  }
  if (!romGroups && !modItems) {
    alert("削除するバックアップはありません。");
    return;
  }
  let r = `\u26A0 \u30D0\u30C3\u30AF\u30A2\u30C3\u30D7\u3092\u5168\u90E8\u524A\u9664\u3057\u307E\u3059\uFF08\u3059\u3079\u3066\u306E\u30BF\u30A4\u30EB\u304C\u5BFE\u8C61\u3067\u3059\uFF09\u3002

\u30FBROM\uFF1A${gameDir ? "Stormworks" : "rom"}/sw_editor_backups/ \u306E ${romTiles} \u30BF\u30A4\u30EB\u5206\u30FB${romGroups} \u4EF6
\u30FBMOD\uFF1A\u3053\u306E\u30D6\u30E9\u30A6\u30B6\u306B\u6B8B\u3057\u305F ${modItems} \u4EF6

\u524A\u9664\u3059\u308B\u3068\u300C\u30D0\u30C3\u30AF\u30A2\u30C3\u30D7\u306B\u623B\u3059\u300D\u3067\u5143\u306B\u623B\u305B\u306A\u304F\u306A\u308A\u307E\u3059\u3002\u30B2\u30FC\u30E0\u306E\u30D5\u30A1\u30A4\u30EB\uFF08\u4ECA\u306E\u30BF\u30A4\u30EB\u30FB\u7DDA\u8DEF\u30FB\u9053\u8DEF\uFF09\u306F\u305D\u306E\u307E\u307E\u3067\u3059\u3002

\u524A\u9664\u3057\u307E\u3059\u304B\uFF1F`;
  if (confirm(r)) {
    try {
      if (root) {
        await (gameDir || romDir).removeEntry("sw_editor_backups", {
          recursive: true
        });
      }
      for (let k of modKeys) {
        await kv.del(k);
      }
    } catch (e) {
      alert("削除できませんでした: " + e.message);
      return;
    }
    $("bkDialog").close();
    setStatus(`\u30D0\u30C3\u30AF\u30A2\u30C3\u30D7\u3092\u5168\u90E8\u524A\u9664\u3057\u307E\u3057\u305F\uFF08ROM ${romGroups} \u4EF6\u30FBMOD ${modItems} \u4EF6\uFF09`);
  }
}
$("bkDeleteAll").onclick = deleteAllBackups;
const gimGroup = new THREE.Group();
root.add(gimGroup);
const gimAux = new THREE.Group();
root.add(gimAux);
// 開いた状態のゴースト・光の範囲・スイッチの線・元からある照明
state.nextGim = 1;
state.vanilla = [];
state.vlights = [];
state.gimPlace = null;
const LIGHT_NAMES = {
  omni: "電球",
  spot: "投光器",
  tube: "蛍光灯"
};
// 作業エリアの種類（grid_size）。バニラのタイルで使われているもの
const AREA_TYPES = [["2", "ドック（船） 22.5×20.5×57.25", [22.5, 20.5, 57.25]], ["4", "格納庫（航空機） 36.5×10×35", [36.5, 10, 35]], ["7", "線路（列車） 5×6×25", [5, 6, 25]], ["6", "大型（静的） 36.5×20.5×36.5", [36.5, 20.5, 36.5], true], ["", "宇宙（ロケット） 22.5×57.25×22.5", [22.5, 57.25, 22.5]], ["5", "ベッド（見えない乗り物）", [0.75, 0.25, 1.75], true]];
const areaName = g => {
  let t = AREA_TYPES.find(a => a[0] === String(g.grid ?? ""));
  return `\u4F5C\u696D\u30A8\u30EA\u30A2\uFF08${t ? t[1].split(" ")[0] : "grid " + g.grid}\uFF09`;
};
const GIM_PRESETS = [["door", "🚪 開き戸", "扉をクリックすると開閉します", () => ({
  kind: "door",
  file: "meshes/door_plain_handle.mesh",
  mode: "rot",
  deg: 95,
  anim: 50,
  self: true
})], ["doorExt", "🚪 玄関ドア", "外向きの玄関ドア", () => ({
  kind: "door",
  file: "meshes/door_exterior.mesh",
  mode: "rot",
  deg: 95,
  anim: 50,
  self: true
})], ["slide", "↔ 引き戸", "横に滑って開きます", () => ({
  kind: "door",
  file: "meshes/door_sliding.mesh",
  mode: "move",
  axis: "x",
  dist: -1.04,
  anim: 100,
  self: true
})], ["shutter", "⬆ シャッター", "上に開く扉（扉をクリックで開閉。ボタンで開けたいときは「🔘 スイッチ」を足す）", () => ({
  kind: "door",
  file: "meshes/mainland_assets/door_hangar_v2.mesh",
  mode: "move",
  axis: "y",
  dist: "auto",
  anim: 300,
  self: true
})], ["hangar", "⇆ 格納庫の扉", "横に滑る大きな扉（扉をクリックで開閉）", () => ({
  kind: "door",
  file: "meshes/mainland_assets/door_hangar_v2.mesh",
  mode: "move",
  axis: "z",
  dist: -6.15,
  anim: 600,
  self: true
})], ["bulb", "💡 電球", "いつも点いている電球（あとからスイッチを足せます）。本体あり・なしは置いたあとに切り替え", () => ({
  kind: "light",
  ltype: "omni",
  radius: 4,
  color: [1, 1, 0.75],
  power: 1.4,
  halo: true,
  on: true,
  flicker: 0,
  body: "lamp"
})], ["bulbSw", "💡 電球＋スイッチ", "電球と、壁のスイッチ（続けてスイッチの場所をクリック）", () => ({
  kind: "light",
  ltype: "omni",
  radius: 4,
  color: [1, 1, 0.75],
  power: 1.4,
  halo: true,
  on: true,
  flicker: 0,
  body: "lamp"
}), "Light"], ["spot", "🔦 投光器", "斜め下を照らすスポットライト（本体なし。置いたあとに「投光器の柱」を選べます）", () => ({
  kind: "light",
  ltype: "spot",
  range: 30,
  fov: 40,
  pitch: 60,
  color: [1, 1, 0.9],
  power: 5,
  on: true,
  flicker: 0
})], ["floodPole", "🏟 照明タワー", "トレーラー型の照明タワー（高さ 13.7m、地面に置く）。足もとの操作盤で点け消し", () => ({
  kind: "light",
  ltype: "spot",
  range: 50,
  fov: 30,
  pitch: 22,
  color: [1, 1, 0.6],
  power: 10,
  on: true,
  flicker: 0,
  body: "flood",
  mount: "floor",
  self: true
})], ["tube", "▬ 蛍光灯", "細長い照明（本体は直方体。保存のときにメッシュを作って書き出します）", () => ({
  kind: "light",
  ltype: "tube",
  length: 2,
  radius: 6,
  color: [1, 1, 1],
  power: 1,
  on: true,
  flicker: 0,
  body: "tubebox"
})], ["bench", "🛠 ワークベンチ", "ワークベンチと、乗り物を作る・出す作業エリア（続けてエリアの場所をクリック）", () => ({
  kind: "bench",
  file: "meshes/workbench.mesh",
  target: ""
}), "area"], ["area", "⬚ 作業エリア", "乗り物を作る・出す範囲（ワークベンチから開く）", () => ({
  kind: "area",
  grid: "2",
  static: false,
  size: [22.5, 20.5, 57.25]
})], ["spawn", "🧍 スポーン地点", "この島（拠点）でプレイヤーが出てくる場所。足もとが位置、矢印が向き。置くと元からあるスポーン地点は保存のときに外します（1 つのタイルに 1 つ）", () => ({
  kind: "spawn"
})], ["switch", "🔘 スイッチ", "ドア・照明（元からあるものも）を操作するスイッチ。Alt＋クリックで対象を足す", () => ({
  kind: "switch",
  label: "Light",
  size: [0.25, 0.25, 0.08],
  targets: [],
  body: "button"
})]];
const gimName = g => g.kind === "spawn" ? "スポーン地点" : g.kind === "bench" ? "ワークベンチ" : g.kind === "area" ? areaName(g) : g.kind === "door" ? (DOOR_MESHES.find(d => d[0] === g.file) || [0, baseName(g.file)])[1] : g.kind === "light" ? g.body === "flood" ? "照明タワー" : LIGHT_NAMES[g.ltype] : `\u30B9\u30A4\u30C3\u30C1\u300C${g.label}\u300D`;
const gimOwner = o => {
  for (let q = o; q; q = q.parent) {
    if (q.userData && q.userData.gim) {
      return q;
    }
  }
  return null;
};
const gimObjs = () => gimGroup.children;
const gimOf = o => o && o.userData && o.userData.gim;
function gimSync(o) {
  o.updateMatrix();
  o.userData.gim.te = [...o.matrix.elements];
}

const hexOf = c => "#" + c.map(v => Math.round(Math.max(0, Math.min(1, v)) * 255).toString(16).padStart(2, "0")).join("");
// 仕掛けの見た目（ドアはメッシュ、照明は小さな球・棒、スイッチは箱）
async function gimGeometry(g) {
  if (g.kind === "door" || g.kind === "bench") {
    let geo = await getGeometry(g.file);
    geo.computeBoundingBox();
    let bb = geo.boundingBox;
    g.lmin = bb.min.toArray();
    g.lmax = bb.max.toArray();
    if (g.dist === "auto") {
      g.dist = +(bb.max.y - bb.min.y).toFixed(2);
    }
    return geo;
  }
  let geo;
  if (g.kind === "light") {
    geo = g.ltype === "tube" ? new THREE.BoxGeometry(g.length || 2, 0.06, 0.14) : new THREE.SphereGeometry(g.body ? 0.08 : g.ltype === "spot" ? 0.25 : 0.18, 12, 8);
    // 本体があれば、光の位置に
    geo.applyMatrix4(new THREE.Matrix4().fromArray(lightLocal(g)));
  } else if (g.kind === "spawn") {
    let body = new THREE.CylinderGeometry(0.35, 0.35, 1.8, 16).translate(0, 0.9, 0);
    let nose = new THREE.ConeGeometry(0.25, 0.6, 12).rotateX(Math.PI / 2).translate(0, 1.4, 0.55);
    geo = mergeGeometries([body.toNonIndexed(), nose.toNonIndexed()]);
  } else if (g.kind === "area") {
    geo = new THREE.BoxGeometry(...g.size);
  } else {
    geo = new THREE.BoxGeometry(...(g.size || [0.15, 0.2, 0.08]));
  }
  geo.computeBoundingBox();
  return geo;
}

function gimMaterial(g) {
  if (g.kind === "door" || g.kind === "bench") {
    return MATS;
  }
  if (g.kind === "spawn") {
    return new THREE.MeshBasicMaterial({
      color: 16734900
    });
  }
  if (g.kind === "area") {
    return new THREE.MeshBasicMaterial({
      color: 5231466,
      transparent: true,
      opacity: 0.08,
      depthWrite: false,
      side: THREE.DoubleSide
    });
  }
  let c = g.kind === "light" ? new THREE.Color(hexOf(g.color || [1, 1, 1])) : new THREE.Color(4638975);
  if (g.body) {
    return new THREE.MeshBasicMaterial({
      color: c,
      transparent: true,
      opacity: 0.3,
      depthWrite: false
    });
  } else {
    return new THREE.MeshBasicMaterial({
      color: c
    });
  }
}

async function makeGimObj(g) {
  let geo;
  try {
    geo = await gimGeometry(g);
  } catch (e) {
    setStatus(`${g.file} \u3092\u8AAD\u307F\u8FBC\u3081\u307E\u305B\u3093\uFF08${e.message}\uFF09`);
    geo = new THREE.BoxGeometry(0.9, 2, 0.1).translate(0.45, 1, 0);
    geo.computeBoundingBox();
    g.lmin = [0, 0, -0.05];
    g.lmax = [0.9, 2, 0.05];
    if (g.dist === "auto") {
      g.dist = 3;
    }
  }
  let o = new THREE.Mesh(geo, gimMaterial(g));
  applyElements(o, g.te);
  o.userData = {
    id: "swe" + g.uid,
    gim: g,
    file: gimName(g)
  };
  await addBodyMeshes(o, g);
  setGimVis(o);
  return o;
}

// 本体（照明・スイッチの見た目のメッシュ）を子として付ける
async function addBodyMeshes(o, g, mats = MATS) {
  for (let c of [...o.children]) {
    o.remove(c);
  }
  if (g.kind === "area") {
    let e = new THREE.LineSegments(new THREE.EdgesGeometry(o.geometry), new THREE.LineBasicMaterial({
      color: 5231466
    }));
    e.raycast = () => {};
    o.add(e);
    return;
  }
  for (let bp of bodyParts(g)) {
    try {
      let m = new THREE.Mesh(bp.gen ? geometryFromSoup(tubeSoup(bp.gen.tube)) : await getGeometry(bp.file), mats);
      applyElements(m, bp.m);
      m.userData.body = true;
      o.add(m);
    } catch {
      setStatus(`${bp.file} \u304C\u898B\u3064\u304B\u308A\u307E\u305B\u3093\uFF08\u672C\u4F53\u306A\u3057\u3067\u8868\u793A\u3057\u307E\u3059\uFF09`);
    }
  }
}

// 表示：ドアと本体はいつも。照明の球・スイッチの箱は仕掛けモードだけ
function setGimVis(o) {
  let g = gimOf(o);
  if (g.kind === "door" || g.kind === "bench") {
    o.visible = true;
    return;
  }
  if (g.kind === "area") {
    o.visible = state.mode === "gim";
    return;
  }
  let on = state.mode === "gim";
  if (o.children.length) {
    o.visible = true;
    o.material.visible = on;
  } else {
    o.visible = on;
    o.material.visible = true;
  }
}

// 形・色を変えたとき
async function rebuildGimObj(o) {
  let g = gimOf(o);
  gimSync(o);
  let geo = await gimGeometry(g).catch(() => null);
  if (!geo) {
    setStatus(`${g.file} \u3092\u8AAD\u307F\u8FBC\u3081\u307E\u305B\u3093`);
    return;
  }
  if (g.kind !== "door" && g.kind !== "bench") {
    o.geometry.dispose();
  }
  o.geometry = geo;
  if (g.kind !== "door" && g.kind !== "bench") {
    o.material = gimMaterial(g);
  }
  o.userData.file = gimName(g);
  await addBodyMeshes(o, g);
  setGimVis(o);
  updateSelectionBox();
  drawGimAux();
}

function updateGimVis() {
  for (let o of gimObjs()) {
    setGimVis(o);
  }
  gimAux.visible = state.mode === "gim";
}

// タイル XML から読み戻す（連結タイルは ox,oz ずらし。番号がぶつかったら振り直して、スイッチの的も直す）
async function loadGimsFrom(text, ox = 0, oz = 0, part = null) {
  let r = parseGims(text, ox, oz);
  let used = new Set(gimObjs().map(o => gimOf(o).uid));
  let ren = new Map();
  for (let g of r.gims) {
    if (used.has(g.uid)) {
      let n = Math.max(state.nextGim, ...used) + 1;
      ren.set(`swe${g.uid}_logic`, `swe${n}_logic`);
      g.uid = n;
      used.add(n);
    } else {
      used.add(g.uid);
    }
  }
  for (let g of r.gims) {
    if (g.kind === "switch") {
      g.targets = g.targets.map(t => ren.get(t) || t);
    }
  }
  for (let g of r.gims) {
    let o = await makeGimObj(g);
    if (part) {
      o.userData.fromPart = part;
    }
    gimGroup.add(o);
    state.nextGim = Math.max(state.nextGim, g.uid + 1);
  }
  state.vanilla.push(...r.vanilla.map(v => ({
    ...v,
    part
  })));
  state.vlights.push(...r.vlights.map(q => ({
    p: q,
    part
  })));
  state.vgraphs = (state.vgraphs || []).filter(v => v.part !== part);
  state.vgraphs.push({
    part,
    graph: r.graph
  });
  drawGimAux();
  drawVanilla();
  drawRailTags();
  loadPlatforms();
  return r.gims.length;
}

function clearGims() {
  state.stripVanilla = null;
  select(null);
  for (let o of gimObjs()) {
    if (!["door", "bench"].includes(gimOf(o).kind)) {
      o.geometry.dispose();
    }
  }
  disposeChildren(gimGroup);
  state.nextGim = 1;
  state.vanilla = [];
  state.vlights = [];
  state.vgraphs = [];
  state.vanSel = null;
  drawGimAux();
  drawVanilla();
}

// 保存用：位置で振り分け
function gimsFor(pt) {
  return gimObjs().filter(o => {
    gimSync(o);
    return partAt(o.position.x, o.position.z) === pt;
  }).map(gimOf);
}

const vanAux = new THREE.Group();
root.add(vanAux);
vanAux.visible = false;
const VAN_COL = {
  light: 16769126,
  door: 4638975,
  area: 16752704,
  rotate: 13798655,
  other: 11579568
};
const interColor = i => i.type === 2 ? VAN_COL.area : /door|hatch|gate|shutter/i.test(i.label) ? VAN_COL.door : /light/i.test(i.label) ? VAN_COL.light : VAN_COL.other;
const labelTexCache = new Map();
function labelSprite(text, color) {
  let key = text + "|" + color;
  let tex = labelTexCache.get(key);
  if (!tex) {
    let c = document.createElement("canvas");
    let ctx = c.getContext("2d");
    ctx.font = "bold 28px sans-serif";
    let w = Math.ceil(ctx.measureText(text).width) + 16;
    c.width = w;
    c.height = 40;
    ctx.font = "bold 28px sans-serif";
    ctx.fillStyle = "rgba(16,20,24,.75)";
    ctx.fillRect(0, 0, w, 40);
    ctx.fillStyle = "#" + color.toString(16).padStart(6, "0");
    ctx.fillText(text, 8, 29);
    tex = new THREE.CanvasTexture(c);
    tex.userData = {
      aspect: w / 40
    };
    labelTexCache.set(key, tex);
  }
  let sp = new THREE.Sprite(new THREE.SpriteMaterial({
    map: tex,
    depthTest: false,
    transparent: true,
    sizeAttenuation: false
  }));
  sp.scale.set(tex.userData.aspect * 0.02, 0.02, 1);
  sp.renderOrder = 12;
  sp.center.set(0.5, 0);
  return sp;
}

// 箱の辺（中心 c・大きさ s・行列 M）を線分の配列に足す
function boxEdges(arr, colArr, M, s, color) {
  let h = s.map(v => v / 2);
  let C = new THREE.Color(color);
  let P = [];
  for (let i = 0; i < 8; i++) {
    P.push(new THREE.Vector3(i & 1 ? h[0] : -h[0], i & 2 ? h[1] : -h[1], i & 4 ? h[2] : -h[2]).applyMatrix4(M));
  }
  for (let [a, b] of [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]]) {
    arr.push(...P[a].toArray(), ...P[b].toArray());
    colArr.push(C.r, C.g, C.b, C.r, C.g, C.b);
  }
}

function drawVanilla() {
  vanAux.traverse(q => {
    if (q.geometry) {
      q.geometry.dispose();
    }
    if (q.material) {
      q.material.dispose();
    }
  });
  disposeChildren(vanAux);
  let on = state.mode === "gim" && (!$("gimVanOn") || $("gimVanOn").checked);
  vanAux.visible = on;
  if (!on) {
    return;
  }
  let box = [];
  let boxC = [];
  let link = [];
  let linkC = [];
  let hi = [];
  let nI = 0;
  let nA = 0;
  for (let {
    part,
    graph
  } of state.vgraphs || []) {
    for (let it of graph.inter) {
      nI++;
      let col = interColor(it);
      let M = new THREE.Matrix4().makeTranslation(...it.p);
      boxEdges(box, boxC, M, it.size, col);
      let sp = labelSprite(it.label || it.id, col);
      sp.position.set(it.p[0], it.p[1] + it.size[1] / 2 + 0.05, it.p[2]);
      vanAux.add(sp);
      let sel = state.vanSel && state.vanSel.inter === it;
      for (let t of resolveVanilla(graph, it.target)) {
        let C = new THREE.Color(VAN_COL[t.kind] || VAN_COL.other);
        (sel ? hi : link).push(...it.p, ...t.p);
        if (!sel) {
          linkC.push(C.r, C.g, C.b, C.r, C.g, C.b);
        }
      }
    }
    for (let [id, A] of Object.entries(graph.areas)) {
      nA++;
      boxEdges(box, boxC, new THREE.Matrix4().fromArray(A.te), A.size, 13666874);
      if (A.size[0] > 2) {
        let sp = labelSprite(`\u4F5C\u696D\u30A8\u30EA\u30A2 ${id}`, 13666874);
        sp.position.set(A.te[12], A.te[13] + A.size[1] / 2, A.te[14]);
        vanAux.add(sp);
      }
    }
  }
  let seg = (arr, colArr, mat) => {
    if (!arr.length) {
      return;
    }
    let g = new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute(arr, 3));
    if (colArr) {
      g.setAttribute("color", new THREE.Float32BufferAttribute(colArr, 3));
    }
    let l = new THREE.LineSegments(g, mat);
    l.renderOrder = 10;
    l.raycast = () => {};
    vanAux.add(l);
  };
  seg(box, boxC, new THREE.LineBasicMaterial({
    vertexColors: true,
    depthTest: false,
    transparent: true,
    opacity: 0.85
  }));
  seg(link, linkC, new THREE.LineBasicMaterial({
    vertexColors: true,
    depthTest: false,
    transparent: true,
    opacity: 0.55
  }));
  seg(hi, null, new THREE.LineBasicMaterial({
    color: 16777215,
    depthTest: false,
    transparent: true
  }));
  let info = $("gimVanInfo");
  if (info) {
    info.textContent = `\u62BC\u3059\u3068\u3053\u308D ${nI} \u500B\u30FB\u4F5C\u696D\u30A8\u30EA\u30A2 ${nA} \u500B`;
  }
}

// 元からある「押すところ」をクリックで選ぶ（読み取りだけ）
function pickVanilla() {
  if (!vanAux.visible) {
    return null;
  }
  let inv = new THREE.Matrix4().copy(root.matrixWorld).invert();
  let ray = raycaster.ray.clone().applyMatrix4(inv);
  let hit = new THREE.Vector3();
  let best = null;
  let bd = Infinity;
  for (let v of state.vgraphs || []) {
    for (let it of v.graph.inter) {
      let c = new THREE.Vector3(...it.p);
      let h = new THREE.Vector3(...it.size.map(q => Math.max(q, 0.2) / 2));
      if (ray.intersectBox(new THREE.Box3(c.clone().sub(h), c.clone().add(h)), hit)) {
        let d = hit.distanceTo(ray.origin);
        if (d < bd) {
          bd = d;
          best = {
            part: v.part,
            graph: v.graph,
            inter: it
          };
        }
      }
    }
  }
  return best;
}

function vanInfoHtml(v) {
  let it = v.inter;
  let esc = t => String(t).replace(/[&<>]/g, c => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;"
  })[c]);
  let KIND = {
    light: "照明",
    door: "扉",
    area: "作業エリア",
    rotate: "回転するもの",
    other: "そのほか"
  };
  let rows = resolveVanilla(v.graph, it.target).map(t => `<div>\u30FB${KIND[t.kind] || t.kind}\uFF1A${esc(t.id)}${t.via.length ? `<span class="muted">\uFF08${t.via.map(esc).join(" → ")} \u7D4C\u7531\uFF09</span>` : ""}</div>`).join("");
  let typ = {
    2: "ワークベンチ",
    3: "購入",
    4: "ワードローブ"
  }[it.type] || (it.type ? `\u7A2E\u985E ${it.type}` : "スイッチ");
  return `<div class="info">\u5143\u304B\u3089\u3042\u308B\u4ED5\u639B\u3051\uFF1A${esc(it.label || "(名前なし)")}\uFF08${typ}\uFF09</div><div class="muted" style="font-size:11.5px">id ${esc(it.id)}${v.part ? `\uFF0F${esc(v.part)}` : ""}<br>\u64CD\u4F5C\u3059\u308B\u3082\u306E \u2192 ${esc(it.target || "なし")}</div>${rows || "<div class=\"muted\">つながっている照明・扉・作業エリアはありません</div>"}<div class="muted" style="font-size:11.5px;margin-top:4px">\u5143\u304B\u3089\u3042\u308B\u4ED5\u639B\u3051\u306F\u898B\u308B\u3060\u3051\u3067\u3059\u3002\u30B9\u30A4\u30C3\u30C1\u306E\u5BFE\u8C61\u306B\u306F\u300C\u{1F518} \u30B9\u30A4\u30C3\u30C1\u300D\u306E\u6B04\u304B\u3089\u9078\u3079\u307E\u3059\u3002</div>`;
}

// ---- 補助表示 ----
const MAT_LINK = new THREE.LineBasicMaterial({
  color: 4638975,
  depthTest: false,
  transparent: true
});
const MAT_LINK_SEL = new THREE.LineBasicMaterial({
  color: 16765773,
  depthTest: false,
  transparent: true
});
const MAT_RANGE = new THREE.LineBasicMaterial({
  color: 16771488,
  transparent: true,
  opacity: 0.55,
  depthTest: false
});
const MAT_GHOST_OPEN = [new THREE.MeshLambertMaterial({
  vertexColors: true,
  transparent: true,
  opacity: 0.35,
  emissive: 2245734,
  depthWrite: false
}), new THREE.MeshLambertMaterial({
  vertexColors: true,
  transparent: true,
  opacity: 0.2,
  depthWrite: false
})];
// スイッチの的（logic id）・ワークベンチの作業エリアの位置
function logicPos(id) {
  let m = /^swe(\d+)_(?:logic|edit)$/.exec(id);
  if (m) {
    let i = gimObjs().find(q => gimOf(q).uid === +m[1]);
    if (i) {
      return visualCenter(i);
    } else {
      return null;
    }
  }
  let e = state.vanilla.find(q => q.id === id);
  if (e) {
    return new THREE.Vector3(...e.p);
  } else {
    return null;
  }
}

function drawGimAux() {
  for (let c of gimAux.children) {
    if (c.geometry && !c.userData.shared) {
      c.geometry.dispose();
    }
  }
  disposeChildren(gimAux);
  gimAux.visible = state.mode === "gim";
  if (state.mode !== "gim") {
    return;
  }
  if (state.vlights.length) {
    let pts = new THREE.Points(new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute(state.vlights.flatMap(q => q.p), 3)), new THREE.PointsMaterial({
      color: 13214778,
      size: 7,
      sizeAttenuation: false,
      depthTest: false,
      transparent: true,
      opacity: 0.8
    }));
    pts.renderOrder = 9;
    gimAux.add(pts);
  }
  let sel = new Set(state.sel);
  let link = [];
  let linkSel = [];
  for (let o of gimObjs()) {
    let g = gimOf(o);
    if (g.kind !== "switch" && g.kind !== "bench") {
      continue;
    }
    let a = visualCenter(o);
    for (let t of g.kind === "bench" ? [g.target].filter(Boolean) : g.targets) {
      let b = logicPos(t);
      if (b) {
        (sel.has(o) ? linkSel : link).push(...a.toArray(), ...b.toArray());
      }
    }
  }
  let addLines = (arr, mat) => {
    if (!arr.length) {
      return;
    }
    let l = new THREE.LineSegments(new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute(arr, 3)), mat);
    l.renderOrder = 9;
    gimAux.add(l);
  };
  addLines(link, MAT_LINK);
  addLines(linkSel, MAT_LINK_SEL);
  if (state.sel.length !== 1) {
    return;
  }
  let o = state.sel[0];
  let g = gimOf(o);
  if (g) {
    gimSync(o);
    if (g.kind === "door") {
      let gh = new THREE.Mesh(o.geometry, MAT_GHOST_OPEN);
      gh.userData.shared = true;
      gh.raycast = () => {};
      applyElements(gh, openMatrix(g));
      gimAux.add(gh);
    } else if (g.kind === "light") {
      let M = new THREE.Matrix4().fromArray(lightMatrix(g));
      let seg = [];
      let P = (x, y, z) => new THREE.Vector3(x, y, z).applyMatrix4(M).toArray();
      if (g.ltype === "spot") {
        let L = Math.min(g.range || 25, 20);
        let r = L * Math.tan((g.fov || 40) * Math.PI / 360);
        for (let i = 0; i < 16; i++) {
          let a0 = i / 16 * Math.PI * 2;
          let a1 = (i + 1) / 16 * Math.PI * 2;
          seg.push(...P(Math.cos(a0) * r, Math.sin(a0) * r, L), ...P(Math.cos(a1) * r, Math.sin(a1) * r, L));
          if (i % 4 === 0) {
            seg.push(...P(0, 0, 0), ...P(Math.cos(a0) * r, Math.sin(a0) * r, L));
          }
        }
      } else {
        let R = g.ltype === "tube" ? g.radius || 6 : g.radius || 4;
        for (let ax of [0, 1, 2]) {
          for (let i = 0; i < 32; i++) {
            let c0 = [Math.cos(i / 32 * Math.PI * 2) * R, Math.sin(i / 32 * Math.PI * 2) * R];
            let c1 = [Math.cos((i + 1) / 32 * Math.PI * 2) * R, Math.sin((i + 1) / 32 * Math.PI * 2) * R];
            let v = c => ax === 0 ? [0, c[0], c[1]] : ax === 1 ? [c[0], 0, c[1]] : [c[0], c[1], 0];
            seg.push(...P(...v(c0)), ...P(...v(c1)));
          }
        }
      }
      addLines(seg, MAT_RANGE);
    }
  }
}

// ---- 置く ----
function pickSurfaceN() {
  raycaster.setFromCamera(mouse, camera);
  let targets = [tileGroup, placedGroup, partsGroup];
  if (sea.visible) {
    targets.push(sea);
  }
  let vis = o => {
    for (let q = o; q; q = q.parent) {
      if (!q.visible) {
        return false;
      }
    }
    return true;
  };
  let h = raycaster.intersectObjects(targets, true).find(x => x.object.isMesh && !x.object.userData.wire && vis(x.object));
  if (!h) {
    let p = pickSurface();
    if (p) {
      return {
        p,
        n: new THREE.Vector3(0, 1, 0)
      };
    } else {
      return null;
    }
  }
  let n = h.face ? h.face.normal.clone().transformDirection(h.object.matrixWorld) : new THREE.Vector3(0, 1, 0);
  // ルートは Z を反転している
  n.z = -n.z;
  // 裏から当たったら手前向きに
  if (n.dot(raycaster.ray.direction.clone().setZ(-raycaster.ray.direction.z)) > 0) {
    n.negate();
  }
  return {
    p: root.worldToLocal(h.point.clone()),
    n: n.normalize()
  };
}

async function startGimPlace(key, pending = null) {
  if (!state.tile) {
    setStatus("先に左の一覧からタイルを開いてください");
    return;
  }
  exitGimPlace();
  exitStamp();
  select(null);
  let pr = GIM_PRESETS.find(p => p[0] === key);
  if (!pr) {
    return;
  }
  let g = pr[3]();
  if (pending) {
    g.targets = [...pending];
  }
  g.te = new THREE.Matrix4().toArray();
  let geo;
  try {
    geo = await gimGeometry(g);
  } catch (e) {
    setStatus(`${g.file} \u304C\u898B\u3064\u304B\u308A\u307E\u305B\u3093\uFF08${e.message}\uFF09\u3002\u30B2\u30FC\u30E0\u306E\u30D5\u30A9\u30EB\u30C0\u306B\u7121\u3044\u30E1\u30C3\u30B7\u30E5\u3067\u3059`);
    return;
  }
  let gh = new THREE.Mesh(geo, g.kind === "door" || g.kind === "bench" ? ghostMats : new THREE.MeshBasicMaterial({
    color: 16765773,
    transparent: true,
    opacity: g.kind === "area" ? 0.15 : 0.7,
    depthWrite: g.kind !== "area"
  }));
  gh.rotation.order = "YXZ";
  gh.visible = false;
  gh.raycast = () => {};
  root.add(gh);
  await addBodyMeshes(gh, g, ghostMats);
  gh.traverse(q => {
    q.raycast = () => {};
  });
  state.gimPlace = {
    key,
    g,
    ghost: gh,
    then: pr[4] || null,
    pending
  };
  document.querySelectorAll(".gimBtn").forEach(b => b.classList.toggle("on", b.dataset.k === key));
  let badge = $("modeBadge");
  badge.style.display = "block";
  badge.textContent = pending ? `${pr[1]}\uFF1A\u7F6E\u304F\u5834\u6240\u3092\u30AF\u30EA\u30C3\u30AF\uFF08Esc \u3067\u7F6E\u304B\u305A\u306B\u7D42\u3048\u308B\uFF09` : `${pr[1]}\uFF1A\u30AF\u30EA\u30C3\u30AF\u3067\u7F6E\u304F\uFF08R\u30FBQ\u30FBE:\u56DE\u8EE2\uFF0FEsc:\u7D42\u4E86\uFF09`;
  canvas.focus();
  updateHover();
}

function exitGimPlace() {
  if (state.gimPlace && (root.remove(state.gimPlace.ghost), ["door", "bench"].includes(state.gimPlace.g.kind) || state.gimPlace.ghost.geometry.dispose(), state.gimPlace = null, document.querySelectorAll(".gimBtn.on").forEach(b => b.classList.remove("on")), state.mode === "gim")) {
    let badge = $("modeBadge");
    badge.style.display = "block";
    badge.textContent = "仕掛けモード：右の一覧から選んで置く／置いたものをクリックで選ぶ";
  }
}

function updateGimGhost() {
  let P = state.gimPlace;
  if (!P) {
    return;
  }
  let gh = P.ghost;
  let hit = pickSurfaceN();
  if (!hit) {
    gh.visible = false;
    return;
  }
  let {
    p,
    n
  } = hit;
  let s = snapVal();
  let g = P.g;
  // 箱の底をクリックした高さに（線路用は線路の真上に吸着）
  // 足もとをクリックした面に
  if (g.kind === "door" || g.kind === "bench") {
    gh.rotation.set(0, state.stampRot, 0);
    gh.position.set(snap(p.x, s), p.y - gh.geometry.boundingBox.min.y, snap(p.z, s));
  } else if (g.kind === "spawn") {
    gh.rotation.set(0, state.stampRot, 0);
    gh.position.set(snap(p.x, s), p.y, snap(p.z, s));
  } else if (g.kind === "area") {
    let rs = String(g.grid) === "7" ? railAreaSnap(p.x, p.z) : null;
    if (rs) {
      gh.rotation.set(0, rs.rotY, 0);
      gh.position.set(rs.x, rs.y + g.size[1] / 2, rs.z);
    } else {
      gh.rotation.set(0, state.stampRot, 0);
      gh.position.set(snap(p.x, s), p.y + g.size[1] / 2, snap(p.z, s));
    }
  } else if (g.kind === "light") {
    let B = g.body && BODIES[g.body];
    // 本体あり：当たった面の向きで取り付け方を決める（面に貼りつける）
    if (B) {
      let mt = n.y < -0.6 ? "ceiling" : n.y > 0.6 ? "floor" : "wall";
      let mount = B.mounts.includes(mt) ? mt : B.mounts[0];
      if (mount !== g.mount) {
        g.mount = mount;
        rebuildGhost();
        return;
      }
      gh.rotation.set(0, mount === "wall" ? Math.atan2(n.x, n.z) : state.stampRot, 0);
      gh.position.copy(p);
    } else {
      gh.rotation.set(0, state.stampRot, 0);
      gh.position.copy(p).addScaledVector(n, 0.3);
    }
  } else {
    gh.rotation.set(0, Math.abs(n.y) < 0.7 ? Math.atan2(n.x, n.z) : state.stampRot, 0);
    gh.position.copy(p).addScaledVector(n, g.body ? 0.04 : (g.size ? g.size[2] : 0.08) / 2 + 0.01);
  }
  gh.visible = true;
}

let ghostBusy = false;
async function rebuildGhost() {
  let P = state.gimPlace;
  if (!!P && !ghostBusy) {
    ghostBusy = true;
    try {
      let geo = await gimGeometry(P.g);
      if (state.gimPlace !== P) {
        return;
      }
      P.ghost.geometry.dispose();
      P.ghost.geometry = geo;
      await addBodyMeshes(P.ghost, P.g, ghostMats);
      P.ghost.traverse(q => {
        q.raycast = () => {};
      });
    } finally {
      ghostBusy = false;
    }
    updateGimGhost();
  }
}

async function placeGim() {
  let P = state.gimPlace;
  if (!P || !P.ghost.visible) {
    return;
  }
  pushUndo();
  let g = JSON.parse(JSON.stringify(P.g));
  g.uid = state.nextGim++;
  P.ghost.updateMatrix();
  g.te = [...P.ghost.matrix.elements];
  let o = await makeGimObj(g);
  gimGroup.add(o);
  markDirty();
  select(o);
  // 続けて作業エリアを置く
  if (P.then === "area") {
    await startGimPlace("area");
    if (state.gimPlace) {
      state.gimPlace.bench = o;
    }
    setStatus("ワークベンチを置きました。続けて作業エリア（乗り物を出す場所）の地面をクリックしてください（Esc で省略。あとから「⬚ 作業エリア」で足せます）");
    return;
  }
  if (P.bench) {
    let b = gimOf(P.bench);
    if (b) {
      b.target = `swe${g.uid}_edit`;
    }
    exitGimPlace();
    markDirty();
    drawGimAux();
    setStatus(`${areaName(g)} \u3092\u7F6E\u304D\u3001\u30EF\u30FC\u30AF\u30D9\u30F3\u30C1\u306B\u3064\u306A\u304E\u307E\u3057\u305F\u3002\u5927\u304D\u3055\u30FB\u7A2E\u985E\u306F\u53F3\u306E\u6B04\u3067\u5909\u3048\u3089\u308C\u307E\u3059`);
    return;
  }
  // 続けてスイッチ・ボタンを置く
  if (P.then) {
    let label = P.then;
    let tg = [logicId(g)];
    await startGimPlace("switch", tg);
    if (state.gimPlace) {
      state.gimPlace.g.label = label;
    }
    setStatus(`${gimName(g)} \u3092\u7F6E\u304D\u307E\u3057\u305F\u3002\u7D9A\u3051\u3066${label === "Door" ? "ボタン" : "スイッチ"}\u306E\u5834\u6240\u3092\u30AF\u30EA\u30C3\u30AF\u3057\u3066\u304F\u3060\u3055\u3044\uFF08Esc \u3067\u7701\u7565\u3002\u3042\u3068\u304B\u3089\u300C\u{1F518} \u30B9\u30A4\u30C3\u30C1\u300D\u3067\u8DB3\u305B\u307E\u3059\uFF09`);
    return;
  }
  if (P.pending) {
    exitGimPlace();
    setStatus(`${gimName(g)} \u3092\u7F6E\u304D\u307E\u3057\u305F\uFF08${g.targets.length} \u500B\u3092\u64CD\u4F5C\u3057\u307E\u3059\uFF09`);
    return;
  }
  setStatus(`${gimName(g)}\uFF08swe${g.uid}\uFF09\u3092\u7F6E\u304D\u307E\u3057\u305F`);
}

// スイッチの的を足す・外す（logic id）
function toggleTarget(sw, id) {
  let g = gimOf(sw);
  if (!g || g.kind !== "switch" || !id) {
    return;
  }
  pushUndo();
  let k = g.targets.indexOf(id);
  if (k >= 0) {
    g.targets.splice(k, 1);
  } else {
    g.targets.push(id);
  }
  markDirty();
  renderGimProps(true);
  drawGimAux();
  setStatus(k >= 0 ? `${id} \u3092\u5BFE\u8C61\u304B\u3089\u5916\u3057\u307E\u3057\u305F` : `${id} \u3092\u5BFE\u8C61\u306B\u8DB3\u3057\u307E\u3057\u305F\uFF08${g.targets.length} \u500B\uFF09`);
}

// クリックした物の logic id（仕掛け、または元からあるドアのメッシュ）
function logicOfObj(o) {
  let g = gimOf(o);
  if (g) {
    if (["switch", "bench", "area"].includes(g.kind)) {
      return null;
    } else {
      return logicId(g);
    }
  }
  if (o && o.userData.existing) {
    let v = state.vanilla.find(q => q.sec === "door_logic_nodes" && q.target === o.userData.id);
    if (v) {
      return v.id;
    } else {
      return null;
    }
  }
  return null;
}

// 仕掛けを選ぶ（Alt＋クリック：選んでいるスイッチの対象を足す・外す）
function gimClick(e) {
  raycaster.setFromCamera(mouse, camera);
  let vis = o => {
    for (let q = o; q; q = q.parent) {
      if (!q.visible) {
        return false;
      }
    }
    return true;
  };
  if (e.altKey && state.sel.length === 1 && gimOf(state.sel[0]) && gimOf(state.sel[0]).kind === "switch") {
    let h = raycaster.intersectObjects([gimGroup, tileGroup, partsGroup], true).map(x => gimOwner(x.object) || x.object).find(q => q.isMesh && vis(q) && q !== state.sel[0] && logicOfObj(q));
    if (h) {
      toggleTarget(state.sel[0], logicOfObj(h));
    } else {
      setStatus("そこにはドア・照明がありません（元からある照明はスイッチの欄のチェックで選べます）");
    }
    return;
  }
  let hits = raycaster.intersectObjects([gimGroup], true).filter(x => vis(x.object) && (x.object.material.visible !== false || x.object.children.length)).map(x => gimOwner(x.object));
  let o = pickPass([...new Set(hits)], e.shiftKey);
  if (!o) {
    let v = pickVanilla();
    if (!e.shiftKey) {
      select(null);
    }
    state.vanSel = v;
    drawVanilla();
    renderGimProps(true);
    return;
  }
  if (state.vanSel) {
    state.vanSel = null;
    drawVanilla();
  }
  select(o, e.shiftKey);
}

// 選んでいるものは通り抜ける：手前から見て、まだ選んでいない最初のもの（全部選んでいたら手前のもの）
function pickPass(cands, shift) {
  if (!cands.length) {
    return null;
  }
  let sel = new Set(state.sel);
  return cands.find(o => !sel.has(o)) || cands[0];
}

// ---- 右の欄（種類の一覧と、選んだものの設定） ----
function app_Jk() {
  let el = $("gimPalette");
  if (el) {
    el.textContent = "";
    for (let [k, label, tip] of GIM_PRESETS) {
      let b = document.createElement("button");
      b.className = "gimBtn ptbtn";
      b.dataset.k = k;
      b.textContent = label;
      b.title = tip;
      b.onclick = () => state.gimPlace && state.gimPlace.key === k ? exitGimPlace() : startGimPlace(k);
      el.appendChild(b);
    }
  }
}

let gimPropsKey = "";
function renderGimProps(force = false) {
  let el = $("gimProps");
  if (!el) {
    return;
  }
  let key = state.sel.map(o => o.uuid).join(",");
  if (!force && key === gimPropsKey) {
    return;
  }
  gimPropsKey = key;
  el.textContent = "";
  let gs = state.sel.filter(gimOf);
  if (!gs.length) {
    el.innerHTML = state.vanSel ? vanInfoHtml(state.vanSel) : "<div class=\"muted\">置いた仕掛けをクリックすると、ここで開き方・明るさ・スイッチの対象などを変えられます。元からある仕掛け（色つきの箱）をクリックすると、つながりを確かめられます。</div>";
    return;
  }
  if (gs.length > 1) {
    el.innerHTML = `<div class="muted">${gs.length} \u500B\u3092\u9078\u629E\u4E2D\uFF08\u307E\u3068\u3081\u3066\u79FB\u52D5\u30FB\u56DE\u8EE2\u30FB\u524A\u9664\u30FB\u8907\u88FD\u3067\u304D\u307E\u3059\uFF09</div>`;
    return;
  }
  let o = gs[0];
  let g = gimOf(o);
  let head = document.createElement("div");
  head.className = "info";
  head.textContent = `${gimName(g)}\uFF08swe${g.uid}\uFF09`;
  el.appendChild(head);
  let row = (label, input, unit = "") => {
    let l = document.createElement("label");
    l.append(label + " ", input);
    if (unit) {
      l.append(" " + unit);
    }
    el.appendChild(l);
    return input;
  };
  let num = (v, step, onv, min) => {
    let i = document.createElement("input");
    i.type = "number";
    i.step = step;
    i.value = v;
    if (min !== undefined) {
      i.min = min;
    }
    i.style.width = "80px";
    i.onfocus = pushUndo;
    i.onchange = () => {
      let x = parseFloat(i.value);
      if (Number.isFinite(x)) {
        onv(x);
        markDirty();
        drawGimAux();
      }
    };
    return i;
  };
  let chk = (v, onv) => {
    let i = document.createElement("input");
    i.type = "checkbox";
    i.checked = v;
    i.onchange = () => {
      pushUndo();
      onv(i.checked);
      markDirty();
      drawGimAux();
    };
    return i;
  };
  let sel = (opts, v, onv) => {
    let s = document.createElement("select");
    for (let [val, t] of opts) {
      let op = document.createElement("option");
      op.value = val;
      op.textContent = t;
      s.appendChild(op);
    }
    s.value = v;
    s.onchange = () => {
      pushUndo();
      onv(s.value);
      markDirty();
      drawGimAux();
    };
    return s;
  };
  let btn = (t, f, tip = "") => {
    let b = document.createElement("button");
    b.textContent = t;
    b.title = tip;
    b.onclick = f;
    return b;
  };
  // 本体のメッシュ（あり・なし）と取り付け方
  if (g.kind !== "door") {
    let kindKey = g.kind === "switch" ? "switch" : g.ltype;
    let opts = [["", "なし（光・押せる範囲だけ）"], ...Object.entries(BODIES).filter(([, b]) => b.kinds.includes(kindKey)).map(([k, b]) => [k, b.label])];
    if (opts.length > 1) {
      row("本体のメッシュ", sel(opts, g.body || "", v => setGimBody(o, v || null, g.mount)));
    }
    let B = g.body && BODIES[g.body];
    if (B && B.mounts.length > 1 && g.kind === "light") {
      row("取り付け", sel(B.mounts.map(m => [m, MOUNTS[m]]), g.mount || B.mounts[0], v => setGimBody(o, g.body, v)));
    }
  }
  if (g.kind === "door") {
    let opts = DOOR_MESHES.map(d => [d[0], d[1]]);
    if (!opts.some(x => x[0] === g.file)) {
      opts.push([g.file, baseName(g.file)]);
    }
    row("メッシュ", sel(opts, g.file, v => {
      g.file = v;
      g.phys = undefined;
      rebuildGimObj(o);
    }));
    row("開き方", sel([["rot", "回転（ちょうつがい）"], ["move", "滑らせる"]], g.mode, v => {
      g.mode = v;
      if (v === "rot" && !g.deg) {
        g.deg = 95;
      }
      if (v === "move" && !g.dist) {
        g.axis = "x";
        g.dist = 1;
      }
      renderGimProps(true);
    }));
    if (g.mode === "rot") {
      row("開く角度", num(g.deg, 5, x => {
        g.deg = x;
      }), "°");
    } else {
      row("動かす向き", sel([["x", "横（X）"], ["y", "上下（Y）"], ["z", "前後（Z）"]], g.axis || "x", v => {
        g.axis = v;
      }));
      row("動かす距離", num(g.dist, 0.1, x => {
        g.dist = x;
      }), "m");
    }
    let r = document.createElement("div");
    r.className = "row";
    r.style.padding = "0";
    r.append(btn("⇄ 反対向きに開く", () => {
      pushUndo();
      if (g.mode === "rot") {
        g.deg = -g.deg;
      } else {
        g.dist = -g.dist;
      }
      markDirty();
      renderGimProps(true);
      drawGimAux();
    }, "開く向きを逆にします（半透明の青いものが開いた状態）"));
    el.appendChild(r);
    row("開け閉めの時間", num(+((g.anim || 50) / 60).toFixed(2), 0.1, x => {
      g.anim = Math.max(1, Math.round(x * 60));
    }, 0.02), "秒");
    row("扉そのものをクリックで開閉", chk(!!g.self, v => {
      g.self = v;
    }));
    let m = document.createElement("div");
    m.className = "muted";
    m.style.fontSize = "11.5px";
    m.textContent = "半透明の青いものが開いた状態です。ボタン・スイッチで開けたいときは「🔘 スイッチ」を置いて Alt＋クリックでこの扉を選びます。";
    el.appendChild(m);
  } else if (g.kind === "light") {
    let c = document.createElement("input");
    c.type = "color";
    c.value = hexOf(g.color || [1, 1, 1]);
    c.onfocus = pushUndo;
    c.oninput = () => {
      g.color = [1, 3, 5].map(i => parseInt(c.value.slice(i, i + 2), 16) / 255);
      o.material.color.set(c.value);
      markDirty();
    };
    row("色", c);
    row("明るさ", num(g.power ?? 1, 0.1, x => {
      g.power = Math.max(0, x);
    }, 0), "倍");
    if (g.ltype === "omni") {
      row("照らす半径", num(g.radius, 0.5, x => {
        g.radius = Math.max(0.1, x);
      }, 0.1), "m");
      row("光の輪（ハロー）", chk(g.halo !== false, v => {
        g.halo = v;
      }));
    }
    if (g.ltype === "spot") {
      row("届く距離", num(g.range, 1, x => {
        g.range = Math.max(1, x);
      }, 1), "m");
      row("広がり", num(g.fov, 5, x => {
        g.fov = Math.min(170, Math.max(1, x));
      }, 1), "°");
      row("下向きの角度", num(g.pitch, 5, x => {
        g.pitch = x;
      }), "°（0:水平 90:真下）");
    }
    if (g.ltype === "tube") {
      row("長さ", num(g.length, 0.5, x => {
        g.length = Math.max(0.1, x);
        rebuildGimObj(o);
      }, 0.1), "m");
      row("照らす半径", num(g.radius, 0.5, x => {
        g.radius = Math.max(0.1, x);
      }, 0.1), "m");
    }
    row("最初から点いている", chk(g.on !== false, v => {
      g.on = v;
    }));
    if (g.body && BODIES[g.body].panel) {
      row("足もとの操作盤で点け消し", chk(g.self !== false, v => {
        g.self = v;
      }));
    }
    row("ちらつき", num(g.flicker || 0, 10, x => {
      g.flicker = Math.max(0, Math.round(x));
    }, 0), "（0:なし。大きいほどゆっくり）");
    let used = gimObjs().filter(q => gimOf(q).kind === "switch" && gimOf(q).targets.includes(logicId(g)));
    let info = document.createElement("div");
    info.className = "muted";
    info.style.fontSize = "11.5px";
    info.textContent = used.length ? `\u30B9\u30A4\u30C3\u30C1 ${used.length} \u500B\u304B\u3089\u64CD\u4F5C\u3055\u308C\u307E\u3059` : "スイッチはありません（ずっとこの状態のままです）";
    el.appendChild(info);
    el.appendChild(btn("🔘 この照明のスイッチを置く", () => startGimPlace("switch", [logicId(g)])));
  } else if (g.kind === "bench") {
    let areas = gimObjs().filter(q => gimOf(q).kind === "area").map(q => [`swe${gimOf(q).uid}_edit`, `${areaName(gimOf(q))}\uFF08swe${gimOf(q).uid}\uFF09`]);
    for (let v of state.vanilla) {
      if (v.sec === "edit_areas") {
        areas.push([v.id, `\u5143\u304B\u3089\u3042\u308B\u4F5C\u696D\u30A8\u30EA\u30A2\uFF1A${v.id}`]);
      }
    }
    let opts = [["", "（なし）"], ...areas];
    if (g.target && !opts.some(x => x[0] === g.target)) {
      opts.push([g.target, `\u26A0 ${g.target}\uFF08\u898B\u3064\u304B\u308A\u307E\u305B\u3093\uFF09`]);
    }
    row("開く作業エリア", sel(opts, g.target || "", v => {
      g.target = v;
    }));
    el.appendChild(btn("⬚ この台の作業エリアを置く", () => {
      startGimPlace("area").then(() => {
        if (state.gimPlace) {
          state.gimPlace.bench = o;
        }
      });
    }));
    let m = document.createElement("div");
    m.className = "muted";
    m.style.fontSize = "11.5px";
    m.textContent = "ゲームでワークベンチを押すと、つないだ作業エリアで乗り物を作ったり出したりできます。";
    el.appendChild(m);
  } else if (g.kind === "area") {
    row("種類", sel([...AREA_TYPES.map(a => [a[0], a[1]]), ...(AREA_TYPES.some(a => a[0] === String(g.grid ?? "")) ? [] : [[String(g.grid), `grid_size ${g.grid}`]])], String(g.grid ?? ""), v => {
      let t = AREA_TYPES.find(a => a[0] === v);
      g.grid = v;
      if (t && confirm(`\u5927\u304D\u3055\u3082\u300C${t[1]}\u300D\u306E\u6A19\u6E96\u306B\u5408\u308F\u305B\u307E\u3059\u304B\uFF1F`)) {
        g.size = [...t[2]];
        g.static = !!t[3];
        rebuildGimObj(o);
      }
      o.userData.file = gimName(g);
      refreshInspector();
      renderGimProps(true);
    }));
    let sz = document.createElement("span");
    for (let k of [0, 1, 2]) {
      sz.append(num(g.size[k], 0.25, x => {
        let old = g.size[1];
        g.size[k] = Math.max(0.25, x);
        if (k === 1) {
          o.position.y += (g.size[1] - old) / 2;
        }
        rebuildGimObj(o);
      }, 0.25));
    }
    [...sz.children].forEach(i => {
      i.style.width = "64px";
    });
    let szl = document.createElement("div");
    szl.className = "muted";
    szl.textContent = "大きさ（幅 X・高さ Y・奥行 Z m。高さを変えると底の位置はそのまま）";
    el.append(szl, sz);
    row("動かせない（静的）", chk(!!g.static, v => {
      g.static = v;
    }));
    if (String(g.grid) === "7") {
      el.appendChild(btn("🛤 線路の真上に合わせる", () => {
        let rs = railAreaSnap(o.position.x, o.position.z);
        if (!rs) {
          setStatus("近く（10 m 以内）に線路がありません");
          return;
        }
        pushUndo();
        o.position.set(rs.x, rs.y + g.size[1] / 2, rs.z);
        o.rotation.set(0, rs.rotY, 0);
        o.updateMatrix();
        updateSelectionBox();
        refreshInspector();
        markDirty();
        drawGimAux();
        setStatus(`\u7DDA\u8DEF\u306E\u771F\u4E0A\u306B\u5408\u308F\u305B\u307E\u3057\u305F\uFF08${rs.d.toFixed(2)} m \u52D5\u304B\u3057\u3001\u5411\u304D\u3092\u7DDA\u8DEF\u306B\u3001\u5E95\u3092\u30EC\u30FC\u30EB\u306E\u9AD8\u3055\u306B\uFF09`);
      }));
    }
    el.appendChild(btn("⤓ 底を地面に合わせる", () => {
      let y = groundAt(o.position.x, o.position.z);
      if (y === null) {
        setStatus("地面の高さがわかりません（地形を読み込むと使えます）");
        return;
      }
      pushUndo();
      o.position.y = y + g.size[1] / 2;
      updateSelectionBox();
      refreshInspector();
      markDirty();
    }));
    let used = gimObjs().filter(q => gimOf(q).kind === "bench" && gimOf(q).target === `swe${g.uid}_edit`).length;
    let m = document.createElement("div");
    m.className = "muted";
    m.style.fontSize = "11.5px";
    m.textContent = (used ? `\u30EF\u30FC\u30AF\u30D9\u30F3\u30C1 ${used} \u53F0\u304B\u3089\u958B\u304D\u307E\u3059\u3002` : "⚠ どのワークベンチにもつながっていません。") + "箱の中心が位置になります（Y は箱の中心の高さ）。移動・回転はほかと同じです。";
    el.appendChild(m);
  } else if (g.kind === "spawn") {
    let m = document.createElement("div");
    m.className = "muted";
    m.style.fontSize = "11.5px";
    m.textContent = "この島を拠点にしたとき、プレイヤーが出てくる場所です（足もとが位置、矢印が向き）。置いたタイルでは、元からあるスポーン地点は保存のときに外します。1 タイルに 1 つだけ置いてください。";
    el.appendChild(m);
    el.appendChild(btn("⤓ 足もとを地面に合わせる", () => {
      let y = groundAt(o.position.x, o.position.z);
      if (y === null) {
        setStatus("地面の高さがわかりません");
        return;
      }
      pushUndo();
      o.position.y = y;
      updateSelectionBox();
      refreshInspector();
      markDirty();
    }));
  } else if (g.kind === "switch") {
    let lab = document.createElement("input");
    lab.value = g.label;
    lab.setAttribute("list", "gimLabels");
    lab.style.width = "120px";
    lab.onfocus = pushUndo;
    lab.onchange = () => {
      g.label = lab.value.trim() || "Light";
      o.userData.file = gimName(g);
      markDirty();
      refreshInspector();
    };
    row("ゲームでの表示", lab);
    let sz = document.createElement("span");
    for (let k of [0, 1, 2]) {
      sz.append(num(g.size[k], 0.05, x => {
        g.size[k] = Math.max(0.02, x);
        rebuildGimObj(o);
      }, 0.02));
    }
    [...sz.children].forEach(i => {
      i.style.width = "56px";
    });
    let szl = document.createElement("div");
    szl.className = "muted";
    szl.textContent = "押せる範囲（幅・高さ・奥行 m）";
    el.append(szl, sz);
    let t = document.createElement("div");
    t.className = "muted";
    t.style.margin = "4px 0 2px";
    t.textContent = `\u64CD\u4F5C\u3059\u308B\u3082\u306E\uFF08${g.targets.length} \u500B\uFF09\uFF1AAlt\uFF0B\u30AF\u30EA\u30C3\u30AF\u3067\u8DB3\u3059\u30FB\u5916\u3059`;
    el.appendChild(t);
    let list = document.createElement("div");
    list.style.cssText = "max-height:180px;overflow:auto;font-size:12px;border:1px solid var(--line);border-radius:4px;padding:2px 4px";
    let here = visualCenter(o);
    let cands = [];
    for (let q of gimObjs()) {
      let h = gimOf(q);
      if (h.kind !== "switch" && h.kind !== "bench" && h.kind !== "area" && h.kind !== "spawn") {
        cands.push({
          id: logicId(h),
          name: `${gimName(h)}\uFF08swe${h.uid}\uFF09`,
          p: visualCenter(q)
        });
      }
    }
    for (let v of state.vanilla) {
      if (v.sec !== "edit_areas") {
        cands.push({
          id: v.id,
          name: `\u5143\u304B\u3089\u3042\u308B${v.sec === "door_logic_nodes" ? "扉" : v.sec === "light_logic_nodes" ? "照明" : "まとめスイッチ"}\uFF1A${v.id}`,
          p: new THREE.Vector3(...v.p)
        });
      }
    }
    for (let c of cands) {
      c.d = c.p.distanceTo(here);
    }
    cands.sort((a, b) => g.targets.includes(b.id) - g.targets.includes(a.id) || a.d - b.d);
    for (let c of cands.slice(0, 60)) {
      let l = document.createElement("label");
      l.style.display = "block";
      let cb = document.createElement("input");
      cb.type = "checkbox";
      cb.checked = g.targets.includes(c.id);
      cb.onchange = () => toggleTarget(o, c.id);
      l.append(cb, ` ${c.name}\u3000${c.d.toFixed(1)}m`);
      list.appendChild(l);
    }
    if (!cands.length) {
      list.textContent = "近くにドア・照明がありません";
    }
    el.appendChild(list);
    for (let id of g.targets) {
      if (!cands.some(c => c.id === id)) {
        let w = document.createElement("div");
        w.style.color = "#ff8a7a";
        w.textContent = `\u26A0 ${id} \u304C\u898B\u3064\u304B\u308A\u307E\u305B\u3093\uFF08\u6D88\u3057\u305F\u4ED5\u639B\u3051\u3001\u307E\u305F\u306F\u5225\u306E\u30BF\u30A4\u30EB\u306E\u3082\u306E\uFF09`;
        el.appendChild(w);
      }
    }
  }
}

// 本体・取り付け方を変える（照明は光の位置を保つ）
async function setGimBody(o, body, mount) {
  let g = gimOf(o);
  gimSync(o);
  let lp = q => {
    let m = lightMatrix(q);
    return [m[12], m[13], m[14]];
  };
  let before = g.kind === "light" ? lp(g) : null;
  g.body = body || undefined;
  let B = body && BODIES[body];
  if (g.kind === "light") {
    g.mount = B ? B.mounts.includes(mount) ? mount : B.mounts[0] : undefined;
  }
  if (g.kind === "switch") {
    g.size = B ? [...B.size] : [0.15, 0.2, 0.08];
  }
  if (before) {
    let a = lp(g);
    g.te[12] += before[0] - a[0];
    g.te[13] += before[1] - a[1];
    g.te[14] += before[2] - a[2];
    applyElements(o, g.te);
  }
  await rebuildGimObj(o);
  renderGimProps(true);
}

// 書き出し前の確認：スイッチの的が同じタイルにあるか
function app_Qk() {
  let out = [];
  for (let o of gimObjs()) {
    let g = gimOf(o);
    gimSync(o);
    if (g.kind === "bench") {
      if (g.target) {
        if (/^swe\d+_edit$/.test(g.target) && !gimObjs().some(q => `swe${gimOf(q).uid}_edit` === g.target)) {
          out.push(`\u30EF\u30FC\u30AF\u30D9\u30F3\u30C1 swe${g.uid} \u306E\u4F5C\u696D\u30A8\u30EA\u30A2 ${g.target} \u304C\u3042\u308A\u307E\u305B\u3093`);
        }
      } else {
        out.push(`\u30EF\u30FC\u30AF\u30D9\u30F3\u30C1 swe${g.uid} \u306B\u4F5C\u696D\u30A8\u30EA\u30A2\u304C\u3064\u306A\u304C\u3063\u3066\u3044\u307E\u305B\u3093\uFF08\u62BC\u3057\u3066\u3082\u4F55\u3082\u8D77\u304D\u307E\u305B\u3093\uFF09`);
      }
      continue;
    }
    if (g.kind !== "switch") {
      continue;
    }
    if (!g.targets.length) {
      out.push(`\u30B9\u30A4\u30C3\u30C1 swe${g.uid} \u306F\u5BFE\u8C61\u304C\u306A\u3044\u306E\u3067\u66F8\u304D\u51FA\u3057\u307E\u305B\u3093`);
      continue;
    }
    let pt = partAt(o.position.x, o.position.z);
    for (let t of g.targets) {
      let m = /^swe(\d+)_logic$/.exec(t);
      if (m) {
        let q = gimObjs().find(x => gimOf(x).uid === +m[1]);
        if (q) {
          if (partAt(q.position.x, q.position.z) !== pt) {
            out.push(`\u30B9\u30A4\u30C3\u30C1 swe${g.uid} \u3068 ${t} \u304C\u5225\u306E\u30BF\u30A4\u30EB\u306B\u3042\u308A\u307E\u3059\uFF08\u30B2\u30FC\u30E0\u3067\u306F\u52D5\u304D\u307E\u305B\u3093\uFF09`);
          }
        } else {
          out.push(`\u30B9\u30A4\u30C3\u30C1 swe${g.uid} \u306E\u5BFE\u8C61 ${t} \u304C\u3042\u308A\u307E\u305B\u3093`);
        }
      } else {
        let v = state.vanilla.find(x => x.id === t);
        let a = v && v.part ? state.terrain.parts.find(p => p.name === v.part) : null;
        if (v) {
          if ((a || null) !== pt) {
            out.push(`\u30B9\u30A4\u30C3\u30C1 swe${g.uid} \u3068 ${t} \u304C\u5225\u306E\u30BF\u30A4\u30EB\u306B\u3042\u308A\u307E\u3059\uFF08\u30B2\u30FC\u30E0\u3067\u306F\u52D5\u304D\u307E\u305B\u3093\uFF09`);
          }
        } else {
          out.push(`\u30B9\u30A4\u30C3\u30C1 swe${g.uid} \u306E\u5BFE\u8C61 ${t} \u304C\u3042\u308A\u307E\u305B\u3093`);
        }
      }
    }
  }
  return out;
}
app_Jk();
$("gimVanOn").onchange = drawVanilla;
const railMeshGroup = new THREE.Group();
root.add(railMeshGroup);
state.railFiles = new Map();
// 表示中のタイル：{ name, ox, oz, get(), set(text), pt }
function railTiles() {
  let out = [{
    name: state.tile.name,
    ox: 0,
    oz: 0,
    get: () => state.tile.text,
    set: t => {
      state.tile.text = t;
    },
    pt: null
  }];
  if (state.terrain && state.terrain.parts) {
    for (let pt of state.terrain.parts) {
      if (!pt.primary) {
        out.push({
          name: pt.name,
          ox: pt.ox,
          oz: pt.oz,
          get: () => pt.text,
          set: t => {
            pt.text = t;
            pt.railChanged = true;
          },
          pt
        });
      }
    }
  }
  return out;
}

// 読み込んでいた（前に敷いた）線路メッシュは隠す：プレビューと二重にならないように
function hideOldRailMeshes(name) {
  let grp = name === state.tile.name ? tileGroup : (state.terrain.parts.find(p => p.name === name) || {}).group;
  if (grp) {
    for (let m of [...grp.children]) {
      if (/^swr_rail_/.test(m.userData.id || "")) {
        grp.remove(m);
      }
    }
  }
}

function clearRailPreview(name) {
  for (let m of [...railMeshGroup.children]) {
    if (!name || m.userData.tile === name && !m.userData.xing) {
      m.geometry.dispose();
      railMeshGroup.remove(m);
    }
  }
}

function applyRails() {
  if (!state.tile) {
    return;
  }
  let raise = parseFloat($("railRaise").value) || 0;
  let smooth = parseFloat($("railSmooth").value) || 0;
  let rc = Math.round(raise * 100);
  let ramp = Math.max(0, parseFloat($("railRamp").value) || 0);
  let meshDy = parseFloat($("railMeshDy").value) || 0;
  let msg = [];
  let tris = 0;
  let len = 0;
  let files = 0;
  let physBoxes = 0;
  // 前の置き換えを戻してから。隣のタイルも一緒に置き換えるときは、つながる端をなじませない（両方とも上げる）
  let TS = railTiles().map(T => {
    let st = stripRailMeshes(T.get());
    return {
      T,
      st,
      base: st.text,
      nodes: parseTrackGraph(st.text)
    };
  });
  for (let a of TS) {
    // 前に一緒に上げた端はそのまま（隣を表示していなくても段差を作らない）
    a.joined = new Set(a.st.joined || []);
    for (let [id, n] of Object.entries(a.nodes)) {
      if (!isEdgeEnd(n) || !/^train_\d+$/.test(id)) {
        continue;
      }
      let wx = n.p[0] + a.T.ox;
      let wz = n.p[2] + a.T.oz;
      if (TS.some(b => b !== a && Object.values(b.nodes).some(m => Math.hypot(m.p[0] + b.T.ox - wx, m.p[2] + b.T.oz - wz) < 1.5))) {
        a.joined.add(id);
      }
    }
  }
  let joinedN = 0;
  for (let {
    T,
    st,
    base,
    joined
  } of TS) {
    let r = buildTileRails(base, raise, {
      smooth,
      ramp,
      meshDy,
      joined
    });
    let jtag = joined.size ? `_j${encodeJoined(joined)}` : "";
    joinedN += joined.size;
    for (let k of [...state.railFiles.keys()]) {
      if (k.startsWith(`meshes/sw_rails/${T.name}_rail_`)) {
        state.railFiles.delete(k);
      }
    }
    clearRailPreview(T.name);
    hideOldRailMeshes(T.name);
    if (!r.nodes) {
      if (st.raise) {
        T.set(base);
      }
      continue;
    }
    let chunks = writeMeshChunks(r.soup, 65520, true);
    let lines = [];
    chunks.forEach((buf, k) => {
      let f = `meshes/sw_rails/${T.name}_rail_${k}.mesh`;
      state.railFiles.set(f, buf);
      lines.push(`		<mesh id="swr_rail_r${rc}_m${Math.round(ramp)}_d${Math.round(meshDy * 100)}${jtag}_${k}" file_name="${f}">
			<transform/>
		</mesh>`);
    });
    let txt = insertInto(shiftTracks(base, r.raiseMap), "meshes", lines);
    // 当たり判定は長い箱だけ（RailPoint の間ごとに 枕木の層 1＋レール 2）
    if (r.phys.pos.length) {
      let pf = `meshes/sw_rails/${T.name}_rail.phys`;
      state.railFiles.set(pf, writePhys(r.phys).buf);
      txt = insertInto(txt, "physics_meshes", [`		<physics_mesh id="swr_rail_r${rc}_m${Math.round(ramp)}_d${Math.round(meshDy * 100)}${jtag}_phys" file_name="${pf}">
			<transform/>
		</physics_mesh>`]);
    }
    T.set(txt);
    let g = geometryFromSoup(r.soup);
    let m = new THREE.Mesh(g, MATS);
    m.position.set(T.ox, 0, T.oz);
    m.userData = {
      tile: T.name,
      railPreview: true
    };
    m.raycast = () => {};
    railMeshGroup.add(m);
    tris += r.soup.pos.length / 9;
    len += r.length;
    files += chunks.length;
    physBoxes += r.boxes;
    msg.push(`${T.name}\uFF1ARailPoint ${r.nodes} \u500B\u30FB${(r.length / 1000).toFixed(2)} km${r.edgeEnds ? `\uFF08\u96A3\u306E\u30BF\u30A4\u30EB\u3078\u7D9A\u304F\u7AEF ${r.edgeEnds} \u304B\u6240\u306F\u4E0A\u3052\u305A\u306B ${ramp} m \u3067\u306A\u3058\u307E\u305B\u308B\uFF09` : ""}${joined.size ? `\uFF08\u96A3\u306E\u30BF\u30A4\u30EB\u3068\u3064\u306A\u304C\u308B\u7AEF ${joined.size} \u304B\u6240\u306F\u96A3\u3068\u4E00\u7DD2\u306B\u4E0A\u3052\u308B\uFF09` : ""}`);
  }
  markDirty();
  updateRailGuide();
  drawRailTags();
  if ($("railGrey").checked) {
    greyRailBeds(TS.map(a => a.T)).then(n => {
      $("railInfo").textContent += n ? `\uFF0F\u5730\u5F62\u306E\u9053\u5E8A ${n} \u679A\u3092\u30B0\u30EC\u30FC\u306B\u5857\u308A\u66FF\u3048` : state.terrain ? "／グレーに塗り替える地形の道床はありませんでした（すでにグレーか、地形に描かれた線路が見つかりません）" : "／地形メッシュが読めないので、道床はグレーに塗り替えていません";
    }).catch(e => {
      console.error(e);
      $("railInfo").textContent += "／道床のグレー化に失敗: " + e.message;
    });
  }
  $("railInfo").textContent = msg.length ? `${msg.join(`
`)}
\u5408\u8A08 ${(len / 1000).toFixed(2)} km\u30FB\u4E09\u89D2\u5F62 ${tris.toLocaleString()} \u679A\u30FB\u30E1\u30C3\u30B7\u30E5 ${files} \u30D5\u30A1\u30A4\u30EB\u30FB\u5F53\u305F\u308A\u5224\u5B9A\u306E\u7BB1 ${physBoxes} \u500B
RailPoint \u3092 ${raise} m \u4E0A\u3052\u3001\u7DDA\u8DEF\u30E1\u30C3\u30B7\u30E5\u306F RailPoint \u304B\u3089 ${meshDy} m \u305A\u3089\u3057\u307E\u3057\u305F\uFF08\u4FDD\u5B58\u3059\u308B\u307E\u3067\u30D5\u30A1\u30A4\u30EB\u306B\u306F\u66F8\u304D\u8FBC\u307E\u308C\u307E\u305B\u3093\uFF09` : "表示中のタイルに線路（RailPoint）がありません";
  setStatus(msg.length ? `\u7DDA\u8DEF\u3092\u7F6E\u304D\u63DB\u3048\u307E\u3057\u305F\uFF08${(len / 1000).toFixed(2)} km\uFF09\u3002\u4FDD\u5B58\u3059\u308B\u3068\u66F8\u304D\u51FA\u3057\u307E\u3059` : "線路がありません");
}

// ---------------------------------------------------------------------------
//   メッシュの id：swc_pole_n<引いた線路 0/1>_o<置き換えた線路 0/1>_<番号>
//   引いた線路（swt…）は「架線柱を立てる」、置き換えた線路（Sgauge）は「置き換えた線路にも架線柱」がオンのとき
// 架線柱（日本式・柱だけ）：表示中のタイルの線路から、まとめて作り直す
// ---------------------------------------------------------------------------
const POLE_RE = /[\t ]*<(mesh|physics_mesh)\s+id="swc_pole_[^"]*"[^>]*?(?:\/>|>[\s\S]*?<\/\1>)[\t ]*\r?\n?/g;
function polesFlags(text) {
  let m = /id="swc_pole_n(\d)_o(\d)_/.exec(text || "");
  if (m) {
    return {
      n: m[1] === "1",
      o: m[2] === "1"
    };
  } else {
    return null;
  }
}

function polesWanted() {
  return $("railPoles").checked || $("railPolesOld").checked;
}

async function polesAfterEdit() {
  if (!state.tile) {
    return;
  }
  let any = railTiles().some(T => polesFlags(T.get()));
  if (polesWanted() || any) {
    await rebuildPoles();
  }
}

// 線路の上にある物（トンネルの天井・高架駅舎・こ線橋・ホームの屋根）までの高さと、ホームの範囲
function overheadIndex(nodes, T) {
  let cell = 6;
  let near = new Set();
  let key = (i, j) => i * 4096 + j;
  for (let n of Object.values(nodes)) {
    for (let l of n.links) {
      let q = nodes[l];
      if (!q) {
        continue;
      }
      let k = Math.max(1, Math.ceil(Math.hypot(q.p[0] - n.p[0], q.p[2] - n.p[2]) / cell));
      for (let a = 0; a <= k; a++) {
        let i = Math.floor((n.p[0] + (q.p[0] - n.p[0]) * a / k) / cell);
        let j = Math.floor((n.p[2] + (q.p[2] - n.p[2]) * a / k) / cell);
        for (let u = -2; u <= 2; u++) {
          for (let v = -2; v <= 2; v++) {
            near.add(key(i + u, j + v));
          }
        }
      }
    }
  }
  let grid = new Map();
  let add = (p, ox, oz) => {
    for (let o = 0; o < p.length; o += 9) {
      let t = [p[o] - ox, p[o + 1], p[o + 2] - oz, p[o + 3] - ox, p[o + 4], p[o + 5] - oz, p[o + 6] - ox, p[o + 7], p[o + 8] - oz];
      let area = (t[3] - t[0]) * (t[8] - t[2]) - (t[6] - t[0]) * (t[5] - t[2]);
      if (Math.abs(area) < 0.002) {
        continue;
      }
      let i0 = Math.floor(Math.min(t[0], t[3], t[6]) / cell);
      let i1 = Math.floor(Math.max(t[0], t[3], t[6]) / cell);
      let j0 = Math.floor(Math.min(t[2], t[5], t[8]) / cell);
      let j1 = Math.floor(Math.max(t[2], t[5], t[8]) / cell);
      for (let i = i0; i <= i1; i++) {
        for (let j = j0; j <= j1; j++) {
          let k = key(i, j);
          if (near.has(k)) {
            if (!grid.has(k)) {
              grid.set(k, []);
            }
            grid.get(k).push(t);
          }
        }
      }
    }
  };
  if (state.terrain && state.terrain.soup) {
    add(state.terrain.soup.pos, T.ox, T.oz);
  }
  let plats = state.platforms.filter(q => q.L.some(v => Math.abs(v[0] - T.ox) < 700 && Math.abs(v[2] - T.oz) < 700));
  for (let q of plats) {
    try {
      add(platGeom(q).soup.pos, T.ox, T.oz);
    } catch (e) {
      console.error(e);
    }
  }
  return {
    ceilAt: (x, z, y) => {
      let best = Infinity;
      for (let t of grid.get(key(Math.floor(x / cell), Math.floor(z / cell))) || []) {
        let D = (t[5] - t[8]) * (t[0] - t[6]) + (t[6] - t[3]) * (t[2] - t[8]);
        let a = ((t[5] - t[8]) * (x - t[6]) + (t[6] - t[3]) * (z - t[8])) / D;
        let b = ((t[8] - t[2]) * (x - t[6]) + (t[0] - t[6]) * (z - t[8])) / D;
        if (a < -0.001 || b < -0.001 || a + b > 1.001) {
          continue;
        }
        let h = a * t[1] + b * t[4] + (1 - a - b) * t[7] - y;
        if (h > 3 && h < best) {
          best = h;
        }
      }
      return best;
    },
    onPlat: (x, z) => (window.__swExtraPlat ? window.__swExtraPlat(x + T.ox, z + T.oz, T) : false) || plats.some(q => platDist(q, [x + T.ox, 0, z + T.oz]) < q.W / 2 + 0.35)
  };
}

async function rebuildPoles() {
  if (!state.tile) {
    return {
      sections: 0
    };
  }
  let T0 = state.terrain;
  if (T0 && !T0.soup) {
    try {
      await ensureTerrainSoup();
    } catch (e) {
      console.error(e);
    }
  }
  let wantN = $("railPoles").checked;
  let wantO = $("railPolesOld").checked;
  let cnt = {
    single: 0,
    double: 0,
    multi: 0
  };
  let secs = 0;
  let changed = false;
  for (let T of railTiles()) {
    let before = T.get();
    let txt = before.replace(POLE_RE, "");
    for (let k of [...state.railFiles.keys()]) {
      if (k.startsWith(`meshes/sw_rails/${T.name}_poles`)) {
        state.railFiles.delete(k);
      }
    }
    for (let m of [...railMeshGroup.children]) {
      if (m.userData.poles === T.name) {
        m.geometry.dispose();
        railMeshGroup.remove(m);
      }
    }
    let grp = T.name === state.tile.name ? tileGroup : (T.pt || {}).group;
    if (grp) {
      for (let o of grp.children) {
        if (/^swc_pole_/.test(o.userData.id || "")) {
          o.visible = false;
        }
      }
    }
    let replaced = /id="swr_rail_/.test(txt);
    let useO = wantO && replaced;
    if (wantN || useO) {
      let nodes = parseTrackGraph(txt);
      let p = trackChains(nodes).filter(ch => ch.some(isNewTrack) ? wantN : useO).map(ch => ({
        P: ch.map(id => nodes[id].p)
      }));
      let junctions = Object.values(nodes).filter(n => n.links.length >= 3).map(n => [n.p[0], n.p[2]]);
      let over = overheadIndex(nodes, T);
      let r = catenarySoup(p, {
        junctions,
        ceilAt: over.ceilAt,
        onPlat: over.onPlat,
        heightAt: (x, z) => T0 && T0.idx ? T0.idx.height(x + T.ox, z + T.oz, null) : null
      });
      if (r.soup.pos.length) {
        let tag = `swc_pole_n${wantN ? 1 : 0}_o${useO ? 1 : 0}`;
        let lines = [];
        writeMeshChunks(r.soup, 65520, true).forEach((buf, k) => {
          let f = `meshes/sw_rails/${T.name}_poles_${k}.mesh`;
          state.railFiles.set(f, buf);
          lines.push(`		<mesh id="${tag}_${k}" file_name="${f}">
			<transform/>
		</mesh>`);
        });
        txt = insertInto(txt, "meshes", lines);
        // 当たり判定は、頼まれたときだけ（ふつうは柱も架線も無し）
        if (r.phys.pos.length && $("railPolesHit").checked) {
          let pf = `meshes/sw_rails/${T.name}_poles.phys`;
          state.railFiles.set(pf, writePhys(r.phys).buf);
          txt = insertInto(txt, "physics_meshes", [`		<physics_mesh id="${tag}_phys" file_name="${pf}">
			<transform/>
		</physics_mesh>`]);
        }
        let m = new THREE.Mesh(geometryFromSoup(r.soup), MATS);
        m.position.set(T.ox, 0, T.oz);
        m.userData = {
          tile: T.name,
          poles: T.name,
          railPreview: true
        };
        m.raycast = () => {};
        railMeshGroup.add(m);
        for (let k of Object.keys(cnt)) {
          cnt[k] += r.count[k];
        }
        secs += r.sections;
      }
    }
    if (txt !== before) {
      T.set(txt);
      changed = true;
    }
  }
  if (changed) {
    markDirty();
  }
  let info = secs ? `\u67B6\u7DDA\u67F1 ${secs} \u304B\u6240\uFF08\u5358\u7DDA ${cnt.single}\u30FB\u8907\u7DDA ${cnt.double}\u30FB3 \u7DDA\u4EE5\u4E0A ${cnt.multi}\uFF09` : "架線柱なし";
  if ($("poleInfo")) {
    $("poleInfo").textContent = info;
  }
  return {
    sections: secs,
    ...cnt
  };
}

// 置き換えた線路の下の、地形に描かれた道床（ベージュ）とレール（こげ茶）を、濃いめのグレーに塗り替える
async function greyRailBeds(tiles) {
  let T0 = state.terrain;
  if (!T0) {
    return 0;
  }
  await ensureTerrainSoup();
  let segs = [];
  for (let T of tiles) {
    let nodes = parseTrackGraph(T.get());
    for (let [id, n] of Object.entries(nodes)) {
      for (let l of n.links) {
        if (id < l && !isNewTrack(id) && !isNewTrack(l)) {
          let m = nodes[l].p;
          segs.push([n.p[0] + T.ox, n.p[2] + T.oz, m[0] + T.ox, m[2] + T.oz]);
        }
      }
    }
  }
  if (!segs.length) {
    return 0;
  }
  let p = T0.soup.pos;
  let c0 = T0.soup.col;
  let c = new Uint8Array(c0);
  let V = RAIL_COLS.slice(0, 2);
  let G = RAIL_GREY;
  let n = 0;
  // 線路の区間を 50 m の升目に分けて探す
  let grid = new Map();
  let key = (x, z) => `${Math.floor(x / 50)},${Math.floor(z / 50)}`;
  segs.forEach((g, i) => {
    let x0 = Math.min(g[0], g[2]) - 3;
    let x1 = Math.max(g[0], g[2]) + 3;
    let z0 = Math.min(g[1], g[3]) - 3;
    let z1 = Math.max(g[1], g[3]) + 3;
    for (let x = Math.floor(x0 / 50); x <= Math.floor(x1 / 50); x++) {
      for (let z = Math.floor(z0 / 50); z <= Math.floor(z1 / 50); z++) {
        let k = `${x},${z}`;
        if (!grid.has(k)) {
          grid.set(k, []);
        }
        grid.get(k).push(i);
      }
    }
  });
  for (let t = 0; t < p.length / 9; t++) {
    let o = t * 9;
    if (!V.some(C => c[o] === C[0] && c[o + 1] === C[1] && c[o + 2] === C[2])) {
      continue;
    }
    let cx = (p[o] + p[o + 3] + p[o + 6]) / 3;
    let cz = (p[o + 2] + p[o + 5] + p[o + 8]) / 3;
    let cand = grid.get(key(cx, cz));
    if (!cand) {
      continue;
    }
    let near = false;
    for (let i of cand) {
      let g = segs[i];
      let vx = g[2] - g[0];
      let vz = g[3] - g[1];
      let l2 = vx * vx + vz * vz || 1;
      let u = Math.max(0, Math.min(1, ((cx - g[0]) * vx + (cz - g[1]) * vz) / l2));
      if (Math.hypot(cx - g[0] - vx * u, cz - g[1] - vz * u) < 2.6) {
        near = true;
        break;
      }
    }
    if (near) {
      for (let k = 0; k < 3; k++) {
        c[o + k * 3] = G[0];
        c[o + k * 3 + 1] = G[1];
        c[o + k * 3 + 2] = G[2];
      }
      n++;
    }
  }
  if (!n) {
    return 0;
  }
  // 取り消し用
  T0.railColBackup ||= c0;
  T0.soup = {
    ...T0.soup,
    col: c
  };
  T0.modified = true;
  // 連結したタイルの地形も書き出す
  T0.dirtyParts = T0.dirtyParts || new Set();
  for (let T of tiles) {
    T0.dirtyParts.add(T.name);
  }
  showTerrain();
  markDirty();
  updateMeshStats();
  return n;
}

function undoRails() {
  if (!state.tile) {
    return;
  }
  let n = 0;
  for (let T of railTiles()) {
    let st = stripRailMeshes(T.get());
    if (st.text !== T.get()) {
      T.set(st.text);
      hideOldRailMeshes(T.name);
      n++;
      for (let k of [...state.railFiles.keys()]) {
        if (k.startsWith(`meshes/sw_rails/${T.name}_rail_`)) {
          state.railFiles.delete(k);
        }
      }
    }
  }
  clearRailPreview();
  markDirty();
  updateRailGuide();
  drawRailTags();
  let T0 = state.terrain;
  let colNote = "";
  if (T0 && T0.railColBackup && T0.soup && T0.railColBackup.length === T0.soup.col.length) {
    T0.soup = {
      ...T0.soup,
      col: T0.railColBackup
    };
    T0.railColBackup = null;
    T0.modified = true;
    showTerrain();
  } else if (T0 && T0.soup && n) {
    // 読み直したあとなど、元の色の控えが無いとき：置き換えていた線路から 2.6 m 以内のグレーを、地形の道床の色（ベージュ）に戻す（近似）
    let segs = [];
    for (let T of railTiles()) {
      let nodes = parseTrackGraph(T.get());
      for (let [id, q] of Object.entries(nodes)) {
        for (let l of q.links) {
          if (id < l && !isNewTrack(id) && !isNewTrack(l)) {
            let m = nodes[l].p;
            segs.push([q.p[0] + T.ox, q.p[2] + T.oz, m[0] + T.ox, m[2] + T.oz]);
          }
        }
      }
    }
    let p = T0.soup.pos;
    let c = new Uint8Array(T0.soup.col);
    let G = RAIL_GREY;
    let B = RAIL_COLS[0];
    let k = 0;
    for (let t = 0; t < p.length / 9; t++) {
      let o = t * 9;
      if (c[o] !== G[0] || c[o + 1] !== G[1] || c[o + 2] !== G[2]) {
        continue;
      }
      let cx = (p[o] + p[o + 3] + p[o + 6]) / 3;
      let cz = (p[o + 2] + p[o + 5] + p[o + 8]) / 3;
      if (segs.some(g => {
        let vx = g[2] - g[0];
        let vz = g[3] - g[1];
        let l2 = vx * vx + vz * vz || 1;
        let u = Math.max(0, Math.min(1, ((cx - g[0]) * vx + (cz - g[1]) * vz) / l2));
        return Math.hypot(cx - g[0] - vx * u, cz - g[1] - vz * u) < 2.6;
      })) {
        for (let j = 0; j < 3; j++) {
          c[o + j * 3] = B[0];
          c[o + j * 3 + 1] = B[1];
          c[o + j * 3 + 2] = B[2];
        }
        k++;
      }
    }
    if (k) {
      T0.soup = {
        ...T0.soup,
        col: c
      };
      T0.modified = true;
      T0.dirtyParts = T0.dirtyParts || new Set();
      for (let T of railTiles()) {
        T0.dirtyParts.add(T.name);
      }
      showTerrain();
      colNote = `\uFF0F\u5730\u5F62\u306E\u9053\u5E8A ${k} \u679A\u3092\u30D9\u30FC\u30B8\u30E5\u306B\u623B\u3057\u307E\u3057\u305F\uFF08\u63CF\u304B\u308C\u3066\u3044\u305F\u30EC\u30FC\u30EB\u306E\u3053\u3052\u8336\u306F\u623B\u305B\u307E\u305B\u3093\uFF09`;
    }
  }
  $("railInfo").textContent = (n ? `${n} \u30BF\u30A4\u30EB\u306E\u7F6E\u304D\u63DB\u3048\u3092\u53D6\u308A\u6D88\u3057\u307E\u3057\u305F\uFF08RailPoint \u306E\u9AD8\u3055\u3082\u5143\u306B\u623B\u3057\u307E\u3057\u305F\uFF09` : "置き換えた線路はありません") + colNote;
}

const railTagGroup = new THREE.Group();
railTagGroup.renderOrder = 9;
root.add(railTagGroup);
const MAT_TAGLINE = new THREE.LineBasicMaterial({
  color: 5231103,
  depthTest: false,
  transparent: true,
  opacity: 0.9
});
const MAT_TAGPT = new THREE.PointsMaterial({
  size: 9,
  sizeAttenuation: false,
  vertexColors: true,
  depthTest: false,
  transparent: true
});
function drawRailTags() {
  chainCache = null;
  disposeChildren(railTagGroup);
  railTagGroup.visible = state.mode === "rail" && !!state.tile && $("railTagShow").checked;
  if (!railTagGroup.visible) {
    $("railTagInfo").textContent = "";
    return;
  }
  let L = [];
  let P = [];
  let C = [];
  let cnt = 0;
  let edge = 0;
  let ramping = 0;
  let joinedN = 0;
  for (let T of railTiles()) {
    let u = T.get();
    let nodes = parseTrackGraph(u);
    let st = stripRailMeshes(u);
    let rm = st.raise ? raiseMap(nodes, st.raise, st.ramp, 500, st.joined) : null;
    for (let [id, n] of Object.entries(nodes)) {
      let x = n.p[0] + T.ox;
      let y = n.p[1];
      let z = n.p[2] + T.oz;
      cnt++;
      P.push(x, y, z);
      let c = [0.31, 0.82, 1];
      if (isNewTrack(id)) {
        c = [0.79, 0.63, 1];
      } else if (isEdgeEnd(n)) {
        if (st.joined && st.joined.has(id)) {
          c = [0.3, 0.9, 0.35];
          joinedN++;
        } else {
          c = [1, 0.25, 0.2];
          edge++;
        }
      } else if (rm && rm[id] < st.raise - 0.000001) {
        c = [1, 0.85, 0.2];
        ramping++;
      }
      C.push(...c);
      for (let l of n.links) {
        if (id < l) {
          let m = nodes[l].p;
          L.push(x, y, z, m[0] + T.ox, m[1], m[2] + T.oz);
        }
      }
    }
  }
  if (!cnt) {
    $("railTagInfo").textContent = "表示中のタイルにトレインタグ（RailPoint）がありません";
    return;
  }
  let lg = new THREE.BufferGeometry();
  lg.setAttribute("position", new THREE.Float32BufferAttribute(L, 3));
  let ls = new THREE.LineSegments(lg, MAT_TAGLINE);
  ls.renderOrder = 9;
  ls.raycast = () => {};
  railTagGroup.add(ls);
  let pg = new THREE.BufferGeometry();
  pg.setAttribute("position", new THREE.Float32BufferAttribute(P, 3));
  pg.setAttribute("color", new THREE.Float32BufferAttribute(C, 3));
  let pts = new THREE.Points(pg, MAT_TAGPT);
  pts.renderOrder = 10;
  pts.raycast = () => {};
  railTagGroup.add(pts);
  $("railTagInfo").textContent = `\u30C8\u30EC\u30A4\u30F3\u30BF\u30B0 ${cnt} \u500B\uFF08\u4E0A\u3052\u3066\u3044\u306A\u3044\u7AEF ${edge}\u30FB\u306A\u3058\u307E\u305B\u4E2D ${ramping}\u30FB\u96A3\u3068\u4E00\u7DD2\u306B\u4E0A\u3052\u305F\u7AEF ${joinedN}\uFF09`;
}
$("railTagShow").onchange = drawRailTags;
// 線路のレール面の高さ（RailPoint からの差）：引いた線路／置き換えた線路／素の線路
// ---------------------------------------------------------------------------
// 踏切：道路を引いたとき、線路を横切るところに横断板・遮断機・標識を置く（鉄道の生成ファイルと同じく meshes/sw_rails に書き出す）
// ---------------------------------------------------------------------------
function xingTracks() {
  let out = [];
  for (let T of railTiles()) {
    let xml = T.get();
    if (!xml) {
      continue;
    }
    let st = stripRailMeshes(xml);
    let off = st.raise ? SG.top + st.meshDy : RAIL.top;
    let nodes = parseTrackGraph(xml);
    let rm = st.raise ? raiseMap(nodes, st.raise, st.ramp, 500, st.joined) : {};
    let NT = NEWTRACK;
    // 地形に描かれた道床の高さ（もとの RailPoint −0.03）。線路モードで引いた線路は RailPoint −0.5
    let bedY = id => isNewTrack(id) ? nodes[id].p[1] - NT.rpAboveBed : nodes[id].p[1] - (rm[id] || 0) + RAIL.top;
    let under = id => {
      let y = nodes[id].p[1];
      let bed = bedY(id);
      if (isNewTrack(id)) {
        return Math.min(bed, y + NT.meshDy + SG.slBot) - 0.05;
      } else {
        return (st.raise ? Math.min(bed, y + st.meshDy + SG.slBot) : bed) - 0.05;
      }
    };
    for (let [id, n] of Object.entries(nodes)) {
      for (let l of n.links) {
        if (id < l) {
          let m = nodes[l].p;
          let nt = isNewTrack(id) || isNewTrack(l);
          out.push({
            a: [n.p[0] + T.ox, n.p[1], n.p[2] + T.oz],
            b: [m[0] + T.ox, m[1], m[2] + T.oz],
            topOff: nt ? SG.top + NT.meshDy : off,
            ua: under(id),
            ub: under(l),
            ba: bedY(id),
            bb: bedY(l)
          });
        }
      }
    }
  }
  return out;
}

const xingTileAt = (x, z) => railTiles().find(T => Math.abs(x - T.ox) <= TILE / 2 && Math.abs(z - T.oz) <= TILE / 2) || null;
const shiftSoup = (S, dx, dz) => {
  let p = S.pos.slice();
  for (let i = 0; i < p.length; i += 3) {
    p[i] += dx;
    p[i + 2] += dz;
  }
  return {
    ...S,
    pos: p
  };
};
const app_FN = new THREE.MeshLambertMaterial({
  vertexColors: true
});
async function addCrossings(list, prm) {
  let made = [];
  let before = new Map();
  let files = [];
  let L = Math.round((prm.lane / 2 + 0.3) * 100) / 100;
  let gateMesh = `meshes/sw_rails/crossing_gate_${Math.round(L * 100)}.mesh`;
  let gatePhys = "meshes/sw_rails/crossing_gate.phys";
  for (let {
    g
  } of list) {
    let tile = xingTileAt(...g.center);
    if (!tile) {
      continue;
    }
    if (!before.has(tile.name)) {
      before.set(tile.name, tile.get());
    }
    let no = nextCrossingNo(tile.get());
    let tag = `swx${no}`;
    let base = `meshes/sw_rails/${tile.name}_xing${no}`;
    let meshLines = [];
    let physLines = [];
    writeMeshChunks(shiftSoup(g.soup, -tile.ox, -tile.oz), 65520, true).forEach((buf, k) => {
      let f = `${base}_${k}.mesh`;
      state.railFiles.set(f, buf);
      files.push(f);
      meshLines.push(`		<mesh id="${tag}_panel_${k}" file_name="${f}">
			<transform/>
		</mesh>`);
    });
    if (g.phys.pos.length) {
      let f = `${base}.phys`;
      state.railFiles.set(f, writePhys(shiftSoup(g.phys, -tile.ox, -tile.oz)).buf);
      files.push(f);
      physLines.push(`		<physics_mesh id="${tag}_panel_phys" file_name="${f}">
			<transform/>
		</physics_mesh>`);
    }
    if (!state.railFiles.has(gateMesh)) {
      state.railFiles.set(gateMesh, writeMeshChunks(gateSoup(L), 65520, true)[0]);
    }
    if (!state.railFiles.has(gatePhys)) {
      state.railFiles.set(gatePhys, writePhys(gatePhysSoup()).buf);
    }
    let gi = 0;
    let si = 0;
    for (let o of g.objs) {
      let te = [...o.te];
      te[12] -= tile.ox;
      te[14] -= tile.oz;
      let tf = elementsToTransformXml(te);
      let id = o.kind === "gate" ? `${tag}_gate${gi++}` : `${tag}_sign${si++}`;
      let mf = o.kind === "gate" ? gateMesh : SIGN_MESH;
      let ph = o.kind === "gate" ? gatePhys : SIGN_PHYS;
      meshLines.push(`		<mesh id="${id}" file_name="${mf}">
			${tf}
		</mesh>`);
      physLines.push(`		<physics_mesh id="${id}_phys" file_name="${ph}">
			${tf}
		</physics_mesh>`);
      // 見た目の確認用（保存すると XML から読み込み直す）
      let add = geo => {
        let m = new THREE.Mesh(geo, MATS);
        m.matrixAutoUpdate = false;
        m.matrix.fromArray(o.te);
        m.userData = {
          tile: tile.name,
          xing: tag,
          railPreview: true
        };
        m.raycast = () => {};
        railMeshGroup.add(m);
      };
      if (o.kind === "gate") {
        add(geometryFromSoup(gateSoup(L)));
      } else {
        getGeometry(SIGN_MESH).then(add).catch(() => {});
      }
    }
    let txt = insertInto(tile.get(), "meshes", meshLines);
    txt = insertInto(txt, "physics_meshes", physLines);
    tile.set(txt);
    let pm = new THREE.Mesh(geometryFromSoup(g.soup), MATS);
    pm.userData = {
      tile: tile.name,
      xing: tag,
      railPreview: true
    };
    pm.raycast = () => {};
    railMeshGroup.add(pm);
    made.push({
      tile: tile.name,
      tag,
      tracks: g.tracks,
      len: g.length,
      boxes: g.boxes
    });
  }
  if (made.length) {
    markDirty();
  }
  return {
    made,
    before: [...before],
    files
  };
}

function tunnelCoreAt(n, t, e = 0) {
  let i = null;
  for (let s of state.tunnels || []) {
    let core = s.core;
    if (!core || core.length < 2) {
      continue;
    }
    let o = tunnelDims(PRESETS[s.rail ? "rail" : "local"], s.extra || 0);
    let half = o.A + o.th + e;
    let l = 0;
    let len = core.reduce((h, f, u) => h + (u ? Math.hypot(f.x - core[u - 1].x, f.z - core[u - 1].z) : 0), 0);
    for (let h = 0; h < core.length - 1; h++) {
      let f = core[h];
      let u = core[h + 1];
      let d = u.x - f.x;
      let p = u.z - f.z;
      let g = Math.hypot(d, p) || 1e-9;
      let m = ((n - f.x) * d + (t - f.z) * p) / (g * g);
      let x = Math.abs(-(n - f.x) * p + (t - f.z) * d) / g;
      if (m >= 0 && m <= 1 && x < half) {
        let y = l + m * g;
        if (y > 2 && y < len - 2 && (!i || x < i.d)) {
          i = {
            d: x,
            y: f.y + (u.y - f.y) * m,
            half,
            crown: o.crown,
            s: y,
            len,
            t: s
          };
        }
      }
      l += g;
    }
  }
  return i;
}

const app_h5 = (n, t, e) => {
  let i = tunnelCoreAt(n, t);
  return !!i && Math.abs(i.y - e) < 3;
};
//   道路の高さは、踏切の始点・終点で「線路の下を通す高さ」（道床と枕木の下面の低いほうの 5 cm 下）。板はその高さからスロープで上がる
// 打った点の折れ線から踏切を決める：踏切の板（buildCrossing）と、道路を切る位置（板のスロープの始まりのすぐ内側）
function planCrossings(points, prm) {
  let tracks = xingTracks();
  if (!tracks.length || points.length < 2) {
    return null;
  }
  let halfW = prm.lane / 2 + prm.shoulder;
  let S = [];
  let H = [];
  let o = [];
  for (let i = 0; i < points.length - 1; i++) {
    let a = points[i];
    let b = points[i + 1];
    let L = Math.hypot(b.x - a.x, b.z - a.z);
    let n = Math.max(1, Math.ceil(L));
    let tx = (b.x - a.x) / (L || 1);
    let tz = (b.z - a.z) / (L || 1);
    let C = a.type === "elevated" && b.type === "elevated" ? 1 : 0;
    for (let k = 0; k < n; k++) {
      let u = k / n;
      S.push({
        x: a.x + (b.x - a.x) * u,
        z: a.z + (b.z - a.z) * u,
        tx,
        tz
      });
      H.push(a.y + (b.y - a.y) * u);
      o.push(C);
    }
  }
  let last = points[points.length - 1];
  let pl = points[points.length - 2];
  {
    let L = Math.hypot(last.x - pl.x, last.z - pl.z) || 1;
    S.push({
      x: last.x,
      z: last.z,
      tx: (last.x - pl.x) / L,
      tz: (last.z - pl.z) / L
    });
    H.push(last.y);
    o.push(o.length ? o[o.length - 1] : 0);
  }
  let crs = findCrossings(S, H, o, tracks, halfW).map(v => ({
    ...v,
    hits: v.hits.filter(w => !app_h5(w.x, w.z, w.top))
  })).filter(v => v.hits.length);
  if (!crs.length) {
    return null;
  }
  let cum = crs[0].cum;
  let total = cum[cum.length - 1];
  let T0 = state.terrain;
  let heightAt = (x, z) => T0 && T0.idx ? T0.idx.height(x, z, null) : null;
  let at = s => {
    let i = 0;
    while (i < cum.length - 2 && cum[i + 1] < s) {
      i++;
    }
    let u = Math.max(0, Math.min(1, (s - cum[i]) / Math.max(1e-9, cum[i + 1] - cum[i])));
    return {
      x: S[i].x + (S[i + 1].x - S[i].x) * u,
      z: S[i].z + (S[i + 1].z - S[i].z) * u
    };
  };
  let list = [];
  for (let c of crs) {
    // 道路の端（踏切の始点・終点）の高さ＝道床の高さ。道床は削らないので、道路はその手前で終わる
    let yu = Math.min(...c.hits.map(q => q.bed));
    // 踏切のまわりの道路の高さ（板のスロープの始まり）
    let H2 = H.map((y, i) => cum[i] > c.sa - 60 && cum[i] < c.sb + 60 ? yu : y);
    let g = buildCrossing(c, S, H2, halfW, heightAt, {
      cutBed: true
    });
    // 道路の端が踏切の中：板を置く場所がない
    if (!(g.sCut0 < 1) && !(g.sCut1 > total - 1)) {
      list.push({
        g,
        yu,
        s0: g.sCut0,
        s1: g.sCut1
      });
    }
  }
  if (!list.length) {
    return null;
  }
  list.sort((a, b) => a.s0 - b.s0);
  // 元の点の、折れ線に沿った距離。踏切の範囲の中の点は外し、範囲の端で道路を切る
  let ps = [];
  {
    let acc = 0;
    points.forEach((p, i) => {
      if (i) {
        acc += Math.hypot(p.x - points[i - 1].x, p.z - points[i - 1].z);
      }
      ps.push(acc);
    });
  }
  let pieces = [];
  let cur = [points[0]];
  let k = 0;
  let cutPt = (s, y) => {
    let q = at(s);
    return {
      x: q.x,
      y,
      z: q.z,
      surfY: y,
      type: "ground",
      xing: true
    };
  };
  for (let i = 1; i < points.length; i++) {
    while (k < list.length && list[k].s0 <= ps[i]) {
      let c = list[k];
      cur.push(cutPt(c.s0, c.yu));
      pieces.push(cur);
      cur = [cutPt(c.s1, c.yu)];
      k++;
    }
    if (!list.some(c => ps[i] > c.s0 - 0.5 && ps[i] < c.s1 + 0.5) || i === points.length - 1) {
      cur.push(points[i]);
    }
  }
  pieces.push(cur);
  return {
    list,
    pieces: pieces.filter(p => p.length >= 2)
  };
}

// ---------------------------------------------------------------------------
//   分岐：始点・終点を既存の線路の上（2.5 m 以内）に打つと、そこに分岐の RailPoint を入れてつなぐ
//              吸着した点どうしの間は、隣の線路の曲がりに沿って点を足す（きれいな複線のカーブ）。高さは隣の RailPoint と同じ
//   ガッチンコ：既存の線路の近く（12 m 以内）に打った点は、その線路から「線路の間隔」だけ横にずらした線に吸着し、
// 線路を引く：道路と同じように点を打ち、道床（道路の「線路」設定）を作ってから、線路メッシュと RailPoint（swt<番号>_…）を足す
// ---------------------------------------------------------------------------
function worldChains() {
  let out = [];
  for (let T of railTiles()) {
    let xml = T.get();
    if (!xml) {
      continue;
    }
    let nodes = parseTrackGraph(xml);
    for (let ch of trackChains(nodes)) {
      out.push({
        T,
        ids: ch,
        deg: ch.map(id => nodes[id].links.length),
        P: ch.map(id => [nodes[id].p[0] + T.ox, nodes[id].p[1], nodes[id].p[2] + T.oz])
      });
    }
  }
  return out;
}

function nearestOnChains(chs, x, z) {
  let best = null;
  for (let c of chs) {
    for (let i = 0; i < c.P.length - 1; i++) {
      let a = c.P[i];
      let b = c.P[i + 1];
      let vx = b[0] - a[0];
      let vz = b[2] - a[2];
      let l2 = vx * vx + vz * vz;
      if (l2 < 1e-9) {
        continue;
      }
      let u = Math.max(0, Math.min(1, ((x - a[0]) * vx + (z - a[2]) * vz) / l2));
      let px = a[0] + vx * u;
      let pz = a[2] + vz * u;
      let d = Math.hypot(x - px, z - pz);
      if (!best || d < best.d) {
        let l = Math.sqrt(l2);
        best = {
          c,
          i,
          u,
          d,
          x: px,
          z: pz,
          y: a[1] + (b[1] - a[1]) * u,
          dx: vx / l,
          dz: vz / l,
          side: Math.sign(vx * (z - pz) - vz * (x - px)) || 1
        };
      }
    }
  }
  return best;
}

// 線路用の作業エリア（grid 7）を線路の真上に：いちばん近い線路の中心線に乗せ、長さ（Z）を線路の向きに、底を RailPoint の高さに
function railAreaSnap(x, z, maxD = 10) {
  let chs;
  try {
    chs = cachedChains();
  } catch {
    return null;
  }
  let h = chs.length ? nearestOnChains(chs, x, z) : null;
  if (!h || h.d > maxD) {
    return null;
  } else {
    return {
      x: h.x,
      z: h.z,
      y: h.y,
      rotY: Math.atan2(h.dx, h.dz),
      d: h.d
    };
  }
}

// 鎖の頂点 k での、左向きの法線（留め継ぎ。曲がりで間隔が変わらないように 1/cos 倍）
function chainNormal(P, k) {
  let seg = i => {
    let a = P[i];
    let b = P[i + 1];
    let l = Math.hypot(b[0] - a[0], b[2] - a[2]) || 1;
    return [(b[0] - a[0]) / l, (b[2] - a[2]) / l];
  };
  let d0 = seg(Math.max(0, k - 1));
  let d1 = seg(Math.min(P.length - 2, k));
  let n0 = [-d0[1], d0[0]];
  let n1 = [-d1[1], d1[0]];
  let nx = n0[0] + n1[0];
  let nz = n0[1] + n1[1];
  let l = Math.hypot(nx, nz) || 1;
  nx /= l;
  nz /= l;
  let c = Math.max(0.6, nx * n1[0] + nz * n1[1]);
  return [nx / c, nz / c];
}

// 鎖に沿って param（i+u）から dist m 進んだ位置（dir：+1 で番号の増える向き）
function walkChain(P, param, dist, dir) {
  let cum = [0];
  for (let i = 1; i < P.length; i++) {
    cum.push(cum[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][2] - P[i - 1][2]));
  }
  let i0 = Math.min(P.length - 2, Math.floor(param));
  let s0 = cum[i0] + (cum[i0 + 1] - cum[i0]) * (param - i0);
  let s = Math.max(0, Math.min(cum[P.length - 1], s0 + dist * dir));
  let i = 0;
  while (i < P.length - 2 && cum[i + 1] < s) {
    i++;
  }
  let u = (s - cum[i]) / Math.max(1e-9, cum[i + 1] - cum[i]);
  return {
    x: P[i][0] + (P[i + 1][0] - P[i][0]) * u,
    y: P[i][1] + (P[i + 1][1] - P[i][1]) * u,
    z: P[i][2] + (P[i + 1][2] - P[i][2]) * u,
    param: i + u
  };
}

let p0 = n => n;
// 線路のつながりをたどって、A（nearestOnChains の結果）から B までの道筋（RailPoint の高さの点列）。見つからなければ null
function routeOnTracks(chs, A, B) {
  let key = (c, i) => `${c.T.name}:${c.ids[i]}`;
  let nodes = new Map();
  let pk = p => `${Math.round(p[0] * 2)},${Math.round(p[2] * 2)}`;
  let byPos = new Map();
  let add = (k, p) => {
    if (!nodes.has(k)) {
      nodes.set(k, {
        p,
        adj: []
      });
    }
    let pp = pk(p);
    if (!byPos.has(pp)) {
      byPos.set(pp, []);
    }
    if (!byPos.get(pp).includes(k)) {
      byPos.get(pp).push(k);
    }
  };
  let link = (a, b) => {
    let A1 = nodes.get(a);
    let B1 = nodes.get(b);
    let d = Math.hypot(A1.p[0] - B1.p[0], A1.p[2] - B1.p[2]);
    A1.adj.push([b, d]);
    B1.adj.push([a, d]);
  };
  for (let c of chs) {
    c.ids.forEach((_, i) => add(key(c, i), c.P[i]));
    for (let i = 0; i < c.ids.length - 1; i++) {
      link(key(c, i), key(c, i + 1));
    }
  }
  // 同じ位置の点（タイルの境目・鎖の切れ目）をつなぐ
  for (let ks of byPos.values()) {
    for (let i = 1; i < ks.length; i++) {
      link(ks[0], ks[i]);
    }
  }
  let pA = [A.x, A.y, A.z];
  let pB = [B.x, B.y, B.z];
  if (A.c === B.c && A.i === B.i) {
    return [pA, pB];
  }
  // A の区間の両端から始めて、B の区間の両端までの最短の道
  let dist = new Map();
  let prev = new Map();
  let done = new Set();
  for (let j of [A.i, A.i + 1]) {
    let k = key(A.c, j);
    let d = Math.hypot(A.c.P[j][0] - A.x, A.c.P[j][2] - A.z);
    if (!dist.has(k) || d < dist.get(k)) {
      dist.set(k, d);
      prev.set(k, null);
    }
  }
  let goals = new Map([[key(B.c, B.i), Math.hypot(B.c.P[B.i][0] - B.x, B.c.P[B.i][2] - B.z)], [key(B.c, B.i + 1), Math.hypot(B.c.P[B.i + 1][0] - B.x, B.c.P[B.i + 1][2] - B.z)]]);
  let best = null;
  let bestD = Infinity;
  for (let guard = 0; guard < 20000; guard++) {
    let u = null;
    let ud = Infinity;
    for (let [k, d] of dist) {
      if (!done.has(k) && d < ud) {
        ud = d;
        u = k;
      }
    }
    if (u === null || ud >= bestD) {
      break;
    }
    done.add(u);
    if (goals.has(u) && ud + goals.get(u) < bestD) {
      bestD = ud + goals.get(u);
      best = u;
    }
    for (let [v, w] of nodes.get(u).adj) {
      let nd = ud + w;
      if (nd < (dist.get(v) ?? Infinity)) {
        dist.set(v, nd);
        prev.set(v, u);
      }
    }
  }
  if (!best || bestD > 30000) {
    return null;
  }
  let path = [];
  for (let k = best; k; k = prev.get(k)) {
    path.unshift(nodes.get(k).p);
  }
  let out = [pA, ...path, pB];
  return out.filter((q, i) => i === 0 || Math.hypot(q[0] - out[i - 1][0], q[2] - out[i - 1][2]) > 0.05);
}

function prepareTrackPoints(points, prm) {
  let NT = NEWTRACK;
  let gat = $("rGatch").checked;
  let gap = Math.max(3, +$("rGatchGap").value || NT.gap);
  let chs = worldChains();
  let T0 = state.terrain;
  let gh = (x, z) => T0 && T0.idx ? T0.idx.height(x, z, null) : null;
  let n = points.length;
  let hit = points.map(p => chs.length ? nearestOnChains(chs, p.x, p.z) : null);
  let branch = [null, null];
  let snap = points.map(() => null);
  for (let e of [0, n - 1]) {
    if (hit[e] && hit[e].d < 2.5 && !points[e].free) {
      let h = {
        ...hit[e]
      };
      let P = h.c.P;
      let last = P.length - 1;
      // 行き止まりの端の近く（4 m 以内）なら、分岐ではなく「延長」：その端の点につなぐ
      for (let [k, nb] of [[0, 1], [last, last - 1]]) {
        if (h.c.deg[k] <= 1 && Math.hypot(p0(points[e]).x - P[k][0], p0(points[e]).z - P[k][2]) < 4) {
          h.cont = {
            k,
            nb
          };
          h.x = P[k][0];
          h.y = P[k][1];
          h.z = P[k][2];
          break;
        }
      }
      branch[e === 0 ? 0 : 1] = h;
    }
  }
  // 平行線（隣の線路から 間隔×k）に乗っている点。クリックで吸着した点はちょうど乗っている
  if (gat) {
    points.forEach((p, i) => {
      let h = hit[i];
      if (!h || h.d < 2.5 || p.free) {
        return;
      }
      let k = Math.round(h.d / gap);
      if (k >= 1 && k <= 3 && Math.abs(h.d - k * gap) < Math.min(1.6, gap * 0.4)) {
        snap[i] = {
          ...h,
          k
        };
      }
    });
  }
  let out = [];
  let sections = [];
  let offAt = (P, k, side, i, u) => {
    let n0 = chainNormal(P, i);
    let n1 = chainNormal(P, Math.min(P.length - 1, i + 1));
    return [(n0[0] + (n1[0] - n0[0]) * u) * side * k * gap, (n0[1] + (n1[1] - n0[1]) * u) * side * k * gap];
  };
  let elevType = (x, y, z) => {
    let g = gh(x, z);
    if (g !== null && y - g > 4) {
      return "elevated";
    } else {
      return "ground";
    }
  };
  let snapped = 0;
  let parallel = 0;
  let extended = 0;
  for (let i = 0; i < n; i++) {
    let p = points[i];
    if (i === 0 && branch[0] || i === n - 1 && branch[1]) {
      // 分岐点の高さは既存の RailPoint に合わせる（点の高さは使わない）
      let h = i === 0 ? branch[0] : branch[1];
      let y = h.y - NT.rpAboveBed;
      let bp = {
        ...p,
        x: h.x,
        z: h.z,
        y,
        surfY: y,
        type: "ground",
        railBranch: true
      };
      // 延長：既存の線路の向きのまま 8 m まっすぐ出し、道床は既存の側へ 4 m 重ねる
      if (h.cont) {
        let P = h.c.P;
        let a = P[h.cont.k];
        let b = P[h.cont.nb];
        let L = Math.hypot(a[0] - b[0], a[2] - b[2]) || 1;
        let tx = (a[0] - b[0]) / L;
        let tz = (a[2] - b[2]) / L;
        let ctl = {
          x: a[0] + tx * 8,
          z: a[2] + tz * 8,
          y,
          surfY: y,
          type: "ground"
        };
        let lead = {
          x: a[0] - tx * Math.min(4, L * 0.8),
          z: a[2] - tz * Math.min(4, L * 0.8),
          y,
          surfY: y,
          type: "ground",
          lead: true
        };
        if (i === 0) {
          out.push(lead, bp, ctl);
        } else {
          out.push(ctl, bp, lead);
        }
        snapped++;
        extended++;
        continue;
      }
      // exact：分岐のすぐ先の点も書いたとおりに通す（左右に開く分岐など、細かく点を並べた線）。手前の重なりだけ足す
      if (state.branchExact) {
        let q = points[i === 0 ? 1 : n - 2];
        let dirSign = Math.sign((q.x - h.x) * h.dx + (q.z - h.z) * h.dz) || 1;
        let back = walkChain(h.c.P, h.i + h.u, 4, -dirSign);
        let lead = {
          x: back.x,
          z: back.z,
          y: back.y - NT.rpAboveBed,
          surfY: back.y - NT.rpAboveBed,
          type: "ground",
          lead: true
        };
        if (i === 0) {
          out.push(lead, bp);
        } else {
          out.push(bp, lead);
        }
        snapped++;
        continue;
      }
      // 分岐の向き：既存の線路に沿って 15 m 進み、相手の点の側へ 0.8 m 寄せた点を入れる（分岐器のように接線から離れていく）
      let q = points[i === 0 ? 1 : n - 2];
      let dirSign = Math.sign((q.x - h.x) * h.dx + (q.z - h.z) * h.dz) || 1;
      let side = Math.sign(h.dx * (q.z - h.z) - h.dz * (q.x - h.x)) || 1;
      let Z = 0.8;
      {
        let V = i === 0 ? points.slice(1, -1) : points.slice(1, -1).reverse();
        let j = h2 => ((h2.x - h.x) * h.dx + (h2.z - h.z) * h.dz) * dirSign;
        let at = q => Math.abs(h.dx * (q.z - h.z) - h.dz * (q.x - h.x));
        let st = V.find(et => j(et) >= 18);
        if (st) {
          let et = j(st);
          Z = Math.max(0.25, Math.min(0.8, at(st) * (15 / et) ** 2));
        }
        for (let et of V) {
          if (j(et) < 18) {
            et.dropNearBranch = true;
          }
        }
      }
      let w = walkChain(h.c.P, h.i + h.u, 15, dirSign);
      let ctl = {
        x: w.x - h.dz * side * Z,
        z: w.z + h.dx * side * Z,
        y: w.y - NT.rpAboveBed,
        type: "ground"
      };
      ctl.surfY = ctl.y;
      // 道床は分岐点の少し手前（4 m）から作る（道路の端で既存の道床が欠けないように）。RailPoint は分岐点から
      let back = walkChain(h.c.P, h.i + h.u, 4, -dirSign);
      let lead = {
        x: back.x,
        z: back.z,
        y: back.y - NT.rpAboveBed,
        type: "ground",
        lead: true
      };
      lead.surfY = lead.y;
      if (i === 0) {
        out.push(lead, bp, ctl);
      } else {
        out.push(ctl, bp, lead);
      }
      snapped++;
      continue;
    }
    let h = snap[i];
    if (p.dropNearBranch) {
      delete p.dropNearBranch;
      continue;
    }
    if (!h) {
      out.push(p);
      continue;
    }
    let [ox, oz] = offAt(h.c.P, h.k, h.side, h.i, h.u);
    let x = h.x + ox;
    let z = h.z + oz;
    // 高さ：クリックで吸着した点はその点の高さ（PageUp/Down で変えたものも）、ほかは隣の線路の道床の高さ
    let bed = h.y - NT.rpAboveBed;
    let y = p.railSnap ? p.y : bed;
    // 前の点と同じ線路・同じ側・同じ k に乗っていたら、間に隣の線路の頂点をずらした点を足す（カーブも平行に）
    let pv = i > 0 ? snap[i - 1] : null;
    if (pv && pv.k === h.k) {
      // 隣の線路のつながりに沿った道筋（分岐やタイルの境目をまたいでもよい）を、平行にずらして間に点を足す
      let route = routeOnTracks(chs, pv, h);
      let prev = out[out.length - 1];
      if (route && route.length >= 2) {
        let sideOf = (r0, r1, q) => Math.sign((r1[0] - r0[0]) * (q.z - r0[2]) - (r1[2] - r0[2]) * (q.x - r0[0]));
        let sA = sideOf(route[0], route[1], prev);
        let sB = sideOf(route[route.length - 2], route[route.length - 1], {
          x,
          z
        });
        if (sA && sA === sB) {
          let off = shiftLine(route, sA * h.k * gap);
          let cumR = [0];
          for (let k = 1; k < route.length; k++) {
            cumR.push(cumR[k - 1] + Math.hypot(route[k][0] - route[k - 1][0], route[k][2] - route[k - 1][2]));
          }
          // 両端の点の、隣の道床からの高さの差を間でならす
          let da = prev.y - (pv.y - NT.rpAboveBed);
          let db = y - bed;
          for (let k = 1; k < route.length - 1; k++) {
            let u = cumR[k] / (cumR[cumR.length - 1] || 1);
            let xx = off[k][0];
            let zz = off[k][2];
            let yy = route[k][1] - NT.rpAboveBed + da + (db - da) * u;
            out.push({
              x: xx,
              y: yy,
              z: zz,
              surfY: yy,
              type: elevType(xx, yy, zz),
              gatch: true
            });
          }
          sections.push({
            line: off.map(q => [q[0], q[2]]),
            route,
            side: sA,
            dist: h.k * gap
          });
        }
      }
    }
    out.push({
      ...p,
      x,
      z,
      y,
      surfY: y,
      type: p.railSnap ? p.type : elevType(x, y, z),
      gatch: true
    });
    snapped++;
    parallel++;
  }
  // 高架で平行線に沿わせるときは、隣の桁とちらつかないよう 1 cm だけ上げる
  for (let q of out) {
    if (q.gatch && q.type === "elevated") {
      q.y += 0.01;
      q.surfY = q.y;
    }
  }
  // 重なった点（0.3 m 未満）は 1 つにする（長さ 0 の区間があると地形の張り直しが失敗する）
  for (let i = out.length - 1; i > 0; i--) {
    if (Math.hypot(out[i].x - out[i - 1].x, out[i].z - out[i - 1].z) < 0.3) {
      let keep = out[i].railBranch || out[i].lead ? i : i - 1;
      out.splice(keep === i ? i - 1 : i, 1);
    }
  }
  return {
    points: out,
    branch,
    sections,
    gap,
    snapped,
    parallel,
    extended
  };
}

// 点の列（{x,y,z}）を Catmull-Rom でなめらかにして、step m ごとに割る（Rail.railAlong の smooth と同じ式）
function crDensify(pts, step) {
  if (pts.length < 3) {
    return pts;
  }
  let out = [];
  let v = q => [q.x, q.y, q.z];
  for (let i = 0; i < pts.length - 1; i++) {
    let p0 = v(pts[Math.max(0, i - 1)]);
    let p1 = v(pts[i]);
    let p2 = v(pts[i + 1]);
    let p3 = v(pts[Math.min(pts.length - 1, i + 2)]);
    let n = Math.max(1, Math.ceil(Math.hypot(p2[0] - p1[0], p2[2] - p1[2]) / step));
    for (let k = 0; k < n; k++) {
      let t = k / n;
      let t2 = t * t;
      let t3 = t2 * t;
      let c = [0, 1, 2].map(a => (p1[a] * 2 + (-p0[a] + p2[a]) * t + (p0[a] * 2 - p1[a] * 5 + p2[a] * 4 - p3[a]) * t2 + (-p0[a] + p1[a] * 3 - p2[a] * 3 + p3[a]) * t3) * 0.5);
      out.push({
        x: c[0],
        y: c[1],
        z: c[2]
      });
    }
  }
  let e = pts[pts.length - 1];
  out.push({
    x: e.x,
    y: e.y,
    z: e.z
  });
  return out;
}

// 引いた線路の RailPoint を、道床の中心線から決める（20 m ごと、曲がるところは細かく）
function addNewTrack(profiles, prep) {
  let NT = NEWTRACK;
  let made = [];
  let before = new Map();
  let files = [];
  let all = railTiles().map(T => T.get()).join(`
`);
  let no = 1;
  for (let q of all.matchAll(/id="swt(\d+)_/g)) {
    no = Math.max(no, +q[1] + 1);
  }
  let tag = `swt${no}`;
  // 中心線（いちばん長い区間をつなげる。交差点で分かれていても順につなぐ）
  let S = [];
  let H = [];
  for (let pf of profiles) {
    pf.samples.forEach((sm, i) => {
      if (!S.length || !(Math.hypot(sm.x - S[S.length - 1].x, sm.z - S[S.length - 1].z) < 0.05)) {
        S.push(sm);
        H.push(pf.h[i]);
      }
    });
  }
  if (S.length < 2) {
    return {
      made,
      before: [],
      files,
      length: 0,
      nodes: 0,
      branches: 0
    };
  }
  let cum = [0];
  for (let i = 1; i < S.length; i++) {
    cum.push(cum[i - 1] + Math.hypot(S[i].x - S[i - 1].x, S[i].z - S[i - 1].z));
  }
  let ang = i => Math.atan2(S[i].tz, S[i].tx);
  let pick = [0];
  let last = 0;
  for (let i = 1; i < S.length - 1; i++) {
    let d = cum[i] - cum[last];
    let da = Math.abs(ang(i) - ang(last));
    if (da > Math.PI) {
      da = Math.PI * 2 - da;
    }
    // 曲がるところは細かく（約 1° ごと）
    if (d >= 20 || d >= 2 && da > 0.02) {
      pick.push(i);
      last = i;
    }
  }
  if (cum[S.length - 1] - cum[last] < 3 && pick.length > 1) {
    pick.pop();
  }
  pick.push(S.length - 1);
  // 複線に沿わせた区間は、ずらした線の上に正確に乗せる
  let onOffset = (x, z) => {
    let best = null;
    for (let sc of prep.sections) {
      for (let k = 0; k < sc.line.length - 1; k++) {
        let A = sc.line[k];
        let B = sc.line[k + 1];
        let vx = B[0] - A[0];
        let vz = B[1] - A[1];
        let l2 = vx * vx + vz * vz || 1;
        let u = Math.max(0, Math.min(1, ((x - A[0]) * vx + (z - A[1]) * vz) / l2));
        let px = A[0] + vx * u;
        let pz = A[1] + vz * u;
        let d = Math.hypot(x - px, z - pz);
        if (d < 0.6 && (!best || d < best.d)) {
          best = {
            x: px,
            z: pz,
            d,
            sc,
            k,
            u
          };
        }
      }
    }
    return best;
  };
  let nodes = pick.map(i => {
    let o = onOffset(S[i].x, S[i].z);
    return {
      x: o ? o.x : S[i].x,
      y: H[i] + NT.rpAboveBed,
      z: o ? o.z : S[i].z,
      s: cum[i]
    };
  });
  // 分岐の手前に足した道床の分（4 m）は RailPoint にしない
  let near = (q, h) => Math.hypot(q.x - h.x, q.z - h.z);
  let sAt = h => {
    let bi = 0;
    let bd = Infinity;
    S.forEach((sm, i) => {
      let d = Math.hypot(sm.x - h.x, sm.z - h.z);
      if (d < bd) {
        bd = d;
        bi = i;
      }
    });
    return cum[bi];
  };
  if (prep.branch[0]) {
    let sj = sAt(prep.branch[0]);
    nodes = [{
      ...nodes[0]
    }, ...nodes.slice(1).filter(q => q.s > sj + 2)];
  }
  if (prep.branch[1]) {
    let sj = sAt(prep.branch[1]);
    nodes = [...nodes.slice(0, -1).filter(q => q.s < sj - 2), {
      ...nodes[nodes.length - 1]
    }];
  }
  // 分岐：端の点を既存の線路の上の点にする（高さも既存の RailPoint に合わせる）
  let br = [prep.branch[0], prep.branch[1]];
  if (br[0]) {
    nodes[0] = {
      x: br[0].x,
      y: br[0].y,
      z: br[0].z,
      junction: br[0]
    };
  }
  if (br[1]) {
    nodes[nodes.length - 1] = {
      x: br[1].x,
      y: br[1].y,
      z: br[1].z,
      junction: br[1]
    };
  }
  let TL = railTiles();
  // タイルの境目で点を足す（両方のタイルに同じ位置の点を置く。ゲームは位置でつなぐ）
  let tileOf = (x, z) => TL.find(T => Math.abs(x - T.ox) <= TILE / 2 && Math.abs(z - T.oz) <= TILE / 2) || null;
  let seq = [];
  for (let i = 0; i < nodes.length; i++) {
    let a = nodes[i];
    a.T = tileOf(a.x, a.z);
    seq.push(a);
    if (i === nodes.length - 1) {
      break;
    }
    let b = nodes[i + 1];
    let Tb = tileOf(b.x, b.z);
    if (a.T && Tb && a.T !== Tb) {
      // 境目との交点
      let t = 1;
      for (let [c0, c1, lim] of [[a.x - a.T.ox, b.x - a.T.ox, TILE / 2], [a.z - a.T.oz, b.z - a.T.oz, TILE / 2]]) {
        for (let L of [lim, -lim]) {
          if ((c0 - L) * (c1 - L) < 0) {
            t = Math.min(t, (L - c0) / (c1 - c0));
          }
        }
      }
      let m = {
        x: a.x + (b.x - a.x) * t,
        y: a.y + (b.y - a.y) * t,
        z: a.z + (b.z - a.z) * t
      };
      seq.push({
        ...m,
        T: a.T,
        edge: true
      }, {
        ...m,
        T: Tb,
        edge: true
      });
    }
  }
  // タイルごとに、つながった並び（run）に分ける
  let runs = [];
  let cur = null;
  for (let q of seq) {
    if (!q.T) {
      cur = null;
      continue;
    }
    if (!cur || cur.T !== q.T) {
      cur = {
        T: q.T,
        pts: []
      };
      runs.push(cur);
    }
    cur.pts.push(q);
  }
  let k = 0;
  let branches = 0;
  let len = 0;
  let texts = new Map();
  let getText = T => texts.has(T.name) ? texts.get(T.name) : T.get();
  for (let r of runs) {
    let T = r.T;
    if (!before.has(T.name)) {
      before.set(T.name, T.get());
    }
    let txt = getText(T);
    let ids = r.pts.map(q => q.junction ? null : `${tag}_${k++}`);
    // 分岐の点：既存の区間の間に入れて、両側と新しい線路につなぐ
    r.pts.forEach((q, i) => {
      if (!q.junction) {
        return;
      }
      let h = q.junction;
      let aId = h.c.ids[h.i];
      let bId = h.c.ids[h.i + 1];
      // 別のタイルの線路（まれ）：ふつうの点にする
      if (h.c.T.name !== T.name) {
        ids[i] = `${tag}_${k++}`;
        return;
      }
      // 延長：既存の端の点をそのまま使い、新しい線路へのリンクを足す（点は書き足さない）
      if (h.cont) {
        let eid = h.c.ids[h.cont.k];
        ids[i] = eid;
        q.existing = true;
        let nxt = i < r.pts.length - 1 ? 1 : -1;
        q.addLinkTo = nxt;
        return;
      }
      let jid;
      if (isNewTrack(aId) && isNewTrack(bId)) {
        jid = `${tag}_j${k++}`;
      } else {
        let mx = 0;
        for (let m of txt.matchAll(/id="train_(\d+)"/g)) {
          mx = Math.max(mx, +m[1]);
        }
        jid = `train_${mx + 1}`;
      }
      ids[i] = jid;
      let relink = (owner, from, to) => {
        txt = txt.replace(new RegExp(`(<track id="${owner}"[^>]*>[\\s\\S]*?)<link id="${from}"\\/>`), `$1<link id="${to}"/>`);
      };
      relink(aId, bId, jid);
      relink(bId, aId, jid);
      q.links = [aId, bId];
      branches++;
    });
    r.pts.forEach((q, i) => {
      if (q.existing) {
        let to = ids[i + q.addLinkTo];
        txt = txt.replace(new RegExp(`(<track id="${ids[i]}"[^>]*>[\\s\\S]*?<links>)`), `$1
				<link id="${to}"/>`);
      }
    });
    let lines = r.pts.map((q, i) => {
      if (q.existing) {
        return null;
      }
      let L = [...(q.links || [])];
      if (i > 0) {
        L.push(ids[i - 1]);
      }
      if (i < r.pts.length - 1) {
        L.push(ids[i + 1]);
      }
      return `		<track id="${ids[i]}">
			<transform 30="${+(q.x - T.ox).toFixed(6)}" 31="${+q.y.toFixed(6)}" 32="${+(q.z - T.oz).toFixed(6)}"/>
			<links>
${L.map(l => `				<link id="${l}"/>`).join(`
`)}
			</links>
		</track>`;
    });
    txt = insertInto(txt, "train_tracks", lines.filter(Boolean));
    // メッシュは RailPoint を Catmull-Rom でなめらかにした線で作る（置き換えた線路と同じ作り。引いた線路は 1 m ごと）
    // 線路メッシュと当たり判定（タイルの座標）
    let smoothStep = parseFloat($("railSmooth").value) || 0;
    let D = smoothStep > 0 ? crDensify(r.pts, Math.min(1, smoothStep)) : r.pts;
    let P = D.map(q => [q.x - T.ox, q.y, q.z - T.oz]);
    for (let i = 0; i < P.length - 1; i++) {
      len += Math.hypot(P[i + 1][0] - P[i][0], P[i + 1][2] - P[i][2]);
    }
    // 隣の線路に沿わせた区間：間（道床の板どうしのすき間）を同じグレーの板で埋める。相手は隣の線路の道筋の上のいちばん近い点
    let P2 = D.map(q => {
      let o = onOffset(q.x, q.z);
      if (!o) {
        return null;
      }
      let R = o.sc.route;
      let bp = null;
      let bd = Infinity;
      for (let k = 0; k < R.length - 1; k++) {
        let a = R[k];
        let b = R[k + 1];
        let vx = b[0] - a[0];
        let vz = b[2] - a[2];
        let l2 = vx * vx + vz * vz || 1;
        let u = Math.max(0, Math.min(1, ((q.x - a[0]) * vx + (q.z - a[2]) * vz) / l2));
        let px = a[0] + vx * u;
        let pz = a[2] + vz * u;
        let d = Math.hypot(q.x - px, q.z - pz);
        if (d < bd) {
          bd = d;
          bp = [px, a[1] + (b[1] - a[1]) * u, pz];
        }
      }
      // 埋めるのは隣り合う複線（1 本目の平行線）だけ
      if (bp && bd > BED_SLAB.half * 2 + 0.05 && bd < prep.gap * 1.25) {
        return [bp[0] - T.ox, bp[1], bp[2] - T.oz];
      } else {
        return null;
      }
    });
    if (P.length >= 2) {
      let ri = runs.filter(x => x.T === T).indexOf(r);
      let g = newTrackMesh(P, {
        fill: P2
      });
      let base = `meshes/sw_rails/${T.name}_${tag}_${ri}`;
      let meshLines = [];
      let physLines = [];
      writeMeshChunks(g.soup, 65520, true).forEach((buf, c) => {
        let f = `${base}_${c}.mesh`;
        state.railFiles.set(f, buf);
        files.push(f);
        meshLines.push(`		<mesh id="${tag}_rail_${ri}_${c}" file_name="${f}">
			<transform/>
		</mesh>`);
      });
      let pf = `${base}.phys`;
      state.railFiles.set(pf, writePhys(g.phys).buf);
      files.push(pf);
      physLines.push(`		<physics_mesh id="${tag}_rail_${ri}_phys" file_name="${pf}">
			<transform/>
		</physics_mesh>`);
      txt = insertInto(insertInto(txt, "meshes", meshLines), "physics_meshes", physLines);
      let m = new THREE.Mesh(geometryFromSoup(g.soup), MATS);
      m.position.set(T.ox, 0, T.oz);
      m.userData = {
        tile: T.name,
        xing: tag,
        railPreview: true
      };
      m.raycast = () => {};
      railMeshGroup.add(m);
    }
    texts.set(T.name, txt);
  }
  for (let [name, txt] of texts) {
    let T = TL.find(q => q.name === name);
    if (T) {
      T.set(txt);
    }
  }
  made.push({
    tile: runs[0] ? runs[0].T.name : "",
    tag
  });
  for (let r of runs.slice(1)) {
    made.push({
      tile: r.T.name,
      tag
    });
  }
  markDirty();
  drawRailTags();
  return {
    made,
    before: [...before],
    files,
    length: len,
    nodes: seq.length,
    branches
  };
}

function undoCrossings(xr) {
  for (let [name, text] of xr.before) {
    let T = railTiles().find(q => q.name === name);
    if (T) {
      T.set(text);
    }
  }
  for (let f of xr.files) {
    state.railFiles.delete(f);
  }
  let tags = new Set(xr.made.map(m => `${m.tile}/${m.tag}`));
  for (let m of [...railMeshGroup.children]) {
    if (m.userData.xing && tags.has(`${m.userData.tile}/${m.userData.xing}`)) {
      m.geometry.dispose();
      railMeshGroup.remove(m);
    }
  }
  drawRailTags();
}
$("railApply").onclick = async () => {
  applyRails();
  await polesAfterEdit();
};
$("railPoles").onchange = () => rebuildPoles().then(r => setStatus(r.sections ? `\u67B6\u7DDA\u67F1\u3092\u7ACB\u3066\u307E\u3057\u305F\uFF08${r.sections} \u304B\u6240\uFF09` : "架線柱を外しました"));
$("railPolesHit").onchange = () => rebuildPoles();
$("railPolesOld").onchange = () => rebuildPoles().then(r => setStatus(r.sections ? `\u67B6\u7DDA\u67F1\u3092\u7ACB\u3066\u307E\u3057\u305F\uFF08${r.sections} \u304B\u6240\uFF09` : "架線柱を外しました"));
// ---- 線路を引く（鉄道モードの中で点を打つ。道路の点の仕組みを使い、点は道路とは別に持つ）----
state.railDraw = false;
function setRailDraw(on) {
  if (!!state.railDraw == !!on) {
    return;
  }
  // 道路の点と線路の点を入れ替える
  let keep = {
    pts: state.roadPoints,
    sel: state.roadSel
  };
  state.roadPoints = (on ? state.trackPts : state.roadPtsStash) || [];
  state.roadSel = -1;
  if (on) {
    state.roadPtsStash = keep.pts;
  } else {
    state.trackPts = keep.pts;
  }
  state.railDraw = !!on;
  $("railDrawPane").hidden = !on;
  $("railDraw").textContent = on ? "✋ 線路を引くのをやめる" : "✏ 線路を引く";
  $("railDraw").classList.toggle("primary", !on);
  roadGroup.visible = drawing();
  railCursor.visible = false;
  snapGhost.visible = false;
  chainCache = null;
  if (state.mode === "rail") {
    $("help").innerHTML = on ? HELP.railDraw : HELP.rail;
    $("modeBadge").textContent = on ? "鉄道モード：地形をクリックして線路の点を打つ" : "鉄道モード：「線路を引く」か、既存の線路の置き換え";
  }
  if (on && state.terrain) {
    ensureTerrainSoup().then(() => updateRoadPreview()).catch(e => setStatus(e.message));
  } else {
    updateRoadPreview();
  }
  if (on) {
    setStatus("線路を引きます：地形をクリックして点を打ち、「線路を生成」（Enter）で道床・線路メッシュ・RailPoint をまとめて作ります");
  }
}
$("railDraw").onclick = () => {
  if (state.mode !== "rail") {
    setMode("rail");
  }
  if (state.platDraw) {
    setPlatDraw(false);
  }
  setRailDraw(!state.railDraw);
};
$("railBuild").onclick = () => generateRoad();
$("railUndoPt").onclick = removeRoadPoint;
$("railClearPts").onclick = clearRoadPoints;
$("railUndoTrack").onclick = () => undoRoad();
for (let n of ["railBedW", "railGrade", "railSmoothH", "railSlope", "railMaxDay", "railElev", "railPier", "railHeightMode"]) {
  $(n).addEventListener("change", () => updateRoadPreview());
}
$("rGatchGap").addEventListener("change", () => {
  chainCache = null;
});
// ---------------------------------------------------------------------------
//   線路の近くの点は、線路の中心から「端までの距離＋幅/2」の線に吸着し、高さはレール面＋ホームの高さ
// プラットホーム：点を並べて、線路の横にホームを置く（簡単な箱のモデル：上面はコンクリ、線路側に白線と黄色の点字ブロック、側面）
// ---------------------------------------------------------------------------
// 既存の線路（鎖）は描くたびに作らない（線路を足したり置き換えたりしたら作り直す）
state.platDraw = false;
state.platPts = [];
state.platHist = [];
state.platforms = [];
const platGroup = new THREE.Group();
platGroup.visible = false;
root.add(platGroup);
function setPlatDraw(on) {
  if (!!state.platDraw != !!on) {
    if (on && state.railDraw) {
      setRailDraw(false);
    }
    state.platDraw = !!on;
    closePlatMenu();
    $("platPane").hidden = !on;
    $("platDraw").textContent = on ? "✋ ホームを置くのをやめる" : "🚉 プラットホームを置く";
    $("platDraw").classList.toggle("primary", on);
    platGroup.visible = on;
    railCursor.visible = false;
    snapGhost.visible = false;
    chainCache = null;
    if (state.mode === "rail") {
      $("help").innerHTML = on ? HELP.plat : HELP.rail;
      $("modeBadge").textContent = on ? "鉄道モード：線路の横をクリックしてホームの点を打つ" : "鉄道モード：「線路を引く」か、既存の線路の置き換え";
    }
    if (on && state.terrain) {
      ensureTerrainSoup().then(drawPlat).catch(e => setStatus(e.message));
    } else {
      drawPlat();
    }
    if (on) {
      setStatus("ホームを置きます：線路の横をクリックして点を並べ、「ホームを設置」（Enter）で置きます");
    }
  }
}
$("platDraw").onclick = () => {
  if (state.mode !== "rail") {
    setMode("rail");
  }
  setPlatDraw(!state.platDraw);
};
$("platBuild").onclick = () => buildPlatform();
$("platUndoPt").onclick = () => removePlatPoint();
$("platClear").onclick = () => clearPlatPoints();
$("platUndo").onclick = () => undoPlatform();
for (let n of ["platW", "platH", "platEdge", "platCarLen"]) {
  $(n).addEventListener("change", () => {
    for (let q of state.platPts) {
      if (q.snap) {
        Object.assign(q, platSnapAt(q.raw) || {});
      }
    }
    drawPlat();
  });
}

function chainTopOff(n) {
  if (n.ids.some(isNewTrack)) {
    return SG.top + NEWTRACK.meshDy;
  }
  let t = stripRailMeshes(n.T.get());
  if (t.raise) {
    return SG.top + t.meshDy;
  } else {
    return RAIL.top;
  }
}

//   内側 a²/(8R)、外側 (Lc²−a²)/(8R)。少し余裕をみて 1.25 倍、最大 1.2 m
// カーブでのはみ出し：車両（長さ Lc、台車の間 a≒0.7Lc）がカーブで内側は車体の中ほど、外側は前後の端がはみ出す
function curveExtra(C, k, dx, dz) {
  let Lc = Math.max(0, +($("platCarLen") ? $("platCarLen").value : 22) || 0);
  if (!Lc || C.length < 3) {
    return 0;
  }
  let at = j => C[Math.max(0, Math.min(C.length - 1, j))];
  // 線路の端の点は、ひとつ内側の点の曲がりで見る（端だけ 0 になってホームが折れないように）
  k = Math.max(1, Math.min(C.length - 2, k));
  let j0 = k;
  let j1 = k;
  let s = 0;
  while (j0 > 0 && s < 10) {
    s += Math.hypot(at(j0)[0] - at(j0 - 1)[0], at(j0)[2] - at(j0 - 1)[2]);
    j0--;
  }
  for (s = 0; j1 < C.length - 1 && s < 10;) {
    s += Math.hypot(at(j1 + 1)[0] - at(j1)[0], at(j1 + 1)[2] - at(j1)[2]);
    j1++;
  }
  if (j0 === k || j1 === k) {
    return 0;
  }
  let A = at(j0);
  let B = at(k);
  let Cc = at(j1);
  let ax = A[0] - B[0];
  let az = A[2] - B[2];
  let cx = Cc[0] - B[0];
  let cz = Cc[2] - B[2];
  let d = (ax * cz - az * cx) * 2;
  if (Math.abs(d) < 0.000001) {
    return 0;
  }
  let a2 = ax * ax + az * az;
  let c2 = cx * cx + cz * cz;
  let ux = (cz * a2 - az * c2) / d;
  let uz = (ax * c2 - cx * a2) / d;
  let R = Math.hypot(ux, uz);
  if (R > 3000) {
    return 0;
  }
  let inner = ux * dx + uz * dz > 0;
  let a = Lc * 0.7;
  return Math.min(1.2, (inner ? a * a : Lc * Lc - a * a) * 1.25 / (R * 8));
}

function platSnapAt(p) {
  if (!p) {
    return null;
  }
  let chs = cachedChains();
  if (!chs.length) {
    return null;
  }
  let h = nearestOnChains(chs, p.x, p.z);
  if (!h) {
    return null;
  }
  let W = Math.max(1.5, +$("platW").value || 3.3);
  let d0 = Math.max(1.2, +$("platEdge").value || 1.7) + W / 2;
  if (h.d > d0 + 4 || h.d < 1) {
    return null;
  }
  let P = h.c.P;
  let n0 = chainNormal(P, h.i);
  let n1 = chainNormal(P, h.i + 1);
  let nx = n0[0] + (n1[0] - n0[0]) * h.u;
  let nz = n0[1] + (n1[1] - n0[1]) * h.u;
  let top = h.y + chainTopOff(h.c) + (+$("platH").value || 1.1);
  let ex = curveExtra(P, h.u < 0.5 ? h.i : h.i + 1, nx * h.side, nz * h.side);
  let dd = d0 + ex;
  return {
    x: h.x + nx * h.side * dd,
    z: h.z + nz * h.side * dd,
    top,
    ex,
    snap: {
      c: h.c,
      i: h.i,
      u: h.u,
      side: h.side,
      d0
    },
    raw: {
      x: p.x,
      z: p.z
    }
  };
}

function updatePlatCursor(p) {
  disposeChildren(railCursor);
  snapGhost.visible = false;
  canvas.style.cursor = "";
  let sn = platSnapAt(p);
  if (!sn) {
    railCursor.visible = false;
    return;
  }
  let {
    c,
    side,
    d0
  } = sn.snap;
  let P = c.P;
  let L = [];
  let cum = [0];
  for (let i = 1; i < P.length; i++) {
    cum.push(cum[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][2] - P[i - 1][2]));
  }
  let s0 = cum[sn.snap.i] + (cum[sn.snap.i + 1] - cum[sn.snap.i]) * sn.snap.u;
  for (let i = 0; i < P.length; i++) {
    if (Math.abs(cum[i] - s0) > 80) {
      continue;
    }
    let nn = chainNormal(P, i);
    let dd = d0 + curveExtra(P, i, nn[0] * side, nn[1] * side);
    L.push(P[i][0] + nn[0] * side * dd, sn.top + 0.05, P[i][2] + nn[1] * side * dd);
  }
  if (L.length >= 6) {
    let g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(L, 3));
    let ln = new THREE.Line(g, MAT_GRID_ON);
    ln.renderOrder = 9;
    railCursor.add(ln);
  }
  railCursor.visible = true;
  snapGhost.material.color.set(16754253);
  snapGhost.scale.setScalar(Math.max(1.5, camera.position.distanceTo(controls.target) / 60));
  snapGhost.position.set(sn.x, sn.top + 0.2, sn.z);
  snapGhost.visible = true;
  canvas.style.cursor = "copy";
  $("coords").textContent = `\u{1F689} \u7DDA\u8DEF\u306E\u6A2A\u306B\u5438\u7740\uFF08\u30DB\u30FC\u30E0\u306E\u4E2D\u5FC3\u306F\u7DDA\u8DEF\u306E\u4E2D\u5FC3\u304B\u3089 ${(d0 + (sn.ex || 0)).toFixed(2)} m${sn.ex > 0.01 ? `\uFF08\u30AB\u30FC\u30D6\u306E\u305F\u3081 +${sn.ex.toFixed(2)} m\uFF09` : ""}\u30FB\u4E0A\u9762 ${sn.top.toFixed(2)} m\uFF09`;
}

function addPlatPoint(p) {
  if (!p) {
    return;
  }
  let P = state.platPts;
  let last = P[P.length - 1];
  // 前の点が線路の横に吸着していれば、次の点は遠くても線路のつながりに沿って自動で吸着（間も線路に沿わせる）
  if (last && last.snap) {
    let r = platFollowTo(last, p);
    if (r) {
      for (let q of r.mid) {
        P.push(q);
      }
      P.push(r.end);
      drawPlat();
      setStatus(`\u7DDA\u8DEF\u306B\u6CBF\u3063\u3066 ${r.length.toFixed(0)} m \u81EA\u52D5\u3067\u5438\u7740\u3057\u307E\u3057\u305F`);
      return;
    }
  }
  let sn = platSnapAt(p);
  if (sn) {
    P.push(sn);
  } else {
    let H = +$("platH").value || 1.1;
    let top = P.length ? P[P.length - 1].top : p.y + H;
    P.push({
      x: p.x,
      z: p.z,
      top,
      raw: {
        x: p.x,
        z: p.z
      }
    });
  }
  drawPlat();
}

function removePlatPoint() {
  let q = state.platPts.pop();
  if (q && q.autoEnd) {
    state.platPts = state.platPts.filter(x => x.auto !== q.autoEnd);
  }
  drawPlat();
}

// ホームの点：前の吸着点 last から、クリック p のそばの線路まで、線路の道筋を同じ側・同じ距離でずらした点
function platFollowTo(last, p) {
  let chs = cachedChains();
  if (!chs.length) {
    return null;
  }
  let ha = nearestOnChains(chs, last.x, last.z);
  let hb = nearestOnChains(chs, p.x, p.z);
  if (!ha || !hb || hb.d > 80) {
    return null;
  }
  let route = routeOnTracks(chs, ha, hb);
  if (!route || route.length < 2) {
    return null;
  }
  let side = Math.sign((route[1][0] - route[0][0]) * (last.z - route[0][2]) - (route[1][2] - route[0][2]) * (last.x - route[0][0])) || 1;
  let d0 = last.snap.d0;
  let off0 = shiftLine(route, side * d0);
  let dTop = last.top - ha.y;
  let grp = Date.now();
  // カーブのところは、はみ出す分だけさらに離す
  let off = off0.map((q, i) => {
    let dx = q[0] - route[i][0];
    let dz = q[2] - route[i][2];
    let l = Math.hypot(dx, dz) || 1;
    let ex = curveExtra(route, i, dx / l, dz / l);
    return [q[0] + dx / l * ex, q[1], q[2] + dz / l * ex];
  });
  let mid = [];
  for (let i = 1; i < route.length - 1; i++) {
    mid.push({
      x: off[i][0],
      z: off[i][2],
      top: route[i][1] + dTop,
      auto: grp
    });
  }
  let e = off[off.length - 1];
  // 終点は線路の横の吸着点として持つ（次の点からも続けて沿わせられるように）
  let end = {
    x: e[0],
    z: e[2],
    top: route[route.length - 1][1] + dTop,
    snap: {
      c: hb.c,
      i: hb.i,
      u: hb.u,
      side: Math.sign(hb.dx * (e[2] - hb.z) - hb.dz * (e[0] - hb.x)) || hb.side,
      d0
    },
    raw: {
      x: p.x,
      z: p.z
    },
    autoEnd: grp
  };
  let len = 0;
  for (let i = 1; i < route.length; i++) {
    len += Math.hypot(route[i][0] - route[i - 1][0], route[i][2] - route[i - 1][2]);
  }
  return {
    mid,
    end,
    length: len
  };
}

function clearPlatPoints() {
  state.platPts = [];
  drawPlat();
}

// 点の並び → 中心線（同じ線路・同じ側に吸着した点どうしの間には、線路の頂点をずらした点を足して、カーブに沿わせる）
function platLine() {
  let P = state.platPts;
  let out = [];
  for (let i = 0; i < P.length; i++) {
    let q = P[i];
    let pv = i > 0 ? P[i - 1] : null;
    if (pv && pv.snap && q.snap && pv.snap.c === q.snap.c && pv.snap.side === q.snap.side) {
      let a = pv.snap.i + pv.snap.u;
      let b = q.snap.i + q.snap.u;
      let C = q.snap.c.P;
      let ks = [];
      if (a < b) {
        for (let k = Math.floor(a) + 1; k < b; k++) {
          if (k > a) {
            ks.push(k);
          }
        }
      } else {
        for (let k = Math.ceil(a) - 1; k > b; k--) {
          if (k < a) {
            ks.push(k);
          }
        }
      }
      for (let k of ks) {
        let nn = chainNormal(C, k);
        let u = (k - a) / (b - a);
        let dd = q.snap.d0 + curveExtra(C, k, nn[0] * q.snap.side, nn[1] * q.snap.side);
        out.push({
          x: C[k][0] + nn[0] * q.snap.side * dd,
          z: C[k][2] + nn[1] * q.snap.side * dd,
          top: pv.top + (q.top - pv.top) * u
        });
      }
    }
    out.push({
      x: q.x,
      z: q.z,
      top: q.top
    });
  }
  return out.filter((q, i, a) => i === 0 || Math.hypot(q.x - a[i - 1].x, q.z - a[i - 1].z) > 0.05);
}

// 記録はあるのにタイルにホームのメッシュが無い（バックアップに戻した・線路を取り消した など）ものは記録から外す
function prunePlatforms() {
  let TL = railTiles();
  let txt = new Map(TL.map(t => [t.name, t.get()]));
  let gone = state.platforms.filter(pl => {
    let t = txt.get(pl.tile);
    return t !== undefined && !t.includes(`id="${pl.tag}_plat`);
  });
  // タイルに無いホームの見た目（プレビュー）も消す
  for (let m of [...railMeshGroup.children]) {
    if (typeof m.userData.plat != "string") {
      continue;
    }
    let [tile, tag] = m.userData.plat.split("/");
    let t = txt.get(tile);
    if (t !== undefined && !t.includes(`id="${tag}_plat`)) {
      m.geometry.dispose();
      railMeshGroup.remove(m);
    }
  }
  if (!gone.length) {
    return 0;
  }
  state.platforms = state.platforms.filter(pl => !gone.includes(pl));
  for (let tile of new Set(gone.map(q => q.tile))) {
    writePlatformsJson(tile);
  }
  return gone.length;
}

function drawPlat() {
  disposeChildren(platGroup);
  prunePlatforms();
  let P = state.platPts;
  let L = platLine();
  P.forEach(q => {
    let m = new THREE.Mesh(new THREE.SphereGeometry(Math.max(0.6, camera.position.distanceTo(controls.target) / 120), 12, 8), MAT_PT);
    m.position.set(q.x, q.top + 0.3, q.z);
    m.renderOrder = 10;
    platGroup.add(m);
  });
  if (L.length >= 2) {
    let W = Math.max(1.5, +$("platW").value || 3.3) / 2;
    let side = sg => L.map((q, k) => {
      let a = L[Math.max(0, k - 1)];
      let b = L[Math.min(L.length - 1, k + 1)];
      let l = Math.hypot(b.x - a.x, b.z - a.z) || 1;
      return [q.x - (b.z - a.z) / l * W * sg, q.top + 0.05, q.z + (b.x - a.x) / l * W * sg];
    });
    let ring = [...side(1), ...side(-1).reverse()];
    ring.push(ring[0]);
    let g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(ring.flat(), 3));
    let ln = new THREE.Line(g, lineMat(16754253));
    ln.renderOrder = 9;
    platGroup.add(ln);
  }
  // 置いたホームの、線路と反対側の縁に「＋」（10 m ごと）
  state.platforms.forEach((pl, pi) => {
    let side = pl.trackSide ? -pl.trackSide : 1;
    if (pl.pair && state.platforms.some(q => q.tag === pl.pair && q.tile === pl.tile)) {
      // 島式（背中合わせ）：継ぎ目に水色の「＋」を片方のホームからだけ出す（ホームの上の部品だけ置ける）
      if (+pl.tag.slice(3) > +pl.pair.slice(3)) {
        return;
      }
      let E = platEdgePath(pl.L, side * pl.W / 2, 0, 1000000000);
      for (let s = 2; s < E.total - 1; s += 10) {
        let q = E.at(s);
        let sp = labelSprite("＋", 8376831);
        sp.position.set(q[0], q[1] + 0.4, q[2]);
        sp.userData.plus = {
          pi,
          s,
          seam: true
        };
        platGroup.add(sp);
      }
      return;
    }
    let E = platEdgePath(pl.L, side * (pl.W / 2 - 0.3), 0, 1000000000);
    for (let s = 2; s < E.total - 1; s += 10) {
      let q = E.at(s);
      let sp = labelSprite("＋", 16754253);
      sp.position.set(q[0], q[1] + 0.4, q[2]);
      sp.userData.plus = {
        pi,
        s
      };
      platGroup.add(sp);
    }
  });
  // 端の「＋」（赤）：ホームの延長・端のフェンス・先をすぼめる
  state.platforms.forEach((pl, pi) => {
    if (!!platTileOf(pl) && !(pl.L.length < 2)) {
      for (let end of [0, 1]) {
        let L = pl.L;
        let q = end ? L[L.length - 1] : L[0];
        let p = end ? L[L.length - 2] : L[1];
        let l = Math.hypot(q[0] - p[0], q[2] - p[2]) || 1;
        let sp = labelSprite("＋", 16739179);
        sp.position.set(q[0] + (q[0] - p[0]) / l * 1.2, q[1] + 0.5, q[2] + (q[2] - p[2]) / l * 1.2);
        sp.userData.plus = {
          pi,
          end
        };
        platGroup.add(sp);
      }
    }
  });
  // 高架駅舎・階段の「＋」（紫）：駅舎の屋根の上と、階段の上がり口。押すと、駅舎の大きさ・地上への階段・階段を足すメニュー
  state.platforms.forEach((pl, pi) => {
    if (platTileOf(pl)) {
      for (let pt of pl.parts || []) {
        let q = null;
        if (pt.kind === "concourse") {
          q = frameAt(pl.L, pl.W / 2, platBack(pl), pt.s).P(pt.len / 2, (pt.z0 + pt.z1) / 2, pt.hb + 4.4);
        } else if (pt.kind === "stairs") {
          q = frameAt(pl.L, pl.W / 2, platBack(pl), pt.s).P(-(pt.dir || 1) * 1, pt.zc, pt.hb + 3.2);
        }
        if (!q) {
          continue;
        }
        let sp = labelSprite("＋", 11832575);
        sp.position.set(q[0], q[1], q[2]);
        sp.userData.plus = {
          pi,
          s: pt.s,
          conc: true
        };
        platGroup.add(sp);
      }
    }
  });
  let len = 0;
  for (let i = 1; i < L.length; i++) {
    len += Math.hypot(L[i].x - L[i - 1].x, L[i].z - L[i - 1].z);
  }
  $("platInfo").textContent = `\u70B9: ${P.length}\u3000\u9577\u3055: ${len.toFixed(0)} m${P.length < 2 ? "（2点以上でホームになります）" : ""}${P.some(q => q.snap) ? "" : P.length ? `
\u7DDA\u8DEF\u306B\u5438\u7740\u3057\u3066\u3044\u306A\u3044\u70B9\u3060\u3051\u3067\u3059\uFF08\u9AD8\u3055\u306F\u5730\u9762\uFF0B\u30DB\u30FC\u30E0\u306E\u9AD8\u3055\uFF09` : ""}`;
  $("platUndo").disabled = !state.platHist.length;
}

//   記録：{ tag, tile, L:[[x,上面,z]]（世界）, W（幅）, trackSide（線路側：中心線の左を +1、0 は両側）, parts:[{kind,s…}] }
// ホームは「記録（state.platforms）→ メッシュ」で作り直す：本体と部品を 1 つのメッシュ・当たり判定にまとめる（id：swp<n>_plat_<k>／_plat_phys）
const platBack = pl => pl.trackSide ? -pl.trackSide : 1;
// 線路と反対側
function platGeom(pl) {
  beginLights();
  try {
    let g = platGeom0(pl);
    g.lights = endLights();
    return g;
  } catch (e) {
    endLights();
    throw e;
  }
}

function platGeom0(pl) {
  let T0 = state.terrain;
  let gh = (x, z) => T0 && T0.idx ? T0.idx.height(x, z, null) : null;
  let g = platformMesh(pl.L, {
    width: pl.W,
    trackSide: pl.trackSide,
    ground: gh
  });
  let S = [g.soup];
  let B = [g.phys];
  let boxes = g.boxes;
  let parts = Array.isArray(pl.parts) ? pl.parts : [];
  let back = platBack(pl);
  let W2 = pl.W / 2;
  // 駅舎・入口のところはフェンスを切る
  let gaps = [];
  for (let pt of parts) {
    let r = null;
    if (pt.kind === "house") {
      r = stationHouseMesh(pl.L, W2, back, pt.s, {
        ground: gh
      });
    } else if (pt.kind === "entrance") {
      r = entranceMesh(pl.L, W2, back, pt.s, {
        ground: gh
      });
    } else if (pt.kind === "ekibiru") {
      r = ekibiruMesh(pl.L, W2, back, pt.s, {
        ground: gh
      });
    }
    if (r) {
      S.push(r.soup);
      B.push(r.phys);
      boxes += r.boxes;
      gaps.push(r.range);
    }
  }
  // ホームの上の部品（ベンチ・照明・待合室・屋根・こ線橋）：置ける範囲は今の幅から決める（広げたら追従）
  let pairPl = pl.pair && state.platforms.find(q => q.tag === pl.pair && q.tile === pl.tile);
  let band = seam => {
    let pw = pairPl ? pairPl.W : pl.W;
    if (seam) {
      return {
        seam: true,
        z0: -(pl.W - 1.3),
        z1: pw - 1.3,
        r0: -(pl.W - 0.15),
        r1: pw - 0.15
      };
    } else {
      return {
        seam: false,
        z0: -(pl.W - 1.3),
        z1: -0.2,
        r0: -(pl.W - 0.15),
        r1: 0.4
      };
    }
  };
  // 端の処理：すぼめた部分・端のフェンス
  for (let pt of parts) {
    let r = null;
    if (pt.kind === "taper" && pt.E && pt.K) {
      r = taperMesh(pt.E, pt.K, {
        ground: gh
      });
    } else if (pt.kind === "endFence") {
      let L = pl.L;
      let q = pt.end ? L[L.length - 1] : L[0];
      let p = pt.end ? L[L.length - 2] : L[1];
      let l = Math.hypot(q[0] - p[0], q[2] - p[2]) || 1;
      let nx = -(q[2] - p[2]) / l;
      let nz = (q[0] - p[0]) / l;
      let w = W2 - 0.15;
      let tin = (pt.end ? -1 : 1) * 0.15;
      let E = [q[0] + (q[0] - p[0]) / l * -Math.abs(tin) * (pt.end ? 1 : -1) * -1, q[1], q[2]];
      let bx = q[0] - (q[0] - p[0]) / l * 0.15;
      let bz = q[2] - (q[2] - p[2]) / l * 0.15;
      r = endFenceMesh([bx + nx * w, q[1], bz + nz * w], [bx - nx * w, q[1], bz - nz * w]);
    }
    if (r) {
      S.push(r.soup);
      B.push(r.phys);
      boxes += r.boxes;
    }
  }
  // 屋根を突き抜ける階段室・こ線橋・高架駅舎（どのホームのものでも）
  let cuts = null;
  for (let pt of parts) {
    let r = null;
    let b = band(!!pt.seam && !!pairPl);
    if (pt.kind === "bench") {
      r = benchMesh(pl.L, W2, back, pt.s, b);
    } else if (pt.kind === "lamp") {
      r = lampMesh(pl.L, W2, back, pt.s, b);
    } else if (pt.kind === "waiting") {
      r = waitingMesh(pl.L, W2, back, pt.s, b);
    } else if (pt.kind === "roof") {
      r = roofMesh(pl.L, W2, back, pt.s0, pt.s1, b, {
        h: pt.h,
        over: pt.over,
        cuts: cuts ||= platObstacles()
      });
    } else if (pt.kind === "bridge") {
      r = bridgeMesh(pl.L, W2, back, pt.s, pt);
    } else if (PROPS.includes(pt.kind)) {
      r = propMesh(pt.kind, pl.L, W2, back, pt.s, b);
    } else if (pt.kind === "stairs") {
      r = stairsMesh(pl.L, W2, back, pt.s, pt);
    } else if (pt.kind === "concourse") {
      r = concourseMesh(pl.L, W2, back, pt.s, pt, {
        ground: gh,
        openings: concOpenings(pl, pt),
        clear: colClear()
      });
    }
    if (r) {
      S.push(r.soup);
      B.push(r.phys);
      boxes += r.boxes;
    }
  }
  for (let pt of parts) {
    if (pt.kind === "sign") {
      let r = pl.st ? nameSignMesh(pl.L, W2, back, pt.s, pl.st) : stationSignMesh(pl.L, W2, back, pt.s);
      S.push(r.soup);
      B.push(r.phys);
      boxes += r.boxes;
    } else if (pt.kind === "fence") {
      // フェンスの範囲から、駅舎・入口の範囲を抜く
      let segs = [[pt.s0 ?? 0, Math.min(pt.s1 ?? 1000000000, 1000000)]];
      for (let [a, b] of gaps) {
        segs = segs.flatMap(([x, y]) => b <= x || a >= y ? [[x, y]] : [[x, a], [b, y]].filter(([p, q]) => q - p > 0.3));
      }
      for (let [x, y] of segs) {
        let r = fenceMesh(pl.L, W2, back, x, y);
        S.push(r.soup);
        B.push(r.phys);
        boxes += r.boxes;
      }
    }
  }
  let cat = A => ({
    pos: Float32Array.from(A.flatMap(q => Array.from(q.pos))),
    col: Uint8Array.from(A.flatMap(q => Array.from(q.col))),
    nor: Float32Array.from(A.flatMap(q => Array.from(q.nor)))
  });
  // 駅名を付けたホーム：乗車位置の線、駅舎と高架駅舎の駅名板
  if (pl.st) {
    if (pl.W > 2.6) {
      S.push(boardMarks(pl.L, W2, back).soup);
    }
    let B0 = {
      pos: [],
      col: [],
      nor: []
    };
    let col = pl.st.color || [34, 70, 140];
    let text = pl.st.name + "駅";
    for (let pt of parts) {
      if (pt.kind === "concourse") {
        let F = frameAt(pl.L, W2, back, pt.s);
        let y = pt.hb + 3.4 + 0.95;
        for (let [z, k] of [[pt.z0 - 0.82, -1], [pt.z1 + 0.82, 1]]) {
          nameBoard(B0, F.P(pt.len / 2, z, y), [F.o[0] * k, 0, F.o[1] * k], Math.min(pt.len * 0.8, 2.2 + pl.st.name.length * 1.5), 1.25, text);
        }
        // ホームの端から見える側（線路の向き）にも
        for (let [x, k] of [[-0.82, -1], [pt.len + 0.82, 1]]) {
          nameBoard(B0, F.P(x, (pt.z0 + pt.z1) / 2, y), [F.d[0] * k, 0, F.d[1] * k], Math.min((pt.z1 - pt.z0) * 0.8, 2.2 + pl.st.name.length * 1.5), 1.25, text);
        }
      } else if (pt.kind === "house") {
        let F = frameAt(pl.L, W2, back, pt.s);
        nameBoard(B0, F.P(0, 5.72, 3.55), [F.o[0], 0, F.o[1]], 4.6, 0.85, text);
      }
    }
    if (B0.pos.length) {
      S.push(B0);
    }
  }
  // 同じ平面で色ちがいの面が重なるところ（ちらつき）は、あとから足した面を少し手前へ
  let soup = cat(S);
  deflicker(soup);
  return {
    soup,
    phys: cat(B),
    boxes
  };
}

// 駅名を、同じ駅（80 m 以内）のホームぜんぶに付ける。隣の駅の左右は、ホームの点の並びに合わせて入れかえる
function setStation(pi, st) {
  let p0 = state.platforms[pi];
  let dir = q => {
    let a = q.L[0];
    let b = q.L[q.L.length - 1];
    return [b[0] - a[0], b[2] - a[2]];
  };
  let d0 = dir(p0);
  let mid = p0.L[Math.floor(p0.L.length / 2)];
  let n = 0;
  for (let q of state.platforms) {
    if (q === p0 || q.tile === p0.tile && platDist(q, mid) < 80) {
      let d = dir(q);
      let flip = d[0] * d0[0] + d[1] * d0[1] < 0;
      q.st = {
        ...st,
        prev: flip ? st.next : st.prev,
        next: flip ? st.prev : st.next
      };
      writePlatform(q);
      n++;
    }
  }
  return n;
}

// 駅の出口の足もと（地面に下りた所）：[{ name, p:[x, y, z], d:線路の向き, o:外向き }]
function stationExits() {
  let out = [];
  for (let q of state.platforms) {
    for (let pt of q.parts || []) {
      if (pt.kind !== "concourse" && pt.kind !== "house" && pt.kind !== "entrance") {
        continue;
      }
      let F = frameAt(q.L, q.W / 2, platBack(q), pt.s);
      let put = (x, z, y, k) => out.push({
        name: q.st ? q.st.name : "",
        tag: q.tag,
        kind: pt.kind,
        p: F.P(x, z, y),
        d: F.d,
        o: [F.o[0] * k, F.o[1] * k]
      });
      if (pt.kind === "concourse") {
        for (let e of pt.exits || []) {
          let k = e.end === "z0" ? -1 : 1;
          put(2.6 + Math.max(1, Math.ceil(e.drop / 0.18)) * 0.3, (e.end === "z0" ? pt.z0 : pt.z1) + k * 1.3, pt.hb - e.drop, k);
        }
      } else {
        put(0, pt.kind === "house" ? 7.5 : 2.5, -1.2, 1);
      }
    }
  }
  return out;
}

// 屋根を突き抜けるもの（階段室・こ線橋・高架駅舎）を、全部のホームから集める（世界座標）
function platObstacles() {
  let out = [];
  for (let q of state.platforms) {
    for (let pt of q.parts || []) {
      if (pt.kind === "stairs" || pt.kind === "bridge" || pt.kind === "concourse") {
        try {
          out.push(...partObstacles(q.L, q.W / 2, platBack(q), pt));
        } catch (e) {
          console.error(e);
        }
      }
    }
  }
  return out;
}

// 屋根のあるホーム（except 以外）を作り直す：ほかのホームの階段・こ線橋・駅舎が変わると、屋根の切り抜きも変わるため
function refreshRoofs(except = []) {
  let n = 0;
  for (let q of state.platforms) {
    if (!except.includes(q) && (q.parts || []).some(x => x.kind === "roof") && platTileOf(q)) {
      writePlatform(q);
      n++;
    }
  }
  return n;
}

// 柱を立ててよいか（線路の中心から 2.4 m 以内と、ほかのホームの上は不可）
function colClear() {
  let chs = null;
  try {
    chs = cachedChains();
  } catch {
    chs = [];
  }
  let plats = state.platforms.map(q => ({
    L: q.L,
    hw: q.W / 2 + 0.35
  }));
  let dSeg = (x, z, a, b) => {
    let ex = b[0] - a[0];
    let ez = b[2] - a[2];
    let l2 = ex * ex + ez * ez || 1;
    let u = Math.max(0, Math.min(1, ((x - a[0]) * ex + (z - a[2]) * ez) / l2));
    return Math.hypot(x - a[0] - ex * u, z - a[2] - ez * u);
  };
  return (x, z) => {
    if (chs.length) {
      let h = nearestOnChains(chs, x, z);
      if (h && h.d < 2.4) {
        return false;
      }
    }
    for (let q of plats) {
      for (let i = 0; i < q.L.length - 1; i++) {
        if (dSeg(x, z, q.L[i], q.L[i + 1]) < q.hw) {
          return false;
        }
      }
    }
    return true;
  };
}

const platTilesAll = pl => [...new Set([pl.tile, ...state.platforms.map(q => q.tile)])];
const platTileOf = pl => railTiles().find(q => q.name === pl.tile);
function platPreview(pl) {
  for (let m of [...railMeshGroup.children]) {
    if (m.userData.plat === `${pl.tile}/${pl.tag}`) {
      m.geometry.dispose();
      railMeshGroup.remove(m);
    }
  }
  let m = new THREE.Mesh(geometryFromSoup(platGeom(pl).soup), MATS);
  m.userData = {
    tile: pl.tile,
    plat: `${pl.tile}/${pl.tag}`,
    railPreview: true
  };
  m.raycast = () => {};
  railMeshGroup.add(m);
  // 読み込んだ ROM のメッシュ（古い形）は隠す
  for (let o of tileGroup.children) {
    if (typeof o.userData.id == "string" && o.userData.id.startsWith(pl.tag + "_")) {
      o.visible = false;
    }
  }
}

// 「Lights」スイッチ（ホームの最初の柱）で全部まとめて点け消しできる（まとめのロジックは 8 個ずつの木）
// 駅の照明：蛍光灯（lights_tube）・室内灯（lights_omni）と、1 つずつのライトロジック（いつも点灯）。
function stationLightXml(tag, L, ox, oz) {
  let out = {
    lights_tube: [],
    lights_omni: [],
    light_logic_nodes: [],
    hangar_door_logic_nodes: [],
    interactables: []
  };
  if (!L || !L.list || !L.list.length) {
    return out;
  }
  let f = v => +(+v).toFixed(4);
  let pos = p => `<transform 30="${f(p[0] - ox)}" 31="${f(p[1])}" 32="${f(p[2] - oz)}"/>`;
  let logicIds = [];
  L.list.forEach((q, k) => {
    let id = `${tag}_lt${k}`;
    if (q.kind === "tube") {
      let m = new THREE.Matrix4().makeBasis(new THREE.Vector3(q.d[0], 0, q.d[1]), new THREE.Vector3(0, 1, 0), new THREE.Vector3(-q.d[1], 0, q.d[0]));
      m.setPosition(q.p[0] - ox, q.p[1], q.p[2] - oz);
      out.lights_tube.push(`		<light id="${id}" length="${f(q.len || 1.2)}" radius="${f(q.radius || 5)}">
			${elementsToTransformXml([...m.elements])}
			<color x="2.2" y="2.2" z="2"/>
		</light>`);
    } else {
      let c = q.color || [6, 6, 5.5];
      out.lights_omni.push(`		<light id="${id}" radius="${f(q.radius || 4)}" is_render_halo="true">
			${pos(q.p)}
			<color x="${c[0]}" y="${c[1]}" z="${c[2]}"/>
		</light>`);
    }
    out.light_logic_nodes.push(`		<logic id="${tag}_ll${k}" target="${id}" is_on="true" flash_on_duration="30" flash_off_duration="30">
			${pos(q.p)}
		</logic>`);
    logicIds.push(`${tag}_ll${k}`);
  });
  // まとめのロジック（8 個ずつ、足りなければ段を重ねる）
  let sw = L.sw || {
    p: L.list[0].p,
    d: L.list[0].d,
    o: [0, 1]
  };
  let level = logicIds;
  let n = 0;
  while (level.length > 1 || n === 0) {
    let next = [];
    for (let i = 0; i < level.length; i += 8) {
      let id = `${tag}_lsw${n++}`;
      out.hangar_door_logic_nodes.push(`		<logic id="${id}" ${level.slice(i, i + 8).map((t, j) => `target_id_${j}="${t}"`).join(" ")}>
			${pos(sw.p)}
		</logic>`);
      next.push(id);
    }
    level = next;
    if (level.length <= 1) {
      break;
    }
  }
  out.interactables.push(`		<interactable id="${tag}_lswi" target_object_id="${level[0]}" label="Lights">
			${pos(sw.p)}
			<size x="0.3" y="0.4" z="0.3"/>
		</interactable>`);
  return out;
}

// タイルの XML とファイルを、記録どおりに作り直す
function writePlatform(pl) {
  let T = platTileOf(pl);
  if (!T) {
    return false;
  }
  let base = `meshes/sw_rails/${T.name}_${pl.tag}`;
  for (let k of [...state.railFiles.keys()]) {
    if (k.startsWith(base + "_") || k === base + ".phys") {
      state.railFiles.delete(k);
    }
  }
  let txt = T.get().replace(new RegExp(`[\\t ]*<(\\w+)\\s+id="${pl.tag}_[^"]*"[^>]*?(?:\\/>|>[\\s\\S]*?<\\/\\1>)[\\t ]*\\r?\\n?`, "g"), "");
  let g = platGeom(pl);
  let meshLines = [];
  let physLines = [];
  let LX = stationLightXml(pl.tag, g.lights, T.ox, T.oz);
  for (let [sec, lines] of Object.entries(LX)) {
    txt = insertInto(txt, sec, lines);
  }
  writeMeshChunks(shiftSoup(g.soup, -T.ox, -T.oz), 65520, true).forEach((buf, c) => {
    let f = `${base}_${c}.mesh`;
    state.railFiles.set(f, buf);
    meshLines.push(`		<mesh id="${pl.tag}_plat_${c}" file_name="${f}">
			<transform/>
		</mesh>`);
  });
  let pf = `${base}.phys`;
  state.railFiles.set(pf, writePhys(shiftSoup(g.phys, -T.ox, -T.oz)).buf);
  physLines.push(`		<physics_mesh id="${pl.tag}_plat_phys" file_name="${pf}">
			<transform/>
		</physics_mesh>`);
  txt = insertInto(insertInto(txt, "meshes", meshLines), "physics_meshes", physLines);
  T.set(txt);
  platPreview(pl);
  writePlatformsJson(T.name);
  markDirty();
  return true;
}

// 取り消し用の控え：タイルの XML・ホームのファイル・記録
const isPlatFile = k => /\/[^/]+_swp\d+[_.]/.test(k) || k.endsWith("_platforms.json");
function platSnapshot(tiles) {
  return {
    texts: railTiles().filter(t => tiles.includes(t.name)).map(t => [t.name, t.get()]),
    files: [...state.railFiles].filter(([k]) => isPlatFile(k)),
    plats: JSON.stringify(state.platforms),
    pts: state.platPts
  };
}

function nextPlatTag() {
  let no = 1;
  for (let q of railTiles().map(t => t.get()).join(`
`).matchAll(/id="swp(\d+)_/g)) {
    no = Math.max(no, +q[1] + 1);
  }
  for (let q of state.platforms) {
    no = Math.max(no, +q.tag.slice(3) + 1);
  }
  return `swp${no}`;
}

// タイルを開き直した直後は地形がまだ読まれていないことがあり、そのまま作り直すと、地面の高さが既定値になって階段や基礎の長さが変わってしまう
// ホームの形は地面の高さ（基礎・階段・駅ビルの足もと）を使うので、作る前に地形を読み込んでおく。
async function withGround(fn) {
  let T = state.terrain;
  if (T && !T.soup) {
    setStatus("地形を読み込んでいます…");
    try {
      await ensureTerrainSoup();
    } catch (e) {
      console.error(e);
    }
  }
  return fn();
}

const buildPlatform = () => withGround(buildPlatform0);
const addPlatEnd = (...a) => withGround(() => addPlatEnd0(...a));
const addPlatPart = (...n) => withGround(() => addPlatPart0(...n));
function buildPlatform0() {
  let L = platLine();
  if (L.length < 2) {
    setStatus("点を2つ以上打ってください");
    return;
  }
  let W = Math.max(1.5, +$("platW").value || 3.3);
  // 線路側（白線・点字ブロックを付ける側）：吸着した点から見た線路の側
  let sp = state.platPts.find(q => q.snap);
  let trackSide = 0;
  if (sp) {
    let k = Math.max(0, L.findIndex(q => Math.hypot(q.x - sp.x, q.z - sp.z) < 0.1));
    let a = L[Math.max(0, k - 1)];
    let b = L[Math.min(L.length - 1, k + 1)];
    let lx = -(b.z - a.z);
    let lz = b.x - a.x;
    let cP = sp.snap.c.P[sp.snap.i];
    trackSide = Math.sign(lx * (cP[0] - sp.x) + lz * (cP[2] - sp.z)) || 1;
  }
  let TL = railTiles();
  let T = TL.find(q => Math.abs(L[0].x - q.ox) <= TILE / 2 && Math.abs(L[0].z - q.oz) <= TILE / 2);
  if (!T) {
    setStatus("ホームの始点が、読み込んでいるタイルの外です");
    return;
  }
  let snap = platSnapshot([T.name]);
  let pl = {
    tag: nextPlatTag(),
    tile: T.name,
    L: L.map(q => [+q.x.toFixed(3), +q.top.toFixed(3), +q.z.toFixed(3)]),
    W,
    trackSide,
    parts: []
  };
  state.platforms.push(pl);
  writePlatform(pl);
  state.platHist.push(snap);
  state.platPts = [];
  drawPlat();
  let len = 0;
  for (let i = 1; i < L.length; i++) {
    len += Math.hypot(L[i].x - L[i - 1].x, L[i].z - L[i - 1].z);
  }
  setStatus(`\u30DB\u30FC\u30E0\u3092\u8A2D\u7F6E\u3057\u307E\u3057\u305F\uFF1A\u9577\u3055 ${len.toFixed(0)} m\u30FB\u5E45 ${W} m`);
}

// 中心線を横にずらす（留め継ぎの法線。d は左が +）
function shiftLine(L, d) {
  let n = L.length;
  return L.map((q, k) => {
    let a = L[Math.max(0, k - 1)];
    let b = L[Math.min(n - 1, k + 1)];
    let l = Math.hypot(b[0] - a[0], b[2] - a[2]) || 1;
    let dx = (b[0] - a[0]) / l;
    let dz = (b[2] - a[2]) / l;
    let c = 1;
    if (k > 0) {
      let p = L[k - 1];
      let l0 = Math.hypot(q[0] - p[0], q[2] - p[2]) || 1;
      c = Math.max(0.6, ((q[0] - p[0]) * dx + (q[2] - p[2]) * dz) / l0);
    }
    return [+(q[0] - dz * d / c).toFixed(3), q[1], +(q[2] + dx * d / c).toFixed(3)];
  });
}

// ---- 高架駅舎 ----
const concFrame = (pl, pt) => frameAt(pl.L, pl.W / 2, platBack(pl), pt.s);
// タイルにある高架駅舎（ホーム pl の部品）を探す
// near（ホーム）を渡すと、そのホームの近く（60 m 以内）のものだけ＝同じタイルに駅がいくつあってもよい
function findConcourse(tile, near = null) {
  let best = null;
  for (let pl of state.platforms) {
    if (pl.tile === tile) {
      for (let pt of pl.parts || []) {
        if (pt.kind === "concourse") {
          let d = near ? platDist(near, concFrame(pl, pt).c) : 0;
          if (d < 60 && (!best || d < best.d)) {
            best = {
              pl,
              pt,
              d
            };
          }
        }
      }
    }
  }
  return best;
}

// 点 c（[x, y, z]）からホームまでの水平距離
function platDist(pl, c) {
  let best = Infinity;
  for (let i = 1; i < pl.L.length; i++) {
    let a = pl.L[i - 1];
    let b = pl.L[i];
    let vx = b[0] - a[0];
    let vz = b[2] - a[2];
    let u = Math.max(0, Math.min(1, ((c[0] - a[0]) * vx + (c[2] - a[2]) * vz) / (vx * vx + vz * vz || 1)));
    best = Math.min(best, Math.hypot(c[0] - a[0] - vx * u, c[2] - a[2] - vz * u));
  }
  return best;
}

// 駅舎の x=0 の面に上がってくる階段（どのホームのものでも）の、駅舎の z
function concOpenings(cpl, cpt) {
  let F = concFrame(cpl, cpt);
  let out = [];
  for (let q of state.platforms) {
    if (q.tile === cpl.tile && platDist(q, F.c) < 60) {
      for (let st of q.parts || []) {
        if (st.kind === "stairs") {
          let Fs = frameAt(q.L, q.W / 2, platBack(q), st.s);
          let p = Fs.P(0, st.zc, 0);
          let dx = p[0] - F.c[0];
          let dz = p[2] - F.c[2];
          if (Math.abs(dx * F.d[0] + dz * F.d[1]) < 2.5) {
            out.push({
              z: dx * F.o[0] + dz * F.o[1],
              back: Fs.o[0] * F.o[0] + Fs.o[1] * F.o[1] >= 0 ? 1 : -1,
              base: Fs.c[1] - F.c[1],
              room: st.seam ? 9 : -st.zc
            });
          }
        }
      }
    }
  }
  return out;
}

// ホーム pl の階段を、駅舎 cc の x=0 の面に上がる位置・高さ・向きに合わせた部品（収まらなければ null）
function stairAlign(cc, pl, zc, seam) {
  let back = platBack(pl);
  let F = concFrame(cc.pl, cc.pt);
  let E = platEdgePath(pl.L, back * pl.W / 2, 0, 1000000000);
  let tot = E.total;
  let best = null;
  for (let q = 0; q <= E.total; q += 0.25) {
    let p = E.at(q);
    let v = (p[0] - F.c[0]) * F.d[0] + (p[2] - F.c[2]) * F.d[1];
    if (!best || Math.abs(v) < Math.abs(best.v)) {
      best = {
        q,
        v,
        y: p[1]
      };
    }
  }
  let Fs = frameAt(pl.L, pl.W / 2, back, best.q);
  let dir = Fs.d[0] * F.d[0] + Fs.d[1] * F.d[1] >= 0 ? 1 : -1;
  let hb = +(F.c[1] + cc.pt.hb - Fs.c[1]).toFixed(2);
  let run = Math.max(1, Math.ceil(hb / 0.18)) * 0.3;
  if (hb < 2.5 || Math.abs(best.v) > 2 || (dir > 0 ? best.q - run < 0.3 : best.q + run > tot - 0.3)) {
    return null;
  } else {
    return {
      kind: "stairs",
      s: +best.q.toFixed(2),
      zc,
      hb,
      dir,
      seam: !!seam
    };
  }
}

// 駅舎から地上への階段の高さ（下りる量）：階段の下の端の地面から決める
function exitDrop(cpl, cpt, end) {
  let F = concFrame(cpl, cpt);
  let T0 = state.terrain;
  let sg = end === "z0" ? -1 : 1;
  let z = (end === "z0" ? cpt.z0 : cpt.z1) + sg * 1.3;
  let drop = cpt.hb + 1.1;
  for (let it = 0; it < 4; it++) {
    let run = Math.max(1, Math.ceil(drop / 0.18)) * 0.3;
    let q = F.P(2.6 + run, z, 0);
    let g = T0 && T0.idx ? T0.idx.height(q[0], q[2], null) : null;
    drop = g == null ? cpt.hb + 1.1 : Math.max(0.5, cpt.hb - (g - F.c[1]));
  }
  return +drop.toFixed(2);
}

let platMenuAt = null;
function closePlatMenu() {
  $("platMenu").style.display = "none";
  platMenuAt = null;
}

function openPlatMenu(at, x, y) {
  platMenuAt = at;
  let m = $("platMenu");
  m.style.display = "flex";
  let isEnd = at.end !== undefined;
  let isConc = !!at.conc;
  let concBtn = b => !!b.dataset.conc || !!b.closest("[data-group=\"conc\"]");
  m.querySelectorAll("button, div.muted").forEach(b => {
    if (b.dataset.part !== "close" && b.id !== "platMenuTitle") {
      b.style.display = isConc ? concBtn(b) ? "" : "none" : isEnd ? b.dataset.endonly ? "" : "none" : b.dataset.endonly || at.seam && b.dataset.edge ? "none" : "";
    }
  });
  $("platMenuTitle").textContent = isConc ? "高架駅舎・階段" : isEnd ? "ホームの端の処理" : at.seam ? "島式ホームの真ん中に部品を足す" : "ここに部品を足す";
  {
    // 高架駅舎のボタン：駅舎がまだ無ければ「かける」だけ、あれば大きさ・地上への階段のボタンを出す
    let pl0 = state.platforms[at.pi];
    let cc = pl0 ? findConcourse(pl0.tile, pl0) : null;
    m.querySelectorAll("[data-group=\"conc\"]").forEach(d => {
      d.style.display = !isEnd && cc ? "flex" : "none";
    });
    let bc = m.querySelector("button[data-part=\"concourse\"]");
    if (bc && !isEnd) {
      bc.style.display = cc ? "none" : "";
    }
    let bs = m.querySelector("button[data-part=\"stairs\"]");
    if (bs) {
      bs.textContent = cc ? "🪜 階段（高架駅舎へ上がる）" : "🪜 階段（上の駅舎へ）";
    }
  }
  m.scrollTop = 0;
  m.style.left = Math.max(4, Math.min(window.innerWidth - m.offsetWidth - 8, x + 8)) + "px";
  m.style.top = Math.max(4, Math.min(window.innerHeight - m.offsetHeight - 8, y + 8)) + "px";
}
$("platMenu").querySelectorAll("button").forEach(b => {
  b.onclick = () => {
    $("platMenu").style.display = "none";
    let at = platMenuAt;
    platMenuAt = null;
    if (at && b.dataset.part !== "close") {
      if (at.end !== undefined) {
        addPlatEnd(at.pi, at.end, b.dataset.part);
      } else {
        addPlatPart(at.pi, b.dataset.part, at.s, !!at.seam);
      }
    }
  };
});
// こ線橋の寸法を決める：ホームから線路の側へまっすぐ見て、最初に当たるほかのホーム（なければ線路の束の向こうの地面）まで渡す
function planBridge(pl, s, seam) {
  let back = platBack(pl);
  let W2 = pl.W / 2;
  let E = platEdgePath(pl.L, back * W2, 0, 1000000000);
  let hbMin = 6.2;
  let run = h => Math.ceil(h / 0.18) * 0.3;
  s = Math.min(Math.max(run(6) + 0.5, s), E.total - 3);
  if (E.total < run(5) + 3) {
    setStatus("ホームが短すぎて、こ線橋の階段（長さ 8〜10 m）を置けません");
    return null;
  }
  let c = E.at(s);
  let a = E.at(s - 1);
  let b = E.at(s + 1);
  let dl = Math.hypot(b[0] - a[0], b[2] - a[2]) || 1;
  let d = [(b[0] - a[0]) / dl, (b[2] - a[2]) / dl];
  let o = [-d[1] * back, d[0] * back];
  let zc = seam ? 0 : -W2;
  let O = [c[0] + o[0] * zc, c[2] + o[1] * zc];
  let D = [-o[0], -o[1]];
  let top = c[1];
  // 2 次元の半直線と折れ線の交点（距離 t と、そこの高さ）
  let hits = (P, gy) => {
    let out = [];
    for (let k = 0; k < P.length - 1; k++) {
      let p = P[k];
      let q = P[k + 1];
      let ex = q[0] - p[0];
      let ez = q[2] - p[2];
      let den = D[0] * ez - D[1] * ex;
      if (Math.abs(den) < 1e-9) {
        continue;
      }
      let wx = p[0] - O[0];
      let wz = p[2] - O[1];
      let t = (wx * ez - wz * ex) / den;
      let u = (wx * D[1] - wz * D[0]) / den;
      if (t > 0.5 && u >= 0 && u <= 1) {
        out.push({
          t,
          y: gy(p, q, u)
        });
      }
    }
    return out;
  };
  let lerpY = (p, q, u) => p[1] + (q[1] - p[1]) * u;
  let best = null;
  for (let q of state.platforms) {
    if (q !== pl && q.tag !== pl.pair) {
      for (let h of hits(q.L, lerpY)) {
        if (h.t > 2 && h.t < 60 && (!best || h.t < best.t)) {
          best = {
            ...h,
            q
          };
        }
      }
    }
  }
  let tr = [];
  for (let ch of cachedChains()) {
    for (let h of hits(ch.P, lerpY)) {
      if (h.t < (best ? best.t : 50)) {
        tr.push(h);
      }
    }
  }
  tr.sort((x, y) => x.t - y.t);
  let railTop = tr.length ? Math.max(...tr.map(h => h.y)) : top - 1.1;
  let hb = Math.max(hbMin, railTop + 6.2 - top);
  let span;
  let drop;
  let msg;
  if (best) {
    span = best.t;
    drop = Math.max(0.5, hb - (best.y - top));
    msg = `\u3053\u7DDA\u6A4B\u3092\u7F6E\u304D\u307E\u3057\u305F\uFF1A\u5411\u3053\u3046\u306E\u30DB\u30FC\u30E0\u307E\u3067 ${span.toFixed(1)} m\uFF08\u7DDA\u8DEF ${tr.length} \u672C\u3092\u307E\u305F\u3050\u30FB\u901A\u8DEF\u306E\u9AD8\u3055\u306F\u30DB\u30FC\u30E0\u304B\u3089 ${hb.toFixed(1)} m\uFF09`;
  } else {
    let last = tr.length && tr[0].t < 15 ? tr[0].t : null;
    for (let i = 1; last !== null && i < tr.length; i++) {
      if (tr[i].t - last < 8) {
        last = tr[i].t;
      }
    }
    span = last === null ? 8 : last + 3.5;
    let ex = O[0] + D[0] * span;
    let ez = O[1] + D[1] * span;
    let T0 = state.terrain;
    let g = T0 && T0.idx ? T0.idx.height(ex, ez, null) : null;
    drop = Math.max(0.5, g == null ? hb + 1.1 : hb + top - g);
    msg = `\u3053\u7DDA\u6A4B\u3092\u7F6E\u304D\u307E\u3057\u305F\uFF1A\u5411\u3053\u3046\u5074\u306B\u30DB\u30FC\u30E0\u304C\u7121\u3044\u306E\u3067\u3001\u7DDA\u8DEF\u3092\u307E\u305F\u3044\u3067 ${span.toFixed(1)} m \u5148\u306E\u5730\u9762\u3078\u4E0B\u308A\u307E\u3059`;
  }
  if (run(drop) > 14) {
    msg += `\uFF08\u5411\u3053\u3046\u306E\u968E\u6BB5\u304C ${run(drop).toFixed(0)} m \u3068\u9577\u304F\u306A\u3063\u3066\u3044\u307E\u3059\uFF09`;
  }
  return {
    part: {
      kind: "bridge",
      s,
      seam,
      span: +span.toFixed(2),
      zc,
      hb: +hb.toFixed(2),
      drop: +drop.toFixed(2)
    },
    msg
  };
}

// 端から外へ、線路に沿って len m 先までの点（2 m ごと）。ホームの中心線と線路の横のずれ（off：線路の左が +）をそのまま保つ
// ---- ホームの端の処理 ----
function platAlongTrack(pl, end, len, step = 2) {
  let L = pl.L;
  let q = end ? L[L.length - 1] : L[0];
  let p = end ? L[L.length - 2] : L[1];
  let l = Math.hypot(q[0] - p[0], q[2] - p[2]) || 1;
  let out = [q[0] - p[0], q[2] - p[2]].map(v => v / l);
  let chs = cachedChains();
  let nb = chs.length ? nearestOnChains(chs, q[0], q[2]) : null;
  let res = [];
  if (!nb || nb.d > 15) {
    for (let d = step; d < len + 0.000001; d += step) {
      res.push({
        c: [q[0] + out[0] * d, q[1], q[2] + out[1] * d],
        left: [-out[1], out[0]],
        off: 0,
        t: [out[0], out[1]],
        track: null
      });
    }
    return {
      pts: res,
      off: 0,
      nb: null
    };
  }
  // 進む向きに対して左が +
  let P = nb.c.P;
  let dir = nb.dx * out[0] + nb.dz * out[1] >= 0 ? 1 : -1;
  let off = nb.side * nb.d * dir;
  // 線路の上を進む（折れ線をたどる）。端まで来たらまっすぐ延ばす
  let i = nb.i;
  let pos = [nb.x, nb.y, nb.z];
  let walked = 0;
  let nextAt = step;
  let segEnd = () => dir > 0 ? P[i + 1] : P[i];
  while (walked < len - 0.000001) {
    let tgt = (dir > 0 ? i + 1 < P.length : i >= 0) ? segEnd() : null;
    let d = tgt ? Math.hypot(tgt[0] - pos[0], tgt[2] - pos[2]) : Infinity;
    let tv;
    if (!tgt || d < 0.000001) {
      if (tgt && (dir > 0 ? i + 1 < P.length - 1 : i > 0)) {
        i += dir;
        continue;
      }
      let a = P[dir > 0 ? P.length - 2 : 1];
      let b = P[dir > 0 ? P.length - 1 : 0];
      let ll = Math.hypot(b[0] - a[0], b[2] - a[2]) || 1;
      tv = [(b[0] - a[0]) / ll, (b[2] - a[2]) / ll];
      d = Infinity;
      tgt = null;
    } else {
      tv = [(tgt[0] - pos[0]) / d, (tgt[2] - pos[2]) / d];
    }
    let take = Math.min(d, nextAt - walked);
    pos = [pos[0] + tv[0] * take, tgt ? pos[1] + (tgt[1] - pos[1]) * (take / d) : pos[1], pos[2] + tv[1] * take];
    walked += take;
    if (walked >= nextAt - 0.000001) {
      let left = [-tv[1], tv[0]];
      res.push({
        c: [pos[0] + left[0] * off, q[1] + (pos[1] - nb.y), pos[2] + left[1] * off],
        left,
        off,
        t: tv,
        track: [...pos]
      });
      nextAt += step;
    } else if (tgt) {
      i += dir;
    }
  }
  return {
    pts: res,
    off,
    nb
  };
}

function addPlatEnd0(pi, end, kind) {
  let pl = state.platforms[pi];
  if (!pl) {
    return;
  }
  if (!platTileOf(pl)) {
    setStatus("そのホームのタイルが表示されていません");
    return;
  }
  let snap = platSnapshot(platTilesAll(pl));
  pl.parts = Array.isArray(pl.parts) ? pl.parts : [];
  let msg = "";
  let pair = pl.pair && state.platforms.find(q => q.tag === pl.pair && q.tile === pl.tile);
  let hasTaper = q => q.parts && q.parts.some(x => x.kind === "taper" && x.end === end);
  if (kind === "ext5" || kind === "ext10") {
    let len = kind === "ext5" ? 5 : 10;
    for (let q of [pl, pair].filter(Boolean)) {
      if (hasTaper(q)) {
        setStatus("先をすぼめた端は延長できません（「端の処理を外す」で外してから）");
        return;
      }
      let add = platAlongTrack(q, end, len).pts.map(o => [+o.c[0].toFixed(3), +o.c[1].toFixed(3), +o.c[2].toFixed(3)]);
      if (end) {
        q.L = [...q.L, ...add];
      } else {
        q.L = [...add.reverse(), ...q.L];
        let sh = len;
        for (let x of q.parts || []) {
          if (typeof x.s == "number") {
            x.s += sh;
          }
          if (typeof x.s0 == "number" && x.s0 > 0) {
            x.s0 += sh;
          }
          if (typeof x.s1 == "number" && x.s1 < 100000000) {
            x.s1 += sh;
          }
        }
      }
    }
    msg = `\u30DB\u30FC\u30E0\u3092\u7DDA\u8DEF\u306B\u6CBF\u3063\u3066 ${len} m \u5EF6\u3070\u3057\u307E\u3057\u305F${pair ? "（背中合わせのホームも一緒に）" : ""}`;
  } else if (kind === "endFence") {
    for (let q of [pl, pair].filter(Boolean)) {
      q.parts = q.parts || [];
      if (!q.parts.some(x => x.kind === "endFence" && x.end === end)) {
        q.parts.push({
          kind: "endFence",
          end
        });
      }
    }
    msg = "ホームの端にフェンスを付けました";
  } else if (kind === "taper") {
    let len = Math.max(4, +$("platTaper").value || 12);
    let tip = Math.max(0.6, +$("platTaperTip").value || 2);
    for (let q of [pl, pair].filter(Boolean)) {
      if (hasTaper(q)) {
        continue;
      }
      let r = platAlongTrack(q, end, len, 1);
      if (!r.pts.length) {
        continue;
      }
      // 線路側の縁は線路から同じ距離のまま、外側の縁を線路側の縁へゆるやかに（cos のカーブで）近づける（先端の幅 tip m）
      let W2 = q.W / 2;
      let sg = Math.sign(r.off) || 1;
      let p = q.trackSide ? -q.trackSide : -sg;
      let n = r.pts.length;
      let E = [];
      let K = [];
      let L0 = q.L;
      let a = end ? L0[L0.length - 1] : L0[0];
      // 始まり（いまの端の断面）
      let ln0 = r.pts[0].left;
      let e0 = [a[0] - ln0[0] * sg * W2, a[1], a[2] - ln0[1] * sg * W2];
      let k0 = [a[0] + ln0[0] * sg * W2, a[1], a[2] + ln0[1] * sg * W2];
      E.push(e0);
      K.push(k0);
      r.pts.forEach((o, i) => {
        let f = (i + 1) / n;
        let w = Math.min(q.W, tip) + (q.W - Math.min(q.W, tip)) * (1 + Math.cos(Math.PI * f)) / 2;
        let c = o.c;
        let l = o.left;
        E.push([c[0] - l[0] * sg * W2, c[1], c[2] - l[1] * sg * W2]);
        K.push([c[0] - l[0] * sg * (W2 - w), c[1], c[2] - l[1] * sg * (W2 - w)]);
      });
      q.parts.push({
        kind: "taper",
        end,
        E: E.map(v => v.map(x => +x.toFixed(3))),
        K: K.map(v => v.map(x => +x.toFixed(3)))
      });
    }
    msg = `\u30DB\u30FC\u30E0\u306E\u7AEF\u3092\u3001\u7DDA\u8DEF\u306B\u6CBF\u3063\u3066 ${len} m \u5148\u307E\u3067\u3086\u308B\u3084\u304B\u306A\u30AB\u30FC\u30D6\u3067\u7D30\u304F\u3057\u307E\u3057\u305F\uFF08\u5148\u7AEF\u306E\u5E45 ${tip} m\uFF09${pair ? "（背中合わせのホームも一緒に）" : ""}`;
  } else if (kind === "endReset") {
    for (let q of [pl, pair].filter(Boolean)) {
      q.parts = (q.parts || []).filter(x => x.kind !== "taper" && x.kind !== "endFence" || x.end !== end);
    }
    msg = "この端のフェンス・すぼめた部分を外しました（延長は「元に戻す」で取り消せます）";
  }
  closePlatMenu();
  writePlatform(pl);
  if (pair) {
    writePlatform(pair);
  }
  state.platHist.push(snap);
  drawPlat();
  setStatus(msg);
}

function addPlatPart0(pi, kind, s, seam = false) {
  let pl = state.platforms[pi];
  if (!pl) {
    return;
  }
  if (!platTileOf(pl)) {
    setStatus("そのホームのタイルが表示されていません");
    return;
  }
  let snap = platSnapshot(platTilesAll(pl));
  let back = platBack(pl);
  pl.parts = Array.isArray(pl.parts) ? pl.parts : [];
  let msg = "";
  if (kind === "fenceAll") {
    pl.parts.push({
      kind: "fence",
      s0: 0,
      s1: 1000000000
    });
    msg = "フェンスを置きました（ホームの端から端まで）";
  } else if (kind === "fence10") {
    pl.parts.push({
      kind: "fence",
      s0: s,
      s1: s + 10
    });
    msg = "フェンスを置きました（ここから 10 m）";
  } else if (kind === "sign") {
    pl.parts.push({
      kind: "sign",
      s
    });
    msg = "駅名標を置きました（文字は入れられないので、駅名の位置は紺の帯です）";
  } else if (kind === "house") {
    let tot = platEdgePath(pl.L, back * pl.W / 2, 0, 1000000000).total;
    if (tot < 8.6) {
      setStatus("ホームが短すぎて駅舎（長さ 8 m）を置けません");
      return;
    }
    pl.parts.push({
      kind: "house",
      s: Math.min(Math.max(4.3, s), tot - 4.3)
    });
    msg = "駅舎を置きました（長さ 8 m・奥行き 5 m。ホーム側と外側に出入口、外側に地面までの階段。フェンスは駅舎のところで切れます）";
  } else if (kind === "entrance") {
    let tot = platEdgePath(pl.L, back * pl.W / 2, 0, 1000000000).total;
    pl.parts.push({
      kind: "entrance",
      s: Math.min(Math.max(1.4, s), tot - 1.4)
    });
    msg = "入口（ホームから地面までの階段と屋根）を置きました";
  } else if (PROPS.includes(kind)) {
    pl.parts.push({
      kind,
      s,
      seam
    });
    msg = "小物を置きました";
  } else if (kind === "stname") {
    let v = window.prompt("駅名,よみがな,となりの駅（ホームの始まり側）,となりの駅（終わり側）\n例：大船,おおふな,戸塚,鎌倉", pl.st ? [pl.st.name, pl.st.kana, pl.st.prev, pl.st.next].join(",") : "");
    if (!v) {
      return;
    }
    let [name, kana, prev, next] = v.split(/[,、，]/).map(q => q.trim());
    let n = setStation(pi, { name, kana, prev, next });
    setStatus(`駅名を「${name}」にしました（近くのホーム ${n} 枚）`);
    return;
  } else if (kind === "bench") {
    pl.parts.push({
      kind: "bench",
      s,
      seam
    });
    msg = seam ? "ベンチを背中合わせに置きました" : "ベンチを置きました（線路のほうを向いています）";
  } else if (kind === "lamp") {
    pl.parts.push({
      kind: "lamp",
      s,
      seam
    });
    msg = "照明（柱と蛍光灯）を置きました";
  } else if (kind === "waiting") {
    let tot = platEdgePath(pl.L, back * pl.W / 2, 0, 1000000000).total;
    if (tot < 5) {
      setStatus("ホームが短すぎて待合室（長さ 4 m）を置けません");
      return;
    }
    if (!seam && pl.W < 2.5) {
      setStatus("ホームが狭すぎて待合室を置けません（「ホームを広げる」で 2.5 m 以上に）");
      return;
    }
    pl.parts.push({
      kind: "waiting",
      s: Math.min(Math.max(2.3, s), tot - 2.3),
      seam
    });
    msg = "待合室を置きました（ガラス張り・中にベンチ。出入口は線路側）";
  } else if (kind === "roof10" || kind === "roofAll") {
    let a = kind === "roofAll" ? 0 : s - 10;
    let b = kind === "roofAll" ? 1000000000 : s + 10;
    let h = Math.max(2.5, +$("platRoofH").value || ROOF.h);
    let over = Math.max(0, +$("platRoofOver").value || 0);
    pl.parts.push({
      kind: "roof",
      s0: a,
      s1: b,
      seam,
      h,
      over
    });
    msg = `${kind === "roofAll" ? "ホーム屋根を端から端までかけました" : "ホーム屋根をここの前後 10 m にかけました"}\uFF08\u5C4B\u6839\u306E\u4E0B\u307E\u3067 ${h} m\u30FB\u7DDA\u8DEF\u5074\u3078 ${over} m \u5F35\u308A\u51FA\u3057\u30FB\u67F1 6 m \u3054\u3068\u30FB\u86CD\u5149\u706F\u3064\u304D\uFF09`;
  } else if (kind === "bridge") {
    let r = planBridge(pl, s, seam);
    if (!r) {
      return;
    }
    pl.parts.push(r.part);
    msg = r.msg;
  } else if (kind === "ekibiru") {
    let tot = platEdgePath(pl.L, back * pl.W / 2, 0, 1000000000).total;
    if (tot < 25) {
      setStatus("ホームが短すぎて駅ビル（長さ 24 m）を置けません");
      return;
    }
    pl.parts.push({
      kind: "ekibiru",
      s: Math.min(Math.max(12.3, s), tot - 12.3)
    });
    msg = "駅ビルを置きました（長さ 24 m・奥行き 16 m・5 階建て。ホームの高さに連絡口、外側の 1 階は店の並び）";
  } else if (kind === "stairs") {
    let cc = findConcourse(pl.tile, pl);
    let zc = seam ? 0 : -pl.W / 2;
    let tot = platEdgePath(pl.L, back * pl.W / 2, 0, 1000000000).total;
    let part;
    // 駅舎があれば、その x=0 の面に上がるように位置と高さを合わせる
    if (cc) {
      if ((pl.parts || []).some(x => x.kind === "stairs" && !!x.seam == !!seam && stairAlign(cc, pl, x.zc, x.seam) && Math.abs(stairAlign(cc, pl, x.zc, x.seam).s - x.s) < 0.5)) {
        setStatus("このホームには、もう高架駅舎へ上がる階段があります");
        return;
      }
      part = stairAlign(cc, pl, zc, seam);
      if (!part) {
        setStatus("このホームでは、高架駅舎の下に階段が収まりません（ホームが駅舎の下まで届いていないか、短すぎます）");
        return;
      }
      msg = `\u968E\u6BB5\u3092\u7F6E\u304D\u307E\u3057\u305F\uFF08\u9AD8\u67B6\u99C5\u820E\u306E\u5E8A\u307E\u3067 ${part.hb} m\uFF09`;
      // 駅舎がこのホームの上まで届いていなければ、届くように広げる
      let u = concOpenings(cc.pl, cc.pt).map(q => q.z);
      let Fc = concFrame(cc.pl, cc.pt);
      let Fs = frameAt(pl.L, pl.W / 2, back, part.s);
      let tp = Fs.P(0, zc, 0);
      let zNew = (tp[0] - Fc.c[0]) * Fc.o[0] + (tp[2] - Fc.c[2]) * Fc.o[1];
      if (cc.pt.z0 > zNew - 2.5) {
        cc.pt.z0 = +(zNew - 2.5 - 0.5).toFixed(2);
        msg += "。駅舎をこのホームの上まで広げました";
      }
      if (cc.pt.z1 < zNew + 1.5) {
        cc.pt.z1 = +(zNew + 1.5 + 0.5).toFixed(2);
        msg += "。駅舎をこのホームの上まで広げました";
      }
      for (let e of cc.pt.exits || []) {
        e.drop = exitDrop(cc.pl, cc.pt, e.end);
      }
    } else {
      let r = planBridge(pl, s, seam);
      if (!r) {
        return;
      }
      let hb = r.part.hb;
      let run = Math.max(1, Math.ceil(hb / 0.18)) * 0.3;
      part = {
        kind: "stairs",
        s: Math.min(Math.max(run + 0.5, s), tot - 0.5),
        zc,
        hb,
        dir: 1,
        seam
      };
      msg = `\u968E\u6BB5\u3092\u7F6E\u304D\u307E\u3057\u305F\uFF08\u4E0A\u306E\u5E8A\u307E\u3067 ${hb} m\uFF09\u3002\u7D9A\u3051\u3066\u300C\u968E\u6BB5\u306E\u4E0A\u306B\u9AD8\u67B6\u99C5\u820E\u3092\u304B\u3051\u308B\u300D\u3067\u99C5\u820E\u3092\u304B\u3051\u3089\u308C\u307E\u3059`;
    }
    pl.parts.push(part);
    // 屋根があれば、下の refreshRoofs で作り直す
    if (cc && cc.pl !== pl && !(cc.pl.parts || []).some(x => x.kind === "roof")) {
      writePlatform(cc.pl);
    }
  } else if (kind === "concourse") {
    if (findConcourse(pl.tile, pl)) {
      setStatus("この駅には、もう高架駅舎があります（広げるときは下のボタンで）");
      return;
    }
    let st = (pl.parts || []).filter(q => q.kind === "stairs").sort((p, q) => Math.abs(p.s - s) - Math.abs(q.s - s))[0];
    if (!st) {
      setStatus("先に「階段（上の駅舎へ）」を置いてください。駅舎はその階段の上にかかります");
      return;
    }
    let r = planBridge(pl, st.s, st.seam);
    let span = r ? r.part.span : 12;
    // 島式ホームの継ぎ目の階段なら、背中合わせのホームとその先の線路もまたぐ（線路の中心の 3.5 m 先まで）
    let pairC = st.seam && pl.pair && state.platforms.find(q => q.tag === pl.pair && q.tile === pl.tile);
    let pt = {
      kind: "concourse",
      s: st.s,
      hb: st.hb,
      len: 12,
      z0: +(st.zc - span - 3).toFixed(2),
      z1: pairC ? +(pairC.W + 1.7 + 3.5).toFixed(2) : 1.5,
      exits: []
    };
    if (st.dir < 0) {
      pt.s = st.s;
      pt.flip = true;
    }
    pl.parts.push(pt);
    // ほかのホームに先に置いてあった階段は、この駅舎に上がるように位置と高さを合わせ直す（合わなければそのまま）
    let nAl = 0;
    let ccNew = {
      pl,
      pt
    };
    for (let q of state.platforms) {
      if (q !== pl && q.tile === pl.tile && platDist(q, concFrame(pl, pt).c) < 60) {
        (q.parts || []).forEach((x, i) => {
          if (x.kind !== "stairs") {
            return;
          }
          let al = stairAlign(ccNew, q, x.zc, x.seam);
          if (!al) {
            return;
          }
          q.parts[i] = al;
          nAl++;
          let Fs = frameAt(q.L, q.W / 2, platBack(q), al.s);
          let tp = Fs.P(0, al.zc, 0);
          let F0 = concFrame(pl, pt);
          let z = (tp[0] - F0.c[0]) * F0.o[0] + (tp[2] - F0.c[2]) * F0.o[1];
          if (pt.z0 > z - 3) {
            pt.z0 = +(z - 3).toFixed(2);
          }
          if (pt.z1 < z + 2) {
            pt.z1 = +(z + 2).toFixed(2);
          }
          if (!(q.parts || []).some(y => y.kind === "roof")) {
            writePlatform(q);
          }
        });
      }
    }
    msg = `\u9AD8\u67B6\u99C5\u820E\u3092\u304B\u3051\u307E\u3057\u305F\uFF08\u7DDA\u8DEF\u306E\u5411\u304D 12 m \xD7 \u6A2A ${(pt.z1 - pt.z0).toFixed(1)} m\u30FB\u5E8A\u306F\u30DB\u30FC\u30E0\u304B\u3089 ${st.hb} m\uFF09${nAl ? `\u3002\u307B\u304B\u306E\u30DB\u30FC\u30E0\u306E\u968E\u6BB5 ${nAl} \u3064\u3082\u3001\u3053\u306E\u99C5\u820E\u3078\u4E0A\u304C\u308B\u4F4D\u7F6E\u306B\u5408\u308F\u305B\u307E\u3057\u305F` : ""}\u3002\u4E0B\u306E\u30DC\u30BF\u30F3\u3067\u5E83\u3052\u305F\u308A\u3001\u5730\u4E0A\u3078\u306E\u968E\u6BB5\u3092\u8DB3\u3057\u305F\u308A\u3067\u304D\u307E\u3059\u3002\u307B\u304B\u306E\u30DB\u30FC\u30E0\u306B\u3082\u300C\u968E\u6BB5\u300D\u3092\u7F6E\u304F\u3068\u3001\u99C5\u820E\u306B\u3064\u306A\u304C\u308A\u307E\u3059`;
  } else if (kind.startsWith("conc") || kind.startsWith("exit")) {
    let cc = findConcourse(pl.tile, pl);
    if (!cc) {
      setStatus("このタイルに高架駅舎がありません（先に「階段」→「階段の上に高架駅舎をかける」）");
      return;
    }
    let c = cc.pt;
    let h = cc.pl !== pl ? platSnapshot([pl.tile]) : null;
    if (kind === "concLen+") {
      c.len += 4;
    } else if (kind === "concLen-") {
      c.len = Math.max(6, c.len - 4);
    } else if (kind === "concFar+") {
      c.z0 -= 4;
    } else if (kind === "concFar-") {
      c.z0 = Math.min(c.z1 - 6, c.z0 + 4);
    } else if (kind === "concOut+") {
      c.z1 += 4;
    } else if (kind === "concOut-") {
      c.z1 = Math.max(c.z0 + 6, c.z1 - 4);
    } else if (kind === "exitFar" || kind === "exitOut") {
      let end = kind === "exitFar" ? "z0" : "z1";
      c.exits = (c.exits || []).filter(e => e.end !== end);
      c.exits.push({
        end,
        drop: exitDrop(cc.pl, c, end)
      });
    }
    // 狭めすぎて、上がってくる階段（ほかのホームの分も）が駅舎から外れないようにする
    let clamped = false;
    {
      let zs = concOpenings(cc.pl, c).map(q => q.z);
      if (zs.length) {
        let lo = Math.min(...zs) - 2.5;
        let hi = Math.max(...zs) + 1.5;
        if (c.z0 > lo) {
          c.z0 = +lo.toFixed(2);
          clamped = true;
        }
        if (c.z1 < hi) {
          c.z1 = +hi.toFixed(2);
          clamped = true;
        }
      }
    }
    for (let e of c.exits || []) {
      e.drop = exitDrop(cc.pl, c, e.end);
    }
    msg = kind.startsWith("exit") ? `\u5730\u4E0A\u3078\u306E\u968E\u6BB5\u3092\u8DB3\u3057\u307E\u3057\u305F\uFF08${(c.exits.find(e => e.end === (kind === "exitFar" ? "z0" : "z1")) || {}).drop} m \u4E0B\u308A\u308B\uFF09` : `\u9AD8\u67B6\u99C5\u820E\u306E\u5927\u304D\u3055\uFF1A\u7DDA\u8DEF\u306E\u5411\u304D ${c.len} m \xD7 \u6A2A ${(c.z1 - c.z0).toFixed(1)} m${clamped && /-$/.test(kind) ? "（これ以上狭めると、ホームからの階段が駅舎から外れます）" : ""}`;
    if (cc.pl !== pl) {
      writePlatform(cc.pl);
      refreshRoofs([cc.pl]);
      state.platHist.push(snap);
      drawPlat();
      setStatus(msg);
      return;
    }
  } else if (kind === "widen" || kind === "narrow") {
    let dw = kind === "widen" ? 1 : -1;
    if (pl.W + dw < 1.5) {
      setStatus("これ以上狭くできません");
      return;
    }
    if (pl.pair && state.platforms.some(q => q.tag === pl.pair && q.tile === pl.tile)) {
      setStatus("背中合わせのホームがあるので、幅は変えられません（変えるには、反対側のホームを Ctrl+Z で外してから）");
      return;
    }
    // 線路側の縁は動かさず、反対側へ広げる（中心線を 0.5 m ずらす）。フェンス・駅名標は反対側の縁に付いているので一緒に動く
    pl.L = shiftLine(pl.L, back * dw / 2);
    pl.W += dw;
    msg = `\u30DB\u30FC\u30E0\u306E\u5E45\u3092 ${pl.W.toFixed(1)} m \u306B\u3057\u307E\u3057\u305F\uFF08\u7DDA\u8DEF\u5074\u306E\u7E01\u306F\u305D\u306E\u307E\u307E\uFF09`;
  } else if (kind === "opposite") {
    // 反対側のホーム：背中合わせに同じ幅のホームを足す（白線・点字ブロックは外側）。2 つで島式ホームになる
    if (pl.pair && state.platforms.some(q => q.tag === pl.pair && q.tile === pl.tile)) {
      setStatus("このホームには、もう反対側のホームがあります");
      return;
    }
    if (pl.parts.some(q => ["fence", "house", "entrance"].includes(q.kind))) {
      setStatus("このホームの裏側に駅舎・入口・フェンスがあるので、反対側のホームを足せません（先に Ctrl+Z で外してください）");
      return;
    }
    let np = {
      tag: nextPlatTag(),
      tile: pl.tile,
      L: shiftLine(pl.L, back * pl.W),
      W: pl.W,
      trackSide: pl.trackSide ? -pl.trackSide : -1,
      parts: [],
      pair: pl.tag
    };
    pl.pair = np.tag;
    state.platforms.push(np);
    writePlatform(np);
    state.platHist.push(snap);
    drawPlat();
    setStatus(`\u53CD\u5BFE\u5074\u306B\u30DB\u30FC\u30E0\u3092\u8DB3\u3057\u307E\u3057\u305F\uFF08\u5E45 ${np.W} m\u30FB\u5408\u308F\u305B\u3066 ${(np.W + pl.W).toFixed(1)} m\uFF09\u3002\u767D\u7DDA\u3068\u70B9\u5B57\u30D6\u30ED\u30C3\u30AF\u306F\u5916\u5074\u306E\u7E01\u306B\u4ED8\u304D\u307E\u3059`);
    return;
  }
  // 屋根を突き抜けるものが変わったら、ほかのホームの屋根の切り抜きも作り直す
  writePlatform(pl);
  if (/^(stairs|bridge|concourse|conc|exit|widen|narrow)/.test(kind)) {
    refreshRoofs([pl]);
  }
  state.platHist.push(snap);
  drawPlat();
  setStatus(msg);
}

// ホームの記録（部品の位置を決めるため）：meshes/sw_rails/<タイル>_platforms.json（タイルの座標）。ゲームは読まない
function writePlatformsJson(tile) {
  let T = railTiles().find(q => q.name === tile);
  if (!T) {
    return;
  }
  let loc = v => [+(v[0] - T.ox).toFixed(3), v[1], +(v[2] - T.oz).toFixed(3)];
  let list = state.platforms.filter(q => q.tile === tile).map(q => ({
    ...q,
    L: q.L.map(loc),
    parts: (q.parts || []).map(x => x.kind === "taper" ? {
      ...x,
      E: x.E.map(loc),
      K: x.K.map(loc)
    } : x)
  }));
  state.railFiles.set(`meshes/sw_rails/${tile}_platforms.json`, new TextEncoder().encode(JSON.stringify(list)));
}

async function loadPlatforms() {
  for (let T of railTiles()) {
    if (state.platforms.some(q => q.tile === T.name)) {
      continue;
    }
    let e = getEntry(`meshes/sw_rails/${T.name}_platforms.json`);
    if (!e) {
      continue;
    }
    let glob = v => [v[0] + T.ox, v[1], v[2] + T.oz];
    try {
      for (let q of JSON.parse(await (await e.get()).text())) {
        state.platforms.push({
          ...q,
          tile: T.name,
          L: q.L.map(glob),
          parts: (q.parts || []).map(x => x.kind === "taper" ? {
            ...x,
            E: x.E.map(glob),
            K: x.K.map(glob)
          } : x)
        });
      }
    } catch (err) {
      console.error(err);
    }
  }
  prunePlatforms();
  if (state.platDraw) {
    drawPlat();
  }
}

function undoPlatform() {
  closePlatMenu();
  let h = state.platHist.pop();
  if (!h) {
    setStatus("取り消すホームの操作はありません");
    return;
  }
  for (let [name, text] of h.texts) {
    let T = railTiles().find(q => q.name === name);
    if (T) {
      T.set(text);
    }
  }
  for (let k of [...state.railFiles.keys()]) {
    if (isPlatFile(k)) {
      state.railFiles.delete(k);
    }
  }
  for (let [k, v] of h.files) {
    state.railFiles.set(k, v);
  }
  state.platforms = JSON.parse(h.plats);
  state.platPts = h.pts || [];
  for (let m of [...railMeshGroup.children]) {
    if (m.userData.plat) {
      m.geometry.dispose();
      railMeshGroup.remove(m);
    }
  }
  for (let o of tileGroup.children) {
    if (typeof o.userData.id == "string" && /^swp\d+_/.test(o.userData.id)) {
      o.visible = true;
    }
  }
  // この操作のあとで作り直したホームだけ見た目を戻す
  for (let pl of state.platforms) {
    if (h.files.some(([k]) => k.includes(`_${pl.tag}`))) {
      platPreview(pl);
    }
  }
  // ディスクの platforms.json も今の記録で必ず上書きする（前に保存した古い記録が残らないように）
  for (let [name] of h.texts) {
    writePlatformsJson(name);
  }
  drawPlat();
  markDirty();
  setStatus(`\u30DB\u30FC\u30E0\u306E\u64CD\u4F5C\u3092 1 \u3064\u53D6\u308A\u6D88\u3057\u307E\u3057\u305F\u3002\u3042\u3068 ${state.platHist.length} \u56DE\u53D6\u308A\u6D88\u305B\u307E\u3059`);
}

const cachedChains = () => chainCache ||= worldChains();
let railAltHeld = false;
addEventListener("keydown", e => {
  if (e.key === "Alt" && !railAltHeld) {
    railAltHeld = true;
    if (railDrawing() && state.lastHover) {
      updateRailCursor(state.lastHover);
    }
  }
});
addEventListener("keyup", e => {
  if (e.key === "Alt") {
    railAltHeld = false;
    if (railDrawing() && state.lastHover) {
      updateRailCursor(state.lastHover);
    }
  }
});
addEventListener("blur", () => {
  railAltHeld = false;
});
const railFree = () => $("railFree").checked || railAltHeld;
function railSnapAt(p) {
  if (!p || railFree()) {
    return null;
  }
  let chs = cachedChains();
  if (!chs.length) {
    return null;
  }
  let gap = Math.max(3, +$("rGatchGap").value || NEWTRACK.gap);
  let h = nearestOnChains(chs, p.x, p.z);
  if (!h) {
    return null;
  }
  let k = -1;
  if (h.d < 2.5) {
    k = 0;
  } else if ($("rGatch").checked) {
    let kk = Math.round(h.d / gap);
    if (kk >= 1 && kk <= 3 && Math.abs(h.d - kk * gap) < Math.min(1.6, gap * 0.4)) {
      k = kk;
    }
  }
  if (k < 0) {
    return {
      h,
      k: -1,
      gap
    };
  }
  let P = h.c.P;
  let n0 = chainNormal(P, h.i);
  let n1 = chainNormal(P, h.i + 1);
  let nx = n0[0] + (n1[0] - n0[0]) * h.u;
  let nz = n0[1] + (n1[1] - n0[1]) * h.u;
  let x = h.x + nx * h.side * k * gap;
  let z = h.z + nz * h.side * k * gap;
  let y = h.y - NEWTRACK.rpAboveBed;
  let cont = false;
  // 行き止まりの端の近く（4 m 以内）：延長（端の点に吸着）
  if (k === 0) {
    for (let e of [0, P.length - 1]) {
      if (h.c.deg[e] <= 1 && Math.hypot(p.x - P[e][0], p.z - P[e][2]) < 4) {
        x = P[e][0];
        z = P[e][2];
        y = P[e][1] - NEWTRACK.rpAboveBed;
        cont = true;
      }
    }
  }
  return {
    h,
    k,
    gap,
    x,
    y,
    z,
    cont
  };
}

const railCursor = new THREE.Group();
railCursor.visible = false;
root.add(railCursor);
const MAT_GRID = new THREE.LineBasicMaterial({
  color: 5231615,
  depthTest: false,
  transparent: true,
  opacity: 0.45
});
const MAT_GRID_ON = new THREE.LineBasicMaterial({
  color: 5231615,
  depthTest: false,
  transparent: true,
  opacity: 1
});
// カーソルを別の平行線に寄せれば、そちらに乗り換えられる（いつまでも同じ線に固定されないように）
// 隣の線路に沿って自動で走らせるか：前の点が平行線に乗っていて、カーソルが「線路の上」でも「別の平行線（k が違う）」でもないとき。
function followMode(last, sn, p) {
  if (!$("rAutoFollow").checked || !last || !last.railSnap || !p) {
    return null;
  }
  let rs = last.railSnap;
  // 線路の真上（分岐・延長）が優先
  if (sn && sn.k === 0) {
    return null;
  }
  // 分岐の点（線路の上）から：カーソルが同じ線路の平行線にあれば、その平行線へなめらかに出て沿って走らせる（側線）
  if (rs.k === 0 && !rs.followK) {
    if (sn && sn.k >= 1 && rs.cid && sn.h.c.ids[0] === rs.cid) {
      return autoFollowTo(last, p, {
        k: sn.k
      });
    } else {
      return null;
    }
  }
  if (!(rs.k >= 1) && !rs.followK) {
    return null;
  }
  let r = autoFollowTo(last, p);
  if (r) {
    // 別の線路を基準にした吸着（遠くの操車場など）では乗り換えない
    // カーソルが、たどっている線路の別の平行線に吸着している（終点とずれている）なら、その平行線へ乗り換える。
    return sn && sn.k >= 1 && sn.h.c.ids[0] === r.cid && Math.hypot(r.end.x - sn.x, r.end.z - sn.z) > Math.max(1, sn.gap * 0.3) && autoFollowTo(last, p, {
      k: sn.k
    }) || r;
  } else {
    return null;
  }
}

function updateRailCursor(p) {
  disposeChildren(railCursor);
  snapGhost.visible = false;
  canvas.style.cursor = "";
  state.lastHover = p;
  if (p && railFree()) {
    railCursor.visible = false;
    $("coords").textContent = `\u270B \u5438\u7740\u306A\u3057\uFF08\u81EA\u7531\u306B\u70B9\u3092\u6253\u3064\uFF09\u3000X ${p.x.toFixed(1)}  Y ${p.y.toFixed(1)}  Z ${p.z.toFixed(1)}`;
    return;
  }
  let sn = railSnapAt(p);
  if (!sn) {
    railCursor.visible = false;
    return;
  }
  let {
    h,
    gap
  } = sn;
  let P = h.c.P;
  // 近くの区間（前後 80 m）の平行線を k=1〜3 の両側に
  let cum = [0];
  for (let i = 1; i < P.length; i++) {
    cum.push(cum[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][2] - P[i - 1][2]));
  }
  let s0 = cum[h.i] + (cum[h.i + 1] - cum[h.i]) * h.u;
  if ($("rGatch").checked) {
    for (let side of [-1, 1]) {
      for (let k = 1; k <= 3; k++) {
        let L = [];
        for (let i = 0; i < P.length; i++) {
          if (Math.abs(cum[i] - s0) > 80) {
            continue;
          }
          let nn = chainNormal(P, i);
          L.push(P[i][0] + nn[0] * side * k * gap, P[i][1] - NEWTRACK.rpAboveBed + 0.4, P[i][2] + nn[1] * side * k * gap);
        }
        if (L.length < 6) {
          continue;
        }
        let g = new THREE.BufferGeometry();
        g.setAttribute("position", new THREE.Float32BufferAttribute(L, 3));
        let ln = new THREE.Line(g, sn.k === k && side === h.side ? MAT_GRID_ON : MAT_GRID);
        ln.renderOrder = 9;
        railCursor.add(ln);
      }
    }
  }
  railCursor.visible = true;
  // 隣の線路に沿って走らせている途中：吸着先は自動追従の終点
  let last = state.roadPoints[state.roadPoints.length - 1];
  {
    let r = followMode(last, sn, p);
    if (r) {
      snapGhost.material.color.set(9305994);
      snapGhost.scale.setScalar(Math.max(1.5, camera.position.distanceTo(controls.target) / 60));
      snapGhost.position.set(r.end.x, r.end.y + 0.5, r.end.z);
      snapGhost.visible = true;
      canvas.style.cursor = "copy";
      $("coords").textContent = `\u21E2 \u96A3\u306E\u7DDA\u8DEF\u306B\u6CBF\u3063\u3066\u81EA\u52D5\u3067\u8D70\u3089\u305B\u308B\uFF1A\u7D04 ${r.length.toFixed(0)} m\uFF08\u96A3\u306E\u7DDA\u8DEF\u304B\u3089 ${(r.k * last.railSnap.gap).toFixed(1)} m\uFF09`;
      return;
    }
  }
  if (!(sn.k < 0)) {
    snapGhost.material.color.set(sn.k === 0 ? 16769357 : 5231615);
    snapGhost.scale.setScalar(Math.max(1.5, camera.position.distanceTo(controls.target) / 60) * (sn.k === 0 ? 1.4 : 1));
    snapGhost.position.set(sn.x, sn.y + 0.5, sn.z);
    snapGhost.visible = true;
    canvas.style.cursor = "copy";
    $("coords").textContent = sn.cont ? `\u23E9 \u7DDA\u8DEF\u306E\u7AEF\uFF08\u59CB\u70B9\u30FB\u7D42\u70B9\u306B\u3059\u308B\u3068\u3001\u3053\u3053\u304B\u3089\u5EF6\u9577\uFF09\u3000X ${sn.x.toFixed(1)}  Y ${sn.y.toFixed(1)}  Z ${sn.z.toFixed(1)}` : sn.k === 0 ? `\u{1F500} \u65E2\u5B58\u306E\u7DDA\u8DEF\u306E\u4E0A\uFF08\u59CB\u70B9\u30FB\u7D42\u70B9\u306A\u3089\u5206\u5C90\uFF09\u3000X ${sn.x.toFixed(1)}  Y ${sn.y.toFixed(1)}  Z ${sn.z.toFixed(1)}` : `\u{1F686} \u5E73\u884C\u7DDA\u306B\u5438\u7740\uFF1A\u96A3\u306E\u7DDA\u8DEF\u304B\u3089 ${(sn.k * gap).toFixed(1)} m\u3000X ${sn.x.toFixed(1)}  Y ${sn.y.toFixed(1)}  Z ${sn.z.toFixed(1)}`;
  }
}

function addTrackPointX(p, alt = false) {
  if (!state.terrain) {
    setStatus("このタイルには編集できる地形メッシュがありません");
    return;
  }
  // 吸着なし：クリックした位置にそのまま（平行線・分岐・延長・自動追従をしない）
  if (alt || railFree()) {
    let n0 = state.roadPoints.length;
    addRoadPoint(p, null, {});
    if (state.roadPoints.length > n0) {
      state.roadPoints[state.roadPoints.length - 1].free = true;
      setStatus("吸着なしで点を打ちました（既存の線路の近くでも、分岐・平行線にはしません）");
    }
    return;
  }
  let sn = railSnapAt(p);
  let P = state.roadPoints;
  let i = P.length;
  let last0 = P[P.length - 1];
  // 隣の線路に沿って走らせている途中は、平行線の吸着より自動追従を優先（線路の真上＝分岐・延長だけは別）
  let following = !!followMode(last0, sn, p);
  if (sn && sn.k >= 0 && !following) {
    let g = groundAt(sn.x, sn.z);
    let t = g !== null && sn.y - g > 4 ? "elevated" : "ground";
    let rs = {
      k: sn.k,
      gap: sn.gap,
      side: sn.h.side,
      cid: sn.h.c.ids[0]
    };
    // 端から延長するとき：延長する線路のとなりに、平行な線路（間隔×k）があれば、その線路に沿って自動で走らせる
    if (sn.cont) {
      let others = cachedChains().filter(c => c !== sn.h.c);
      let nb = others.length ? nearestOnChains(others, sn.x, sn.z) : null;
      if (nb) {
        let kk = Math.round(nb.d / sn.gap);
        if (kk >= 1 && kk <= 3 && Math.abs(nb.d - kk * sn.gap) < Math.min(1.6, sn.gap * 0.4)) {
          rs.followK = kk;
          rs.followSkip = sn.h.c.ids.slice();
        }
      }
    }
    P.push({
      x: sn.x,
      y: sn.y,
      z: sn.z,
      surfY: sn.y,
      type: t,
      railSnap: rs
    });
    state.roadSel = i;
    setStatus(sn.cont ? "線路の端に点を打ちました（始点・終点にすると、そこから延長します）" : sn.k === 0 ? i === 0 ? "既存の線路の上に始点を打ちました（ここで分岐します）" : "既存の線路の上に点を打ちました（終点にすると分岐になります）" : `\u5E73\u884C\u7DDA\u306B\u5438\u7740\u3057\u307E\u3057\u305F\uFF08\u96A3\u306E\u7DDA\u8DEF\u304B\u3089 ${(sn.k * sn.gap).toFixed(1)} m\u30FB\u9AD8\u3055\u3082\u96A3\u306E\u7DDA\u8DEF\u306B\u305D\u308D\u3048\u307E\u3059\uFF09`);
    updateRoadPreview();
    return;
  }
  // 隣の線路に沿って自動で走らせる：前の点が平行線に乗っていれば、遠くをクリックしても、隣の線路のつながりに沿った平行線の上に点を置き、間を自動で埋める
  let last = P[P.length - 1];
  {
    let r = followMode(last, sn, p);
    if (r) {
      let grp = Date.now();
      let kk = r.k;
      for (let q of r.mid) {
        let pv = P[P.length - 1];
        if (!pv || !(Math.hypot(q.x - pv.x, q.z - pv.z) < 0.5)) {
          P.push({
            ...q,
            auto: grp,
            railSnap: {
              k: kk,
              gap: last.railSnap.gap,
              side: r.side,
              cid: r.cid
            }
          });
        }
      }
      let g = groundAt(r.end.x, r.end.z);
      let t = g !== null && r.end.y - g > 4 ? "elevated" : "ground";
      P.push({
        ...r.end,
        surfY: r.end.y,
        type: t,
        railSnap: {
          k: kk,
          gap: last.railSnap.gap,
          side: r.side,
          cid: r.cid
        },
        autoEnd: grp
      });
      state.roadSel = P.length - 1;
      setStatus(`\u96A3\u306E\u7DDA\u8DEF\u306B\u6CBF\u3063\u3066 ${r.length.toFixed(0)} m \u81EA\u52D5\u3067\u5F15\u304D\u307E\u3057\u305F\uFF08\u96A3\u306E\u7DDA\u8DEF\u304B\u3089 ${(kk * last.railSnap.gap).toFixed(1)} m\uFF09`);
      updateRoadPreview();
      return;
    }
  }
  addRoadPoint(p, null, {});
}

// 前の点（平行線の上）から、クリックした位置のそばの線路まで、隣の線路の道筋をたどって平行にずらした点の並び
function autoFollowTo(last, p, ov = null) {
  let skip = new Set(last.railSnap.followSkip || []);
  // 延長のときは、延長する線路そのものはたどらない。ただし分岐の点（隣の線路とも共有する端の 1 点）だけが重なる線路は外さない（外すと隣の本線が消えて、別の路線をたどってしまう）
  let chs = cachedChains().filter(c => c.ids.filter(id => skip.has(id)).length < 2);
  if (!chs.length) {
    return null;
  }
  let NT = NEWTRACK;
  let k0 = last.railSnap.followK || last.railSnap.k;
  let k = ov ? ov.k : k0;
  let gap = last.railSnap.gap;
  // 始まり：前の点が吸着した線路（覚えていれば）。終わり：カーソルから、間隔×k にいちばん近い線路（近くの別の線路に引っぱられないように）
  let own = last.railSnap.cid ? chs.find(c => c.ids[0] === last.railSnap.cid) : null;
  let ha = nearestOnChains(own ? [own] : chs, last.x, last.z);
  if (!ha) {
    return null;
  }
  // 遠くの別の線路を「間隔がちょうど合う」という理由で選ぶと、延長のときに隣の路線へ飛んでしまう
  // それ以外は、カーソルにいちばん近い線路（ほぼ同じ近さの線路が何本かあれば、間隔×k に合うもの）。
  // 終わり：まず、たどり始めた線路そのもの（カーソルがその線路の横、平行線の幅＋12 m 以内で、端より先でなければ）。
  let hb = null;
  {
    let h = nearestOnChains([ha.c], p.x, p.z);
    let nP = ha.c.P.length;
    if (h && h.d <= k * gap + 12 && (h.i !== 0 || !(h.u <= 0.001)) && (!(h.i >= nP - 2) || !(h.u >= 0.999))) {
      hb = h;
    }
  }
  if (!hb) {
    let all = chs.map(c => nearestOnChains([c], p.x, p.z)).filter(h => h && h.d <= 80);
    let d0 = Math.min(...all.map(h => h.d));
    let sc = Infinity;
    for (let h of all) {
      if (h.d > d0 + 3) {
        continue;
      }
      let s = Math.abs(h.d - k * gap);
      if (s < sc) {
        sc = s;
        hb = h;
      }
    }
  }
  if (!hb || hb.d > 80) {
    return null;
  }
  let route = routeOnTracks(chs, ha, hb);
  if (!route || route.length < 2) {
    return null;
  }
  let side0 = Math.sign((route[1][0] - route[0][0]) * (last.z - route[0][2]) - (route[1][2] - route[0][2]) * (last.x - route[0][0])) || 1;
  let nR = route.length;
  let side = ov ? Math.sign((route[nR - 1][0] - route[nR - 2][0]) * (p.z - route[nR - 2][2]) - (route[nR - 1][2] - route[nR - 2][2]) * (p.x - route[nR - 2][0])) || 1 : side0;
  let off = shiftLine(route, side * k * gap);
  // 別の平行線へ乗り換えるとき：ずれの差に応じた長さ（25 m 以上）は中間点を置かず、なめらかに寄せる
  let dOff = Math.abs(side * k - side0 * k0) * gap;
  let trans = dOff > 0.1 ? Math.max(25, dOff * 6) : 0;
  let cumR = [0];
  for (let i = 1; i < nR; i++) {
    cumR.push(cumR[i - 1] + Math.hypot(route[i][0] - route[i - 1][0], route[i][2] - route[i - 1][2]));
  }
  // 短すぎて乗り換えられない
  if (trans && cumR[nR - 1] < trans + 5) {
    return null;
  }
  // 前の点の、隣の道床からの高さの差を保つ
  let dy = last.y - (ha.y - NT.rpAboveBed);
  let mid = [];
  let gh = (x, z) => groundAt(x, z);
  // 延長・分岐の点（その先 8 m は自動でまっすぐ出す）のすぐ近くには中間点を置かない
  let near0 = last.railSnap.k === 0 ? 12 : 2;
  for (let i = 1; i < route.length - 1; i++) {
    if (cumR[i] < trans || Math.hypot(route[i][0] - last.x, route[i][2] - last.z) < near0 + k * gap * 0 || Math.hypot(off[i][0] - last.x, off[i][2] - last.z) < near0) {
      continue;
    }
    let y = route[i][1] - NT.rpAboveBed + dy;
    let g = gh(off[i][0], off[i][2]);
    mid.push({
      x: off[i][0],
      y,
      z: off[i][2],
      surfY: y,
      type: g !== null && y - g > 4 ? "elevated" : "ground",
      gatch: true
    });
  }
  let e = off[off.length - 1];
  let ey = route[route.length - 1][1] - NT.rpAboveBed + dy;
  let len = 0;
  for (let i = 1; i < route.length; i++) {
    len += Math.hypot(route[i][0] - route[i - 1][0], route[i][2] - route[i - 1][2]);
  }
  return {
    mid,
    end: {
      x: e[0],
      y: ey,
      z: e[2]
    },
    length: len,
    k,
    side,
    cid: hb.c.ids[0]
  };
}
$("railUndo").onclick = async () => {
  undoRails();
  await polesAfterEdit();
};
// ---------------------------------------------------------------------------
// モード切り替え
// ---------------------------------------------------------------------------
state.mode = "stamp";
const HELP = {
  stamp: $("help").innerHTML,
  road: `<b>\u8996\u70B9</b> \u5DE6\u30C9\u30E9\u30C3\u30B0:\u56DE\u8EE2 / \u53F3\u30C9\u30E9\u30C3\u30B0:\u5E73\u884C\u79FB\u52D5 / \u30DB\u30A4\u30FC\u30EB:\u30BA\u30FC\u30E0 / \u30C0\u30D6\u30EB\u30AF\u30EA\u30C3\u30AF:\u305D\u3053\u3092\u6CE8\u8996<br>
    <b>\u9053\u8DEF</b> \u30AF\u30EA\u30C3\u30AF:\u70B9\u3092\u8FFD\u52A0\u30FB\u7403\u3092\u9078\u629E / T:\u5730\u8868\u21D4\u9AD8\u67B6 / PageUp\u30FBPageDown:\u9AD8\u3055 \xB11m\uFF08Shift \xB15m\uFF09 / Delete:\u9078\u3093\u3060\u70B9\u3092\u6D88\u3059 / Enter:\u751F\u6210 / Ctrl+Z:\u9053\u8DEF\u3092\u53D6\u308A\u6D88\u3059 / Esc:\u9078\u629E\u89E3\u9664\u2192\u5168\u6D88\u53BB<br>
    <b>\u7DDA\u306E\u8272</b> \u9EC4:\u9053\u8DEF\u306E\u4E2D\u5FC3 / \u6A59:\u8DEF\u80A9\u306E\u7AEF / <span style="color:#4fd3ff">\u6C34\u8272:\u9AD8\u67B6</span> / <span style="color:#ff6a5a">\u8D64:\u5236\u9650\u3092\u8D85\u3048\u308B\u533A\u9593</span> / \u767D\u3044\u7403:\u5730\u8868\u306E\u70B9\u30FB\u6C34\u8272\u306E\u7403:\u9AD8\u67B6\u306E\u70B9`,
  terrain: `<b>\u8996\u70B9</b> Ctrl\uFF0B\u5DE6\u30C9\u30E9\u30C3\u30B0:\u56DE\u8EE2 / \u53F3\u30C9\u30E9\u30C3\u30B0:\u5E73\u884C\u79FB\u52D5 / \u30DB\u30A4\u30FC\u30EB:\u30BA\u30FC\u30E0<br>
    <b>\u5730\u5F62</b> \u5DE6\u30C9\u30E9\u30C3\u30B0:\u30D6\u30E9\u30B7 / Alt\uFF0B\u30AF\u30EA\u30C3\u30AF:\u5E73\u5766\u306B\u3059\u308B\u9AD8\u3055\u30FB\u5857\u308B\u8272\u3092\u62FE\u3046 / [ ]:\u30D6\u30E9\u30B7\u306E\u534A\u5F84 / 1\u301C4:\u76DB\u308B\u30FB\u4E0B\u3052\u308B\u30FB\u5E73\u5766\u30FB\u306A\u3089\u3059 / Ctrl+Z:\u53D6\u308A\u6D88\u3059<br>
    <b>\u88DC\u4FEE</b> 5:\u9802\u70B9\u3092\u52D5\u304B\u3059\uFF08\u30C9\u30E9\u30C3\u30B0\u3067\u4E0A\u4E0B\u30FBShift \u3067\u6C34\u5E73\u30FBPageUp/PageDown\uFF09 / 6:\u8FBA\u3092\u5206\u5272 / 7:\u9762\u3092\u57CB\u3081\u308B\uFF08\u8FBA 3 \u672C\u3001\u307E\u305F\u306F 2 \u672C\uFF0BEnter\uFF09 / 8:\u9762\u3092\u5857\u308B / Esc:\u9078\u629E\u89E3\u9664`
};
HELP.railDraw = "<b>視点</b> 左ドラッグ:回転 / 右ドラッグ:平行移動 / ホイール:ズーム / ダブルクリック:そこを注視<br><b>線路</b> クリック:点を追加・球を選択 / T:地表⇔高架 / PageUp・PageDown:高さ ±1m（Shift ±5m） / Delete:選んだ点を消す / Enter:生成 / Ctrl+Z:取り消す / Esc:選択解除→全消去<br><b>吸着</b> 既存の線路の近く：水色の平行線（複線・並行線路）へ吸着／線路の上：黄色の輪で分岐";
HELP.plat = "<b>視点</b> 左ドラッグ:回転 / 右ドラッグ:平行移動 / ホイール:ズーム / ダブルクリック:そこを注視<br><b>ホーム</b> クリック:点を追加（線路の横に吸着） / 右クリック・Delete:最後の点を消す / Enter:設置 / Ctrl+Z:取り消す / Esc:点を全消去";
HELP.rail = "<b>視点</b> 左ドラッグ:回転 / 右ドラッグ:平行移動 / ホイール:ズーム / ダブルクリック:そこを注視<br><b>鉄道</b> 右の欄の「線路を置き換える」で、表示中のタイルの線路に Sgauge 形のレール・枕木を敷きます（RailPoint も上げます）";
HELP.gim = `<b>\u8996\u70B9</b> \u5DE6\u30C9\u30E9\u30C3\u30B0:\u56DE\u8EE2 / \u53F3\u30C9\u30E9\u30C3\u30B0:\u5E73\u884C\u79FB\u52D5 / \u30DB\u30A4\u30FC\u30EB:\u30BA\u30FC\u30E0 / \u30C0\u30D6\u30EB\u30AF\u30EA\u30C3\u30AF:\u305D\u3053\u3092\u6CE8\u8996<br>
    <b>\u4ED5\u639B\u3051</b> \u53F3\u306E\u4E00\u89A7\u304B\u3089\u9078\u3076 \u2192 \u30AF\u30EA\u30C3\u30AF\u3067\u7F6E\u304F / R\u30FBQ\u30FBE:\u56DE\u8EE2 / Esc\u30FB\u53F3\u30AF\u30EA\u30C3\u30AF:\u7D42\u4E86<br>
    <b>\u9078\u629E</b> \u30AF\u30EA\u30C3\u30AF:\u9078\u3076\uFF08\u9078\u3093\u3067\u3044\u308B\u3082\u306E\u306F\u901A\u308A\u629C\u3051\u3066\u5965\u3092\u9078\u3076\uFF09 / Shift\uFF0B\u30AF\u30EA\u30C3\u30AF:\u8FFD\u52A0\u30FB\u5916\u3059 / Shift\uFF0B\u30C9\u30E9\u30C3\u30B0:\u56F2\u3093\u3067\u9078\u3076 / \u30B9\u30A4\u30C3\u30C1\u3092\u9078\u3093\u3067 Alt\uFF0B\u30AF\u30EA\u30C3\u30AF:\u64CD\u4F5C\u3059\u308B\u6249\u30FB\u7167\u660E\u3092\u8DB3\u3059\u30FB\u5916\u3059<br>
    <b>\u9078\u629E\u4E2D</b> \u77E2\u5370:\u6C34\u5E73\u79FB\u52D5 / PgUp\u30FBPgDn:\u4E0A\u4E0B / Q\u30FBE:\u56DE\u8EE2 / Del:\u524A\u9664 / Ctrl+D:\u8907\u88FD / Ctrl+Z:\u5143\u306B\u623B\u3059`;
function setMode(m) {
  if (state.mode === m) {
    return;
  }
  state.mode = m;
  exitStamp();
  select(null);
  exitGimPlace();
  $("modeStamp").classList.toggle("on", m === "stamp");
  $("modeGim").classList.toggle("on", m === "gim");
  $("gimPane").hidden = m !== "gim";
  $("railPane").hidden = m !== "rail";
  $("modeRail").classList.toggle("on", m === "rail");
  $("modeRoad").classList.toggle("on", m === "road");
  $("assetPane").style.display = m === "stamp" ? "" : "none";
  $("inspector").style.display = m === "stamp" || m === "gim" ? "" : "none";
  $("roadPane").hidden = m !== "road";
  $("terrPane").hidden = m !== "terrain";
  updateRailGuide();
  if (typeof drawRepair == "function") {
    drawRepair();
  }
  drawRailTags();
  $("modeTerrain").classList.toggle("on", m === "terrain");
  brushCursor.visible = false;
  $("stampOpts").style.display = m === "stamp" || m === "gim" ? "" : "none";
  state.vanSel = null;
  updateGimVis();
  drawGimAux();
  drawVanilla();
  renderGimProps(true);
  $("help").innerHTML = HELP[m];
  if (m !== "rail" && state.railDraw) {
    setRailDraw(false);
  }
  if (m !== "rail" && state.platDraw) {
    setPlatDraw(false);
  }
  roadGroup.visible = drawing();
  let badge = $("modeBadge");
  if (m === "road") {
    badge.style.display = "block";
    badge.textContent = "道路モード：地形をクリックして点を打つ";
  } else if (m === "terrain") {
    badge.style.display = "block";
    badge.textContent = "地形モード：左ドラッグでブラシ（Ctrl＋ドラッグで視点）";
  } else if (m === "rail") {
    badge.style.display = "block";
    badge.textContent = state.railDraw ? "鉄道モード：地形をクリックして線路の点を打つ" : "鉄道モード：「線路を引く」か、既存の線路の置き換え";
  } else if (m === "gim") {
    badge.style.display = "block";
    badge.textContent = "仕掛けモード：右の一覧から選んで置く／置いたものをクリックで選ぶ";
  } else {
    badge.style.display = "none";
  }
  if (m === "road") {
    ensureTerrainSoup().then(refreshTerrainView).catch(e => setStatus(e.message));
  }
  if (m === "terrain") {
    ensureTerrainSoup().then(() => {
      if (!tileGroup.children.some(o => o.userData.terrain)) {
        showTerrain();
      }
      updateTerrInfo();
    }).catch(e => setStatus(e.message));
  }
}
$("modeTerrain").onclick = () => setMode("terrain");
$("modeStamp").onclick = () => setMode("stamp");
$("modeRoad").onclick = () => setMode("road");
$("modeGim").onclick = () => setMode("gim");
$("modeRail").onclick = () => setMode("rail");
// ---------------------------------------------------------------------------
// 地形（道路で編集する対象）
// ---------------------------------------------------------------------------
function identifyTerrain(items) {
  let tile = state.tile.name.toLowerCase();
  let re = new RegExp(`sw_roads/${tile.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}_r[0-9a-z]+(_\\d+)?\\.mesh$`, "i");
  let stat = items.filter(i => !i.id.startsWith("stamp_"));
  let t = stat.filter(i => re.test(i.file));
  if (!t.length) {
    t = stat.filter(i => baseName(i.file).toLowerCase() === tile);
  }
  if (!t.length) {
    let best = null;
    let area = 0;
    for (let o of tileGroup.children) {
      if (!o.isMesh) {
        continue;
      }
      let bb = new THREE.Box3().setFromObject(o);
      let sz = bb.getSize(new THREE.Vector3());
      if (sz.x * sz.z > area) {
        area = sz.x * sz.z;
        best = o;
      }
    }
    if (best) {
      t = stat.filter(i => i.id === best.userData.id);
    }
  }
  state.terrain = t.length ? {
    items: t,
    soup: null,
    modified: false,
    prev: null,
    idx: null
  } : null;
  if (state.terrain) {
    state.terrain.parts = [{
      name: state.tile.name,
      path: state.tile.path,
      items: t,
      ox: 0,
      oz: 0,
      primary: true
    }];
  }
  updateTilePanel();
}

// 隣のタイルの地形メッシュを見つける（道路を保存済みならそれ、なければタイル名と同じメッシュ）
function findTerrainItems(name, items) {
  let re = new RegExp(`sw_roads/${name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}_r[0-9a-z]+(_\\d+)?\\.mesh$`, "i");
  let stat = items.filter(i => !i.id.startsWith("stamp_"));
  let t = stat.filter(i => re.test(i.file));
  if (!t.length) {
    t = stat.filter(i => baseName(i.file).toLowerCase() === name.toLowerCase());
  }
  return t;
}

function parseMeshRaw(buf) {
  let dv = new DataView(buf);
  let nv = dv.getUint16(8, true);
  let o = 14;
  let pos = new Float32Array(nv * 3);
  let col = new Uint8Array(nv * 3);
  let nor = new Float32Array(nv * 3);
  for (let i = 0; i < nv; i++, o += 28) {
    for (let a = 0; a < 3; a++) {
      pos[i * 3 + a] = dv.getFloat32(o + a * 4, true);
      nor[i * 3 + a] = dv.getFloat32(o + 16 + a * 4, true);
      col[i * 3 + a] = dv.getUint8(o + 12 + a);
    }
  }
  let ni = dv.getUint32(o, true);
  o += 4;
  let idx = new Uint16Array(buf.slice(o, o + ni * 2));
  return {
    pos,
    col,
    nor,
    idx
  };
}

// タイル 1 枚分の地形（＋保存済みのシャドウ）の三角形を、そのタイルの位置（ox, oz）にずらして P/C/N に足す
async function partTris(part, P, C, N) {
  let v = new THREE.Vector3();
  let m = new THREE.Matrix4();
  let nm = new THREE.Matrix3();
  part.missing = [];
  for (let it of part.items) {
    // ファイルが無い（一覧が古い・消えた）：その分は飛ばす
    let ent = getEntry(it.file);
    if (!ent) {
      part.missing.push(it.file);
      continue;
    }
    let raw = parseMeshRaw(await (await ent.get()).arrayBuffer());
    m.fromArray(it.te);
    nm.getNormalMatrix(m);
    for (let i = 0; i < raw.idx.length; i++) {
      let j = raw.idx[i] * 3;
      v.set(raw.pos[j], raw.pos[j + 1], raw.pos[j + 2]).applyMatrix4(m);
      P.push(v.x + part.ox, v.y, v.z + part.oz);
      v.set(raw.nor[j], raw.nor[j + 1], raw.nor[j + 2]).applyMatrix3(nm).normalize();
      N.push(v.x, v.y, v.z);
      C.push(raw.col[j], raw.col[j + 1], raw.col[j + 2]);
    }
  }
  // 前に保存した道路のシャドウ（当たり判定だけの箱）を読み戻す
  for (let it of part.items) {
    let mm = it.file.match(/^(meshes\/sw_roads\/.+_r[0-9a-z]+)\.mesh$/i);
    let e = mm && getEntry(mm[1] + "_shadow.mesh");
    if (!e) {
      continue;
    }
    let raw = parseMeshRaw(await (await e.get()).arrayBuffer());
    for (let i = 0; i < raw.idx.length; i++) {
      let j = raw.idx[i] * 3;
      P.push(raw.pos[j] + part.ox, raw.pos[j + 1], raw.pos[j + 2] + part.oz);
      N.push(raw.nor[j], raw.nor[j + 1], raw.nor[j + 2]);
      C.push(raw.col[j], raw.col[j + 1], raw.col[j + 2]);
    }
  }
}

// 三角形がどのタイルのものか：重心が入っているタイル（どれにも入らなければいちばん近いタイル）
function ownerOfTris(T) {
  let p = T.soup.pos;
  let n = p.length / 9;
  let own = new Uint8Array(n);
  let parts = T.parts;
  if (parts.length === 1) {
    return own;
  }
  for (let t = 0; t < n; t++) {
    let o = t * 9;
    let x = (p[o] + p[o + 3] + p[o + 6]) / 3;
    let z = (p[o + 2] + p[o + 5] + p[o + 8]) / 3;
    let best = 0;
    let bd = Infinity;
    parts.forEach((pt, k) => {
      let d = Math.max(Math.abs(x - pt.ox), Math.abs(z - pt.oz));
      if (d < bd) {
        bd = d;
        best = k;
      }
    });
    own[t] = best;
  }
  return own;
}

async function ensureTerrainSoup() {
  let T = state.terrain;
  if (!T) {
    throw new Error("このタイルには編集できる地形メッシュが見つかりません");
  }
  if (T.soup) {
    return T.soup;
  } else {
    T._soupP ||= buildTerrainSoup(T).finally(() => {
      T._soupP = null;
    });
    return T._soupP;
  }
}

async function buildTerrainSoup(T) {
  setStatus("地形を準備しています…");
  let P = [];
  let C = [];
  let N = [];
  for (let part of T.parts) {
    await partTris(part, P, C, N);
  }
  T.soup = {
    pos: new Float32Array(P),
    col: new Uint8Array(C),
    nor: new Float32Array(N)
  };
  T.idx = TerrainIndex.ground(T.soup);
  T.base = T.base || soupStats(T.soup);
  updateMeshStats();
  setStatus(`\u5730\u5F62\u3092\u6E96\u5099\u3057\u307E\u3057\u305F\uFF08\u4E09\u89D2\u5F62 ${P.length / 9 | 0} \u679A\uFF09\u3002\u5730\u5F62\u3092\u30AF\u30EA\u30C3\u30AF\u3057\u3066\u70B9\u3092\u6253\u3063\u3066\u304F\u3060\u3055\u3044\u3002`);
  return T.soup;
}

function geometryFromSoup(soup) {
  let n = soup.pos.length / 3;
  let pos = new Float32Array(n * 3);
  let col = new Float32Array(n * 3);
  let nor = new Float32Array(n * 3);
  // 巻き順を three.js 向けに入れ替え
  for (let t = 0; t < n; t += 3) {
    for (let [dst, src] of [[0, 0], [1, 2], [2, 1]]) {
      let d = (t + dst) * 3;
      let s2 = (t + src) * 3;
      for (let a = 0; a < 3; a++) {
        pos[d + a] = soup.pos[s2 + a];
        nor[d + a] = soup.nor[s2 + a];
        col[d + a] = SRGB2LIN[soup.col[s2 + a]];
      }
    }
  }
  let g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  g.setAttribute("color", new THREE.BufferAttribute(col, 3));
  g.setAttribute("normal", new THREE.BufferAttribute(nor, 3));
  g.addGroup(0, n, 0);
  g.computeBoundingBox();
  g.computeBoundingSphere();
  return g;
}

function showTerrain() {
  let T = state.terrain;
  let ids = new Set(T.items.map(i => i.id));
  tileGroup.children.filter(o => o.isMesh && (ids.has(o.userData.id) || o.userData.terrain)).forEach(o => {
    tileGroup.remove(o);
    if (o.userData.terrain) {
      o.geometry.dispose();
    }
  });
  let vs = T.soup;
  if (T.hidden && T.hidden.size) {
    let own = ownerOfTris(T);
    let hid = new Set(T.parts.map((p, k) => T.hidden.has(p.name) ? k : -1));
    vs = filterSoup(T.soup, t => !hid.has(own[t]));
  }
  let mesh = new THREE.Mesh(geometryFromSoup(visualSoup(vs)), [matTerrain, matGlass]);
  mesh.userData = {
    id: T.items[0].id,
    file: "(編集中の地形)",
    terrain: true
  };
  tileGroup.add(mesh);
  updateShadowView();
  if ($("wireOn").checked) {
    updateWire();
  }
}

const shadowGroup = new THREE.Group();
root.add(shadowGroup);
const MAT_SHADOW = new THREE.MeshBasicMaterial({
  color: 16727295,
  transparent: true,
  opacity: 0.4,
  depthWrite: false,
  side: THREE.DoubleSide,
  polygonOffset: true,
  polygonOffsetFactor: -2,
  polygonOffsetUnits: -4
});
function updateShadowView() {
  disposeChildren(shadowGroup);
  let T = state.terrain;
  if (!T || !T.soup || !$("rPhysView").checked) {
    return;
  }
  let sh = shadowSoup(T.soup);
  if (!sh.pos.length) {
    return;
  }
  let g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(sh.pos, 3));
  shadowGroup.add(new THREE.Mesh(g, MAT_SHADOW));
}
$("rPhysView").onchange = updateShadowView;
// メッシュ表示：タイルのメッシュ（編集中の地形を含む）の三角形の辺を重ねる
const MAT_WIRE = new THREE.MeshBasicMaterial({
  color: 1053720,
  wireframe: true,
  transparent: true,
  opacity: 0.45,
  depthWrite: false
});
function updateWire() {
  tileGroup.traverse(o => {
    if (o.userData.wire && o.parent) {
      o.parent.remove(o);
    }
  });
  if (!$("wireOn").checked) {
    return;
  }
  let meshes = [];
  tileGroup.traverse(o => {
    if (o.isMesh && !o.userData.wire) {
      meshes.push(o);
    }
  });
  for (let o of meshes) {
    let w = new THREE.Mesh(o.geometry, MAT_WIRE);
    w.userData.wire = true;
    w.renderOrder = 2;
    w.raycast = () => {};
    o.add(w);
  }
}
$("wireOn").onchange = updateWire;
$("contourOn").onchange = async () => {
  contourU.uOn.value = $("contourOn").checked ? 1 : 0;
  // 等高線は編集用にまとめた地形に描くので、まだなければ用意する
  if ($("contourOn").checked) {
    await refreshTerrainView();
  }
};
// 等高線・道路の記録（紫の線）を、今の地形に合わせて出し直す（タイルを開いた直後や道路モードに入ったとき）
async function refreshTerrainView() {
  let T = state.terrain;
  if (!!T && (!!$("contourOn").checked || state.mode === "road")) {
    try {
      await ensureTerrainSoup();
    } catch {
      return;
    }
    if (T === state.terrain) {
      // 等高線は編集用にまとめた地形のメッシュに描くので、元のメッシュのままなら差し替える
      if ($("contourOn").checked && !tileGroup.children.some(o => o.userData.terrain)) {
        showTerrain();
      }
      if (state.mode === "road") {
        updateRoadPreview();
      }
    }
  }
}

// 頂点・三角形の数（見た目）と、当たり判定の三角形の数（128m の区画ごとの最大も）
function soupStats(soup) {
  let vis = visualSoup(soup);
  let ph = writePhys(soup);
  return {
    vTris: vis.pos.length / 9,
    verts: vis.pos.length / 3,
    chunks: Math.ceil(vis.pos.length / 3 / 65520),
    pTris: ph.tris,
    pParts: ph.parts,
    pMax: ph.maxPart
  };
}

function updateMeshStats() {
  let T = state.terrain;
  let el = $("rStats");
  if (!T || !T.soup || !T.base) {
    el.textContent = "";
    return;
  }
  let a = T.base;
  let b = soupStats(T.soup);
  let d = (x, y) => y === x ? "" : `\uFF08${y > x ? "+" : ""}${(y - x).toLocaleString()}\uFF09`;
  // 当たり判定の頂点数は 三角形×3（.phys は三角形ごとに頂点を持つ）。上限は決めず、軽くする方針
  let pv = x => (x * 3).toLocaleString();
  el.textContent = `\u898B\u305F\u76EE: \u9802\u70B9 ${b.verts.toLocaleString()}${d(a.verts, b.verts)} / \u30E1\u30C3\u30B7\u30E5 ${b.chunks} \u500B\uFF086\u4E075\u5343\u9802\u70B9\u3054\u3068\u306B\u5206\u5272\uFF09
\u5F53\u305F\u308A\u5224\u5B9A: \u9802\u70B9 ${pv(b.pTris)}${d(a.pTris * 3, b.pTris * 3)}`;
  el.classList.remove("warn");
}

const roadGroup = new THREE.Group();
roadGroup.visible = false;
root.add(roadGroup);
state.roadPoints = [];
state.roadProblems = new Set();
state.roadSel = -1;
state.nextPointType = "ground";
state.roadLog = [];
// 道路の記録は格子全体の座標（グローバル）で 1 つにまとめて持ち、画面では今のタイルの座標に直して使う
// メガアイランドなど「名前_X_Y」のタイルは 1000m 格子に並ぶ（X が +x、Y が +z 方向）。
const TILE = 1000;
const gridOf = name => {
  let m = /^(.+)_(\d+)_(\d+)$/.exec(name || "");
  if (m) {
    return {
      fam: m[1],
      X: +m[2],
      Y: +m[3]
    };
  } else {
    return null;
  }
};
const tileOff = n => {
  let t = gridOf(n);
  if (t) {
    return [t.X * TILE, t.Y * TILE];
  } else {
    return [0, 0];
  }
};
const logKeyFor = tile => {
  let t = gridOf(tile);
  if (t) {
    return `sw-roads:grid:${t.fam}`;
  } else {
    return "sw-roads:" + tile;
  }
};
const roadsJsonFor = tile => {
  let t = gridOf(tile);
  if (t) {
    return `meshes/sw_roads/${t.fam}_roads.json`;
  } else {
    return `meshes/sw_roads/${tile}_roads.json`;
  }
};
const shiftRec = (r, dx, dz) => dx || dz ? {
  ...r,
  line: r.line.map((v, k) => k % 3 === 0 ? +(v + dx).toFixed(2) : k % 3 === 2 ? +(v + dz).toFixed(2) : v)
} : r;
const logKey = () => logKeyFor(state.tile ? state.tile.name : "");
const toGlobal = list => {
  let [ox, oz] = tileOff(state.tile.name);
  return list.map(r => shiftRec(r, ox, oz));
};
// トンネルの記録（複線トンネルにつなぐため）：中心線 core（点の列）。道路の記録と同じファイルに kind:'tunnel' で入れる
state.tunnels = [];
const shiftTun = (r, dx, dz) => dx || dz ? {
  ...r,
  core: r.core.map(c => ({
    ...c,
    x: +(c.x + dx).toFixed(2),
    z: +(c.z + dz).toFixed(2)
  }))
} : r;
const tunGlobal = () => {
  let [ox, oz] = tileOff(state.tile.name);
  return (state.tunnels || []).map(r => shiftTun(r, ox, oz));
};
function persistRoadLog() {
  try {
    localStorage.setItem(logKey(), JSON.stringify(toGlobal(state.roadLog)));
    localStorage.setItem(logKey() + ":tunnels", JSON.stringify(tunGlobal()));
  } catch {}
}

async function loadRoadLog(token) {
  let tile = state.tile.name;
  let [ox, oz] = tileOff(tile);
  let g = gridOf(tile);
  let list = [];
  let tun = [];
  let add = (arr, dx, dz, saved) => {
    for (let r of arr) {
      if (r.kind === "tunnel") {
        if (!tun.some(x => x.id === r.id)) {
          tun.push({
            ...shiftTun(r, dx, dz),
            saved: saved ?? r.saved
          });
        }
        continue;
      }
      if (!list.some(x => x.id === r.id)) {
        list.push({
          ...shiftRec(r, dx, dz),
          saved: saved ?? r.saved
        });
      }
    }
  };
  try {
    add(JSON.parse(localStorage.getItem(logKey() + ":tunnels") || "[]").filter(r => r.saved), -ox, -oz);
  } catch {}
  // 保存していない道路は、地形を読み直すと消えるので記録からも外す
  try {
    add(JSON.parse(localStorage.getItem(logKey()) || "[]").filter(r => r.saved), -ox, -oz);
  } catch {}
  let e = getEntry(roadsJsonFor(tile));
  if (e) {
    try {
      add(JSON.parse(await (await e.get()).text()), -ox, -oz, true);
    } catch {}
  }
  if (g) {
    // 前の版（タイルごとの記録・タイルの座標）からの引き継ぎ
    try {
      add(JSON.parse(localStorage.getItem("sw-roads:" + tile) || "[]").filter(r => r.saved), 0, 0);
    } catch {}
    let e2 = getEntry(`meshes/sw_roads/${tile}_roads.json`);
    if (e2) {
      try {
        add(JSON.parse(await (await e2.get()).text()), 0, 0, true);
      } catch {}
    }
  }
  if (token === undefined || token === state.loadToken) {
    state.roadLog = list;
    state.tunnels = tun;
    persistRoadLog();
    updateRoadLogInfo();
  }
}

function makeRoadRecord(res, prm) {
  let {
    samples,
    h,
    bridge
  } = res.profile;
  let line = [];
  samples.forEach((sm, i) => line.push(+sm.x.toFixed(2), +h[i].toFixed(2), +sm.z.toFixed(2)));
  let s0 = samples[0];
  let s1 = samples[samples.length - 1];
  return {
    id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6),
    time: new Date().toISOString(),
    preset: $("rPreset").value,
    lane: prm.lane,
    half: prm.lane / 2 + prm.shoulder,
    line,
    br: Array.from(bridge).join(""),
    d0: [+s0.tx.toFixed(5), +s0.tz.toFixed(5)],
    d1: [+s1.tx.toFixed(5), +s1.tz.toFixed(5)],
    saved: false
  };
}

function updateRoadLogInfo() {
  let n = state.roadLog.length;
  let u = state.roadLog.filter(r => !r.saved).length;
  $("rLogInfo").textContent = n ? `\u8A18\u9332\u6E08\u307F\u306E\u9053\u8DEF: ${n} \u672C${u ? `\uFF08\u3046\u3061\u672A\u4FDD\u5B58 ${u}\uFF09` : ""}　端や道路の上をクリックすると吸着します` : "記録済みの道路はありません";
  $("rLogClear").disabled = !n;
}
$("rLogClear").onclick = () => {
  if (confirm(gridOf(state.tile.name) ? "このマップ（" + gridOf(state.tile.name).fam + "）全体の道路の記録（吸着用の点）を消します。地形はそのままです。よろしいですか？" : "このタイルの道路の記録（吸着用の点）を消します。地形はそのままです。よろしいですか？")) {
    state.roadLog = [];
    persistRoadLog();
    updateRoadLogInfo();
    updateRoadPreview();
  }
};
// 分岐点：記録した道路をクリックした位置で 2 本に分ける（両方の端が同じ位置にでき、そこから枝分かれを引ける）
state.splitMode = false;
$("rSplit").onclick = () => {
  state.splitMode = !state.splitMode;
  $("rSplit").classList.toggle("on", state.splitMode);
  setStatus(state.splitMode ? "分岐点：紫の線の上をクリックすると、そこで道路を分けます" : "");
};
function nearestOnLog(p) {
  let best = null;
  state.roadLog.forEach((r, ri) => {
    let L = r.line;
    let m = L.length / 3;
    for (let i = 0; i < m; i++) {
      let d = Math.hypot(L[i * 3] - p.x, L[i * 3 + 2] - p.z);
      if (d < Math.max(4, r.half) && (!best || d < best.d)) {
        best = {
          d,
          ri,
          i
        };
      }
    }
  });
  return best;
}

function splitRoadAt(p) {
  let nb = nearestOnLog(p);
  if (!nb) {
    setStatus("紫の線（記録した道路）の上をクリックしてください");
    return false;
  }
  let r = state.roadLog[nb.ri];
  let m = r.line.length / 3;
  let i = nb.i;
  if (i < 2 || i > m - 3) {
    setStatus("道路の端に近すぎます。端のひし形はそのまま使えます");
    return false;
  }
  let id = Date.now().toString(36);
  let a = {
    ...r,
    id: id + "a",
    line: r.line.slice(0, (i + 1) * 3),
    br: r.br.slice(0, i + 1)
  };
  let b = {
    ...r,
    id: id + "b",
    line: r.line.slice(i * 3),
    br: r.br.slice(i)
  };
  state.roadLog.splice(nb.ri, 1, a, b);
  persistRoadLog();
  updateRoadLogInfo();
  updateRoadPreview();
  setStatus("分岐点を作りました。ひし形をクリックすると、そこから枝分かれの道路を引けます（向きは行き先に合わせて自動で選びます）");
  return true;
}

// クリック位置を既存の道路に吸着：端（優先）→ 中心線の上
function snapToRoads(p) {
  let best = null;
  for (let r of state.roadLog) {
    let L = r.line;
    let m = L.length / 3;
    if (m < 2) {
      continue;
    }
    let R = Math.max(5, r.half + 1);
    for (let k of [0, m - 1]) {
      let d = Math.hypot(L[k * 3] - p.x, L[k * 3 + 2] - p.z);
      if (d < R && (!best || d < best.d)) {
        let k2 = k === 0 ? 1 : m - 2;
        // 外向きの向き：記録した道路の端の接線（なければ端の 2 点から）
        let tx = L[k * 3] - L[k2 * 3];
        let tz = L[k * 3 + 2] - L[k2 * 3 + 2];
        if (k === 0 && r.d0) {
          tx = -r.d0[0];
          tz = -r.d0[1];
        } else if (k === m - 1 && r.d1) {
          tx = r.d1[0];
          tz = r.d1[1];
        }
        let l = Math.hypot(tx, tz) || 1;
        best = {
          kind: "end",
          d,
          x: L[k * 3],
          y: L[k * 3 + 1],
          z: L[k * 3 + 2],
          ox: tx / l,
          oz: tz / l,
          half: r.half,
          bridge: r.br[k] === "1"
        };
      }
    }
  }
  if (best) {
    // 分岐点では同じ位置に端が複数ある：向きの候補を全部集める（行き先に合うものを道路を作るときに選ぶ）
    best.dirs = [];
    for (let r of state.roadLog) {
      let L = r.line;
      let m = L.length / 3;
      if (!(m < 2)) {
        for (let k of [0, m - 1]) {
          if (Math.hypot(L[k * 3] - best.x, L[k * 3 + 2] - best.z) < 0.05) {
            let k2 = k === 0 ? 1 : m - 2;
            let tx = L[k * 3] - L[k2 * 3];
            let tz = L[k * 3 + 2] - L[k2 * 3 + 2];
            let l = Math.hypot(tx, tz) || 1;
            best.dirs.push([tx / l, tz / l]);
            best.half = Math.max(best.half, r.half);
          }
        }
      }
    }
    best.branch = best.dirs.length > 1;
    return best;
  }
  for (let r of state.roadLog) {
    let L = r.line;
    let m = L.length / 3;
    for (let i = 0; i < m - 1; i++) {
      let ax = L[i * 3];
      let az = L[i * 3 + 2];
      let bx = L[i * 3 + 3];
      let bz = L[i * 3 + 5];
      let vx = bx - ax;
      let vz = bz - az;
      let l2 = vx * vx + vz * vz || 1;
      let t = Math.max(0, Math.min(1, ((p.x - ax) * vx + (p.z - az) * vz) / l2));
      let x = ax + vx * t;
      let z = az + vz * t;
      let d = Math.hypot(p.x - x, p.z - z);
      if (d < r.half && (!best || d < best.d)) {
        best = {
          kind: "mid",
          d,
          x,
          z,
          y: L[i * 3 + 1] * (1 - t) + L[i * 3 + 4] * t,
          half: r.half,
          bridge: r.br[i] === "1" && r.br[i + 1] === "1"
        };
      }
    }
  }
  return best;
}

// プリセット（詳しい設定に値を流し込む。値を変えると「カスタム」になる）
const PRESET_FIELDS = {
  lane: "rLane",
  lanes: "rLanes",
  shoulder: "rShoulder",
  slope: "rSlope",
  maxGrade: "rGrade",
  smooth: "rSmooth",
  maxDay: "rMaxDay",
  elevClear: "rElev",
  pierSpacing: "rPier",
  lines: "rLines",
  surface: "rSurface",
  guard: "rGuard"
};
state.roadPresetExtra = {
  deckThick: 1.2
};
{
  let n = $("rPreset");
  // 線路は鉄道モードの「線路を引く」で
  for (let [k, v] of Object.entries(PRESETS)) {
    if (k !== "rail") {
      n.add(new Option(v.name, k));
    }
  }
  n.add(new Option("カスタム", "custom"));
  n.value = localStorage.getItem("sw-road-preset") || "local";
  if (!PRESETS[n.value]) {
    n.value = "local";
  }
}

function applyPreset(key) {
  let P = PRESETS[key];
  if (P) {
    for (let [f, id] of Object.entries(PRESET_FIELDS)) {
      if (P[f] !== undefined) {
        $(id).value = P[f];
      }
    }
    state.roadPresetExtra = {
      deckThick: P.deckThick ?? 1.2
    };
    try {
      localStorage.setItem("sw-road-preset", key);
    } catch {}
  }
}
applyPreset($("rPreset").value);
$("rPreset").onchange = () => {
  applyPreset($("rPreset").value);
  updateRoadPreview();
};
const roadPrm = () => {
  if (state.mode === "rail") {
    return railPrm();
  }
  let lane = +$("rLane").value || 7;
  return {
    lane,
    shoulder: +$("rShoulder").value || 0,
    slope: +$("rSlope").value || 1.5,
    maxGrade: +$("rGrade").value || 8,
    smooth: +$("rSmooth").value || 0,
    maxDay: +$("rMaxDay").value || 50,
    step: 2,
    seaFloor: -10,
    minHeight: null,
    heightMode: $("rHeightMode").value,
    lanes: Math.max(1, Math.round(+$("rLanes").value || 2)),
    elevClear: +$("rElev").value || 10,
    pierSpacing: +$("rPier").value || 25,
    lines: $("rLines").value,
    surface: $("rSurface").value,
    guard: $("rGuard").value,
    detail: DETAIL[$("rDetail").value] || null,
    deckThick: state.roadPresetExtra.deckThick ?? Math.min(2, 0.8 + lane / 20),
    bridgeMin: null,
    railKeep: $("rRail").value === "keep",
    railSegs: railSegs(),
    tunnel: $("rTunnel").checked,
    tunnelDepth: +$("rTunnelD").value || 8,
    autoBridge: state.autoBridge ?? ($("rAutoBr").checked ? +$("rAutoBrH").value || 10 : 0)
  };
};
// 線路を引くときの設定（道路の仕組みで道床を作る。設定は鉄道モードの欄から）
function railPrm() {
  let P = PRESETS.rail;
  return {
    lane: Math.max(3.2, +$("railBedW").value || P.lane),
    shoulder: 0,
    slope: +$("railSlope").value || P.slope,
    maxGrade: +$("railGrade").value || P.maxGrade,
    smooth: +$("railSmoothH").value || P.smooth,
    maxDay: +$("railMaxDay").value || P.maxDay,
    step: 2,
    seaFloor: -10,
    minHeight: null,
    heightMode: $("railHeightMode").value,
    lanes: 1,
    elevClear: +$("railElev").value || P.elevClear,
    pierSpacing: +$("railPier").value || P.pierSpacing,
    lines: "none",
    surface: "ballast",
    guard: "none",
    detail: DETAIL.normal || null,
    deckThick: P.deckThick,
    bridgeMin: null,
    railKeep: false,
    railSegs: railSegs(),
    tunnel: $("railTunnel").checked,
    tunnelDepth: +$("railTunnelD").value || 8,
    autoBridge: state.autoBridge ?? ($("railAutoBr").checked ? +$("railAutoBrH").value || 10 : 0),
    railWiden: (+$("rGatchGap").value || NEWTRACK.gap) * 1.35,
    railBedHalf: NEWTRACK.bedHalf,
    railTop: NEWTRACK.rpAboveBed
  };
}
for (let id of ["rAutoBr", "rAutoBrH", "railAutoBr", "railAutoBrH"]) {
  $(id).addEventListener("change", () => updateRoadPreview());
}
Object.values(PRESET_FIELDS).forEach(id => {
  $(id).addEventListener("change", () => {
    $("rPreset").value = "custom";
    state.roadPresetExtra = {
      deckThick: null
    };
    updateRoadPreview();
  });
});
$("rHeightMode").onchange = updateRoadPreview;
// 線路：読み込んでいるタイルの XML の RailPoint（train_tracks）から区間を作る（隣のタイルはずらして足す）
function railSegs() {
  let T = state.terrain;
  if (!T || !T.parts) {
    return [];
  }
  let segs = [];
  for (let pt of T.parts) {
    let xml = pt.primary ? state.tile && state.tile.text : pt.text;
    if (xml) {
      segs.push(...parseRailSegs(xml, pt.ox, pt.oz));
    }
  }
  return segs;
}

function updateRailUi() {
  updateRailGuide();
  let free = $("rRail").value === "free";
  let n = railSegs().length;
  $("rRailPaint").disabled = !free || !n;
  // 地形モードの同じ設定を合わせる
  $("tRail").value = $("rRail").value;
  $("tRailPaint").disabled = !free || !n;
  $("tRailShow").checked = $("rRailShow").checked;
  $("tRailNote").style.display = free ? "none" : "";
  $("rRailInfo").textContent = $("tRailInfo").textContent = n ? `\uFF08${n} \u533A\u9593\uFF09` : "（このタイルに線路はありません）";
}
$("rRail").onchange = () => {
  updateRailUi();
  setStatus($("rRail").value === "keep" ? "線路メッシュを保持します：道路が線路にかかるとエラーになり（無理やり引くと線路を残して重ねます）、地形ブラシでも線路は動きません" : "線路メッシュを保持しません：道路で線路をけずれ、地形ブラシでも動かせます。「線路を地形の色で塗る」で消せます");
};
$("rRailShow").onchange = () => {
  updateRailUi();
  updateRailGuide();
};
$("tRail").onchange = () => {
  $("rRail").value = $("tRail").value;
  $("rRail").onchange();
};
$("tRailShow").onchange = () => {
  $("rRailShow").checked = $("tRailShow").checked;
  $("rRailShow").onchange();
};
$("tRailPaint").onclick = () => $("rRailPaint").onclick();
const railGuide = new THREE.Group();
root.add(railGuide);
function updateRailGuide() {
  disposeChildren(railGuide);
  railGuide.visible = (state.mode === "road" || state.mode === "terrain") && $("rRailShow").checked;
  if (!railGuide.visible) {
    return;
  }
  let segs = railSegs();
  if (!segs.length) {
    return;
  }
  let L = [];
  for (let g of segs) {
    L.push(g[0], g[1] + 0.6, g[2], g[3], g[4] + 0.6, g[5]);
  }
  let geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(L, 3));
  let ls = new THREE.LineSegments(geo, MAT_RAILGUIDE);
  ls.renderOrder = 8;
  ls.raycast = () => {};
  railGuide.add(ls);
}
$("rRailPaint").onclick = async () => {
  let T = state.terrain;
  if (!T) {
    return;
  }
  let segs = railSegs();
  if (!segs.length) {
    setStatus("このタイルに線路（RailPoint）が見つかりません");
    return;
  }
  if (!confirm("読み込んでいるタイルの線路（道床・レール）を、まわりの地面の色で塗りつぶします。形はそのままです（「道路を取り消す」で戻せます）。よろしいですか？")) {
    return;
  }
  let soup = await ensureTerrainSoup();
  let mask = railMask(soup, segs);
  let r = paintRails(soup, mask);
  if (!r.painted) {
    setStatus("塗る線路の三角形が見つかりませんでした（すでに塗ってあるか、線路の色が違います）");
    return;
  }
  T.hist = T.hist || [];
  T.hist.push({
    label: "rail",
    soup: T.soup,
    trees: state.trees ? {
      ...state.trees
    } : null,
    ptrees: T.parts.map(pt => pt.trees ? {
      ...pt.trees
    } : null),
    log: JSON.stringify(state.roadLog),
    tun: JSON.stringify(state.tunnels || []),
    points: JSON.parse(JSON.stringify(state.roadPoints))
  });
  if (T.hist.length > 30) {
    T.hist.shift();
  }
  T.soup = r.soup;
  T.idx = TerrainIndex.ground(T.soup);
  T.modified = true;
  // 線路のあるタイルを保存の対象にする
  T.dirtyParts = T.dirtyParts || new Set();
  for (let pt of T.parts) {
    let xml = pt.primary ? state.tile.text : pt.text;
    if (xml && parseRailSegs(xml).length) {
      T.dirtyParts.add(pt.name);
    }
  }
  showTerrain();
  updateUndoBtn();
  updateMeshStats();
  markDirty();
  setStatus(`\u7DDA\u8DEF\u306E\u4E09\u89D2\u5F62 ${r.painted} \u679A\u3092\u5730\u5F62\u306E\u8272\u3067\u5857\u308A\u307E\u3057\u305F\uFF08\u4FDD\u5B58\u3059\u308B\u3068\u53CD\u6620\u3055\u308C\u307E\u3059\uFF09`);
};
// 点の種類
function setNextType(t) {
  state.nextPointType = t;
  for (let [g, e] of [["rTypeGround", "rTypeElev"], ["railTypeGround", "railTypeElev"]]) {
    $(g).classList.toggle("on", t === "ground");
    $(e).classList.toggle("on", t === "elevated");
  }
}
$("rTypeGround").onclick = () => {
  if (state.roadSel >= 0) {
    setPointType(state.roadSel, "ground");
  }
  setNextType("ground");
};
$("rTypeElev").onclick = () => {
  if (state.roadSel >= 0) {
    setPointType(state.roadSel, "elevated");
  }
  setNextType("elevated");
};
$("railTypeGround").onclick = () => $("rTypeGround").onclick();
$("railTypeElev").onclick = () => $("rTypeElev").onclick();
const groundAt = (x, z) => state.terrain && state.terrain.idx ? state.terrain.idx.height(x, z, null) : null;
// 高架の点の高さ：直前（なければ直後）の高架の点にそろえる。なければ 地面＋高架の高さ
function elevHeight(i, x, z) {
  let P = state.roadPoints;
  for (let k = i - 1; k >= 0; k--) {
    if (P[k].type === "elevated") {
      return P[k].y;
    }
  }
  for (let k = i + 1; k < P.length; k++) {
    if (P[k].type === "elevated") {
      return P[k].y;
    }
  }
  let g = groundAt(x, z);
  return Math.max(g ?? 0, 0) + roadPrm().elevClear;
}

function setPointType(i, t) {
  let p = state.roadPoints[i];
  if (!!p && p.type !== t) {
    if (t === "elevated") {
      p.type = t;
      p.y = elevHeight(i, p.x, p.z);
    } else {
      p.type = t;
      p.y = p.surfY ?? groundAt(p.x, p.z) ?? p.y;
    }
    updateRoadPreview();
  }
}

function addRoadPoint(p, type, opts = {}) {
  if (!state.terrain) {
    setStatus("このタイルには編集できる地形メッシュがありません");
    return;
  }
  let P = state.roadPoints;
  let sn = opts.snap ? snapToRoads(p) : null;
  if (sn) {
    let t = sn.bridge ? "elevated" : "ground";
    let pt = {
      x: sn.x,
      y: sn.y,
      z: sn.z,
      surfY: sn.y,
      type: t,
      joint: sn.kind
    };
    if (sn.kind === "end") {
      // 地上の分岐点は交差点（T 字）にする
      // 既存の道路の向きを引き継ぐ（道路を作るときに、見えない制御点で向きをそろえる）
      if (sn.branch && !sn.bridge) {
        pt.joint = "mid";
      } else {
        pt.dir = [sn.ox, sn.oz];
        if (sn.branch) {
          pt.dirs = sn.dirs;
          pt.branch = true;
        }
      }
      setStatus(sn.branch ? "分岐点に接続しました（行き先に近い向きで枝分かれします）" : "既存の道路の端に接続しました（向きを既存の道路にそろえます）");
    } else {
      setStatus("既存の道路の上に接続しました（交差・合流の仕上がりは簡易です）");
    }
    P.push(pt);
    state.roadSel = P.length - 1;
    updateRoadPreview();
    return;
  }
  let t = type || state.nextPointType;
  let i = P.length;
  let pt = {
    x: p.x,
    y: p.y,
    z: p.z,
    surfY: p.y,
    type: t
  };
  if (t === "elevated") {
    pt.y = elevHeight(i, p.x, p.z);
  }
  P.push(pt);
  state.roadSel = i;
  updateRoadPreview();
}

function removeRoadPoint() {
  let i = state.roadSel >= 0 ? state.roadSel : state.roadPoints.length - 1;
  if (i < 0) {
    return;
  }
  let grp = state.roadPoints[i].autoEnd;
  state.roadPoints.splice(i, 1);
  // 自動で足した点もまとめて消す
  if (grp) {
    let n0 = state.roadPoints.length;
    state.roadPoints = state.roadPoints.filter(q => q.auto !== grp);
    state.roadSel = Math.min(state.roadSel, state.roadPoints.length - 1);
    if (n0 !== state.roadPoints.length) {
      updateRoadPreview();
      return;
    }
  }
  state.roadSel = Math.min(i, state.roadPoints.length - 1);
  if (state.roadSel >= 0 && state.roadSel !== state.roadPoints.length - 1) {
    state.roadSel = -1;
  }
  updateRoadPreview();
}

// all=true（Ctrl）のときは、選んだ点とひと続きの高架の点をまとめて動かす（一定の高さを保つ）
function moveRoadPoint(dy, all = false) {
  let P = state.roadPoints;
  let i = state.roadSel >= 0 ? state.roadSel : P.length - 1;
  let p = P[i];
  if (!p) {
    return;
  }
  let a = i;
  let b = i;
  if (all && p.type === "elevated") {
    while (a > 0 && P[a - 1].type === "elevated") {
      a--;
    }
    while (b < P.length - 1 && P[b + 1].type === "elevated") {
      b++;
    }
  }
  for (let k = a; k <= b; k++) {
    P[k].y = Math.round((P[k].y + dy) * 100) / 100;
  }
  updateRoadPreview();
}

function clearRoadPoints() {
  state.roadPoints = [];
  state.roadSel = -1;
  updateRoadPreview();
}
$("rUndoPt").onclick = removeRoadPoint;
$("rClear").onclick = clearRoadPoints;
$("rBuild").onclick = () => generateRoad();
$("rUndoTerrain").onclick = () => undoRoad();
// 記録済みの道路の端（紫のひし形）を直接クリック：下に地形がなくても（海や空白の上でも）つなげる
// 球をクリックしたら選択
function pickLogEnd() {
  raycaster.setFromCamera(mouse, camera);
  let ends = roadGroup.children.filter(o => o.userData.logEnd);
  let hit = raycaster.intersectObjects(ends, false)[0];
  if (hit) {
    return hit.object.userData.logEnd;
  } else {
    return null;
  }
}

// 吸着先の目印（マウスを乗せたとき）
const snapGhost = new THREE.Mesh(new THREE.TorusGeometry(1, 0.18, 8, 32), new THREE.MeshBasicMaterial({
  color: 16769357,
  depthTest: false,
  transparent: true
}));
snapGhost.rotation.x = Math.PI / 2;
snapGhost.renderOrder = 11;
snapGhost.visible = false;
root.add(snapGhost);
function updateSnapGhost(p) {
  if (state.mode !== "road" || !p || !state.roadLog.length) {
    snapGhost.visible = false;
    canvas.style.cursor = "";
    return null;
  }
  if (state.splitMode || hoverShift) {
    let nb = nearestOnLog(p);
    if (!nb) {
      snapGhost.visible = false;
      canvas.style.cursor = "";
      return null;
    }
    let L = state.roadLog[nb.ri].line;
    let i = nb.i;
    snapGhost.scale.setScalar(Math.max(1.5, camera.position.distanceTo(controls.target) / 60));
    snapGhost.position.set(L[i * 3], L[i * 3 + 1] + 0.5, L[i * 3 + 2]);
    snapGhost.visible = true;
    canvas.style.cursor = "crosshair";
    $("coords").textContent = "✂ ここで道路を分けて分岐点を作る";
    return null;
  }
  let t = pickLogEnd();
  let sn = snapToRoads(t || p);
  if (!sn) {
    snapGhost.visible = false;
    canvas.style.cursor = "";
    return null;
  }
  let sc = Math.max(1.5, camera.position.distanceTo(controls.target) / 60) * (sn.kind === "end" ? 1.4 : 1);
  snapGhost.scale.setScalar(sc);
  snapGhost.position.set(sn.x, sn.y + 0.5, sn.z);
  snapGhost.visible = true;
  canvas.style.cursor = "copy";
  $("coords").textContent = `\u{1F517} ${sn.kind === "end" ? "道路の端" : "道路の途中"}\u306B\u63A5\u7D9A\u3000X ${sn.x.toFixed(1)}  Y ${sn.y.toFixed(1)}  Z ${sn.z.toFixed(1)}`;
  return sn;
}

function pickRoadPoint() {
  raycaster.setFromCamera(mouse, camera);
  let balls = roadGroup.children.filter(o => o.userData.ptIndex !== undefined);
  let hit = raycaster.intersectObjects(balls, false)[0];
  if (hit) {
    return hit.object.userData.ptIndex;
  } else {
    return -1;
  }
}

const lineMat = color => new THREE.LineBasicMaterial({
  color,
  depthTest: false,
  transparent: true
});
const MAT_PT = new THREE.MeshBasicMaterial({
  color: 16777215,
  depthTest: false,
  transparent: true
});
const MAT_PT_E = new THREE.MeshBasicMaterial({
  color: 5231615,
  depthTest: false,
  transparent: true
});
const MAT_PT_SEL = new THREE.MeshBasicMaterial({
  color: 16769357,
  depthTest: false,
  transparent: true,
  opacity: 0.55
});
const MAT_STEM = lineMat(5231615);
const MAT_PIER = lineMat(10467016);
const MAT_LOG = lineMat(12946687);
const MAT_LOG_END = new THREE.MeshBasicMaterial({
  color: 12946687,
  depthTest: false,
  transparent: true
});
const MAT_LINE_VC = new THREE.LineBasicMaterial({
  vertexColors: true,
  depthTest: false,
  transparent: true
});
const MAT_BAD = new THREE.MeshBasicMaterial({
  color: 16722458,
  transparent: true,
  opacity: 0.35,
  depthTest: false,
  side: THREE.DoubleSide
});
const MAT_BRIDGE = new THREE.MeshBasicMaterial({
  color: 5231615,
  transparent: true,
  opacity: 0.18,
  depthTest: false,
  side: THREE.DoubleSide
});
const MAT_TUNNEL = new THREE.MeshBasicMaterial({
  color: 11567359,
  transparent: true,
  opacity: 0.22,
  depthTest: false,
  side: THREE.DoubleSide
});
const PROBLEM_TEXT = {
  tunnelCover: "既存のトンネルの上を、土かぶり 8 m 未満で通ります（トンネルが壊れます。ずらすか、高さを上げてください）",
  portal: "既存のトンネルの坑口の前に食い込みます（坑口から 36 m・左右 16 m は避けてください）",
  corridor: "切り通し・盛り土が、高さの違う既存の道路・線路にかかります（ずらすか、高架・トンネルで越えてください）",
  grade: "最大勾配を超えています",
  slope: "法面が「法面の最大幅」の中で地面に届きません（谷なら「高い盛り土は高架にする」か、高架の点を使ってください）",
  curve: "カーブが急すぎて、道路の幅が内側で折り返します",
  buried: "高架の路面が、既存の高架とのつなぎ目で地面に埋まります（高さを上げてください）"
};
function addLine(arr, mat, cols) {
  let g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(arr, 3));
  if (cols) {
    g.setAttribute("color", new THREE.Float32BufferAttribute(cols, 3));
  }
  let line = new THREE.Line(g, mat);
  line.renderOrder = 9;
  roadGroup.add(line);
  return line;
}

function updateSelInfo() {
  let i = state.roadSel;
  let p = state.roadPoints[i];
  let el = $(railDrawing() ? "railSelInfo" : "rSelInfo");
  if (!p) {
    el.textContent = "点を選択していません（球をクリックで選択・ドラッグで移動）";
    return;
  }
  let g = groundAt(p.x, p.z);
  el.textContent = `\u70B9 ${i + 1}\uFF1A${p.type === "elevated" ? "🌉 高架" : "⛰ 地表"}\u3000\u9AD8\u3055 ${p.y.toFixed(1)} m${g !== null ? `\uFF08\u5730\u9762\u304B\u3089 ${(p.y - g).toFixed(1)} m\uFF09` : "（下は海）"}${p.joint ? `
\u{1F517} \u65E2\u5B58\u306E\u9053\u8DEF\u306E${p.branch ? "分岐点" : p.joint === "end" ? "端" : "途中"}\u306B\u63A5\u7D9A` : ""}${p.railSnap ? `
\u{1F686} ${p.railSnap.k ? `\u65E2\u5B58\u306E\u7DDA\u8DEF\u304B\u3089 ${(p.railSnap.k * p.railSnap.gap).toFixed(1)} m \u306E\u5E73\u884C\u7DDA\u306B\u5438\u7740` : "既存の線路の上（分岐）"}` : ""}${p.dir && i !== 0 && i !== state.roadPoints.length - 1 ? "（途中の点なので向きはそろえません）" : ""}
T:\u7A2E\u985E\u3092\u5207\u308A\u66FF\u3048\u3000PageUp/PageDown:\u9AD8\u3055 \xB11m\uFF08Shift\u3067 \xB15m\u3001Ctrl\u3067\u7D9A\u304D\u306E\u9AD8\u67B6\u3054\u3068\uFF09\u3000Delete:\u6D88\u3059`;
  for (let [g, e] of [["rTypeGround", "rTypeElev"], ["railTypeGround", "railTypeElev"]]) {
    $(g).classList.toggle("on", p.type === "ground");
    $(e).classList.toggle("on", p.type === "elevated");
  }
}

const MAT_RAILGUIDE = new THREE.LineBasicMaterial({
  color: 16747069,
  depthTest: false,
  transparent: true,
  opacity: 0.85
});
const app_S5 = ["tunnelCover", "portal", "corridor"];
function roadConflicts(n, t, e) {
  let {
    samples,
    h,
    ground,
    bridge,
    tunnel
  } = n;
  let length = samples.length;
  let c = t.lane / 2 + t.shoulder;
  let h2 = Array.from({
    length
  }, () => new Set());
  let terrain = state.terrain && state.terrain.idx;
  let u = (x, y) => terrain ? terrain.height(x, y, null) : null;
  let d = 1 / (t.slope || 1);
  let p = x => {
    let y = samples[x];
    let _ = Math.max(1.5, d);
    let M = c + 1 + (ground[x] === null ? 0 : Math.abs(ground[x] - h[x]) * _);
    for (let v of [1, -1]) {
      for (let w of [3, 6, 10, 15, 22, 30, 40]) {
        let S = u(y.x - y.tz * v * (c + w), y.z + y.tx * v * (c + w));
        if (S === null || Math.abs(S - h[x]) * _ <= w) {
          break;
        }
        M = Math.max(M, c + w + 1);
      }
    }
    return Math.min(M, c + 41);
  };
  for (let x = 0; x < length; x++) {
    let y = samples[x];
    let _ = tunnelCoreAt(y.x, y.z, c + 2);
    if (_) {
      if (tunnel[x]) {
        if (Math.abs(h[x] - _.y) < _.crown * 2 + 2) {
          h2[x].add("tunnelCover");
        }
      } else if ((!bridge[x] || !(h[x] - _.y > _.crown + 4)) && h[x] - (_.y + _.crown) < 8 && (!(Math.abs(h[x] - _.y) < 1.5) || !(_.d < 3))) {
        h2[x].add("tunnelCover");
      }
    }
    if (!bridge[x] && !tunnel[x]) {
      for (let M of state.tunnels || []) {
        let core = M.core;
        if (!!core && !(core.length < 2)) {
          for (let [w, S, A] of [[M.openA, core[0], core[1]], [M.openB, core[core.length - 1], core[core.length - 2]]]) {
            if (!w) {
              continue;
            }
            let b = S.x - A.x;
            let E = S.z - A.z;
            let R = Math.hypot(b, E) || 1;
            b /= R;
            E /= R;
            let C = y.x - S.x;
            let P = y.z - S.z;
            let I = C * b + P * E;
            let z = Math.abs(-C * E + P * b);
            let L = p(x);
            if (!(I < -2 - L) && !(I > 36 + L) && !(z > 16 + L) && (!(z < 3) || !(Math.abs(h[x] - S.y) < 1.5))) {
              h2[x].add("portal");
            }
          }
        }
      }
    }
  }
  let g = [];
  let m = (x, hw, kind) => {
    for (let M = 0; M < x.length - 1; M++) {
      g.push({
        a: x[M],
        b: x[M + 1],
        hw,
        kind
      });
    }
  };
  for (let x of state.roadLog || []) {
    let line = x.line;
    let _ = [];
    for (let M = 0; M < line.length; M += 3) {
      _.push([line[M], line[M + 1], line[M + 2]]);
    }
    m(_, x.half || 5, "road");
  }
  try {
    for (let x of worldChains()) {
      m(x.P, 3.2, "rail");
    }
  } catch {}
  if (g.length) {
    let byKey = new Map();
    let y = (S, A) => Math.floor(S / 40) + "," + Math.floor(A / 40);
    g.forEach((S, A) => {
      let b = Math.min(S.a[0], S.b[0]);
      let E = Math.max(S.a[0], S.b[0]);
      let R = Math.min(S.a[2], S.b[2]);
      let C = Math.max(S.a[2], S.b[2]);
      for (let P = Math.floor(b / 40); P <= Math.floor(E / 40); P++) {
        for (let I = Math.floor(R / 40); I <= Math.floor(C / 40); I++) {
          let z = P + "," + I;
          if (!byKey.has(z)) {
            byKey.set(z, []);
          }
          byKey.get(z).push(A);
        }
      }
    });
    let _ = (state.roadPoints || []).filter(S => S.joint || S.snapped || S.xing).map(S => [S.x, S.z]);
    let M = [];
    for (let S of n.runs || []) {
      if (S.tunnel) {
        M.push(S.a, S.b);
      }
    }
    let v = S => M.some(A => Math.abs(S - A) * t.step < 40);
    let w = 1 / (t.slope || 1);
    for (let S = 0; S < length; S++) {
      if (bridge[S] || tunnel[S] && !v(S)) {
        continue;
      }
      let A = samples[S];
      let b = ground[S];
      if (_.some(([z, L]) => Math.hypot(A.x - z, A.z - L) < 30)) {
        continue;
      }
      let E = p(S);
      if (v(S)) {
        E = Math.max(E, c + 22);
      }
      let seen = new Set();
      let C = Math.floor(A.x / 40);
      let P = Math.floor(A.z / 40);
      let I = Math.ceil((E + 12) / 40);
      for (let z = -I; z <= I; z++) {
        for (let L = -I; L <= I; L++) {
          for (let k of byKey.get(C + z + "," + (P + L)) || []) {
            if (seen.has(k)) {
              continue;
            }
            seen.add(k);
            let N = g[k];
            let Z = N.b[0] - N.a[0];
            let O = N.b[2] - N.a[2];
            let U = Z * Z + O * O || 1e-9;
            let X = Math.max(0, Math.min(1, ((A.x - N.a[0]) * Z + (A.z - N.a[2]) * O) / U));
            let $ = N.a[0] + Z * X;
            let V = N.a[2] + O * X;
            let j = N.a[1] + (N.b[1] - N.a[1]) * X;
            let at = Math.hypot(A.x - $, A.z - V);
            if (at > E + N.hw || Math.abs(j - h[S]) < 2) {
              continue;
            }
            let st = u($, V);
            if ((st === null || !(st - j > 6) && !(j - st > 5)) && (!e || N.kind !== "rail" || !(at < 6))) {
              h2[S].add("corridor");
            }
          }
        }
      }
    }
  }
  return h2;
}

function updateRoadPreview() {
  updateUndoBtn();
  disposeChildren(roadGroup);
  let pts = state.roadPoints;
  let info = $(railDrawing() ? "railPtInfo" : "roadInfo");
  if (state.roadSel >= pts.length) {
    state.roadSel = pts.length - 1;
  }
  let e = camera.position.distanceTo(controls.target);
  // 大きさは描画のたびに、カメラからの距離に合わせて変える（scaleMarkers）
  let r = 1;
  for (let rec of railDrawing() ? [] : state.roadLog) {
    let L = rec.line.map((v, k) => k % 3 === 1 ? v + 0.5 : v);
    addLine(L, MAT_LOG);
    for (let k of [0, L.length / 3 - 1]) {
      let m = new THREE.Mesh(new THREE.OctahedronGeometry(r * 1.2), MAT_LOG_END);
      m.position.set(L[k * 3], L[k * 3 + 1], L[k * 3 + 2]);
      m.renderOrder = 9;
      m.userData.marker = 1;
      m.userData.logEnd = {
        x: rec.line[k * 3],
        y: rec.line[k * 3 + 1],
        z: rec.line[k * 3 + 2]
      };
      roadGroup.add(m);
    }
  }
  pts.forEach((p, i) => {
    // 隣の線路に沿って自動で足した点は球を出さない
    if (p.auto) {
      return;
    }
    let s = new THREE.Mesh(new THREE.SphereGeometry(r, 12, 8), p.type === "elevated" ? MAT_PT_E : MAT_PT);
    s.position.set(p.x, p.y, p.z);
    s.renderOrder = 10;
    s.userData.ptIndex = i;
    s.userData.marker = 1;
    roadGroup.add(s);
    if (i === state.roadSel) {
      let h = new THREE.Mesh(new THREE.SphereGeometry(r * 1.7, 16, 10), MAT_PT_SEL);
      h.position.copy(s.position);
      h.renderOrder = 9;
      h.userData.marker = 1;
      roadGroup.add(h);
    }
    if (p.type === "elevated") {
      let g = groundAt(p.x, p.z) ?? 0;
      addLine([p.x, p.y, p.z, p.x, g, p.z], MAT_STEM);
    }
  });
  updateSelInfo();
  if (pts.length < 2 || !state.terrain || !state.terrain.idx) {
    state.roadProblems = new Set();
    info.classList.remove("warn");
    info.textContent = `\u70B9: ${pts.length}${pts.length < 2 ? railDrawing() ? "（2点以上で線路になります）" : "（2点以上で道路になります）" : ""}`;
    return;
  }
  let prm = roadPrm();
  let plan = planRoad(pts, state.terrain.idx, prm);
  let {
    samples,
    length,
    h,
    ground,
    bridge,
    tunnel
  } = plan;
  let half = prm.lane / 2 + prm.shoulder;
  let bad = checkRoad(samples, h, state.terrain.idx, prm, prm.step, bridge, tunnel);
  roadConflicts(plan, prm, railDrawing()).forEach((N, Z) => N.forEach(O => bad[Z].add(O)));
  let C = [];
  let L = [];
  let R = [];
  let CC = [];
  let CE = [];
  let red = [1, 0.15, 0.1];
  let yel = [1, 0.88, 0.3];
  let ora = [0.95, 0.64, 0.23];
  let cyan = [0.31, 0.83, 1];
  samples.forEach((s, i) => {
    C.push(s.x, h[i] + 0.3, s.z);
    L.push(s.x - s.tz * half, h[i] + 0.3, s.z + s.tx * half);
    R.push(s.x + s.tz * half, h[i] + 0.3, s.z - s.tx * half);
    let b = bad[i].size > 0;
    let tn = [0.75, 0.5, 1];
    CC.push(...(b ? red : bridge[i] ? cyan : tunnel[i] ? tn : yel));
    CE.push(...(b ? red : bridge[i] ? cyan : tunnel[i] ? tn : ora));
  });
  for (let [arr, col] of [[C, CC], [L, CE], [R, CE]]) {
    addLine(arr, MAT_LINE_VC, col);
  }
  let band = (i, mat, ord) => {
    let g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute([L[i * 3], L[i * 3 + 1], L[i * 3 + 2], R[i * 3], R[i * 3 + 1], R[i * 3 + 2], L[i * 3 + 3], L[i * 3 + 4], L[i * 3 + 5], R[i * 3 + 3], R[i * 3 + 4], R[i * 3 + 5]], 3));
    g.setIndex([0, 1, 2, 2, 1, 3]);
    let m = new THREE.Mesh(g, mat);
    m.renderOrder = ord;
    roadGroup.add(m);
  };
  // 高架の区間は水色の帯、問題のある区間は赤い帯
  for (let i = 0; i < samples.length - 1; i++) {
    if (bad[i].size && bad[i + 1].size) {
      band(i, MAT_BAD, 8);
    } else if (bridge[i] && bridge[i + 1]) {
      band(i, MAT_BRIDGE, 7);
    } else if (tunnel[i] && tunnel[i + 1]) {
      band(i, MAT_TUNNEL, 7);
    }
  }
  let nTn = 0;
  let tnLen = 0;
  for (let run of plan.runs) {
    if (run.tunnel) {
      nTn++;
      tnLen += (run.b - run.a + 1) * prm.step;
    }
  }
  // 橋脚の位置（目安）
  let nBr = 0;
  let brLen = 0;
  for (let run of plan.runs) {
    if (!run.bridge) {
      continue;
    }
    nBr++;
    brLen += (run.b - run.a + 1) * prm.step;
    let m = Math.max(1, Math.round((run.b - run.a) * prm.step / prm.pierSpacing));
    for (let k = 1; k < m; k++) {
      let i = run.a + Math.round((run.b - run.a) * k / m);
      let s = samples[i];
      addLine([s.x, h[i] - prm.deckThick, s.z, s.x, ground[i] ?? -40, s.z], MAT_PIER);
    }
  }
  let kinds = new Set();
  bad.forEach(b => b.forEach(x => kinds.add(x)));
  state.roadProblems = kinds;
  let cut = 0;
  let fill = 0;
  let grade = 0;
  for (let i = 0; i < h.length; i++) {
    if (!bridge[i] && !tunnel[i] && ground[i] !== null) {
      cut = Math.max(cut, ground[i] - h[i]);
      fill = Math.max(fill, h[i] - ground[i]);
    }
  }
  for (let i = 1; i < h.length; i++) {
    grade = Math.max(grade, Math.abs(h[i] - h[i - 1]) / prm.step * 100);
  }
  let L2 = kinds.size ? `
\u26A0 \u8D64\u3044\u533A\u9593\u306B\u554F\u984C\u304C\u3042\u308A\u307E\u3059\uFF1A
\u30FB${[...kinds].map(x => PROBLEM_TEXT[x]).join(`
\u30FB`)}` : "";
  info.classList.toggle("warn", kinds.size > 0);
  info.textContent = `\u70B9: ${pts.length}\u3000\u5EF6\u9577: ${length.toFixed(0)} m${nBr ? `\uFF08\u3046\u3061\u9AD8\u67B6 ${nBr} \u304B\u6240\u30FB\u7D04 ${brLen.toFixed(0)} m\uFF09` : ""}${nTn ? `\uFF08\u30C8\u30F3\u30CD\u30EB ${nTn} \u304B\u6240\u30FB\u7D04 ${tnLen.toFixed(0)} m\uFF1A\u7D2B\u306E\u533A\u9593\uFF09` : ""}
\u5730\u4E0A\u90E8\u306E\u5207\u308A\u4E0B\u3052: \u6700\u5927 ${cut.toFixed(1)} m\u3000\u76DB\u308A\u4E0A\u3052: \u6700\u5927 ${fill.toFixed(1)} m
\u6700\u5927\u52FE\u914D: ${grade.toFixed(1)} %\u3000\u5E45: ${(half * 2).toFixed(1)} m\uFF08\u8DEF\u80A9\u8FBC\u307F\uFF09${L2}`;
}

// ---------------------------------------------------------------------------
//  ・新しい道路が既存の道路を横切る（十字。高さの差 15m 以内）→ その位置で新しい道路を分けて、両側それぞれ T 字にする
//  ・新しい道路の端が既存の道路の途中に付く（T 字）
// 交差点：地上の道路どうしが同じ高さで交わるところに、交差点のパッドを自動で置く
// ---------------------------------------------------------------------------
function nearestOnRec(r, x, z) {
  let L = r.line;
  let m = L.length / 3;
  let best = null;
  for (let k = 0; k < m - 1; k++) {
    let ax = L[k * 3];
    let az = L[k * 3 + 2];
    let vx = L[k * 3 + 3] - ax;
    let vz = L[k * 3 + 5] - az;
    let l2 = vx * vx + vz * vz || 1;
    let u = Math.max(0, Math.min(1, ((x - ax) * vx + (z - az) * vz) / l2));
    let px = ax + vx * u;
    let pz = az + vz * u;
    let d = Math.hypot(x - px, z - pz);
    if (!best || d < best.d) {
      let l = Math.sqrt(l2);
      best = {
        d,
        k,
        u,
        x: px,
        z: pz,
        y: L[k * 3 + 1] * (1 - u) + L[k * 3 + 4] * u,
        tx: vx / l,
        tz: vz / l,
        bridge: r.br[k] === "1" || r.br[k + 1] === "1"
      };
    }
  }
  return best;
}

const isEndOfRec = (r, k, u) => {
  let m = r.line.length / 3;
  return k === 0 && u < 0.01 || k === m - 2 && u > 0.99;
};
// 交差点の口：J（既存の道路の中心線上）から、隣の点 nb の方向へ道路を出すときの端の点とパッドの情報
function junctionFor(J, nb, rec, newHalf) {
  let q = nearestOnRec(rec, J.x, J.z);
  let ux = nb.x - q.x;
  let uz = nb.z - q.z;
  let ul = Math.hypot(ux, uz) || 1;
  ux /= ul;
  uz /= ul;
  let nsx = -q.tz;
  let nsz = q.tx;
  if (nsx * ux + nsz * uz < 0) {
    nsx = -nsx;
    nsz = -nsz;
  }
  if (nsx * ux + nsz * uz < (state.forceRoad ? 0.08 : 0.3)) {
    throw new Error("交差する角度が浅すぎます（約 17° 未満）。交わる角度を大きくしてください。");
  }
  // 隅切りの半径：道路が広いほど大きく（日本の交差点の目安 6〜12m）
  let prm = roadPrm();
  let R = Math.max(6, Math.min(12, 4 + prm.lane * 0.4));
  let hOld = (x, z) => nearestOnRec(rec, x, z).y;
  let cap = {
    J: [q.x, q.z],
    t: [q.tx, q.tz],
    u: [ux, uz],
    HAo: (rec.lane ?? 7) / 2,
    Ho: rec.half,
    R,
    hOld,
    line: rec.line
  };
  let Lj = junctionPlan(cap, prm.lane / 2).Lj;
  let E = {
    x: q.x + ux * Lj,
    z: q.z + uz * Lj
  };
  return {
    point: {
      x: E.x,
      y: q.y,
      z: E.z,
      surfY: q.y,
      type: "ground",
      joint: "end",
      dir: [ux, uz],
      junction: true
    },
    cap
  };
}

// 新しい道路の点列を、交差点ごとに分けた「区間」のリストにする
function splitAtJunctions(points, prm) {
  let T = state.terrain;
  let newHalf = prm.lane / 2 + prm.shoulder;
  let s = state.roadLog.filter(r => r.line.length >= 6);
  // 端の点が既存の地上の道路の途中に付いている（T 字）か
  let recAt = p => {
    for (let r of s) {
      let q = nearestOnRec(r, p.x, p.z);
      if (q.d < 1 && !q.bridge && !isEndOfRec(r, q.k, q.u)) {
        return r;
      }
    }
    // 分岐点（道路を分けた所）：端が同じ位置にある 2 本をつないだ 1 本として扱う
    if (p.joint === "mid") {
      let at = (r, k) => Math.hypot(r.line[k * 3] - p.x, r.line[k * 3 + 2] - p.z) < 0.1;
      let ends = [];
      for (let r of s) {
        let m = r.line.length / 3;
        if (at(r, 0)) {
          ends.push({
            r,
            first: true
          });
        } else if (at(r, m - 1)) {
          ends.push({
            r,
            first: false
          });
        }
      }
      if (ends.length >= 2) {
        let rev = r => {
          let L = [];
          let m = r.line.length / 3;
          for (let k = m - 1; k >= 0; k--) {
            L.push(r.line[k * 3], r.line[k * 3 + 1], r.line[k * 3 + 2]);
          }
          return {
            line: L,
            br: r.br.split("").reverse().join("")
          };
        };
        let A = ends[0].first ? rev(ends[0].r) : ends[0].r;
        let B = ends[1].first ? ends[1].r : rev(ends[1].r);
        let merged = {
          ...ends[0].r,
          line: [...A.line, ...B.line.slice(3)],
          br: A.br + B.br.slice(1),
          half: Math.max(ends[0].r.half, ends[1].r.half)
        };
        if (!merged.br.includes("1")) {
          return merged;
        }
      }
    }
    return null;
  };
  let plan = planRoad(points, T.idx, prm);
  let S = plan.samples;
  let H = plan.h;
  let cuts = [];
  let cutsFar = [];
  let endRecs = [recAt(points[0]), recAt(points[points.length - 1])];
  for (let r of s) {
    let L = r.line;
    let m = L.length / 3;
    for (let i = 0; i < S.length - 1; i++) {
      if (!plan.bridge[i] && !plan.bridge[i + 1]) {
        for (let k = 0; k < m - 1; k++) {
          let ax = L[k * 3];
          let az = L[k * 3 + 2];
          let bx = L[k * 3 + 3];
          let bz = L[k * 3 + 5];
          let d1x = S[i + 1].x - S[i].x;
          let d1z = S[i + 1].z - S[i].z;
          let d2x = bx - ax;
          let d2z = bz - az;
          let den = d1x * d2z - d1z * d2x;
          if (Math.abs(den) < 1e-9) {
            continue;
          }
          let t = ((ax - S[i].x) * d2z - (az - S[i].z) * d2x) / den;
          let v = ((ax - S[i].x) * d1z - (az - S[i].z) * d1x) / den;
          // 新しい道路の始点・終点のすぐ近く（端どうしのつなぎ目）も除く
          // 既存の道路の端（続きを引いたつなぎ目）は交差ではない
          if (t < 0 || t > 1 || v < 0 || v > 1 || r.br[k] === "1" || r.br[k + 1] === "1" || k === 0 && v < 0.05 || k === m - 2 && v > 0.95 || (i + t) * prm.step < 3 || (S.length - 1 - (i + t)) * prm.step < 3) {
            continue;
          }
          {
            // 浅い角度で交わる所は交差点にしない（エラーにせず、そのまま通す）
            let l1 = Math.hypot(d1x, d1z) || 1;
            let l2 = Math.hypot(d2x, d2z) || 1;
            if (Math.abs(d1x * d2z - d1z * d2x) / (l1 * l2) < 0.3) {
              continue;
            }
          }
          let hy = L[k * 3 + 1] * (1 - v) + L[k * 3 + 4] * v;
          let hn = H[i] * (1 - t) + H[i + 1] * t;
          // 高さが近ければ平面交差にする（交差点の高さは既存の道路に合わせる）
          if (Math.abs(hy - hn) > 15) {
            cutsFar.push(Math.abs(hy - hn));
            continue;
          }
          let s = i + t;
          // 端の T 字と同じ道路の、端のすぐ近くは除く
          if ((!(s < 3) || endRecs[0] !== r) && (!(s > S.length - 4) || endRecs[1] !== r)) {
            cuts.push({
              s,
              r,
              x: S[i].x + d1x * t,
              z: S[i].z + d1z * t,
              y: hy
            });
          }
        }
      }
    }
  }
  cuts.sort((a, b) => a.s - b.s);
  // 同じ交点が隣り合う区間で 2 回見つかることがあるので、近いものはまとめる
  for (let i = cuts.length - 1; i > 0; i--) {
    if (Math.hypot(cuts[i].x - cuts[i - 1].x, cuts[i].z - cuts[i - 1].z) < 1) {
      cuts.splice(i, 1);
    }
  }
  // 点列を交点で分ける
  let segs = [];
  let cur = [{
    ...points[0],
    rec: endRecs[0]
  }];
  let ci = 0;
  for (let k = 0; k < points.length - 1; k++) {
    let sA = plan.ci[k];
    let sB = plan.ci[k + 1];
    while (ci < cuts.length && cuts[ci].s >= sA && cuts[ci].s < sB) {
      let c = cuts[ci++];
      let J = {
        x: c.x,
        y: c.y,
        z: c.z,
        type: "ground",
        rec: c.r
      };
      cur.push(J);
      segs.push(cur);
      cur = [J];
    }
    cur.push(k + 1 === points.length - 1 ? {
      ...points[k + 1],
      rec: endRecs[1]
    } : points[k + 1]);
  }
  segs.push(cur);
  // 区間ごとに、交差点の端を口の点に置き換える
  let out = [];
  for (let sg of segs) {
    // 交差点どうしが近すぎる区間は道路なし
    if (Math.hypot(sg[0].x - sg[sg.length - 1].x, sg[0].z - sg[sg.length - 1].z) < 4) {
      continue;
    }
    let pts = sg.map(p => ({
      ...p
    }));
    let capStart = null;
    let capEnd = null;
    let a = pts[0];
    let b = pts[pts.length - 1];
    if (a.rec) {
      let j = junctionFor(a, pts[1], a.rec, newHalf);
      pts[0] = j.point;
      capStart = j.cap;
    }
    if (b.rec) {
      let j = junctionFor(b, pts[pts.length - 2], b.rec, newHalf);
      pts[pts.length - 1] = j.point;
      capEnd = j.cap;
    }
    pts.forEach(p => delete p.rec);
    // 交差点どうしが近すぎる区間は道路なし
    if (!(Math.hypot(pts[0].x - pts[pts.length - 1].x, pts[0].z - pts[pts.length - 1].z) < 4)) {
      out.push({
        points: pts,
        capStart,
        capEnd
      });
    }
  }
  return {
    segs: out,
    crossings: cuts.length,
    tees: endRecs.filter(Boolean).length,
    far: cutsFar
  };
}

// エラーのとき：「OK」か「無理やり引く」（チェックを緩めて作る）を選ぶ
function askForce(msg) {
  // LLM の操作中は画面のダイアログを出さない
  if (state.llmBusy) {
    return Promise.resolve(!!state.llmForce);
  } else {
    return new Promise(res => {
      $("errMsg").textContent = msg;
      let d = $("errDialog");
      $("errOk").onclick = () => {
        d.close();
        res(false);
      };
      $("errForce").onclick = () => {
        d.close();
        res(true);
      };
      d.showModal();
    });
  }
}

async function generateRoad(force = false) {
  let r = await generateRoad0(force);
  if (state.mode === "rail") {
    await polesAfterEdit();
  }
  return r;
}

async function generateRoad0(force = false) {
  state.forceRoad = force;
  if (state.roadPoints.length < 2) {
    setStatus("点を2つ以上打ってください");
    return;
  }
  {
    let i = [...(state.roadProblems || [])].filter(s => app_S5.includes(s));
    if (i.length && !state.allowConflict) {
      let s = "・" + i.map(r => PROBLEM_TEXT[r]).join(`
\u30FB`);
      if (state.inLlm || !confirm(`\u26A0 \u3053\u306E\u307E\u307E\u5F15\u304F\u3068\u3001\u65E2\u5B58\u306E\u9053\u8DEF\u30FB\u7DDA\u8DEF\u30FB\u30C8\u30F3\u30CD\u30EB\u3092\u58CA\u3057\u307E\u3059\u3002
${s}

\u8D64\u3044\u533A\u9593\u3092\u76F4\u3059\u306E\u304C\u304A\u3059\u3059\u3081\u3067\u3059\u3002\u305D\u308C\u3067\u3082\u5F15\u304D\u307E\u3059\u304B\uFF1F`)) {
        let r = `\u751F\u6210\u3067\u304D\u307E\u305B\u3093\u3067\u3057\u305F\uFF1A\u65E2\u5B58\u306E\u3082\u306E\u3092\u58CA\u3059\u306E\u3067\u5F15\u3051\u307E\u305B\u3093\u3002
${s}
\uFF08\u8D64\u3044\u533A\u9593\u3092\u76F4\u3057\u3066\u304F\u3060\u3055\u3044\uFF09`;
        setStatus(r);
        return;
      }
    }
  }
  if (!force && state.roadProblems && state.roadProblems.size && !confirm(`\u8D64\u3044\u533A\u9593\u306B\u554F\u984C\u304C\u3042\u308A\u307E\u3059\uFF1A
\u30FB${[...state.roadProblems].map(x => PROBLEM_TEXT[x]).join(`
\u30FB`)}

\u3053\u306E\u307E\u307E\u751F\u6210\u3057\u307E\u3059\u304B\uFF1F`)) {
    return;
  }
  // 線路を横切るなら、踏切を置くか確認する（置くときは線路を残したまま道路を通し、上に踏切をかぶせる）
  let wantXing = false;
  // 線路を引く（道床の「道路」を作ってから、線路メッシュと RailPoint を足す）
  let railRoad = railDrawing();
  if (!force && !railRoad && $("rRail").value === "keep") {
    let nHit = countRailHits(state.roadPoints.map(p => [p.x, p.z]), railSegs());
    if (nHit && confirm(`\u3053\u306E\u9053\u8DEF\u306F\u7DDA\u8DEF\u3068\u4EA4\u5DEE\u3057\u307E\u3059\uFF08\u7DDA\u8DEF ${nHit} \u672C\uFF09\u3002\u8E0F\u5207\u3092\u8A2D\u7F6E\u3057\u3066\u3082\u3088\u3044\u3067\u3059\u304B\uFF1F

\u63D0\u6848\uFF1A\u8E0F\u5207\u3092\u30E1\u30C3\u30B7\u30E5\u3067\u8A2D\u7F6E\u3057\u307E\u3059\u3002
\u30FB\u6A2A\u65AD\u9053\u8DEF\uFF1A\u30B3\u30F3\u30AF\u30EA\u306E\u677F\u3092\u300C\u59CB\u7AEF\uFF08\u30B9\u30ED\u30FC\u30D7\uFF09\u2192 \u7DDA\u8DEF\u306E\u677F \u2192 \u7DDA\u8DEF\u306E\u9593\u306E\u677F \u2192 \u2026 \u2192 \u7D42\u7AEF\uFF08\u30B9\u30ED\u30FC\u30D7\uFF09\u300D\u3068\u3064\u306A\u304E\u3001\u4E0A\u9762\u3092\u30EC\u30FC\u30EB\u306E\u9802\u9762\u306B\u305D\u308D\u3048\u307E\u3059\u3002
\u30FB\u9053\u8DEF\u306F\u7DDA\u8DEF\u306E\u9053\u5E8A\uFF08\u30D9\u30FC\u30B8\u30E5\u306E\u571F\u53F0\uFF09\u306E\u624B\u524D\u3067\u5207\u308A\u3001\u8E0F\u5207\u304C\u7D42\u308F\u3063\u305F\u3068\u3053\u308D\u304B\u3089\u518D\u958B\u3057\u307E\u3059\uFF08\u7DDA\u8DEF\u306E\u5730\u5F62\u306F\u524A\u308A\u307E\u305B\u3093\uFF09\u3002\u8E0F\u5207\u306E\u524D\u5F8C\u306F\u3001\u59CB\u70B9 \u2192 \u8E0F\u5207\u306E\u59CB\u70B9 \u2192 \u8E0F\u5207\u306E\u7D42\u70B9 \u2192 \u7D42\u70B9 \u306E\u9AD8\u3055\u3067\u901A\u3057\u307E\u3059\u3002
\u30FB\u65E5\u672C\u5F0F\u306E\u8E0F\u5207\u8B66\u5831\u6A5F\uFF08\u2715\u306E\u8B66\u6A19\u30FB\u8D64\u3044\u8B66\u5831\u706F\uFF09\u3068\u906E\u65AD\u6A5F\uFF08\u8155\u306F\u4E0A\u3052\u305F\u72B6\u614B\u3067\u56FA\u5B9A\uFF09\u3092\u3001\u4E21\u5074\u306E\u5DE6\u624B\u306B 1 \u7D44\u305A\u3064\u7F6E\u304D\u307E\u3059\u3002
\u30FB\u5F53\u305F\u308A\u5224\u5B9A\u306F\u9577\u3044\u7BB1\u3060\u3051\u3067\u3059\u3002

\u30AD\u30E3\u30F3\u30BB\u30EB\u3059\u308B\u3068\u3001\u3053\u308C\u307E\u3067\u3069\u304A\u308A\u7DDA\u8DEF\u306B\u304B\u304B\u308B\u30A8\u30E9\u30FC\u306B\u306A\u308A\u307E\u3059\u3002`)) {
      wantXing = true;
    }
  }
  try {
    let T = state.terrain;
    let s = await ensureTerrainSoup();
    setStatus(railRoad ? "線路を生成しています…" : "道路を生成しています…");
    await new Promise(r => setTimeout(r, 20));
    let t0 = performance.now();
    // 端どうしをつなぐだけ（分岐点でない）ときは重なりの処理はしない（つなぎ目の断面で途切れるのを防ぐ）
    // つないだ既存の道路（端・分岐点・途中）を渡して、重なる部分を分岐・合流の形にする
    let joints = state.roadPoints.filter(p => p.joint === "mid" || p.branch);
    let avoid = state.roadLog.filter(r => joints.some(j => {
      for (let k = 0; k < r.line.length; k += 3) {
        if (Math.hypot(r.line[k] - j.x, r.line[k + 2] - j.z) < 1) {
          return true;
        }
      }
      return false;
    })).map(r => ({
      line: r.line,
      half: r.half,
      lane: r.lane
    }));
    // 交差点で区間に分けて、順に作る
    let prm0 = {
      ...roadPrm(),
      force
    };
    // 踏切：先に踏切の板を決めて、道路はその手前で切る（踏切の始点まで／踏切の終点から、の区間に分けて作る）
    let pieces = [state.roadPoints];
    let plans = null;
    let trackPrep = null;
    let railRoad2 = railRoad && state.trackDouble ? state.trackDouble : 0;
    if (railRoad2) {
      prm0.railKeep = false;
      prm0.lane += railRoad2;
      prm0.railWiden = 0;
      let points = state.roadPoints.map(tt => ({
        ...tt,
        railSnap: false
      }));
      let U = points[0];
      let X = points[1];
      let $ = Math.hypot(X.x - U.x, X.z - U.z) || 1;
      let V = (X.x - U.x) / $;
      let j = (X.z - U.z) / $;
      let at = worldChains();
      let st = (tt, lt) => {
        let ft = at.length ? nearestOnChains(at, tt, lt) : null;
        if (!ft || ft.d > 1.5) {
          return null;
        }
        let P = ft.c.P;
        let xt = P.length - 1;
        for (let [k, nb] of [[0, 1], [xt, xt - 1]]) {
          if (ft.c.deg[k] <= 1 && Math.hypot(tt - P[k][0], lt - P[k][2]) < 2) {
            return {
              ...ft,
              cont: {
                k,
                nb
              },
              x: P[k][0],
              y: P[k][1],
              z: P[k][2]
            };
          }
        }
        return null;
      };
      let lines = [1, -1].map(sg => ({
        sg,
        a: st(U.x - j * sg * railRoad2 / 2, U.z + V * sg * railRoad2 / 2)
      }));
      if (lines.every(tt => tt.a)) {
        let tt = lines.map(Tt => {
          let P = Tt.a.c.P;
          let k = Tt.a.cont.k;
          let nb = Tt.a.cont.nb;
          return {
            x: P[k][0],
            y: P[k][1],
            z: P[k][2],
            dx: P[k][0] - P[nb][0],
            dz: P[k][2] - P[nb][2]
          };
        });
        let lt = tt[0].dx + tt[1].dx;
        let ft = tt[0].dz + tt[1].dz;
        let nt = Math.hypot(lt, ft) || 1;
        lt /= nt;
        ft /= nt;
        if (lt * V + ft * j < 0.9) {
          lt = V;
          ft = j;
        }
        let x = (tt[0].x + tt[1].x) / 2;
        let z = (tt[0].z + tt[1].z) / 2;
        let y = U.y ?? (tt[0].y + tt[1].y) / 2;
        let mt = points.slice(1).filter(Tt => Math.hypot(Tt.x - x, Tt.z - z) > 12);
        let St = Tt => {
          if (U.y == null || !mt.length || mt[0].y == null) {
            return U.y;
          }
          let Bt = Math.hypot(mt[0].x - x, mt[0].z - z) || 1;
          return U.y + (mt[0].y - U.y) * Tt / Bt;
        };
        points.length = 0;
        points.push({
          ...U,
          x: x - lt * 4,
          z: z - ft * 4,
          y: U.y,
          lead: true
        }, {
          ...U,
          x,
          z,
          y
        }, {
          ...U,
          x: x + lt * 8,
          z: z + ft * 8,
          y: St(8)
        }, ...mt);
      }
      trackPrep = {
        points,
        branch: [null, null],
        sections: [],
        gap: railRoad2,
        snapped: 0,
        parallel: 0,
        extended: lines.filter(tt => tt.a).length,
        double: railRoad2,
        lines
      };
      pieces = [points];
      if (points.some(tt => tt.y != null)) {
        prm0.heightMode = "points";
      }
    } else if (railRoad) {
      // 分岐・複線で既存の線路の道床に重ねるため
      prm0.railKeep = false;
      trackPrep = prepareTrackPoints(state.roadPoints, prm0);
      {
        // 既存の線路を横切る（平面交差）のはまだ作れない：分岐の点のまわり以外で交わるなら確認する
        let P = trackPrep.points;
        let br = trackPrep.branch.filter(Boolean);
        let nx = 0;
        for (let i = 0; i < P.length - 1; i++) {
          for (let g of railSegs()) {
            let rx = P[i + 1].x - P[i].x;
            let rz = P[i + 1].z - P[i].z;
            let sx = g[3] - g[0];
            let sz = g[5] - g[2];
            let den = rx * sz - rz * sx;
            if (Math.abs(den) < 1e-9) {
              continue;
            }
            let wx = g[0] - P[i].x;
            let wz = g[2] - P[i].z;
            let t = (wx * sz - wz * sx) / den;
            let u = (wx * rz - wz * rx) / den;
            if (t < 0 || t > 1 || u < 0 || u > 1) {
              continue;
            }
            let x = P[i].x + rx * t;
            let z = P[i].z + rz * t;
            if (!br.some(h => Math.hypot(x - h.x, z - h.z) < 25)) {
              nx++;
            }
          }
        }
        if (nx && !confirm(`\u3053\u306E\u7DDA\u8DEF\u306F\u65E2\u5B58\u306E\u7DDA\u8DEF\u3068 ${nx} \u304B\u6240\u3067\u4EA4\u5DEE\u3057\u307E\u3059\u3002\u7DDA\u8DEF\u3069\u3046\u3057\u306E\u5E73\u9762\u4EA4\u5DEE\u306F\u307E\u3060\u4F5C\u308C\u307E\u305B\u3093\uFF08\u4EA4\u5DEE\u3059\u308B\u3068\u3053\u308D\u306E\u9053\u5E8A\u304C\u6B20\u3051\u3001RailPoint \u3082\u3064\u306A\u304C\u308A\u307E\u305B\u3093\uFF09\u3002

\u3053\u306E\u307E\u307E\u5F15\u304D\u307E\u3059\u304B\uFF1F`)) {
          setStatus("");
          return;
        }
      }
      pieces = [trackPrep.points];
      if (trackPrep.snapped) {
        prm0.heightMode = "points";
      }
    }
    if (wantXing) {
      plans = planCrossings(state.roadPoints, prm0);
      if (plans && plans.list.length) {
        pieces = plans.pieces;
        prm0.heightMode = "points";
      }
    }
    let curSoup = s;
    let curIdx = T.idx;
    let res = null;
    let nJx = 0;
    let tunW = [...(state.tunnels || [])];
    let nDouble = 0;
    let nTun = 0;
    let tunLen = 0;
    let allPolys = [];
    let allProfiles = [];
    let agg = {
      maxCut: 0,
      maxFill: 0,
      removed: 0,
      rocks: 0,
      bridges: 0,
      bridgeLen: 0,
      piers: 0
    };
    let totalLen = 0;
    for (let pts of pieces) {
      // 線路は道路と交差点を作らない
      let jx = railRoad ? {
        segs: [{
          points: pts,
          capStart: null,
          capEnd: null
        }],
        far: [],
        crossings: 0,
        tees: 0
      } : splitAtJunctions(pts, prm0);
      if (jx.far.length && !confirm(`\u65E2\u5B58\u306E\u5730\u4E0A\u306E\u9053\u8DEF\u3068\u3001\u9AD8\u3055\u304C ${Math.max(...jx.far).toFixed(0)}m \u3082\u9055\u3046\u3068\u3053\u308D\u3067\u4EA4\u308F\u308A\u307E\u3059\u3002\u3053\u306E\u307E\u307E\u3060\u3068\u65E2\u5B58\u306E\u9053\u8DEF\u3092\u5207\u308A\u5D29\u3057\u307E\u3059\u3002
\u4EA4\u308F\u308B\u6240\u3092\u9AD8\u67B6\u306B\u3059\u308B\u304B\u3001\u70B9\u306E\u9AD8\u3055\u3092\u65E2\u5B58\u306E\u9053\u8DEF\u306B\u8FD1\u3065\u3051\u308B\u3068\u4EA4\u5DEE\u70B9\u306B\u306A\u308A\u307E\u3059\u3002

\u3053\u306E\u307E\u307E\u751F\u6210\u3057\u307E\u3059\u304B\uFF1F`)) {
        setStatus("");
        return;
      }
      nJx += jx.crossings * 2 + jx.tees;
      for (let sg of jx.segs) {
        let r;
        let tunPrm = {
          tunnelRecs: railRoad && !railRoad2 ? tunW.filter(q => q.rail) : [],
          tunnelGap: railRoad ? +$("rGatchGap").value || NEWTRACK.gap : 0,
          tunnelRanges: state.tunnelRanges || null
        };
        try {
          r = buildRoad(curSoup, sg.points, {
            ...prm0,
            ...tunPrm,
            avoid,
            capStart: sg.capStart,
            capEnd: sg.capEnd
          }, curIdx);
        } catch (err) {
          // 踏切のときは、法面が近くの線路の道床にかかっても、線路を残したまま重ねて作る（道床は削らない）
          if (!wantXing || !/線路/.test(err.message)) {
            throw err;
          }
          r = buildRoad(curSoup, sg.points, {
            ...prm0,
            ...tunPrm,
            force: true,
            avoid,
            capStart: sg.capStart,
            capEnd: sg.capEnd
          }, curIdx);
        }
        if (r.stats.tunnelSpecs) {
          tunW = tunW.filter(q => !(r.stats.tunnelJoined || []).includes(q.id));
          for (let sp of r.stats.tunnelSpecs) {
            tunW.push({
              id: "t" + Date.now().toString(36) + Math.random().toString(36).slice(2, 6),
              kind: "tunnel",
              rail: railRoad,
              ...sp
            });
          }
          nDouble += r.stats.tunnelDouble || 0;
          nTun += r.stats.tunnels || 0;
          tunLen += r.stats.tunnelLen || 0;
        }
        if (!railRoad || !state.noTerrain) {
          curSoup = r.soup;
          curIdx = TerrainIndex.ground(curSoup);
        }
        allPolys.push(...r.polys);
        allProfiles.push(r.profile);
        totalLen += r.length;
        for (let k of ["removed", "rocks", "bridges", "bridgeLen", "piers"]) {
          agg[k] += r.stats[k];
        }
        agg.maxCut = Math.max(agg.maxCut, r.stats.maxCut);
        agg.maxFill = Math.max(agg.maxFill, r.stats.maxFill);
        res = r;
      }
    }
    if (!res) {
      throw new Error("交差点どうしが近すぎて、道路を作る区間がありません。");
    }
    res = {
      ...res,
      soup: curSoup,
      polys: allPolys,
      profiles: allProfiles,
      length: totalLen,
      stats: {
        ...res.stats,
        ...agg
      },
      junctions: nJx
    };
    // 取り消し用の履歴（最大 30 回分）：地形・木・道路の記録・そのとき打っていた点
    T.hist = T.hist || [];
    T.hist.push({
      soup: T.soup,
      trees: state.trees ? {
        ...state.trees
      } : null,
      ptrees: T.parts.map(pt => pt.trees ? {
        ...pt.trees
      } : null),
      log: JSON.stringify(state.roadLog),
      tun: JSON.stringify(state.tunnels || []),
      points: JSON.parse(JSON.stringify(state.roadPoints))
    });
    if (T.hist.length > 30) {
      T.hist.shift();
    }
    T.soup = res.soup;
    T.idx = curIdx;
    T.modified = true;
    state.tunnels = tunW;
    persistRoadLog();
    let xingMsg = "";
    if (wantXing && plans) {
      let xr = await addCrossings(plans.list, roadPrm());
      T.hist[T.hist.length - 1].xing = xr;
      xingMsg = xr.made.length ? ` \uFF0F \u8E0F\u5207 ${xr.made.length} \u304B\u6240\uFF08${xr.made.map(m => `\u7DDA\u8DEF ${m.tracks} \u672C\u30FB${m.len.toFixed(0)} m`).join("、")}\uFF09` : " ／ 踏切にできる交差が見つかりませんでした";
    }
    if (railRoad && trackPrep) {
      let tr;
      if (trackPrep.double) {
        let U = [];
        for (let $ of trackPrep.lines) {
          let V = $.sg * trackPrep.double / 2;
          let j = res.profiles.map(at => ({
            ...at,
            samples: at.samples.map(st => ({
              ...st,
              x: st.x - st.tz * V,
              z: st.z + st.tx * V
            }))
          }));
          chainCache = null;
          U.push(addNewTrack(j, {
            points: [],
            branch: [$.a, null],
            sections: [],
            gap: trackPrep.double
          }));
        }
        let byKey = new Map();
        for (let $ of U) {
          for (let [V, j] of $.before) {
            if (!byKey.has(V)) {
              byKey.set(V, j);
            }
          }
        }
        tr = {
          made: U.flatMap($ => $.made),
          before: [...byKey],
          files: U.flatMap($ => $.files),
          length: U.reduce(($, V) => $ + V.length, 0),
          nodes: U.reduce(($, V) => $ + V.nodes, 0),
          branches: 0
        };
        chainCache = null;
      } else {
        tr = addNewTrack(res.profiles, trackPrep);
      }
      {
        // 線路の下の道床を塗り直す：地形を張り直した範囲で、既存の線路の道床の色が欠けたり、法面の色がかぶったりするのを、線路に沿った帯の形に切って直す
        let x0 = Infinity;
        let z0 = Infinity;
        let x1 = -Infinity;
        let z1 = -Infinity;
        for (let [x, z] of res.polys.flat()) {
          x0 = Math.min(x0, x);
          x1 = Math.max(x1, x);
          z0 = Math.min(z0, z);
          z1 = Math.max(z1, z);
        }
        let bb = [x0 - 60, z0 - 60, x1 + 60, z1 + 60];
        // 既存の線路の道床の色：グレーに塗り替えてあればグレー、そうでなければ元のベージュ
        let nG = 0;
        let nB = 0;
        {
          let c = T.soup.col;
          let G = RAIL_COLS[2];
          let Bc = RAIL_COLS[0];
          for (let o = 0; o < c.length; o += 9) {
            if (c[o] === G[0] && c[o + 1] === G[1] && c[o + 2] === G[2]) {
              nG++;
            } else if (c[o] === Bc[0] && c[o + 1] === Bc[1] && c[o + 2] === Bc[2]) {
              nB++;
            }
          }
        }
        let oldCol = nG >= nB ? RAIL_COLS[2] : RAIL_COLS[0];
        // 既存の線路 → 引いた線路 の順に塗る
        let strips = [[], []];
        for (let c of worldChains()) {
          for (let i = 0; i < c.P.length - 1; i++) {
            let A = c.P[i];
            let B = c.P[i + 1];
            if (Math.max(A[0], B[0]) < bb[0] || Math.min(A[0], B[0]) > bb[2] || Math.max(A[2], B[2]) < bb[1] || Math.min(A[2], B[2]) > bb[3]) {
              continue;
            }
            let nt = isNewTrack(c.ids[i]) && isNewTrack(c.ids[i + 1]);
            let dy = nt ? NEWTRACK.rpAboveBed : 0.5;
            let half = nt ? NEWTRACK.bedHalf : RAIL.bed;
            let n0 = chainNormal(c.P, i);
            let n1 = chainNormal(c.P, i + 1);
            strips[nt ? 1 : 0].push({
              q: [[A[0] + n0[0] * half, A[2] + n0[1] * half], [B[0] + n1[0] * half, B[2] + n1[1] * half], [B[0] - n1[0] * half, B[2] - n1[1] * half], [A[0] - n0[0] * half, A[2] - n0[1] * half]],
              a: [A[0], A[1] - dy, A[2]],
              b: [B[0], B[1] - dy, B[2]],
              col: nt ? COL_BALLAST : oldCol
            });
          }
        }
        let rp = repaintBeds(T.soup, [...strips[0], ...strips[1]], bb);
        if (rp.painted) {
          T.soup = rp.soup;
          T.idx = TerrainIndex.ground(T.soup);
        }
        // 道床の色と草の色がまじった三角形（にじみ）を 1 色に
        unifyBleed(T.soup, bb);
      }
      // 引いた線路も、次の吸着・自動追従の対象にする
      T.hist[T.hist.length - 1].xing = tr;
      T.hist[T.hist.length - 1].kind = "track";
      chainCache = null;
      xingMsg = tr.made.length ? ` \uFF0F \u7DDA\u8DEF ${tr.length.toFixed(0)} m\uFF08RailPoint ${tr.nodes} \u500B${tr.branches ? `\u30FB\u5206\u5C90 ${tr.branches} \u304B\u6240` : ""}${trackPrep.extended ? `\u30FB\u65E2\u5B58\u306E\u7DDA\u8DEF\u304B\u3089\u5EF6\u9577 ${trackPrep.extended} \u304B\u6240` : ""}${trackPrep.parallel ? `\u30FB\u5E73\u884C\u7DDA\u306B\u5438\u7740\u3057\u305F\u70B9 ${trackPrep.parallel} \u500B` : ""}\uFF09` : " ／ 線路を作れませんでした";
      // 分岐の 2 本がほとんど重なったまま続くと、見た目が崩れて列車も迷う → 知らせる
      state.flatBranches = [];
      for (let RT of tr.made.length ? railTiles() : []) {
        for (let q of flatBranches(parseTrackGraph(RT.get() || ""))) {
          let x = q.x + RT.ox;
          let z = q.z + RT.oz;
          if (state.roadPoints.some(p => Math.hypot(p.x - x, p.z - z) < 45)) {
            state.flatBranches.push({ id: q.id, x: +x.toFixed(1), z: +z.toFixed(1), overlap: q.overlap });
          }
        }
      }
      if (state.flatBranches.length) {
        xingMsg += ` \uFF0F \u26A0 分岐の線路が ${Math.max(...state.flatBranches.map(q => q.overlap))} m も重なっています（分岐の少し先の点を、もとの線路から離して打つと直ります）`;
      }
    }
    // 線路の道床は道路の記録に入れない（道路が吸着しないように）
    if (!railRoad) {
      for (let pf of res.profiles) {
        state.roadLog.push(makeRoadRecord({
          profile: pf
        }, roadPrm()));
      }
    }
    persistRoadLog();
    updateRoadLogInfo();
    updateMeshStats();
    let treeMsg = "";
    let treeN = 0;
    // 道路のかかるタイル（保存のときに書き出す）
    let mnx = Infinity;
    let mxx = -Infinity;
    let mnz = Infinity;
    let mxz = -Infinity;
    for (let [x, z] of [...res.polys.flat(), ...res.profiles.flatMap(pf => pf.samples.map(q => [q.x, q.z]))]) {
      mnx = Math.min(mnx, x);
      mxx = Math.max(mxx, x);
      mnz = Math.min(mnz, z);
      mxz = Math.max(mxz, z);
    }
    T.dirtyParts = T.dirtyParts || new Set();
    for (let pt of T.parts) {
      if (mxx > pt.ox - TILE / 2 - 60 && mnx < pt.ox + TILE / 2 + 60 && mxz > pt.oz - TILE / 2 - 60 && mnz < pt.oz + TILE / 2 + 60) {
        T.dirtyParts.add(pt.name);
      }
    }
    for (let pt of T.parts) {
      let tr = pt.primary ? state.trees : pt.trees;
      if (!tr) {
        continue;
      }
      let f = {
        text: tr.text,
        removed: 0
      };
      for (let poly of res.polys) {
        let g = filterInstances(f.text, poly.map(([x, z]) => [x - pt.ox, z - pt.oz]));
        f = {
          text: g.text,
          removed: f.removed + g.removed
        };
      }
      if (f.removed) {
        tr.text = f.text;
        tr.changed = true;
        treeN += f.removed;
        if (pt.primary) {
          renderTrees(f.text);
        } else {
          renderPartTrees(pt);
        }
      }
    }
    if (treeN) {
      treeMsg = ` \uFF0F \u6728 ${treeN} \u672C\u3092\u64A4\u53BB`;
    }
    showTerrain();
    state.roadPoints = [];
    state.roadSel = -1;
    updateRoadPreview();
    updateUndoBtn();
    markDirty();
    let st = res.stats;
    let verts = T.soup.pos.length / 3;
    // 読み込んでいるタイルの外にはみ出していないか
    // タイルの外周にかかっていないか（隣のタイルとの境目は未対応）
    let inside = (x, z) => T.parts.some(pt => Math.abs(x - pt.ox) <= TILE / 2 + 0.5 && Math.abs(z - pt.oz) <= TILE / 2 + 0.5);
    if (res.polys.flat().some(([x, z]) => !inside(x, z))) {
      alert(`${railRoad ? "線路の道床" : "道路"}\uFF08\u6CD5\u9762\u3092\u542B\u3080\uFF09\u304C\u3001\u8AAD\u307F\u8FBC\u3093\u3067\u3044\u308B\u30BF\u30A4\u30EB\u306E\u5916\u306B\u304B\u304B\u3063\u3066\u3044\u307E\u3059\u3002${railRoad ? "外にはみ出した部分の線路（RailPoint）は作りません。" : ""}${gridOf(state.tile.name) ? "隣のタイルを「＋」で追加してから引くと、境目もつながります。" : "この部分の地形は隣のタイルにないため、ゲームで隙間が出る可能性があります。"}`);
    }
    setStatus(`${railRoad ? "線路" : "道路"}\u3092\u751F\u6210\u3057\u307E\u3057\u305F\uFF1A\u5EF6\u9577 ${res.length.toFixed(0)} m\u3001\u5207\u308A\u4E0B\u3052\u6700\u5927 ${st.maxCut.toFixed(1)} m\u30FB\u76DB\u308A\u4E0A\u3052\u6700\u5927 ${st.maxFill.toFixed(1)} m\u3001\u5730\u5F62\u306E\u4E09\u89D2\u5F62 ${st.removed} \u679A\u3092\u5F35\u308A\u76F4\u3057${st.rocks ? `\u3001\u5CA9 ${st.rocks} \u500B\u3092\u64A4\u53BB` : ""}${st.bridges ? `\u3001\u9AD8\u67B6 ${st.bridges} \u304B\u6240\uFF08\u7D04 ${st.bridgeLen.toFixed(0)} m\u30FB\u6A4B\u811A ${st.piers} \u672C\uFF09` : ""}${res.junctions ? `\u3001\u4EA4\u5DEE\u70B9 ${res.junctions} \u304B\u6240` : ""}${nTun ? `\u3001\u30C8\u30F3\u30CD\u30EB ${nTun} \u304B\u6240\uFF08\u7D04 ${tunLen.toFixed(0)} m${nDouble ? `\u30FB\u3046\u3061 ${nDouble} \u304B\u6240\u306F\u96A3\u306E\u30C8\u30F3\u30CD\u30EB\u3068\u5408\u308F\u305B\u3066\u8907\u7DDA\u30C8\u30F3\u30CD\u30EB\u306B\u4F5C\u308A\u76F4\u3057` : ""}\uFF09` : ""}${treeMsg}${xingMsg}\uFF08${((performance.now() - t0) / 1000).toFixed(1)} \u79D2\u3001\u9802\u70B9 ${verts}\uFF09`);
  } catch (e) {
    console.error(e);
    setStatus(`${railDrawing() ? "線路" : "道路"}\u3092\u751F\u6210\u3067\u304D\u307E\u305B\u3093\u3067\u3057\u305F: ${e.message}`);
    if (force) {
      alert("無理やり引いても作れませんでした: " + e.message);
      return;
    }
    if (await askForce(e.message)) {
      return generateRoad(true);
    }
  } finally {
    state.forceRoad = false;
  }
}

function updateUndoBtn() {
  let n = state.terrain && state.terrain.hist ? state.terrain.hist.length : 0;
  $("rUndoTerrain").disabled = !n;
  $("rUndoTerrain").textContent = n ? `\u21B6 \u9053\u8DEF\u3092\u53D6\u308A\u6D88\u3059\uFF08\u3042\u3068 ${n} \u56DE\uFF09` : "↶ 道路を取り消す";
  $("tUndo").disabled = !n;
  $("tUndo").textContent = n ? `\u21B6 \u53D6\u308A\u6D88\u3059\uFF08\u3042\u3068 ${n} \u56DE\u30FBCtrl+Z\uFF09` : "↶ 取り消す（Ctrl+Z）";
  $("railUndoTrack").disabled = !n;
  $("railUndoTrack").textContent = n ? `\u21B6 \u53D6\u308A\u6D88\u3059\uFF08\u3042\u3068 ${n} \u56DE\u30FBCtrl+Z\uFF09` : "↶ 取り消す";
}

// フラットアイランド：開いているタイルの地形を、平らな箱の島に置き換える
async function makeFlatIsland() {
  let T = state.terrain;
  if (!T) {
    setStatus("このタイルには編集できる地形メッシュがありません");
    return;
  }
  await ensureTerrainSoup();
  let pt = T.parts.find(p => p.primary) || T.parts[0];
  let own = ownerOfTris(T);
  let k0 = T.parts.indexOf(pt);
  let m = Math.max(0, +$("flatMargin").value || 0);
  let top = Math.max(1, +$("flatTop").value || 5);
  let dep = Math.max(2, +$("flatDepth").value || 20);
  let cell = Math.max(2, +$("flatCell").value || 10);
  let lim = [pt.ox - TILE / 2 + 1, pt.ox + TILE / 2 - 1, pt.oz - TILE / 2 + 1, pt.oz + TILE / 2 - 1];
  let x0;
  let x1;
  let z0;
  let z1;
  if ($("flatRange").value === "tile") {
    x0 = lim[0] + m;
    x1 = lim[1] - m;
    z0 = lim[2] + m;
    z1 = lim[3] - m;
  } else {
    x0 = z0 = Infinity;
    x1 = z1 = -Infinity;
    let P = T.soup.pos;
    for (let t = 0; t < P.length / 9; t++) {
      if (own[t] === k0) {
        for (let v = 0; v < 3; v++) {
          let o = t * 9 + v * 3;
          if (P[o + 1] > 0.3) {
            x0 = Math.min(x0, P[o]);
            x1 = Math.max(x1, P[o]);
            z0 = Math.min(z0, P[o + 2]);
            z1 = Math.max(z1, P[o + 2]);
          }
        }
      }
    }
    if (!isFinite(x0)) {
      setStatus("このタイルには水面より上の地面がありません（「タイルいっぱい」を選んでください）");
      return;
    }
    x0 = Math.max(lim[0], x0 - m);
    x1 = Math.min(lim[1], x1 + m);
    z0 = Math.max(lim[2], z0 - m);
    z1 = Math.min(lim[3], z1 + m);
  }
  if (x1 - x0 < 4 || z1 - z0 < 4) {
    setStatus("島が小さすぎます");
    return;
  }
  if (!confirm(`${pt.name} \u306E\u5730\u5F62\u3092\u3001${(x1 - x0).toFixed(0)} m \xD7 ${(z1 - z0).toFixed(0)} m\u30FB\u9AD8\u3055 ${top} m \u306E\u5E73\u3089\u306A\u7BB1\u306E\u5CF6\u306B\u7F6E\u304D\u63DB\u3048\u307E\u3059\uFF08\u6728\u306F\u64A4\u53BB\u3057\u307E\u3059\uFF09\u3002\u3088\u308D\u3057\u3044\u3067\u3059\u304B\uFF1F`)) {
    return;
  }
  (T.hist = T.hist || []).push({
    label: "flat",
    soup: T.soup,
    trees: state.trees ? {
      ...state.trees
    } : null,
    ptrees: T.parts.map(p => p.trees ? {
      ...p.trees
    } : null),
    log: JSON.stringify(state.roadLog),
    tun: JSON.stringify(state.tunnels || []),
    points: JSON.parse(JSON.stringify(state.roadPoints))
  });
  let keep = filterSoup(T.soup, t => own[t] !== k0);
  let box = flatIslandSoup(x0, x1, z0, z1, top, -dep, cell);
  let cat = (a, b, C) => {
    let r = new C(a.length + b.length);
    r.set(a);
    r.set(b, a.length);
    return r;
  };
  T.soup = {
    pos: cat(keep.pos, box.pos, Float32Array),
    col: cat(keep.col, box.col, Uint8Array),
    nor: cat(keep.nor, box.nor, Float32Array)
  };
  T.idx = TerrainIndex.ground(T.soup);
  T.modified = true;
  state.sculpt = null;
  T.dirtyParts = T.dirtyParts || new Set();
  T.dirtyParts.add(pt.name);
  let treeN = 0;
  if (state.trees) {
    let g = filterInstances(state.trees.text, [[-TILE, -TILE], [TILE, -TILE], [TILE, TILE], [-TILE, TILE]]);
    if (g.removed) {
      state.trees = {
        ...state.trees,
        text: g.text,
        changed: true
      };
      treeN = g.removed;
      renderTrees(g.text);
    }
  }
  showTerrain();
  markDirty();
  updateMeshStats();
  updateUndoBtn();
  updateTerrInfo();
  setStatus(`\u30D5\u30E9\u30C3\u30C8\u30A2\u30A4\u30E9\u30F3\u30C9\u306B\u3057\u307E\u3057\u305F\uFF08${(x1 - x0).toFixed(0)} m \xD7 ${(z1 - z0).toFixed(0)} m\u30FB\u4E0A\u9762\u306F\u6D77\u9762\u304B\u3089 ${top} m\u30FB\u4E09\u89D2\u5F62 ${box.pos.length / 9} \u679A${treeN ? `\u30FB\u6728 ${treeN} \u672C\u3092\u64A4\u53BB` : ""}\uFF09\u3002\u4FDD\u5B58\u3059\u308B\u3068\u53CD\u6620\u3055\u308C\u307E\u3059`);
}
$("flatMake").onclick = () => makeFlatIsland().catch(e => {
  console.error(e);
  setStatus("フラットアイランドにできませんでした: " + e.message);
});
// 並んだ線路のあいだ（中心の間隔 6.4 m まで）に細く残った草色の三角形を、道床の色にする
function fillBetweenTracks(soup) {
  let cell = 8;
  let grid = new Map();
  for (let g of railSegs()) {
    for (let i = Math.floor((Math.min(g[0], g[3]) - 4) / cell); i <= Math.floor((Math.max(g[0], g[3]) + 4) / cell); i++) {
      for (let j = Math.floor((Math.min(g[2], g[5]) - 4) / cell); j <= Math.floor((Math.max(g[2], g[5]) + 4) / cell); j++) {
        let k = i + "," + j;
        if (!grid.has(k)) {
          grid.set(k, []);
        }
        grid.get(k).push(g);
      }
    }
  }
  // いちばん近い線路への向きと、反対側でいちばん近い線路
  let near = (x, z) => {
    let hits = [];
    for (let g of grid.get(Math.floor(x / cell) + "," + Math.floor(z / cell)) || []) {
      let vx = g[3] - g[0];
      let vz = g[5] - g[2];
      let u = Math.max(0, Math.min(1, ((x - g[0]) * vx + (z - g[2]) * vz) / (vx * vx + vz * vz || 1)));
      let dx = g[0] + vx * u - x;
      let dz = g[2] + vz * u - z;
      hits.push([Math.hypot(dx, dz), dx, dz, g[1] + (g[4] - g[1]) * u]);
    }
    return hits.sort((a, b) => a[0] - b[0]);
  };
  let B = [104, 102, 98];
  let p = soup.pos;
  let c = soup.col;
  let out = [];
  for (let t = 0; t < p.length / 9; t++) {
    let o = t * 9;
    let x = (p[o] + p[o + 3] + p[o + 6]) / 3;
    let z = (p[o + 2] + p[o + 5] + p[o + 8]) / 3;
    // 草・土・砂の色だけ（灰色＝道床や構造物はそのまま）
    if (Math.max(c[o], c[o + 1], c[o + 2]) - Math.min(c[o], c[o + 1], c[o + 2]) < 14 || !grid.has(Math.floor(x / cell) + "," + Math.floor(z / cell))) {
      continue;
    }
    let h = near(x, z);
    if (!h.length || h[0][0] > 3.4) {
      continue;
    }
    let q = h.find(k => k[0] <= 4.4 && k[0] + h[0][0] <= 6.4 && k[1] * h[0][1] + k[2] * h[0][2] < -0.5 * k[0] * h[0][0]);
    if (!q || Math.abs((p[o + 1] + p[o + 4] + p[o + 7]) / 3 - h[0][3] + 0.5) > 0.7) {
      continue;
    }
    let ok = [0, 3, 6].every(v => {
      let w = near(p[o + v], p[o + v + 2]);
      return w.length && w[0][0] < 3.4;
    });
    if (ok) {
      for (let v = 0; v < 9; v++) {
        c[o + v] = B[v % 3];
      }
      out.push(t);
    }
  }
  return out;
}

// 色のにじみを直す（ボタン）：道床・道路の色と草の色がまじった三角形を、開いているタイル全体で 1 色にそろえる
async function fixBleed() {
  let T = state.terrain;
  if (!T) {
    setStatus("このタイルには編集できる地形メッシュがありません");
    return;
  }
  await ensureTerrainSoup();
  (T.hist = T.hist || []).push({
    label: "bleed",
    soup: {
      pos: T.soup.pos,
      col: T.soup.col.slice(),
      nor: T.soup.nor
    },
    trees: state.trees ? {
      ...state.trees
    } : null,
    ptrees: T.parts.map(p => p.trees ? {
      ...p.trees
    } : null),
    log: JSON.stringify(state.roadLog),
    tun: JSON.stringify(state.tunnels || []),
    points: JSON.parse(JSON.stringify(state.roadPoints))
  });
  let ch = [...new Set([...unifyBleed(T.soup), ...fillBetweenTracks(T.soup)])];
  if (!ch.length) {
    T.hist.pop();
    setStatus("色のにじみ（道床・道路と草の色がまじった三角形）は見つかりませんでした");
    return;
  }
  let own = ownerOfTris(T);
  T.dirtyParts = T.dirtyParts || new Set();
  for (let t of ch) {
    let pt = T.parts[own[t]];
    if (pt) {
      T.dirtyParts.add(pt.name);
    }
  }
  T.modified = true;
  state.sculpt = null;
  showTerrain();
  markDirty();
  updateUndoBtn();
  setStatus(`\u8272\u306E\u306B\u3058\u307F\u3092\u76F4\u3057\u307E\u3057\u305F\uFF08\u4E09\u89D2\u5F62 ${ch.length} \u679A\u3092 1 \u8272\u306B\uFF09\u3002\u4FDD\u5B58\u3059\u308B\u3068\u53CD\u6620\u3055\u308C\u307E\u3059\u3002Ctrl+Z \u3067\u623B\u305B\u307E\u3059`);
}
$("bleedFix").onclick = () => fixBleed().catch(e => {
  console.error(e);
  setStatus("にじみを直せませんでした: " + e.message);
});
function undoRoad() {
  let n = app_q5();
  polesAfterEdit();
  return n;
}

function app_q5() {
  let T = state.terrain;
  if (!T || !T.hist || !T.hist.length) {
    setStatus("これ以上戻せません");
    return;
  }
  let h = T.hist.pop();
  T.soup = h.soup;
  T.idx = TerrainIndex.ground(T.soup);
  chainCache = null;
  if (h.xing) {
    undoCrossings(h.xing);
  }
  if (h.trees) {
    state.trees = h.trees;
    renderTrees(state.trees.text);
  }
  if (h.ptrees) {
    T.parts.forEach((pt, k) => {
      if (!pt.primary && h.ptrees[k]) {
        pt.trees = h.ptrees[k];
        renderPartTrees(pt);
      }
    });
  }
  state.roadLog = JSON.parse(h.log);
  if (h.tun) {
    state.tunnels = JSON.parse(h.tun);
  }
  persistRoadLog();
  updateRoadLogInfo();
  // その道路を引いたときの点を戻す（少し直して引き直せる）
  state.roadPoints = h.points;
  state.roadSel = h.points.length - 1;
  updateUndoBtn();
  updateRoadPreview();
  updateMeshStats();
  if (prunePlatforms() && state.platDraw) {
    drawPlat();
  }
  showTerrain();
  markDirty();
  updateTerrInfo();
  setStatus(h.label === "bleed" ? `\u8272\u306E\u306B\u3058\u307F\u76F4\u3057\u3092\u53D6\u308A\u6D88\u3057\u307E\u3057\u305F\u3002\u3042\u3068 ${T.hist.length} \u56DE\u53D6\u308A\u6D88\u305B\u307E\u3059` : h.label === "flat" ? `\u30D5\u30E9\u30C3\u30C8\u30A2\u30A4\u30E9\u30F3\u30C9\u3092\u53D6\u308A\u6D88\u3057\u307E\u3057\u305F\u3002\u3042\u3068 ${T.hist.length} \u56DE\u53D6\u308A\u6D88\u305B\u307E\u3059` : h.label === "terrain" || h.label === "repair" ? `\u5730\u5F62\u306E\u7DE8\u96C6\u3092 1 \u56DE\u53D6\u308A\u6D88\u3057\u307E\u3057\u305F\u3002\u3042\u3068 ${T.hist.length} \u56DE\u53D6\u308A\u6D88\u305B\u307E\u3059` : h.label === "rail" ? `\u7DDA\u8DEF\u306E\u5857\u308A\u3064\u3076\u3057\u3092\u53D6\u308A\u6D88\u3057\u307E\u3057\u305F\u3002\u3042\u3068 ${T.hist.length} \u56DE\u53D6\u308A\u6D88\u305B\u307E\u3059` : `${h.kind === "track" ? "線路" : "道路"}\u3092 1 \u672C\u53D6\u308A\u6D88\u3057\u307E\u3057\u305F\uFF08\u305D\u306E\u3068\u304D\u306E\u70B9\u3092\u623B\u3057\u3066\u3044\u307E\u3059\uFF09\u3002\u3042\u3068 ${T.hist.length} \u56DE\u53D6\u308A\u6D88\u305B\u307E\u3059`);
}

function app_j5(n) {
  let t = new DataView(n);
  if (t.getUint32(0, true) !== 1752393069) {
    return null;
  }
  let e = t.getUint16(8, true);
  let i = 14 + e * 28;
  let s = t.getUint32(i, true);
  if (s !== e) {
    return null;
  }
  i += 4;
  for (let l = 0; l < s; l++) {
    if (t.getUint16(i + l * 2, true) !== l) {
      return null;
    }
  }
  i += s * 2;
  if (t.getUint16(i, true) !== 1) {
    return null;
  }
  let pos = new Float32Array(e * 3);
  let col = new Uint8Array(e * 3);
  let nor = new Float32Array(e * 3);
  for (let l = 0, c = 14; l < e; l++, c += 28) {
    for (let h = 0; h < 3; h++) {
      pos[l * 3 + h] = t.getFloat32(c + h * 4, true);
      col[l * 3 + h] = t.getUint8(c + 12 + h);
      nor[l * 3 + h] = t.getFloat32(c + 16 + h * 4, true);
    }
  }
  return {
    pos,
    col,
    nor
  };
}

function app_Z5(n) {
  let t = new DataView(n);
  if (String.fromCharCode(t.getUint8(0), t.getUint8(1), t.getUint8(2), t.getUint8(3)) !== "phys") {
    return null;
  } else {
    return {
      n: t.getUint16(6, true),
      body: new Uint8Array(n, 8)
    };
  }
}

async function app_K5() {
  let railFiles = state.railFiles;
  let seen = new Set();
  let e = 0;
  let i = Date.now().toString(36);
  for (let s of railTiles()) {
    let r = s.get();
    if (!r) {
      continue;
    }
    let o = [];
    r.replace(/(\r?\n[\t ]*)?<(mesh|physics_mesh)\b([^>]*?)(?:\/>|>([\s\S]*?)<\/\2>)/g, (m, d, kind, g, m2) => {
      let x = (g.match(/\bid="([^"]*)"/) || [])[1] || "";
      let f = (g.match(/file_name="([^"]*)"/) || [])[1] || "";
      if (/^swt\d+_rail_/.test(x) && railFiles.has(f) && !/<transform\b[^>]*\d/.test(m2 || "")) {
        o.push({
          m,
          kind,
          f
        });
      }
      return m;
    });
    let a = o.filter(u => u.kind === "mesh").map(b => ({
      b,
      s: app_j5(railFiles.get(b.f))
    })).filter(u => u.s);
    let l = o.filter(u => u.kind === "physics_mesh").map(b => ({
      b,
      p: app_Z5(railFiles.get(b.f))
    })).filter(u => u.p);
    if (a.length + l.length < 3) {
      continue;
    }
    let c = `meshes/sw_rails/${s.name}_tracks_${i}`;
    let h = [];
    let f = [];
    if (a.length) {
      let u = a.reduce((m, x) => m + x.s.pos.length, 0);
      let d = {
        pos: new Float32Array(u),
        col: new Uint8Array(u),
        nor: new Float32Array(u)
      };
      let p = 0;
      for (let m of a) {
        d.pos.set(m.s.pos, p);
        d.col.set(m.s.col, p);
        d.nor.set(m.s.nor, p);
        p += m.s.pos.length;
      }
      let g = writeMeshChunks(d, 65520, true);
      for (let m = 0; m < g.length; m++) {
        let x = `${c}_${m}.mesh`;
        await writeModFile(x, g[m]);
        e++;
        h.push(`		<mesh id="swtm_${i}_${m}" file_name="${x}">
			<transform/>
		</mesh>`);
      }
    }
    if (l.length) {
      for (let u = 0, d = 0; u < l.length; d++) {
        let p = 0;
        let g = 8;
        let m = u;
        while (m < l.length && p + l[m].p.n <= 65535) {
          p += l[m].p.n;
          g += l[m].p.body.length;
          m++;
        }
        if (m === u) {
          m++;
        }
        let x = new Uint8Array(g);
        let y = new DataView(x.buffer);
        x.set([112, 104, 121, 115], 0);
        y.setUint16(4, 2, true);
        y.setUint16(6, p, true);
        let _ = 8;
        for (let v = u; v < m; v++) {
          x.set(l[v].p.body, _);
          _ += l[v].p.body.length;
        }
        let M = `${c}_${d}.phys`;
        await writeModFile(M, x.buffer);
        e++;
        f.push(`		<physics_mesh id="swtm_${i}_phys_${d}" file_name="${M}">
			<transform/>
		</physics_mesh>`);
        u = m;
      }
    }
    for (let u of [...a.map(d => d.b), ...l.map(d => d.b)]) {
      r = r.replace(u.m, "");
      seen.add(u.f);
    }
    r = insertInto(insertInto(r, "meshes", h), "physics_meshes", f);
    s.set(r);
  }
  for (let [s, r] of railFiles) {
    if (!seen.has(s)) {
      await writeModFile(s, r);
      e++;
    }
  }
  return e;
}

// ---------------------------------------------------------------------------
// 地形を MOD に保存（meshes/sw_roads/<タイル>_r<時刻>.mesh / .phys、タイルXMLの参照を差し替え）
// ---------------------------------------------------------------------------
async function writeModFile(rel, data) {
  let parts = rel.split("/");
  let d = tgt.handle;
  for (let q of parts.slice(0, -1)) {
    d = await d.getDirectoryHandle(q, {
      create: true
    });
  }
  let fname = parts[parts.length - 1];
  // ROM の既存ファイルを上書きするときは、最初の 1 回だけ元のファイルを .bak に残す
  if (tgt.kind === "rom" && !/^meshes\/sw_/i.test(rel)) {
    let exists = false;
    try {
      await d.getFileHandle(fname);
      exists = true;
    } catch {}
    if (exists) {
      let hasBak = false;
      try {
        await d.getFileHandle(fname + ".bak");
        hasBak = true;
      } catch {}
      if (!hasBak) {
        let orig = await (await d.getFileHandle(fname)).getFile();
        let bw = await (await d.getFileHandle(fname + ".bak", {
          create: true
        })).createWritable();
        await bw.write(await orig.arrayBuffer());
        await bw.close();
      }
    }
  }
  let fh = await d.getFileHandle(fname, {
    create: true
  });
  let w = await fh.createWritable();
  await w.write(data);
  await w.close();
  let e = {
    path: rel,
    get: () => fh.getFile(),
    src: tgt.src
  };
  tgt.index.set(rel.toLowerCase(), e);
  // MOD が同じファイルを差し替えている場合は MOD 側が優先
  if (tgt.kind !== "rom" || !mod.index.has(rel.toLowerCase())) {
    index.set(rel.toLowerCase(), e);
  }
}

async function saveTerrainToMod() {
  await ensureWritable(tgt);
  let T = state.terrain;
  let stamp = Date.now().toString(36);
  let own = ownerOfTris(T);
  let dirty = T.dirtyParts || new Set();
  for (let k = 0; k < T.parts.length; k++) {
    let pt = T.parts[k];
    if (!pt.primary && !dirty.has(pt.name)) {
      continue;
    }
    let sub = filterSoup(T.soup, t => own[t] === k);
    for (let i = 0; i < sub.pos.length; i += 3) {
      sub.pos[i] -= pt.ox;
      sub.pos[i + 2] -= pt.oz;
    }
    let text0 = pt.primary ? state.tile.text : pt.text;
    let text = await savePartTerrain(pt, sub, text0, stamp);
    if (pt.primary) {
      state.tile.text = text;
    } else {
      await writeModFile(`data/tiles/${pt.name}.xml`, text);
      pt.text = text;
      if (pt.trees && pt.trees.changed) {
        await writeModFile(`data/tiles/${pt.name}_instances.xml`, pt.trees.text);
        pt.trees.changed = false;
      }
    }
  }
  state.roadLog.forEach(r => {
    r.saved = true;
  });
  (state.tunnels || []).forEach(r => {
    r.saved = true;
  });
  await writeModFile(roadsJsonFor(state.tile.name), JSON.stringify([...toGlobal(state.roadLog), ...tunGlobal()].map(({
    saved,
    ...r
  }) => r)));
  persistRoadLog();
  updateRoadLogInfo();
  if (state.trees && state.trees.changed) {
    await writeModFile(`data/tiles/${state.tile.name}_instances.xml`, state.trees.text);
    state.trees.changed = false;
  }
  T.items = T.parts[0].items;
  T.modified = false;
  T.dirtyParts = new Set();
}

// タイル 1 枚分：メッシュ（6万5千頂点ごとに分割）・当たり判定・シャドウを書き出し、タイル XML の参照を差し替えた文字列を返す
async function savePartTerrain(pt, soup, text, stamp) {
  let tile = pt.name;
  let base = `meshes/sw_roads/${tile}_r${stamp}`;
  let chunks = writeMeshChunks(soup);
  let files = chunks.map((_, i) => `${base}${i ? "_" + i : ""}.mesh`);
  for (let i = 0; i < chunks.length; i++) {
    await writeModFile(files[i], chunks[i]);
  }
  let phys = writePhys(soup);
  await writeModFile(`${base}.phys`, phys.buf);
  let sh = shadowSoup(soup);
  if (sh.pos.length) {
    await writeModFile(`${base}_shadow.mesh`, writeMeshChunks(sh, 65520, true)[0]);
  }
  // タイル XML の地形メッシュを差し替え
  let esc = x => x.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  let firstId = pt.items[0].id;
  let u = files.map((f, i) => `<mesh id="${i ? firstId + "_" + i : firstId}" file_name="${f}">
			<transform/>
		</mesh>`).join(`
		`);
  let newBlocks = "\0SW_TERRAIN_MESHES\0";
  pt.items.forEach((it, i) => {
    let re = new RegExp(`(\\r?\\n[\\t ]*)?<mesh\\s+id="${esc(it.id)}"[^>]*?(?:\\/>|>[\\s\\S]*?<\\/mesh>)`);
    text = text.replace(re, (m, lead) => i === 0 ? (lead || "") + newBlocks : "");
  });
  text = text.includes(newBlocks) ? text.replace(newBlocks, u) : text;
  // 当たり判定の差し替え（元の地形の .phys を参照している physics_mesh）
  let physNames = new Set();
  for (let it of pt.items) {
    let b = it.file.replace(/\.mesh$/i, "").toLowerCase();
    physNames.add(b + ".phys");
    physNames.add(b + "_phys.phys");
  }
  let reTile = new RegExp(`sw_roads/${esc(tile)}_r\\w+\\.phys$`, "i");
  let replaced = false;
  text = text.replace(/(\r?\n[\t ]*)?<physics_mesh\b([^>]*?)(?:\/>|>[\s\S]*?<\/physics_mesh>)/g, (m, lead, attrs) => {
    let f = ((attrs.match(/file_name="([^"]*)"/) || [])[1] || "").toLowerCase();
    let v = f.endsWith(`/${tile.toLowerCase()}.phys`) || f.endsWith(`/${tile.toLowerCase()}_phys.phys`);
    if (!physNames.has(f) && !reTile.test(f) && !v) {
      return m;
    }
    if (replaced) {
      return "";
    }
    replaced = true;
    let id = (attrs.match(/\bid="([^"]*)"/) || [])[1] || "terrain_phys";
    return `${lead || ""}<physics_mesh id="${id}" file_name="${base}.phys">
			<transform/>
		</physics_mesh>`;
  });
  if (!replaced) {
    text = insertInto(text, "physics_meshes", [`		<physics_mesh id="terrain_phys" file_name="${base}.phys">
			<transform/>
		</physics_mesh>`]);
  }
  pt.items = files.map((f, i) => ({
    id: i ? firstId + "_" + i : firstId,
    file: f,
    te: [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
  }));
  return text;
}

const partsGroup = new THREE.Group();
root.add(partsGroup);
function clearParts() {
  disposeChildren(partsGroup);
  let el = document.getElementById("tilePlus");
  if (el) {
    el.textContent = "";
  }
  plusButtons = [];
}

let plusButtons = [];
const DIRS = [[1, 0, "東"], [-1, 0, "西"], [0, 1, "北"], [0, -1, "南"]];
function neighborName(pt, dx, dz) {
  let g = gridOf(pt.name);
  if (g) {
    return `${g.fam}_${g.X + dx}_${g.Y + dz}`;
  } else {
    return null;
  }
}

function partByName(name) {
  return state.terrain && state.terrain.parts.find(p => p.name === name);
}

function renderPartTrees(pt) {
  if (!pt.group || (pt.group.children.filter(c => c.userData.trees).forEach(c => {
    pt.group.remove(c);
    c.geometry.dispose();
  }), !pt.trees)) {
    return;
  }
  let pts = [];
  for (let m of pt.trees.text.matchAll(/<p\b([^>]*)\/?>/g)) {
    let a = parseAttrs(m[1]);
    pts.push(+a.x || 0, (+a.y || 0) + 2, +a.z || 0);
  }
  if (!pts.length) {
    return;
  }
  let g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
  let p = new THREE.Points(g, new THREE.PointsMaterial({
    color: 3112242,
    size: 4
  }));
  p.userData.trees = true;
  p.raycast = () => {};
  pt.group.add(p);
}

async function addNeighborTile(fromName, dx, dz) {
  let T = state.terrain;
  if (!T) {
    return;
  }
  let from = partByName(fromName);
  let name = neighborName(from, dx, dz);
  if (!name || partByName(name)) {
    return;
  }
  let path = `data/tiles/${name}.xml`;
  let e = getEntry(path);
  if (!e) {
    setStatus(`${name} \u306E\u30BF\u30A4\u30EB\u304C\u898B\u3064\u304B\u308A\u307E\u305B\u3093`);
    return;
  }
  setStatus(`${name} \u3092\u8AAD\u307F\u8FBC\u307F\u4E2D\u2026`);
  await ensureTerrainSoup();
  let text = await (await e.get()).text();
  let items = [];
  let block = text.match(/<meshes>([\s\S]*?)<\/meshes>/);
  if (block) {
    for (let m of block[1].matchAll(/<mesh\b([^>]*?)(?:\/>|>([\s\S]*?)<\/mesh>)/g)) {
      let a = parseAttrs(m[1]);
      let tf = (m[2] || "").match(/<transform\b([^>]*?)\/?>/);
      items.push({
        id: a.id || "",
        file: a.file_name || "",
        te: attrsToElements(tf ? tf[1] : "")
      });
    }
  }
  let terr = findTerrainItems(name, items);
  if (!terr.length) {
    setStatus(`${name} \u306B\u306F\u7DE8\u96C6\u3067\u304D\u308B\u5730\u5F62\u30E1\u30C3\u30B7\u30E5\u304C\u898B\u3064\u304B\u308A\u307E\u305B\u3093`);
    return;
  }
  let g0 = gridOf(state.tile.name);
  let g1 = gridOf(name);
  let pt = {
    name,
    path,
    text,
    items: terr,
    ox: (g1.X - g0.X) * TILE,
    oz: (g1.Y - g0.Y) * TILE,
    primary: false,
    trees: null
  };
  // 地形以外のメッシュ（建物など）は表示だけ
  pt.group = new THREE.Group();
  pt.group.position.set(pt.ox, 0, pt.oz);
  partsGroup.add(pt.group);
  let terrIds = new Set(terr.map(i => i.id));
  await Promise.all(items.filter(it => !terrIds.has(it.id) && !/^swe\d+_/.test(it.id)).map(async it => {
    // そのタイルに置いたスタンプは、スタンプとして（全体の座標で）扱う。保存のときは位置で各タイルに振り分ける
    if (it.id.startsWith("stamp_")) {
      let te = [...it.te];
      te[12] += pt.ox;
      te[14] += pt.oz;
      let used = placedGroup.children.some(m => m.userData.id === it.id);
      let m = await addPlaced(it.file, te, used ? newId() : it.id, undefined, stampHadLogic(pt.text, it));
      let n = parseInt(it.id.slice(6), 10);
      if (!used && n >= state.nextId) {
        state.nextId = n + 1;
      }
      if (m) {
        m.userData.fromPart = name;
      }
      return;
    }
    try {
      let mesh = new THREE.Mesh(await getGeometry(it.file), MATS);
      applyElements(mesh, it.te);
      mesh.userData = {
        id: it.id,
        file: it.file,
        part: name,
        existing: true,
        te0: [...it.te]
      };
      pt.group.add(mesh);
    } catch {}
  }));
  await loadGimsFrom(text, pt.ox, pt.oz, name);
  let ei = getEntry(path.replace(/\.xml$/i, "_instances.xml"));
  if (ei) {
    let t = await (await ei.get()).text();
    pt.trees = {
      text: t,
      orig: t,
      changed: false
    };
    renderPartTrees(pt);
  }
  // 地形を足す（取り消しの履歴は、地形の形が変わるのでここで区切る）
  let P = [];
  let C = [];
  let N = [];
  await partTris(pt, P, C, N);
  if (!P.length) {
    disposeChildren(pt.group);
    partsGroup.remove(pt.group);
    setStatus(`${name} \u306E\u5730\u5F62\u30E1\u30C3\u30B7\u30E5\uFF08${(pt.missing || []).join("、")}\uFF09\u304C\u898B\u3064\u304B\u3089\u306A\u3044\u306E\u3067\u3001\u9023\u7D50\u3067\u304D\u307E\u305B\u3093\u3067\u3057\u305F`);
    return;
  }
  if (pt.missing && pt.missing.length) {
    setStatus(`${name}\uFF1A\u5730\u5F62\u30E1\u30C3\u30B7\u30E5\u306E\u4E00\u90E8\uFF08${pt.missing.join("、")}\uFF09\u304C\u898B\u3064\u304B\u308A\u307E\u305B\u3093`);
  }
  let S = T.soup;
  let n0 = S.pos.length;
  let pos = new Float32Array(n0 + P.length);
  let col = new Uint8Array(n0 + P.length);
  let nor = new Float32Array(n0 + P.length);
  pos.set(S.pos);
  pos.set(P, n0);
  col.set(S.col);
  col.set(C, n0);
  nor.set(S.nor);
  nor.set(N, n0);
  T.soup = {
    pos,
    col,
    nor
  };
  T.idx = TerrainIndex.ground(T.soup);
  T.parts.push(pt);
  T.hist = [];
  updateUndoBtn();
  T.base = soupStats(T.soup);
  updateMeshStats();
  showTerrain();
  updateTilePanel();
  updateRailUi();
  updateRoadPreview();
  setStatus(`${name} \u3092\u9023\u7D50\u3057\u307E\u3057\u305F\uFF08${pt.ox / TILE >= 0 ? "+" : ""}${pt.ox / TILE}, ${pt.oz / TILE >= 0 ? "+" : ""}${pt.oz / TILE}\uFF09\u3002\u9053\u8DEF\u306F\u30BF\u30A4\u30EB\u3092\u307E\u305F\u3044\u3067\u5F15\u3051\u307E\u3059\u3002\u4FDD\u5B58\u3059\u308B\u3068\u3001\u9053\u8DEF\u306E\u304B\u304B\u3063\u305F\u30BF\u30A4\u30EB\u3054\u3068\u306B\u5206\u3051\u3066\u66F8\u304D\u51FA\u3057\u307E\u3059`);
}

function removeNeighborTile(name) {
  let T = state.terrain;
  let k = T.parts.findIndex(p => p.name === name);
  if (k <= 0) {
    return;
  }
  let ptx = T.parts[k];
  let meshEdit = buildPartXml(ptx).text !== ptx.text;
  if ((T.dirtyParts && T.dirtyParts.has(name) || meshEdit) && !confirm(`${name} \u306B\u306F\u4FDD\u5B58\u3057\u3066\u3044\u306A\u3044\u5909\u66F4\uFF08\u9053\u8DEF\u30FB\u5730\u5F62\u30FB\u30E1\u30C3\u30B7\u30E5\u30FB\u30B9\u30BF\u30F3\u30D7\uFF09\u304C\u3042\u308A\u307E\u3059\u3002\u5916\u3059\u3068\u3001\u3053\u306E\u30BF\u30A4\u30EB\u306E\u5909\u66F4\u306F\u5931\u308F\u308C\u307E\u3059\u3002\u5916\u3057\u307E\u3059\u304B\uFF1F`)) {
    return;
  }
  let own = ownerOfTris(T);
  T.soup = filterSoup(T.soup, t => own[t] !== k);
  T.idx = TerrainIndex.ground(T.soup);
  let pt = T.parts[k];
  if (pt.group) {
    disposeChildren(pt.group);
    partsGroup.remove(pt.group);
  }
  for (let m of [...placedGroup.children]) {
    if (partAt(m.position.x, m.position.z) === pt) {
      placedGroup.remove(m);
    }
  }
  for (let m of [...gimObjs()]) {
    if (partAt(m.position.x, m.position.z) === pt) {
      gimGroup.remove(m);
    }
  }
  clearRailPreview(name);
  for (let k of [...state.railFiles.keys()]) {
    if (k.startsWith(`meshes/sw_rails/${name}_rail_`)) {
      state.railFiles.delete(k);
    }
  }
  state.vanilla = state.vanilla.filter(v => v.part !== name);
  state.vlights = state.vlights.filter(v => v.part !== name);
  state.vgraphs = (state.vgraphs || []).filter(v => v.part !== name);
  if (state.vanSel && state.vanSel.part === name) {
    state.vanSel = null;
  }
  drawGimAux();
  drawVanilla();
  drawRailTags();
  if (state.selected && !state.selected.parent) {
    select(null);
  }
  if (T.hidden) {
    T.hidden.delete(name);
  }
  T.parts.splice(k, 1);
  if (T.dirtyParts) {
    T.dirtyParts.delete(name);
  }
  T.hist = [];
  updateUndoBtn();
  T.base = soupStats(T.soup);
  updateMeshStats();
  showTerrain();
  updateTilePanel();
  updateRailUi();
  updateRoadPreview();
}

// 「＋」ボタン（画面のタイルの外周に重ねて表示）と、連結中のタイル一覧
function updateTilePanel() {
  for (let id of ["rTiles", "tTiles"]) {
    fillTilePanel($(id));
  }
  fillShownTiles();
  rebuildPlusButtons();
}

// 左側「表示中のタイル」：開いているタイルと連結したタイル。目のボタンで表示・非表示、✕ で連結を外す、名前で視点を移す
function fillShownTiles() {
  let el = $("shownTiles");
  if (!el) {
    return;
  }
  let T = state.terrain;
  el.textContent = "";
  if (!state.tile) {
    el.innerHTML = "<span class=\"muted\">タイルを開くと、ここに並びます。</span>";
    return;
  }
  let e = T && T.parts ? T.parts : [{
    name: state.tile.name,
    primary: true,
    ox: 0,
    oz: 0
  }];
  for (let pt of e) {
    let off = !!T && !!T.hidden && !!T.hidden.has(pt.name);
    let row = document.createElement("div");
    row.className = "stRow" + (off ? " off" : "");
    let eye = document.createElement("button");
    eye.textContent = off ? "◌" : "👁";
    eye.title = pt.primary ? "開いているタイルは隠せません" : off ? "表示する" : "隠す";
    eye.disabled = !!pt.primary;
    eye.onclick = () => setPartHidden(pt.name, !off);
    let nm = document.createElement("span");
    nm.className = "nm";
    nm.style.cursor = "pointer";
    nm.textContent = pt.name + (pt.primary ? "（開いている）" : "") + (T && T.dirtyParts && T.dirtyParts.has(pt.name) ? " ●" : "");
    nm.title = "クリックでこのタイルを見る";
    nm.onclick = () => {
      let d = camera.position.clone().sub(controls.target);
      let w = root.localToWorld(new THREE.Vector3(pt.ox, 0, pt.oz));
      controls.target.copy(w);
      camera.position.copy(w).add(d);
      controls.update();
    };
    row.append(eye, nm);
    if (!pt.primary) {
      let x = document.createElement("button");
      x.textContent = "✕";
      x.title = "連結を外す";
      x.onclick = () => removeNeighborTile(pt.name);
      row.appendChild(x);
    }
    el.appendChild(row);
  }
  if (gridOf(state.tile.name)) {
    let hint = document.createElement("div");
    hint.className = "muted";
    hint.style.marginTop = "4px";
    hint.textContent = "地図の外周の「＋」で隣のタイルを連結できます";
    el.appendChild(hint);
  }
}

// 連結したタイルを隠す・表示する（地形・建物・スタンプ・木）
function setPartHidden(name, hide) {
  let T = state.terrain;
  if (!T) {
    return;
  }
  T.hidden = T.hidden || new Set();
  if (hide) {
    T.hidden.add(name);
  } else {
    T.hidden.delete(name);
  }
  let pt = T.parts.find(p => p.name === name);
  if (pt && pt.group) {
    pt.group.visible = !hide;
  }
  for (let m of placedGroup.children) {
    let q = partAt(m.position.x, m.position.z);
    m.visible = !q || !T.hidden.has(q.name);
  }
  if (state.selected && !state.selected.visible) {
    select(null);
  }
  if (T.soup) {
    showTerrain();
  }
  fillShownTiles();
}

function fillTilePanel(el) {
  if (!el) {
    return;
  }
  let T = state.terrain;
  el.textContent = "";
  if (!T || !T.parts) {
    return;
  }
  let g = gridOf(state.tile.name);
  let head = document.createElement("div");
  head.className = "muted";
  head.textContent = g ? "連結中のタイル（地図の外周の「＋」で追加）" : "このタイルは格子状のタイルではないため、連結できません";
  el.appendChild(head);
  if (g) {
    for (let pt of T.parts) {
      let row = document.createElement("div");
      row.className = "tileRow";
      row.textContent = pt.name + (pt.primary ? "（開いているタイル）" : "") + (T.dirtyParts && T.dirtyParts.has(pt.name) ? " ●未保存" : "");
      if (!pt.primary) {
        let b = document.createElement("button");
        b.textContent = "✕";
        b.title = "連結を外す";
        b.onclick = () => removeNeighborTile(pt.name);
        row.appendChild(b);
      }
      el.appendChild(row);
    }
  }
}

function rebuildPlusButtons() {
  let box = $("tilePlus");
  box.textContent = "";
  plusButtons = [];
  let T = state.terrain;
  if (!!T && !!T.parts && !!gridOf(state.tile.name)) {
    for (let pt of T.parts) {
      for (let [dx, dz, label] of DIRS) {
        let nm = neighborName(pt, dx, dz);
        if (!nm || partByName(nm) || !getEntry(`data/tiles/${nm}.xml`)) {
          continue;
        }
        let b = document.createElement("button");
        b.className = "plusBtn";
        b.textContent = "＋";
        b.title = `${label}\u306B ${nm} \u3092\u9023\u7D50`;
        b.onclick = () => addNeighborTile(pt.name, dx, dz).then(loadPlatforms).catch(e => {
          console.error(e);
          alert("タイルを連結できませんでした: " + e.message);
        });
        box.appendChild(b);
        plusButtons.push({
          el: b,
          x: pt.ox + dx * (TILE / 2 + 110),
          z: pt.oz + dz * (TILE / 2 + 110)
        });
      }
    }
  }
}

const _pv = new THREE.Vector3();
function updatePlusButtons() {
  let show = !!state.terrain && !!state.terrain.parts && !!plusButtons.length && !state.stamp;
  $("tilePlus").style.display = show ? "" : "none";
  if (!show) {
    return;
  }
  let w = canvas.clientWidth;
  let h = canvas.clientHeight;
  for (let b of plusButtons) {
    _pv.set(b.x, 20, b.z);
    root.localToWorld(_pv);
    _pv.project(camera);
    if (_pv.z > 1 || Math.abs(_pv.x) > 1.1 || Math.abs(_pv.y) > 1.1) {
      b.el.style.display = "none";
      continue;
    }
    b.el.style.display = "";
    b.el.style.left = canvas.offsetLeft + (_pv.x + 1) / 2 * w + "px";
    b.el.style.top = canvas.offsetTop + (1 - _pv.y) / 2 * h + "px";
  }
}

// 右の欄の折りたたみ（<details id>）の開閉を覚えておく
try {
  let KEY = "sw-ui-details";
  let saved = JSON.parse(localStorage.getItem(KEY) || "{}");
  document.querySelectorAll("#right details[id]").forEach(d => {
    if (typeof saved[d.id] == "boolean") {
      d.open = saved[d.id];
    }
    // 保存できなくても動かす 
    d.addEventListener("toggle", () => {
      try {
        let cur = JSON.parse(localStorage.getItem(KEY) || "{}");
        cur[d.id] = d.open;
        localStorage.setItem(KEY, JSON.stringify(cur));
      } catch {}
    });
  });
} catch {}
// ---------------------------------------------------------------------------
// LLM 用の作業フォルダ（sw_llm）の操作
// ---------------------------------------------------------------------------
const r2 = v => +(+v).toFixed(2);
const llmOps = {
  help: async () => ({
    ops: Object.keys(llmOps),
    readme: Llm
  }),
  ping: async () => ({
    pong: true,
    tile: state.tile ? state.tile.name : null
  }),
  ground: async o => {
    let T = state.terrain;
    if (!T) {
      throw new Error("地形メッシュがありません");
    }
    await ensureTerrainSoup();
    let y = T.idx.height(+o.x, +o.z, null);
    return {
      x: +o.x,
      z: +o.z,
      y: y === null ? null : r2(y)
    };
  },
  describe: async () => {
    let out = {
      tile: state.tile ? state.tile.name : null,
      mode: state.mode,
      unsaved: !!state.dirty,
      folder: romDir ? "ROM を開いている" : null,
      mod: mod.handle ? mod.name : null
    };
    if (state.tile) {
      let pl = Places[state.tile.name];
      if (pl) {
        out.place = pl;
      }
      let g = gridOf(state.tile.name);
      if (g) {
        out.grid = g;
      }
    }
    if (!state.tile) {
      return {
        ...out,
        note: "タイルを開いていません（エディタで左の一覧からタイルを選ぶ）"
      };
    }
    let T = state.terrain;
    out.neighbors = T ? T.parts.filter(p => !p.primary).map(p => ({
      tile: p.name,
      ox: p.ox,
      oz: p.oz
    })) : [];
    out.stamps = placedGroup.children.filter(o => !o.userData.existing && !o.userData.deleted).slice(0, 500).map(o => ({
      id: o.userData.id,
      file: o.userData.file,
      x: r2(o.position.x),
      y: r2(o.position.y),
      z: r2(o.position.z),
      rotY: r2(THREE.MathUtils.radToDeg(o.rotation.y))
    }));
    out.existingMeshes = [...placedGroup.children, ...tileGroup.children].filter(o => o.userData && o.userData.existing && !o.userData.deleted).length;
    try {
      let chs = worldChains();
      out.tracks = chs.slice(0, 200).map(c => ({
        id: c.ids[0],
        points: c.P.length,
        from: [r2(c.P[0][0]), r2(c.P[0][1]), r2(c.P[0][2])],
        to: [r2(c.P[c.P.length - 1][0]), r2(c.P[c.P.length - 1][1]), r2(c.P[c.P.length - 1][2])],
        length: r2(c.P.reduce((s, p, i) => s + (i ? Math.hypot(p[0] - c.P[i - 1][0], p[2] - c.P[i - 1][2]) : 0), 0))
      }));
    } catch {
      out.tracks = [];
    }
    out.platforms = (state.platforms || []).map((pl, i) => ({
      index: i,
      tag: pl.tag,
      tile: pl.tile,
      length: r2(pl.L.reduce((s, p, i) => s + (i ? Math.hypot(p[0] - pl.L[i - 1][0], p[2] - pl.L[i - 1][2]) : 0), 0)),
      width: pl.W,
      parts: (pl.parts || []).map(q => q.kind)
    }));
    out.roads = (state.roadLog || []).length;
    out.gimmicks = gimObjs().slice(0, 300).map(e => {
      let i = gimOf(e);
      return {
        id: e.userData.id,
        kind: i.kind,
        grid: i.grid,
        target: i.target || undefined,
        x: r2(e.position.x),
        y: r2(e.position.y),
        z: r2(e.position.z),
        rotY: r2(THREE.MathUtils.radToDeg(e.rotation.y))
      };
    });
    return out;
  },
  screenshot: async (o, ctx) => {
    let name = String(o.name || `shot_${Date.now()}`).replace(/[^\w\-]/g, "_") + ".png";
    let keepT = controls.target.clone();
    let keepC = camera.position.clone();
    if (o.view && o.view !== "current") {
      let x = +o.x || controls.target.x;
      let z = +o.z || controls.target.z;
      let size = +o.size || 200;
      let T = state.terrain;
      let y = T && T.idx && T.idx.height(x, z, 0) || 0;
      let w = root.localToWorld(new THREE.Vector3(x, y, z));
      controls.target.copy(w);
      if (o.eye) {
        // eye:[x, y, z] から at:[x, y, z] を見る（タイルの座標）
        controls.target.copy(root.localToWorld(new THREE.Vector3(...o.at)));
        camera.position.copy(root.localToWorld(new THREE.Vector3(...o.eye)));
      } else camera.position.copy(w).add(o.view === "top" ? new THREE.Vector3(0.01, size, 0.01) : new THREE.Vector3(size * 0.45, size * 0.55, size * 0.45));
      controls.update();
    }
    renderer.render(scene, camera);
    // 描いた直後に取る（描画の控えが消える前に）
    let url = renderer.domElement.toDataURL("image/png");
    let bin = atob(url.split(",")[1]);
    let arr = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) {
      arr[i] = bin.charCodeAt(i);
    }
    let blob = new Blob([arr], {
      type: "image/png"
    });
    await ctx.writeBlob("shots", name, blob);
    if (o.view && o.view !== "current" && o.keepView === false) {
      controls.target.copy(keepT);
      camera.position.copy(keepC);
      controls.update();
    }
    return {
      file: `shots/${name}`,
      width: renderer.domElement.width,
      height: renderer.domElement.height
    };
  }
};
// 置く・動かす・消す・線路・地形・保存
const llmFind = id => {
  let o = placedGroup.children.find(e => e.userData.id === id) || gimGroup.children.find(c => c.userData.id === id);
  if (!o) {
    throw new Error(`id "${id}" \u306E\u7269\u304C\u898B\u3064\u304B\u308A\u307E\u305B\u3093\uFF08describe \u3067\u78BA\u304B\u3081\u308B\uFF09`);
  }
  return o;
};
const llmGround = async (x, z) => {
  let T = state.terrain;
  if (!T) {
    return 0;
  }
  await ensureTerrainSoup();
  let y = T.idx.height(x, z, null);
  if (y === null) {
    return 0;
  } else {
    return y;
  }
};
Object.assign(llmOps, {
  findPlace: async o => {
    let r = places_t_(o.query || o.name || "");
    return {
      count: r.length,
      places: r.slice(0, o.limit || 30)
    };
  },
  listPlaces: async o => {
    let f = (o.region || "").toLowerCase();
    let r = Object.entries(Places).filter(([, p]) => !f || p.region.toLowerCase().includes(f)).map(([tile, p]) => ({
      tile,
      ...p
    }));
    return {
      count: r.length,
      places: r
    };
  },
  listTiles: async o => {
    let f = (o.filter || "").toLowerCase();
    let ts = tilePaths.map(p => baseName(p).replace(/\.xml$/i, "")).filter(n => !f || n.toLowerCase().includes(f)).slice(0, o.limit || 300);
    return {
      tiles: o.withNames ? ts.map(t => ({
        tile: t,
        place: placesPlaces(t) || null
      })) : ts
    };
  },
  openTile: async o => {
    let e = getEntry(`data/tiles/${String(o.name).replace(/\.xml$/i, "")}.xml`);
    if (!e) {
      throw new Error(`\u30BF\u30A4\u30EB "${o.name}" \u304C\u3042\u308A\u307E\u305B\u3093\uFF08listTiles \u3067\u78BA\u304B\u3081\u308B\uFF09`);
    }
    if (state.dirty && !o.discard) {
      throw new Error("保存していない変更があります（save するか、discard:true で捨てて開く）");
    }
    state.dirty = false;
    await loadTile(e.path);
    return {
      tile: state.tile.name
    };
  },
  listAssets: async o => {
    let f = (o.search || "").toLowerCase();
    let cat = o.category || null;
    let list = meshPaths.filter(p => (!cat || categoryOf(p) === cat) && (!f || p.toLowerCase().includes(f) || ((TOWN.find(t => p.endsWith(`/${t[0]}.mesh`)) || [])[1] || "").includes(o.search)));
    list = list.slice(0, Math.min(o.limit || 100, 400));
    let out = [];
    for (let p of list) {
      let it = {
        file: p,
        category: categoryOf(p)
      };
      let tn = townName(p);
      let tt = tn && TOWN.find(t => t[0] === tn);
      if (tt) {
        it.name = tt[1];
      }
      if (o.withSize) {
        try {
          let b = (await getGeometry(p)).boundingBox;
          it.size = [r2(b.max.x - b.min.x), r2(b.max.y - b.min.y), r2(b.max.z - b.min.z)];
          it.min = [r2(b.min.x), r2(b.min.y), r2(b.min.z)];
        } catch {
          it.size = null;
        }
      }
      out.push(it);
    }
    return {
      categories: [...new Set(meshPaths.map(categoryOf))].sort(),
      count: out.length,
      assets: out
    };
  },
  placeStamp: async o => {
    if (!state.tile) {
      throw new Error("タイルを開いていません");
    }
    let x = +o.x;
    let z = +o.z;
    if (!isFinite(x) || !isFinite(z)) {
      throw new Error("x と z が必要です");
    }
    let y = o.y !== undefined ? +o.y : (await llmGround(x, z)) + (+o.dy || 0);
    let a = THREE.MathUtils.degToRad(+o.rotY || 0);
    let c = Math.cos(a);
    let s = Math.sin(a);
    pushUndo();
    let m = await addPlaced(o.file, [c, 0, -s, 0, 0, 1, 0, 0, s, 0, c, 0, x, y, z, 1], newId());
    if (!m) {
      throw new Error(`"${o.file}" \u3092\u7F6E\u3051\u307E\u305B\u3093\u3067\u3057\u305F\uFF08listAssets \u3067\u78BA\u304B\u3081\u308B\uFF09`);
    }
    markDirty();
    return {
      id: m.userData.id,
      x: r2(x),
      y: r2(y),
      z: r2(z),
      rotY: +o.rotY || 0
    };
  },
  placePrim: async o => {
    let kind = o.kind || "box";
    let f = primName(kind, +o.w || 4, +o.h || 3, +o.d || 4, o.color || "#b8b2a6");
    return {
      file: f,
      ...(await llmOps.placeStamp({
        ...o,
        file: f
      }))
    };
  },
  moveStamp: async o => {
    let m = llmFind(o.id);
    pushUndo();
    if (o.x !== undefined) {
      m.position.x = +o.x;
    }
    if (o.z !== undefined) {
      m.position.z = +o.z;
    }
    if (o.y !== undefined) {
      m.position.y = +o.y;
    } else if (o.x !== undefined || o.z !== undefined) {
      m.position.y = (await llmGround(m.position.x, m.position.z)) + (+o.dy || 0);
    }
    if (o.rotY !== undefined) {
      m.rotation.y = THREE.MathUtils.degToRad(+o.rotY);
    }
    m.updateMatrix();
    markDirty();
    return {
      id: o.id,
      x: r2(m.position.x),
      y: r2(m.position.y),
      z: r2(m.position.z),
      rotY: r2(THREE.MathUtils.radToDeg(m.rotation.y))
    };
  },
  deleteStamp: async o => {
    let ids = Array.isArray(o.ids) ? o.ids : [o.id];
    let ms = ids.map(llmFind);
    if (ms.some(m => m.userData.existing)) {
      throw new Error("元からあるメッシュは消せません（エディタで選んで Del）");
    }
    select(ms);
    let keep = window.confirm;
    window.confirm = () => true;
    try {
      await deleteSel();
    } finally {
      window.confirm = keep;
    }
    return {
      deleted: ids
    };
  },
  undo: async () => {
    await doUndo();
    return {
      ok: true
    };
  },
  placeWorkbench: async o => {
    // ワークベンチ（仕掛け）と、それが開く作業エリア。area.type："rail"（線路 5×6×25）/ "dock" / "hangar" / "large"
    if (!state.tile) {
      throw new Error("タイルを開いていません");
    }
    let TYPES = {
      rail: ["7", [5, 6, 25], false],
      dock: ["2", [22.5, 20.5, 57.25], false],
      hangar: ["4", [36.5, 10, 35], false],
      large: ["6", [36.5, 20.5, 36.5], true]
    };
    let mk = async (g, x, y, z, rotY) => {
      let m = new THREE.Matrix4().makeRotationY(THREE.MathUtils.degToRad(+rotY || 0)).setPosition(x, y, z);
      g.uid = state.nextGim++;
      g.te = [...m.elements];
      let ob = await makeGimObj(g);
      gimGroup.add(ob);
      return ob;
    };
    pushUndo();
    let bx = +o.x;
    let bz = +o.z;
    if (!isFinite(bx) || !isFinite(bz)) {
      throw new Error("x と z が必要です");
    }
    let bg = {
      kind: "bench",
      file: "meshes/workbench.mesh",
      target: ""
    };
    let geo = await getGeometry(bg.file);
    let bench = await mk(bg, bx, (o.y !== undefined ? +o.y : await llmGround(bx, bz)) - geo.boundingBox.min.y, bz, o.rotY);
    let area = null;
    let snapInfo = null;
    if (o.area) {
      let a = o.area;
      let t = TYPES[a.type || "rail"];
      if (!t) {
        throw new Error("area.type は rail / dock / hangar / large");
      }
      let size = a.size || [...t[1]];
      let ax = +a.x;
      let az = +a.z;
      let ay;
      let arot = a.rotY;
      if (!isFinite(ax) || !isFinite(az)) {
        throw new Error("area の x と z が必要です");
      }
      // 線路の真上に乗せる（ずれると列車が出せない）
      if ((a.type || "rail") === "rail" && a.snap !== false) {
        let rs = railAreaSnap(ax, az);
        if (!rs) {
          throw new Error(`area (${ax}, ${az}) \u306E 10 m \u4EE5\u5185\u306B\u7DDA\u8DEF\u304C\u3042\u308A\u307E\u305B\u3093\uFF08\u7DDA\u8DEF\u7528\u306E\u4F5C\u696D\u30A8\u30EA\u30A2\u306F\u7DDA\u8DEF\u306E\u771F\u4E0A\u306B\u7F6E\u304F\uFF09`);
        }
        snapInfo = {
          moved: r2(rs.d)
        };
        ax = rs.x;
        az = rs.z;
        ay = rs.y;
        arot = THREE.MathUtils.radToDeg(rs.rotY);
      } else {
        ay = a.y !== undefined ? +a.y : await llmGround(ax, az);
      }
      let ag = {
        kind: "area",
        grid: t[0],
        static: t[2],
        size
      };
      area = await mk(ag, ax, ay + size[1] / 2, az, arot);
      bg.target = `swe${ag.uid}_edit`;
    } else if (o.areaId) {
      bg.target = String(o.areaId);
    }
    markDirty();
    drawGimAux();
    return {
      bench: bench.userData.id,
      area: area ? area.userData.id : null,
      target: bg.target || null,
      areaAt: area ? {
        x: r2(area.position.x),
        y: r2(area.position.y),
        z: r2(area.position.z),
        rotY: r2(THREE.MathUtils.radToDeg(area.rotation.y))
      } : null,
      snappedToTrack: snapInfo
    };
  },
  setPoles: async o => {
    // 架線柱（日本式・柱だけ）。newTracks：引いた線路に／replaced：Sgauge に置き換えた線路に
    if (o.newTracks !== undefined) {
      $("railPoles").checked = !!o.newTracks;
    }
    if (o.replaced !== undefined) {
      $("railPolesOld").checked = !!o.replaced;
    }
    if (o.solid !== undefined) {
      $("railPolesHit").checked = !!o.solid;
    }
    return await rebuildPoles();
  },
  realTerrain: async o => {
    let info = await realLoad(o);
    if (o.write) {
      if (o.confirm) {
        return {
          ...info,
          ...(await realWrite(o.to === "rom" ? "rom" : "mod"))
        };
      } else {
        return {
          ...info,
          note: "書き出すには write:true と confirm:true（砂漠のタイル全部を MOD に書き出す）"
        };
      }
    } else {
      return info;
    }
  },
  exportTilesToMod: async o => exportFamilyToMod(o.family || "arid_island"),
  addNeighbor: async n => {
    if (!state.tile) {
      throw new Error("タイルを開いてください");
    }
    let tiles = n.tiles || [[n.dx, n.dz]];
    let e = [];
    for (let [i, s] of tiles) {
      await addNeighborTile(state.tile.name, +i, +s);
      await loadPlatforms();
      e.push([i, s]);
    }
    return {
      linked: e.length,
      parts: state.terrain ? state.terrain.parts.length : 0
    };
  },
  closeMod: async () => {
    await app_GS();
    return {
      mod: mod.handle ? mod.name : null
    };
  },
  rebuildMaps: async n => {
    if ((n.to || "rom") === "rom" && n.confirm !== true) {
      throw new Error("ROM に書き込むときは confirm:true を付けてください（元の地図は .bak に残します）");
    }
    return await app_gT(n.family || "arid_island", n.to || "rom");
  },
  realLocate: async o => {
    let r = realLocate(+o.lon, +o.lat);
    if (!r) {
      throw new Error("先に realTerrain で標高を読み込んでください");
    }
    return r;
  },
  placeSpawn: async o => {
    // プレイヤーのスポーン地点（1 タイルに 1 つ。前に置いたものは置き換え）
    if (!state.tile) {
      throw new Error("タイルを開いていません");
    }
    let x = +o.x;
    let z = +o.z;
    if (!isFinite(x) || !isFinite(z)) {
      throw new Error("x と z が必要です");
    }
    pushUndo();
    for (let q of [...gimObjs()]) {
      if (gimOf(q).kind === "spawn" && !q.userData.fromPart) {
        gimGroup.remove(q);
      }
    }
    let g = {
      kind: "spawn",
      uid: state.nextGim++
    };
    let y = o.y !== undefined ? +o.y : await llmGround(x, z);
    g.te = [...new THREE.Matrix4().makeRotationY(THREE.MathUtils.degToRad(+o.rotY || 0)).setPosition(x, y, z).elements];
    let ob = await makeGimObj(g);
    gimGroup.add(ob);
    markDirty();
    drawGimAux();
    return {
      id: ob.userData.id,
      x: r2(x),
      y: r2(y),
      z: r2(z),
      rotY: +o.rotY || 0,
      note: "元からあるスポーン地点は保存のときに外します"
    };
  },
  clearExisting: async o => {
    // 開いているタイルの、元からあるメッシュ（地形の土台は除く）を消す。o.within: [x0, z0, x1, z1] で範囲を絞れる
    let w = o.within;
    let inR = m => !w || m.position.x >= w[0] && m.position.x <= w[2] && m.position.z >= w[1] && m.position.z <= w[3];
    let ms = [...tileGroup.children, ...placedGroup.children].filter(m => m.userData && m.userData.existing && !m.userData.deleted && !isBaseMesh(m) && inR(m));
    let stripped = 0;
    if (o.all && !w) {
      stripped = state.vanilla.filter(v => !v.part).length + state.vlights.filter(v => !v.part).length;
      state.stripVanilla = state.tile.name;
      state.vanilla = state.vanilla.filter(v => v.part);
      state.vlights = state.vlights.filter(v => v.part);
      state.vanSel = null;
      drawGimAux();
      drawVanilla();
      markDirty();
    }
    if (!ms.length) {
      return {
        deleted: 0,
        strippedVanilla: stripped
      };
    }
    select(ms);
    let keep = window.confirm;
    window.confirm = () => true;
    try {
      await deleteSel();
    } finally {
      window.confirm = keep;
    }
    return {
      deleted: ms.length,
      strippedVanilla: stripped,
      status: $("status").textContent
    };
  },
  drawTrack: async o => {
    if (!state.terrain) {
      throw new Error("このタイルには地形メッシュがありません");
    }
    let pts = o.points || [];
    if (pts.length < 2) {
      throw new Error("points（[[x,z],…] 2 点以上）が必要です");
    }
    if (state.mode !== "rail") {
      setMode("rail");
    }
    if (!state.railDraw) {
      setRailDraw(true);
    }
    state.roadPoints = [];
    state.roadSel = -1;
    // snap："ends"（既定：始点と終点だけ既存の線路に吸着＝分岐・延長・合流。間の点は書いたとおり）/ "all"（全部の点を吸着・平行線に沿わせる）/ "none"
    // 複線は中心線で引くので、中心を既存の線路に吸着させない（両側の線路の端とは、作るときに自動でつながる）
    let mode = o.free || o.double ? "none" : o.snap || "ends";
    let free = $("railFree").checked;
    try {
      for (let i = 0; i < pts.length; i++) {
        // 点は [x, z] か [x, z, y]（y：線路の高さを指定。地面より深ければトンネル候補）か [x, z, y, "elevated"]（高架）
        let [x, x2, z, yy, ty] = pts[i];
        let y = z != null ? +z : await llmGround(+x, +x2);
        $("railFree").checked = mode === "none" || mode === "ends" && i > 0 && i < pts.length - 1 || mode === "start" && i > 0;
        let n0 = state.roadPoints.length;
        addTrackPointX({
          x: +x,
          y,
          z: +x2
        });
        let q = state.roadPoints[state.roadPoints.length - 1];
        if (state.roadPoints.length > n0 && q && !q.railSnap && z !== undefined && z !== null) {
          q.y = y;
          q.surfY = y;
          if (yy === "elevated" || yy === "ground") {
            q.type = yy;
          }
        }
        if (state.roadPoints.length > n0 && q && ty != null) {
          q.widen = Array.isArray(ty) ? [+ty[0] || 0, +ty[1] || 0] : [+ty || 0, +ty || 0];
        }
      }
    } finally {
      $("railFree").checked = free;
    }
    let n = state.roadPoints.length;
    state.llmForce = !!o.force;
    state.inLlm = true;
    state.allowConflict = !!o.allowConflict;
    state.trackDouble = o.double ? +o.double : 0;
    state.tunnelRanges = Array.isArray(o.tunnels) ? o.tunnels : null;
    state.autoBridge = o.autoBridge != null ? +o.autoBridge || 0 : null;
    state.noTerrain = o.terrain === false;
    state.branchExact = !!o.exact;
    let r = pts.some(l => l[2] !== undefined && l[2] !== null);
    let value = $("railHeightMode").value;
    if (r || o.heightMode) {
      $("railHeightMode").value = o.heightMode || "points";
    }
    try {
      await generateRoad();
    } finally {
      state.llmForce = false;
      state.inLlm = false;
      state.allowConflict = false;
      state.trackDouble = 0;
      state.tunnelRanges = null;
      state.autoBridge = null;
      state.noTerrain = false;
      state.branchExact = false;
      $("railHeightMode").value = value;
    }
    let st = $("status").textContent;
    if (/生成できませんでした/.test(st)) {
      throw new Error(st + (/壊すので/.test(st) ? "（承知の上なら allowConflict:true）" : "（force:true で無理やり引けます）"));
    }
    return {
      points: n,
      snap: mode,
      status: st,
      ...(state.flatBranches && state.flatBranches.length ? { warnings: state.flatBranches.map(q => `分岐 ${q.id}（${q.x}, ${q.z}）で線路が ${q.overlap} m 重なったまま続いています`) } : {})
    };
  },
  drawRoad: async o => {
    if (!state.terrain) {
      throw new Error("このタイルには地形メッシュがありません");
    }
    let pts = o.points || [];
    if (pts.length < 2) {
      throw new Error("points（[[x,z],…] 2 点以上）が必要です");
    }
    if (state.mode !== "road") {
      setMode("road");
    }
    let key = o.preset || "local";
    if (!PRESETS[key] || key === "rail") {
      throw new Error(`preset \u306F ${Object.keys(PRESETS).filter(k => k !== "rail").join(" / ")}`);
    }
    $("rPreset").value = key;
    applyPreset(key);
    state.roadPoints = [];
    state.roadSel = -1;
    let snap = o.snap || "none";
    let s = false;
    for (let a = 0; a < pts.length; a++) {
      let q = pts[a];
      let [x, z] = q;
      let f = a === 0 && (snap === "ends" || snap === "start") || a === pts.length - 1 && (snap === "ends" || snap === "end");
      let y = typeof q[2] == "number" ? +q[2] : null;
      let d = q[2] === "elevated" || q[3] === "elevated" ? "elevated" : "ground";
      let p = state.roadPoints.length;
      addRoadPoint({
        x: +x,
        y: y ?? (await llmGround(+x, +z)),
        z: +z
      }, d, {
        snap: f
      });
      if (y !== null && state.roadPoints.length > p && !state.roadPoints[state.roadPoints.length - 1].joint) {
        let g = state.roadPoints[state.roadPoints.length - 1];
        g.y = y;
        g.surfY = y;
        s = true;
      }
    }
    let value = $("rHeightMode").value;
    if (s) {
      $("rHeightMode").value = "points";
    }
    state.llmForce = !!o.force;
    state.inLlm = true;
    state.allowConflict = !!o.allowConflict;
    state.tunnelRanges = Array.isArray(o.tunnels) ? o.tunnels : null;
    state.autoBridge = o.autoBridge != null ? +o.autoBridge || 0 : null;
    try {
      await generateRoad();
    } finally {
      state.llmForce = false;
      state.inLlm = false;
      state.allowConflict = false;
      state.tunnelRanges = null;
      state.autoBridge = null;
      $("rHeightMode").value = value;
    }
    let st = $("status").textContent;
    if (/生成できませんでした/.test(st)) {
      throw new Error(st + (/壊すので/.test(st) ? "（承知の上なら allowConflict:true）" : "（force:true で無理やり引けます）"));
    }
    return {
      points: pts.length,
      preset: key,
      status: st
    };
  },
  placePlatform: async o => {
    if (!state.terrain) {
      throw new Error("このタイルには地形メッシュがありません");
    }
    let pts = o.points || [];
    if (pts.length < 2) {
      throw new Error("points（[[x,z],…] 線路の横に 2 点以上）が必要です");
    }
    if (state.mode !== "rail") {
      setMode("rail");
    }
    if (state.railDraw) {
      setRailDraw(false);
    }
    if (state.platDraw) {
      setPlatDraw(false);
    }
    setPlatDraw(true);
    if (o.width) {
      $("platW").value = o.width;
    }
    if (o.height) {
      $("platH").value = o.height;
    }
    state.platPts = [];
    for (let [x, z] of pts) {
      addPlatPoint({
        x: +x,
        y: await llmGround(+x, +z),
        z: +z
      });
    }
    let snapped = state.platPts.filter(q => q.snap).length;
    let n0 = state.platforms.length;
    await buildPlatform();
    if (state.platforms.length === n0) {
      throw new Error("ホームを置けませんでした：" + $("status").textContent);
    }
    let pi = state.platforms.length - 1;
    let pl = state.platforms[pi];
    let len = pl.L.reduce((s, p, i) => s + (i ? Math.hypot(p[0] - pl.L[i - 1][0], p[2] - pl.L[i - 1][2]) : 0), 0);
    return {
      platform: pi,
      tag: pl.tag,
      length: r2(len),
      snappedPoints: snapped,
      status: $("status").textContent
    };
  },
  platformPart: async o => {
    let pi = +o.platform;
    if (!state.platforms[pi]) {
      throw new Error(`platform ${o.platform} \u304C\u3042\u308A\u307E\u305B\u3093\uFF08describe \u306E platforms \u306E\u756A\u53F7\uFF09`);
    }
    let before = $("status").textContent;
    if (o.end !== undefined) {
      await addPlatEnd(pi, +o.end, o.kind);
    } else {
      await addPlatPart(pi, o.kind, +o.s || 0, !!o.seam);
    }
    return {
      platform: pi,
      kind: o.kind,
      status: $("status").textContent,
      changed: $("status").textContent !== before
    };
  },
  // 駅名：近くのホーム全部に。prev＝ホーム platform の始まり側の隣、next＝終わり側。color [r, g, b] は路線の色
  setStation: async o => ({
    platforms: setStation(+o.platform, {
      name: o.name,
      kana: o.kana,
      prev: o.prev,
      next: o.next,
      color: o.color
    })
  }),
  flatIsland: async o => {
    if (o.range) {
      $("flatRange").value = o.range;
    }
    for (let [k, id] of [["margin", "flatMargin"], ["top", "flatTop"], ["depth", "flatDepth"], ["cell", "flatCell"]]) {
      if (o[k] !== undefined) {
        $(id).value = o[k];
      }
    }
    let keep = window.confirm;
    window.confirm = () => true;
    try {
      await makeFlatIsland();
    } finally {
      window.confirm = keep;
    }
    return {
      status: $("status").textContent
    };
  },
  fixBleed: async () => {
    await fixBleed();
    return {
      status: $("status").textContent
    };
  },
  save: async o => {
    if (!state.tile) {
      throw new Error("タイルを開いていません");
    }
    let to = o.to || (mod.handle ? "mod" : null);
    if (!to) {
      throw new Error("保存先がありません（to:\"mod\"（MOD フォルダを選んである時）か to:\"rom\"）");
    }
    if (to === "rom" && o.confirm !== true) {
      throw new Error("ROM に直接書き込むときは confirm:true を付けてください（元のファイルはバックアップされます）");
    }
    let keepC = window.confirm;
    let keepA = window.alert;
    let msgs = [];
    window.confirm = () => true;
    window.alert = m => msgs.push(String(m));
    try {
      await saveXml(to === "rom");
    } finally {
      window.confirm = keepC;
      window.alert = keepA;
    }
    return {
      to,
      unsaved: !!state.dirty,
      status: $("status").textContent,
      messages: msgs,
      timings: state.saveTimes || []
    };
  }
});
let getRealField = null;
function realParams(o = {}) {
  let v = (id, k) => o[k] !== undefined ? +o[k] : parseFloat($(id).value);
  let pre = REAL_PRESETS[o.preset || $("realPreset").value] || {};
  if (pre.rot != null) {
    return {
      ...pre,
      exag: v("realExag", "exag"),
      landBase: v("realBase", "landBase"),
      cell: v("realCell", "cell"),
      seaDepth: v("realDepth", "seaDepth"),
      shelf: REAL_DEFAULT.shelf,
      zoom: o.zoom || REAL_DEFAULT.zoom,
      airports: (o.airports !== undefined ? o.airports : $("realAirports") && $("realAirports").checked ? pre.airports : null) || [],
      fill: o.fill !== undefined ? !!o.fill : !!$("realFill") && !!$("realFill").checked
    };
  } else {
    return {
      ...pre,
      west: v("realWest", "west"),
      east: v("realEast", "east"),
      south: v("realSouth", "south"),
      X0: v("realX0", "X0"),
      X1: v("realX1", "X1"),
      Y0: v("realY0", "Y0"),
      Y1: v("realY1", "Y1"),
      exag: v("realExag", "exag"),
      landBase: v("realBase", "landBase"),
      cell: v("realCell", "cell"),
      seaDepth: v("realDepth", "seaDepth"),
      shelf: REAL_DEFAULT.shelf,
      zoom: o.zoom || REAL_DEFAULT.zoom,
      airports: (o.airports !== undefined ? o.airports : $("realAirports") && $("realAirports").checked ? pre.airports : null) || [],
      fill: o.fill !== undefined ? !!o.fill : !!$("realFill") && !!$("realFill").checked
    };
  }
}

const aridTiles = () => tilePaths.map(baseName).filter(n => /^arid_island_\d+_\d+$/.test(n));
async function realLoad(o = {}) {
  let p = realParams(o);
  if (1000 % p.cell !== 0) {
    throw new Error("格子は 1000 を割り切れる値に（10・20・25・40・50…）");
  }
  let have = new Set(aridTiles());
  if (!have.size) {
    throw new Error("砂漠のタイル（arid_island_X_Y）が見つかりません。ROM のフォルダを開いてください");
  }
  let i = 0;
  if (p.fill) {
    for (let X0 = p.X0; X0 <= p.X1; X0++) {
      for (let Y0 = p.Y0; Y0 <= p.Y1; Y0++) {
        let g = `arid_island_${X0}_${Y0}`;
        if (!have.has(g)) {
          have.add(g);
          i++;
        }
      }
    }
  }
  let R = realRegion(p);
  setStatus("国土地理院の標高タイルを読み込んでいます…");
  let dem = await loadDem(R, p.zoom, (d, n) => {
    $("realInfo").textContent = `\u6A19\u9AD8\u30BF\u30A4\u30EB ${d} / ${n}`;
  });
  let F = buildHeightField(R, dem, {
    ...p,
    exists: (X, Y) => have.has(`arid_island_${X}_${Y}`)
  });
  let aps = [];
  if (p.airports.length) {
    let d = null;
    for (let g of [`data/tiles/${real_Xu}.xml.bak`, `data/tiles/${real_Xu}.xml`]) {
      try {
        let m = await (await romFile(g)).text();
        if (/mainland_runway\.mesh/.test(m)) {
          d = m;
          break;
        }
      } catch {}
    }
    if (!d) {
      throw new Error(`\u7A7A\u6E2F\u306E\u5143\u306B\u306A\u308B\u30BF\u30A4\u30EB\uFF08${real_Xu}.xml\uFF09\u304C ROM \u306B\u898B\u3064\u304B\u308A\u307E\u305B\u3093`);
    }
    let kit = real_aS(d);
    for (let key of p.airports) {
      let m = places_Q2[key];
      if (!m) {
        continue;
      }
      let P = real_lS(R, kit, {
        ...m,
        key
      });
      let gx = Math.floor(P.W / 1000);
      let gy = Math.floor(P.N / 1000);
      if (gx < 0 || gy < 0 || gx >= R.nx || gy >= R.ny || !have.has(`arid_island_${p.X0 + gx}_${p.Y0 + gy}`)) {
        aps.push({
          key,
          ja: m.ja,
          skipped: "範囲の外か、ゲームに無いタイル"
        });
        continue;
      }
      let padY = real_cS(F, R, kit, P, p);
      aps.push({
        key,
        ja: m.ja,
        P,
        padY,
        kit,
        tile: `arid_island_${p.X0 + gx}_${p.Y0 + gy}`,
        gx,
        gy
      });
    }
  }
  getRealField = {
    R,
    F,
    p,
    have,
    aps
  };
  let img = previewImage(F, R);
  let cv = $("realCanvas");
  cv.width = img.width;
  cv.height = img.height;
  cv.getContext("2d").putImageData(img, 0, 0);
  cv.style.display = "";
  let mx = 0;
  for (let q = 0; q < F.raw.length; q++) {
    if (F.land[q] && F.raw[q] > mx) {
      mx = F.raw[q];
    }
  }
  let inR = [...have].filter(n => {
    let g = gridOf(n);
    return g.X >= p.X0 && g.X <= p.X1 && g.Y >= p.Y0 && g.Y <= p.Y1;
  }).length;
  let info = {
    tiles: have.size,
    inRegion: inR,
    kmPerTile: +R.kmPerTile.toFixed(2),
    scale: `1/${Math.round(R.kmPerTile * 1000)}`,
    north: +R.north.toFixed(3),
    demTiles: dem.tiles,
    highestReal: Math.round(mx),
    highestGame: Math.round(p.landBase + mx * F.k)
  };
  $("realInfo").textContent = `\u7E2E\u5C3A ${info.scale}\uFF08\u30BF\u30A4\u30EB 1 \u679A\uFF1D${info.kmPerTile} km\uFF09\u30FB\u5317\u7AEF ${info.north}\xB0${R.rot != null ? `\u30FB\u5730\u56F3\u306F ${R.rot}\xB0 \u56DE\u3057\u3066\u7F6E\u304F\uFF08\u30B2\u30FC\u30E0\u306E\u5317\u306F\u5B9F\u969B\u306E\u5317\u304B\u3089 ${R.rot}\xB0 \u897F\u5BC4\u308A\uFF09` : ""}\u30FB\u7BC4\u56F2\u306E\u30BF\u30A4\u30EB ${inR} \u679A\uFF08\u7802\u6F20 ${have.size} \u679A\u306E\u3046\u3061${i ? `\u3002\u3046\u3061 ${i} \u679A\u306F\u30B2\u30FC\u30E0\u306B\u7121\u304B\u3063\u305F\u5834\u6240\u306B\u65B0\u3057\u304F\u4F5C\u308B` : ""}\u3002\u6B8B\u308A\u306F\u6D77\u306B\uFF09\u30FB\u3044\u3061\u3070\u3093\u9AD8\u3044\u6240 \u5B9F\u969B ${info.highestReal} m \u2192 \u30B2\u30FC\u30E0 ${info.highestGame} m`;
  info.airports = aps.map(d => d.skipped ? `${d.ja}\uFF1A\u7F6E\u3051\u307E\u305B\u3093\uFF08${d.skipped}\uFF09` : `${d.ja}\uFF1A${d.tile}\u30FB\u9AD8\u3055 ${d.padY.toFixed(1)} m${d.P.shifted > 20 ? `\uFF08\u7AEF\u304B\u3089\u306F\u307F\u51FA\u3059\u306E\u3067 ${d.P.shifted} m \u5185\u5074\u3078\uFF09` : ""}`);
  if (aps.length) {
    $("realInfo").textContent += `
\u7A7A\u6E2F\uFF08\u56F3\u306E\u8D64\uFF09\uFF1A${info.airports.join("／")}`;
  }
  $("realWrite").disabled = false;
  $("realWriteRom").disabled = false;
  setStatus("標高を読み込みました。下の図で確かめて「MOD に書き出す」を押してください");
  return info;
}

async function realWrite(where = "mod") {
  if (!getRealField) {
    throw new Error("先に「標高を読み込んで確認」をしてください");
  }
  let toRom = where === "rom";
  if (toRom ? !romDir : !mod.handle) {
    throw new Error(toRom ? "ROM のフォルダを開いてください" : "MOD フォルダを選んでから書き出してください（「📦 MODフォルダ」）");
  }
  let t = toRom ? targetRom() : targetMod();
  await ensureWritable(t);
  let {
    R,
    F,
    p,
    have
  } = getRealField;
  let base = toRom ? romDir : mod.handle;
  let group = toRom ? stampName() : null;
  let all = [...have].sort();
  let put = async (rel, data) => {
    let ps = rel.split("/");
    let d = base;
    for (let q of ps.slice(0, -1)) {
      d = await d.getDirectoryHandle(q, {
        create: true
      });
    }
    let fh = await d.getFileHandle(ps.at(-1), {
      create: true
    });
    let w = await fh.createWritable();
    await w.write(data);
    await w.close();
    // 一覧に入れる（読み直さなくてよいように）
    if (toRom) {
      let e = {
        path: rel,
        get: () => fh.getFile(),
        src: "rom"
      };
      let k = rel.toLowerCase();
      romIndex.set(k, e);
      if (!mod.index.has(k)) {
        index.set(k, e);
      }
    }
  };
  // ROM：タイルごとにバックアップ（↺ バックアップに戻す でまとめて戻せる）と、最初の 1 回だけゲームの元のファイルを .bak に
  let keepRom = async name => {
    await backupRomTile(name, "実在の地形で置き換える前", group, all);
    for (let rel of [`data/tiles/${name}.xml`, `data/tiles/${name}_instances.xml`, `data/tiles/${name}_map_geometry.bin`]) {
      let f;
      try {
        f = await romFile(rel);
      } catch {
        continue;
      }
      let hasBak = false;
      try {
        await romFile(rel + ".bak");
        hasBak = true;
      } catch {}
      if (!hasBak) {
        await put(rel + ".bak", await f.arrayBuffer());
      }
    }
  };
  let sea = seaSoup(p.seaDepth);
  let seaMesh = writeMeshChunks(sea, 65520, true)[0];
  let buf = writePhys(sea).buf;
  let n = 0;
  let land = 0;
  let one = async name => {
    let g = gridOf(name);
    let v = g.X >= p.X0 && g.X <= p.X1 && g.Y >= p.Y0 && g.Y <= p.Y1;
    let mesh = seaMesh;
    let phys = buf;
    let S = null;
    if (v) {
      S = tileSoup(F, g.X - p.X0, g.Y - p.Y0);
      let ch = writeMeshChunks(S, 65520, true);
      if (ch.length > 1) {
        throw new Error("格子が細かすぎます（1 タイルの頂点が多すぎる）");
      }
      mesh = ch[0];
      phys = writePhys(S).buf;
      land++;
    }
    if (toRom) {
      await keepRom(name);
    }
    await put(`meshes/sw_real/${name}.mesh`, mesh);
    await put(`meshes/sw_real/${name}.phys`, phys);
    let put2 = realTileXml(name);
    (getRealField.aps || []).filter(E => !E.skipped && E.tile === name).forEach((E, R) => {
      put2 = real_hS(put2, E.kit, E.P, E.padY, E.gx * 1000 + 500, E.gy * 1000 + 500, R ? `_ap${R}` : "");
    });
    await put(`data/tiles/${name}.xml`, put2);
    await put(`data/tiles/${name}_instances.xml`, `<?xml version="1.0" encoding="UTF-8"?>
<Trees/>
`);
    await put(`data/tiles/${name}_map_geometry.bin`, v ? mapGeometry(mapgeo_Yu([{
      pos: S.pos,
      col: S.col,
      idx: null
    }])) : mapGeometry(() => -p.seaDepth, {
      cell: 100
    }));
    n++;
    $("realInfo").textContent = `\u66F8\u304D\u51FA\u3057\u4E2D\u2026 ${n} / ${have.size}`;
  };
  // 8 枚ずつ並べて書く（ファイルの読み書きを待つ時間が長いので）
  for (let i = 0; i < all.length; i += 8) {
    await Promise.all(all.slice(i, i + 8).map(one));
    await new Promise(r => setTimeout(r, 0));
  }
  await put("meshes/sw_real/real_map.json", JSON.stringify({
    source: "出典：国土地理院 標高タイル（dem_png）",
    region: {
      west: R.west,
      east: R.east,
      south: R.south,
      north: R.north,
      ...(R.rot != null ? {
        rot: R.rot,
        oLon: R.oLon,
        oLat: R.oLat,
        latRef: R.latRef
      } : {})
    },
    tiles: {
      X0: p.X0,
      X1: p.X1,
      Y0: p.Y0,
      Y1: p.Y1
    },
    kmPerTile: R.kmPerTile,
    exag: p.exag,
    landBase: p.landBase,
    cell: p.cell,
    seaDepth: p.seaDepth,
    written: new Date().toISOString()
  }, null, 1));
  if (!toRom) {
    await useMod(mod.handle);
  }
  let wh = toRom ? "ROM" : "MOD";
  $("realInfo").textContent = `${wh} \u306B ${n} \u679A\u66F8\u304D\u51FA\u3057\u307E\u3057\u305F\uFF08\u5730\u5F62 ${land} \u679A\u30FB\u6D77 ${n - land} \u679A\uFF09\u3002\u30BF\u30A4\u30EB\u4E00\u89A7\u306E\u7802\u6F20\u304B\u3089\u958B\u304F\u3068\u78BA\u304B\u3081\u3089\u308C\u307E\u3059${toRom ? "。元に戻すときは、タイルを開いて「↺ バックアップに戻す」（まとめて戻せます）" : ""}`;
  setStatus(`\u5B9F\u5728\u306E\u5730\u5F62\u3092 ${wh} \u306B\u66F8\u304D\u51FA\u3057\u307E\u3057\u305F\uFF08${n} \u679A\uFF09`);
  return {
    written: n,
    land,
    sea: n - land,
    to: wh
  };
}

const app_oN = [["megaland", "砂漠"], ["arctic", "北極"], ["mainland", "メイン"], ["islands", "島しょ"]];
const bld = {
  cat: "megaland",
  sel: new Set(),
  cells: [],
  paint: null
};
function app_aN(n) {
  let t = [...new Set(tilePaths.map(baseName))].filter(s => !/_instances$/i.test(s) && (n === "islands" ? ["islands", "other"].includes(tileCat(s)) : tileCat(s) === n)).sort();
  let e = [];
  let i = [];
  for (let name of t) {
    let r = gridOf(name);
    let o = /^arctic_tile_(\d)(\d)(?:_\w+)?$/i.exec(name);
    if (r && n !== "islands") {
      e.push({
        name,
        X: r.X,
        Y: r.Y,
        grid: true
      });
    } else if (o && n === "arctic") {
      e.push({
        name,
        X: +o[2],
        Y: -o[1],
        grid: true
      });
    } else {
      i.push(name);
    }
  }
  i.forEach((name, r) => e.push({
    name,
    X: r % 8,
    Y: -Math.floor(r / 8),
    grid: false
  }));
  return e;
}

const appTileOff = name => name.grid ? [name.X * TILE, name.Y * TILE] : [0, 0];
function app_eh() {
  let elBldMap = $("bldMap");
  let t = elBldMap.getContext("2d");
  let cells = bld.cells;
  let clientWidth = elBldMap.clientWidth || 640;
  elBldMap.width = clientWidth;
  if (!cells.length) {
    elBldMap.height = 120;
    t.fillStyle = "#888";
    t.fillText("この区分のタイルが見つかりません（ROM を開いてください）", 12, 60);
    return;
  }
  let s = cells.map(d => d.X);
  let r = cells.map(d => d.Y);
  let x0 = Math.min(...s);
  let a = Math.max(...s);
  let l = Math.min(...r);
  let y1 = Math.max(...r);
  let h = !cells[0].grid;
  let f = Math.max(8, Math.min(h ? 78 : 48, Math.floor((clientWidth - 8) / (a - x0 + 1))));
  elBldMap.height = (y1 - l + 1) * (h ? f * 0.5 : f) + 8;
  bld.geom = {
    x0,
    y1,
    s: f,
    sh: h ? f * 0.5 : f
  };
  t.clearRect(0, 0, elBldMap.width, elBldMap.height);
  for (let d of cells) {
    let p = 4 + (d.X - x0) * f;
    let g = 4 + (y1 - d.Y) * bld.geom.sh;
    let m = bld.sel.has(d.name);
    t.fillStyle = m ? "#e07a2f" : "#3d5a6c";
    t.fillRect(p + 1, g + 1, f - 2, bld.geom.sh - 2);
    t.fillStyle = m ? "#fff" : "#cfe0ea";
    t.font = `${Math.max(8, Math.min(11, f / 4))}px sans-serif`;
    let x = d.grid ? `${d.X},${d.Y}` : d.name.replace(/^arid_|^arctic_island_|^island_/, "");
    if (f >= 22) {
      t.fillText(x.slice(0, Math.floor(f / 6)), p + 3, g + Math.min(13, bld.geom.sh - 3));
    }
  }
  let textContent = bld.sel.size ? `\u9078\u3093\u3060\u30BF\u30A4\u30EB ${bld.sel.size} \u679A\uFF08${app_oN.find(d => d[0] === bld.cat)[1]}\uFF09` : "タイルを選んでください（クリック・ドラッグで塗れます）";
  $("bldSelInfo").textContent = textContent;
  $("bldSelInfo2").textContent = bld.sel.size ? textContent : "";
}

function app_uT(n) {
  let geom = bld.geom;
  if (!geom) {
    return null;
  }
  let e = $("bldMap").getBoundingClientRect();
  let i = Math.floor((n.clientX - e.left - 4) / geom.s) + geom.x0;
  let s = geom.y1 - Math.floor((n.clientY - e.top - 4) / geom.sh);
  return bld.cells.find(r => r.X === i && r.Y === s) || null;
}

function bldSetCat(cat) {
  bld.cat = cat;
  bld.sel.clear();
  bld.cells = app_aN(cat);
  for (let t of document.querySelectorAll(".bldCat")) {
    t.classList.toggle("on", t.dataset.c === cat);
  }
  app_eh();
}

function onclick() {
  $("bldDialog").showModal();
  bldSetCat(bld.cat);
}

function app_fT() {
  return bld.cells.filter(n => bld.sel.has(n.name));
}

function app_cN(n) {
  let t = n.map(appTileOff);
  return {
    x0: Math.min(...t.map(e => e[0])) - 500,
    x1: Math.max(...t.map(e => e[0])) + 500,
    z0: Math.min(...t.map(e => e[1])) - 500,
    z1: Math.max(...t.map(e => e[1])) + 500
  };
}

async function app_dT(n) {
  let t = getEntry(`data/tiles/${n}.xml`);
  if (!t) {
    throw new Error(`${n} \u306E\u30BF\u30A4\u30EB XML \u304C\u898B\u3064\u304B\u308A\u307E\u305B\u3093`);
  }
  let text = await (await t.get()).text();
  let items = [];
  let s = text.match(/<meshes>([\s\S]*?)<\/meshes>/);
  if (s) {
    for (let r of s[1].matchAll(/<mesh\b([^>]*?)(?:\/>|>([\s\S]*?)<\/mesh>)/g)) {
      let o = parseAttrs(r[1]);
      let a = (r[2] || "").match(/<transform\b([^>]*?)\/?>/);
      items.push({
        id: o.id || "",
        file: o.file_name || "",
        te: attrsToElements(a ? a[1] : "")
      });
    }
  }
  return {
    text,
    items,
    terr: findTerrainItems(n, items)
  };
}

function app_hN(n, t) {
  let e = i => (i || "").toLowerCase().startsWith(t.toLowerCase());
  for (let i of ["mesh", "physics_mesh"]) {
    let s = new RegExp(`(\\r?\\n[\\t ]*)?<${i}\\b([^>]*?)(?:\\/>|>[\\s\\S]*?<\\/${i}>)`, "g");
    n = n.replace(s, (r, o, a) => e(parseAttrs(a).file_name) ? r : "");
  }
  return n;
}

async function bldImport(n) {
  let t = app_fT();
  if (!t.length) {
    throw new Error("地図で置き換えるタイルを選んでください");
  }
  if (bld.cat === "islands" && t.length > 1) {
    throw new Error("島しょは 1 枚ずつ置き換えてください（島どうしの位置関係がないため）");
  }
  let e = $("bldFile").files[0];
  if (!e) {
    throw new Error("Blender で書き出したファイル（.glb か .obj）を選んでください");
  }
  let i = n === "rom";
  if (i ? !romDir : !mod.handle) {
    throw new Error(i ? "ROM のフォルダを開いてください" : "MOD フォルダを選んでから書き出してください（「📦 MODフォルダ」）");
  }
  let s = {
    mode: $("bldMode").value,
    zUp: $("bldZup").checked,
    hMul: +$("bldHmul").value || 1,
    cell: +$("bldCell").value || 20,
    colorMode: $("bldColor").value,
    seaDepth: +$("bldSea").value || 30,
    trees: $("bldTrees").checked,
    clear: $("bldClear").checked
  };
  if (![5, 10, 20, 25, 50].includes(s.cell)) {
    throw new Error("格子は 5・10・20・25・50 m のどれかにしてください");
  }
  setStatus("ファイルを読み込んでいます…");
  let r = /\.obj$/i.test(e.name) ? parseOBJ(await e.text()) : parseGLB(await e.arrayBuffer());
  toGame(r, s.zUp);
  let o = app_cN(t);
  let a = place(r, s.mode, o, s.hMul);
  if (s.colorMode === "keep" && !r.col) {
    setStatus("このファイルには色（カラー属性）が無いので、高さと傾きから塗ります");
  }
  let l = rasterize(r, o, s.cell);
  tgt = i ? targetRom() : targetMod();
  await ensureWritable(tgt);
  let c = stampName();
  let h = Date.now().toString(36);
  let f = t.map(x => x.name);
  let replaced = 0;
  let skipped = [];
  for (let x of t) {
    let [y, _] = appTileOff(x);
    let {
      soup,
      covered
    } = terrainioTileSoup(l, y, _, {
      colorMode: s.colorMode,
      seaDepth: s.seaDepth
    });
    if (covered < 0.001) {
      skipped.push(x.name);
      continue;
    }
    if (i) {
      await backupRomTile(x.name, "Blender の地形で置き換える前", c, f);
    } else {
      await backupModTile(x.name, "Blender の地形で置き換える前", c, f);
    }
    let {
      text,
      terr
    } = await app_dT(x.name);
    if (!terr.length) {
      text = insertInto(text, "meshes", [`		<mesh id="terrain_import" file_name="meshes/sw_roads/placeholder.mesh">
			<transform/>
		</mesh>`]);
      terr = [{
        id: "terrain_import",
        file: "meshes/sw_roads/placeholder.mesh",
        te: [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
      }];
    }
    text = await savePartTerrain({
      name: x.name,
      items: terr
    }, soup, text, h);
    if (s.clear) {
      text = app_hN(text, `meshes/sw_roads/${x.name}_r${h}`);
    }
    await writeModFile(`data/tiles/${x.name}.xml`, text);
    if (s.trees) {
      await writeModFile(`data/tiles/${x.name}_instances.xml`, `<?xml version="1.0" encoding="UTF-8"?>
<Trees/>
`);
    }
    await writeModFile(`data/tiles/${x.name}_map_geometry.bin`, mapGeometry(mapgeo_Yu([{
      pos: soup.pos,
      col: soup.col,
      idx: null
    }])));
    replaced++;
    $("bldInfo").textContent = `\u66F8\u304D\u51FA\u3057\u4E2D\u2026 ${replaced} / ${t.length}`;
    await new Promise(A => setTimeout(A, 0));
  }
  if (!i) {
    await useMod(mod.handle);
  }
  let bbox = a.bbox;
  let to = i ? "ROM" : "MOD";
  let textContent = `${to} \u306B ${replaced} \u679A\u306E\u5730\u5F62\u3092\u7F6E\u304D\u63DB\u3048\u307E\u3057\u305F\uFF08\u500D\u7387 ${a.scale.toFixed(3)}\u30FB\u9AD8\u3055 ${bbox.y0.toFixed(0)}\u301C${bbox.y1.toFixed(0)} m\uFF09${skipped.length ? `\u3002\u30E1\u30C3\u30B7\u30E5\u304C\u304B\u304B\u3089\u306A\u304B\u3063\u305F ${skipped.length} \u679A\u306F\u305D\u306E\u307E\u307E` : ""}。開き直すと反映されます`;
  $("bldInfo").textContent = textContent;
  setStatus(textContent);
  return {
    replaced,
    skipped,
    scale: a.scale,
    height: [bbox.y0, bbox.y1],
    to
  };
}

async function bldExport() {
  let n = app_fT();
  if (!n.length) {
    throw new Error("地図で書き出すタイルを選んでください");
  }
  if (bld.cat === "islands" && n.length > 1) {
    throw new Error("島しょは 1 枚ずつ書き出してください");
  }
  let t = [];
  for (let o of n) {
    let {
      terr
    } = await app_dT(o.name);
    if (!terr.length) {
      setStatus(`${o.name} \u306B\u306F\u5730\u5F62\u306E\u30E1\u30C3\u30B7\u30E5\u304C\u898B\u3064\u304B\u308A\u307E\u305B\u3093\uFF08\u98DB\u3070\u3057\u307E\u3059\uFF09`);
      continue;
    }
    let pos = [];
    let col = [];
    for (let u of terr) {
      let d = getEntry(u.file);
      if (!d) {
        continue;
      }
      let p = parseMeshRaw(await (await d.get()).arrayBuffer());
      let te = u.te;
      for (let m = 0; m < p.idx.length; m++) {
        let x = p.idx[m] * 3;
        let y = p.pos[x];
        let _ = p.pos[x + 1];
        let M = p.pos[x + 2];
        pos.push(te[0] * y + te[4] * _ + te[8] * M + te[12], te[1] * y + te[5] * _ + te[9] * M + te[13], te[2] * y + te[6] * _ + te[10] * M + te[14]);
        col.push(p.col[x], p.col[x + 1], p.col[x + 2]);
      }
    }
    let [ox, oz] = appTileOff(o);
    t.push({
      pos,
      col,
      ox,
      oz
    });
  }
  if (!t.length) {
    throw new Error("書き出せる地形がありません");
  }
  let e = exportGLB(t, {
    name: `${bld.cat}_terrain`
  });
  let file = `${n.length === 1 ? n[0].name : bld.cat + "_" + n.length + "tiles"}_terrain.glb`;
  let s = document.createElement("a");
  s.href = URL.createObjectURL(new Blob([e.buf], {
    type: "model/gltf-binary"
  }));
  s.download = file;
  s.click();
  setTimeout(() => URL.revokeObjectURL(s.href), 5000);
  let textContent = `${file} \u3092\u66F8\u304D\u51FA\u3057\u307E\u3057\u305F\uFF08\u30BF\u30A4\u30EB ${t.length} \u679A\u30FB\u9802\u70B9 ${e.vertices}\u30FB\u4E09\u89D2\u5F62 ${e.triangles}\uFF09\u3002\u623B\u3059\u3068\u304D\u306F\u300C\u66F8\u304D\u51FA\u3057\u305F\u4F4D\u7F6E\u306E\u307E\u307E\u300D\u3067\u53D6\u308A\u8FBC\u3093\u3067\u304F\u3060\u3055\u3044`;
  $("bldInfo").textContent = textContent;
  setStatus(textContent);
  return {
    file,
    tiles: t.length,
    vertices: e.vertices,
    triangles: e.triangles
  };
}
$("bldOpenMap").onclick = onclick;
$("bldClose").onclick = () => $("bldDialog").close();
for (let n of document.querySelectorAll(".bldCat")) {
  n.onclick = () => bldSetCat(n.dataset.c);
}
$("bldAll").onclick = () => {
  if (bld.cat === "islands") {
    return setStatus("島しょは 1 枚ずつ選んでください");
  }
  bld.cells.forEach(n => bld.sel.add(n.name));
  app_eh();
};
$("bldNone").onclick = () => {
  bld.sel.clear();
  app_eh();
};
$("bldMap").onpointerdown = n => {
  let t = app_uT(n);
  if (t) {
    if (bld.cat === "islands") {
      let e = bld.sel.has(t.name);
      bld.sel.clear();
      if (!e) {
        bld.sel.add(t.name);
      }
      app_eh();
      return;
    }
    bld.paint = !bld.sel.has(t.name);
    if (bld.paint) {
      bld.sel.add(t.name);
    } else {
      bld.sel.delete(t.name);
    }
    app_eh();
    $("bldMap").setPointerCapture(n.pointerId);
  }
};
$("bldMap").onpointermove = n => {
  if (bld.paint === null) {
    return;
  }
  let t = app_uT(n);
  if (t) {
    if (bld.paint) {
      bld.sel.add(t.name);
    } else {
      bld.sel.delete(t.name);
    }
    app_eh();
  }
};
$("bldMap").onpointerup = () => {
  bld.paint = null;
};
const app_RM = n => n.catch(t => {
  console.error(t);
  $("bldInfo").textContent = "できませんでした：" + t.message;
  setStatus("できませんでした：" + t.message);
});
$("bldImportMod").onclick = () => {
  if (confirm(`\u9078\u3093\u3060 ${bld.sel.size} \u679A\u306E\u5730\u5F62\u3092\u3001\u30D5\u30A1\u30A4\u30EB\u306E\u30E1\u30C3\u30B7\u30E5\u3067\u7F6E\u304D\u63DB\u3048\u3066 MOD \u306B\u66F8\u304D\u51FA\u3057\u307E\u3059\u3002
${$("bldClear").checked ? "・地形以外のメッシュ（建物・線路・スタンプなど）と、その当たり判定も消します。" : "・そのタイルの道路（地形に焼き込んだもの）は消えます。線路・建物は残りますが、高さが合わなくなることがあります。"}
\u3088\u308D\u3057\u3044\u3067\u3059\u304B\uFF1F`)) {
    app_RM(bldImport("mod"));
  }
};
$("bldImportRom").onclick = () => {
  if (confirm(`\u26A0 \u30B2\u30FC\u30E0\u306E ROM \u3092\u76F4\u63A5\u66F8\u304D\u63DB\u3048\u307E\u3059\u3002\u9078\u3093\u3060 ${bld.sel.size} \u679A\u306E\u5730\u5F62\u3092\u7F6E\u304D\u63DB\u3048\u307E\u3059\u3002
${$("bldClear").checked ? "・地形以外のメッシュ（建物・線路・スタンプなど）と、その当たり判定も消します。" : "・そのタイルの道路（地形に焼き込んだもの）は消えます。線路・建物は残りますが、高さが合わなくなることがあります。"}
\u30FB\u66F8\u304D\u63DB\u3048\u308B\u524D\u306B\u30BF\u30A4\u30EB\u3054\u3068\u306B\u30D0\u30C3\u30AF\u30A2\u30C3\u30D7\u3092\u53D6\u308A\u307E\u3059\uFF08\u21BA \u30D0\u30C3\u30AF\u30A2\u30C3\u30D7\u306B\u623B\u3059 \u3067\u623B\u305B\u307E\u3059\uFF09\u3002
\u3088\u308D\u3057\u3044\u3067\u3059\u304B\uFF1F`)) {
    app_RM(bldImport("rom"));
  }
};
$("bldExport").onclick = () => app_RM(bldExport());
//   タイル XML・木の配置・道路の記録と、タイルが参照する自作のメッシュ（meshes/sw_…）を全部
// 砂漠のタイル一式を、今の状態のまま MOD にコピーする（ROM に上書きして編集したものを、配布用の MOD にまとめる）
async function exportFamilyToMod(fam = "arid_island") {
  if (!mod.handle) {
    throw new Error("MOD フォルダを選んでから書き出してください（「📦 MODフォルダ」）");
  }
  let t = targetMod();
  await ensureWritable(t);
  let tiles = tilePaths.map(baseName).filter(n => new RegExp(`^${fam}_\\d+_\\d+$`).test(n)).sort();
  if (!tiles.length) {
    throw new Error(`${fam} \u306E\u30BF\u30A4\u30EB\u304C\u898B\u3064\u304B\u308A\u307E\u305B\u3093`);
  }
  let put = async (rel, data) => {
    let ps = rel.split("/");
    let d = mod.handle;
    for (let q of ps.slice(0, -1)) {
      d = await d.getDirectoryHandle(q, {
        create: true
      });
    }
    let w = await (await d.getFileHandle(ps.at(-1), {
      create: true
    })).createWritable();
    await w.write(data);
    await w.close();
  };
  let done = new Set();
  let files = 0;
  let n = 0;
  let copy = async rel => {
    let k = rel.toLowerCase();
    if (done.has(k)) {
      return;
    }
    done.add(k);
    let e = romIndex && romIndex.get(k) || index.get(k);
    if (e) {
      await put(e.path || rel, await (await e.get()).arrayBuffer());
      files++;
    }
  };
  let one = async tile => {
    let xmlRel = `data/tiles/${tile}.xml`;
    let e = romIndex && romIndex.get(xmlRel.toLowerCase()) || index.get(xmlRel.toLowerCase());
    if (!e) {
      return;
    }
    let text = await (await e.get()).text();
    await copy(xmlRel);
    await copy(`data/tiles/${tile}_instances.xml`);
    await copy(`data/tiles/${tile}_map_geometry.bin`);
    for (let m of text.matchAll(/file_name="([^"]+)"/g)) {
      let rel = m[1].replace(/\\/g, "/");
      if (/^meshes\/sw_/i.test(rel)) {
        await copy(rel);
      }
    }
    for (let rel of [`meshes/sw_rails/${tile}_platforms.json`]) {
      await copy(rel);
    }
    n++;
    $("realInfo").textContent = `MOD \u306B\u30B3\u30D4\u30FC\u4E2D\u2026 ${n} / ${tiles.length}`;
  };
  for (let i = 0; i < tiles.length; i += 8) {
    await Promise.all(tiles.slice(i, i + 8).map(one));
    await new Promise(r => setTimeout(r, 0));
  }
  // マップ全体の道路の記録・地形の記録
  for (let rel of [roadsJsonFor(tiles[0]), "meshes/sw_real/real_map.json"]) {
    await copy(rel);
  }
  await useMod(mod.handle);
  let msg = `${tiles.length} \u679A\u306E\u30BF\u30A4\u30EB\u3092 MOD\u300C${mod.name}\u300D\u306B\u307E\u3068\u3081\u307E\u3057\u305F\uFF08\u30D5\u30A1\u30A4\u30EB ${files} \u500B\uFF09`;
  $("realInfo").textContent = msg;
  setStatus(msg);
  return {
    tiles: tiles.length,
    files
  };
}

async function app_gT(n = "arid_island", t = "rom") {
  let e = t === "rom";
  if (e ? !romDir : !mod.handle) {
    throw new Error(e ? "ROM のフォルダを開いてください" : "MOD フォルダを選んでください（「📦 MODフォルダ」）");
  }
  let i = e ? targetRom() : targetMod();
  await ensureWritable(i);
  let s = e ? romDir : mod.handle;
  let r = async (f, u) => {
    let d = f.split("/");
    let p = s;
    for (let m of d.slice(0, -1)) {
      p = await p.getDirectoryHandle(m, {
        create: true
      });
    }
    let g = await (await p.getFileHandle(d.at(-1), {
      create: true
    })).createWritable();
    await g.write(u);
    await g.close();
  };
  let o = tilePaths.map(baseName).filter(f => new RegExp(`^${n}_\\d+_\\d+$`).test(f)).sort();
  if (!o.length) {
    throw new Error(`${n} \u306E\u30BF\u30A4\u30EB\u304C\u898B\u3064\u304B\u308A\u307E\u305B\u3093`);
  }
  let written = 0;
  let skipped = 0;
  let c = async f => {
    let u = e && romIndex ? romIndex : index;
    let d = u.get(`data/tiles/${f}.xml`);
    if (!d) {
      skipped++;
      return;
    }
    let p = await (await d.get()).text();
    let g = [];
    let m = p.match(/<meshes>([\s\S]*?)<\/meshes>/);
    if (m) {
      for (let M of m[1].matchAll(/<mesh\b([^>]*?)(?:\/>|>([\s\S]*?)<\/mesh>)/g)) {
        let v = parseAttrs(M[1]);
        let w = (M[2] || "").match(/<transform\b([^>]*?)\/?>/);
        g.push({
          id: v.id || "",
          file: v.file_name || "",
          te: attrsToElements(w ? w[1] : "")
        });
      }
    }
    let x = findTerrainItems(f, g);
    if (!x.length) {
      skipped++;
      return;
    }
    let y = [];
    for (let M of x) {
      let v = M.file.replace(/\\/g, "/");
      let w = u.get(v.toLowerCase()) || getEntry(v);
      if (!w) {
        continue;
      }
      let S = parseMeshRaw(await (await w.get()).arrayBuffer());
      y.push({
        pos: S.pos,
        col: S.col,
        idx: S.idx,
        dx: M.te[12] || 0,
        dy: M.te[13] || 0,
        dz: M.te[14] || 0
      });
    }
    if (!y.length) {
      skipped++;
      return;
    }
    let _ = `data/tiles/${f}_map_geometry.bin`;
    if (e) {
      let M = false;
      try {
        await romFile(_ + ".bak");
        M = true;
      } catch {}
      if (!M) {
        try {
          await r(_ + ".bak", await (await romFile(_)).arrayBuffer());
        } catch {}
      }
    }
    await r(_, mapGeometry(mapgeo_Yu(y)));
    written++;
    setStatus(`\u5730\u56F3\u3092\u4F5C\u308A\u76F4\u3057\u4E2D\u2026 ${written} / ${o.length}`);
  };
  for (let f = 0; f < o.length; f += 8) {
    await Promise.all(o.slice(f, f + 8).map(c));
    await new Promise(u => setTimeout(u, 0));
  }
  let textContent = `${e ? "ROM" : "MOD"} \u306B\u5730\u56F3\u3092 ${written} \u679A\u4F5C\u308A\u76F4\u3057\u307E\u3057\u305F${skipped ? `\uFF08\u5730\u5F62\u30E1\u30C3\u30B7\u30E5\u304C\u898B\u3064\u304B\u3089\u306A\u3044 ${skipped} \u679A\u306F\u98DB\u3070\u3057\u307E\u3057\u305F\uFF09` : ""}。ゲームを再起動すると地図に出ます`;
  setStatus(textContent);
  if ($("realInfo")) {
    $("realInfo").textContent = textContent;
  }
  return {
    written,
    skipped,
    to: e ? "ROM" : "MOD"
  };
}

// lon/lat → タイルとタイルの中の座標（LLM が地名から場所を決めるとき用）
function realLocate(lon, lat) {
  let meta = getRealField || null;
  if (!meta) {
    return null;
  }
  let {
    R,
    p: W
  } = meta;
  let [W2, N] = R.fromLL(lon, lat);
  let gx = Math.floor(W2 / 1000);
  let gy = Math.floor(N / 1000);
  return {
    tile: `arid_island_${W.X0 + gx}_${W.Y0 + gy}`,
    x: +(W2 - gx * 1000 - 500).toFixed(1),
    z: +(N - gy * 1000 - 500).toFixed(1)
  };
}
$("realPreview").onclick = () => realLoad().catch(e => {
  console.error(e);
  setStatus("標高を読み込めませんでした：" + e.message);
  $("realInfo").textContent = "読み込めませんでした：" + e.message;
});
$("realWriteRom").onclick = () => {
  if (confirm(`${"⚠ ゲームの ROM を直接書き換えます。砂漠のタイル全部（" + (getRealField ? getRealField.have.size : "?")} \u679A\uFF09\u306E\u5730\u5F62\u304C\u7F6E\u304D\u63DB\u308F\u308A\u3001\u5143\u306E\u7802\u6F20\u306E\u5EFA\u7269\u30FB\u7DDA\u8DEF\u30FB\u753A\u306F\u6D88\u3048\u307E\u3059\u3002
\u66F8\u304D\u63DB\u3048\u308B\u524D\u306B\u3001\u30BF\u30A4\u30EB\u3054\u3068\u306B\u30D0\u30C3\u30AF\u30A2\u30C3\u30D7\u3092\u53D6\u308A\u307E\u3059\uFF08\u21BA \u30D0\u30C3\u30AF\u30A2\u30C3\u30D7\u306B\u623B\u3059 \u3067\u623B\u305B\u307E\u3059\uFF09\u3002\u3088\u308D\u3057\u3044\u3067\u3059\u304B\uFF1F`)) {
    realWrite("rom").catch(e => {
      console.error(e);
      setStatus("書き出せませんでした：" + e.message);
    });
  }
};
$("realWrite").onclick = () => {
  if (confirm("砂漠のタイル全部（" + (getRealField ? getRealField.have.size : "?") + " 枚）の地形を、MOD に書き出します。元の砂漠の建物・線路などは MOD の中では消えます。よろしいですか？")) {
    realWrite().catch(e => {
      console.error(e);
      setStatus("書き出せませんでした：" + e.message);
    });
  }
};
// 地形モードのタブ（実在の地形から／フラットアイランド／地形の編集）
function setTerrTab(t) {
  for (let b of document.querySelectorAll(".ttab")) {
    b.classList.toggle("on", b.dataset.t === t);
  }
  for (let d of document.querySelectorAll(".tpage")) {
    d.hidden = d.dataset.t !== t;
  }
  try {
    localStorage.setItem("sw-terr-tab", t);
  } catch {}
}
for (let n of document.querySelectorAll(".ttab")) {
  n.onclick = () => setTerrTab(n.dataset.t);
}
try {
  let t = localStorage.getItem("sw-terr-tab");
  if (t) {
    setTerrTab(t);
  }
} catch {}
try {
  if (localStorage.getItem("sw-save-map") === "0") {
    $("saveMap").checked = false;
  }
} catch {}
$("saveMap").addEventListener("change", () => {
  try {
    localStorage.setItem("sw-save-map", $("saveMap").checked ? "1" : "0");
  } catch {}
});
$("btnModClose").onclick = () => app_GS().catch(n => {
  console.error(n);
  setStatus("MOD を外せませんでした：" + n.message);
});
$("realMaps").onclick = () => {
  if (confirm("砂漠のタイル全部の「ゲーム内の地図」を、今の地形から作り直して ROM に書き込みます（地形やタイル XML は変えません）。よろしいですか？")) {
    app_gT("arid_island", "rom").catch(n => {
      console.error(n);
      setStatus("地図を作れませんでした：" + n.message);
    });
  }
};
$("realExport").onclick = () => {
  if (confirm("砂漠のタイル全部を、今の状態（ROM に上書きして編集したもの）のまま MOD にコピーします。MOD に同じファイルがあれば上書きします。よろしいですか？")) {
    exportFamilyToMod("arid_island").catch(e => {
      console.error(e);
      setStatus("書き出せませんでした：" + e.message);
    });
  }
};
$("realPreset").onchange = () => {
  let n = REAL_PRESETS[$("realPreset").value];
  if (!n) {
    return;
  }
  let q = n.rot != null ? realRegion(n) : null;
  for (let [k, id] of [["west", "realWest"], ["east", "realEast"], ["south", "realSouth"], ["X0", "realX0"], ["X1", "realX1"], ["Y0", "realY0"], ["Y1", "realY1"]]) {
    $(id).value = q && ["west", "east", "south"].includes(k) ? +q[k].toFixed(3) : n[k];
    $(id).disabled = !!q;
  }
};
// LLM の操作中は、確認ダイアログを自動で「はい」にし、その文面を結果の dialogs に入れて返す（ダイアログでページが止まらないように）
for (let n of Object.keys(llmOps)) {
  let f = llmOps[n];
  llmOps[n] = async (o, ctx) => {
    let kc = window.confirm;
    let ka = window.alert;
    let msgs = [];
    let busy0 = state.llmBusy;
    state.llmBusy = true;
    window.confirm = m => {
      msgs.push(String(m));
      return true;
    };
    window.alert = m => {
      msgs.push(String(m));
    };
    try {
      let r = await f(o || {}, ctx);
      if (msgs.length && r && typeof r == "object" && !Array.isArray(r)) {
        return {
          ...r,
          dialogs: msgs
        };
      } else {
        return r;
      }
    } finally {
      window.confirm = kc;
      window.alert = ka;
      state.llmBusy = busy0;
    }
  };
}

const llm = llm_K2({
  kv,
  hasPerm,
  askPerm,
  setStatus,
  ops: llmOps
});
window.__swEditor = {
  putText,
    setRailDraw,
    undoRoad,
  stationExits,
  getRealField: () => getRealField,
  roadConflicts,
  tunnelCoreAt,
  bld,
  bldSetCat,
  bldImport,
  bldExport,
  TIO: TerrainIO,
  addTrackPointX,
  llm,
  llmOps,
  railSnapAt,
  autoFollowTo,
  followMode,
  makeFlatIsland,
  Rail,
  Town,
  meshTris,
  readPhysRaw,
  getEntry,
  selBox,
  duplicateSel,
  changePrim,
  getGeometry,
  physPathFor,
  clusterTris,
  findBayCuts,
  cutBy,
  triClip,
  collectBundles,
  writeMeshShaded,
  stockOf,
  addPlatPoint,
  buildPlatform,
  undoPlatform,
  platGeom,
  stationLightXml,
  curveExtra,
  writePlatform,
  platObstacles,
  railTagGroup,
  railTiles,
  makeTownAssets,
  addPlaced,
  newId,
  allExisting,
  splitToStock,
  deleteSel,
  isBaseMesh,
  doUndo,
  addPlatEnd,
  registerPrefab,
  startPrefab,
  placePrefab,
  loadPrefabs,
  addPlatPart,
  planBridge,
  railMeshGroup,
  collapseVertex,
  removeTris,
  platGroup,
  worldChains,
  nearestOnChains,
  prepareTrackPoints,
  pickVanilla,
  raycaster,
  mouse,
  vanAux,
  gimClick,
  pickPass,
  tc,
  gimGroup,
  Gim,
  gimObjs,
  toggleTarget,
  startGimPlace,
  getSculpt,
  Terra,
  toScreen,
  setBrush,
  splitAtJunctions,
  nearestOnRec,
  addNeighborTile,
  removeNeighborTile,
  ownerOfTris,
  splitRoadAt,
  THREE,
  snapToRoads,
  loadRoadLog,
  openRomHandle,
  setMode,
  addRoadPoint,
  setPointType,
  moveRoadPoint,
  applyPreset,
  roadPrm,
  updateRoadPreview,
  generateRoad,
  ensureTerrainSoup,
  saveXml,
  Road,
  mod,
  useMod,
  state,
  buildXml,
  parseMesh,
  attrsToElements,
  elementsToTransformXml,
  placedGroup,
  tileGroup,
  useIndex,
  indexFromFileList,
  loadTile,
  startStamp,
  select,
  camera,
  controls,
  root,
  renderer,
  scene
};
