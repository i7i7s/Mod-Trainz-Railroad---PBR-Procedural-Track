ID Track 1067 Concrete PBR - Paket procedural track Trainz (TRS19 ke atas)
===========================================================================

Rel utama Indonesia jalan rel 1067 mm: rel R54 (pendekatan visual), bantalan beton monoblok, penambat elastis
tipe-e dengan shoulder cor dan rail pad, ballast batu pecah. Material PBR m.pbrmetal. Aset utama berjenis
kind "procedural-track", sehingga Trainz membentuk lidah wesel bergerak, frog/wing rail, dan check rail
secara otomatis saat junction dibuat.

STATUS PENTING
--------------
* KUID sudah dipasang: <kuid2:821653:252525226:1> .. <kuid2:821653:252525263:1> (38 aset, lihat
  asset_manifest.csv). 252525253..263 adalah varian kondisi (11 Des 2026), lihat MOD TAMBAHAN: VARIAN KONDISI.
  Langkah 1 tidak perlu dijalankan lagi, kecuali Anda ingin memakai ID lain.
* Paket sudah diperiksa secara lokal (lihat validation_report.txt: 0 FAIL). Aset dasar dan varian ballast
  sudah diimpor pengguna ke TRS19 dan ter-commit. Impor 18 Okt 2026 pukul 21:07: ke-27 aset (termasuk mesin
  wesel v2 dan varian bantalan kotor/tanpa ballast/kayu) ter-commit di Content Manager TRS19 tanpa error.
  Peringatan yang muncul ("shading mode not recognized: Phong", "Not suitable for vcache optimization",
  "Simplified dummy tracks with just one key") tidak berbahaya. Uji di Surveyor/Driver belum dilaporkan.
* Batch varian kondisi (11 Des 2026) BELUM diimpor ke Content Manager: 11 aset baru (KUID 252525253..263),
  ditambah aset lama yang isinya berubah: ID_1067_VarLibrary (mesh varian baru), ID_1067_VarLibrary2 (atlas
  kayu dari foto) dan kedua ID_1067_PointMachine (suara baru). Impor ulang ke-38 aset.

ISI FOLDER
----------
source/
  id_track_1067.blend      file Blender yang bisa diedit (koleksi EXPORT, BAKE_*, PREVIEW)
  build_asset.py           script pembuat seluruh paket, bisa dijalankan ulang (parameter di bagian atas, P = {...})
  validate_package.py      pemeriksaan lokal, menulis validation_report.txt
  set_kuid.py              mengganti KUID placeholder dengan KUID Anda
  limitations_ID.txt       daftar keterbatasan (juga dicantumkan di laporan)
  texture_sources/         4 foto albedo sumber, gambar referensi, 7 tekstur buatan AI (ASAL_BAHAN_AI.txt)
  sound_sources/           bahan suara mesin wesel buatan AI
  work/                    data bake antara (.npz), statistik geometri, log build
import/                    7 aset Trainz, masing-masing berisi config.txt + thumbnail.jpg
  ID_1067_MeshLibrary/     kind "mesh": 30 FBX + 6 PNG + 6 texture.txt (dipakai semua aset lain)
  ID_1067_Track/           procedural-track, track-type "ballast", istrack 1  <- yang dipilih di Surveyor
  ID_1067_RailLeft/        rail-left  (rel + wingrail, checkrail, blade, blade_stretcher)
  ID_1067_RailRight/       rail-right
  ID_1067_Sleepers/        sleepers   (bantalan + sleeper_single untuk area wesel)
  ID_1067_FastenersLeft/   chairs-left  (penambat + chair_single + blade_slidechair)
  ID_1067_FastenersRight/  chairs-right
previews/                  render: lurus, lengkung R150, detail kepala rel, bantalan/penambat, ballast, komponen junction
asset_manifest.csv         daftar KUID, kind, dan dependensi
validation_report.txt      hasil pemeriksaan + jumlah triangle per mesh + keterbatasan

LANGKAH 1 - PASANG KUID ANDA
----------------------------
Anda memerlukan creator/user ID Trainz (dari akun Trainz/N3V Anda) dan 7 asset ID yang belum pernah dipakai.
Jangan memakai KUID milik orang lain.
    cd source
    python set_kuid.py <user_id_anda> <asset_id_awal>
    python validate_package.py          (status BLOCK harus hilang)
Hasil: MeshLibrary = awal+0, Track = +1, RailLeft = +2, RailRight = +3, Sleepers = +4,
FastenersLeft = +5, FastenersRight = +6.

