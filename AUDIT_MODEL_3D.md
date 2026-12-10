# AUDIT MODEL 3D: ID Track 1067 Concrete PBR

Tanggal: 6 Desember 2026. Status: **laporan saja. Belum ada perubahan pada model, tekstur, atau config.**

> **Diperbarui 7 Desember 2026:** saran tipe klip (DE clip), tinggi bantalan 215 mm, lebar bahu 50-60 cm, tanda cetak, dan urutan perbaikan di bagian 3.3 dan 6 **sudah digantikan** oleh [AUDIT_LANJUTAN.md](AUDIT_LANJUTAN.md) bagian 2 dan 4. Pakai file itu untuk mengeksekusi perbaikan.

Cara membaca:
- Nilai "sekarang" diambil langsung dari `source/build_asset.py` dan dari pengukuran tekstur di `import/`.
- Nilai "acuan" selalu disertai sumber. Daftar sumber ada di bagian akhir dengan nomor [S1], [S2], dan seterusnya.
- **BELUM TERVERIFIKASI** berarti sumbernya sekunder, terpotong, atau tidak menyebut angka itu secara langsung.

---

## 1. Ringkasan

| | Temuan |
|---|---|
| Sudah sesuai | Profil rel R54 (tinggi 159, kaki 140, kepala 70, badan 16 mm) cocok dengan tabel PM 60/2012 [S1][S3]. Panjang bantalan beton 2000 mm, lebar sepur 1067 mm, ukuran batu ballast (26-68 mm) dan jarak bantalan 600 mm juga sesuai. |
| Paling penting diperbaiki | (1) Check-gauge 1025 mm di luar rentang 1031-1043 mm yang ditetapkan PM 60/2012 (sudah dicek di PDF resmi, hal. 33). (2) Bentuk dan proporsi klip penambat serta shoulder tidak sesuai. (3) Kemiringan rel 1:40 belum ada. (4) Bantalan 15 mm lebih rendah dari acuan. |
| Warna | Beton dan ballast masih dalam rentang wajar. Karat badan rel terlalu oranye/jenuh. Klip penambat memakai nilai PBR yang tidak fisik (logam tetapi albedo sangat gelap). Kepala rel kurang terang di jalur roda. |
| Belum ketemu | Logo bergambar bumi dan tulisan angka di bantalan. Tidak ada sumber online yang bisa diverifikasi. Foto lapangan dari pemilik proyek dibutuhkan. |

---

## 2. Tabel komponen: sekarang vs acuan

