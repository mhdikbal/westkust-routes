# Enclosure Enclave Salido (Pure-Rust Standalone Tool)

Aplikasi web dan validator mandiri (pure Rust `std`, tanpa dependensi eksternal) untuk:
1. Menguji temuan Hans Hägerdal (*JIOWS*, 2024) terhadap *Corpus Diplomaticum* (`CD2–CD6`), *Dagh-Register* (`DR1666–DR1681`), *Generale Missiven* (`GM3–GM7`), *Plakaatboek* (`PB2–PB4`), mikro-arsip Tambang Salido 1682 (`VOC 7964`), serta lapisan pembanding arsip `HTR_UNCHECKED`.
2. Memisahkan lapisan bukti cetak, DOCX 1682, dan HTR mesin tanpa menggabungkan angka lintas tahun (1681 vs. 1682 vs. 1687).

## Perintah

```bash
# Jalankan pengujian unit Rust
cargo test --manifest-path tools/enclosure_salido/Cargo.toml

# Validasi integritas korpus & kutipan verbatum di lokator
cargo run --manifest-path tools/enclosure_salido/Cargo.toml -- validate

# Ekspor JSON deterministik ke tools/enclosure_salido/web/data/enclosure_data.json
cargo run --manifest-path tools/enclosure_salido/Cargo.toml -- export

# Jalankan server HTTP lokal di 127.0.0.1:8092
cargo run --manifest-path tools/enclosure_salido/Cargo.toml -- serve --bind 127.0.0.1:8092
```