LANGKAH 2 - IMPOR LEWAT CONTENT MANAGER
---------------------------------------
1. Tutup Surveyor/Driver. Buka Content Manager (TRS19/TRS22/Trainz Plus).
2. Impor ke-7 folder di dalam import/. Content Manager menerima folder aset berisi config.txt, baik dengan
   drag-and-drop folder ke jendela CM maupun lewat menu impor konten (nama menu berbeda antarversi).
   Urutan yang aman: ID_1067_MeshLibrary dulu, lalu RailLeft, RailRight, Sleepers, FastenersLeft,
   FastenersRight, terakhir ID_1067_Track.
3. Saat commit pertama, CM mengubah setiap .fbx menjadi .trainzmesh dan membuat file animasi .kin untuk
   lidah wesel dan stretcher. Periksa log commit ID_1067_MeshLibrary:
   - Nama .kin yang diharapkan: id1067_blade_left_scene.kin, id1067_blade_right_scene.kin,
     id1067_stretcher_scene.kin. Jika CM membuat nama lain, buka RailLeft/RailRight untuk diedit,
     samakan tag 'anim' dengan nama di log, lalu commit ulang.
   - Tinjau semua error/peringatan. Peringatan ASSIMP seperti "Skipping one or more lines" boleh diabaikan
     (lihat wiki HowTo/Export Blender FBX Animation).
4. Jangan menyalin file ke folder database Trainz secara manual. Semua impor harus lewat CM.

LANGKAH 3 - MEMASANG REL DI SURVEYOR
------------------------------------
1. Buka rute di Surveyor, pilih alat Track, cari "ID Track 1067 Concrete PBR". Hanya aset ini yang tampil,
   karena komponen lain memakai permit-listing 0.
2. Gambar spline seperti track biasa. Rel, bantalan, dan penambat menempel otomatis lewat attached-splines.
3. Jarak bantalan mengikuti sleeper-pitch 0,60 m. Panjang mesh: ballast 12 m (LOD0 3 m), rel 6 m
   (LOD0 1,5 m), bantalan/penambat 3 m.

LANGKAH 4 - MEMBUAT JUNCTION (WESEL)
------------------------------------
1. Tarik spline baru dari titik di tengah jalur ID Track 1067 yang sudah ada, atau sambungkan spline baru ke
   titik spline yang ada. Trainz membuat junction di titik itu.
2. Jika geometri valid (sudut cabang wajar, kedua jalur memakai ID Track 1067 Concrete PBR), sistem
   procedural junction memotong rel, membuat lidah wesel (blade), frog/wing rail, dan check rail, serta
   mengganti bantalan biasa dengan sleeper_single yang diregangkan. sleepers-orientation "straightest"
   membuat bantalan wesel tegak lurus jalur lurus, seperti wesel beton di lapangan.
   Lidah dimodelkan lurus (syarat N3V) dan ditekuk oleh Trainz mengikuti busur jalur belok, sehingga
   bentuknya melengkung dan menempel ke rel lantak. Crossover = dua junction yang saling berhadapan.
   Diamond crossing (rel bersilangan X tanpa lidah) belum didukung sistem procedural Trainz.
3. Uji junction kiri dan kanan. Di Driver, ganti arah wesel dan periksa: lidah berputar (animasi 5 derajat
   diputar sebagian sesuai sudut), stretcher ikut bergerak, kereta lewat di kedua arah, dan transisi LOD
   saat kamera menjauh.
4. Penggerak wesel visual dengan animasi dan suara: lihat MOD TAMBAHAN: MESIN WESEL BSG 9.

MOD TAMBAHAN: VARIAN BALLAST
----------------------------
Folder import/ baru (impor ID_1067_VarLibrary lebih dulu):
  ID_1067_VarLibrary         kind "mesh": mesh + tekstur ballast varian (tidak tampil di Surveyor)
  ID_1067_Track_Baru         ballast baru: batu abu terang bersih, sedikit debu
  ID_1067_Track_Lama         ballast lama: batu gelap, berdebu, sela batu penuh tanah halus
  ID_1067_Track_Tinggi       ballast standar, profil tinggi (ballast penuh setinggi bantalan + tanggul tinggi)
  ID_1067_Track_TinggiBaru   profil tinggi + ballast baru
  ID_1067_Track_TinggiLama   profil tinggi + ballast lama
  ID_1067_Track_Tertimbun      bantalan tertimbun: di luar rel tertutup ballast (~2 cm di atas bantalan),
                               di dalam rel tertimbun tipis (sisi tertutup, permukaan atas masih terlihat)
  ID_1067_Track_TertimbunBaru  tertimbun + ballast baru
  ID_1067_Track_TertimbunLama  tertimbun + ballast lama
