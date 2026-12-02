import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";
import { access, readFile, rename, rm, writeFile } from "node:fs/promises";

const file = name => new URL(name, import.meta.url);
const read = name => readFile(file(name), "utf8");
const reviewed = "2026-12-02";
const roadmaps = await Promise.all(["surveys", "screen-time-analysis"].map(async id => {
  const roadmap = JSON.parse(await read(id + ".json"));
  assert.equal(roadmap.id, id);
  const sections = new Set(["main", "decisions", "evidence"]);
  const earlier = new Set();

  for (const [sourceId, source] of Object.entries(roadmap.sources)) {
    assert.match(sourceId, /^[a-z0-9-]+$/);
    assert.match(source.path, /^(?:[\w.\[\] -]+\/)*[\w.\[\] -]+$/);
    assert(!source.path.split("/").some(part => part === ".." || part === "."));
    if (source.url) assert.match(source.url, /^https:\/\/github\.com\/therealityreport\//);
    await access(file("../../" + source.path));
    sections.add("source-" + sourceId);
  }

  for (const stage of roadmap.stages) {
    assert.match(stage.id, /^[a-z0-9-]+$/);
    assert(!sections.has(stage.id), "Duplicate stage " + stage.id);
    assert(stage.items.length > 0, "Empty stage " + stage.id);
    sections.add(stage.id);
    for (const item of stage.items) {
      assert.match(item.id, /^[A-Z]+[0-9]{2}$/);
      assert(!earlier.has(item.id), "Duplicate work item " + item.id);
      assert(["recorded", "planned", "decision", "deferred"].includes(item.state), item.id);
      assert(item.title && item.summary && item.check && item.sources.length, "Incomplete work item " + item.id);
      assert(item.after.every(dependency => earlier.has(dependency)), "Dependency must precede " + item.id);
      assert(item.sources.every(source => Object.hasOwn(roadmap.sources, source)), "Missing source for " + item.id);
      earlier.add(item.id);
    }
  }
  for (const decision of roadmap.decisions) {
    assert(earlier.has(decision.before), "Missing decision target " + decision.before);
  }
  return roadmap;
}));

const [template, styles, script] = await Promise.all(
  ["template.html", "roadmaps.css", "roadmaps.js"].map(read),
);
const data = JSON.stringify({ reviewed, roadmaps }).replaceAll("<", "\\u003c");
const guide = template
  .replace("/* ROADMAP_STYLES */", () => styles)
  .replace("/* ROADMAP_DATA */", () => data)
  .replace("/* ROADMAP_SCRIPT */", () => script);

if (process.argv.includes("--check")) {
  assert.equal(await read("guide.html"), guide, "Run node tools/trr-roadmaps/build.mjs to update guide.html");
  console.log("Guide, dependency order, and source paths verified.");
} else {
  const candidate = file("guide-" + randomUUID() + ".tmp");
  try {
    await writeFile(candidate, guide);
    await rename(candidate, file("guide.html"));
  } catch (error) {
    await rm(candidate, { force: true });
    throw error;
  }
  console.log("Built guide.html for Surveys and Screen Time Analysis.");
}
