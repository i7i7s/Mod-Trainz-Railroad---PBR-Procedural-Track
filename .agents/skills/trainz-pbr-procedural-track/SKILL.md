---
name: trainz-pbr-procedural-track
description: Panduan membuat material PBR m.pbrmetal dan aset procedural track Trainz (TRS19/TRS22/Trainz Plus, trainz-build 4.6) dari Blender, termasuk rel, bantalan, penambat, ballast, komponen junction (lidah, frog/wing rail, check rail), LOD, tekstur, dan ekspor FBX. Pakai saat membuat atau memperbaiki track, tekstur PBR, atau config procedural-track.
---

# Skill: PBR m.pbrmetal + procedural track Trainz

Semua isi di bawah diambil dari paket ID Track 1067, yang **sudah ter-commit tanpa error di TRS19**. Contoh nyata ada di `import/ID_1067_*/config.txt` dan kode pembuatnya di `source/build_asset.py`.

Acuan resmi (wiki N3V, `online.ts2009.com/mediaWiki`): "HowTo/Build Procedural Track for T:ANE", "KIND Procedural track", "M.pbrmetal", "Texture file", "HowTo/Export from Blender using FBX", "HowTo/Export Blender FBX Animation", "track-lod-tree container", "Track Part Container". Jika ada keraguan, cek wiki dulu. Jangan menebak nama tag.

---

## Bagian A: Material PBR `m.pbrmetal`

### A1. Nama material = shader
Nama material di Blender diakhiri `.m.pbrmetal`, misalnya `id1067_rail.m.pbrmetal`. Akhiran itu yang memberi tahu Trainz shader apa yang dipakai. Satu material = satu set tiga tekstur.

### A2. Tiga tekstur
| Tekstur | Isi | Ruang warna |
|---|---|---|
| `<nama>_albedo.png` | warna dasar, tanpa bayangan/AO yang dipanggang terlalu kuat | sRGB |
| `<nama>_normal.png` | normal tangent-space. Konvensi Blender/OpenGL (+Y). Alpha boleh berisi tinggi parallax. | linear |
| `<nama>_parameters.png` | **R = emissive, G = roughness, B = ambient occlusion, A = metallic** | linear |

Penting: parameters **bukan ORM standar** (ORM = R AO, G roughness, B metallic). Jangan tertukar. Baja kepala rel: metallic 1, roughness rendah. Karat, beton, batu, karet: metallic 0.

Tulis PNG langsung dari data (numpy) agar alpha tidak dipremultiply. Ukuran pangkat dua (paket ini 2048x2048).

### A3. File `.texture.txt` (satu per PNG, di folder yang sama)
```
# albedo
Primary=id1067_rail_albedo.png
Tile=st
UsageHint=albedo

# normal (tambahkan Alpha= jika alpha berisi tinggi parallax)
Primary=id1067_rail_normal.png
Tile=st
NormalMapHint=normalmap
UsageHint=normal

# parameters (alpha = metallic, jadi Alpha= wajib)
Primary=id1067_rail_parameters.png
Alpha=id1067_rail_parameters.png
Tile=st
UsageHint=parameter
```
Jika relief normal terlihat terbalik di game (sumber DirectX/3ds Max), tambahkan `ModifyMap=flipgreen` di file normal.

### A4. Menyambungkan tekstur di Blender agar FBX membawa nama file
Exporter FBX hanya menyimpan tekstur yang tersambung ke soket tertentu di Principled BSDF:
- albedo -> **Base Color**
- normal -> Normal Map node -> **Normal**
- parameters -> langsung ke **Roughness** (khusus saat ekspor)

Paket ini punya dua mode material (`material_mode` di `build_asset.py`):
- `preview`: parameters dipisah (G -> Roughness, A -> Metallic) agar render Blender benar.
- `export`: parameters langsung ke Roughness, Metallic = 0. Pakai mode ini sebelum ekspor FBX.

Trainz mencari tekstur berdasarkan **nama file** di folder aset mesh, jadi path absolut di FBX tidak masalah.

