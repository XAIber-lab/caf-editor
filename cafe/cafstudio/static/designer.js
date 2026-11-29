/* Designer workspace. */
"use strict";

const CAF = BOOT.condition === "caf";
const FAMILY_LABEL = Object.fromEntries((BOOT.families || []).map(f => [f[0], f[1]]));
const $ = (id) => document.getElementById(id);

let S = null;               // public state from the server
let selected = null;        // vid of the variant shown in the viewer
let targets = new Set();    // element ids chosen as targets
let area = null;            // normalized rectangle, or null
let busy = false;

const img = $("mainimg");
const selector = new AreaSelector($("stage"), img, $("overlay"), (r) => {
  area = r; $("cleararea").hidden = !r; refreshPreview();
  logEvent("area", {set: !!r});
});

/* ------------------------------------------------------------ helpers --- */
function rulesOn() {
  return [...document.querySelectorAll(".rule-toggle")].filter(c => c.checked).map(c => c.value);
}
function setStatus(text, cls) { const s = $("status"); s.textContent = text || ""; s.className = cls || "muted"; }
function setBusy(on, text) {
  busy = on; document.body.classList.toggle("busy", on);
  for (const b of document.querySelectorAll("button")) if (!b.dataset.keep) b.disabled = on;
  if (on) setStatus(text);
}
function debounce(fn, ms) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; }
function flagged(v) {
  const f = (v.checks || {}).flags || {};
  return Object.keys(f).filter(k => f[k].flag);
}

/* ------------------------------------------------------------- render --- */
function renderElements() {
  $("charttype").textContent = S.chart_type ? `· ${S.chart_type}` : "";
  // The panel follows the canvas: after an accepted edit the server parses the mockup
  // again, so an element that lost its colour or left the chart says so here too.
  const sync = S.elements_sync || {};
  const added = new Set(sync.added || []), changed = new Set(sync.changed || []);
  const ul = $("elements"); ul.replaceChildren();
  if (!S.elements.length) { ul.append(el("li", {class: "muted"}, "No elements recognised.")); return; }
  for (const e of S.elements) {
    const color = (e.attributes || {}).color;
    const mark = added.has(e.id) ? "added" : (changed.has(e.id) ? "changed" : "");
    ul.append(el("li", {class: `element ${mark}` + (targets.has(e.id) ? " on" : ""),
      title: e.position || "", onclick: () => toggleTarget(e.id)},
      color ? el("span", {class: "swatch", style: `background:${color}`}) : null,
      el("code", {}, e.id), " ", e.label || e.type, el("small", {class: "muted"}, ` ${e.type}`),
      mark ? el("small", {class: "tag"}, mark) : null));
  }
  for (const r of (sync.removed || [])) {
    ul.append(el("li", {class: "element gone", title: "no longer in the mockup"},
      el("code", {}, r.id), " ", r.label || "", el("small", {class: "tag"}, "removed")));
  }
}

function syncSummary() {
  const s = S.elements_sync; if (!s) return "";
  const bits = [];
  if (s.removed && s.removed.length) bits.push(`${s.removed.length} removed`);
  if (s.changed && s.changed.length) bits.push(`${s.changed.length} changed`);
  if (s.added && s.added.length) bits.push(`${s.added.length} new`);
  return bits.length ? ` Elements: ${bits.join(", ")}.` : "";
}

function renderTargets() {
  const box = $("targets"); box.replaceChildren();
  for (const id of targets) {
    const e = S.elements.find(x => x.id === id);
    box.append(el("span", {class: "chip"}, `${id} ${e ? (e.label || e.type) : ""}`,
      el("button", {class: "x", title: "remove", onclick: () => toggleTarget(id)}, "×")));
  }
  if (area) box.append(el("span", {class: "chip area"}, "selected area"));
}

