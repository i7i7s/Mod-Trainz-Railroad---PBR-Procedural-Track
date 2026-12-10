# Credits & References

## Author

- **Project Author**: `i7i7i7i7` (Trainz Creator ID: `821653`, KUID2 `<kuid2:821653:252525226:1>`–`<kuid2:821653:252525252:1>`)

## Texture, Audio & Visual Assets

- **Base Albedo Photos (`source/texture_sources/*.JPG`)**: Original photographs owned by the project author (`i7i7i7i7`), used as base albedo material for rail steel, rust, concrete sleepers, and crushed stone ballast.
- **Reference Render (`source/texture_sources/ChatGPT Image ...png`)**: AI-generated visual reference only; not used by `build_asset.py` and not included in exported textures.
- **Normal, Parameter (Roughness/AO/Metallic), Wood & Variant Textures**: Procedurally generated and baked in Blender / Python (`numpy`) via `source/build_asset.py`.
- **Point Machine Audio (`id1067_pm_throw.wav`)**: Procedurally synthesized in Python (`numpy`), not a field recording.
- **Project Logo & Header Banner (`docs/images/logo.svg`, `logo.png`, `banner.png`)**: Original vector/raster artwork created specifically for this repository (without AI image generation).

## Software & Tools

- **[Blender](https://www.blender.org/)** (5.3.0; initially authored in 5.2.3 LTS) — 3D geometry generation, Cycles baking, FBX export, and preview rendering.
- **[Python](https://www.python.org/)** & **[NumPy](https://numpy.org/)** — procedural texture/sound synthesis, asset config generation, validation (`source/validate_package.py`), and privacy scanning (`tools/privacy_scan.py`).
- **Trainz Railroad Simulator 2019 (TRS19)** — target simulator (`trainz-build 4.6`), Content Manager, and TrainzScript (`junction.gs` base class).

## Technical & Regulatory References

- **N3V Games Trainz Wiki** (format structure, shader, and FBX export reference only; no N3V meshes, textures, or KUIDs were copied):
  - [HowTo/Build Procedural Track for T:ANE](https://game.ts2009.com/mediaWiki/index.php/HowTo/Build_Procedural_Track_for_T:ANE)
  - `KIND Procedural track`, `KIND MOJunction`, `M.pbrmetal`, `Texture file`, `HowTo/Export from Blender using FBX`, `HowTo/Export Blender FBX Animation` ([TrainzOnline Wiki](https://online.ts2009.com/mediaWiki/))
  - Official *"Procedural Track 4.6"* tutorial package referenced strictly for config structure, special mesh naming, origin, and animation conventions.
- **Peraturan Menteri Perhubungan No. 60 Tahun 2012 (PM 60/2012)** — *Persyaratan Teknis Jalur Kereta Api*:
  - [Official PDF (BPK RI)](https://peraturan.bpk.go.id/Download/138947/pm_no._60_tahun_2012.pdf) · [Regulation Status](https://peraturan.bpk.go.id/Details/147069/permenhub-no-60-tahun-2012)
- **Badan Standardisasi Nasional (BSN)** — *Draf RSNI3 8828-1: Jalan rel perkeretaapian - Bagian 1: Bantalan beton*:
  - [Draft PDF (BSN)](https://bsn.go.id/uploads/attachment/rsni3_8828-1_-_siap_jp.pdf) · [SNI 8828:2019 Record](http://sispk.bsn.go.id/sni/DetailSNI/12672)
- **Concrete Sleeper & Fastening Literature (Secondary References)**:
  - WIKA Beton *Precast Concrete* brochure (N-67 sleeper specifications)
  - Trisakti University seminar paper on N-67 flexural capacity ([e-journal Trisakti](https://e-journal.trisakti.ac.id/index.php/semnas/article/download/3382/2868/8725))
  - Iqbal et al., *"Inspection of Clamping Force for E-Clip and DE Clip Fastening Systems"*, Politeknik Perkeretaapian Indonesia Madiun, Atlantis Press ([PDF](https://www.atlantis-press.com/article/125998506.pdf))
- **PBR Calibration Guides**:
  - [Google Filament — Material Properties](https://google.github.io/filament/notes/material_properties.html)

## Disclaimer

Proyek ini tidak berafiliasi dengan PT KAI, DJKA, Pindad, Pandrol, WIKA Beton, Siemens, atau N3V Games. Nama-nama tersebut hanya dipakai sebagai keterangan.

*(This project is not affiliated with PT KAI, DJKA, Pindad, Pandrol, WIKA Beton, Siemens, or N3V Games. These names are used for descriptive purposes only.)*
