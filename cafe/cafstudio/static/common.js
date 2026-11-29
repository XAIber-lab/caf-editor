/* Shared helpers: API calls, element creation, area selection on the stage. */
"use strict";

const BOOT = JSON.parse(document.getElementById("boot").textContent);
const PID = BOOT.pid;

async function api(path, body) {
  const opt = body === undefined ? {} : {
    method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)};
  const res = await fetch(`/api/p/${PID}${path}`, opt);
  const data = await res.json().catch(() => ({error: `HTTP ${res.status}`}));
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

function logEvent(type, data) {
  fetch(`/api/p/${PID}/event`, {method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({type, data: data || {}})}).catch(() => {});
}

function el(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (k === "class") e.className = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (v !== null && v !== undefined && v !== false) e.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat()) {
    if (kid === null || kid === undefined || kid === false) continue;
    e.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
  return e;
}

const imgUrl = (vid) => `/img/${PID}/${vid}.png`;

/* Rectangle selection over an <img>, in normalized coordinates (0..1).
   Also draws read-only boxes (e.g. feedback areas). */
class AreaSelector {
  constructor(stage, img, canvas, onChange) {
    Object.assign(this, {stage, img, canvas, onChange});
    this.enabled = false; this.rect = null; this.boxes = []; this.drag = null;
    const pos = (ev) => {
      const r = this.canvas.getBoundingClientRect();
      const p = ev.touches ? ev.touches[0] : ev;
      return {x: Math.min(1, Math.max(0, (p.clientX - r.left) / r.width)),
              y: Math.min(1, Math.max(0, (p.clientY - r.top) / r.height))};
    };
    const down = (ev) => { if (!this.enabled) return; ev.preventDefault();
      this.drag = pos(ev); this.rect = null; this.draw(); };
    const move = (ev) => { if (!this.drag) return; ev.preventDefault(); const p = pos(ev);
      this.rect = {x: Math.min(p.x, this.drag.x), y: Math.min(p.y, this.drag.y),
                   w: Math.abs(p.x - this.drag.x), h: Math.abs(p.y - this.drag.y)};
      this.draw(); };
    const up = () => { if (!this.drag) return; this.drag = null;
      if (this.rect && (this.rect.w < 0.01 || this.rect.h < 0.01)) this.rect = null;
      this.draw(); this.onChange && this.onChange(this.rect); };
    canvas.addEventListener("mousedown", down); canvas.addEventListener("touchstart", down);
    window.addEventListener("mousemove", move); window.addEventListener("touchmove", move, {passive: false});
    window.addEventListener("mouseup", up); window.addEventListener("touchend", up);
    new ResizeObserver(() => this.draw()).observe(img);
    img.addEventListener("load", () => this.draw());
  }
  setEnabled(on) { this.enabled = on; this.canvas.classList.toggle("active", on); }
  clear() { this.rect = null; this.draw(); this.onChange && this.onChange(null); }
  setBoxes(boxes) { this.boxes = boxes || []; this.draw(); }
  draw() {
    const c = this.canvas, w = this.img.clientWidth, h = this.img.clientHeight;
    c.width = w; c.height = h; c.style.width = w + "px"; c.style.height = h + "px";
    const g = c.getContext("2d"); g.clearRect(0, 0, w, h);
    for (const b of this.boxes) {
      g.strokeStyle = b.color || "#8E24AA"; g.lineWidth = 2; g.setLineDash([6, 4]);
      g.strokeRect(b.x * w, b.y * h, b.w * w, b.h * h);
      if (b.label) { g.setLineDash([]); g.fillStyle = b.color || "#8E24AA";
        g.font = "12px system-ui"; g.fillText(b.label, b.x * w + 4, b.y * h + 14); }
    }
    if (this.rect) {
      const r = this.rect; g.setLineDash([]);
      g.fillStyle = "rgba(30,136,229,0.12)"; g.fillRect(r.x * w, r.y * h, r.w * w, r.h * h);
      g.strokeStyle = "#1E88E5"; g.lineWidth = 2; g.strokeRect(r.x * w, r.y * h, r.w * w, r.h * h);
    }
  }
  /* OpenAI mask convention: transparent pixels = editable area. */
  maskDataUrl() {
    if (!this.rect || !this.img.naturalWidth) return null;
    const W = this.img.naturalWidth, H = this.img.naturalHeight, r = this.rect;
    const c = document.createElement("canvas"); c.width = W; c.height = H;
    const g = c.getContext("2d"); g.fillStyle = "#fff"; g.fillRect(0, 0, W, H);
    g.clearRect(Math.round(r.x * W), Math.round(r.y * H), Math.round(r.w * W), Math.round(r.h * H));
    return c.toDataURL("image/png");
  }
}
