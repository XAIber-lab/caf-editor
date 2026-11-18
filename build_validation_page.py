# build_validation_page.py
# Genera fewshot_pack/validate_takes.html: paginetta LOCALE (nessun server) per la
# validazione a vista dei take del few-shot pack (CHECKLIST 2c).
#
# Per ogni candidato (8 famiglie x BAD/GOOD + alternativa GOOD per LEG) mostra
# BEFORE + tutti i take di entrambe le shot; l'utente seleziona il take, annota,
# e scarica le scelte come JSON (fewshot_selections.json) da ricommittare.
# Le selezioni sopravvivono al reload via localStorage.
#
# Rigenerabile: sovrascrive l'HTML, non tocca le selezioni salvate nel browser.

import csv
import html
import json
import os
from collections import defaultdict

ROOT = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.join(ROOT, "fewshot_pack")
MANIFEST = os.path.join(ROOT, "gemini_manifest.csv")
OUT = os.path.join(PACK, "validate_takes.html")

# Candidato extra: alternativa GOOD per LEG (contraddizione nel workbook - vedi README)
EXTRA = [{"family": "LEG", "family_name": "Legend Errors", "role": "GOOD-ALT",
          "image_id": "line_chart_1", "operation": "Generate", "acc_mean": "3.5",
          "subtypes_hit": "", "summary": "Alternativa GOOD per LEG: il summary di "
          "line_chart_3 Generate dice 'legend was not updated' nonostante la matrice "
          "errori lo dia pulito. Se a vista la legenda manca, usare questo."}]


def rel(p):
    """path del manifest (relativo ad 'AI evaluation manual', backslash) -> URL
    relativo a fewshot_pack/."""
    return "../AI evaluation manual/" + p.replace("\\", "/")


