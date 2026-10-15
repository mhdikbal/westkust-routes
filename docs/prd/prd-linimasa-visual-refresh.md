# PRD: Penyegaran Visual Linimasa Pantai Barat

- **Status:** Draft untuk penilaian lokal
- **Produk:** Linimasa Suksesi Atjeh — Pantai Barat Sumatra
- **Route:** `/linimasa/` (dipublikasikan melalui `/atlas/linimasa/`)
- **Implementasi:** Django template, vanilla JavaScript, SVG
**Dokumen terkait:** `prd-linimasa-kronik-pantai-barat.md`, `prd-redesign-kronik-anti-slop.md`, `ui-ux-mockup-kronik-pantai-barat.md`

## 1. Ringkasan

Linimasa memiliki hero sinematik dan panggung peta interaktif, tetapi area setelah hero terasa kaku dan monoton. Latar hitam pekat, statistik berformat dashboard, serta kartu peristiwa yang rapat belum memberi ritme editorial yang sepadan dengan materi sejarahnya.

Penyegaran ini memberi halaman suasana arsip maritim yang lebih hangat dan lentur. Warna hijau-laut gelap menjadi dasar; emas arsip dan tembaga menandai fokus; statistik, bab era, dan peristiwa mendapat jarak serta hierarki tipografi yang lebih jelas. Interaksi dan isi sejarah tetap mengikuti implementasi yang ada.

## 2. Masalah Pengguna

Pembaca yang datang untuk menelusuri sejarah pesisir barat Sumatra melihat banyak elemen berbingkai dan berukuran seragam. Tampilan terasa seperti panel data; fokus berpindah-pindah dan hubungan antara suasana hero, peta, serta pembacaan peristiwa terasa terputus.

## 3. Tujuan

- Membuat pengalaman terasa seperti membaca kronik arsip maritim, bukan membuka dashboard.
- Menjaga hero, navigasi era, peta, panel peristiwa, dan daftar sebagai satu komposisi visual.
- Memperjelas hierarki judul era, tahun, kutipan sumber, metadata, dan kontrol.
- Memberi ruang baca yang lebih nyaman di desktop dan ponsel.
- Mempertahankan fungsi eksplorasi dan aksesibilitas yang sudah tersedia.

## 4. Bukan Tujuan

- Mengubah, menambah, menghapus, atau menafsirkan ulang peristiwa sejarah.
- Mengubah API, skema, sumber, sitasi, status keyakinan, maupun isi korpus.
- Mengubah autentikasi, URL, atau konfigurasi akses produksi.
- Mengganti tumpukan teknologi atau membuat animasi interaksi baru.
- Menerbitkan perubahan ke situs produksi sebelum penilaian pengguna.

## 5. Arah Desain

1. **Arsip maritim yang hangat:** hijau-laut gelap sebagai bidang utama; krem untuk teks; emas dan tembaga sebagai aksen bermakna.
2. **Ritme editorial:** ruang antarbab dan antarperistiwa lebih lega; garis pembatas digunakan seperlunya.
3. **Fokus bertingkat:** judul dan bab menjadi jangkar; angka dan kategori menjadi petunjuk; sumber tetap mudah ditemukan.
4. **Gerak yang terkendali:** hanya transisi singkat pada hover/fokus; animasi yang ada tetap menghormati `prefers-reduced-motion`.
5. **Peta tetap informatif:** panggung tiga kolom dipertahankan pada desktop karena navigasi era, peta, dan detail saling terhubung; pada layar sempit susunannya menjadi vertikal.

## 6. Persyaratan Produk

### P0 — Wajib

- Ganti kesan hitam absolut dengan palet hijau-laut gelap yang konsisten dari hero ke konten.
- Gunakan aksen emas arsip dan tembaga tanpa mengubah makna kategori peristiwa.
- Ubah statistik dari sel tabel rapat menjadi kartu terpisah dengan fokus hover, fokus keyboard, dan state filter aktif.
- Beri jarak dan pemisahan yang jelas antara bab era dan entri peristiwa.
- Pastikan sumbu linimasa memakai lebar panel, memberi ruang aman untuk label tahun paling awal/akhir, dan tidak memotong penanda pada tahun padat.
- Pertahankan label, filter, pencarian, navigasi era, peta, scrubber, dan tombol daftar/panggung.
- Pada viewport sempit, statistik menjadi dua kolom, panel kronik tersusun vertikal, dan kontrol tetap dapat digunakan tanpa gulir horizontal halaman.
- Pertahankan indikator fokus yang terlihat serta dukungan reduced motion.

### P1 — Di luar perubahan ini

- Mengubah struktur tiga kolom atau menggantinya dengan narasi scroll baru.
- Menambah ilustrasi, data, sumber, mode bahasa, atau animasi kapal.
- Merombak footer sumber atau mengubah copy sejarah.

## 7. Kriteria Penerimaan

- Halaman tidak lagi memakai hitam absolut sebagai warna dasar konten.
- Palet dan hierarki baru diterapkan pada statistik, toolbar, navigasi era, panel peristiwa, scrubber, dan daftar.
- Sumbu tulang ikan mengisi lebar panel; label tahun tepi dan penanda pada tahun padat tetap terlihat tanpa terpotong.
- Semua angka, peristiwa, kutipan, sumber, URL, serta perilaku filter sama dengan versi sebelum penyegaran.
- Kartu statistik tetap menyaring jenis yang sesuai; pencarian dan kontrol era tetap tersedia.
- Mode panggung dan mode daftar tetap dapat diubah.
- Layout dapat dibaca pada desktop 1440 px serta viewport ponsel sekitar 390 px.
- Navigasi keyboard memiliki state fokus yang jelas; reduced motion tidak memaksa animasi.
- Penilaian pertama dilakukan pada server lokal; tidak ada perubahan produksi sampai pengguna menyetujui hasilnya.

## 8. Batas Implementasi untuk Penilaian

- PRD ini mendokumentasikan penyegaran CSS pada `frontend/map_app/templates/map_app/linimasa.html`.
- Tidak ada perubahan pada `views.py`, `urls.py`, API, korpus, aset sumber, atau database.
- Preview berjalan pada loopback lokal dan memakai SQLite sementara serta akun peninjau sementara.
- Preview dapat membaca data linimasa dari endpoint API yang sudah ada; hasil API hanya dibaca.
- Akun, basis data, dan virtualenv peninjau berada di `/private/tmp`, tidak disimpan di repository.

## 9. Pertanyaan Penilaian

1. Apakah palet hijau-laut, krem, emas, dan tembaga terasa lebih sesuai untuk kronik maritim?
2. Apakah kartu statistik dan jarak antarperistiwa terasa lebih ringan tanpa mengurangi kepadatan informasi?
3. Apakah panggung peta tiga kolom tetap terasa kaku, atau sudah menyatu dengan pembacaan kronik?
4. Bagian mana yang perlu ditambah, dikurangi, atau dibuat lebih tenang sebelum perubahan dipertimbangkan untuk produksi?
