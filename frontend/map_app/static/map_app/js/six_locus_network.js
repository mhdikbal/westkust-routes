(() => {
  const root = document.querySelector('[data-six-locus-network]');
  if (!root) return;
  const dataUrl = root.dataset.jsonUrl;
  const evidenceLinks = JSON.parse(document.getElementById('evidence-link-registry')?.textContent || '{}');
  const sourceBase = root.dataset.sourceBase || '/';
  const escape = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const norm = (s) => String(s || '').toLowerCase();
  const statusText = (s) => String(s || '').replaceAll('_',' ');
  const evidenceHtml = (items=[]) => items.map(e => {
    return `<div class="slx-evidence"><strong>${escape(e.evidence_id)}</strong><blockquote>${escape(e.quote)}</blockquote><div>${escape(e.source_role || e.role || '')}</div><div class="slx-source-link">Locator sumber: ${escape(e.source_locator || e.source_locators || '')}</div><div>Ketergantungan: ${escape(e.dependency || e.source_dependency_cluster || 'dicatat pada ledger')}</div></div>`;
  }).join('');
  const kv = (pairs) => `<dl class="slx-kv">${pairs.map(([k,v])=>`<dt>${escape(k)}</dt><dd>${escape(Array.isArray(v)?v.join('; '):v || 'Tidak dicatat pada profil sumber.')}</dd>`).join('')}</dl>`;
  const mentions = (items) => (items || []).map(x => `${x.field}: ${x.note}`).join(' · ') || 'Tidak ada rujukan yang cukup untuk profil substantif.';
  const openDrawer = (title, html) => {
    const dlg = root.querySelector('dialog');
    dlg.querySelector('[data-drawer-title]').textContent = title;
    dlg.querySelector('[data-drawer-body]').innerHTML = html;
    dlg.showModal();
  };
  fetch(dataUrl, {credentials:'same-origin'}).then(r => { if(!r.ok) throw new Error(`data HTTP ${r.status}`); return r.json(); }).then(data => {
    const substantive = root.querySelector('[data-substantive]');
    substantive.innerHTML = data.substantive_loci.map(p => {
      const hs = Object.entries(p.hypotheses || {}).map(([id,val])=>`<span><b>${escape(id)}</b><br>${escape(statusText(val))}</span>`).join('');
      const actors = (p.actors || []).map(a=>`${a.name} — ${a.represented_scope}`).join(' | ');
      const detail = [
        ['Cakupan periode',p.periods_covered],['Status cakupan',p.coverage_status],['Aktor dan lingkup representasi',actors],
        ['Suara lokal',p.local_voice_status],['Mediasi sumber',p.source_mediation],['Mediasi Aceh',p.aceh_mediation],
        ['Otoritas pemungut',p.collection_authority],['Pembayar',p.payer_identity],['Penerima pendapatan',p.revenue_beneficiary],
        ['Konfigurasi fiskal',p.fiscal_configuration],['Perdagangan',p.trade_configuration],['Perlindungan',p.protection_configuration],
        ['Otonomi lokal',p.local_autonomy],['Konfigurasi faksi',p.factional_configuration],['Perantaraan VOC',p.voc_intermediation],
        ['Tahap kontrak',p.contractual_stage],['Pelaksanaan',p.implementation_status],['Konfigurasi paling didukung',p.most_supported_configuration],
        ['Penjelasan tandingan terkuat',p.strongest_rival],['Bukti yang masih hilang',p.missing_evidence],['Kelayakan transisi',p.transition_eligibility],
        ['Batas interpretasi',p.interpretation_boundary],['Locator sumber',p.source_locators]
      ];
      return `<article class="slx-card" data-locus="${escape(p.locus_id)}" data-actor="${escape((p.actors||[]).map(a=>a.name+' '+a.id).join(' '))}" data-evidence="${escape(p.coverage_status+' '+(p.source_ids||[]).join(' '))}" data-role="${escape(p.source_mediation||'')}" data-hyp="${escape(Object.keys(p.hypotheses||{}).join(' '))}"><h3>${escape(p.label)}</h3><p class="slx-tag">${escape(statusText(p.coverage_status))} · ${escape(p.periods_covered)}</p><h4>A. Cakupan dan asal sumber</h4>${kv(detail.slice(0,5))}<h4>B–C. Aktor, representasi, dan konfigurasi</h4>${kv(detail.slice(5,17))}<h4>D. Keputusan hipotesis fiskal H-F1–H-F6</h4><div class="slx-hyp">${hs}</div><h4>E. Kekurangan bukti dan batas interpretasi</h4>${kv(detail.slice(17))}${evidenceHtml(p.evidence)}<button type="button" class="slx-evidence-open" data-profile="${escape(p.locus_id)}">Buka konteks bukti</button></article>`;
    }).join('');
    root.querySelector('[data-archival]').innerHTML = data.archival_gap_loci.map(p=>`<div class="slx-archival-row"><strong>${escape(p.label)}</strong><span>${escape(statusText(p.coverage_status))}</span><span>${escape(mentions(p.known_source_mentions))}</span><span><b>Bukti yang diperlukan:</b> ${escape(p.key_missing_evidence || p.missing_evidence || '')}<br><b>Syarat pembukaan:</b> ${escape(p.reopening_condition || '')}<br><b>Alasan di luar denominator:</b> ${escape(p.excluded_from_substantive_denominator_reason || p.exclusion_reason || p.interpretation_boundary || 'Cakupan tidak memadai untuk perbandingan substantif.')}</span></div>`).join('');
    root.querySelector('[data-sequences]').innerHTML = data.sequences.map(s=>`<article class="slx-sequence"><strong class="slx-not-eligible">NOT TRANSITION ELIGIBLE</strong><h3>${escape(s.id)} · ${escape(s.locus)}</h3><p>${escape(s.episode_or_process)}</p><div class="slx-endpoints"><span><b>A</b><br>${escape(s.state_a)}</span><b>··· sequence candidate ···</b><span><b>B</b><br>${escape(s.state_b)}</span></div><p><b>Aktor/unit:</b> ${escape(s.actor_faction)} <b>Urutan:</b> ${escape(s.ordering_relation)} <b>Waktu:</b> ${escape(s.time_a)} → ${escape(s.time_b)}</p><div class="slx-gates">${s.gates.map(g=>`<div class="slx-gate"><strong>${escape(g.label)}: ${escape(g.result)}</strong>${escape(g.rationale)}</div>`).join('')}</div><p><b>Gate utama yang gagal:</b> ${escape(s.primary_failed_gate)} — ${escape(s.failed_gate_explanation)}</p><p><b>Syarat pembukaan:</b> ${escape(s.reopening_condition)}</p><p><b>Markov:</b> ${escape(s.markov_eligibility)} · <b>Hawkes:</b> ${escape(s.hawkes_eligibility)}</p>${evidenceHtml([{evidence_id:s.evidence_id,quote:'Ringkasan urutan sebagaimana dicatat dalam ledger; bukan klaim transisi.',source_role:s.date_role,source_locator:s.source_locator,dependency:'lihat ledger dan source crosswalk'}])}</article>`).join('');
    const layers = [
      ['L0 · Dokumen dan teks terjemahan', ['SOURCE_DOCUMENT','TRANSLATED_PASSAGE','REPORTED_DOCUMENT_MENTION']],
      ['L1 · Klaim dan laporan', ['SOURCE_ATTRIBUTED_CLAIM','REPORTED_COMMERCIAL_ACTIVITY','REPORTEDNEGOTIATION']],
      ['L2–L3 · Aktor dan lokus (metadata sumber)', ['REPRESENTED_ACTORS']],
      ['L4–L5 · Tindakan normatif dan ketentuan', ['NORMATIVE_ACT','CONTRACTUAL_PROVISION']]
    ];
    const layerFor = n => layers.findIndex(l=>l[1].includes(n.node_type));
    const buckets = layers.map((_,i)=>data.nodes.filter(n=>layerFor(n)===i));
    const nodeButton = n => `<button type="button" class="slx-node" data-node="${escape(n.node_id)}" data-locus="${escape((n.locus_ids||[n.locus_id||'']).join(' '))}" data-actor="${escape((n.actor_ids||[]).join(' '))}" data-evidence="${escape(n.evidence_status||n.approval_status||'')}" data-role="${escape(n.source_role||n.translation_role||'')}" data-hyp="${escape(n.hypothesis_ids||'')}" data-qualified="${/QUALIFIED|DEFER/.test(n.public_eligibility||n.approval_status||'')}">${escape(n.label)}<br><small>${escape(n.node_id)} · ${escape(n.evidence_id||'')}</small><br><small>Aktor: ${escape((n.actor_ids||[]).join(', ')||'tidak ditetapkan')} · Lokus: ${escape((n.locus_ids||[]).join(', ')||'tidak ditetapkan')}</small></button>`;
    root.querySelector('[data-network-layers]').innerHTML = buckets.map((ns,i)=>`<section class="slx-layer" aria-label="${escape(layers[i][0])}"><h3>${escape(layers[i][0])}</h3>${ns.map(nodeButton).join('')||'<p>Layer tidak berisi node pada overlay.</p>'}</section>`).join('');
    const edgeEvidenceIds = e => String(e.evidence_id || '').split(';').map(x=>x.trim()).filter(Boolean);
    const relations = data.edges.map(e=>{
      const ids=edgeEvidenceIds(e);
      const evidenceControls=ids.map(id=>{
        const item=evidenceLinks[id];
        if(!item) return `<span class="slx-evidence-link-missing">${escape(id)} · record tidak tersedia</span>`;
        return `<div class="slx-edge-evidence"><small>${escape(id)} · ${escape(item.locator_display)}</small><br><button type="button" class="slx-evidence-open-edge" data-open-evidence="${escape(id)}" data-relation="${escape(e.relation_type)}">Buka konteks bukti</button> <a class="slx-evidence-detail-link" href="${escape(item.url)}">Lihat bukti</a></div>`;
      }).join('');
      return `<article class="slx-relation" data-edge-id="${escape(e.edge_id)}" data-locus="${escape(e.locus_id||'')}" data-actor="${escape(e.actor_scope||'')}" data-evidence="${escape(e.evidence_status||e.approval_status||'')}" data-role="${escape(e.source_role||e.translation_role||'')}" data-hyp="${escape(e.hypothesis_ids||'')}" data-qualified="${/QUALIFIED|DEFER/.test(e.evidence_status||e.approval_status||'')}"><b>${escape(e.relation_type)}</b><br>${escape(e.source_node_id)} → ${escape(e.target_node_id)}<br><small>${escape(e.edge_id)}</small><br><small>${escape(e.interpretation_boundary||e.actor_scope||'')}</small>${evidenceControls}</article>`;
    }).join('');
    root.querySelector('[data-relations]').innerHTML = relations;
    root.querySelector('[data-mobile-network]').innerHTML = layers.map((l,i)=>`<details class="slx-details" ${i===0?'open':''}><summary>${escape(l[0])} (${buckets[i].length} node)</summary>${buckets[i].map(n=>`<article class="slx-card">${nodeButton(n)}<p>${escape(n.interpretation_boundary||n.source_role||'')}</p></article>`).join('')||'<p>Layer tidak berisi node.</p>'}</details>`).join('')+`<h3>Relasi evidence-linked (${data.edges.length})</h3><div class="slx-relation-list">${relations}</div>`;
    root.querySelector('[data-network-count]').textContent = `${data.nodes.length} node · ${data.edges.length} relasi evidence-linked · ${data.metadata.tkg_metadata_applications || 3} aplikasi metadata TKG`;
    const nodeIndex = new Map(data.nodes.map(n=>[n.node_id,n]));
    root.addEventListener('click', ev => {
      const profileButton=ev.target.closest('[data-profile]');
      if(profileButton){const p=data.substantive_loci.find(x=>x.locus_id===profileButton.dataset.profile);openDrawer(p.label,evidenceHtml(p.evidence)+kv([['Batas',p.interpretation_boundary],['Locators',p.source_locators]]));return;}
      const evidenceButton=ev.target.closest('[data-open-evidence]');
      if(evidenceButton){
        const record=evidenceLinks[evidenceButton.dataset.openEvidence];
        if(record){
          const excerpt=record.excerpt_display_policy==='BOUNDED_APPROVED_EXCERPT'?`<blockquote lang="${escape(record.excerpt_language)}">${escape(record.excerpt_text)}</blockquote>`:'<p>Kutipan tidak ditampilkan; metadata dan locator tersedia pada halaman bukti.</p>';
          const body=`<p><b>ID:</b> ${escape(evidenceButton.dataset.openEvidence)} · <b>Relasi:</b> ${escape(evidenceButton.dataset.relation)}</p><p><b>Sumber:</b> ${escape(record.source_title)}</p><p><b>Peran teks:</b> ${escape(record.textual_role)} · <b>Peran terjemahan:</b> ${escape(record.translation_role)}</p><p><b>Locator:</b> ${escape(record.locator_display)}</p>${excerpt}<p><b>Ketergantungan:</b> ${escape(record.source_dependency_cluster)}</p><p><b>Keputusan:</b> ${escape(record.researcher_decision)}</p><p><b>Batas:</b> ${escape(record.interpretation_boundary)}</p><p><a class="slx-drawer-detail-link" href="${escape(record.url)}">Lihat bukti lengkap</a></p>`;
          openDrawer(record.evidence_label,body);
        }
        return;
      }
      const node=ev.target.closest('[data-node]'); if(node){const n=nodeIndex.get(node.dataset.node);const meta=kv([['ID dokumen/passage',`${n.source_id||'tidak dicatat'} · ${n.passage_id||'tidak dicatat'}`],['Aktor dan lingkup', (n.actor_ids||[]).join(', ')||'tidak ditetapkan'],['Lokus dan fase',(n.locus_ids||[]).join(', ')+' · '+(n.phase_id||'fase tidak ditetapkan')],['Peran sumber',n.source_role],['Peran terjemahan/teks',n.translation_role],['Ketergantungan sumber',n.source_dependency_cluster],['Valid time',`${n.valid_time_start||'tidak ditetapkan'} – ${n.valid_time_end||'tidak ditetapkan'}`],['Presisi tanggal',n.date_precision],['Waktu dokumen/laporan',n.document_time_role||n.date_role||'tidak dicatat pada record overlay ini'],['Dimensi ketidakpastian',n.uncertainty_vector_id||'tidak ditautkan'],['Keputusan/approval',n.approval_status],['Locator sumber',n.source_locator],['Batas interpretasi',n.interpretation_boundary]]);openDrawer(n.label,`<p><b>ID:</b> ${escape(n.node_id)} · <b>Jenis:</b> ${escape(n.node_type)} · <b>Evidence:</b> ${escape(n.evidence_id||'')}</p>${meta}${evidenceHtml(n.evidence)}`);}
    });
    const filter = () => {
      const vals = Object.fromEntries([...root.querySelectorAll('[data-filter]')].map(x=>[x.dataset.filter,norm(x.value)]));
      const query=vals.search||'';
      root.querySelectorAll('[data-locus],.slx-relation').forEach(el=>{
        let show=true;
        if(vals.locus && !norm(el.dataset.locus).includes(vals.locus)) show=false;
        if(vals.actor && !norm(el.dataset.actor).includes(vals.actor)) show=false;
        if(vals.relation && el.classList.contains('slx-relation') && !norm(el.textContent).includes(vals.relation)) show=false;
        if(vals.evidence && !norm(el.dataset.evidence).includes(vals.evidence)) show=false;
        if(vals.role && !norm(el.dataset.role).includes(vals.role)) show=false;
        if(vals.hyp && !norm(el.dataset.hyp).includes(vals.hyp) && !norm(el.textContent).includes(vals.hyp)) show=false;
        if(query && !norm(el.textContent+' '+Object.values(el.dataset).join(' ')).includes(query)) show=false;
        el.hidden=!show;
      });
    };
    root.querySelectorAll('[data-filter]').forEach(x=>x.addEventListener('input',filter));
    root.querySelector('[data-clear]').addEventListener('click',()=>{root.querySelectorAll('[data-filter]').forEach(x=>x.value='');filter();});
    root.querySelector('[data-toggle-provenance]').addEventListener('change',ev=>root.querySelectorAll('.slx-node[data-role*="translation"],.slx-node[data-role*="source"],.slx-relation[data-role*="translation"],.slx-relation[data-role*="source"]').forEach(el=>el.hidden=!ev.target.checked));
    root.querySelector('[data-toggle-defers]').addEventListener('change',ev=>root.querySelectorAll('[data-qualified="true"]').forEach(el=>el.hidden=!ev.target.checked));
  }).catch(err => { root.querySelector('[data-load-error]').hidden=false; root.querySelector('[data-load-error]').textContent=`Data visual tidak dapat dimuat: ${err.message}`; });
})();