### A5. Atlas
Satu atlas untuk banyak komponen menghemat draw call. Atlas rel di paket ini (V dari atas ke bawah): baja kepala | karat badan/kaki | beton bantalan | klip/shoulder/pad | strip "track dari atas" untuk LOD jauh. Batas region jatuh di kelipatan 256 px, dan UV diberi inset beberapa piksel agar tidak bocor saat mipmap.

---

## Bagian B: Procedural track

### B1. Susunan aset
Satu track = beberapa aset `kind "procedural-track"` + satu aset `kind "mesh"` sebagai pustaka:

| Aset | `track-type` | `istrack` | Tampil di Surveyor |
|---|---|---|---|
| Track utama | `ballast` | 1 | ya |
| Rel kiri / kanan | `rail-left` / `rail-right` | 0 | tidak (`permit-listing 0`) |
| Bantalan | `sleepers` | 0 | tidak |
| Penambat kiri / kanan | `chairs-left` / `chairs-right` | 0 | tidak |
| Pustaka mesh | (kind `mesh`) | - | tidak |

Aset utama **wajib** punya mesh, walaupun "tanpa ballast". Paket ini memakai bidang 1 mm yang disembunyikan di kaki rel untuk varian tanpa ballast.

### B2. Aset utama (`track-type "ballast"`)
Tag penting (lihat `import/ID_1067_Track/config.txt`):
```
kind                    "procedural-track"
istrack                 1
trainz-build            4.6
track-type              "ballast"
track-gauge             1.067
check-gauge             1.033
sleepers-orientation    "straightest"   # bearer wesel tegak lurus jalur lurus
```
Komponen dipasang lewat `attached-splines`:
```
attached-splines
{
  rail_left    { lateral-offset -0.5685  use-same-direction 1  spline-kuid <kuid rel kiri>  visual-only 1 }
  rail_right   { lateral-offset  0.5685  ... }
  sleepers     { lateral-offset  0       ... }
  chairs_left  { lateral-offset -0.5685  ... }
  chairs_right { lateral-offset  0.5685  ... }
}
```
`lateral-offset` rel = gauge/2 + lebar kepala/2 (pusat kepala rel), **bukan** gauge/2.

### B3. Mesh dan `track-lod-tree`
Setiap aset punya `mesh-table` yang merujuk mesh di pustaka (`mesh-asset <kuid pustaka>` + `mesh "<nama>.trainzmesh"`), lalu container `track` berisi `mesh-length` dan `track-lod-tree` bertingkat:
```
track
{
  mesh-length                     12
  adjust-cross-section-to-ground  0
  track-lod-tree
  {
    lod-distance 600
    high-detail { subdivisions 2  lod-distance 150
                  high-detail { subdivisions 2  mesh "track-lod0" }
                  low-detail  { mesh "track-lod1" } }
    low-detail  { mesh "track-lod2" }
  }
}
```
Nilai di paket ini:
- Ballast: mesh-length 12 (LOD0 3 m x4, LOD1 6 m x2, LOD2 12 m), jarak 150/600 m.
- Rel: mesh-length 6 (LOD0/LOD1 1,5 m), jarak 15/120/400 m; di atas 400 m rel tidak digambar karena strip LOD jauh ballast sudah menggambar rel dari atas.
- Bantalan/penambat: mesh-length = pitch x jumlah bantalan per mesh (0,6 x 5 = 3,0), plus `padding-length`, `spacing-length-before/after`, `dont-scale-mesh-to-fit-length 0`, dan cabang `lod-length 2` dengan `sleeper_single` / `chair_single` untuk area wesel.

### B4. Nama mesh khusus junction
Trainz membuat wesel sendiri dari mesh bernama khusus di `mesh-table`:

| Aset | Nama mesh | Fungsi |
|---|---|---|
| rail-left/right | `wingrail`, `checkrail` | wing rail dan check rail (body + flare) |
| rail-left/right | `blade` + `anim`, `animation-loop-speed` | lidah wesel beranimasi |
| rail-left/right | `blade_stretcher` + `anim` | batang penghubung lidah |
| sleepers | `sleeper_single` | satu bantalan/bearer, diregangkan Trainz |
| chairs-left/right | `chair_single`, `blade_slidechair` | penambat tunggal, pelat geser (wiki: pelat geser belum dirender) |

