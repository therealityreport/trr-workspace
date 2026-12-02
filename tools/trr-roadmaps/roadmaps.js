const { roadmaps, statusLabels } = JSON.parse(document.getElementById("roadmap-data").textContent);
const main = document.getElementById("main");
const roadmapsById = new Map(roadmaps.map(roadmap => [roadmap.id, roadmap]));
const filters = { all: "All work", open: "Open", recorded: "Recorded", deferred: "Later" };
const entities = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const html = value => String(value).replace(/[&<>"']/g, character => entities[character]);
const href = (roadmap, target = "") => "#" + roadmap.id + (target ? "/" + target : "");
let activeRoadmap;
let items;
let filter = "all";

const date = document.getElementById("review-date");
const dateFormat = new Intl.DateTimeFormat("en", {
  dateStyle: "medium",
  timeZone: "UTC",
});

function visibleItem(item) {
  if (filter === "all") return true;
  if (filter === "open") return item.state === "planned" || item.state === "decision";
  return item.state === filter;
}

function itemLink(id) {
  return `<a href="${href(activeRoadmap, id)}">${html(id)} · ${html(items.get(id).title)}</a>`;
}

function record(item) {
  const status = item.status;
  const dependencies = item.after.length
    ? `<p class="links"><strong>After</strong> ${item.after.map(itemLink).join(", ")}</p>`
    : "";
  const sourceLinks = item.sources.map(id => {
    const source = activeRoadmap.sources[id];
    return `<a href="${href(activeRoadmap, "source-" + id)}">${html(source.title)}</a>`;
  }).join(", ");
  const resultLabel = item.state === "recorded" ? "Evidence" : "Done when";

  return `<li>
    <details class="record" id="${html(item.id)}" tabindex="-1">
      <summary>
        <span class="record-id">${html(item.id)}</span>
        <span class="record-title">${html(item.title)}${item.condition ? `<small>${html(item.condition)}</small>` : ""}</span>
        <span class="status ${status}">${statusLabels[status]}</span>
      </summary>
      <div class="record-body">
        <p>${html(item.summary)}</p>
        <p><strong>${resultLabel}</strong> ${html(item.check)}</p>
        ${dependencies}
        <p class="links"><strong>Sources</strong> ${sourceLinks}</p>
      </div>
    </details>
  </li>`;
}

function renderOrder() {
  for (const button of document.querySelectorAll("[data-filter]")) {
    button.setAttribute("aria-pressed", String(button.dataset.filter === filter));
  }
  const visibleCount = [...items.values()].filter(visibleItem).length;
  const recordedCount = [...items.values()].filter(item => item.state === "recorded").length;
  document.getElementById("filter-count").textContent =
    `${visibleCount} of ${items.size} items · ${recordedCount} recorded`;
  const stages = activeRoadmap.stages.map((stage, index) => {
    const visible = stage.items.filter(visibleItem);
    if (!visible.length) return "";
    return `<li class="stage" id="${html(stage.id)}" tabindex="-1">
      <div class="stage-header">
        <span class="stage-number" aria-label="Stage ${index + 1}">${String(index + 1).padStart(2, "0")}</span>
        <div>
          <p class="stage-when">${html(stage.when)}</p>
          <h3>${html(stage.title)}</h3>
          <p class="stage-goal">${html(stage.goal)}</p>
          <p class="stage-owner">Suggested lead · ${html(stage.owner)}</p>
        </div>
      </div>
      <ol class="stage-work" aria-label="${html(stage.title)}">${visible.map(record).join("")}</ol>
      <p class="stage-exit"><strong>Done when</strong> ${html(stage.done)}</p>
    </li>`;
  }).join("");
  document.getElementById("stages").innerHTML = stages || '<li class="empty">No work in this view. Choose another filter.</li>';
}

function renderNavigation(roadmap) {
  document.getElementById("workstreams").innerHTML = roadmaps.map(item => {
    const current = item === roadmap ? ' aria-current="page"' : "";
    return `<a class="workstream" href="${href(item)}"${current}><span aria-hidden="true" class="workstream-mark ${item.id}"></span>${html(item.title)}</a>`;
  }).join("");
  const sections = roadmap.stages.map(stage => [stage.id, stage.short]);
  sections.push(["decisions", "Decisions needed"], ["evidence", "Evidence and order rules"]);
  document.getElementById("section-links").innerHTML = sections.map(([id, title]) =>
    `<a href="${href(roadmap, id)}">${html(title)}</a>`
  ).join("");
}

function sources(roadmap) {
  return Object.entries(roadmap.sources).map(([id, source]) => {
    const url = location.protocol === "file:" ? "../../" + source.path : source.url;
    const title = url
      ? `<a href="${html(url)}" target="_blank" rel="noopener noreferrer">${html(source.title)}</a>`
      : `<strong>${html(source.title)}</strong>`;
    return `<li id="source-${html(id)}" tabindex="-1">
      ${title}
      <p class="source-note">${html(source.note)}</p>
      <p class="source-path">${html(source.path)}</p>
    </li>`;
  }).join("");
}

function renderRoadmap(roadmap) {
  activeRoadmap = roadmap;
  filter = "all";
  items = new Map(roadmap.stages.flatMap(stage => stage.items.map(item => [item.id, item])));
  document.body.dataset.roadmap = roadmap.id;
  document.title = roadmap.title + " · TRR Roadmaps";
  document.querySelector(".skip").setAttribute("href", href(roadmap, "main"));
  date.dateTime = roadmap.reviewed;
  date.textContent = dateFormat.format(new Date(roadmap.reviewed));
  renderNavigation(roadmap);

  const next = items.get(roadmap.nextId);
  const nextCard = next ? `<section class="next" aria-labelledby="next-label">
    <div>
      <h2 id="next-label">Do next</h2>
      <h3>${html(next.title)}</h3>
      <p>${html(next.summary)}</p>
    </div>
    <a href="${href(roadmap, next.id)}">Open ${html(next.id)} <span aria-hidden="true">↓</span></a>
  </section>` : "";
  const filterButtons = Object.entries(filters).map(([key, label]) =>
    `<button type="button" data-filter="${key}" aria-controls="stages">${label}</button>`
  ).join("");
  const decisions = roadmap.decisions.map(decision =>
    `<li><strong>${html(decision.title)}</strong><p>${html(decision.recommendation)}</p>
      <a href="${href(roadmap, decision.before)}">Before ${html(decision.before)} · ${html(items.get(decision.before).title)}</a></li>`
  ).join("");

  main.innerHTML = `<section class="hero" aria-labelledby="roadmap-title">
    <div>
      <h1 id="roadmap-title">${html(roadmap.title)}</h1>
      <p class="lead">${html(roadmap.goal)}</p>
      <a class="plan-link" href="./${html(roadmap.id)}.md" download>Download Markdown plan</a>
    </div>
    <div class="hero-status">
      <h2>Current evidence</h2>
      <p>${html(roadmap.baseline)}</p>
    </div>
  </section>
  ${nextCard}
  <section class="order" aria-labelledby="order-heading">
    <div class="section-heading">
      <h2 id="order-heading">Recommended order</h2>
      <div class="filters" role="group" aria-label="Filter work by status">${filterButtons}</div>
    </div>
    <p id="filter-count" class="filter-count" aria-live="polite"></p>
    <ol class="stages" id="stages" aria-label="Stages in order"></ol>
  </section>
  <section id="decisions" class="support" aria-labelledby="decisions-heading" tabindex="-1">
    <h2 id="decisions-heading">Decisions needed</h2>
    <ul class="decision-list">${decisions}</ul>
  </section>
  <section id="evidence" class="support" aria-labelledby="evidence-heading" tabindex="-1">
    <h2 id="evidence-heading">Evidence and order rules</h2>
    <p class="pilot-check"><strong>Pilot acceptance</strong> ${html(roadmap.pilotCheck)}</p>
    <ul class="principles">${roadmap.principles.map(principle => `<li>${html(principle)}</li>`).join("")}</ul>
    <details class="sources">
      <summary>Source records (${Object.keys(roadmap.sources).length})</summary>
      <ul>${sources(roadmap)}</ul>
    </details>
  </section>`;
  renderOrder();
}

function navigate() {
  const [roadmapId, target] = location.hash.slice(1).split("/");
  if (roadmapId === "main") return;
  const roadmap = roadmapsById.get(roadmapId) || roadmaps[0];
  const switched = roadmap !== activeRoadmap;
  if (switched) renderRoadmap(roadmap);
  if (!target) {
    window.scrollTo(0, 0);
    if (switched) main.focus({ preventScroll: true });
    return;
  }
  let element = document.getElementById(target);
  if (!element && filter !== "all") {
    filter = "all";
    renderOrder();
    element = document.getElementById(target);
  }
  if (!element) return;
  const details = element.closest("details");
  if (details) details.open = true;
  element.scrollIntoView({ block: "start" });
  element.focus({ preventScroll: true });
}

main.addEventListener("click", event => {
  const button = event.target.closest("[data-filter]");
  if (!button || filter === button.dataset.filter) return;
  filter = button.dataset.filter;
  renderOrder();
});
document.addEventListener("click", event => {
  const link = event.target.closest('a[href^="#"]');
  if (link?.hash === location.hash && link.hash !== "#main") navigate();
});
window.addEventListener("hashchange", navigate);
renderRoadmap(roadmapsById.get(location.hash.slice(1).split("/")[0]) || roadmaps[0]);
navigate();
