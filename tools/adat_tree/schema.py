"""Validator skema pohon adat (adat_tree/1). Stdlib murni, tanpa efek samping.

Prinsip: TitleLine = garis gelar (BUKAN orang). Orang hanya muncul sebagai Holder (pemegang pada satu waktu).
Sisi kerabat hanya antar Holder; satu-satunya sisi Holder-TitleLine adalah SUCCESSION_WITHIN_KIN.
Istilah kerabat Belanda adalah lapisan sumber (L1), bukan silsilah adat terkonfirmasi.

validate(doc) -> list[str]; tiap galat berbentuk "KODE: pesan". Daftar kosong = lolos."""
import json
import re

SCHEMA_ID = "adat_tree/1"
LAYERS = {"LOCAL_GELAR", "L1_VOC_EXONYM", "ACEH_OFFICE_OBSERVED"}   # ACEH_OFFICE_OBSERVED = jabatan wakil raja Aceh di pantai (bukan gelar adat, bukan eksonim VOC)
HOLDER_MODELS = {"UNKNOWN_SUCCESSIVE_HOLDERS", "KNOWN_SUCCESSION"}
HOLDER_KINDS = {"TITLED_AT_TIME", "COLLECTIVE_SPEAKER", "UNNAMED_RELATIVE", "UNNAMED_SPEAKER", "NAMED_UNBOUND", "EUROPEAN_BESTOWED"}   # EUROPEAN_BESTOWED = orang Eropa yang disebut diberi gelar/nama oleh penguasa lokal; bukan pemegang adat; title_line_id null
LINK_TYPES = {"POSSIBLE_SAME_HOLDER"}
IDENTITY_STATUSES = {"UNRESOLVED", "CANDIDATE", "CONFIRMED"}
RELATIONS = {"PARENT_CHILD", "SIBLING", "SUCCESSION_WITHIN_KIN", "MARRIAGE_ALLIANCE", "UNCLE_NEPHEW", "OTHER"}
CONFIDENCES = {"HIGH", "MEDIUM", "LOW"}
LINEAGE_DIRECTIONS = {"MATRILINEAL", "PATRILINEAL", "UNSPECIFIED"}
GLOSS_STATUSES = {"HYPOTHESIS_RESEARCHER", "SOURCE_STATED", "CANDIDATE_READING"}   # CANDIDATE_READING = usulan pembacaan (bukan glosa peneliti, bukan pernyataan sumber)
CAVEAT_TERMS = {"soon", "zoon", "dochter"}
ALIAS_SCOPE = "HOLDER_AT_TIME"
POLITIES = {"MINANGKABAU", "BAYANG", "INDRAGIRI", "INDRAPURA", "BANDAR_X", "SUNGAI_PAGU", "PADANG", "OTHER", "ACEH"}
STRUCT_EDGE_KINDS = {"MEMBAWAHI", "ASAL_USUL_WILAYAH", "RANTAU_PENGARUH"}
SEAT_DESIGNATIONS = {"DESIGNASI_TOPONIMIK", "JABATAN_ADAT_BERTEMPAT"}   # kursi: disebut menurut tempat, atau jabatan adat yang melekat pada tempat; bukan orang   # bukan relasi kerabat; ASAL_USUL_WILAYAH hanya antar struktur
UNCLE_NEPHEW_TERMS_NEED_CORROBORATION = 2
_PERIOD = re.compile(r"^(\d{4})(?:-(\d{4}))?$")
_VOLUME = re.compile(r"^(?:DR\d{3,4}(?:-\d{4})?|CD[2-6]|GM\d{2}|LIT-WESTENENK|LIT-NETSCHER1881|NA\d{4})$")  # NAnnnn = arsip Nationaal Archief (inventaris nnnn, mis. NA8488 = 1.04.02 inv. 8488); DR166 = Dagh-Register 1661; CD2-CD6; GMnn = Generale Missiven (letter_id, atau berkas teks volume yang cocok)


def _s(x):
    return isinstance(x, str) and x.strip() != ""


def period_range(p):
    m = _PERIOD.match(p) if isinstance(p, str) else None
    if not m:
        return None
    a = int(m.group(1)); b = int(m.group(2) or a)
    return (a, b) if a <= b else None


