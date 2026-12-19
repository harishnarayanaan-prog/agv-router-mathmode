const fs = require("fs");
const vm = require("vm");

const html = fs.readFileSync("index.html", "utf8");
const m = html.match(/<script>([\s\S]*?)<\/script>/);
if (!m) {
  console.error("Could not find <script> in index.html");
  process.exit(1);
}

let js = m[1];
// Strip the outer IIFE wrapper and DOM event wiring at the end
js = js.replace(/^\s*\(function\(\)\s*\{\s*"use strict";/, "");
const cutIdx = js.indexOf("// Click to toggle obstacle");
if (cutIdx === -1) {
  console.error("Could not find DOM cut point in index.html");
  process.exit(1);
}
js = js.slice(0, cutIdx);
js += "\n__export({ buildGrid, costToGo, Reservations, planAgent, prioritized, fleetCost, evaluateFleet, P, key, COLS, ROWS });";

let exported = null;
const sandbox = {
  Math, Number, String, Array, Map, Set, parseInt, parseFloat,
  performance: { now: () => 0 },
  __export: (obj) => { exported = obj; },
};
vm.runInNewContext(js, sandbox);

const input = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const results = [];
for (const inst of input.instances) {
  exported.blocked = new Set(inst.blocked.map(([x, y]) => exported.key(x, y)));
  // Override COLS/ROWS via grid builder for arbitrary size
  const n = inst.size;
  const DIRS = [[1, 0], [0, 1], [-1, 0], [0, -1]];
  const g = new Map();
  const blk = new Set(inst.blocked.map(([x, y]) => x + "," + y));
  for (let x = 0; x < n; x++) {
    for (let y = 0; y < n; y++) {
      const k = x + "," + y;
      if (blk.has(k)) continue;
      const outs = [];
      for (let h = 0; h < 4; h++) {
        const nx = x + DIRS[h][0], ny = y + DIRS[h][1];
        if (nx >= 0 && nx < n && ny >= 0 && ny < n && !blk.has(nx + "," + ny)) {
          outs.push({ u: nx + "," + ny, x: nx, y: ny, h });
        }
      }
      g.set(k, outs);
    }
  }
  const agList = inst.agents.map(([s, h0, goal], idx) => ({
    id: idx,
    start: s[0] + "," + s[1],
    h0,
    goal: goal[0] + "," + goal[1],
  }));
  const order = agList.map((_, i) => i);
  const hCache = new Map();
  const paths = exported.prioritized(g, agList, order, "full", hCache);
  if (!paths) {
    results.push({ seed: inst.seed, solved: false });
  } else {
    const cost = exported.fleetCost(paths, "full");
    const routes = order.map(i => paths.get(i).map(([v, h, t]) => [v, h, t]));
    results.push({ seed: inst.seed, solved: true, cost, routes });
  }
}
console.log(JSON.stringify(results));
