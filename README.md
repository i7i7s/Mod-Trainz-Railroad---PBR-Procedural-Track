<div align="center">

![ID Track 1067 Concrete PBR](docs/images/banner.png)

# ID Track 1067 Concrete PBR

**Procedural Indonesian 1067 mm railway track package for Trainz Railroad Simulator 2019+ (`trainz-build 4.6`).**

[![License: CC BY-NC-SA 4.0](https://img.shields.io/badge/License-CC%20BY--NC--SA%204.0-lightgrey.svg)](LICENSE)
[![Trainz: TRS19+](https://img.shields.io/badge/Trainz-TRS19%2B%20(build%204.6)-blue.svg)](#installation)
[![Status: WIP](https://img.shields.io/badge/Status-WIP%20(Surveyor%2FDriver%20Untested)-orange.svg)](#status)

[English](README.md) · [Bahasa Indonesia](README.id.md)

</div>

---

> [!WARNING]
> **Status: Work in Progress (WIP).** All 38 assets (`<kuid2:821653:252525226:1>` to `<kuid2:821653:252525263:1>`) have committed in TRS19 Content Manager without errors (11 Dec 2026) and pass local `validate_package.py` checks (`BLOCK=0, FAIL=0, WARN=2, PASS=1296, INFO=40`; the 2 warnings are the `1:1.5` slope on `Tinggi`/`Tertimbun` variants), **but have not yet been fully tested in Surveyor or Driver**.  
> The ready-to-install `import/` folders (38 assets) are tracked in this repository via Git LFS, while the `.cdp` archive is distributed on the **Releases** page.

## Features

All geometry, textures, configs, and sound are generated from code (`source/build_asset.py`). In Surveyor, selectable assets appear with the `i7i7i7i7 - ` prefix (component libraries and sub-splines use `permit-listing 0`).

- **Main Track & Rail (`ID_1067_Track`)**:
  - `1067 mm` track gauge, R54 rail visual profile, monoblock concrete sleepers (`0.60 m` pitch), type-e elastic fasteners with cast shoulders and rubber rail pads, crushed stone ballast.
  - Procedural junctions (`kind "procedural-track"`): Trainz automatically generates animated switch blades, stretcher bars, frog/wing rails, check rails (`check-gauge 1.033`), and straightest-aligned turnout bearers (`sleeper_single`).
- **Track Variants (38 assets total)**:
  - **Ballast color & profile**: `Baru` (new light stone), `Lama` (weathered/dusty), `Tinggi` (0.75 m embankment profile, plus `TinggiBaru` / `TinggiLama`), and `Tertimbun` (sleepers partially buried in ballast, plus `TertimbunBaru` / `TertimbunLama`).
  - **Special variants**: `BantalanKotor` (weathered/soiled concrete sleepers), `TanpaBallast` (ballastless concrete sleepers), and `KayuTanpaBallast` (ballastless timber sleepers `2000 × 220 × 130 mm` with steel tie plates, coach screws, and rail clips).
  - **Condition & rail variants**: `Track_Tanah` (earth/soil ballast), `Track_Lumpur` (muddy ballast), `Track_Rumput` (grassy ballast + rusted rail), `Track_RelKarat` (standard ballast + rusted rail), and `Track_RelBaru` (new ballast + clean new rail), backed by dedicated rusted (`ID_1067_RailLibKarat` / `RailLeftKarat` / `RailRightKarat`) and new (`ID_1067_RailLibBaru` / `RailLeftBaru` / `RailRightBaru`) rail libraries and splines.
- **Point Machine (`ID_1067_PointMachine_Kanan` / `Kiri`)**:
  - `kind "mojunction"` trackside object (`±1.75 m` offset), visual approximation of a **Siemens BSG 9** point machine.
  - Controlled by TrainzScript (`source/scripts/id1067_pointmachine.gs`): 4.0 s rod travel (`122.5 mm`, 120 frames at 30 fps) synchronized with a synthesized 4.75 s throw sound (`id1067_pm_throw.wav`). Configurable per instance via `extensions` (`throw-time-821653`, `invert-821653`, `rod-end-frame-821653`).
- **PBR Materials (`m.pbrmetal`) & LOD**:
  - `2048 × 2048` texture atlases: `albedo` (sRGB), `normal` (linear, OpenGL `+Y`; shallow parallax height in ballast alpha), and `parameters` (RGBA linear: `R` emissive, `G` roughness, `B` AO, `A` metallic — not standard ORM).
  - Multi-stage `track-lod-tree`: ballast `3 m / 6 m / 12 m` up to `600 m`; rails `1.5 m` up to `400 m` (far view uses top-down rail/sleeper strips baked onto ballast LOD1/LOD2); sleepers & fasteners `3 m` (`5 × 0.60 m` pitch).

## Preview Gallery

> [!NOTE]
> The images below are **Blender renders** (stored cleanly in `docs/images/`), not in-game Trainz screenshots.

| Straight Concrete Track | Sleeper, Fasteners & Ballast |
|---|---|
| ![Straight concrete track render](docs/images/preview_straight_track.png) | ![Sleeper, fastener, and ballast close-up render](docs/images/preview_sleeper_fastener.png) |

| Procedural Junction Components | Ballast & Embankment Variants |
|---|---|
| ![Procedural junction components render](docs/images/preview_junction.png) | ![Ballast normal and embankment variants render](docs/images/preview_ballast_variants.png) |

| BSG 9 Point Machine (Visual Approx.) | Dirty, Ballastless Concrete & Timber |
|---|---|
| ![BSG 9 point machine render](docs/images/preview_point_machine.png) | ![Dirty, ballastless concrete, and timber track variants render](docs/images/preview_extra_variants.png) |

| Condition Variants *(mirrored L→R: new rail, rusted rail, grass, mud, dirt)* | Rusted & New Rail Close-up |
|---|---|
| ![Condition variants render](docs/images/preview_condition_variants.png) | ![Rusted and new rail close-up render](docs/images/preview_rail_rust_new.png) |

## Download

- **Easiest method (`.cdp` archive)**: Download the `.cdp` package from the **[GitHub Releases](https://github.com/i7i7s/Mod-Trainz-Railroad---PBR-Procedural-Track/releases)** page.
- **Alternative (`import/` folders)**: Clone this repository with Git LFS (`git lfs install` + `git lfs pull`) and import the 38 asset folders directly from `import/`.

## Installation

1. **From Releases — `.cdp` (recommended for players)**:
   - Download `ID_Track_1067_Concrete_PBR_38aset.cdp` from the **[Releases](https://github.com/i7i7s/Mod-Trainz-Railroad---PBR-Procedural-Track/releases)** page.
   - Open **Trainz Content Manager** (TRS19 or newer, `trainz-build 4.6`).
   - Use **Content Manager → File → Import Content Files** (or drag and drop the `.cdp` file), then ensure all 38 assets (`<kuid2:821653:252525226:1>`–`<kuid2:821653:252525263:1>`) are committed.
2. **From the `import/` folder (alternative / for builders & testers)**:
   - Open **Content Manager → Import Content** and select the folders in `import/`.
   - Import the **libraries first**: `ID_1067_MeshLibrary`, `ID_1067_VarLibrary`, `ID_1067_VarLibrary2`, `ID_1067_RailLibKarat`, and `ID_1067_RailLibBaru`.
   - Then import the remaining component tracks (`ID_1067_Rail*`, `ID_1067_Sleepers*`, `ID_1067_Fasteners*`), `ID_1067_Track*` assets, and `ID_1067_PointMachine_*`.
   - **Note on re-importing**: When re-importing assets that are already installed, Content Manager leaves them as `Open for Edit` (`Skipped commit`); commit them manually (libraries first).
   - Ensure all 38 assets commit without `Faulty` or `Open for Edit` status. Look for `i7i7i7i7 - ID Track 1067 ...` in Surveyor's Track tool and `i7i7i7i7 - ID Mesin Wesel BSG9 1067 ...` in Trackside objects.

## Rebuilding from Source

Requirements: **Blender 5.3.0** and **Python 3**.

1. Close `source/id_track_1067.blend` in the Blender UI first (headless builds save the `.blend` file after stages). Back up `source/id_track_1067.blend` to `source/work/` before major changes.
2. Run the headless build from the repository root:

```powershell
& "C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe" -b --factory-startup --python source\build_asset.py -- all
```

To rebuild configs/assets only:

```powershell
& "C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe" -b --factory-startup --python source\build_asset.py -- assets validate
```

3. Run the local package validator:

```powershell
python source\validate_package.py
```

Check `validation_report.txt` and ensure `BLOCK=0` and `FAIL=0`.

4. Before committing any changes, run the privacy scanner:

```powershell
python tools\privacy_scan.py
```

## Repository Structure

```text
ID_Track_1067_Concrete_PBR/
├── .github/ISSUE_TEMPLATE/   # Bug report & feature request templates
├── docs/images/              # Project logo, banner, and stripped preview renders
├── import/                   # 38 ready-to-install Trainz asset folders (via Git LFS)
├── source/
│   ├── build_asset.py        # Single source of truth for meshes, textures, audio, configs
│   ├── validate_package.py   # Local asset & geometry validator -> validation_report.txt
│   ├── set_kuid.py           # KUID assignment helper (KUIDs already finalized; do not re-run)
│   ├── id_track_1067.blend   # Blender working scene
│   ├── limitations_ID.txt    # Technical limitations list
│   ├── scripts/              # TrainzScript (id1067_pointmachine.gs)
│   └── texture_sources/      # Author-owned source photos & reference image
├── tools/
│   └── privacy_scan.py       # Checks files for embedded user paths & account names
├── AUDIT_LANJUTAN.md         # Multi-agent technical audit & batch A0-A3 plan
├── AUDIT_MODEL_3D.md         # Initial 3D/PBR audit & references
├── HANDOFF.md                # Developer handoff & build pipeline notes
├── asset_manifest.csv        # List of all 38 assets, KUIDs, kinds, dependencies
├── CHANGELOG.md              # Change history
├── CONTRIBUTING.md           # Bug reporting & contribution guide
├── CREDITS.md                # Texture origins, tools, and standard references
├── LICENSE                   # CC BY-NC-SA 4.0 full legal text (assets)
├── LICENSE-CODE              # MIT License (Python & TrainzScript source code)
├── README.md                 # English documentation
└── README.id.md              # Indonesian documentation
```

*(Note: `*.cdp`, `previews/`, `source/id_track_1067.blend`, and `source/work/` are ignored by `.gitignore`.)*

## Accuracy & Sources

Technical parameters are documented and audited in [AUDIT_LANJUTAN.md](AUDIT_LANJUTAN.md) and [AUDIT_MODEL_3D.md](AUDIT_MODEL_3D.md).

### Verified against primary/official sources
- **Track gauge (`1.067 m`) & sleeper pitch (`0.600 m`)**: matches PM 60/2012 (Peraturan Menteri Perhubungan No. 60 Tahun 2012).
- **Turnout check-gauge (`1.033 m`)**: `1067 - 34 mm` flangeway clearance, within the `1031–1043 mm` range for R54 1067 mm turnouts (PM 60/2012 section 3.1.2.8 b.5–b.6).
- **Ballast shoulder & slope**: `1.50 m` shoulder peak from centerline (`50 cm` shoulder) and max `1:2` slope per PM 60/2012 (planned for parametric application in batch A1).
- **Sleeper markings specification**: draft RSNI3 8828-1 section 7 ("1067" embossed on one end, year + paint code on the other, no company logo).

### Secondary sources & visual approximations
- **R54 rail profile** (`159 mm` height, `70 mm` head, `140 mm` base, `16 mm` web) and **rail cant** (`0` currently; `1:40` cant comes from secondary sources citing PD 10 and is deferred until Surveyor testing).
- **Concrete sleeper dimensions**: currently `2000 × 200/260 × 200/170 mm` (visual approximation); planned update in batch A1 to `210 mm` seat / `190 mm` center height and `150 mm` top / `250 mm` seat-bottom / `226 mm` center-bottom width based on secondary WIKA N-67 brochure & Trisakti 2018 data.
- **Fasteners & shoulder**: currently modeled as a tall ring-like e-clip on a block shoulder; planned revision to horizontal Pandrol-style e-clip + cast shoulder in batch A2.
- **Turnout geometry**: visual parameters (`5.0 m` blade, `2.5 m` taper, `3.0 m` check rail, `1.6 m` wing rail).
- **Timber sleepers & tie plates** (`2000 × 220 × 130 mm`), **BSG 9 point machine** housing dimensions & synthesized throw sound (`id1067_pm_throw.wav`).

## Known Limitations

Summarized from [source/limitations_ID.txt](source/limitations_ID.txt) and [AUDIT_LANJUTAN.md](AUDIT_LANJUTAN.md):
- Not yet tested inside Trainz Surveyor or Driver (only Content Manager commit on 18 Oct 2026 and local validation).
- `1:40` rail cant is not modeled; a single `check-gauge` (`1.033`) is shared across variants.
- Turnout `sleeper_single` is laterally stretched by Trainz; `blade_slidechair` is not rendered by Trainz per N3V documentation.
- No seasonal snow variants, endcaps, or diamond crossings (unsupported by Trainz procedural track).
- `Track_TanpaBallast` uses a hidden 1 mm plane inside the left rail foot (may show as a thin line in frog gaps) and stops rendering past 400 m.
- `Track_BantalanKotor` uses the clean sleeper far-LOD strip beyond 150 m (pending batch A3 fix).
- `Track_Tinggi` embankment drops `0.75 m` below the spline and sits underground on flat terrain unless the spline is raised ~0.7 m.
- Current textures contain visible ballast tile seams, elevated rust saturation, and non-physical metallic values on clips/shoulders (pending batches A2/A3).

## Roadmap

Planned batches from [AUDIT_LANJUTAN.md](AUDIT_LANJUTAN.md):
- **Batch A0**: Infrastructure, expanded validator checks, PNG size optimization, disabling Blender render stamps, privacy scan enforcement.
- **Batch A1**: N-67 secondary sleeper dimensions (`210/190 mm`) and parametric ballast (`1.50 m` shoulder peak, `0.080 m` crib).
- **Batch A2**: Revised e-clip & cast shoulder geometry, PBR material calibration, rail running band & rust color tuning, `U_RAIL = 1.5`.
- **Batch A3**: Periodic seamless ballast textures, dedicated far-LOD strip for `Track_BantalanKotor`, clean full rebuild from a neutral path (`0` privacy findings), re-import and Surveyor/Driver testing.
- **Post-A3 variants**: DE clip "older line" variant, R42 rail variant, and condition variants (rusted rail, clean new rail, dirt/mud ballast).

## Credits, License & Disclaimer

- **Author**: `i7i7i7i7`
- **Asset License**: Meshes, textures, configs, audio, and images are licensed under **[Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)](LICENSE)**.
- **Code License**: Python scripts (`source/*.py`, `tools/*.py`) and TrainzScript (`source/scripts/`) are licensed under the **[MIT License](LICENSE-CODE)**.
- See [CREDITS.md](CREDITS.md) for texture origins, tools, and regulatory/technical references.

> **Disclaimer:** Proyek ini tidak berafiliasi dengan PT KAI, DJKA, Pindad, Pandrol, WIKA Beton, Siemens, atau N3V Games. Nama-nama tersebut hanya dipakai sebagai keterangan.  
> *(This project is not affiliated with PT KAI, DJKA, Pindad, Pandrol, WIKA Beton, Siemens, or N3V Games. These names are used for descriptive purposes only.)*
