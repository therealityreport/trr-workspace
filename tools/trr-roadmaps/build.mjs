import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";
import { access, readFile, rename, rm, writeFile } from "node:fs/promises";

const file = name => new URL(name, import.meta.url);
const read = name => readFile(file(name), "utf8");
const statusLabels = {
  recorded: "Recorded",
  ready: "Ready",
  waiting: "Waiting",
  decision: "Ready to decide",
  deferred: "Later",
};
const roadmaps = await Promise.all(["surveys", "screen-time-analysis"].map(async id => {
  const roadmap = JSON.parse(await read(id + ".json"));
  assert.equal(roadmap.id, id);
  assert.match(roadmap.reviewed, /^\d{4}-\d{2}-\d{2}$/);
  assert(roadmap.pilotCheck, "Missing pilot acceptance rule for " + id);
  const sections = new Set(["main", "decisions", "evidence"]);
  const earlier = new Map();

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
    assert(stage.items.length && stage.owner && stage.goal && stage.done, "Incomplete stage " + stage.id);
    sections.add(stage.id);
    for (const item of stage.items) {
      assert.match(item.id, /^[A-Z]+[0-9]{2}$/);
      assert(!earlier.has(item.id), "Duplicate work item " + item.id);
      assert(["recorded", "planned", "decision", "deferred"].includes(item.state), item.id);
      assert(item.title && item.summary && item.check && item.sources.length, "Incomplete work item " + item.id);
      assert(item.after.every(dependency => earlier.has(dependency)), "Dependency must precede " + item.id);
      assert(item.sources.every(source => Object.hasOwn(roadmap.sources, source)), "Missing source for " + item.id);
      const dependencies = item.after.map(id => earlier.get(id));
      assert(item.condition || dependencies.every(other => !other.condition), "Core work depends on a conditional step at " + item.id);
      if (item.state === "planned" || item.state === "decision") {
        const ready = dependencies.every(other => other.state === "recorded");
        item.status = ready ? (item.state === "decision" ? "decision" : "ready") : "waiting";
      } else {
        item.status = item.state;
      }
      earlier.set(item.id, item);
    }
  }
  for (const decision of roadmap.decisions) {
    assert(earlier.has(decision.before), "Missing decision target " + decision.before);
  }
  const next = [...earlier.values()].find(item => !item.condition && ["ready", "decision"].includes(item.status));
  roadmap.nextId = next?.id ?? null;
  return roadmap;
}));

function markdownPlan(roadmap) {
  const steps = roadmap.stages.flatMap(stage => stage.items);
  const next = steps.find(item => item.id === roadmap.nextId);
  const lines = [
    "# " + roadmap.title + " plan", "", roadmap.goal, "",
    "**Source review** · " + roadmap.reviewed, "", roadmap.baseline, "",
    "## First step", "", next ? "**" + next.id + " · " + next.title + ".** " + next.summary : "Review the remaining conditional and later work.", "",
    "## Pilot acceptance", "", roadmap.pilotCheck, "",
    ...roadmap.principles.map(rule => "- " + rule), "",
  ];
  for (const [index, stage] of roadmap.stages.entries()) {
    lines.push("## " + (index + 1) + ". " + stage.title, "", stage.goal, "",
      "**Suggested lead** · " + stage.owner, "");
    for (const item of stage.items) {
      const sources = item.sources.map(id => "[" + roadmap.sources[id].title + "][" + id + "]");
      const status = statusLabels[item.status];
      lines.push("- **" + item.id + " · " + item.title + "** · " + status +
        (item.condition ? ". " + item.condition : ""), "", "  " + item.summary, "",
        "  - **" + (item.state === "recorded" ? "Evidence" : "Check") + "** · " + item.check);
      if (item.after.length) lines.push("  - **After** · " + item.after.join(", "));
      lines.push("  - " + sources.join(" · "));
    }
    lines.push("", "**Stage complete when** · " + stage.done, "");
  }
  lines.push("## Decisions", "");
  for (const decision of roadmap.decisions) {
    lines.push("- **" + decision.title + "** " + decision.recommendation + " Decide before " + decision.before + ".");
  }
  lines.push("");
  for (const [id, source] of Object.entries(roadmap.sources)) {
    lines.push("[" + id + "]: " + (source.url || "../../" + encodeURI(source.path)));
  }
  return lines.join("\n") + "\n";
}

const [template, styles, script] = await Promise.all(
  ["template.html", "roadmaps.css", "roadmaps.js"].map(read),
);
const data = JSON.stringify({ roadmaps, statusLabels }).replaceAll("<", "\\u003c");
const guide = template
  .replace("/* ROADMAP_STYLES */", () => styles)
  .replace("/* ROADMAP_DATA */", () => data)
  .replace("/* ROADMAP_SCRIPT */", () => script);

const outputs = roadmaps.map(roadmap => [roadmap.id + ".md", markdownPlan(roadmap)]);
outputs.push(["guide.html", guide]);
const checking = process.argv.includes("--check");
for (const [name, content] of outputs) {
  if (checking) {
    assert(await read(name) === content, "Run node tools/trr-roadmaps/build.mjs to update " + name);
    continue;
  }
  const candidate = file(name + "." + randomUUID() + ".tmp");
  try {
    await writeFile(candidate, content);
    await rename(candidate, file(name));
  } catch (error) {
    await rm(candidate, { force: true });
    throw error;
  }
}
console.log(checking ? "Verified both Markdown plans, the guide, source paths and dependencies." : "Built both Markdown plans and guide.html.");