Semua varian memakai rel, bantalan, dan penambat yang sama dengan paket utama, jadi junction bekerja sama.
Varian dengan ballast berbeda bisa disambung pada spline yang berurutan.
Profil Tinggi: tanggul turun 0,75 m di bawah spline. Di tanah datar (terrain setinggi spline) tanggul itu
tertanam, sehingga yang tampak hanya ballast ~1,5 cm lebih tinggi di antara bantalan dan bahu ~5 cm lebih lebar
dibanding profil normal. Ini disengaja (profil untuk jalur di atas timbunan). Agar tanggul terlihat, NAIKKAN spline
jalur ~0,7 m di atas terrain (atur ketinggian titik spline di Surveyor) atau turunkan terrain di sekitarnya.

MOD TAMBAHAN: BANTALAN KOTOR, TANPA BALLAST, BANTALAN KAYU
---------------------------------------------------------
Folder import/ baru (impor ID_1067_VarLibrary2 lebih dulu, lalu komponen, terakhir aset Track_*):
  ID_1067_VarLibrary2              kind "mesh": mesh + atlas kayu dan atlas bantalan kotor (tidak tampil di Surveyor)
  ID_1067_SleepersKotor            komponen: bantalan beton agak kotor
  ID_1067_Track_BantalanKotor      ballast standar + bantalan beton agak kotor (debu ballast, rembesan karat di
                                   dudukan rel, noda oli, jelaga di antara rel)
  ID_1067_SleepersTanpaBallast     komponen: bantalan beton yang tetap digambar sampai 400 m
  ID_1067_Track_TanpaBallast       rel + bantalan beton + penambat elastis, TANPA ballast
  ID_1067_SleepersKayu             komponen: bantalan kayu 2000 x 220 x 130 mm (4 varian papan, retak serat)
  ID_1067_FastenersKayuLeft/Right  komponen: pelat landas baja + 4 tirpon + 2 klem kaki rel
  ID_1067_Track_KayuTanpaBallast   rel + bantalan kayu + pelat landas, TANPA ballast
Track tanpa ballast diletakkan langsung di atas terrain/lantai: dasar bantalan beton 8 cm di bawah spline
(sedikit terbenam), dasar bantalan kayu 0,5 cm di bawah spline. Aset utamanya hanya berisi mesh 1 mm yang
tersembunyi di dalam kaki rel kiri, karena procedural track memerlukan mesh pada aset "ballast".
Rel, junction (lidah, frog, check rail) dan mesin wesel sama dengan paket utama. Junction pada track kayu
memakai bearer kayu (sleeper_single) dan pelat landas tunggal (chair_single) dari komponen kayu.
Catatan: Track_BantalanKotor memakai strip ballast jauh (LOD1/LOD2) sendiri yang dibake dari atlas bantalan
kotor (mesh id1067v_kotor_normal_lod* di ID_1067_VarLibrary), jadi bantalan tidak berubah terang di 150 m.

MOD TAMBAHAN: VARIAN KONDISI (11 Des 2026)
------------------------------------------
Impor pustaka dulu (ID_1067_RailLibKarat, ID_1067_RailLibBaru, ID_1067_VarLibrary), lalu spline rel, terakhir
aset Track_*:
  ID_1067_RailLibKarat / RailLibBaru   kind "mesh": salinan FBX rel paket utama + atlas rel berkarat / baru
  ID_1067_RailLeftKarat / RightKarat   komponen: rel berkarat (lidah, wing rail, check rail ikut berkarat)
  ID_1067_RailLeftBaru / RightBaru     komponen: rel baru (badan dan kaki masih berkulit gilas biru-kelabu)
  ID_1067_Track_Tanah                  ballast bertanah (sela batu terisi tanah cokelat), rel standar
  ID_1067_Track_Lumpur                 ballast berlumpur (mud pumping, batu setengah terbenam), rel standar
  ID_1067_Track_Rumput                 jalur jarang dipakai: rumput/tanah di sela batu + rel berkarat
  ID_1067_Track_RelKarat               ballast standar + rel berkarat penuh tanpa jalur roda mengilap
  ID_1067_Track_RelBaru                ballast baru + rel baru
