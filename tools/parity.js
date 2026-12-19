const fs = require("fs");
const vm = require("vm");

const html = fs.readFileSync("index.html", "utf8");
const m = html.match(/<script>([\s\S]*?)<\/script>/);
if (!m) {
  console.error("Could not find <script> in index.html");
  process.exit(1);
}

let js = m[1];
js = js.replace(/^\s*\(function\(\)\s*\{\s*"use strict";/, "");
// Cut before DOM bindings (which come after the planner & helper functions)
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

function makeGrid(width, height, blockedList) {
  const DIRS = [[1, 0], [0, 1], [-1, 0], [0, -1]];
  const g = new Map();
  const blk = new Set(blockedList.map(([x, y]) => x + "," + y));
  for (let x = 0; x < width; x++) {
    for (let y = 0; y < height; y++) {
      const k = x + "," + y;
      if (blk.has(k)) continue;
      const outs = [];
      for (let h = 0; h < 4; h++) {
        const nx = x + DIRS[h][0], ny = y + DIRS[h][1];
        if (nx >= 0 && nx < width && ny >= 0 && ny < height && !blk.has(nx + "," + ny)) {
          outs.push({ u: nx + "," + ny, x: nx, y: ny, h });
        }
      }
      g.set(k, outs);
    }
  }
  return g;
}

const input = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const results = [];
for (const inst of input.instances) {
  const g = makeGrid(inst.width, inst.height, inst.blocked);
  const agList = inst.agents.map(([s, h0, goal], idx) => ({
    id: idx,
    start: s[0] + "," + s[1],
    h0,
    goal: goal[0] + "," + goal[1],
  }));
  const order = agList.map((_, i) => i);
  const mode = inst.mode || "full";
  const hCache = new Map();
  const paths = exported.prioritized(g, agList, order, mode, hCache);
  if (!paths) {
    results.push({ id: inst.id, solved: false });
  } else {
    const cost = exported.fleetCost(paths, mode);
    const routes = order.map(i => paths.get(i).map(([v, h, t]) => [v, h, t]));
    let lb = 0.0;
    for (const a of agList) {
      const ck = a.goal + "|" + mode;
      const hTab = hCache.get(ck);
      lb += hTab.get(a.start + "|" + a.h0);
    }
    const gap = lb > 0 ? (cost - lb) / lb : 0.0;
    results.push({ id: inst.id, solved: true, cost, lb, gap, routes });
  }
}
console.log(JSON.stringify(results));
