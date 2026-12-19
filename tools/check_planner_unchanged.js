const crypto = require("crypto");
const fs = require("fs");
const path = require("path");

const htmlPath = path.join(__dirname, "..", "index.html");
const shaPath = path.join(__dirname, "planner_block.sha256");

const html = fs.readFileSync(htmlPath, "utf8").replace(/\r\n/g, "\n");
const startMarker = "  function buildGrid() {";
const endMarker = "  function generateAgents(";
const sIdx = html.indexOf(startMarker);
const eIdx = html.indexOf(endMarker);

if (sIdx === -1 || eIdx === -1 || eIdx <= sIdx) {
  console.error("Failed to locate planner block in index.html");
  process.exit(1);
}

const block = html.slice(sIdx, eIdx);
const hash = crypto.createHash("sha256").update(block, "utf8").digest("hex");

if (process.argv.includes("--init")) {
  fs.writeFileSync(shaPath, hash + "\n", "utf8");
  console.log("Saved planner block SHA-256:", hash);
  process.exit(0);
}

if (!fs.existsSync(shaPath)) {
  console.error("Missing tools/planner_block.sha256");
  process.exit(1);
}

const expected = fs.readFileSync(shaPath, "utf8").trim();
if (hash !== expected) {
  console.error(`PLANNER BLOCK CHANGED!\n  expected: ${expected}\n  actual:   ${hash}`);
  process.exit(1);
}

console.log("Planner block SHA-256 unchanged:", hash);
