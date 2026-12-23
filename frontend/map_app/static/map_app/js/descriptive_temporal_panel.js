(() => {
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  }[c]));

  const PREC_META = [
    ['EXACT_DAY', 'Hari tepat', '#1254ac'],
    ['MONTH_ONLY', 'Bulan saja', '#009880'],
    ['INTERVAL_OR_APPROX', 'Interval/perkiraan', '#9c640d'],
    ['YEAR_ONLY', 'Tahun saja', '#7a7368'],
  ];

  const TYPE_META = [
    ['perjanjian', 'Perjanjian', '#009880'],
    ['konflik', 'Konflik', '#a02830'],
    ['diplomasi', 'Diplomasi', '#1254ac'],
    ['administratif', 'Administratif', '#9c640d'],
    ['suksesi', 'Suksesi', '#6f5407'],
  ];

  const DATASET_LABEL = {
    legacy_baseline_101: 'Baseline Lama (101 baris)',
    corpus_345_verified_only: 'Korpus 345 · Terverifikasi/Cetak',
    corpus_345_all_including_htr_unchecked: 'Korpus 345 · + HTR_UNCHECKED',
  };

  function stackedSvg(rows, mode) {
    if (!rows || !rows.length) return '<p class="dtp-muted">Tidak ada data dekade.</p>';
    const specs = mode === 'types' ? TYPE_META : PREC_META;
    const keyField = mode === 'types' ? 'event_types' : 'precision';
    const W = 780;
    const H = 250;
    const padL = 42;
    const padR = 44;
    const padT = 18;
    const padB = 42;
    const maxTotal = Math.max(10, ...rows.map((r) => r.total || 0));
    const maxSrc = Math.max(2, ...rows.map((r) => r.unique_source_documents || 0));
    const bw = (W - padL - padR) / rows.length;
    const yTotal = (v) => padT + (1 - v / maxTotal) * (H - padT - padB);
    const ySrc = (v) => padT + (1 - v / maxSrc) * (H - padT - padB);

    const gridSteps = [0.25, 0.5, 0.75, 1].map((f) => Math.round(maxTotal * f));
    const gridHtml = gridSteps.map((v) => {
      const y = yTotal(v).toFixed(1);
      return `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#E4E4E4" stroke-dasharray="3 2"/><text x="${padL - 5}" y="${Number(y) + 3}" text-anchor="end" font-size="10" fill="#5C5C5C">${v}</text>`;
    }).join('');

    const barsHtml = rows.map((r, idx) => {
      const x = padL + idx * bw + Math.max(2, bw * 0.14);
      const w = Math.max(8, bw * 0.72);
      let acc = 0;
      const segs = specs.map(([k, , col]) => {
        const cnt = (r[keyField] && r[keyField][k]) || 0;
        if (!cnt) return '';
        const y0 = yTotal(acc + cnt);
        const y1 = yTotal(acc);
        acc += cnt;
        return `<rect x="${x.toFixed(1)}" y="${y0.toFixed(1)}" width="${w.toFixed(1)}" height="${Math.max(1, y1 - y0).toFixed(1)}" fill="${col}" fill-opacity="0.88"/>`;
      }).join('');
      const cx = (x + w / 2).toFixed(1);
      const tip = `${r.decade}: ${r.total} peristiwa · ${r.unique_source_documents} sumber unik · ${r.unique_forts} fort` +
        (r.top_sources && r.top_sources.length ? `\nSumber: ${r.top_sources.join(', ')}` : '');
      return `<g><title>${esc(tip)}</title>${segs}<text x="${cx}" y="${H - 22}" text-anchor="middle" font-size="9.5" fill="#5C5C5C">'${String(r.start_year).slice(2)}</text></g>`;
    }).join('');

    const pts = rows.map((r, idx) => {
      const cx = padL + (idx + 0.5) * bw;
      const cy = ySrc(r.unique_source_documents || 0);
      return `${cx.toFixed(1)},${cy.toFixed(1)}`;
    }).join(' ');
    const srcDots = rows.map((r, idx) => {
      const cx = (padL + (idx + 0.5) * bw).toFixed(1);
      const cy = ySrc(r.unique_source_documents || 0).toFixed(1);
      return `<circle cx="${cx}" cy="${cy}" r="3.2" fill="#000000" stroke="#FFFFFF" stroke-width="1"><title>${esc(r.decade)}: ${r.unique_source_documents} sumber unik</title></circle>`;
    }).join('');

    const legend = specs.map(([, lbl, col]) =>
      `<span class="dtp-leg-item"><i style="background:${col}"></i>${esc(lbl)}</span>`
    ).join('') + `<span class="dtp-leg-item"><i class="dtp-leg-line"></i>Sumber unik per dekade (kanan)</span>`;

    return `<div class="dtp-legend">${legend}</div>
      <svg class="dtp-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Distribusi peristiwa deskriptif per dekade dan jumlah sumber unik">
        ${gridHtml}
        <line x1="${padL}" y1="${H - padB}" x2="${W - padR}" y2="${H - padB}" stroke="#5C5C5C"/>
        <text x="${W - padR + 5}" y="${padT + 4}" font-size="9.5" fill="#000000">${maxSrc} sbr</text>
        <text x="${W - padR + 5}" y="${H - padB}" font-size="9.5" fill="#000000">0 sbr</text>
        ${barsHtml}
        <polyline fill="none" stroke="#000000" stroke-width="1.8" stroke-dasharray="4 2" points="${pts}"/>
        ${srcDots}
        <text x="${padL}" y="${H - 5}" font-size="9.5" fill="#5C5C5C">Sumbu dekade (tanpa jitter buatan sub-tahun) · arahkan kursor pada batang untuk rincian</text>
      </svg>`;
  }

  function mountModel3(host) {
    const url = host.dataset.m3Url;
    if (!url) return;
    fetch(url, { credentials: 'same-origin' })
      .then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); })
      .then((data) => {
        let activeLayer = 'verified_only';
        let activeMode = 'precision';

        const render = () => {
          const L = data.layers[activeLayer];
          const dens = L.dispersion_and_archival_density.archival_density_proxy_active_decades;
          const fano5 = L.dispersion_and_archival_density.fano_5y_1600_1784;
          const ov = data.counts_overview;
          host.innerHTML = `<div class="dtp-box">
            <div class="dtp-head">
              <div>
                <strong>${esc(data.governance.model_id)}</strong>
                <span class="status-chip">${esc(data.governance.status)}</span>
              </div>
              <div class="dtp-controls" role="group" aria-label="Filter lapisan dan dimensi temporal">
                <button type="button" class="dtp-btn ${activeLayer === 'verified_only' ? 'is-on' : ''}" data-m3-layer="verified_only">Terverifikasi / Cetak (${ov.verified_or_printed_rows})</button>
                <button type="button" class="dtp-btn ${activeLayer === 'all_including_htr_unchecked' ? 'is-on' : ''}" data-m3-layer="all_including_htr_unchecked">Semua + Sensitivitas HTR_UNCHECKED (${ov.total_rows})</button>
                <button type="button" class="dtp-btn ${activeMode === 'precision' ? 'is-on' : ''}" data-m3-mode="precision">Presisi tanggal</button>
                <button type="button" class="dtp-btn ${activeMode === 'types' ? 'is-on' : ''}" data-m3-mode="types">Jenis peristiwa</button>
              </div>
            </div>
            <div class="dtp-kpis">
              <div class="dtp-kpi"><span>Total peristiwa (lapisan aktif)</span><strong>${L.total_events}</strong><small>${L.year_min}–${L.year_max} · ${L.unique_source_documents} sumber unik</small></div>
              <div class="dtp-kpi"><span>Presisi hari tepat (EXACT_DAY)</span><strong>${L.precision_counts.EXACT_DAY}</strong><small>Bulan: ${L.precision_counts.MONTH_ONLY} · Interval: ${L.precision_counts.INTERVAL_OR_APPROX} · Tahun: ${L.precision_counts.YEAR_ONLY}</small></div>
              <div class="dtp-kpi"><span>Proksi kepadatan arsip</span><strong>r = ${dens.pearson_r_events_vs_unique_sources ?? '—'}</strong><small>Spearman ρ = ${dens.spearman_rho_events_vs_unique_sources ?? '—'} (${dens.n_active_decades} dekade aktif)</small></div>
              <div class="dtp-kpi"><span>Dispersi deskriptif (bin 5 thn)</span><strong>Fano = ${fano5.fano_factor}</strong><small>Jitter = tidak diterapkan · HAWKES_AUTHORIZED_ROWS = ${data.governance.hawkes_authorized_rows}</small></div>
            </div>
            ${stackedSvg(L.by_decade, activeMode)}
            <p class="dtp-note">${esc(data.caution)}</p>
          </div>`;
        };

        host.addEventListener('click', (ev) => {
          const lb = ev.target.closest('[data-m3-layer]');
          if (lb) { activeLayer = lb.dataset.m3Layer; render(); return; }
          const mb = ev.target.closest('[data-m3-mode]');
          if (mb) { activeMode = mb.dataset.m3Mode; render(); }
        });
        render();
      })
      .catch(() => {
        host.innerHTML = '<div class="dtp-box"><p class="dtp-muted">Paket data temporal deskriptif tidak dapat dimuat.</p></div>';
      });
  }

  function mountModel2(host) {
    const url = host.dataset.m2Url;
    if (!url) return;
    fetch(url, { credentials: 'same-origin' })
      .then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); })
      .then((data) => {
        let activeDs = 'corpus_345_verified_only';

        const render = () => {
          const keys = ['legacy_baseline_101', 'corpus_345_verified_only', 'corpus_345_all_including_htr_unchecked'];
          const compRows = keys.map((k) => {
            const g = data.datasets[k].transition_gate_audit;
            return `<tr class="${k === activeDs ? 'is-selected' : ''}">
              <td><b>${esc(DATASET_LABEL[k])}</b></td>
              <td class="mono">${g.total_status_rows}</td>
              <td class="mono">${g.n_forts}</td>
              <td class="mono">${g.total_pairs}</td>
              <td class="mono">${g.strictly_ordered_pairs}</td>
              <td class="mono">${g.same_year_tie_pairs}</td>
              <td class="mono">${g.self_reaffirmation_pairs}</td>
              <td class="mono">${g.state_change_pairs}</td>
              <td class="mono">${g.strict_verified_state_change_pairs}</td>
            </tr>`;
          }).join('');

          const ds = data.datasets[activeDs];
          const stateRows = ds.state_stats.map((st) => `<tr>
            <td class="mono">${esc(st.state)}</td>
            <td class="mono">${st.n_rows}</td>
            <td class="mono">${st.n_outgoing}</td>
            <td class="mono">${st.p_self === null ? '—' : (st.p_self * 100).toFixed(1) + '%'}</td>
            <td class="mono">${st.ci95_lo === null ? '—' : `${(st.ci95_lo * 100).toFixed(1)}%–${(st.ci95_hi * 100).toFixed(1)}%`}</td>
            <td class="mono">${st.e_dwell === null ? '—' : st.e_dwell.toFixed(2) + ' event'}</td>
            <td>${esc(st.note)}</td>
          </tr>`).join('');

          host.innerHTML = `<div class="dtp-box">
            <div class="dtp-head">
              <div>
                <strong>Audit Denominator &amp; Transition Gate — Model 2 Rantai Markov</strong>
                <span class="status-chip">${esc(data.governance.status)}</span>
              </div>
              <div class="dtp-controls" role="group" aria-label="Pilih lapisan dataset Markov">
                ${keys.map((k) => `<button type="button" class="dtp-btn ${activeDs === k ? 'is-on' : ''}" data-m2-ds="${esc(k)}">${esc(DATASET_LABEL[k])}</button>`).join('')}
              </div>
            </div>
            <div class="dtp-table-wrap">
              <table class="dtp-table">
                <thead><tr><th>Lapisan Dataset</th><th>Baris status</th><th>Fort</th><th>Total pasangan</th><th>Tahun menaik ketat</th><th>Tahun sama (tie)</th><th>Swabentuk (self)</th><th>Berubah status</th><th>Perubahan ketat non-HTR</th></tr></thead>
                <tbody>${compRows}</tbody>
              </table>
            </div>
            <h4 class="dtp-sub">Statistik per State — ${esc(DATASET_LABEL[activeDs])}</h4>
            <div class="dtp-table-wrap">
              <table class="dtp-table">
                <thead><tr><th>State (dominion_status)</th><th>Baris</th><th>Transisi keluar (n)</th><th>P(self)</th><th>95% Wilson CI</th><th>E[dwell]</th><th>Catatan sampel</th></tr></thead>
                <tbody>${stateRows}</tbody>
              </table>
            </div>
            <p class="dtp-note">${esc(data.caution)}</p>
          </div>`;
        };

        host.addEventListener('click', (ev) => {
          const btn = ev.target.closest('[data-m2-ds]');
          if (btn) { activeDs = btn.dataset.m2Ds; render(); }
        });
        render();
      })
      .catch(() => {
        host.innerHTML = '<div class="dtp-box"><p class="dtp-muted">Paket audit Model 2 Markov tidak dapat dimuat.</p></div>';
      });
  }

  document.querySelectorAll('[data-model3-descriptive]').forEach(mountModel3);
  document.querySelectorAll('[data-model2-audit]').forEach(mountModel2);
})();