| Komponen | Nilai sekarang (build_asset.py) | Nilai acuan | Sumber | Selisih | Prioritas |
|---|---|---|---|---|---|
| Lebar sepur | `GAUGE` 1.067 | 1067 mm | [S1] | 0 | - |
| Profil rel R54 | `RAIL_H` 0.159, `RAIL_HEAD_W` 0.070, kaki 0.140, badan 0.016 (`HALF_LOD0`) | H 159, B 140, C 70, D 16 mm; 54,43 kg/m | [S1] Tabel 3-9, [S3] | 0 | - |
| Profil rel lain | hanya R54 | R42: 138/110/68,5/13,5 mm; R50: 153/127/65/15; R60: 172/150/74,3/16,5 | [S1] Tabel 3-9 (via ringkasan), [S3] | R42 dan R60 belum ada | Rendah |
| Rel per kelas jalan | R54 untuk semua varian | Kelas I: R60/R54; II: R54/R50; III-IV: R54/R50/R42; V: R42 | [S2] hal. 9, tabel 1.5a | Track kayu (umumnya kelas IV-V) masih memakai R54 | Rendah |
| Kemiringan rel | tegak (0) | miring ke dalam 1:40, kecuali di wesel dan emplasemen kecepatan rendah | [S7] (makalah, mengutip PD 10) | belum dimodelkan | Sedang |
| Jarak bantalan | `SLEEPER_PITCH` 0.600 | 60 cm untuk semua kelas | [S2] hal. 9, tabel 1.5a ("Jarak antar sumbu bantalan (cm)": 60 untuk kelas I-V) | 0 | - |
| Panjang bantalan beton | `SLEEPER_LEN` 2.000 | 2000 mm | [S1] 3.1.2.4, [S4] | 0 | - |
| Lebar bantalan beton | bawah `SLEEPER_W_BOT` 0.260, atas `SLEEPER_W_TOP` 0.200 | maks 260 mm [S1]; tipe N-67 "2000 x 250 x 215 mm" [S4][S5] | [S1][S4][S5] | bawah sama dengan batas maks; N-67 menyebut 250 (urutan dimensi di sumber tidak konsisten) | Rendah |
| Tinggi bantalan di dudukan rel | `SLEEPER_H` 0.200 | maks 220 mm [S1]; N-67 215 mm [S4][S5] | [S1][S4][S5] | **-15 mm** | Sedang |
| Tinggi bantalan di tengah | `SLEEPER_H_MID` 0.170 | tidak ditemukan | - | **BELUM TERVERIFIKASI** | Sedang |
| Check-gauge | `CHECK_GAUGE` 1.025 (celah alur check rail 42 mm) | "Jarak antara jarum dan rel paksa (check rail) untuk lebar jalan rel 1067 mm: wesel rel R 54 paling kecil 1031 mm dan paling besar 1043 mm"; "Celah antara rel lantak dan rel paksa pada ujung jarum 34 mm" | [S2] 3.1.2.8 b.5 (hal. 32) dan b.6 (hal. 33) | 6-18 mm di bawah batas; celah alur 42 mm vs 34 mm. **Sudah diperbaiki 6 Des: 1.033** | **Tinggi** |
| Nomor wesel | sudut ditentukan spline Trainz; lidah 5,0 m, taper 2,5 m | 1:8, 1:10, 1:12, 1:14, 1:16, 1:20 (PD 10); R54 1:10 dan 1:12 umum dipasok | [S6][S8] | panjang lidah per nomor wesel **BELUM TERVERIFIKASI** | Rendah |
| Celah lidah | `BLADE_MIN_W` 0.004 | celah lidah-rel lantak < 3 mm; bukaan lidah ≥ 125 mm | [S2] 3.1.2.8 b.3-b.4 (hal. 32) | visual saja | Rendah |
| Ukuran batu ballast | radius 13-34 mm, diskala 0,75-1 (sekitar 20-68 mm) | batu pecah 25-60 mm | [S1] 3.1.2.3.2 | sesuai | - |
| Lebar bahu ballast | profil `normal`: puncak bahu di x 1,35-1,45 m (bahu ±35-45 cm dari ujung bantalan) | Kelas I: 60 cm; II: 50; III-IV: 40; V: 35 | [S2] hal. 9, tabel 1.5a | setara kelas IV-V; jalur kelas I (daya angkut >20 juta ton/tahun) seharusnya 60 cm | Sedang |
| Penampang ballast (b, c) | puncak bahu ±1,45 m, kaki ±1,90 m dari sumbu | kelas I-II: b 150, c 235 cm; III: 140/225; IV-V: 140-135/215-210 | [S1] tabel setelah Gambar 3-4 (arti kolom tidak tertulis, **BELUM TERVERIFIKASI**) | kaki ballast sekitar 0,45 m lebih sempit | Sedang |
| Kemiringan lereng ballast | sekitar 1:2,6 (dari 1,45/0,05 ke 1,90/-0,12) | tidak lebih curam dari 1:2 | [S1] 3.1.2.3.2 | sesuai | - |
| Tebal ballast | ditanam di terrain; tidak terlihat | 30 cm (kelas I-III), 25 cm (IV-V) | [S2] hal. 9, tabel 1.5a | tidak relevan untuk Trainz (di bawah terrain) | - |
| Penambat | klip "tipe-e" berupa tabung melengkung, shoulder kotak polos | e-clip (Pandrol), DE clip (Pindad, banyak di Jawa), KA clip (Pindad/KAI) | [S9][S10] | bentuk dan proporsi klip serta shoulder tidak sesuai dengan tipe mana pun (lihat 3.3 dan 7); bandingkan dengan foto di [S9] | **Tinggi** |
| Mesin wesel | BSG 9 pendekatan visual: stang bergeser 122,5 mm dalam 4,0 s, trackside ±1,75 m, dimensi rumah mesin diperkirakan | Siemens BSG 9 dipakai di Indonesia; langkah 94/122,5/132/163 mm (brosur Siemens, lihat `source/limitations_ID.txt` butir 17) | limitations butir 17 | dimensi rumah mesin dan suara (sintesis) **BELUM TERVERIFIKASI** | Rendah |
| Gaya jepit klip | - | 900-1100 kgf | [S1] 3.1.2.5 (ringkasan) | tidak relevan untuk visual | - |
| Bantalan kayu | 2000 x 220 x 130 mm (`WOOD`) | PM 60 tidak mencantumkan dimensi, hanya sifat kayu | [S1] 3.1.2.4 | **BELUM TERVERIFIKASI** | Rendah |
| Bantalan baja | tidak ada | dipakai di kelas III-V | [S2] hal. 9, tabel 1.5a | belum ada | Rendah |

