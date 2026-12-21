// 色々な地形に線路・道路を引いて、欠陥（穴・通り道の土・高架の埋没・NaN）が 0 のままかを確かめる
import test from 'node:test';
import assert from 'node:assert/strict';
import { buildRoad } from '../src/road.js';
import { CASES, gridSoup } from './lab/terrain.mjs';
import { check } from './lab/check.mjs';
for (const [name, c] of Object.entries(CASES)) {
  test(`${name}：${c.t}`, () => {
    const before = gridSoup(c.f);
    let res = buildRoad(before, c.pts, c.prm);
    if (c.second) {
      const { samples, h } = res.profile;
      const railSegs = samples.slice(1).map((q, i) => [samples[i].x, h[i] + 0.5, samples[i].z, q.x, h[i + 1] + 0.5, q.z]);
      const tunnelRecs = (res.stats.tunnelSpecs || []).map((q, i) => ({ id: 't' + i, rail: true, ...q }));
      res = buildRoad(res.soup, c.second, { ...c.prm, railSegs, tunnelRecs });
    }
    const r = check(before, res, c.prm);
    for (const k of ['nan', 'bore', 'open', 'deck', 'hole']) assert.equal(r[k], 0, `${k} = ${r[k]} ${JSON.stringify([r.where, r.holeAt])}`);
  });
}