def main():
    takes = defaultdict(list)   # (image_id, operation) -> [righe manifest]
    before = {}
    with open(MANIFEST, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            key = (r["image_id"], r["operation"])
            takes[key].append(r)
            if r["before_path"]:
                before[key] = r["before_path"]

    cands = []
    with open(os.path.join(PACK, "candidates_by_family.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["image_id"] and r["image_id"] != "NESSUN CANDIDATO":
                cands.append(r)
    cands.extend(EXTRA)

    cards = []
    for c in cands:
        key = (c["image_id"], c["operation"])
        cid = f'{c["family"]}_{c["role"]}'
        tks = sorted(takes.get(key, []), key=lambda r: (r["shot"], r["take"]))
        imgs = "".join(
            f'<figure><img loading="lazy" src="{html.escape(rel(t["after_path"]))}" '
            f'onclick="pick(\'{cid}\', this)" data-path="{html.escape(t["after_path"])}">'
            f'<figcaption>{html.escape(t["shot"])} · take {html.escape(t["take"])}'
            f'<br><code>{html.escape(os.path.basename(t["after_path"]))}</code></figcaption></figure>'
            for t in tks)
        bf = before.get(key)
        bimg = (f'<figure class="before"><img loading="lazy" src="{html.escape(rel(bf))}">'
                f'<figcaption>BEFORE · <code>{html.escape(os.path.basename(bf))}</code>'
                f'</figcaption></figure>') if bf else "<p>⚠ BEFORE mancante</p>"
        badge = {"BAD": "bad", "GOOD": "good", "GOOD-ALT": "alt"}[c["role"]]
        cards.append(f"""
<section class="card" id="{cid}">
  <h2><span class="badge {badge}">{c["role"]}</span> {c["family"]} — {html.escape(c["family_name"])}</h2>
  <p class="meta"><b>{c["image_id"]}</b> · {c["operation"]} · acc media {c["acc_mean"]}
     {('· subtype: <code>' + html.escape(c["subtypes_hit"]) + '</code>') if c.get("subtypes_hit") else ''}</p>
  <p class="summary">{html.escape(c.get("summary", ""))}</p>
  <div class="strip">{bimg}<div class="takes">{imgs}</div></div>
  <div class="controls">
    <span class="chosen" id="chosen_{cid}">nessun take scelto</span>
    <label><input type="checkbox" onchange="reject('{cid}', this.checked)" id="rej_{cid}"> scarta candidato</label>
    <input type="text" id="note_{cid}" placeholder="note…" oninput="note('{cid}', this.value)">
  </div>
</section>""")

    page = f"""<!doctype html><html lang="it"><head><meta charset="utf-8">
<title>Validazione take — few-shot pack</title>
<style>
 body{{font-family:system-ui,sans-serif;margin:0;background:#f4f4f6;color:#1a1a1a}}
 header{{position:sticky;top:0;background:#fff;border-bottom:1px solid #ddd;padding:.6rem 1rem;
        display:flex;gap:1rem;align-items:center;z-index:5}}
 h1{{font-size:1rem;margin:0;flex:1}}
 .card{{background:#fff;margin:1rem;padding:1rem;border-radius:8px;box-shadow:0 1px 3px #0002}}
 h2{{margin:.1rem 0 .3rem;font-size:1.05rem}}
 .badge{{padding:.1rem .5rem;border-radius:4px;color:#fff;font-size:.8rem;vertical-align:middle}}
 .badge.bad{{background:#c0392b}}.badge.good{{background:#27824f}}.badge.alt{{background:#b8860b}}
 .meta{{margin:.2rem 0;color:#444}} .summary{{margin:.2rem 0 .6rem;color:#555;font-style:italic}}
 .strip{{display:flex;gap:.8rem;align-items:flex-start}}
 .before{{flex:0 0 auto;border-right:2px solid #ccc;padding-right:.8rem}}
 .takes{{display:flex;gap:.6rem;overflow-x:auto;padding-bottom:.4rem}}
 figure{{margin:0;text-align:center;font-size:.72rem}}
 figure img{{width:190px;height:190px;object-fit:contain;background:#fff;border:3px solid #ddd;
            border-radius:4px;cursor:pointer}}
 figure img.sel{{border-color:#1a6ee0;box-shadow:0 0 0 2px #1a6ee066}}
 .before img{{cursor:default;border-color:#999}}
 .controls{{display:flex;gap:1rem;align-items:center;margin-top:.5rem;flex-wrap:wrap}}
 .chosen{{font-weight:600;color:#1a6ee0;min-width:14rem}}
 input[type=text]{{flex:1;min-width:12rem;padding:.3rem .5rem;border:1px solid #ccc;border-radius:4px}}
 button{{background:#1a6ee0;color:#fff;border:0;padding:.45rem .9rem;border-radius:6px;cursor:pointer}}
 .count{{color:#666;font-size:.85rem}}
</style></head><body>
<header><h1>Validazione take — few-shot pack (clic sull'immagine per scegliere il take)</h1>
<span class="count" id="count"></span>
<button onclick="exportSel()">Scarica selezioni JSON</button></header>
{''.join(cards)}
<script>
const KEY='fewshot_selections';
let S=JSON.parse(localStorage.getItem(KEY)||'{{}}');
function save(){{localStorage.setItem(KEY,JSON.stringify(S));refresh();}}
function pick(cid,img){{S[cid]=S[cid]||{{}};S[cid].path=img.dataset.path;save();}}
function reject(cid,v){{S[cid]=S[cid]||{{}};S[cid].rejected=v;save();}}
function note(cid,v){{S[cid]=S[cid]||{{}};S[cid].note=v;localStorage.setItem(KEY,JSON.stringify(S));}}
function refresh(){{
 document.querySelectorAll('.card').forEach(c=>{{
  const cid=c.id,sel=S[cid]&&S[cid].path;
  c.querySelectorAll('.takes img').forEach(i=>i.classList.toggle('sel',sel===i.dataset.path));
  document.getElementById('chosen_'+cid).textContent=sel?sel.split(/[\\\\/]/).pop():'nessun take scelto';
  if(S[cid]&&S[cid].note!==undefined)document.getElementById('note_'+cid).value=S[cid].note;
  if(S[cid])document.getElementById('rej_'+cid).checked=!!S[cid].rejected;
 }});
 const done=Object.values(S).filter(x=>x.path||x.rejected).length;
 document.getElementById('count').textContent=done+' / '+document.querySelectorAll('.card').length+' decisi';
}}
function exportSel(){{
 const blob=new Blob([JSON.stringify(S,null,2)],{{type:'application/json'}});
 const a=document.createElement('a');a.href=URL.createObjectURL(blob);
 a.download='fewshot_selections.json';a.click();
}}
refresh();
</script></body></html>"""
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"scritte {len(cards)} card -> {OUT}")


if __name__ == "__main__":
    main()
