# Prompt untuk Antigravity

Salin salah satu prompt di bawah ke Antigravity. Buka folder proyek ini sebagai workspace dulu agar agent bisa membaca `HANDOFF.md` dan skill di `.agents/skills/`.

---

## Prompt 1: Riset + audit (mulai dari sini)

```
Baca HANDOFF.md, source/limitations_ID.txt, dan skill .agents/skills/trainz-blender-1067/SKILL.md.
Ini paket rel Trainz untuk jalan rel Indonesia 1067 mm yang dibuat dari kode (source/build_asset.py).

Tugas: riset mendalam lalu audit model 3D-nya. JANGAN mengubah file apa pun dulu.

1. Riset jenis dan bentuk rel di Indonesia dari sumber primer (peraturan Kemenhub tentang
   persyaratan teknis jalur KA, peraturan dinas PT KAI tentang jalan rel, standar profil rel, katalog
   produsen bantalan/penambat, makalah teknik sipil). Verifikasi sendiri nomor dan tahun peraturannya.
   Cakup: tipe rel (R42/R50/R54/R60) dan dimensinya, kelas jalan, bantalan beton/kayu/baja,
   penambat (e-clip, DE clip, KA clip, tirpon), jarak bantalan, penampang ballast, tipe wesel dan
   check rail/flangeway, mesin wesel.
2. Bentuk bantalan beton. Menurut pemilik proyek, bentuk bantalan sekarang masih kurang sesuai.
   Riset bantalan beton monoblok yang dipakai di jalur 1067 mm Indonesia: panjang, lebar atas dan
   bawah, tinggi di dudukan rel dan di tengah, bentuk bagian tengah (menyempit atau tidak), chamfer,
   dudukan rel, posisi shoulder penambat, lubang angkat, serta tulisan dan logo cetak timbul di
   permukaan atas. Di lapangan sering terlihat logo bergambar bumi/globe dan tulisan angka (misalnya
   ukuran dalam mm, tahun, atau kode produksi). Cari tahu logo itu milik siapa, apa arti tulisannya,
   dan di mana letaknya. Logo adalah merek dagang, jadi usulkan versi generik yang mirip, kecuali
   ada izin. Bandingkan dengan build_sleeper_profiled dan blok P (SLEEPER_*).
3. Warna dan color match. Kumpulkan referensi warna nyata untuk: kepala rel (baja mengilap bekas
   roda), badan dan kaki rel (karat), bantalan beton (baru dan lama), penambat, rail pad, ballast,
   bantalan kayu. Berikan rentang warna albedo per material (sRGB dan linear) dan nilai roughness/
   metallic yang wajar untuk PBR, lalu bandingkan dengan tekstur di import/ID_1067_MeshLibrary/ dan
   previews/. Sebutkan bagian yang warnanya terlalu terang, gelap, jenuh, atau tidak cocok.
4. Varian kondisi rel. Riset kondisi yang umum di Indonesia dan cara membuatnya di Trainz, misalnya:
   rel berkarat (jalur jarang dipakai, emplasemen, jalur mati), rel dan ballast bersampah (plastik,
   kertas, botol di dekat permukiman atau stasiun), rumput dan gulma, rembesan oli di stasiun, lumpur
   atau bekas banjir, pasir, rel baru yang masih bersih. Untuk setiap varian jelaskan: di mana
   biasanya terlihat, ciri visualnya, dan cara membuatnya di paket ini (varian tekstur atlas, mesh
   tambahan di bantalan/ballast, atau varian track baru seperti Track_BantalanKotor). Sebutkan juga
   variabel apa yang perlu ditambahkan ke build_asset.py agar varian mudah dibuat (misalnya tingkat
   karat, kepadatan sampah, kepadatan rumput) dan biayanya terhadap performa.
5. Bandingkan hasil riset dengan nilai di build_asset.py: blok P = dict(...), HALF_LOD0/1/2,
   BALLAST_PROFILES, WOOD, dan fungsi build_*. Boleh memeriksa mesh di Blender lewat MCP (read-only).
   Lihat juga gambar di folder previews/.
6. Tulis laporan ke AUDIT_MODEL_3D.md berisi:
   - tabel: komponen | nilai sekarang | nilai acuan | sumber | selisih | prioritas (tinggi/sedang/rendah)
   - bagian khusus bantalan beton: sketsa ukuran (teks/tabel) dan daftar perbedaan bentuk
   - tabel warna per material: warna sekarang | warna acuan | saran
   - daftar varian kondisi rel yang diusulkan, urut dari yang paling berguna, beserta variabelnya
   - daftar perbaikan berurutan prioritas, masing-masing menyebut parameter/fungsi yang diubah
     dan tahap build yang perlu dijalankan ulang
   - masalah tekstur/visual yang terlihat dari preview
   - hal yang belum bisa dipastikan, ditandai "BELUM TERVERIFIKASI"
   Foto referensi cukup dicantumkan link-nya. Jangan mengunduh atau menyalin foto berhak cipta ke proyek.
Setiap klaim angka harus punya sumber (judul + URL atau nomor dokumen). Jangan mengarang angka.
Tulis dalam Bahasa Indonesia yang lugas. Setelah laporan selesai, tunggu persetujuanku sebelum mengubah file.
```

## Prompt 2: Menjalankan perbaikan (setelah laporan disetujui)

```
Kerjakan perbaikan nomor [isi nomor] dari AUDIT_MODEL_3D.md.
Ikuti skill .agents/skills/trainz-blender-1067/SKILL.md: backup .blend dan build_asset.py ke
source/work/ dulu, ubah build_asset.py (bukan file di import/), jalankan tahap build yang perlu
(tahap lama secara headless), lalu jalankan python source\validate_package.py dan tunjukkan baris
Ringkasan-nya. Tampilkan preview sebelum dan sesudah. Jangan menghapus file dan jangan menjalankan set_kuid.py.
```

---

Tips:
- Pakai tingkat berpikir High atau Extra untuk Prompt 1, karena tugasnya riset panjang.
- Jika Prompt 1 terlalu panjang untuk satu sesi, kerjakan per bagian: misalnya "kerjakan butir 1 dan 2 saja dulu", lalu lanjut ke 3 dan 4.
- Punya foto sendiri dari lapangan (bantalan, logo, karat, sampah)? Taruh di `source/texture_sources/referensi/` dan sebutkan di prompt. Foto sendiri paling aman dipakai sebagai acuan warna dan bentuk.
- Jangan biarkan Claude Code dan Antigravity memakai Blender yang sama bersamaan.
- Perubahan baru berlaku di Trainz setelah folder `import/` diimpor ulang lewat Content Manager.
