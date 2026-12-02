"""Bangun formulir HTML mandiri dari RESEARCHER_DECISIONS_G6.csv. Hanya peneliti yang mengisi keputusan;
alat ini tidak pernah mengisi medan peneliti. Keluaran: satu berkas HTML lokal (tanpa jaringan)."""
import csv, json, sys
from pathlib import Path
src, dst = Path(sys.argv[1]), Path(sys.argv[2])
rows = list(csv.DictReader(open(src, encoding="utf-8")))
header = list(rows[0].keys())
HTML = r"""<!doctype html><html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Formulir keputusan peneliti G6</title>
<style>
:root{--bg:#faf8f4;--fg:#1f2a24;--mut:#66706a;--line:#d9d4c8;--acc:#2b6a52;--warn:#b07d1c;--card:#fff}
@media(prefers-color-scheme:dark){:root{--bg:#161a18;--fg:#e8ece9;--mut:#9aa59e;--line:#34403a;--acc:#6bbf9c;--warn:#d9a441;--card:#1f2522}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 -apple-system,system-ui,sans-serif}
header.top{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);padding:10px 16px}
h1{font-size:18px;margin:0 0 6px}.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
input,select,textarea,button{font:inherit;color:inherit;background:var(--card);border:1px solid var(--line);border-radius:6px;padding:6px 8px}
button{cursor:pointer}button.pri{background:var(--acc);color:#fff;border-color:var(--acc)}
main{max-width:980px;margin:0 auto;padding:12px 16px 80px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;margin:12px 0;padding:12px 14px}
.card.done{border-left:5px solid var(--acc)}.card.todo{border-left:5px solid var(--line)}
.tag{display:inline-block;font-size:12px;border:1px solid var(--line);border-radius:99px;padding:1px 8px;color:var(--mut);margin-right:6px}
h2{font-size:16px;margin:4px 0}.k{color:var(--mut);font-size:13px;margin:8px 0 2px}.v{white-space:pre-wrap}
details{margin:6px 0}summary{cursor:pointer;color:var(--acc)}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}@media(max-width:700px){.grid{grid-template-columns:1fr}}
.hint{font-size:13px;color:var(--mut)}.warn{color:var(--warn)}label{font-size:13px;color:var(--mut);display:block;margin-bottom:2px}
.bar{height:6px;background:var(--line);border-radius:99px;overflow:hidden;width:200px}.bar>i{display:block;height:100%;background:var(--acc)}
</style></head><body>
<header class="top"><h1>Formulir keputusan peneliti (G6) <span class="hint">· Anda yang memutuskan; model hanya memberi rekomendasi</span></h1>
<div class="row"><label style="margin:0">Nama/inisial Anda <input id="who" placeholder="wajib untuk keputusan" size="18"></label>
<select id="fdom"><option value="">Semua domain</option></select>
<select id="fst"><option value="">Semua status</option><option value="todo">Belum diputuskan</option><option value="done">Sudah diputuskan</option></select>
<input id="q" placeholder="cari (ID, label, bukti)…" size="22">
<span id="prog" class="hint"></span><div class="bar"><i id="barfill" style="width:0"></i></div>
<button class="pri" id="export">Ekspor CSV</button></div></header>
<main id="list"></main>
<script>
const HEADER=__HEADER__, ROWS=__ROWS__;
const KEY='g6-decisions-v1', st=(()=>{try{return JSON.parse(localStorage.getItem(KEY)||'{}')}catch(e){return {}}})();
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(st))}catch(e){}};
const esc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const doms=[...new Set(ROWS.map(r=>r.decision_domain))];
document.getElementById('fdom').insertAdjacentHTML('beforeend',doms.map(d=>`<option>${d}</option>`).join(''));
const who=document.getElementById('who');who.value=st.__who||'';who.oninput=()=>{st.__who=who.value;save()};
const val=(id,f)=>(st[id]&&st[id][f])||'';
function opts(r){return r.alternative_options.split(' | ').map(s=>s.trim()).filter(Boolean).map(s=>({v:s.split(' (')[0].trim(),l:s}))}
function decided(r){return !!val(r.decision_id,'researcher_decision')}
function card(r){
  const id=r.decision_id,o=opts(r),d=decided(r);
  return `<div class="card ${d?'done':'todo'}" data-id="${id}">
<div><span class="tag">${esc(r.decision_domain)}</span><span class="tag">${esc(id)}</span><span class="tag">${esc(r.target_id)}</span>${d?'<span class="tag" style="color:var(--acc)">sudah diputuskan</span>':''}</div>
<h2>${esc(r.display_label)}</h2>
<div class="k">Rekomendasi model (bukan keputusan)</div><div class="v"><strong>${esc(r.model_recommendation)}</strong></div>
<div class="k">Ringkasan bukti</div><div class="v">${esc(r.evidence_summary)}</div>
<div class="k">Lokator bukti</div><div class="v">${esc(r.evidence_locator)}</div>
<div class="k warn">Kontradiksi / batas bukti</div><div class="v">${esc(r.contradictory_evidence)}</div>
<details><summary>Dampak bila diterima / ditolak / ditunda</summary><div class="grid">
<div><div class="k">Jika diterima</div><div class="v">${esc(r.downstream_effect_if_accept)}</div></div>
<div><div class="k">Jika ditolak</div><div class="v">${esc(r.downstream_effect_if_reject)}</div></div>
<div><div class="k">Jika ditunda</div><div class="v">${esc(r.downstream_effect_if_defer)}</div></div></div></details>
<div class="grid" style="margin-top:8px"><div><label>Keputusan Anda</label><select data-f="researcher_decision"><option value="">— belum diputuskan —</option>${o.map(x=>`<option value="${esc(x.v)}" ${val(id,'researcher_decision')===x.v?'selected':''}>${esc(x.l)}</option>`).join('')}</select></div>
<div><label>Lokator bukti yang Anda periksa sendiri</label><input data-f="researcher_evidence_locator" value="${esc(val(id,'researcher_evidence_locator'))}" style="width:100%"></div>
<div style="grid-column:1/-1"><label>Catatan (opsional)</label><textarea data-f="researcher_note" rows="2" style="width:100%">${esc(val(id,'researcher_note'))}</textarea></div></div></div>`}
function render(){
  const fd=document.getElementById('fdom').value,fs=document.getElementById('fst').value,q=document.getElementById('q').value.toLowerCase();
  const rows=ROWS.filter(r=>(!fd||r.decision_domain===fd)&&(!fs||(fs==='done')===decided(r))&&(!q||(r.decision_id+r.target_id+r.display_label+r.evidence_summary).toLowerCase().includes(q)));
  document.getElementById('list').innerHTML=rows.map(card).join('')||'<p class="hint">Tidak ada kartu.</p>';
  const n=ROWS.filter(decided).length;document.getElementById('prog').textContent=n+' dari '+ROWS.length+' diputuskan · tampil '+rows.length;
  document.getElementById('barfill').style.width=(100*n/ROWS.length)+'%';
}
document.getElementById('list').addEventListener('change',e=>{const c=e.target.closest('.card');if(!c)return;const id=c.dataset.id,f=e.target.dataset.f;if(!f)return;
  st[id]=st[id]||{};st[id][f]=e.target.value;if(f==='researcher_decision'&&e.target.value&&!st[id].researcher_decision_date)st[id].researcher_decision_date=new Date().toISOString().slice(0,10);
  if(f==='researcher_decision'&&!e.target.value){delete st[id].researcher_decision_date}save();render();});
for(const id of ['fdom','fst','q'])document.getElementById(id).addEventListener('input',render);
function csvCell(s){s=String(s==null?'':s);return /[",\n\r]/.test(s)?'"'+s.replace(/"/g,'""')+'"':s}
document.getElementById('export').onclick=()=>{
  const who=(st.__who||'').trim(),pend=ROWS.filter(r=>decided(r));
  if(pend.length&&!who){alert('Isi nama/inisial Anda dulu: setiap keputusan harus tercatat atas nama Anda.');return}
  const out=[HEADER.join(',')];
  for(const r of ROWS){const id=r.decision_id,o={...r};
    if(decided(r)){o.researcher_decision=val(id,'researcher_decision');o.researcher_identifier=who;o.researcher_decision_date=val(id,'researcher_decision_date');
      o.researcher_evidence_locator=val(id,'researcher_evidence_locator');o.researcher_note=val(id,'researcher_note');o.authority_status='EXPLICIT_RESEARCHER_DECISION';}
    out.push(HEADER.map(h=>csvCell(o[h])).join(','));}
  const blob=new Blob(['﻿'.slice(1)+out.join('\n')+'\n'],{type:'text/csv;charset=utf-8'}),a=document.createElement('a');
  a.href=URL.createObjectURL(blob);a.download='RESEARCHER_DECISIONS_G6.csv';a.click();
  alert('Diekspor: '+pend.length+' keputusan eksplisit dari '+ROWS.length+' baris. Simpan berkasnya, lalu timpa data/research/graph/adjudication/RESEARCHER_DECISIONS_G6.csv.');};
render();
</script></body></html>"""
dst.write_text(HTML.replace("__HEADER__", json.dumps(header)).replace("__ROWS__", json.dumps(rows, ensure_ascii=False)), encoding="utf-8")
print("wrote", dst, len(rows), "rows")
