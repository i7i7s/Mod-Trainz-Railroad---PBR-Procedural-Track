# AUDIT LANJUTAN (tim agent): ID Track 1067 Concrete PBR

Tanggal: 7 Desember 2026. Status: **hanya laporan. Model, tekstur, dan config belum diubah.**
Lanjutan dari [AUDIT_MODEL_3D.md](AUDIT_MODEL_3D.md). Perbaikan #1 (check-gauge 1.033) sudah selesai pada 6 Desember.

Laporan lengkap tiap agent ada di [source/work/audit_agen_20261207/](source/work/audit_agen_20261207/) (nama akun sudah disamarkan; sebagian tautan ke file kerja scratchpad di dalamnya bisa hilang). Folder `source/work/` tidak boleh ikut dirilis:
`riset.md` (standar dan sumber), `geometri.md` (rencana kode), `tekstur.md` (PBR), `rilis.md` (kesiapan rilis), `tinjauan.md` (tinjauan silang dan keputusan).

Label: **TERVERIFIKASI** (sumber resmi, angka tertulis), **SEKUNDER** (brosur, makalah), **DUGAAN**. "Dicek peninjau" artinya sumbernya dibuka ulang oleh agent kedua.

---

## 1. Cara kerja tim

| Agent | Tugas | Komunikasi |
|---|---|---|
| peneliti-standar | riset web: klip, bantalan N-67, ballast, R42, SNI | menjawab pertanyaan geometri dan peninjau |
| auditor-geometri | memetakan #2, #3, #4, #6, #7, #9 ke `build_asset.py`, menguji di **salinan** .blend | bertanya ke peneliti dan tekstur, menjawab peninjau |
| auditor-tekstur | mengukur ulang PBR per region atlas, rencana #5, #8, #10 | menjawab geometri dan peninjau |
| pemeriksa-rilis | KUID, dependensi, lisensi, merek, privasi, ukuran | menjawab peninjau |
| peninjau | membuka ulang sumber kunci, memutuskan kontradiksi, menyusun rencana | mengirim pertanyaan lanjutan ke keempat agent |

Pesan antar agent diteruskan lewat orkestrator. Ada dua putaran tanya-jawab.

---

## 2. Keputusan yang mengubah audit lama