function renderFeedback() {
  const ul = $("feedback"); ul.replaceChildren();
  const open = S.feedback.filter(f => f.status === "open");
  if (!S.feedback.length) ul.append(el("li", {class: "muted"}, "No feedback yet."));
  for (const f of S.feedback) {
    ul.append(el("li", {class: `fb ${f.kind} ${f.status}`},
      el("p", {class: "who"}, "User says"),
      el("span", {class: "pill " + f.kind}, f.kind), " ", f.comment || el("i", {}, "(no comment)"),
      el("div", {class: "row"},
        f.status === "open" ? el("button", {class: "btn small", onclick: () => useFeedback(f)}, "Use") : null,
        f.status === "open" ? el("button", {class: "btn small ghost", onclick: () => doneFeedback(f)}, "Done")
                            : el("small", {class: "muted"}, "done"))));
  }
  selector.setBoxes(open.filter(f => f.box && f.vid === S.current)
    .map(f => ({...f.box, color: f.kind === "keep" ? "#43A047" : "#8E24AA", label: f.kind})));
}

function renderHistory() {
  const box = $("history"); box.replaceChildren();
  const seen = new Set();
  S.timeline.forEach((vid, i) => {
    if (seen.has(vid) && vid !== S.current) return;
    seen.add(vid);
    const v = S.versions[vid];
    box.append(el("figure", {class: "thumb" + (vid === S.current ? " current" : ""),
      title: v.request || "original", onclick: () => doRevert(vid)},
      el("img", {src: imgUrl(vid), alt: ""}),
      el("figcaption", {}, i === 0 ? "original" : (v.kind === "fix" ? `fix ${v.fix.rule}` : `edit ${i}`)),
      el("figcaption", {class: "req"}, i === 0 ? "uploaded mockup" : (v.request || ""))));
  });
}

function renderVariants() {
  const box = $("variants"); box.replaceChildren();
  const counter = $("variantcount");
  if (counter) counter.textContent = S.variants.length || "";
  if (!S.variants.length) { box.append(el("p", {class: "muted"}, "Generated variants appear here.")); return; }
  for (const vid of S.variants) {
    const v = S.versions[vid];
    const fl = CAF ? flagged(v) : [];
    const acc = CAF && v.checks ? v.checks.accuracy : null;
    box.append(el("article", {class: "variant" + (vid === selected ? " sel" : "")},
      el("img", {src: imgUrl(vid), alt: "", onclick: () => select(vid)}),
      el("div", {class: "meta"},
        v.kind === "fix" ? el("span", {class: "pill fix"}, `fix · ${v.fix.rule}`) : null,
        CAF && v.closest ? el("span", {class: "pill ok", title: "VVC-002: least change outside the target"}, "closest to original") : null,
        acc ? el("span", {class: `pill acc a${acc}`, title: "estimated accuracy (1-4)"}, `${acc}/4`) : null,
        ...fl.map(c => el("span", {class: "pill bad", title: v.checks.flags[c].evidence}, FAMILY_LABEL[c] || c))),
      el("div", {class: "row"},
        el("button", {class: "btn small", onclick: () => select(vid)}, "View"),
        CAF && v.proposals && v.proposals.length ?
          el("button", {class: "btn small", onclick: () => { select(vid); openPanel("fix"); }},
            `Fix (${v.proposals.length})`) : null,
        el("span", {class: "spacer"}),
        el("button", {class: "primary small", onclick: () => doAccept(vid)}, "Accept"))));
  }
}

function renderViewer() {
  const vid = selected || S.current;
  img.src = imgUrl(vid);
  $("viewlabel").textContent = selected ? "Variant (not accepted yet)" : "Current version";
  $("holdbefore").hidden = !selected;
  if (CAF) renderFixPanel();
}

