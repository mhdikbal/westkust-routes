# Prototipe pohon adat 3D (three.js)

Waktu = sumbu vertikal; garis gelar = kolom per kelompok tata letak; pemegang = atestasi pada satu waktu (identitas
selalu belum terselesaikan); bidang eksonim VOC (L1) terpisah dari gelar lokal. Panel bukti menampilkan kutipan Belanda
persis dan lokatornya. Ada pita waktu per garis gelar, penggeser tahun, penyaring lapisan dan jenis sisi, tautan dalam
(`?tahun=1680&fokus=H:ARDIMANTCHIE_1680&tampilan=tabel`), dan tampilan tabel sebagai cadangan 2D (otomatis bila WebGL tidak ada).

- Bangun data: `python3 -B tools/adat_viz/export_viz.py` (tes: `python3 -B -m unittest tests.test_adat_viz_export`).
- Jalankan: `cd tools/adat_viz && python3 -m http.server 8091 --bind 127.0.0.1`, buka http://127.0.0.1:8091/.
- Uji UI: `node tools/adat_viz/ui_check.mjs http://127.0.0.1:8091/ <folder_tangkapan>` (Playwright dari proyek lain lewat
  `PW_REQUIRE_FROM`, Chrome lokal lewat `CHROME_PATH`).
- three.js 0.160.0 dimuat dari jsDelivr (import map); butuh koneksi internet.
- Data penelitian belum terbit: jangan dipasang publik tanpa login.