| Hal | Audit lama | Sekarang | Dasar |
|---|---|---|---|
| Tipe klip | DE clip | **e-clip tipe Pandrol** (buatan Pindad/Pandrol) di atas cast shoulder | Makalah Politeknik Perkeretaapian Madiun (Atlantis Press, hal. 461): DE clip "kini jarang" (dicek peninjau). Brosur WIKA mencantumkan "Pindad E-Clip" pertama. |
| Tinggi bantalan | 215 mm | **210 mm di dudukan, 190 mm di tengah** | Brosur WIKA N-67 dan tabel makalah Trisakti 2018 (tipe 5: 15/25/21 cm di dudukan, 15/22,6/19 cm di tengah). SEKUNDER. Angka 215 tidak punya sumber. |
| Lebar bantalan | atas 200, bawah 260 | **atas 150; bawah 250 di dudukan, 226 di tengah** | Sama. Luas tengah = 85% luas dudukan, sesuai draf SNI. |
| Ballast di sela bantalan | "BELUM TERVERIFIKASI" | **rata dengan permukaan bantalan** menurut aturan | PM 60/2012 hal. 27 butir d (TERVERIFIKASI, dicek peninjau). Model memakai kompromi, lihat 4. |
| Bahu ballast | 50-60 cm | **puncak bahu 1,50 m dari sumbu** (bahu 50 cm) | PM 60 hal. 56, b = 150 cm (dicek peninjau). Kaki ±1,88 m tetap aman untuk jarak sumbu jalur ganda 4,0 m. |
| Tanda cetak | logo bola dunia + "N-67" di tengah | **"1067" timbul di bahu satu ujung; tahun timbul + kode cat di ujung lain**, tanpa logo | Draf RSNI 8828-1 pasal 7. Logo bola dunia dan "1024" tidak ditemukan di sumber mana pun. |
| Rel miring 1:40 (#4) | dikerjakan | **ditunda** | Nilai 1:40 hanya sumber sekunder. Di Trainz rel lantak wesel ikut miring (tidak bisa tegak). Harus diuji di Surveyor dulu. |

---

## 3. Temuan baru (tidak ada di audit lama)

**Privasi (memblokir rilis).** Path folder pengguna Windows (berisi nama akun) tertanam di **81/81 FBX** dan **27/27 thumbnail.jpg**, juga di 15 dari 16 PNG di `previews/`. Jumlah ini dihitung ulang oleh orkestrator dengan skrip Python (pencarian byte, nama disamarkan), hasilnya sama dengan temuan pemeriksa-rilis dan peninjau.
- FBX: exporter FBX Blender menulis path absolut `.blend` dan PNG walaupun `path_mode="STRIP"`.
- Thumbnail dan preview: metadata render Blender (`use_stamp_filename`, `use_stamp_date`). `setup_render` (baris 1633) tidak mematikannya.
- PNG tekstur di `import/` bersih.

**Tekstur.**
1. Sambungan (seam) terlihat di tepi ubin albedo ballast, semua varian. Penyebab: `stage_tex_ballast` baris 1125, 1132, 1137 memakai posisi dunia yang tidak periodik.
2. Tekstur rel putus tiap 1,5 m karena `U_RAIL` 2,0 ≠ panjang potongan rel 1,5. Perbaikan: `U_RAIL = 1.5`.
3. Track_BantalanKotor sekitar 73% lebih terang dari jarak 150 m, karena strip LOD jauh dibuat dari bantalan bersih.
4. Metallic setengah-setengah (tidak fisik): klip 0,74, tepi kepala rel 0,52, shoulder 0,12, pelat baja kayu 0,34, sebagian mesin wesel 0,43.
5. Ukuran: PNG ditulis tanpa filter (bisa hemat 12-38% tanpa mengubah piksel). Ballast "standar" punya salinan identik (29,5 MB terbuang). Atlas bantalan kotor cukup 2048×512.
6. Yang sudah benar: normal map OpenGL (+Y), semua ukuran pangkat dua, emissive 0.

**Geometri.**
1. Klip sekarang melayang 2,6 mm di atas kaki rel dan menjulang 75 mm di atas bantalan.
2. `SHOULDER_Z` tidak dipakai di mana pun. `CRIB_Z` hanya dipakai untuk bake strip jauh; mesh ballast memakai angka tetap.
3. `STEEL_Z` ditulis tetap, sehingga build R42 akan crash dan bantalan kayu melayang 21 mm.
4. Daftar tahap build di audit lama kurang `tex_variants`. `main()` selalu menjalankan tahap menurut urutan `STAGES`.
5. `variants` memakai `far_*.npz` lama tanpa peringatan jika tahap bake strip jauh tidak ikut dijalankan.

**Rilis.**
- Bersih: KUID unik dan berurutan (226-252), dependensi eksternal nol, semua path mesh dan tekstur ada, tidak ada logo/nama perusahaan di tekstur, tidak ada sisa 1.025, validator PASS=805.
- Kurang: lisensi dan kredit tidak ada sama sekali; asal 4 JPG di `texture_sources/` tidak tercatat; README dan header validation_report usang; 7 komponen tanpa `description`; README masih menyuruh pengguna menjalankan `set_kuid.py`.
- Isi Content Manager usang: semua config diubah setelah commit CM 18 Oktober.

---

## 4. Rencana perbaikan (urut)

Prinsip: satu batch = snapshot → satu build headless → `validate_package.py`. Rollback = salin balik snapshot.

### A0. Infrastruktur, tanpa perubahan tampilan (sekitar 2 menit)
- Validator baru: gauge interpolasi per LOD kiri/kanan; cek tinggi/lebar bantalan (V21), penambat di dalam bidang atas (V20), celah kaki klip (V14), tinggi klip (V15), crib vs stang mesin wesel (V17), config vs mesh `spacing-length` (V22); metallic biner dan albedo logam ≥ sRGB 170 (WARN dulu); rasio seam ballast dan rel (WARN); stempel waktu `far_*.npz`; **pindaian privasi** (pola `X:\Users\` dan `/Users/`, chunk teks PNG; WARN dulu, FAIL mulai A3).
- `write_png`: filter Up + zlib 9 (piksel harus identik).
- `setup_render`: matikan semua `use_stamp_*`.
- Sisipkan tahap `tex_far_var` ke `STAGES` sesudah `tex_variants`.
- Pindaian privasi wajib diuji dulu terhadap keluaran sekarang (contoh positif yang diketahui: 81 FBX dan 27 thumbnail harus tertandai). Uji pertama orkestrator dengan `grep` di bash memberi hasil 0 yang salah karena masalah escape, jadi "0 temuan" di A3 baru berarti jika pemindai terbukti bisa menandai contoh positif.
- Lulus jika tidak ada FAIL palsu pada keluaran sekarang dan gauge tetap 1,067.

**Status A0: selesai 10 Desember 2026.** Snapshot: `source/work/snapshot_before_A0_20261210_1633/`.
- Validator: `BLOCK=0, FAIL=0, WARN=26, PASS=827, INFO=25`. Semua WARN adalah keadaan lama yang memang dijadwalkan diperbaiki di A1-A3.
- Gauge LOD0/1/2 = 1,067 (interpolasi edge). Puncak semua rel, lidah, check rail, dan wing rail = 0,300.
- Pemindai privasi lulus uji contoh positif/negatif dan menemukan 123 file: 81 FBX + 27 thumbnail di `import/`, 15 PNG di `previews/`.
- `write_png` memilih filter PNG per gambar (tanpa filter atau Up), zlib 9. Diuji pada 3 atlas: piksel identik; albedo -10%, normal -38%, parameters -5%. Filter Up saja justru memperbesar peta parameters 14%, jadi tidak dipakai untuk semua.
- `setup_render`: semua `use_stamp_*` mati. Render uji PNG/JPEG tidak memuat path pengguna; JPEG hanya menyimpan info mesin render "cycles". File lama di `import/` dan `previews/` baru bersih setelah dirender ulang (A1-A3).
- Tahap kosong `tex_far_var` sudah ada di `STAGES`.
- Catatan ukur: celah kaki klip di mesh = 5,97 mm (vertex terendah ring 6 sisi). Laporan geometri menyebut 2,6 mm karena dihitung dari jari-jari tabung. Di A2, cek V14 diukur di mesh seperti sekarang.
- WARN `far_strip.npz` lebih lama dari `geo_stats.json`: tahap geo pernah dijalankan ulang setelah bake strip jauh (12 Okt). Strip jauh wajib dibake ulang di A1.
- Blender Steam sudah naik ke 5.3.1. Semua uji A0 jalan di versi itu.

### A1. Bantalan + ballast (#3, #7, #6), sekitar 15-18 menit
| Parameter | Sekarang | Baru | Label |
|---|---|---|---|
| `SLEEPER_H` | 0,200 | 0,210 | SEKUNDER |
| tinggi tengah | 0,170 | 0,190 (turun 0,020) | SEKUNDER |
| `SLEEPER_W_TOP` | 0,200 | 0,150 | SEKUNDER |
| `SLEEPER_W_BOT` dudukan / tengah | 0,260 / - | 0,250 / 0,226 | SEKUNDER |
| batas dudukan datar / tengah | - | \|x\| 0,42 / 0,22, transisi lurus | DUGAAN (marjin 13,5 mm ke shoulder) |
| pad | y ±0,080 | y ±0,060 | DUGAAN |
| ballast `normal` | puncak 1,35-1,45, angka tetap | parametrik: puncak 1,50, lereng 1:2, kaki 1,88 | TERVERIFIKASI (PM 60) |
| `CRIB_Z` (normal) | ~0,070 | 0,080 | kompromi agar stang mesin wesel terlihat |
- Permukaan atas rel tetap 0,300, gauge 1,067. Varian Tinggi/Tertimbun yang sesuai aturan "rata dengan bantalan".

### A2. Penambat + warna rel (#2, PBR klip, #5, `U_RAIL`), sekitar 20-22 menit
- e-clip: batang Ø19 mm (Pandrol 18-20 mm, TERVERIFIKASI), tinggi ≤ 60 mm di atas bantalan, kaki klip menekan bibir insulator 5 mm (bukan baja). Diuji di salinan: lolos tapi mepet (tinggi 59,9 mm, jarak ke shoulder 1,1 mm). Lebar klip melintang 109 mm, 14 mm lebih lebar dari angka sekunder 95 mm.
- Shoulder: blok dasar x 0,080-0,135, y ±0,045, tertanam 30 mm, terlihat 15 mm; menara mata dipendekkan ke y −0,028..+0,020. DUGAAN, cocokkan dengan foto.
- Kait transformasi (identitas) dipasang untuk #4 nanti.
- `R_FAST` dibagi ulang: klip U 0-0,375, shoulder 0,375-0,75, pad 0,75-0,875, insulator/pelat geser/stretcher 0,875-1.
- PBR: klip metallic 0, sRGB ±62, roughness 0,55-0,70; shoulder metallic 0, sRGB (73,60,55); atas pelat geser metallic 1.
- Rel: jalur roda 32 mm, sRGB ±186-198, metallic 1, roughness 0,18-0,28; tepi kepala metallic 0, roughness 0,55-0,72; badan rel sRGB (84-90, 62-67, 54-58), saturasi turun dari 0,52 ke ±0,35.
- `U_RAIL` = 1,5.

### A3. Seam ballast, strip jauh BantalanKotor, build penuh bersih (sekitar 30-35 menit)
- Seam ballast diperbaiki (warna dan noise dibuat periodik).
- Strip jauh dan mesh LOD1/2 sendiri untuk Track_BantalanKotor (KUID tetap).
- Build **penuh** dari path netral, misalnya `subst T: <folder proyek>`, agar FBX tidak membawa path pengguna. Pindaian privasi harus 0 temuan (FAIL).
- Lalu impor ulang semua 27 aset ke Content Manager dan commit.

### B. Butuh keputusan kamu
| No | Keputusan | Saran |
|---|---|---|
| B1 | Tipe klip | e-clip. DE clip bisa jadi varian "jalur lama" nanti |
| B2 | Tampilan jalur utama di README | `normal` (mesin wesel aman), `tinggi` disebut sebagai versi sesuai PM 60 |
| B3 | Tanda cetak #8 | ikuti draf SNI, tanpa logo sampai ada foto. Kerjakan setelah A1 |
| B4 | **Lisensi paket, kredit, asal 4 JPG sumber tekstur, disclaimer Siemens/KAI** | memblokir rilis. Contoh: `license "CC BY-NC-SA 4.0"` di config + teks lengkap di README |
| B5 | Hapus duplikat ballast, kecilkan atlas kotor | ya, setelah A3 dan uji di game |
| B6 | #9 varian R42 (6 aset baru, KUID 252525253-258) | setelah A3 |
| B7 | #10 varian kondisi (rel berkarat, rel baru, tanah, lumpur) | setelah rilis pertama |
| B8 | Bahu ballast 50 cm (tabel penampang) vs 60 cm (tabel kelas I) | 50 cm |

#### Keputusan pemilik (10 Desember 2026)
| No | Keputusan |
|---|---|
| B1 | **Keduanya.** Track utama memakai e-clip (batch A2). DE clip dibuat sebagai varian "jalur lama" dengan aset dan KUID baru, setelah A3. |
| B2 | **Normal 8 cm.** `CRIB_Z` 0,080 untuk profil normal. README menyebut varian Tinggi/Tertimbun sebagai versi yang sesuai PM 60 (ballast rata dengan bantalan). |
| B3 | **Ikuti draf SNI.** "1067" timbul di satu ujung, tahun acak + kode cat di ujung lain, tanpa logo. Dikerjakan setelah A1. |
| B4 | **Lisensi CC BY-NC-SA 4.0.** Empat JPG di `source/texture_sources/` adalah **foto milik pemilik proyek**, jadi boleh dipakai dan cukup dicatat di kredit. Nama/handle penulis untuk kredit ditanyakan saat menulis README rilis (jangan diisi otomatis dari data akun). Disclaimer merek (Siemens, KAI, Pindad, Pandrol) tetap ditambahkan. |
| B5 | **Ya.** Hapus duplikat ballast dan kecilkan atlas bantalan kotor, setelah A3 dan uji di game. |
| B6 | **Ya.** Varian R42 (6 aset baru), setelah A3. |
| B7 | **Ya.** Varian kondisi: rel berkarat, rel baru, ballast tanah, lumpur (lewat tekstur), setelah A3. |
| B8 | **50 cm.** Puncak bahu 1,50 m dari sumbu. |

Urutan aset baru setelah A3 (KUID mulai 252525253, didaftarkan lewat `ASSETS`/`EXTRA_ASSETS`): varian DE clip, R42, varian kondisi. Jumlah KUID pastinya ditetapkan saat perencanaan batch tersebut.

### C. Ditunda sampai ada uji di Trainz atau foto
- #4 rel 1:40 (uji wesel beton dan kayu, tumit lidah, pelat geser). Rollback `RAIL_CANT = 0`.
- Dimensi akhir e-clip/shoulder, tinggi crib nyata, lekukan tengah bantalan, lebar jalur roda.
- Parallax ballast (alpha normal map berisi tinggi): uji performa TRS19.
- Apakah CDP membawa FBX sumber: ekspor CDP lalu periksa isinya.

---

## 5. Foto yang paling membantu (simpan di `source/texture_sources/referensi/`)
1. Klip + shoulder dari samping dan atas, dengan kaki rel atau penggaris terlihat.
2. Kedua ujung bantalan dari atas (tanda timbul).
3. Bantalan dari samping (lekukan tengah, lebar atas).
4. Ballast di sela bantalan di jalur utama dan di dekat mesin wesel.
5. Kepala rel dari atas (lebar jalur roda mengilap).

## 6. Yang tetap belum terverifikasi
Sumber primer untuk 1:40 dan rel tegak di wesel (PD 10 tidak bisa diakses); panjang lidah wesel R54 1:10/1:12; check-gauge wesel R42; ukuran bantalan kayu; ukuran cast shoulder; lebar jalur roda; arti persis "bahu sisi bantalan" di draf SNI (paling mungkin ujung bantalan di luar dudukan rel).