Bentuk ballast sama dengan profil normal; kondisi dibuat lewat tekstur. Bantalan, penambat, junction, dan
mesin wesel sama dengan paket utama. Tanah dan lumpur jelas cokelat; rumput hanya sedikit hijau.
Tekstur kondisi dan kayu memakai bahan buatan AI (lihat source/texture_sources/ASAL_BAHAN_AI.txt).
Pratinjau: previews/18_varian_kondisi.png, 19_lumpur_dekat.png, 20_rumput_dekat.png, 21_rel_karat_baru_dekat.png.

MOD TAMBAHAN: MESIN WESEL BSG 9 (kotak kuning)
---------------------------------------------
  ID_1067_PointMachine_Kanan   kind "mojunction", trackside +1,75 m
  ID_1067_PointMachine_Kiri    kind "mojunction", trackside -1,75 m
Pendekatan visual Siemens BSG 9 (tipe yang dipakai KAI): pondasi beton, rangka dan kap kuning, rumah besi cor
abu-abu, tutup galvanis berkunci, kotak terminal, dan 3 stang (penggerak + 2 pendeteksi) yang lewat di bawah
rel ke kedua lidah.

Animasi dan suara saat wesel dipindah (diklik di Driver/Surveyor, oleh AI, atau oleh jadwal):
  - Lidah wesel dan stretcher digerakkan oleh sistem procedural track Trainz sendiri (mesh 'blade' dan
    'blade_stretcher' di RailLeft/RailRight). Tidak ada tag config untuk suara di procedural track.
  - Mesin wesel memutar suara id1067_pm_throw.wav (4,75 detik: relay, motor naik putaran, buka kunci, gesekan
    lidah, kunci masuk tepat di 3,6 s, motor berhenti; dibuat dari bahan suara AI). Suara dipicu script lewat PlaySoundScriptEvent("pm_throw") tepat saat
    stang mulai bergerak. Suara terdengar penuh sampai 3 m dan berhenti di luar 80 m.
  - Stang penggerak + 2 stang pendeteksi + klem bergeser 122,5 mm dalam 4,0 detik, sinkron dengan suara:
    0-0,4 s motor mulai dan kunci dilepas (stang diam), 0,4-3,6 s stang bergeser dengan percepatan halus,
    3,6-4,0 s kunci masuk. Gerakan dijalankan script id1067_pointmachine.gs (class ID1067PointMachine,
    turunan Junction): arah wesel KIRI -> frame 0, arah lain -> frame 120. Jika wesel dipindah lagi saat
    stang masih bergerak, stang langsung berbalik arah dengan waktu sebanding sisa jarak.
  - Badan mesin ada di mesh 'body' yang tidak disentuh engine. mode0/mode1 (wajib format KIND MOJunction)
    hanya dummy 2 cm di dalam pondasi beton. Versi lama menaruh mesin di mode0/mode1; di TRS19 mode1 tidak
    muncul setelah wesel dipindah sehingga seluruh mesin wesel hilang. Itu sudah diperbaiki.
  Atur di container extensions config.txt mesin wesel (tanpa mengubah script):
    throw-time-821653     lama gerak stang dalam detik (default 4.0). Suara tetap 4,75 s; untuk nilai lain
                          buat ulang suara: ubah PM_THROW_TIME di build_asset.py lalu jalankan tahap pm_sound.
    invert-821653         isi 1 jika stang bergerak berlawanan dengan arah lidah di junction tertentu.
    rod-end-frame-821653  frame akhir animasi (120). Ubah hanya jika animasi stang dibuat ulang.

Pemasangan di Surveyor: pilih objek ini dari daftar objek trackside/junction lever, lalu letakkan di jalur
dekat ujung lidah wesel, di celah antarbantalan. Pastikan objek terhubung ke junction yang benar. Mesin wesel
ini menggantikan tuas default junction tersebut, jadi suara dan animasinya hanya muncul pada junction yang
memakai mesin wesel ini. Lihat juga limitations_ID.txt butir 17.
Jika mesin wesel versi lama sudah terpasang di Trainz, impor ulang folder ID_1067_PointMachine_Kanan dan
ID_1067_PointMachine_Kiri lalu pilih timpa (KUID sama). PASTIKAN commit berhasil: di Content Manager aset
tidak boleh tetap berstatus "Open for Edit"/"Faulty". Selama aset belum ter-commit, Surveyor/Driver masih
memakai versi lama yang ter-commit sebelumnya. Jika commit gagal, salin seluruh pesan error di panel
bawah Content Manager (View Errors and Warnings) untuk perbaikan.