function renderFixPanel() {
  const body = $("fixbody"); body.replaceChildren();
  const v = selected && S.versions[selected];
  const count = (vid) => ((S.versions[vid] || {}).proposals || []).length;
  let total = 0;
  for (const vid of S.variants) total += count(vid);
  // The badge counts what the panel lists: the selected variant, or every pending variant
  // when none is selected. Summing them all while the body showed one made 2 mean 1.
  const own = v ? count(selected) : total;
  $("fixcount").textContent = own ? own : "";
  if (!v) { body.append(el("p", {class: "muted"}, "Select a variant on the right.")); return; }
  const fl = flagged(v);
  if (!fl.length) { body.append(el("p", {class: "ok"}, "No problem detected in this variant.")); }
  for (const c of fl) {
    const f = v.checks.flags[c];
    body.append(el("div", {class: "problem"},
      el("strong", {}, FAMILY_LABEL[c] || c), " ",
      el("small", {class: "muted"}, `(${f.source}) ${f.evidence || ""}`)));
    for (const p of v.proposals.filter(p => p.family === c)) {
      body.append(el("div", {class: "proposal"},
        el("code", {}, p.rule), " ", p.label,
        p.kind === "local" ? el("small", {class: "muted"}, " · local, no model call") : null,
        el("span", {class: "spacer"}),
        el("button", {class: "btn small", title: p.prompt, onclick: () => doFix(selected, p)}, "Apply")));
    }
  }
  if (v.checks && v.checks.lost_text && v.checks.lost_text.length)
    body.append(el("p", {class: "muted"}, "Text missing after the edit: " + v.checks.lost_text.join(", ")));
  const elsewhere = total - own;
  if (elsewhere)
    body.append(el("p", {class: "muted"},
      `${elsewhere} other fix${elsewhere > 1 ? "es" : ""} on the variants not selected.`));
}

function render() {
  if (selected && !S.variants.includes(selected)) selected = null;
  for (const id of [...targets]) if (!S.elements.some(e => e.id === id)) targets.delete(id);
  renderElements(); renderTargets(); renderFeedback(); renderHistory(); renderVariants(); renderViewer();
}

/* ------------------------------------------------------------ actions --- */
function toggleTarget(id) {
  targets.has(id) ? targets.delete(id) : targets.add(id);
  logEvent("target", {id, on: targets.has(id)});
  renderElements(); renderTargets(); refreshPreview();
}

function select(vid) { selected = vid; logEvent("view_variant", {vid}); render(); }

async function generate() {
  const request = $("req").value.trim();
  if (!request) { setStatus("Write a request first.", "bad"); return; }
  setBusy(true, "Generating…");
  try {
    const out = await api("/generate", {request, targets: [...targets], rules: CAF ? rulesOn() : null,
      n: +$("nvar").value, mask: selector.maskDataUrl()});
    S = out.state; selected = out.vids[0]; render();
    setStatus(`${out.vids.length} variant(s) ready.`, "ok");
  } catch (e) { setStatus(e.message, "bad"); }
  finally { setBusy(false); }
}

async function doFix(vid, p) {
  setBusy(true, `Applying ${p.rule}…`);
  try {
    const out = await api("/fix", {vid, proposal: p.id});
    S = out.state; selected = out.vid; render(); setStatus("Fix applied: new variant.", "ok");
  } catch (e) { setStatus(e.message, "bad"); }
  finally { setBusy(false); }
}

async function doAccept(vid) {
  // Accepting also reparses the mockup, so it is no longer instant: the buttons go down
  // for the wait, or a second click accepts twice.
  setBusy(true, "Accepting…");
  try { S = await api("/accept", {vid}); selected = null; selector.clear(); render();
        setStatus("Accepted." + syncSummary(), "ok"); }
  catch (e) { setStatus(e.message, "bad"); }
  finally { setBusy(false); }
}

async function doRevert(vid) {
  if (vid === S.current) return;
  if (!confirm("Go back to this version? Pending variants stay available in the log.")) return;
  try { S = await api("/revert", {vid}); selected = null; render(); setStatus("Reverted.", "ok"); }
  catch (e) { setStatus(e.message, "bad"); }
}

function useFeedback(f) {
  $("req").value = f.comment || "";
  if (f.box) { selector.rect = {...f.box}; area = selector.rect; selector.draw(); $("cleararea").hidden = false; }
  logEvent("use_feedback", {fid: f.id}); refreshLint(); refreshPreview(); renderTargets();
}

