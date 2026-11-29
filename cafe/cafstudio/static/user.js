/* User (stakeholder) review view: point at an area, comment, approve. */
"use strict";

const $ = (id) => document.getElementById(id);
let S = null, area = null;
const img = $("mainimg");
const selector = new AreaSelector($("stage"), img, $("overlay"), (r) => { area = r; });
selector.setEnabled(true);

function render() {
  if (img.dataset.vid !== S.current) { img.src = imgUrl(S.current); img.dataset.vid = S.current; }
  const ul = $("feedback"); ul.replaceChildren();
  const mine = S.feedback.filter(f => f.author === "user");
  if (!mine.length) ul.append(el("li", {class: "muted"}, "Nothing sent yet."));
  for (const f of mine) ul.append(el("li", {class: `fb ${f.kind} ${f.status}`},
    el("span", {class: "pill " + f.kind}, f.kind), " ", f.comment,
    el("small", {class: "muted"}, f.status === "done" ? " · handled" : " · waiting")));
  const box = $("history"); box.replaceChildren();
  const seen = new Set();
  for (const vid of S.timeline) {
    if (seen.has(vid)) continue; seen.add(vid);
    box.append(el("figure", {class: "thumb" + (vid === S.current ? " current" : "")},
      el("img", {src: imgUrl(vid), alt: ""})));
  }
  $("approved").hidden = !S.approved;
  $("approve").disabled = S.approved;
}

async function send() {
  const comment = $("comment").value.trim();
  if (!comment && !area) { $("status").textContent = "Point at an area or write a comment."; return; }
  const kind = document.querySelector("input[name=kind]:checked").value;
  try {
    await api("/feedback", {author: "user", kind, comment, box: area});
    $("comment").value = ""; selector.clear(); $("status").textContent = "Sent.";
    S = await api(""); render();
  } catch (e) { $("status").textContent = e.message; }
}

$("send").addEventListener("click", send);
$("approve").addEventListener("click", async () => { S = await api("/approve", {who: "user"}); render(); });

(async () => { S = await api(""); render();
  setInterval(async () => { try { S = await api(""); render(); } catch (e) { /* offline */ } }, 4000); })();