PARAMETER UTAMA (ubah di build_asset.py lalu jalankan ulang)
-------------------------------------------------------------
track-gauge 1.067     : jarak sisi dalam kepala rel, terukur di model 1,067 m (14 mm di bawah permukaan atas)
lateral-offset ±0.5685: 1,067/2 + 0,070/2, yaitu pusat kepala rel, bukan ±0,5335
rail-width 0.070      : lebar kepala R54 (pendekatan)
tinggi rel 0.300      : permukaan atas rel di atas spline (sama dengan contoh resmi N3V)
check-gauge 1.033     : 1067 - celah rel paksa 34 mm; PM 60/2012 3.1.2.8 b.5-b.6 (wesel R54: 1031-1043 mm)
lidah 5,0 m, taper 2,5 m, ujung 4 mm; check rail body 3,0 m; wing rail body 1,6 m

Menjalankan ulang build (Blender 5.x, tanpa membuka UI). Untuk rilis, jalankan dari drive netral agar FBX
dan .blend tidak memuat path folder pengguna (validator FAIL jika ada):
  subst T: "<folder proyek>"
  cd /d T:\
  "C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe" -b --factory-startup ^
      --python T:\source\build_asset.py -- all
  subst T: /d
Tahap terpisah: tex_ballast tex_rail tex_rail_cond geo tex_far compose export tex_extra tex_variants
                tex_far_var variants cond_libs tex_pm pm pm_sound extra_geo previews previews_extra
                previews_tertimbun previews_pm previews_extra2 previews_cond assets validate
  Bentuk bantalan/ballast berubah: -- geo tex_far compose export tex_extra tex_far_var variants cond_libs
                extra_geo previews previews_extra previews_tertimbun previews_pm previews_extra2 previews_cond
                assets validate
  Hanya mesin wesel (mesh + animasi, suara, preview, config): -- pm pm_sound previews_pm assets
Catatan: tahap 'assets' membaca KUID dari source/.kuid_state.json (dibuat oleh set_kuid.py), jadi rebuild
tidak mengembalikan KUID ke placeholder.

MATERIAL & TEKSTUR
------------------
id1067_rail.m.pbrmetal    -> id1067_rail_albedo.png (sRGB), id1067_rail_normal.png (linear),
                             id1067_rail_parameters.png (RGBA linear)
id1067_ballast.m.pbrmetal -> id1067_ballast_albedo.png, id1067_ballast_normal.png (alpha = tinggi parallax),
                             id1067_ballast_parameters.png
Parameters RGBA = R emissive (0), G roughness, B ambient occlusion, A metallic (biner: hanya jalur roda kepala
rel, galvanis mesin wesel, dan baja aus = 1; oksida, karat, klip, beton, batu, pad = 0). Bukan ORM standar. File PNG ditulis langsung dari data, jadi kanal alpha tidak
dipremultiply.
Atlas rel 2048x2048 (dari atas ke bawah): baja kepala rel | karat badan & kaki rel | beton bantalan |
penambat (U: klip 0-0,375 | shoulder 0,375-0,75 | pad/insulator 0,75-0,875 | pelat geser/stretcher 0,875-1) |
strip "bantalan + rel dilihat dari atas" untuk ballast LOD1/LOD2. Tekstur rel berulang tiap 1,5 m (= potongan rel).
Atlas ballast 2048x2048 = tile 1,5 m hasil bake dari ~7000 batu high-poly yang menyambung di tepi.
Geometri sumber bake tidak ikut diekspor.

Gambar sumber dari pengguna dipakai sebagai warna dasar (sRGB), dengan sambungan disamarkan lewat cross-fade.
"BETON BANTALAN.JPG" (isinya baja) -> kepala rel; "BAJA KEPALA REL.JPG" (isinya beton) -> bantalan;
"KARTAT BADAN REL.JPG" -> karat; "BATU BALLAST.JPG" -> warna batu.
Normal dan roughness TIDAK diturunkan dari warna gambar. Sumbernya geometri batu nyata (ballast) dan noise
prosedural (baja/karat/beton).

ATRIBUSI & ACUAN
----------------
Format diverifikasi dari wiki resmi N3V (online.ts2009.com): HowTo/Build Procedural Track for T:ANE,
KIND Procedural track, M.pbrmetal, HowTo/Export from Blender using FBX, HowTo/Export Blender FBX Animation,
Texture file, "track-lod-tree" container, Track Part Container, FBX file format.
Contoh resmi "Procedural Track 4.6" (download.trainzportal.com/tutorials) dipakai hanya sebagai acuan struktur
config, nama mesh khusus, origin, dan arah animasi. Tidak ada mesh, tekstur, atau KUID N3V yang disalin.