async function doneFeedback(f) {
  try { await api(`/feedback/${f.id}`, {status: "done"}); await reload(); }
  catch (e) { setStatus(e.message, "bad"); }
}

async function reload() { S = await api(""); render(); }

/* ---------------------------------------------------- CAF: lint/preview --- */
function renderWarnings(ws) {
  for (const id of ["avoidlist", "inlinewarn"]) {
    const ul = $(id); if (!ul) continue; ul.replaceChildren();
    for (const w of ws) ul.append(el("li", {class: "warn"},
      el("code", {}, w.rule), " ", w.message, el("small", {class: "muted"}, ` Try: ${w.suggestion}.`)));
  }
  const n = $("avoidcount"); if (n) n.textContent = ws.length ? ws.length : "";
}

const refreshLint = debounce(async () => {
  if (!CAF) return;
  const request = $("req").value;
  if (!request.trim()) { renderWarnings([]); return; }
  try { renderWarnings((await api("/lint", {request})).warnings); } catch (e) { /* ignore */ }
}, 450);

const refreshPreview = debounce(async () => {
  if (!CAF) return;
  try {
    const p = await api("/preview", {request: $("req").value, targets: [...targets],
      rules: rulesOn(), mask: !!area});
    // The thesis mockup shows the added constraints as a numbered list under the
    // request, so the designer reads the prompt as instructions and not as a blob.
    $("enriched").replaceChildren(el("span", {class: "base"}, p.base || ""),
      p.clauses.length ? el("span", {class: "label"}, "\n\nCONTROL INSTRUCTIONS\n") : "",
      ...p.clauses.map((c, i) => el("span", {class: "clause", title: c.name},
        `${i + 1}. [${c.rule}] ${c.text}\n`)));
    $("clausecount").textContent = p.clauses.length ? `· ${p.clauses.length} CAF constraints` : "";
  } catch (e) { /* ignore */ }
}, 450);

function openPanel(name) {
  for (const p of ["control", "avoid", "fix"]) {
    const panel = $(`panel-${p}`); if (!panel) continue;
    const open = p === name ? panel.hidden : false;
    panel.hidden = !open;
    document.querySelector(`.caf.${p}`).classList.toggle("on", open);
  }
  logEvent("panel", {name});
}

/* --------------------------------------------------------------- wiring --- */
$("generate").addEventListener("click", generate);
$("req").addEventListener("input", () => { refreshLint(); refreshPreview(); });
$("req").addEventListener("keydown", (ev) => { if (ev.key === "Enter" && (ev.ctrlKey || ev.metaKey)) generate(); });
$("selectarea").addEventListener("click", () => {
  const on = !selector.enabled; selector.setEnabled(on);
  $("selectarea").classList.toggle("on", on);
  $("selectarea").textContent = on ? "Drawing… (drag)" : "Select area";
});
$("cleararea").addEventListener("click", () => { selector.clear(); });
const hold = $("holdbefore");
const showBefore = (on) => { img.src = imgUrl(on ? S.current : (selected || S.current)); };
hold.addEventListener("mousedown", () => showBefore(true));
hold.addEventListener("mouseup", () => showBefore(false));
hold.addEventListener("mouseleave", () => showBefore(false));
for (const b of document.querySelectorAll(".caf-toolbar button")) {
  b.addEventListener("click", () => openPanel(b.dataset.panel));
}
for (const c of document.querySelectorAll(".rule-toggle")) {
  c.addEventListener("change", () => { logEvent("rule", {rule: c.value, on: c.checked}); refreshPreview(); });
}
$("export").addEventListener("click", () => logEvent("export_click"));

reload().then(() => setInterval(async () => {
  if (busy) return;
  try {
    const fresh = await api("");
    if (JSON.stringify(fresh.feedback) !== JSON.stringify(S.feedback) || fresh.approved !== S.approved) {
      S.feedback = fresh.feedback; S.approved = fresh.approved; renderFeedback();
      if (fresh.approved) setStatus("The user approved the current version.", "ok");
    }
  } catch (e) { /* offline */ }
}, 5000));
