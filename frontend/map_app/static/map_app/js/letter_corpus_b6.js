(() => {
  const body = document.body;
  const endpoint = body.dataset.letterDataUrl;
  const shell = document.getElementById("network-shell");
  if (!endpoint || !shell) return;
  const labelMap = { TOPIC: "Topik", SPEECH_ACT: "Tindak tutur", REQUESTED_ACTION: "Tindakan diminta", LOCUS: "Lokus", COMMODITY: "Komoditas" };
  const layerFields = { topic: "approvedTopics", speech: "approvedSpeechActs", request: "approvedRequestedActions", locus: "mentionedLoci", commodity: "mentionedCommodities" };
  const layerTypes = { topic: "TOPIC", speech: "SPEECH_ACT", request: "REQUESTED_ACTION", locus: "LOCUS", commodity: "COMMODITY" };
  const inspector = document.getElementById("letter-inspector");
  const panel = inspector.querySelector(".inspector-panel");
  const networkSection = document.getElementById("network-section");
  const title = document.getElementById("inspector-title");
  const content = document.getElementById("inspector-content");
  const directLink = document.getElementById("inspector-direct-link");
  let records = [];
  let networkNodes = [];
  let networkEdges = [];
  let topicHueByValue = new Map();
  let selectedId = "";
  let trigger = null;
  let savedScroll = 0;
  let filter = "";

  const el = (tag, cls, text) => { const node = document.createElement(tag); if (cls) node.className = cls; if (text !== undefined) node.textContent = text; return node; };

  // Derived from outputs/hetpainancontract-minimum-letter-connection-corrections-v1/.../06_TRANSLATION_NAMESPACE_CROSSWALK.csv
  // (document+line-range crosswalk between LETTER-SOURCE:<key> and PASS:<key>; no fuzzy matching, no translation decisions modified).
  const TRANSLATION_LINK_STATUS = {
    "CAN-DR1661-L01": "DEFER_CROSSWALK_UNRESOLVED", "CAN-DR1661-L02": "DEFER_CROSSWALK_UNRESOLVED",
    "CAN-DR1663-L01": "DEFER_CROSSWALK_UNRESOLVED", "CAN-DR1663-L02": "DEFER_CROSSWALK_UNRESOLVED",
    "CAN-DR1663-L03": "NO_TRANSLATION_WORKFLOW", "CAN-DR1663-L04": "NO_TRANSLATION_WORKFLOW",
    "CAN-DR1663-L05": "NO_TRANSLATION_WORKFLOW", "CAN-DR1664-L01": "NO_TRANSLATION_WORKFLOW",
    "CAN-DR1666-L01": "NO_TRANSLATION_WORKFLOW", "CAN-DR1666-L02": "NO_TRANSLATION_WORKFLOW",
    "CAN-DR1667-L01": "NO_TRANSLATION_WORKFLOW", "CAN-DR1670-L01": "NO_TRANSLATION_WORKFLOW",
    "CAN-GM-B2-01": "NO_TRANSLATION_WORKFLOW",
  };
  const TRANSLATION_LABEL = {
    DEFER_CROSSWALK_UNRESOLVED: "Kandidat tertaut, belum ditinjau",
    NO_TRANSLATION_WORKFLOW: "Tidak ada lapisan terjemahan",
    EXACT_DOCUMENT_LOCATOR_MATCH: "Tertaut (lokator persis)",
    REVIEWED_CROSSWALK: "Tertaut (ditinjau peneliti)",
  };
  const ROLE_ROWS = [
    ["Penerbit (issuer)", "issuer_status"], ["Utusan (envoy)", "envoy_status"],
    ["Perantara (intermediary)", "intermediary_status"], ["Penerjemah (translator)", "translator_status"],
    ["Pencatat (recorder)", "recorder_status"], ["Reporter VOC (voc_reporter)", "voc_reporter_status"],
  ];
  const archiveYear = (id) => { const m = /CAN-(?:DR)?(\d{4})/.exec(id); return m ? m[1] : (id.startsWith("CAN-GM") ? "" : ""); };
  const docUnitType = (r) => r.sourceCorpus === "Generale Missiven" ? "VOC_SUMMARY_OF_LETTER" : "TRANSLAET_MISSIVE";
  const DOC_UNIT_LABEL = { TRANSLAET_MISSIVE: "Translaet missive", VOC_SUMMARY_OF_LETTER: "Ringkasan VOC (Generale Missiven)" };
  let registryFilters = { q: "", year: "", family: "", docUnit: "", sender: "", recipient: "", toponym: "", translation: "", review: "" };
  const escapeId = (id) => encodeURIComponent(id);
  const mountPrefix = ["/atlas/", "/westkust/"].find(prefix => window.location.pathname.startsWith(prefix)) || "";
  const route = (record) => `${mountPrefix || "/"}riset/bukti/${escapeId(record.canonicalLetterId)}/`;
  const visibleRecords = () => records.filter(r => !filter || `${r.canonicalLetterId} ${r.sender} ${r.recipient} ${r.mentionedActors.map(x=>x.value).join(" ")} ${r.mentionedLoci.map(x=>x.value).join(" ")} ${r.mentionedCommodities.map(x=>x.value).join(" ")}`.toLocaleLowerCase("id").includes(filter));
  const selectedLayers = () => [...document.querySelectorAll("[data-layer]:checked")].map(c => c.dataset.layer);
  const directEdge = (letterId, type) => networkEdges.find(edge => edge.canonicalLetterId === letterId && edge.type === type);
  const modalInspector = () => window.matchMedia("(max-width: 1199.98px)").matches;
  function prepareTopicColors(rows) {
    const topics = [...new Set(rows.flatMap(record => (record.approvedTopics || []).map(item => item.value)))].sort((a, b) => a.localeCompare(b));
    topicHueByValue = new Map(topics.map((topic, index) => [topic, Math.round(index * 360 / Math.max(topics.length, 1))]));
  }
  function colorTopic(node, topic) {
    const hue = topicHueByValue.get(topic);
    if (hue === undefined) return;
    node.classList.add("topic-color");
    node.style.setProperty("--topic-hue", String(hue));
  }

  function syncSelectionVisuals() {
    shell.querySelectorAll(".network-row").forEach(row => {
      const selected = row.dataset.letterId === selectedId;
      row.dataset.selected = String(selected);
      row.querySelectorAll(".arrow[data-edge-id]").forEach(edge => edge.classList.toggle("is-related-edge", selected));
      row.querySelectorAll(".network-node.letter").forEach(node => node.setAttribute("aria-pressed", String(selected)));
    });
  }

  function setModalBackgroundInert(isInert) {
    const pageHeader = document.querySelector(".page-header");
    pageHeader.inert = isInert;
    [...document.getElementById("main-content").children].forEach(child => {
      if (child !== networkSection) child.inert = isInert;
    });
    [...networkSection.children].forEach(child => {
      if (child !== inspector) child.inert = isInert;
    });
  }

  function renderNetwork() {
    shell.replaceChildren();
    const rows = visibleRecords();
    if (!rows.length) { const empty = el("p", "empty-state", "Tidak ada surat yang cocok dengan filter ini. Hapus filter untuk melihat kembali korpus."); empty.setAttribute("role", "status"); shell.append(empty); document.getElementById("result-count").textContent = "Tidak ada surat yang cocok.";document.getElementById("network-status-visible").textContent="Menampilkan 0 dari 13 surat; filter aktif."; return; }
    const layers = selectedLayers();
    rows.forEach(record => {
      const row = el("div", "network-row"); row.dataset.letterId = record.canonicalLetterId;
      const sentEdge = directEdge(record.canonicalLetterId, "SENT"), receivedEdge = directEdge(record.canonicalLetterId, "RECEIVED");
      const sender = el("div", "network-node sender", record.sender); if (sentEdge) sender.dataset.nodeId = sentEdge.source;
      const sentArrow = el("span", "arrow", "→"); if (sentEdge) { sentArrow.dataset.edgeId = sentEdge.id; sentArrow.dataset.edgeType = sentEdge.type; sentArrow.setAttribute("aria-label", `Relasi ${sentEdge.type}: ${record.sender} ke surat ${record.canonicalLetterId}`); }
      row.append(sender, sentArrow);
      const button = el("button", "network-node letter", record.safeTitle); button.type = "button"; button.dataset.letterId = record.canonicalLetterId; if (sentEdge) button.dataset.nodeId = sentEdge.target; button.setAttribute("aria-label", `${record.safeTitle}. Dari ${record.sender} kepada ${record.recipient}`); button.setAttribute("aria-pressed", String(record.canonicalLetterId === selectedId)); button.addEventListener("click", () => openInspector(record.canonicalLetterId, button));
      const receivedArrow = el("span", "arrow", "→"); if (receivedEdge) { receivedArrow.dataset.edgeId = receivedEdge.id; receivedArrow.dataset.edgeType = receivedEdge.type; receivedArrow.setAttribute("aria-label", `Relasi ${receivedEdge.type}: surat ${record.canonicalLetterId} ke ${record.recipient}`); }
      const recipient = el("div", "network-node recipient", record.recipient); if (receivedEdge) recipient.dataset.nodeId = receivedEdge.target;
      row.append(button, receivedArrow, recipient);
      if (layers.length) {
        const list = el("div", "network-layer");
        layers.forEach(layer => {
          const field = layerFields[layer], type = layerTypes[layer], items = record[field] || [];
          items.forEach(item => {
            const chip = el("span", "layer-chip", `${labelMap[type]} · ${item.value}`);
            if (layer === "topic") colorTopic(chip, item.value);
            list.append(chip);
          });
        });
        if (!list.childNodes.length) list.append(el("span", "muted", "Tidak ada assignment pada lapisan yang dipilih untuk surat ini."));
        row.append(list);
      }
      shell.append(row);
    });
    syncSelectionVisuals();
    document.getElementById("result-count").textContent = `${rows.length} dari ${records.length} surat ditampilkan dalam jaringan.`;document.getElementById("network-status-visible").textContent=`Menampilkan ${rows.length} dari ${records.length} surat; ${filter?`filter: ${document.getElementById("mention-filter").value}`:"tanpa filter"}.`;
  }
  function renderTable() {
    const tbody = document.getElementById("letter-table"); tbody.replaceChildren();
    visibleRecords().forEach(r => { const tr = el("tr"); [r.canonicalLetterId,r.sender,r.recipient,r.directionDisplay].forEach(v=>tr.append(el("td","",v))); const td=el("td");const a=el("a","","Buka bukti");a.href=route(r);a.addEventListener("click",ev=>{ev.preventDefault();openInspector(r.canonicalLetterId,a)});td.append(a);tr.append(td);tbody.append(tr); });
  }
  function renderSummary() {
    const rows=visibleRecords(), total=rows.length;
    document.getElementById("canonical-total").textContent=String(total);
    const local=rows.filter(r=>r.direction==="LOCAL_TO_VOC").length;
    document.getElementById("direction-stat").textContent=`${local}/${total}`;
    const senders=new Map(), recipients=new Map(), dyads=new Map(), recipientSets=new Map();
    rows.forEach(r=>{senders.set(r.sender,(senders.get(r.sender)||0)+1);recipients.set(r.recipient,(recipients.get(r.recipient)||0)+1);const d=`${r.sender}→${r.recipient}`;dyads.set(d,(dyads.get(d)||0)+1);if(!recipientSets.has(r.sender))recipientSets.set(r.sender,new Set());recipientSets.get(r.sender).add(r.recipient);});
    const distinctSenders=[...senders.keys()].length, maxRecipient=Math.max(0,...[...recipients.values()]);
    const topRecipient=recipients.get("Gouverneur Generael and Raden van India")||0;
    document.getElementById("sender-stat").textContent=`${distinctSenders} label pengirim`;
    document.getElementById("recipient-stat").textContent=`${topRecipient}/${total} surat · Gouverneur Generael and Raden van India`;
    document.getElementById("dyad-stat").textContent=`${dyads.size} dyad · maks. ${Math.max(0,...dyads.values())} surat per dyad`;
    document.getElementById("max-recipient-stat").textContent=`Maksimum ${Math.max(0,...[...recipientSets.values()].map(x=>x.size))} penerima unik per pengirim`;
    const state=document.getElementById("global-filter-state"); state.textContent=`Menampilkan ${total} dari 13 surat; filter diterapkan ke ringkasan, tabel, profil, jaringan, mention, dan daftar bukti.`;const inspectorState=document.getElementById("inspector-filter-state");if(inspectorState)inspectorState.textContent=`Filter saat ini: ${total} dari 13 surat${filter?` cocok dengan “${document.getElementById("mention-filter").value}”`:" (tanpa filter)"}.`;
  }
  function renderProfile(targetId, field) {
    const root = document.getElementById(targetId), subset=visibleRecords(), letters=subset.filter(r=>r[field].length), counts=new Map();
    root.classList.add("profile");
    letters.forEach(r=>r[field].forEach(x=>{if(!counts.has(x.value))counts.set(x.value,new Set());counts.get(x.value).add(r.canonicalLetterId)}));
    root.replaceChildren();
    root.append(el("p","muted",`${letters.length} surat eligible dari ${subset.length} surat pada filter saat ini; label multi-value dapat muncul bersama.`));
    if (!letters.length || !counts.size) { root.append(el("p","empty-state","Belum ada assignment yang dapat ditampilkan.")); return; }
    const countsByLetters=[...counts.entries()].map(([name,ids])=>[name,ids.size]);const max=Math.max(...countsByLetters.map(x=>x[1]));
    countsByLetters.sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0])).forEach(([name,count])=>{const isTopic=field==="approvedTopics";const row=el("div",`profile-row${isTopic?" topic-profile-row":""}`);const label=el("span",isTopic?"profile-topic-label":"",name);if(isTopic)colorTopic(row,name);row.append(label,el("span","profile-value",`${count}/${letters.length}`));const track=el("div","profile-track");const bar=el("div","profile-bar");bar.style.width=`${Math.max(2,count/max*100)}%`;bar.setAttribute("aria-hidden","true");track.setAttribute("role","img");track.setAttribute("aria-label",`${name}: ${count} dari ${letters.length} surat eligible`);track.append(bar);row.append(track);root.append(row);});
  }
  function renderMentions() {
    const root=document.getElementById("mention-results");root.replaceChildren();const map=new Map();
    visibleRecords().forEach(r=>[...r.mentionedLoci.map(x=>({...x,kind:"Lokus"})),...r.mentionedCommodities.map(x=>({...x,kind:"Komoditas"}))].forEach(x=>{const k=`${x.kind}|${x.value}`;if(!map.has(k))map.set(k,{...x,letters:[]});map.get(k).letters.push(r.canonicalLetterId);}));
    if(!map.size){root.append(el("p","empty-state","Tidak ada lokus atau komoditas yang cocok dengan filter."));return;}
    [...map.values()].sort((a,b)=>a.kind.localeCompare(b.kind)||a.value.localeCompare(b.value)).forEach(x=>{const line=el("div","mention-item");const label=el("span","",`${x.kind}: ${x.value} · ${new Set(x.letters).size} surat`);const b=el("button","","Lihat surat terkait");b.type="button";b.addEventListener("click",()=>{const r=records.find(y=>y.canonicalLetterId===x.letters[0]);if(r)openInspector(r.canonicalLetterId,b)});line.append(label,b);root.append(line);});
  }
  function renderEvidenceIndex() {
    const root=document.getElementById("evidence-index");root.replaceChildren();visibleRecords().forEach(r=>{const li=el("li");const a=el("a","",`${r.canonicalLetterId} · ${r.sender} → ${r.recipient}`);a.href=route(r);a.addEventListener("click",ev=>{ev.preventDefault();openInspector(r.canonicalLetterId,a)});li.append(a);root.append(li);});
  }
  function populateSelect(id, values) {
    const select = document.getElementById(id);
    [...new Set(values)].filter(Boolean).sort((a, b) => a.localeCompare(b, "id")).forEach(v => {
      const opt = el("option", "", v); opt.value = v; select.append(opt);
    });
  }
  function populateRegistryFilters() {
    populateSelect("filter-year", records.map(r => archiveYear(r.canonicalLetterId)));
    populateSelect("filter-source-family", records.map(r => r.sourceCorpus));
    Object.keys(DOC_UNIT_LABEL).forEach(k => { const opt = el("option", "", DOC_UNIT_LABEL[k]); opt.value = k; document.getElementById("filter-doc-unit").append(opt); });
    populateSelect("filter-sender", records.map(r => r.sender));
    populateSelect("filter-recipient", records.map(r => r.recipient));
    populateSelect("filter-toponym", records.flatMap(r => r.mentionedLoci.map(x => x.value)));
    Object.keys(TRANSLATION_LABEL).forEach(k => { if (Object.values(TRANSLATION_LINK_STATUS).includes(k)) { const opt = el("option", "", TRANSLATION_LABEL[k]); opt.value = k; document.getElementById("filter-translation").append(opt); } });
    const reviewOpt = el("option", "", "Ditinjau (B1/B2)"); reviewOpt.value = "REVIEWED_LETTER_UNIT"; document.getElementById("filter-review").append(reviewOpt);
    ["filter-year","filter-source-family","filter-doc-unit","filter-sender","filter-recipient","filter-toponym","filter-translation","filter-review"]
      .forEach(id => document.getElementById(id).addEventListener("change", renderRegistry));
    document.getElementById("registry-search-input").addEventListener("input", event => { registryFilters.q = event.target.value.trim().toLocaleLowerCase("id"); renderRegistry(); });
  }
  function registryVisibleRecords() {
    const f = registryFilters;
    f.year = document.getElementById("filter-year").value; f.family = document.getElementById("filter-source-family").value;
    f.docUnit = document.getElementById("filter-doc-unit").value; f.sender = document.getElementById("filter-sender").value;
    f.recipient = document.getElementById("filter-recipient").value; f.toponym = document.getElementById("filter-toponym").value;
    f.translation = document.getElementById("filter-translation").value; f.review = document.getElementById("filter-review").value;
    return records.filter(r => {
      if (f.q && !`${r.safeTitle} ${r.sender} ${r.recipient} ${r.mentionedLoci.map(x=>x.value).join(" ")}`.toLocaleLowerCase("id").includes(f.q)) return false;
      if (f.year && archiveYear(r.canonicalLetterId) !== f.year) return false;
      if (f.family && r.sourceCorpus !== f.family) return false;
      if (f.docUnit && docUnitType(r) !== f.docUnit) return false;
      if (f.sender && r.sender !== f.sender) return false;
      if (f.recipient && r.recipient !== f.recipient) return false;
      if (f.toponym && !r.mentionedLoci.some(x => x.value === f.toponym)) return false;
      if (f.translation && TRANSLATION_LINK_STATUS[r.canonicalLetterId] !== f.translation) return false;
      if (f.review && f.review !== "REVIEWED_LETTER_UNIT") return false;
      return true;
    });
  }
  function renderRegistry() {
    const root = document.getElementById("registry-cards"); root.replaceChildren();
    const rows = registryVisibleRecords();
    document.getElementById("registry-result-count").textContent = `${rows.length} dari ${records.length} surat ditampilkan.`;
    if (!rows.length) { root.append(el("p", "empty-state", "Tidak ada surat yang cocok dengan filter ini.")); return; }
    rows.forEach(r => {
      const card = el("article", "registry-card");
      card.append(el("h3", "", r.safeTitle));
      const dl = el("dl", "registry-card-fields");
      const year = archiveYear(r.canonicalLetterId);
      [["Tanggal", r.letterDateAsWritten === "NOT_STATED_IN_B1" || r.letterDateRole?.includes("NOT_STATED") || r.letterDateRole?.includes("UNSTATED") ? "Tidak dinyatakan" : r.letterDateAsWritten],
       ["Keluarga sumber", r.sourceCorpus], ["Pengirim", r.sender], ["Penerima", r.recipient],
       ["Bentuk dokumenter", DOC_UNIT_LABEL[docUnitType(r)]],
       ["Status terjemahan", TRANSLATION_LABEL[TRANSLATION_LINK_STATUS[r.canonicalLetterId]] || "Tidak dinyatakan"],
       ["Petikan sumber", r.sourceObjectId], ["Locator", r.sourceLocator], ["Status review", "Surat ditinjau (B1/B2)"]]
        .forEach(([k, v]) => dl.append(el("dt", "", k), el("dd", "", v || "Tidak dinyatakan")));
      card.append(dl);
      const actions = el("div", "registry-card-actions");
      const openBtn = el("button", "btn-dir", "Buka surat"); openBtn.type = "button"; openBtn.addEventListener("click", () => openInspector(r.canonicalLetterId, openBtn));
      const evidenceLink = el("a", "btn-dir", "Buka bukti"); evidenceLink.href = route(r);
      evidenceLink.addEventListener("click", ev => { ev.preventDefault(); openInspector(r.canonicalLetterId, evidenceLink); });
      actions.append(openBtn, evidenceLink);
      card.append(actions);
      root.append(card);
    });
  }
  function assignmentSection(heading, items) {
    const section=el("section");section.append(el("h3","",heading));
    if(!items.length){section.append(el("p","muted","Tidak ada assignment disetujui."));return section;}
    const ul=el("ul","assignment-list");items.forEach(x=>{const li=el("li");li.append(document.createTextNode(x.value));li.append(el("span","locator",`${x.assignmentId} · ${x.sourceEvidenceId} · ${x.sourcePointer}`));ul.append(li);});section.append(ul);return section;
  }
  async function openInspector(id, source) {
    const record=records.find(r=>r.canonicalLetterId===id); if(!record)return;
    if(inspector.getAttribute("aria-hidden")==="false" && selectedId===id)return;
    trigger=source||document.activeElement;savedScroll=window.scrollY;selectedId=id;
    syncSelectionVisuals();
    title.textContent="Memuat catatan bukti…";content.replaceChildren(el("p","muted","Mengambil payload read-only dari route lokal."));directLink.hidden=true;
    const isModal = modalInspector();
    inspector.inert=false;inspector.setAttribute("aria-hidden","false");panel.setAttribute("aria-modal",String(isModal));networkSection.classList.add("inspector-open");
    if (isModal) { setModalBackgroundInert(true); document.body.classList.add("modal-inspector-open"); }
    document.body.classList.add("inspector-open");panel.focus({preventScroll:true});
    try {
      const response=await fetch(`${route(record)}?format=json`,{headers:{Accept:"application/json"},credentials:"same-origin"});
      if(!response.ok)throw new Error(`HTTP ${response.status}`);
      const data=await response.json();title.textContent=data.safeTitle;content.replaceChildren();
      const tanggalVal=(data.letterDateAsWritten&&!/NOT_STATED|UNKNOWN/.test(data.letterDateAsWritten))?data.letterDateAsWritten:"Tidak dinyatakan";
      const overview=el("section");overview.append(el("h3","",data.canonicalLetterId));const dl=el("dl");[["Sumber",data.sourceCorpus],["Tanggal",tanggalVal],["Pengirim",data.sender],["Penerima",data.recipient],["Bentuk dokumenter",DOC_UNIT_LABEL[docUnitType(data)]],["Arah",data.directionDisplay],["Kecukupan isi",data.contentSufficiency],["Source object",data.sourceObjectId],["Lokator sumber",data.sourceLocator]].forEach(([k,v])=>{dl.append(el("dt","",k),el("dd","",v||"Tidak dinyatakan"));});overview.append(dl);content.append(overview);
      content.append(assignmentSection("Topik disetujui",data.approvedTopics),assignmentSection("Tindak tutur disetujui",data.approvedSpeechActs),assignmentSection("Tindakan yang diminta",data.approvedRequestedActions));

      const roleSection=el("section");roleSection.append(el("h3","","Pengirim dan penerima: bukti"));
      const roleDl=el("dl");[["Pengirim",data.sender,data.senderIdentityStatus],["Penerima",data.recipient,data.recipientIdentityStatus]].forEach(([k,v,status])=>{roleDl.append(el("dt","",k),el("dd","",`${v} (${status||"Tidak dinyatakan"})`));});roleSection.append(roleDl);
      const otherRoles=el("p","muted","Peran lain pada korpus ini tidak dinyatakan sumber (bukan hasil inferensi):");roleSection.append(otherRoles);
      const roleList=el("ul","role-not-stated-list");ROLE_ROWS.forEach(([label])=>{const li=el("li","",`${label}: `);li.append(el("code","","Tidak dinyatakan dalam sumber"));roleList.append(li);});roleSection.append(roleList);
      content.append(roleSection);

      const excerptSection=el("section");excerptSection.append(el("h3","","Petikan sumber"));
      excerptSection.append(el("p","",data.excerptMinimum?`“${data.excerptMinimum}”`:"Tidak dinyatakan"));
      excerptSection.append(el("p","muted",`Lokator lengkap: ${data.sourceLocator||"Tidak dinyatakan"}. Teks sumber penuh dibaca pada lokator ini, tidak disalin ulang di sini.`));
      content.append(excerptSection);

      const toponymSection=el("section");toponymSection.append(el("h3","","Tempat"));
      if(data.mentionedLoci&&data.mentionedLoci.length){const ul=el("ul");data.mentionedLoci.forEach(x=>{const li=el("li");li.append(document.createTextNode(x.value));li.append(el("span","locator",` · ${x.sourcePointer||""}`));ul.append(li);});toponymSection.append(ul);}
      else toponymSection.append(el("p","muted","Tidak ada mention tempat pada surat ini."));
      content.append(toponymSection);

      const actorSection=el("section");actorSection.append(el("h3","","Aktor yang disebut"));
      if(data.mentionedActors&&data.mentionedActors.length){const ul=el("ul");data.mentionedActors.forEach(x=>{const li=el("li");li.append(document.createTextNode(x.value));li.append(el("span","locator",` · ${x.sourcePointer||""}`));ul.append(li);});actorSection.append(ul);}
      else actorSection.append(el("p","muted","Tidak ada aktor yang disebut pada filter ini."));
      content.append(actorSection);

      const translationSection=el("section");translationSection.append(el("h3","","Terjemahan"));
      const trStatus=TRANSLATION_LINK_STATUS[data.canonicalLetterId];
      translationSection.append(el("p","",TRANSLATION_LABEL[trStatus]||"Tidak dinyatakan"));
      if(trStatus==="DEFER_CROSSWALK_UNRESOLVED")translationSection.append(el("p","boundary-note","Terjemahan tersedia pada passage gabungan, tetapi batas terjemahan per surat belum dapat dipisahkan secara aman."));
      content.append(translationSection);

      const eventSection=el("section");eventSection.append(el("h3","","Peristiwa terkait"),el("p","",data.relatedEvent||"NOT_APPLICABLE_NO_REVIEWED_RELATION"));content.append(eventSection);

      [["Representasi",data.representationNote],["Batas interpretasi",data.uncertaintyNote],["Catatan kritis",data.archivalMediationNote]].forEach(([h,t])=>{const s=el("section");s.append(el("h3","",h),el("p","",t));content.append(s);});

      const provenanceSection=el("section");provenanceSection.append(el("h3","","Asal dan riwayat data"));
      const batch=data.sourceCorpus==="Generale Missiven"?"Batch B2 (Generale Missiven, diunitisasi)":"Batch B1 (Daghregister)";
      provenanceSection.append(el("p","",`Surat ini diadjudikasi melalui ${batch} dan diverifikasi ulang terhadap manifest paket terminal sebelum ditampilkan. Status review: ditinjau (B1/B2), bukan kandidat yang belum diputuskan.`));
      content.append(provenanceSection);
      content.append(el("p","boundary-note","Assignment yang disetujui merangkum isi yang dilokasikan; penyebutan tidak membuktikan hasil, pemenuhan permintaan, atau representasi historis yang lebih luas."));const filterSection=el("section");filterSection.append(el("h3","","Filter dan denominator"),el("p","",`${visibleRecords().length} dari 13 surat sedang ditampilkan pada daftar.`));const filterState=el("p","muted",filter?`Filter aktif: ${document.getElementById("mention-filter").value}`:"Tanpa filter");filterState.id="inspector-filter-state";filterSection.append(filterState);content.append(filterSection);

      const techDetails=el("details","tech-panel");techDetails.append(el("summary","","Detail teknis"));
      const techDl=el("dl");[["canonicalLetterId",data.canonicalLetterId],["sourceObjectId",data.sourceObjectId],["sourceEvidenceId",data.sourceEvidenceId],["sourcePackageManifestSha256","b29aa45cbdc6f41f86f495efde5fbcfd35f6a9734bfff3ad62fa7c7396a700a8"],["reviewDecisionKey",`REVIEW:${data.canonicalLetterId}`]].forEach(([k,v])=>{techDl.append(el("dt","",k),el("dd","",v||""));});techDetails.append(techDl);content.append(techDetails);

      directLink.href=route(record);directLink.hidden=false;
    } catch (error) { content.replaceChildren(el("p","empty-state",`Detail bukti tidak dapat dimuat (${error.message}). Gunakan tautan halaman bukti.`));directLink.href=route(record);directLink.hidden=false; }
  }
  function closeInspector() {
    if(inspector.getAttribute("aria-hidden")==="true")return;
    const wasModal = panel.getAttribute("aria-modal")==="true";
    inspector.setAttribute("aria-hidden","true");panel.setAttribute("aria-modal","false");inspector.inert=true;networkSection.classList.remove("inspector-open");document.body.classList.remove("inspector-open","modal-inspector-open");
    if (wasModal) setModalBackgroundInert(false);
    window.scrollTo({left:0,top:savedScroll,behavior:"instant"});if(trigger?.isConnected)trigger.focus({preventScroll:true});
    syncSelectionVisuals();
  }
  inspector.querySelectorAll("[data-inspector-close]").forEach(x=>x.addEventListener("click",closeInspector));
  document.addEventListener("keydown",event=>{
    if(inspector.getAttribute("aria-hidden")==="false"){
      if(event.key==="Escape"){event.preventDefault();closeInspector();return;}
      if(event.key==="Tab" && inspector.getAttribute("aria-modal")==="true") {const focusables=[...panel.querySelectorAll('a[href],button:not([disabled]),[tabindex="0"]')].filter(x=>!x.hidden);if(!focusables.length)return;const first=focusables[0],last=focusables.at(-1);if(event.shiftKey&&(document.activeElement===first||document.activeElement===panel)){event.preventDefault();last.focus()}else if(!event.shiftKey&&(document.activeElement===last||document.activeElement===panel)){event.preventDefault();first.focus()}}
    }
  });
  document.querySelectorAll("[data-layer]").forEach(input=>input.addEventListener("change",renderNetwork));
  document.getElementById("mention-filter").addEventListener("input",event=>{filter=event.target.value.trim().toLocaleLowerCase("id");renderNetwork();renderTable();renderMentions();renderSummary();renderProfile("topic-profile","approvedTopics");renderProfile("speech-profile","approvedSpeechActs");renderProfile("request-profile","approvedRequestedActions");renderEvidenceIndex();});
  document.getElementById("clear-filter").addEventListener("click",()=>{const input=document.getElementById("mention-filter");input.value="";filter="";renderNetwork();renderTable();renderMentions();renderSummary();renderProfile("topic-profile","approvedTopics");renderProfile("speech-profile","approvedSpeechActs");renderProfile("request-profile","approvedRequestedActions");renderEvidenceIndex();input.focus();});
  fetch(endpoint,{credentials:"same-origin",headers:{Accept:"application/json"}}).then(response=>{if(!response.ok)throw new Error(`HTTP ${response.status}`);return response.json()}).then(data=>{
    if(data.canonicalLetterCount!==13||data.networkNodeCount!==230||data.networkEdgeCount!==340)throw new Error("Runtime reconciliation mismatch");records=data.records;networkNodes=data.networkNodes;networkEdges=data.networkEdges;prepareTopicColors(records);
    renderNetwork();renderTable();renderSummary();renderProfile("topic-profile","approvedTopics");renderProfile("speech-profile","approvedSpeechActs");renderProfile("request-profile","approvedRequestedActions");renderMentions();renderEvidenceIndex();
    populateRegistryFilters();renderRegistry();
  }).catch(error=>{shell.replaceChildren(el("p","empty-state",`Data korpus tidak dapat dimuat: ${error.message}`));});
})();