---

## 3. Bantalan beton (khusus)

### 3.1 Sketsa ukuran sekarang (dari `build_sleeper_profiled`)

Tampak samping (sumbu X = panjang bantalan, satuan mm, 0 = sumbu jalur):

```
x:   -1000   -820   -360  -240    0    240   360    820   1000
      |-------|------|-----\_______/-----|------|-------|
tinggi: 200     200    200   170   170   170   200    200    200
        ujung   dudukan rel        tengah        dudukan rel  ujung
                (rel di x = ±568,5)
```

Penampang melintang (tegak lurus panjang bantalan): trapesium, lebar bawah 260, lebar atas 200, chamfer 12 mm di tepi atas.
Dasar bantalan di -69 mm dari spline, permukaan atas dudukan di +131 mm.

### 3.2 Acuan

| Ukuran | Acuan | Sumber |
|---|---|---|
| Panjang | 2000 mm | [S1][S4] |
| Lebar | maks 260 mm; N-67: 250 mm | [S1][S4][S5] |
| Tinggi | maks 220 mm; N-67: 215 mm | [S1][S4][S5] |
| Momen rencana | +1500 kg·m di dudukan rel, -930 kg·m di tengah. Ini menjelaskan mengapa bagian tengah boleh lebih tipis. | [S1][S4] |
| Kemiringan dudukan rel | 1:40 (mengikuti kemiringan rel) | [S7] |
| Pembuat dominan | WIKA Beton (produksi sejak 1984). Waskita Beton juga memproduksi tipe 1067 bersertifikat SNI 8828:2019. | [S11][S12] |
| Standar produk | SNI 8828:2019; ada juga SNI 8828-1:2024 "Jalan rel perkeretaapian - Bagian 1: Bantalan beton" | [S13] |

### 3.3 Perbedaan bentuk yang perlu diperbaiki

1. **Tinggi dudukan 200 → sekitar 215 mm.** Cara termudah: turunkan `SLEEPER_BOT` (bantalan lebih dalam). Permukaan atas jangan dinaikkan, karena tinggi rel di atas spline harus tetap 0,300.
2. **Dudukan rel belum miring 1:40.** Permukaan dudukan sebaiknya miring ke arah sumbu jalur, dan rel serta penambat ikut miring 1,43°.
3. **Tinggi tengah 170 mm, BELUM TERVERIFIKASI.** Bentuk bagian tengah N-67 (rendah atau menyempit, panjang daerah tengah, dan kemiringan transisinya) tidak ditemukan di sumber online. Bandingkan dengan foto lapangan.
4. **Transisi tengah sekarang tajam dan panjang** (lereng 12 cm, lalu datar 48 cm). Di preview 04, lekukan tengah tampak seperti "parit" dengan dinding miring. Jika foto menunjukkan transisi lebih landai atau bentuknya menyempit dari atas, ubah titik `xs` dan fungsi `ztop`.
5. **Tidak ada tanda cetak.** Tulisan dan logo cetak timbul di permukaan atas belum ada. Ini cukup dibuat lewat tekstur (normal + albedo di region `R_CONC`), tanpa geometri baru.
6. **Lubang angkat dan tanda pratekan (ujung kawat baja di sisi ujung bantalan) tidak ada.** Ini juga bisa dibuat lewat tekstur di sisi ujung bantalan. Detail pastinya BELUM TERVERIFIKASI.
7. **Shoulder penambat** (kotak 50 x 100 mm) terlalu sederhana dan berwarna karat oranye. Shoulder besi cor asli biasanya berbentuk "telinga" dengan lubang klip. Bentuk pastinya tergantung tipe klip (e-clip, DE, atau KA), jadi **pilih satu tipe klip dulu**. Saran: DE clip untuk jalur Jawa [S9][S10].

