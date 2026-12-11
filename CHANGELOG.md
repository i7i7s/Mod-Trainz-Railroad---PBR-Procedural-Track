# Changelog

All notable changes to **ID Track 1067 Concrete PBR** are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [1.0.0-kondisi] - 2026-12-11

### Added
- **Batches A0–A3** completed: expanded `source/validate_package.py` checks, PNG size optimization, disabled Blender render stamps, N-67 sleeper dimensions (`210/190 mm`), parametric ballast (`1.50 m` shoulder peak, `0.080 m` crib), revised e-clip & cast shoulder geometry, PBR material calibration, periodic seamless ballast textures, dedicated far-LOD strip for `Track_BantalanKotor`, and clean rebuild from a neutral path (`0` privacy findings).
- **Condition Variants Batch** (11 new assets, KUID2 `<kuid2:821653:252525253:1>`–`<kuid2:821653:252525263:1>`, bringing the suite to **38 total assets**):
  - Rusted rail library & splines (`ID_1067_RailLibKarat`, `ID_1067_RailLeftKarat`, `ID_1067_RailRightKarat`)
  - New rail library & splines (`ID_1067_RailLibBaru`, `ID_1067_RailLeftBaru`, `ID_1067_RailRightBaru`)
  - Condition tracks: `ID_1067_Track_Tanah`, `ID_1067_Track_Lumpur`, `ID_1067_Track_Rumput`, `ID_1067_Track_RelKarat`, `ID_1067_Track_RelBaru`
- Updated timber sleeper atlas (`ID_1067_VarLibrary2`) using `KAYU_BANTALAN_SISI` / `KAYU_BANTALAN_UJUNG` textures and updated `id1067_pm_throw.wav` in both point machines (`ID_1067_PointMachine_Kanan` / `Kiri`) from `pm_throw_ai_mentah.wav`.
- Included ready-to-install `import/` (38 asset folders) in the repository via Git LFS and exported the `.cdp` archive (`ID_Track_1067_Concrete_PBR_38aset.cdp`) for GitHub Releases.
- All 38 assets committed in TRS19 Content Manager without errors (11 Dec 2026; Surveyor/Driver testing still pending).

### Added
- Multi-agent follow-up audit ([AUDIT_LANJUTAN.md](AUDIT_LANJUTAN.md)) and owner decisions (10 Dec 2026) defining batches A0–A3 and post-A3 variants.
- Initial 3D/PBR audit ([AUDIT_MODEL_3D.md](AUDIT_MODEL_3D.md)), developer handoff ([HANDOFF.md](HANDOFF.md)), and project skills in `.agents/skills/`.
- Repository documentation (`README.md`, `README.id.md`, `LICENSE`, `LICENSE-CODE`, `CREDITS.md`, `CHANGELOG.md`, `CONTRIBUTING.md`), GitHub issue templates, original SVG/PNG logo & banner, sanitized preview renders in `docs/images/`, `.gitignore`, `.gitattributes` (Git LFS), and `tools/privacy_scan.py`.

### Changed
- Updated `check-gauge` from `1.025` to `1.033` across all 12 `Track` asset configs per PM 60/2012 (validator result: `BLOCK=0, FAIL=0, WARN=0, PASS=805, INFO=20`).
- Migrated build pipeline compatibility from Blender 5.2.3 LTS to **Blender 5.3.0** (6 Dec 2026).

### Fixed
- Fixed `export_fbx` in `source/build_asset.py` writing empty FBX files when the `EXPORT` collection remained hidden in the view layer after preview stages; the exporter now unhides the collection and fails explicitly if selection fails.

## [0.2.0-wip] - 2026-10-18

### Added
- Added 9 new assets (bringing the suite to 27 total assets, KUID2 `<kuid2:821653:252525226:1>` to `<kuid2:821653:252525252:1>`):
  - Dirty concrete sleepers (`ID_1067_Track_BantalanKotor`, `ID_1067_SleepersKotor`)
  - Ballastless concrete track (`ID_1067_Track_TanpaBallast`, `ID_1067_SleepersTanpaBallast`)
  - Ballastless timber sleeper track (`ID_1067_Track_KayuTanpaBallast`, `ID_1067_SleepersKayu`, `ID_1067_FastenersKayuLeft`/`Right`)
  - Shared variant mesh/texture library (`ID_1067_VarLibrary2`)
- Added `i7i7i7i7 - ` username prefix (`NAME_PREFIX`) across all 27 assets (after 18 Oct 2026; pending Content Manager re-import).

### Fixed
- Fixed BSG 9 point machine (`v2`) disappearing in TRS19 after toggling: moved housing geometry to static `body` mesh, kept `mode0`/`mode1` as hidden dummies, and triggered throw audio (`id1067_pm_throw.wav`) via `PlaySoundScriptEvent` in `id1067_pointmachine.gs`.
- Committed all 27 assets in TRS19 Content Manager without errors (18 Oct 2026, 21:07); Surveyor/Driver testing still pending.

## [0.1.0-wip] - 2026-10-16

### Added
- Core 7-asset procedural track package (12–15 Oct 2026): R54 visual profile, concrete sleepers, type-e fasteners, PBR crushed stone ballast (`m.pbrmetal`), procedural junction components, and local validator (`source/validate_package.py`).
- Ballast color & profile variants (15–16 Oct 2026): `Baru`, `Lama`, `Tinggi`, `TinggiBaru`, `TinggiLama`, `Tertimbun`, `TertimbunBaru`, `TertimbunLama` (`ID_1067_VarLibrary`).
- Initial animated Siemens BSG 9 point machine (`v1`, 16 Oct 2026).
