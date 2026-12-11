<div align="center">

![ID Track 1067 Concrete PBR](docs/images/banner.png)

# ID Track 1067 Concrete PBR

**Paket aset rel prosedural Indonesia sepur 1067 mm untuk Trainz Railroad Simulator 2019 ke atas (`trainz-build 4.6`).**

[![Lisensi: CC BY-NC-SA 4.0](https://img.shields.io/badge/Lisensi-CC%20BY--NC--SA%204.0-lightgrey.svg)](LICENSE)
[![Trainz: TRS19+](https://img.shields.io/badge/Trainz-TRS19%2B%20(build%204.6)-blue.svg)](#instalasi)
[![Status: WIP](https://img.shields.io/badge/Status-WIP%20(Belum%20Uji%20Surveyor%2FDriver)-orange.svg)](#status)

[English](README.md) · [Bahasa Indonesia](README.id.md)

</div>

---

> [!WARNING]
> **Status: Masih dalam pengembangan (WIP).** Ke-38 aset (`<kuid2:821653:252525226:1>` s.d. `<kuid2:821653:252525263:1>`) sudah ter-commit di Content Manager TRS19 tanpa error (11 Des 2026) dan lolos pemeriksaan lokal `validate_package.py` (`BLOCK=0, FAIL=0, WARN=2, PASS=1296, INFO=40`; 2 peringatan berasal dari lereng `1:1,5` varian `Tinggi`/`Tertimbun`), **namun belum diuji penuh di Surveyor maupun Driver**.  
> Folder `import/` siap-instal (38 aset) sudah masuk repositori lewat Git LFS, sedangkan file `.cdp` dibagikan di halaman **Releases**.

## Fitur Utama

Seluruh geometri, tekstur, config, dan suara dihasilkan dari kode (`source/build_asset.py`). Di Surveyor, aset yang dapat dipilih diawali `i7i7i7i7 - ` (pustaka mesh dan sub-spline komponen memakai `permit-listing 0`).

- **Rel Utama (`ID_1067_Track`)**:
  - Lebar sepur `1067 mm`, pendekatan visual profil rel R54, bantalan beton monoblok (jarak `0,60 m`), penambat elastis tipe-e dengan shoulder cor dan rail pad karet, serta ballast batu pecah.
  - Wesel prosedural (`kind "procedural-track"`): Trainz otomatis membentuk lidah wesel bergerak, batang penghubung (stretcher), frog/wing rail, rel paksa (`check-gauge 1.033`), dan bearer wesel tegak lurus jalur utama (`sleeper_single`).
- **Varian Track (total 38 aset)**:
  - **Warna & profil ballast**: `Baru` (batu abu terang bersih), `Lama` (berdebu gelap), `Tinggi` (profil timbunan 0,75 m, beserta `TinggiBaru` / `TinggiLama`), dan `Tertimbun` (bantalan sebagian tertutup ballast, beserta `TertimbunBaru` / `TertimbunLama`).
  - **Varian khusus**: `BantalanKotor` (bantalan beton berdebu/bernoda oli & karat), `TanpaBallast` (bantalan beton tanpa ballast), dan `KayuTanpaBallast` (bantalan kayu `2000 × 220 × 130 mm` dengan pelat landas baja, tirpon, dan klem).
  - **Varian kondisi & rel**: `Track_Tanah` (ballast bertanah), `Track_Lumpur` (ballast berlumpur), `Track_Rumput` (ballast berumput + rel berkarat), `Track_RelKarat` (ballast standar + rel berkarat), dan `Track_RelBaru` (ballast baru + rel baru bersih), didukung pustaka & spline rel berkarat (`ID_1067_RailLibKarat` / `RailLeftKarat` / `RailRightKarat`) serta rel baru (`ID_1067_RailLibBaru` / `RailLeftBaru` / `RailRightBaru`).
- **Mesin Wesel (`ID_1067_PointMachine_Kanan` / `Kiri`)**:
  - Objek trackside `kind "mojunction"` (offset `±1,75 m`), pendekatan visual **Siemens BSG 9**.
  - Dikendalikan TrainzScript (`source/scripts/id1067_pointmachine.gs`): gerak stang 4,0 detik (`122,5 mm`, 120 frame pada 30 fps) tersinkron dengan suara sintesis 4,75 detik (`id1067_pm_throw.wav`). Parameter dapat diatur per objek di `extensions` (`throw-time-821653`, `invert-821653`, `rod-end-frame-821653`).
- **Material PBR (`m.pbrmetal`) & LOD**:
  - Atlas tekstur `2048 × 2048`: `albedo` (sRGB), `normal` (linear, konvensi OpenGL `+Y`; alpha normal ballast berisi tinggi parallax dangkal), dan `parameters` (RGBA linear: `R` emissive, `G` roughness, `B` AO, `A` metallic — bukan ORM standar).
  - `track-lod-tree` bertingkat: ballast `3 m / 6 m / 12 m` sampai `600 m`; rel `1,5 m` sampai `400 m` (jarak jauh memakai strip rel/bantalan tampak atas pada LOD1/LOD2 ballast); bantalan & penambat `3 m` (`5 × 0,60 m`).

## Galeri Pratinjau

> [!NOTE]
> Gambar di bawah adalah **hasil render Blender** (disimpan bersih di `docs/images/`), bukan tangkapan layar langsung dari dalam game Trainz.

| Rel Beton Lurus | Detail Bantalan, Penambat & Ballast |
|---|---|
| ![Render rel beton lurus](docs/images/preview_straight_track.png) | ![Render dekat bantalan, penambat, dan ballast](docs/images/preview_sleeper_fastener.png) |

| Komponen Junction / Wesel Prosedural | Varian Ballast & Timbunan |
|---|---|
| ![Render komponen junction](docs/images/preview_junction.png) | ![Render varian ballast normal dan tinggi](docs/images/preview_ballast_variants.png) |

| Mesin Wesel BSG 9 (Pendekatan Visual) | Bantalan Kotor, Tanpa Ballast & Kayu |
|---|---|
| ![Render mesin wesel BSG 9](docs/images/preview_point_machine.png) | ![Render varian bantalan kotor, tanpa ballast beton, dan kayu](docs/images/preview_extra_variants.png) |

| Varian Kondisi *(tercermin kiri→kanan: rel baru, rel berkarat, rumput, lumpur, tanah)* | Detail Dekat Rel Berkarat & Rel Baru |
|---|---|
| ![Render varian kondisi](docs/images/preview_condition_variants.png) | ![Render dekat rel berkarat dan rel baru](docs/images/preview_rail_rust_new.png) |

## Unduh

- **Cara paling mudah (file `.cdp`)**: Unduh arsip `.cdp` dari halaman **[GitHub Releases](https://github.com/i7i7s/Mod-Trainz-Railroad---PBR-Procedural-Track/releases)**.
- **Alternatif (folder `import/`)**: Clone repositori ini dengan Git LFS (`git lfs install` + `git lfs pull`), lalu impor langsung ke-38 folder aset dari `import/`.

## Instalasi

1. **Melalui halaman Releases — `.cdp` (disarankan untuk pengguna)**:
   - Unduh `ID_Track_1067_Concrete_PBR_38aset.cdp` dari halaman **[Releases](https://github.com/i7i7s/Mod-Trainz-Railroad---PBR-Procedural-Track/releases)**.
   - Buka **Trainz Content Manager** (TRS19 ke atas, `trainz-build 4.6`).
   - Pilih **Content Manager → Import Content** (atau seret file `.cdp` ke jendela Content Manager), lalu pastikan seluruh 38 aset (`<kuid2:821653:252525226:1>`–`<kuid2:821653:252525263:1>`) ter-commit.
2. **Dari folder `import/` (alternatif / untuk penguji & pengembang)**:
   - Buka **Content Manager → Import Content** dan pilih folder-folder di dalam `import/`.
   - Impor **pustaka lebih dulu**: `ID_1067_MeshLibrary`, `ID_1067_VarLibrary`, `ID_1067_VarLibrary2`, `ID_1067_RailLibKarat`, dan `ID_1067_RailLibBaru`.
   - Lanjutkan mengimpor komponen lainnya (`ID_1067_Rail*`, `ID_1067_Sleepers*`, `ID_1067_Fasteners*`), aset `ID_1067_Track*`, dan `ID_1067_PointMachine_*`.
   - **Catatan impor ulang**: Saat mengimpor ulang aset yang sudah terpasang, Content Manager membiarkannya berstatus `Open for Edit` (*Skipped commit*), jadi lakukan commit manual (pustaka lebih dulu).
   - Pastikan ke-38 aset ter-commit tanpa status `Faulty` atau `Open for Edit`. Di Surveyor, cari awalan `i7i7i7i7 - ID Track 1067 ...` pada alat Track dan `i7i7i7i7 - ID Mesin Wesel BSG9 1067 ...` pada objek Trackside.

## Membangun Ulang dari Sumber

Kebutuhan: **Blender 5.3.0** dan **Python 3**.

1. Pastikan `source/id_track_1067.blend` **tidak** sedang terbuka di UI Blender (build headless menyimpan `.blend` setelah tiap tahap). Salin cadangan `source/id_track_1067.blend` ke `source/work/` sebelum perubahan besar.
2. Jalankan build headless dari root proyek:

```powershell
& "C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe" -b --factory-startup --python source\build_asset.py -- all
```

Untuk membangun ulang tahap tertentu saja (misalnya config dan validasi):

```powershell
& "C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe" -b --factory-startup --python source\build_asset.py -- assets validate
```

3. Jalankan validator lokal:

```powershell
python source\validate_package.py
```

Periksa `validation_report.txt` dan pastikan `BLOCK=0` serta `FAIL=0`.

4. Sebelum melakukan commit, jalankan pemindai privasi:

```powershell
python tools\privacy_scan.py
```

## Struktur Folder

```text
ID_Track_1067_Concrete_PBR/
├── .github/ISSUE_TEMPLATE/   # Template laporan bug & permintaan fitur
├── docs/images/              # Logo, banner, dan render pratinjau bersih
├── import/                   # 38 folder aset Trainz siap-instal (lewat Git LFS)
├── source/
│   ├── build_asset.py        # Sumber kebenaran untuk mesh, tekstur, suara, config
│   ├── validate_package.py   # Pemeriksa lokal paket & geometri -> validation_report.txt
│   ├── set_kuid.py           # Pengubah KUID (KUID sudah final; jangan dijalankan lagi)
│   ├── id_track_1067.blend   # Scene kerja Blender
│   ├── limitations_ID.txt    # Daftar keterbatasan teknis
│   ├── scripts/              # TrainzScript (id1067_pointmachine.gs)
│   └── texture_sources/      # Foto sumber milik penulis & gambar referensi
├── tools/
│   └── privacy_scan.py       # Memindai path pengguna & nama akun sebelum commit
├── AUDIT_LANJUTAN.md         # Laporan audit lanjutan multi-agent & rencana batch A0-A3
├── AUDIT_MODEL_3D.md         # Audit awal model 3D/PBR beserta sumber
├── HANDOFF.md                # Catatan serah terima & pipeline build
├── asset_manifest.csv        # Daftar 38 aset, KUID, kind, dan dependensi
├── CHANGELOG.md              # Riwayat perubahan
├── CONTRIBUTING.md           # Panduan laporan bug & kontribusi
├── CREDITS.md                # Asal tekstur, alat, dan referensi standar
├── LICENSE                   # Teks lengkap resmi CC BY-NC-SA 4.0 (aset)
├── LICENSE-CODE              # Lisensi MIT (skrip Python & TrainzScript)
├── README.md                 # Dokumentasi bahasa Inggris
└── README.id.md              # Dokumentasi bahasa Indonesia
```

*(Catatan: `*.cdp`, `previews/`, `source/id_track_1067.blend`, dan `source/work/` dikecualikan di `.gitignore`.)*

## Akurasi dan Sumber

Rincian parameter teknis dan pemeriksaannya didokumentasikan di [AUDIT_LANJUTAN.md](AUDIT_LANJUTAN.md) dan [AUDIT_MODEL_3D.md](AUDIT_MODEL_3D.md).

### Terverifikasi dari sumber primer/resmi
- **Lebar sepur (`1,067 m`) & jarak bantalan (`0,600 m`)**: sesuai PM 60/2012 (Peraturan Menteri Perhubungan No. 60 Tahun 2012).
- **Check-gauge wesel (`1,033 m`)**: `1067 - 34 mm` celah rel paksa, berada di rentang `1031–1043 mm` untuk wesel R54 lebar 1067 mm (PM 60/2012 butir 3.1.2.8 b.5–b.6).
- **Bahu & lereng ballast**: puncak bahu `1,50 m` dari sumbu jalur (bahu `50 cm`) dengan kemiringan maksimal `1:2` sesuai PM 60/2012 (dijadwalkan diterapkan secara parametrik pada batch A1).
- **Tanda cetak bantalan**: mengacu draf RSNI3 8828-1 pasal 7 (tulisan timbul "1067" di satu ujung, tahun timbul + kode cat di ujung lain, tanpa logo perusahaan).

### Sumber sekunder & perkiraan visual
- **Profil rel R54** (tinggi `159 mm`, kepala `70 mm`, kaki `140 mm`, badan `16 mm`) dan **kemiringan rel** (saat ini tegak `0`; kemiringan `1:40` hanya bersumber sekunder yang mengutip PD 10 dan ditunda hingga uji Surveyor).
- **Dimensi bantalan beton**: saat ini `2000 × 200/260 × 200/170 mm` (perkiraan visual); pada batch A1 direncanakan diperbarui ke tinggi `210 mm` (dudukan) / `190 mm` (tengah) dan lebar `150 mm` (atas) / `250 mm` (bawah dudukan) / `226 mm` (bawah tengah) mengacu brosur WIKA N-67 & makalah Trisakti 2018.
- **Penambat & shoulder**: saat ini berbentuk klip e tinggi di atas shoulder kotak; pada batch A2 direncanakan diubah ke bentuk e-clip mendatar dan cast shoulder.
- **Panjang komponen wesel**: parameter visual (`lidah 5,0 m`, `taper 2,5 m`, `check rail 3,0 m`, `wing rail 1,6 m`).
- **Bantalan kayu & pelat landas** (`2000 × 220 × 130 mm`), **mesin wesel BSG 9** (dimensi rumah mesin diperkirakan; suara `id1067_pm_throw.wav` hasil sintesis).

## Batasan yang Diketahui

Dirangkum dari [source/limitations_ID.txt](source/limitations_ID.txt) dan [AUDIT_LANJUTAN.md](AUDIT_LANJUTAN.md):
- Belum diuji di Surveyor maupun Driver Trainz (baru diuji commit di Content Manager pada 18 Okt 2026 serta validasi lokal).
- Kemiringan rel `1:40` belum dimodelkan; satu nilai `check-gauge` (`1,033`) dipakai untuk semua varian.
- Bantalan wesel (`sleeper_single`) diregangkan secara lateral oleh Trainz; `blade_slidechair` belum dirender oleh engine Trainz menurut wiki N3V.
- Tidak ada varian musim salju, endcap, maupun diamond crossing (tidak didukung sistem procedural track Trainz).
- `Track_TanpaBallast` memakai bidang tersembunyi `1 mm` di kaki rel kiri (secara teori dapat terlihat sebagai garis tipis di celah frog) dan berhenti digambar di atas jarak 400 m.
- `Track_BantalanKotor` masih memakai strip LOD jauh bantalan bersih di atas 150 m (diperbaiki di batch A3).
- `Track_Tinggi` memiliki tanggul turun `0,75 m` di bawah spline sehingga tertanam pada terrain datar kecuali spline dinaikkan sekitar 0,7 m.
- Tekstur saat ini masih memiliki sambungan ubin (seam) pada ballast, saturasi karat berlebih, dan nilai metallic non-fisik pada klip/shoulder (diperbaiki di batch A2/A3).

## Roadmap

Rencana batch perbaikan sesuai [AUDIT_LANJUTAN.md](AUDIT_LANJUTAN.md):
- **Batch A0**: Infrastruktur, perluasan pemeriksaan validator, kompresi PNG lebih hemat, menonaktifkan stamp render Blender, dan penjagaan privasi.
- **Batch A1**: Dimensi bantalan N-67 (`210/190 mm`) dan profil ballast parametrik (puncak bahu `1,50 m`, crib `0,080 m`).
- **Batch A2**: Geometri e-clip & cast shoulder baru, kalibrasi material PBR, jalur roda mengilap & warna karat rel, serta `U_RAIL = 1.5`.
- **Batch A3**: Tekstur ballast periodik bebas seam, strip LOD jauh khusus `Track_BantalanKotor`, rebuild penuh dari path netral (`0` temuan privasi), impor ulang CM, dan uji Surveyor/Driver.
- **Varian pasca-A3**: Varian DE clip ("jalur lama"), varian rel R42, dan varian kondisi (rel berkarat, rel baru bersih, ballast tanah/lumpur).

## Kredit, Lisensi & Penafian

- **Penulis**: `i7i7i7i7`
- **Lisensi Aset**: Mesh, tekstur, config, suara, dan gambar dilisensikan di bawah **[Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)](LICENSE)**.
- **Lisensi Kode**: Skrip Python (`source/*.py`, `tools/*.py`) dan TrainzScript (`source/scripts/`) dilisensikan di bawah **[MIT License](LICENSE-CODE)**.
- Lihat [CREDITS.md](CREDITS.md) untuk daftar sumber tekstur, perangkat lunak, dan acuan standar teknis.

> **Disclaimer:** Proyek ini tidak berafiliasi dengan PT KAI, DJKA, Pindad, Pandrol, WIKA Beton, Siemens, atau N3V Games. Nama-nama tersebut hanya dipakai sebagai keterangan.