### 3.4 Logo bumi dan tulisan angka

- **BELUM TERVERIFIKASI.** Pencarian (situs WIKA Beton, berita, SNI) tidak menemukan keterangan tentang logo atau format tulisan di permukaan bantalan [S11][S12][S13].
- Dugaan yang perlu dicek dengan foto: tulisan biasanya memuat merek/kode pabrik, tipe bantalan (misalnya N-67), dan tahun produksi. Angka "1024 mm" yang kamu ingat bisa jadi kode lain, atau mungkin "1067" (lebar sepur). Belum bisa dipastikan.
- **Usulan:** buat logo generik (lingkaran dengan garis lintang/bujur sederhana, tanpa nama perusahaan), tulisan "N-67" atau "1067", dan angka tahun acak (misalnya 1998-2024) yang berbeda per bantalan. Logo merek asli jangan dipakai tanpa izin, karena mod ini akan dibagikan.
- Yang dibutuhkan dari pemilik proyek: 3-5 foto permukaan atas bantalan dari dekat (tegak lurus), lengkap dengan logo dan tulisan. Simpan di `source/texture_sources/referensi/`.

---

## 4. Warna dan nilai PBR

Pengukuran rata-rata tekstur di `import/` (sRGB 8-bit; linear = luminans linear; roughness = kanal G, metallic = kanal A).

| Material | Sekarang | Acuan | Sumber | Saran |
|---|---|---|---|---|
| Kepala rel (baja) | sRGB (145,142,142), metallic 0,85, roughness 0,36 | logam: albedo 0,5-0,98 linear (sRGB 180-250); besi sekitar sRGB (198,198,200) | [S14][S15] | Bagi menjadi dua: **jalur roda** selebar ±30-40 mm di tengah atas kepala (sRGB ±185-205, metallic 1, roughness 0,15-0,3) dan **tepi/sisi kepala** yang teroksidasi (lebih gelap, roughness 0,5-0,7). Lebar jalur roda BELUM TERVERIFIKASI, cocokkan dengan foto. |
| Badan dan kaki rel (karat) | sRGB (107,69,51), linear ≈ 0,08, metallic 0, roughness 0,83 | karat diperlakukan sebagai non-logam (dielektrik) | [S15] | Metallic 0 sudah benar. **Saturasi terlalu tinggi** (terlihat oranye di preview 01/04). Turunkan saturasi ±30-40% ke cokelat tua kemerahan (kira-kira sRGB 85-95, 60-65, 50-55). Angka ini penilaian visual, BELUM TERVERIFIKASI dengan pengukuran. |
| Bantalan beton bersih | sRGB (169,163,155), linear 0,375, roughness 0,90 | beton baru 0,40-0,55 linear (sRGB 168-186); beton lama 0,20-0,30 (sRGB 122-147) | [S14] | Masih wajar. Sedikit di bawah "beton baru", jadi cocok untuk bantalan yang sudah beberapa tahun dipakai. Tidak perlu diubah. |
| Bantalan beton kotor | sRGB (133,123,113), linear 0,21 | beton lama 0,20-0,30 | [S14] | Sesuai. |
| Klip penambat | sRGB (62,61,62), **metallic 0,74**, roughness 0,45 | logam harus terang (sRGB ≥180). Permukaan berkarat/bercat bersifat non-logam. | [S14][S15] | **Tidak fisik.** Pilih salah satu: metallic 0 dengan albedo gelap (karat/bercat), atau metallic 1 dengan albedo terang dan roughness tinggi. Saran: metallic 0,1-0,2, sRGB ±60-75, roughness 0,6. |
| Shoulder | sRGB (79,61,54), metallic 0,12 | besi cor berkarat (non-logam) | [S15] | Warna oranye-cokelat terlalu terang dibanding klip. Samakan dengan klip agar terlihat sebagai satu rakitan. |
| Rail pad | sRGB (45,45,45), metallic 0, roughness 0,72 | karet hitam; tidak ada sumber angka | - | Wajar. |
| Ballast standar / baru / lama | linear 0,152 / 0,189 / 0,086 | aspal baru 0,04-0,05, aspal lama 0,10-0,18 (pembanding gelap); tidak ada sumber untuk batu pecah | [S14] | Wajar untuk batu andesit abu-abu. Varian "lama" (0,086) agak gelap tetapi masih masuk akal untuk ballast berdebu. Jenis batu ballast di Indonesia BELUM TERVERIFIKASI. |
| Bantalan kayu | sRGB rata-rata (86,75,65) (atlas termasuk pelat baja) | tidak ada sumber | - | Cek dengan foto bantalan kayu lama, yang biasanya abu-abu kecokelatan akibat cuaca. |

