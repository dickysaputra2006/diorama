# Diorama Digital 3D Upacara Tiwah

Diorama 3D interaktif Upacara Tiwah (Hindu Kaharingan, Dayak Ngaju) untuk UAS Kelompok 2, IAHN Tampung Penyang Palangka Raya. Model dibuat di Blender, diekspor ke glTF, lalu ditampilkan dengan `<model-viewer>` di halaman statis tanpa build.

## Cara menjalankan

1. Ekstrak paket ini; `web/`, `jalankan.bat`, dan `serve.ps1` harus tetap dalam satu folder.
2. Dobel klik `jalankan.bat`: server lokal jalan di `http://localhost:8000` dan browser default terbuka.
3. Kalau Python tidak terpasang, batch otomatis memakai `serve.ps1` (`powershell -ExecutionPolicy Bypass -File serve.ps1`).
4. Butuh Edge atau Chrome terbaru (WebGL). Jangan dobel klik `web/index.html`: `.glb` hanya bisa dimuat lewat `http://localhost`.

## Kontrol

- Mouse: geser untuk memutar, gulir untuk zoom, klik titik untuk membaca.
- Keyboard PC: `W`/`S`/`A`/`D` menggeser kamera, `Q`/`E` memutar, `Esc` menutup panel.
- Panel titik tetap terbuka saat kamera digerakkan. **Kembali ke posisi sebelumnya** menutupnya dan memulihkan kamera.
- HP: ketuk **Kontrol** untuk tombol panah dan putar, atau sentuh dan geser di kanvas.
- Timeline bawah: Pendahuluan, tujuh tahapan ritual, dan Semua. Gunakan **Sebelumnya** dan **Berikutnya** untuk tur.
- Bilah atas: **Bantuan** untuk mengulang tutorial, **Reset tampilan** untuk preset tahap aktif, dan **Sumber & Kredit**.
- Galeri foto asli tersedia di panel hotspot yang punya foto. Untuk membangun ulang dari file sumber lengkap di `references/`, jalankan `powershell -NoProfile -ExecutionPolicy RemoteSigned -File tools/bangun_foto.ps1` dari root proyek.

## Struktur folder

```
web/index.html, css/            halaman dan gaya
web/js/                         main.js, hotspots.js, stages.js, kamera.js, kontrol.js, panel.js, galeri.js, tutorial.js
web/content/                    hotspots.json, stages.json, credits.json, foto.json, tutorial.json
web/models/diorama_tiwah.glb    model 3D
web/versi.json                  versi kode; naikkan bersama versi di index.html dan main.js setiap rilis
web/vendor/                     model-viewer.min.js + lisensi
jalankan.bat, serve.ps1         server lokal
blender/                        diorama_tiwah.blend + scripts/build_*.py
references/SUMBER_GAMBAR.csv    daftar sumber foto referensi
```

## Kredit

Model 3D, desain, dan kode © 2026 Kelompok 2, Institut Agama Hindu Negeri Tampung Penyang Palangka Raya / Teknologi Informasi.

Model 3D dibuat Kelompok 2 berdasarkan foto referensi; daftar sumber ada di `references/SUMBER_GAMBAR.csv` dan di panel "Sumber & Kredit" pada web. Perangkat lunak: Blender 5.3.1 (GPL) dan model-viewer 4.4.0 (Apache-2.0).

Foto referensi & jurnal tidak disertakan karena hak cipta; daftar sumber di `references/SUMBER_GAMBAR.csv`.