_GM_FILE = re.compile(r"^docs/GM/(?:GeneraleMissiven_(\d{1,2})\.md|GLOBALISE/GM_(\d{1,2})\.txt)$")  # teks GM per volume (Coolhaas; transkripsi GLOBALISE)


def _gm_ok(loc):
    """GM sah bila ada letter_id (CSV surat) atau berkas teks volume yang nomornya sama dengan volume."""
    if _s(loc.get("letter_id")):
        return True
    m = _GM_FILE.match(loc.get("file") or "")
    return bool(m) and int(m.group(1) or m.group(2)) == int(loc["volume"][2:])


def _locator_ok(loc):
    return (isinstance(loc, dict) and isinstance(loc.get("volume"), str) and _VOLUME.match(loc["volume"])
            and (not loc["volume"].startswith("GM") or _gm_ok(loc))
            and (loc["volume"] != "LIT-WESTENENK" or loc.get("file") == "docs/westenenk_nagari.md")
            and (loc["volume"] != "LIT-NETSCHER1881" or loc.get("file") == "docs/Padang in het laatst der XVIIIe.md")
            and _s(loc.get("file")) and isinstance(loc.get("line_start"), int) and isinstance(loc.get("line_end"), int)
            and not isinstance(loc["line_start"], bool) and 1 <= loc["line_start"] <= loc["line_end"])


def _ev_ok(e):
    return isinstance(e, dict) and _s(e.get("quote")) and _locator_ok(e.get("locator"))