Catatan preview:
- Preview 04: klip tampak seperti **cincin tebal yang berdiri** di atas shoulder kotak. Bentuk, proporsi, dan cara klip masuk ke shoulder tidak cocok dengan e-clip, DE clip, maupun KA clip. Pilih satu tipe, lalu cocokkan bentuknya dengan foto (misalnya gambar di [S9]). Ini temuan visual terbesar.
- Preview 01/04: karat badan rel sangat oranye, sehingga rel terlihat seperti rel tua yang tidak dipakai. Untuk jalur aktif, karat seharusnya lebih gelap dan cokelat.
- Preview 01: permukaan ballast di antara bantalan (`CRIB_Z` 0,070) sekitar 6 cm di bawah permukaan bantalan, jadi sisi bantalan terlihat jelas. Di jalur KAI, ballast sering hampir rata dengan permukaan bantalan. BELUM TERVERIFIKASI, cek dengan foto. Varian "Tertimbun" sudah menutupi kebutuhan ini sebagian.
- Preview 04: lekukan tengah bantalan terlalu tajam (lihat 3.3 butir 4).

---

## 5. Varian kondisi rel yang diusulkan

Diurutkan dari yang paling berguna. Varian tekstur paling murah: tiap set PBR 2048x2048 menambah tiga tekstur, sekitar 16 MB memori dengan mipmap jika memakai kompresi DXT5. Angka ini perkiraan dan BELUM TERVERIFIKASI untuk Trainz. Mesh tambahan menambah draw call dan overdraw.

| # | Varian | Di mana terlihat | Ciri visual | Cara membuat di paket ini | Variabel baru di build_asset.py | Biaya |
|---|---|---|---|---|---|---|
| 1 | Rel berkarat / jalur jarang dipakai | jalur simpan, emplasemen, jalur mati | tidak ada jalur roda mengilap, kepala rel cokelat karat, rumput di sela ballast | set tekstur rel baru + RailLeft/Right varian + Track varian (pola seperti `Track_BantalanKotor`); `track-condition` lebih rendah | `RUST_LEVEL` (0-1): menggeser warna kepala rel dari baja ke karat dan menaikkan roughness | rendah (tekstur) |
| 2 | Rel baru bersih | jalur baru/peremajaan | kepala rel mengilap penuh, badan abu gelap (mill scale), sedikit karat | sama dengan #1, `RUST_LEVEL` mendekati 0 | sama | rendah |
| 3 | Rumput dan gulma | jalur kelas rendah, emplasemen | rumpun hijau di bahu dan sela bantalan | (a) murah: bercak hijau di tekstur ballast; (b) lebih nyata: bidang alpha-tested silang di mesh ballast LOD0 saja | `GRASS_DENSITY` (rumpun/m²), `GRASS_SEED` | (a) rendah, (b) sedang (overdraw) |
| 4 | Ballast bersampah | dekat permukiman, stasiun, perlintasan | plastik, kertas, botol di sela batu | bidang kecil bertekstur (atlas sampah generik) disebar di mesh ballast LOD0, tidak ada di LOD1/LOD2 | `TRASH_DENSITY` (benda/m²), `TRASH_SEED`, `TRASH_ATLAS` | rendah-sedang |
| 5 | Rembesan oli | jalur stasiun tempat kereta berhenti | noda hitam mengilap di tengah antara rel dan di bantalan | varian tekstur ballast dan bantalan (perluasan `Track_BantalanKotor`), roughness lebih rendah di noda | `OIL_LEVEL` (0-1), `OIL_WIDTH` | rendah |
| 6 | Lumpur / bekas banjir | jalur dataran rendah, pantura | ballast terisi lumpur cokelat, garis air di bantalan | varian tekstur ballast + profil mirip "tertimbun" | `MUD_LEVEL` (0-1), `MUD_LINE_Z` | rendah |
| 7 | Tanah/pasir (emplasemen) | sepur simpan, depo | ballast diganti tanah padat atau pasir, bantalan setengah tertimbun | varian ballast dengan tekstur tanah (cara yang sama dipakai di forum Trainz [S16]); `track-condition` rendah | `GROUND_TYPE` ("tanah"/"pasir") | rendah |

