"""Perapian bacaan HTR dengan kamus. HASIL UKUR (10 Des 2026, 500 halaman ground truth): KOREKSI OTOMATIS MERUGIKAN (presisi 22%, bersih -437 token);
bahkan pengaturan terbaik hanya +21 dari 80.402 token. Jangan dipakai untuk menimpa teks. Yang berguna: flag_tokens (penanda ragu; 43% presisi, ±9x dasar).
Teks asli TIDAK pernah ditimpa: hasilnya 'usulan' (jarak edit 1, kandidat dari leksikon edisi cetak yang bersih).
Dilindungi: nama setelah kata peran (radja, panglima, ...) dan token berhuruf kapital di tengah baris. Mutu diukur pada ground truth (eval_clean.py)."""
import re
from collections import Counter

TOKEN = re.compile(r"[A-Za-zà-ÿ]+")
ALPHABET = "abcdefghijklmnopqrstuvwxyz"
ROLE_WORDS = {"radja", "radia", "radjas", "ponglou", "pongelou", "pounglou", "ponglous", "pounglous", "panglima", "pangelima", "regent", "regenten", "sulthan", "sultan",
              "sutan", "orangkaya", "orangkaija", "orancaija", "orancaya", "bandhara", "bendahara", "datou", "datu", "dato", "mantri", "mantrij", "mentri", "koning", "coninck", "pangeran"}


def build_lexicon(texts):
    lex = Counter()
    for t in texts:
        for m in TOKEN.finditer(t):
            w = m.group(0).lower()
            if len(w) >= 3:
                lex[w] += 1
    return lex


def edits1(word):
    """Semua string berjarak satu penyuntingan (hapus, tukar bersebelahan, ganti, sisip), tanpa kata itu sendiri."""
    splits = [(word[:i], word[i:]) for i in range(len(word) + 1)]
    out = {a + b[1:] for a, b in splits if b}
    out |= {a + b[1] + b[0] + b[2:] for a, b in splits if len(b) > 1}
    out |= {a + c + b[1:] for a, b in splits if b for c in ALPHABET}
    out |= {a + c + b for a, b in splits for c in ALPHABET}
    out.discard(word)
    return out


def suggest(token, lex, min_freq=20, margin=3.0, min_len=4):
    """Satu usulan (jarak 1) atau None. Syarat: token tidak dikenal, panjang >= min_len, kandidat frekuensi >= min_freq, dan kandidat teratas
    paling sedikit `margin` kali lebih sering daripada kandidat kedua (kalau tidak, ambigu)."""
    w = token.lower()
    if len(w) < min_len or lex.get(w, 0) >= 2:
        return None
    cands = sorted(((lex[c], c) for c in edits1(w) if lex.get(c, 0) >= min_freq), reverse=True)
    if not cands:
        return None
    if len(cands) > 1 and cands[0][0] < margin * cands[1][0]:
        return None
    return {"dari": token, "ke": cands[0][1], "jarak": 1, "frek_ke": cands[0][0]}


def _match_case(src, dst):
    return dst[:1].upper() + dst[1:] if src[:1].isupper() else dst


def clean_line(line, lex, **kw):
    usulan, parts, last, prev_word, toks = [], [], 0, "", []
    first = True
    for m in TOKEN.finditer(line):
        tok = m.group(0)
        is_name = (tok[:1].isupper() and not first) or prev_word in ROLE_WORDS
        s = None if is_name else suggest(tok, lex, **kw)
        parts.append(line[last:m.start()])
        if s:
            s = dict(s, ke=_match_case(tok, s["ke"]))
            usulan.append(s)
            parts.append(s["ke"])
            toks.append((tok, s["ke"]))
        else:
            parts.append(tok)
            toks.append((tok, None))
        last, first, prev_word = m.end(), False, tok.lower()
    parts.append(line[last:])
    return {"asli": line, "usulan": usulan, "rapi": "".join(parts), "token": toks}


def score_pairs(pairs):
    """pairs: (token HTR, koreksi atau None, token ground truth). diubah = koreksi yang berbeda dari HTR."""
    diubah = benar = salah = merugikan = 0
    for htr, corr, gt in pairs:
        if corr is None or corr == htr:
            continue
        diubah += 1
        if corr == gt:
            benar += 1
        elif htr == gt:
            merugikan += 1
        else:
            salah += 1
    return {"diubah": diubah, "benar": benar, "salah": salah, "merugikan": merugikan, "presisi": benar / diubah if diubah else 0.0, "bersih": benar - merugikan}


def flag_tokens(line, lex, local_freq, min_len=4, max_local=1):
    """Tandai token yang perlu dicek pada scan: tak ada di kamus (frek < 2) DAN jarang dalam inventaris yang sama (<= max_local).
    Terukur pada ground truth: 3,4% token ditandai, 43% di antaranya salah menurut tangan (dasar 4,8%). Tidak mengubah teks."""
    out, prev = [], ""
    for m in TOKEN.finditer(line):
        tok = m.group(0)
        w = tok.lower()
        if len(w) >= min_len and lex.get(w, 0) < 2 and local_freq.get(w, 0) <= max_local:
            out.append({"token": tok, "alasan": "tak_di_kamus_dan_jarang_di_inventaris", "mungkin_nama": prev in ROLE_WORDS or (tok[:1].isupper() and bool(out or prev))})
        prev = w
    return out


def save_lexicon(lex, path):
    import json
    from pathlib import Path
    Path(path).write_text(json.dumps({w: n for w, n in lex.items() if n >= 2}, ensure_ascii=False), encoding="utf-8")


def load_lexicon(path):
    import json
    from pathlib import Path
    p = Path(path)
    if not p.is_file():
        return None
    return Counter(json.loads(p.read_text(encoding="utf-8")))