def validate(doc, allow_confirmed=False):
    errs = []
    add = lambda code, msg: errs.append(f"{code}: {msg}")
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA_ID:
        return [f"E_SCHEMA: schema harus {SCHEMA_ID}"]
    if "persons" in doc or "people" in doc:
        add("E_PERSON_FROM_TITLE", "tidak ada simpul orang di luar Holder (kunci persons/people ditolak)")

    ids = {}

    def reg(kind, i):
        if not _s(i):
            add("E_REF_MISSING", f"{kind} tanpa id")
        elif i in ids:
            add("E_DUP_ID", i)
        else:
            ids[i] = kind

    tls = doc.get("title_lines", []); hs = doc.get("holders", []); kes = doc.get("kin_edges", [])
    als = doc.get("alias_statements", []); pns = doc.get("place_notes", [])
    strs = doc.get("structures", []) or []; seats = doc.get("seats", []) or []; ses = doc.get("structure_edges", []) or []
    for t in tls:
        reg("TITLE_LINE", t.get("title_line_id"))
        if not (_s(t.get("title_line_id")) and t["title_line_id"].startswith("TITLE:")):
            add("E_REF_MISSING", f"title_line_id harus berawalan TITLE: ({t.get('title_line_id')})")
        if t.get("layer") not in LAYERS:
            add("E_ENUM", f"layer {t.get('layer')!r}")
        if t.get("holder_model") not in HOLDER_MODELS:
            add("E_ENUM", f"holder_model {t.get('holder_model')!r}")
        if not _s(t.get("label")) or not t.get("source_forms"):
            add("E_REF_MISSING", f"label/source_forms kosong ({t.get('title_line_id')})")
        if t.get("individual_identity_claimed") is not False:
            add("E_PERSON_FROM_TITLE", f"{t.get('title_line_id')}: garis gelar tidak boleh mengklaim identitas individu")
    tl_by_id = {t.get("title_line_id"): t for t in tls}
    for t in tls:
        if "exonym_of" in t:
            tgt = tl_by_id.get(t["exonym_of"])
            if t.get("layer") != "L1_VOC_EXONYM":
                add("E_EXONYM_LAYER", f"{t.get('title_line_id')}: exonym_of hanya untuk lapisan L1_VOC_EXONYM")
            if tgt is None:
                add("E_REF_MISSING", f"{t.get('title_line_id')}: exonym_of menunjuk TitleLine yang tidak ada ({t['exonym_of']!r})")
            elif tgt.get("layer") != "LOCAL_GELAR":
                add("E_EXONYM_LAYER", f"{t.get('title_line_id')}: target exonym_of harus garis LOCAL_GELAR")
    for h in hs:
        reg("HOLDER", h.get("holder_id"))
    for k in kes:
        reg("KIN_EDGE", k.get("edge_id"))
    for a in als:
        reg("ALIAS", a.get("alias_id"))
    for p in pns:
        reg("PLACE_NOTE", p.get("place_note_id"))
    for x in strs:
        reg("STRUCTURE", x.get("structure_id"))
    for x in seats:
        reg("SEAT", x.get("seat_id"))
    for x in ses:
        reg("STRUCT_EDGE", x.get("edge_id"))

    holder_by_id = {h.get("holder_id"): h for h in hs}
    for h in hs:
        hid = h.get("holder_id")
        if h.get("holder_kind") not in HOLDER_KINDS:
            add("E_ENUM", f"{hid} holder_kind {h.get('holder_kind')!r}")
        st = h.get("identity_status")
        if st not in IDENTITY_STATUSES:
            add("E_ENUM", f"{hid} identity_status {st!r}")
        if st == "CONFIRMED" and not allow_confirmed:
            add("E_HOLDER_CONFIRMED", f"{hid}: Holder tidak boleh CONFIRMED")
        pr = period_range(h.get("period"))
        if pr is None:
            add("E_ENUM", f"{hid} period {h.get('period')!r}")
        titled = h.get("holder_kind") == "TITLED_AT_TIME"
        tid = h.get("title_line_id")
        if titled:
            if ids.get(tid) != "TITLE_LINE":
                add("E_PERSON_FROM_TITLE", f"{hid}: Holder bergelar harus terikat ke TitleLine yang ada ({tid!r})")
            if not h.get("evidence") or not all(_ev_ok(e) for e in h["evidence"]):
                add("E_PERSON_FROM_TITLE", f"{hid}: Holder tanpa bukti kutipan+locator bukan pemegang sah")
        elif tid is not None:
            add("E_ENUM", f"{hid}: holder_kind non-gelar harus title_line_id null")
        if h.get("holder_kind") in ("NAMED_UNBOUND", "EUROPEAN_BESTOWED") and (not h.get("evidence") or not all(_ev_ok(e) for e in h["evidence"])):
            add("E_NAMED_NO_EVIDENCE", f"{hid}: nama dalam sumber tanpa garis gelar wajib bukti kutipan+locator")
        if not _s(h.get("source_form")):
            add("E_REF_MISSING", f"{hid} tanpa source_form")
        if "polity" in h and h["polity"] not in POLITIES:
            add("E_ENUM", f"{hid} polity {h.get('polity')!r}")
        if tid and (tl_by_id.get(tid) or {}).get("multi_polity") is True and "polity" not in h:
            add("E_POLITY_REQUIRED", f"{hid}: garis gelar multi_polity ({tid}) mewajibkan polity pada Holder")
        bindings = [(tid, pr)] if titled and pr else []
        for b in h.get("additional_bindings", []) or []:
            br = period_range(b.get("period"))
            if ids.get(b.get("title_line_id")) != "TITLE_LINE" or br is None:
                add("E_REF_MISSING", f"{hid}: additional_bindings tidak valid {b!r}")
                continue
            bindings.append((b["title_line_id"], br))
        for i in range(len(bindings)):
            for j in range(i + 1, len(bindings)):
                (t1, r1), (t2, r2) = bindings[i], bindings[j]
                if r1[0] <= r2[1] and r2[0] <= r1[1] and t1 != t2:
                    add("E_HOLDER_MULTI_BINDING", f"{hid}: {t1} dan {t2} berimpit pada periode")

    for x in strs:
        if not _s(x.get("structure_id")) or not x["structure_id"].startswith("STRUCT:") or not _s(x.get("label")):
            add("E_REF_MISSING", f"{x.get('structure_id')}: struktur harus berawalan STRUCT: dan berlabel")
        if not x.get("evidence") or not all(_ev_ok(e) for e in x["evidence"]):
            add("E_REF_MISSING", f"{x.get('structure_id')}: bukti kutipan+locator wajib")
    for x in seats:
        sid = x.get("seat_id")
        if x.get("designation_kind") not in SEAT_DESIGNATIONS or x.get("individual_identity_claimed") is not False:
            add("E_SEAT_AS_TITLE", f"{sid}: kursi hanya penyebutan menurut tempat, bukan gelar atau orang")
        if ids.get(x.get("structure_id")) != "STRUCTURE":
            add("E_REF_MISSING", f"{sid}: structure_id tidak ada ({x.get('structure_id')!r})")
        if x.get("gloss_status") not in (None, "HYPOTHESIS_RESEARCHER", "SOURCE_STATED"):
            add("E_ENUM", f"{sid} gloss_status {x.get('gloss_status')!r}")
        if not x.get("evidence") or not all(_ev_ok(e) for e in x["evidence"]):
            add("E_REF_MISSING", f"{sid}: bukti kutipan+locator wajib")
    for x in ses:
        eid = x.get("edge_id")
        if x.get("kind") not in STRUCT_EDGE_KINDS:
            add("E_ENUM", f"{eid} kind {x.get('kind')!r}")
        if x.get("confidence") not in CONFIDENCES:
            add("E_ENUM", f"{eid} confidence {x.get('confidence')!r}")
        if not _s(x.get("quote")) or not _locator_ok(x.get("locator")):
            add("E_STRUCT_EDGE_NO_QUOTE", f"{eid}: kutipan dan locator wajib")
        a, b = x.get("from_id"), x.get("to_id")
        ka, kb = ids.get(a), ids.get(b)
        if ka is None or kb is None:
            add("E_REF_MISSING", f"{eid}: endpoint tidak ada ({a!r}, {b!r})")
            continue
        if x.get("kind") == "ASAL_USUL_WILAYAH" and not (ka == "STRUCTURE" and kb == "STRUCTURE"):
            add("E_STRUCT_EDGE_ENDPOINT", f"{eid}: ASAL_USUL_WILAYAH hanya antar struktur")
        if x.get("kind") == "MEMBAWAHI" and not (ka == "HOLDER" and kb in ("HOLDER", "SEAT")):
            add("E_STRUCT_EDGE_ENDPOINT", f"{eid}: MEMBAWAHI hanya dari Holder ke Holder atau Kursi")
        if x.get("kind") == "RANTAU_PENGARUH" and not (ka == "SEAT" and kb == "STRUCTURE"):
            add("E_STRUCT_EDGE_ENDPOINT", f"{eid}: RANTAU_PENGARUH hanya dari Kursi ke Struktur")

    pc_edges = []
    for k in kes:
        eid = k.get("edge_id")
        if k.get("relation_type") not in RELATIONS:
            add("E_ENUM", f"{eid} relation_type {k.get('relation_type')!r}")
        if k.get("confidence") not in CONFIDENCES:
            add("E_ENUM", f"{eid} confidence {k.get('confidence')!r}")
        if not _s(k.get("quote")):
            add("E_KIN_NO_QUOTE", eid)
        if not _locator_ok(k.get("locator")):
            add("E_KIN_NO_LOCATOR", eid)
        if k.get("attested_by_source") is not True:
            add("E_KIN_NOT_ATTESTED", eid)
        if not _s(k.get("kin_term_source")):
            add("E_REF_MISSING", f"{eid} tanpa kin_term_source")
        term = (k.get("kin_term_source") or "").strip().lower()
        if term in CAVEAT_TERMS and not _s(k.get("interpretation_caveat")):
            add("E_CAVEAT_MISSING", f"{eid}: istilah {term!r} wajib interpretation_caveat")
        if "lineage_direction" in k:
            okdir = (k["lineage_direction"] in LINEAGE_DIRECTIONS and k.get("lineage_direction_attested") is True
                     and _s(k.get("lineage_direction_quote")))
            if not okdir:
                add("E_LINEAGE_DIRECTION_UNATTESTED", f"{eid}: lineage_direction hanya jika sumber menyatakan (attested+quote)")
        if k.get("relation_type") == "UNCLE_NEPHEW":
            corr = [c for c in (k.get("corroboration") or []) if _ev_ok(c)]
            if len(corr) < UNCLE_NEPHEW_TERMS_NEED_CORROBORATION:
                add("E_UNCLE_NEPHEW_SINGLE_TERM", f"{eid}: kemenakan/mamak tidak boleh dari satu kata; perlu >=2 kutipan korroborasi")
        a, b = k.get("from_id"), k.get("to_id")
        ka, kb = ids.get(a), ids.get(b)
        if ka is None or kb is None:
            add("E_REF_MISSING", f"{eid}: endpoint tidak ada ({a!r}, {b!r})")
            continue
        if ka == "TITLE_LINE" and kb == "TITLE_LINE":
            add("E_KIN_TITLELINE_TITLELINE", f"{eid}: tidak ada sisi kerabat antar TitleLine")
        elif "TITLE_LINE" in (ka, kb):
            other = kb if ka == "TITLE_LINE" else ka
            if other != "HOLDER" or k.get("relation_type") != "SUCCESSION_WITHIN_KIN":
                add("E_KIN_TITLELINE_ENDPOINT", f"{eid}: sisi ke TitleLine hanya SUCCESSION_WITHIN_KIN dari/ke Holder")
        elif ka != "HOLDER" or kb != "HOLDER":
            add("E_KIN_BAD_ENDPOINT", f"{eid}: endpoint harus Holder")
        if k.get("relation_type") == "PARENT_CHILD":
            pc_edges.append((a, b))

    # siklus PARENT_CHILD (DFS iteratif; self-loop termasuk)
    adj = {}
    for a, b in pc_edges:
        adj.setdefault(a, []).append(b)
    state = {}
    cyc = False
    for root in list(adj):
        if state.get(root) or cyc:
            continue
        stack = [(root, iter(adj.get(root, [])))]
        state[root] = 1
        while stack and not cyc:
            n, it = stack[-1]
            for m in it:
                if state.get(m) == 1:
                    cyc = True
                    break
                if not state.get(m):
                    state[m] = 1
                    stack.append((m, iter(adj.get(m, []))))
                    break
            else:
                state[n] = 2
                stack.pop()
    if cyc:
        add("E_PC_CYCLE", "siklus PARENT_CHILD")

    for a in als:
        aid = a.get("alias_id")
        if a.get("scope") != ALIAS_SCOPE or a.get("holder_id") not in holder_by_id:
            add("E_ALIAS_SCOPE", f"{aid}: scope harus {ALIAS_SCOPE} dan menunjuk satu Holder")
        if not isinstance(a.get("alias_forms"), list) or len(a["alias_forms"]) < 2:
            add("E_REF_MISSING", f"{aid}: alias_forms minimal 2")
        if not a.get("evidence") or not all(_ev_ok(e) for e in a["evidence"]):
            add("E_REF_MISSING", f"{aid}: bukti kutipan+locator wajib")

    for lk in doc.get("holder_links", []) or []:
        lid = lk.get("link_id")
        if lk.get("link_type") not in LINK_TYPES:
            add("E_ENUM", f"{lid} link_type {lk.get('link_type')!r}")
        a, b = lk.get("a"), lk.get("b")
        if a not in holder_by_id or b not in holder_by_id:
            add("E_REF_MISSING", f"{lid}: Holder tidak ada ({a!r}, {b!r})")
        elif a == b:
            add("E_HOLDER_LINK", f"{lid}: tautan ke diri sendiri")
        if lk.get("status") != "CANDIDATE":
            add("E_HOLDER_LINK", f"{lid}: tautan pemegang hanya berstatus CANDIDATE (bukan identitas)")

    for p in pns:
        pid = p.get("place_note_id")
        gs = p.get("gloss_status")
        if gs not in GLOSS_STATUSES and gs != "CONFIRMED":
            add("E_ENUM", f"{pid} gloss_status {gs!r}")
        if gs == "CONFIRMED" or (p.get("hypothesis") is True and p.get("confirmed") is True):
            add("E_HYPOTHESIS_CONFIRMED", f"{pid}: hipotesis peneliti tidak boleh CONFIRMED")
        if not p.get("evidence") or not all(_ev_ok(e) for e in p["evidence"]):
            add("E_REF_MISSING", f"{pid}: bukti kutipan+locator wajib")
    return errs


def canonical_dumps(doc):
    """Serialisasi deterministik (kunci terurut, UTF-8, newline akhir)."""
    return json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