Catatan Trainz:
- Batu besar dan rumput juga bisa ditambahkan pengguna sendiri dengan effect layer/TurfFX di Surveyor, sehingga tidak perlu semua dimasukkan ke paket [S16].
- Parallax pada tekstur menambah beban GPU. Jangan menambah parallax di varian baru [S16].
- `sleeper_single` (bantalan wesel) tidak mendukung LOD, jadi jangan menambah mesh berat di sana [S17].

---

## 6. Daftar perbaikan berurutan prioritas

| No | Perbaikan | Yang diubah | Tahap build ulang |
|---|---|---|---|
| 1 | ✅ **Selesai 6 Des.** **Perbaiki check-gauge.** Ubah ke 1,033 (= 1067 - 34 mm celah rel paksa, dan masih di dalam rentang 1031-1043 mm [S2]), lalu sesuaikan flare check rail. Catatan: flare (`FLARE_X`) tidak bergantung pada celah; posisi check rail diatur Trainz lewat `check-gauge`, jadi geometri tidak diubah. | `P["CHECK_GAUGE"]`, `build_checkrail` (jika flare tergantung celah) | `geo compose export assets validate` |
| 2 | **Klip penambat dan shoulder baru.** Pilih tipe (saran: DE clip atau e-clip mendatar), buat ulang jalur klip dan bentuk shoulder, lalu perbaiki nilai PBR klip/shoulder. | `eclip_path`, `build_fastener_assembly`, `mat_fastener`; region `R_FAST` di atlas | `tex_rail geo compose export tex_far assets validate` (lalu `extra_geo` untuk komponen kayu jika klem ikut berubah) |
| 3 | **Tinggi bantalan 215 mm** (dasar diturunkan 15 mm). | `P["SLEEPER_H"]` = 0.215 (dan `SLEEPER_H_MID` disesuaikan); `BALLAST_PROFILES` tidak perlu diubah | `geo compose export variants extra_geo assets validate` |
| 4 | **Kemiringan rel 1:40** pada rel, dudukan bantalan, dan penambat. Di wesel tetap tegak (sesuai acuan). | parameter baru `P["RAIL_CANT"]` = 1/40; `sweep_profile`/`build_rail` (putar profil terhadap pusat kaki rel), `build_sleeper_profiled` (dudukan miring), `build_fastener_assembly` | `geo tex_far compose export variants extra_geo assets validate` |
| 5 | **Warna rel:** jalur roda terang di kepala rel, karat badan lebih gelap dan kurang jenuh. | `mat_steel`, `mat_rust`, `stage_tex_rail` | `tex_rail tex_far compose export assets validate` |
| 6 | **Bahu ballast 50-60 cm** untuk profil normal (jalur utama). Pertimbangkan juga permukaan ballast di sela bantalan yang lebih tinggi. | `BALLAST_PROFILES["normal"]` (puncak bahu dari 1,35-1,45 ke ±1,50-1,60 m), `P["CRIB_Z"]`, `P["SHOULDER_Z"]` | `geo tex_far compose export variants assets validate` |
| 7 | **Bentuk tengah bantalan** sesuai foto (transisi lebih landai, tinggi tengah, lebar). | `build_sleeper_profiled` (`xs`, `ztop`) | `geo compose export assets validate` |
| 8 | **Tanda cetak di bantalan:** logo generik, "N-67"/"1067", dan tahun, lewat normal + albedo. | `stage_tex_rail` region `R_CONC` (dan atlas kotor di `stage_tex_extra`) | `tex_rail tex_extra compose export assets validate` |
| 9 | **Varian R42** untuk track kayu (kelas IV-V). | `HALF_LOD0/1/2` versi R42, aset Rail R42 baru, `Track_KayuTanpaBallast` | `geo extra_geo export assets validate` + aset baru (perlu KUID baru) |
| 10 | **Varian kondisi** #1-#3 dari bagian 5. | variabel baru di bagian 5 | `tex_variants variants assets validate` + aset baru (perlu KUID baru) |