Tag rel terkait: `rail-width`, `checkrail-body-length`, `wingrail-body-length`, `blade-smallest-width`, `blade-taper-length`.

Lidah dimodelkan **lurus**. Trainz menekuknya mengikuti busur jalur belok. Diamond crossing tidak didukung sistem procedural.

### B5. Koordinat dan origin
- Satuan meter, Z ke atas.
- Spline mulai di origin dan berjalan ke arah **-Y**. Mesh sepanjang `mesh-length` dari y = 0 ke y = -L.
- Tinggi diukur dari garis spline. Paket ini: permukaan atas rel 0,300 m di atas spline (sama dengan contoh N3V).
- Rel dan penambat dimodelkan di x = 0 (offset diberikan oleh `lateral-offset`). Ballast dan bantalan berpusat di sumbu jalur.

### B6. Animasi lidah dan objek bergerak
- Pakai helper empty bernama `b.r.main.<nama>` (diam) sebagai induk `b.r.<nama>` (yang bergerak), lalu mesh menjadi anak `b.r.<nama>`.
- 30 fps. Ekspor dengan `bake_anim=True` dan `object_types={"MESH","EMPTY"}`.
- Content Manager membuat file `<nama fbx>_scene.kin` saat commit. Tag `anim` di config harus memakai nama itu. Cek log commit CM jika namanya berbeda.

### B7. Setelan ekspor FBX (dari `export_fbx` di `build_asset.py`)
```python
bpy.ops.export_scene.fbx(filepath=..., use_selection=True,
    object_types={"MESH"},            # tambah "EMPTY" jika beranimasi
    global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
    axis_forward="Y", axis_up="Z", bake_space_transform=False,
    use_mesh_modifiers=True, mesh_smooth_type="OFF", use_triangles=True, use_tspace=False,
    add_leaf_bones=False, path_mode="STRIP", embed_textures=False,
    bake_anim=False)                  # True untuk mesh beranimasi
```
Satu FBX per mesh. FBX, PNG, dan `.texture.txt` ditaruh di folder aset `kind "mesh"`. Saat commit, CM mengubah `.fbx` menjadi `.trainzmesh`. Config merujuk nama `.trainzmesh`.

Peringatan commit yang biasanya aman diabaikan: "shading mode not recognized: Phong", "Not suitable for vcache optimization", "Simplified dummy tracks with just one key", dan ASSIMP "Skipping one or more lines".

---

## Bagian C: Alur kerja dan daftar periksa

1. Ubah parameter atau fungsi `build_*` di `source/build_asset.py`. Jangan mengedit file di `import/` langsung.
2. Jalankan tahap build yang relevan (lihat skill `trainz-blender-1067`).
3. Jalankan `python source\validate_package.py` dan pastikan FAIL = 0.
4. Impor ulang ke Content Manager: pustaka mesh dulu, lalu komponen (rel, bantalan, penambat), terakhir aset utama. Pilih timpa (KUID sama).
5. Commit, lalu baca View Errors and Warnings. Aset tidak boleh tertahan di "Open for Edit" atau "Faulty".
6. Uji di Surveyor: track lurus, lengkung, junction kiri/kanan, perpindahan lidah, dan transisi LOD.

Kesalahan umum:
- Parameters dibuat sebagai ORM, sehingga logam dan AO tertukar.
- Tekstur parameters tidak tersambung ke Roughness saat ekspor, sehingga FBX tidak membawa nama file.
- `lateral-offset` diisi gauge/2, sehingga lebar sepur salah sebesar setengah lebar kepala rel.
- Mesh tidak berawal di y = 0 atau berjalan ke +Y.
- Lidah dimodelkan melengkung.
- KUID dipakai ulang atau melebihi batas Content ID.