Catatan:
- Perbaikan 3 dan 4 mengubah posisi kaki rel dan penambat. Cek ulang bahwa permukaan atas rel tetap 0,300 m di atas spline.
- Setiap perbaikan baru berlaku di game setelah folder `import/` diimpor ulang ke Content Manager.
- Aset baru (no. 9 dan 10) membutuhkan KUID baru di atas ..252, jadi `set_kuid.py` dan `ASSETS` perlu diperluas.

---

## 7. Masalah visual dari preview (yang diperiksa: preview 01 dan 04)

1. Klip penambat berdiri seperti cincin/gagang (preview 04, 01). Tidak mirip e-clip maupun DE clip.
2. Karat badan rel terlalu oranye dan jenuh (preview 01, 04).
3. Shoulder berupa kotak polos berwarna karat terang (preview 04).
4. Lekukan tengah bantalan terlalu tajam (preview 04).
5. Sisi bantalan terlihat penuh karena ballast di sela bantalan rendah (preview 01). Perlu dicek dengan foto.
6. Bahu ballast sempit dan rendah dibanding jalur utama (preview 01).
7. Kepala rel kurang kontras antara jalur roda dan sisi kepala (preview 04).

---

## 8. Hal yang BELUM TERVERIFIKASI

1. ~~Check-gauge 1031-1043 mm dan celah 34 mm~~: **sudah dicek** di pindaian PDF resmi, hal. 32-33 [S2].
2. ~~Jarak bantalan 60 cm~~: **sudah dicek** di pindaian PDF resmi, hal. 9 [S2].
3. Arti kolom b, c, k1, d2, e, k2 pada tabel penampang ballast [S1].
4. Tinggi tengah dan bentuk bagian tengah bantalan N-67. Urutan dimensi "2000 x 250 x 215" di sumber juga tidak konsisten (lebar vs tinggi) [S4][S5].
5. Logo bumi dan arti tulisan angka di bantalan.
6. Ukuran bantalan kayu dan bentuk pelat landas/tirpon.
7. Lebar jalur roda mengilap di kepala rel.
8. Jenis dan warna batu ballast (andesit atau granit) per daerah.
9. Status terbaru PM 60/2012 (sudah diubah atau belum) dan isi SNI 8828-1:2024.
10. Panjang lidah wesel per nomor wesel (1:10, 1:12).

Cara menutupnya: (a) baca PM 60/2012 dan PD 10 versi teks secara manual, (b) foto lapangan oleh pemilik proyek: bantalan dari atas dan samping, klip, kepala rel, dan ballast di jalur utama dan jalur simpan.

---

## 9. Sumber

- [S1] Peraturan Menteri Perhubungan PM 60 Tahun 2012 tentang Persyaratan Teknis Jalur Kereta Api, teks lengkap: [klaussa.com](https://www.klaussa.com/peraturan/permen-no-60-tahun-2012-peraturan-menteri-perhubungan-nomor-60-tahun-2012-tentang-persyaratan-teknis). Halaman ini terpotong, sehingga sebagian angka (tabel profil rel, bantalan, ballast, penambat) berasal dari ringkasan dan sebaiknya dicocokkan dengan [S2].
- [S2] PDF resmi PM 60/2012 (pindaian): [peraturan.bpk.go.id](https://peraturan.bpk.go.id/Download/138947/pm_no._60_tahun_2012.pdf). Halaman 9 (tabel kelas jalan 1067 mm) dan halaman 32-33 (persyaratan wesel) dibaca langsung dari gambar halaman.
- [S3] Materi tinjauan pustaka rel (tabel R42/R54/R60): [repo.itera.ac.id](https://repo.itera.ac.id/assets/file_upload/SB2208040001/118170072_4_151050.pdf), [situstekniksipil.com](https://www.situstekniksipil.com/2017/11/jalan-rel-uraian-relpotongan-melintang.html)
- [S4] Kapasitas kekuatan lentur bantalan beton (N-67): [e-journal.trisakti.ac.id](https://e-journal.trisakti.ac.id/index.php/semnas/article/download/3382/2868/8725)
- [S5] Perilaku struktur bantalan beton kereta api: [ojs.uniska-bjm.ac.id](https://ojs.uniska-bjm.ac.id/index.php/jurnalkacapuri/article/download/6428/3579); persyaratan bantalan: [repository.umy.ac.id](https://repository.umy.ac.id/bitstream/handle/123456789/8403/7.BAB%20III.pdf?sequence=7&isAllowed=y)
- [S6] PD 10 Perencanaan Konstruksi Jalan Rel (tabel nomor wesel): [kupdf.net](https://kupdf.net/download/pd-10-perencanaan-konstruksi-jalan-rel_5af31212e2b6f53b13238623_pdf)
- [S7] Tinjauan pustaka perencanaan konstruksi jalan rel (kemiringan rel 1:40): [digilib.itb.ac.id](https://digilib.itb.ac.id/assets/files/disk1/485/jbptitbpp-gdl-akhmadsyai-24240-3-2015ta-2.pdf), [eprints.upnjatim.ac.id](https://eprints.upnjatim.ac.id/5945/1/file1.pdf)
- [S8] PT Pindad, Turnout/Wesel: [pindad.com](https://pindad.com/turnout-wesel)
- [S9] Penambat rel, Wikipedia bahasa Indonesia: [id.wikipedia.org](https://id.wikipedia.org/wiki/Penambat_rel)
- [S10] Konstruksi rel kereta api (tipe klip): [hendriyana90.wordpress.com](https://hendriyana90.wordpress.com/konstruksi-rel-kereta-api/)
- [S11] WIKA Beton, artikel bantalan rel: [wika-beton.co.id](https://www.wika-beton.co.id/en/artikel/dulu-dilapisi-kayu-kini-rel-kereta-api-sudah-dilapisi-beton-mengapa/), [produk perkeretaapian](https://www.wika-beton.co.id/en/artikel/3-produk-wika-beton-yang-umum-digunakan-untuk-menunjang-pereketaapian-indonesia/)
- [S12] Waskita Beton, sertifikasi bantalan 1067: [kontan.co.id](https://industri.kontan.co.id/news/bantalan-jalan-rel-1067-buatan-waskita-beton-wsbp-kembali-raih-sertifikasi-produk), [antaranews.com](https://www.antaranews.com/berita/2721397/raih-sertifikasi-bantalan-rel-waskita-beton-bidik-proyek-kereta-api)
- [S13] BSN, SNI 8828:2019: [sispk.bsn.go.id](http://sispk.bsn.go.id/sni/DetailSNI/12672), [pesta.bsn.go.id](https://pesta.bsn.go.id/produk/by_ics/2?ics_no=45)
- [S14] Tabel albedo PBR (beton, aspal, logam): [docs.studio-397.com](https://docs.studio-397.com/x/EgBDAg), [ArtStation: PBR albedo chart](https://shinsoj.artstation.com/blog/Q9j6/pbr-color-space-conversion-and-albedo-chart)
- [S15] Unity, Making believable visuals (logam vs karat): [docs.unity3d.com](https://docs.unity3d.com/es/2021.1/Manual/BestPracticeMakingBelievableVisuals5.html); Filament, material properties: [google.github.io/filament](https://google.github.io/filament/notes/material_properties.html)
- [S16] Forum Trainz: [track with rubbish](https://forums.auran.com/threads/track-with-rubbish-etc.171017), [procedural track or lack thereof](https://forums.auran.com/threads/procedural-track-or-lack-thereof.164682), [Parallax di terrain (forum DTG)](https://forums.dovetailgames.com/posts/293531/)
- [S17] Wiki N3V, HowTo/Build Procedural Track for T:ANE: [game.ts2009.com](https://game.ts2009.com/mediaWiki/index.php/HowTo/Build_Procedural_Track_for_T:ANE)
