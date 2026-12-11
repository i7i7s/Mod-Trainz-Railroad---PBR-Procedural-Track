"""
validate_package.py - pemeriksaan lokal paket ID Track 1067 Concrete PBR.
Python 3; numpy opsional (untuk cek piksel PBR dan seam tekstur). Jalankan dari mana saja:
    python validate_package.py
Menulis ../validation_report.txt. Pemeriksaan ini TIDAK menggantikan commit di Content Manager.
"""
import os, re, json, struct, zlib, csv, time
try:
    import numpy as np   # opsional: dipakai untuk cek piksel tekstur (PBR, seam). Tanpa numpy cek itu dilewati.
except ImportError:
    np = None

SRC = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(SRC)
IMP = os.path.join(PKG, "import")
WORK = os.path.join(SRC, "work")
LIB = "ID_1067_MeshLibrary"
EXPECT = {  # folder: (kind, track-type, istrack)
    "ID_1067_MeshLibrary": ("mesh", None, None),
    "ID_1067_Track": ("procedural-track", "ballast", "1"),
    "ID_1067_RailLeft": ("procedural-track", "rail-left", "0"),
    "ID_1067_RailRight": ("procedural-track", "rail-right", "0"),
    "ID_1067_Sleepers": ("procedural-track", "sleepers", "0"),
    "ID_1067_FastenersLeft": ("procedural-track", "chairs-left", "0"),
    "ID_1067_FastenersRight": ("procedural-track", "chairs-right", "0"),
    "ID_1067_VarLibrary": ("mesh", None, None),
    "ID_1067_Track_Baru": ("procedural-track", "ballast", "1"),
    "ID_1067_Track_Lama": ("procedural-track", "ballast", "1"),
    "ID_1067_Track_Tinggi": ("procedural-track", "ballast", "1"),
    "ID_1067_Track_TinggiBaru": ("procedural-track", "ballast", "1"),
    "ID_1067_Track_TinggiLama": ("procedural-track", "ballast", "1"),
    "ID_1067_Track_Tertimbun": ("procedural-track", "ballast", "1"),
    "ID_1067_Track_TertimbunBaru": ("procedural-track", "ballast", "1"),
    "ID_1067_Track_TertimbunLama": ("procedural-track", "ballast", "1"),
    "ID_1067_PointMachine_Kanan": ("mojunction", None, None),
    "ID_1067_PointMachine_Kiri": ("mojunction", None, None),
    "ID_1067_VarLibrary2": ("mesh", None, None),
    "ID_1067_SleepersKotor": ("procedural-track", "sleepers", "0"),
    "ID_1067_Track_BantalanKotor": ("procedural-track", "ballast", "1"),
    "ID_1067_SleepersTanpaBallast": ("procedural-track", "sleepers", "0"),
    "ID_1067_Track_TanpaBallast": ("procedural-track", "ballast", "1"),
    "ID_1067_SleepersKayu": ("procedural-track", "sleepers", "0"),
    "ID_1067_FastenersKayuLeft": ("procedural-track", "chairs-left", "0"),
    "ID_1067_FastenersKayuRight": ("procedural-track", "chairs-right", "0"),
    "ID_1067_Track_KayuTanpaBallast": ("procedural-track", "ballast", "1"),
    # batch kondisi (offset KUID 27-37)
    "ID_1067_RailLibKarat": ("mesh", None, None),
    "ID_1067_RailLeftKarat": ("procedural-track", "rail-left", "0"),
    "ID_1067_RailRightKarat": ("procedural-track", "rail-right", "0"),
    "ID_1067_RailLibBaru": ("mesh", None, None),
    "ID_1067_RailLeftBaru": ("procedural-track", "rail-left", "0"),
    "ID_1067_RailRightBaru": ("procedural-track", "rail-right", "0"),
    "ID_1067_Track_Tanah": ("procedural-track", "ballast", "1"),
    "ID_1067_Track_Lumpur": ("procedural-track", "ballast", "1"),
    "ID_1067_Track_Rumput": ("procedural-track", "ballast", "1"),
    "ID_1067_Track_RelKarat": ("procedural-track", "ballast", "1"),
    "ID_1067_Track_RelBaru": ("procedural-track", "ballast", "1"),
}
# pustaka rel kondisi: FBX salinan byte-per-byte MeshLibrary, atlas id1067_rail_* sendiri
RAIL_COND_LIBS = {"ID_1067_RailLibKarat": "karat", "ID_1067_RailLibBaru": "baru"}
# strip LOD jauh dengan rel berkarat: tidak ada jalur roda logam, jadi aturan "logam dan nonlogam" tidak berlaku
FAR_RUSTY = {"id1067v_far_relkarat_parameters.png", "id1067v_far_rumput_parameters.png"}
BALLAST_TRACKS = [f for f, v in EXPECT.items() if v[1] == "ballast"]
PM_SIDE = {"ID_1067_PointMachine_Kanan": 1, "ID_1067_PointMachine_Kiri": -1}
REQUIRED_MESH_KEYS = {
    "ID_1067_RailLeft": ["wingrail", "checkrail", "blade", "blade_stretcher"],
    "ID_1067_RailRight": ["wingrail", "checkrail", "blade", "blade_stretcher"],
    "ID_1067_Sleepers": ["sleeper_single"],
    "ID_1067_FastenersLeft": ["chair_single", "blade_slidechair"],
    "ID_1067_FastenersRight": ["chair_single", "blade_slidechair"],
    "ID_1067_PointMachine_Kanan": ["mode0", "mode1", "body", "rod"],
    "ID_1067_PointMachine_Kiri": ["mode0", "mode1", "body", "rod"],
    "ID_1067_SleepersKotor": ["sleeper_single"],
    "ID_1067_SleepersTanpaBallast": ["sleeper_single"],
    "ID_1067_SleepersKayu": ["sleeper_single"],
    "ID_1067_FastenersKayuLeft": ["chair_single", "blade_slidechair"],
    "ID_1067_FastenersKayuRight": ["chair_single", "blade_slidechair"],
    "ID_1067_RailLeftKarat": ["wingrail", "checkrail", "blade", "blade_stretcher"],
    "ID_1067_RailRightKarat": ["wingrail", "checkrail", "blade", "blade_stretcher"],
    "ID_1067_RailLeftBaru": ["wingrail", "checkrail", "blade", "blade_stretcher"],
    "ID_1067_RailRightBaru": ["wingrail", "checkrail", "blade", "blade_stretcher"],
}

R = []  # (status, teks)
def add(status, msg):
    R.append((status, msg))

# ---------------- parser config.txt Trainz (subset: tag nilai, container {}, string, kuid)
TOK = re.compile(r'"(?:[^"\\]|\\.)*"|<kuid2?:[^>]+>|[{}]|[^\s{}"]+')
def parse_config(text):
    toks = TOK.findall(text)
    pos = 0
    def block():
        nonlocal pos
        d = []
        while pos < len(toks):
            t = toks[pos]
            if t == "}":
                pos += 1
                return d
            key = t; pos += 1
            if pos < len(toks) and toks[pos] == "{":
                pos += 1
                d.append((key, block()))
            else:
                val = toks[pos] if pos < len(toks) else None
                pos += 1
                d.append((key, val.strip('"') if val else val))
        return d
    return block()

def get(d, key):
    for k, v in d:
        if k == key:
            return v
    return None

def walk(d, path=()):
    for k, v in d:
        if isinstance(v, list):
            yield from walk(v, path + (k,))
        else:
            yield path + (k,), v

# ---------------- PNG
def png_info(path):
    b = open(path, "rb").read()
    if b[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    pos, idat, hdr = 8, [], None
    while pos < len(b):
        ln = struct.unpack(">I", b[pos:pos + 4])[0]
        t = b[pos + 4:pos + 8]
        if t == b"IHDR":
            hdr = struct.unpack(">IIBBBBB", b[pos + 8:pos + 8 + 13])
        elif t == b"IDAT":
            idat.append(b[pos + 8:pos + 8 + ln])
        pos += 12 + ln
    w, h, bd, ct = hdr[:4]
    ch = {0: 1, 2: 3, 4: 2, 6: 4}[ct]
    raw = zlib.decompress(b"".join(idat))
    stride = w * ch
    filters = set(raw[r * (stride + 1)] for r in range(h))
    info = {"w": w, "h": h, "bitdepth": bd, "colortype": ct, "channels": ch, "filters": sorted(filters)}
    if np is not None and bd == 8:
        pix = png_pixels_np(raw, w, h, ch)
        flat = pix.reshape(-1, ch)
        info["chan_min"] = [int(v) for v in flat.min(axis=0)]
        info["chan_max"] = [int(v) for v in flat.max(axis=0)]
        if ch == 4:
            info["alpha_unique_approx"] = len(set(flat[::97, 3].tolist()))
    elif filters == {0}:
        pix = b"".join(raw[r * (stride + 1) + 1:(r + 1) * (stride + 1)] for r in range(h))
        info["chan_min"] = [min(pix[c::ch]) for c in range(ch)]
        info["chan_max"] = [max(pix[c::ch]) for c in range(ch)]
        if ch == 4:
            a = pix[3::4]
            info["alpha_unique_approx"] = len(set(a[::97]))
    return info

def png_pixels_np(raw, w, h, ch):
    """Dekode piksel PNG 8-bit (semua tipe filter) dengan numpy. Hasil (h, w, ch) uint8."""
    stride = w * ch
    rows = np.frombuffer(raw, np.uint8).reshape(h, stride + 1)
    ft, data = rows[:, 0], rows[:, 1:].astype(np.int32)
    out = np.zeros((h, stride), np.int32)
    prev = np.zeros(stride, np.int32)
    for y in range(h):
        line, f = data[y], ft[y]
        if f == 0:
            cur = line
        elif f == 2:
            cur = (line + prev) & 255
        else:  # filter 1/3/4 jarang dipakai di paket ini: proses per piksel
            cur = np.zeros(stride, np.int32)
            for x in range(stride):
                a = cur[x - ch] if x >= ch else 0
                up = prev[x]
                cc = prev[x - ch] if x >= ch else 0
                if f == 1:
                    v = a
                elif f == 3:
                    v = (a + up) // 2
                else:
                    pa, pb, pc = abs(up - cc), abs(a - cc), abs(a + up - 2 * cc)
                    v = a if (pa <= pb and pa <= pc) else (up if pb <= pc else cc)
                cur[x] = (line[x] + v) & 255
        out[y] = cur
        prev = cur
    return out.reshape(h, w, ch).astype(np.uint8)

def png_pixels(path):
    b = open(path, "rb").read()
    pos, idat, hdr = 8, [], None
    while pos < len(b):
        ln = struct.unpack(">I", b[pos:pos + 4])[0]
        t = b[pos + 4:pos + 8]
        if t == b"IHDR":
            hdr = struct.unpack(">IIBBBBB", b[pos + 8:pos + 8 + 13])
        elif t == b"IDAT":
            idat.append(b[pos + 8:pos + 8 + ln])
        pos += 12 + ln
    w, h, bd, ct = hdr[:4]
    return png_pixels_np(zlib.decompress(b"".join(idat)), w, h, {0: 1, 2: 3, 4: 2, 6: 4}[ct])

# ---------------- privasi: path folder pengguna di file yang dibagikan
PRIV_PATTERNS = [re.compile(rb"[A-Za-z]:[\\/]{1,2}Users[\\/]{1,2}"), re.compile(rb"/Users/")]
def _priv_names():
    names = set()
    for v in (os.environ.get("USERNAME"), os.environ.get("USER"), os.path.basename(os.path.expanduser("~"))):
        if v and len(v) >= 3:
            names.add(v.encode("utf-8"))
    return names

def priv_hit(data, names):
    return any(p.search(data) for p in PRIV_PATTERNS) or any(n in data for n in names)

def privacy_scan(folders):
    names = _priv_names()
    hits, total = {}, 0
    for folder in folders:
        for dp, _, fns in os.walk(folder):
            for fn in fns:
                total += 1
                with open(os.path.join(dp, fn), "rb") as f:
                    if priv_hit(f.read(), names):
                        ext = os.path.splitext(fn)[1].lower() or "(tanpa ekstensi)"
                        hits[ext] = hits.get(ext, 0) + 1
    return total, hits

def pow2(n):
    return n > 0 and (n & (n - 1)) == 0

# ---------------- pemeriksaan
def main():
    t0 = time.time()
    configs, kuids = {}, {}
    for folder, (kind, ttype, istrack) in EXPECT.items():
        fp = os.path.join(IMP, folder, "config.txt")
        if not os.path.exists(fp):
            add("FAIL", f"{folder}: config.txt tidak ada"); continue
        text = open(fp, encoding="utf-8").read()
        if text.count("{") != text.count("}"):
            add("FAIL", f"{folder}: kurung kurawal tidak seimbang")
        cfg = parse_config(text)
        configs[folder] = cfg
        k = get(cfg, "kuid"); kuids[folder] = k
        add("PASS" if get(cfg, "kind") == kind else "FAIL", f"{folder}: kind = {get(cfg, 'kind')}")
        add("PASS" if get(cfg, "trainz-build") == "4.6" else "FAIL", f"{folder}: trainz-build = {get(cfg, 'trainz-build')}")
        if ttype:
            add("PASS" if get(cfg, "track-type") == ttype else "FAIL", f"{folder}: track-type = {get(cfg, 'track-type')}")
            add("PASS" if get(cfg, "istrack") == istrack else "FAIL", f"{folder}: istrack = {get(cfg, 'istrack')}")
        for tag in ("username",):
            add("PASS" if get(cfg, tag) else "FAIL", f"{folder}: {tag} ada")
        th = os.path.join(IMP, folder, "thumbnail.jpg")
        ok = os.path.exists(th) and open(th, "rb").read(3) == b"\xff\xd8\xff"
        add("PASS" if ok else "FAIL", f"{folder}: thumbnail.jpg (JPEG) ada")
    # KUID
    vals = list(kuids.values())
    add("PASS" if len(set(vals)) == len(vals) else "FAIL", f"Semua {len(vals)} KUID unik")
    if any("CREATORID" in (v or "") for v in vals):
        add("BLOCK", "KUID masih placeholder <kuid:CREATORID:...>. Paket BELUM siap diimpor. Jalankan set_kuid.py dengan user ID Trainz Anda.")
    else:
        bad = [v for v in vals if not re.fullmatch(r"<kuid2?:-?\d+:\d+(:\d+)?>", v or "")]
        add("PASS" if not bad else "FAIL", "Format KUID valid" + (f" (salah: {bad})" if bad else ""))
    pkg_kuids = set(vals)
    # kuid-table & dependensi
    lib_kuid = kuids.get(LIB)
    for folder, cfg in configs.items():
        table = {v for k, v in (get(cfg, "kuid-table") or [])}
        refs = [(p, v) for p, v in walk(cfg) if p[-1] in ("mesh-asset", "spline-kuid")]
        missing = [v for p, v in refs if v not in table]
        add("PASS" if not missing else "FAIL", f"{folder}: semua mesh-asset/spline-kuid tercantum di kuid-table" + (f" (hilang: {missing})" if missing else ""))
        ext = [v for v in table if v not in pkg_kuids]
        add("PASS" if not ext else "FAIL", f"{folder}: kuid-table hanya berisi aset dalam paket" + (f" (luar: {ext})" if ext else ""))
        unused = [v for v in table if v not in [r[1] for r in refs]]
        if unused:
            add("WARN", f"{folder}: entri kuid-table tidak dipakai: {unused}")
    # attached-splines
    for trf in BALLAST_TRACKS:
      tr = configs.get(trf)
      if not tr:
        continue
      if True:
        att = get(tr, "attached-splines") or []
        names = [k for k, v in att]
        need = ["rail_left", "rail_right", "sleepers", "chairs_left", "chairs_right"]
        add("PASS" if all(n in names for n in need) else "FAIL", f"{trf}: attached-splines lengkap {names}")
        exp_off = 1.067 / 2 + 0.070 / 2
        for n, body in att:
            off = float(get(body, "lateral-offset"))
            want = 0.0 if n == "sleepers" else (exp_off if n.endswith("right") else -exp_off)
            add("PASS" if abs(off - want) < 1e-4 else "FAIL", f"{trf}: {n} lateral-offset {off:+.4f} (harapan {want:+.4f} = gauge/2 + lebar kepala/2)")
            add("PASS" if get(body, "visual-only") == "1" and get(body, "use-same-direction") == "1" else "FAIL", f"{trf}: {n} visual-only 1 & use-same-direction 1")
        add("PASS" if get(tr, "track-gauge") == "1.067" else "FAIL", f"{trf}: track-gauge = {get(tr, 'track-gauge')}")
        cg = float(get(tr, "check-gauge") or 0)
        add("PASS" if 1.031 <= cg <= 1.043 else "FAIL",
            f"{trf}: check-gauge = {cg:.3f} (PM 60/2012 3.1.2.8 b.6: wesel R54 lebar 1067 = 1,031..1,043 m)")
    # mesh-table: nama kunci wajib & file sumber
    libdir = os.path.join(IMP, LIB)
    libfiles = {f.lower(): f for f in os.listdir(libdir)}
    folder_of = {v: k for k, v in kuids.items()}
    referenced_fbx = set()
    for folder, keys in REQUIRED_MESH_KEYS.items():
        mt = get(configs.get(folder, []), "mesh-table") or []
        have = [k for k, v in mt]
        miss = [k for k in keys if k not in have]
        add("PASS" if not miss else "FAIL", f"{folder}: kunci mesh-table wajib {keys}" + (f" hilang {miss}" if miss else ""))
    for folder, cfg in configs.items():
        mt = get(cfg, "mesh-table") or []
        for key, body in mt:
            mesh = get(body, "mesh")
            asset = get(body, "mesh-asset")
            target = folder_of.get(asset, folder) if asset else folder
            tdir = os.path.join(IMP, target)
            if not mesh.lower().endswith(".trainzmesh"):
                add("FAIL", f"{folder}/{key}: mesh '{mesh}' bukan .trainzmesh"); continue
            base = mesh[:-len(".trainzmesh")]
            fbx = base + ".fbx"
            ok = fbx.lower() in {f.lower() for f in os.listdir(tdir)}
            referenced_fbx.add(fbx.lower())
            add("PASS" if ok else "FAIL", f"{folder}/{key}: {mesh} <- {target}/{fbx}")
            anim = get(body, "anim")
            if anim:
                exp = base.lower() + "_scene.kin"
                fb = open(os.path.join(tdir, libfiles.get(fbx.lower(), fbx)), "rb").read() if ok else b""
                add("PASS" if (anim.lower() == exp and b"AnimStack" in fb and b"b.r." in fb) else "FAIL",
                    f"{folder}/{key}: anim '{anim}' akan dibuat CM dari take 'Scene' di {fbx} (helper b.r.* ada)")
    asset_dirs = [f for f in EXPECT if os.path.isdir(os.path.join(IMP, f))]
    for ad in asset_dirs:
        adir = os.path.join(IMP, ad)
        files = {f.lower(): f for f in os.listdir(adir)}
        fbx_files = [f for f in files if f.endswith(".fbx")]
        if fbx_files:
            unref = [f for f in fbx_files if f not in referenced_fbx]
            add("PASS" if not unref else "WARN", f"{ad}: {len(fbx_files)} FBX, semuanya direferensikan" + (f" (tidak dipakai: {unref})" if unref else ""))
        for f in fbx_files:
            b = open(os.path.join(adir, files[f]), "rb").read()
            okh = b[:18] == b"Kaydara FBX Binary"
            mats = set(re.findall(rb"id1067[a-z]?_[a-z_]+\.m\.pbrmetal", b))
            texs = set(re.findall(rb"id1067[a-z]?_[a-z_]+_(?:albedo|normal|parameters)\.png", b))
            texok = all(t.decode().lower() in files for t in texs)
            add("PASS" if okh and mats and texok and len(texs) >= 3 else "FAIL",
                f"{ad}/{files[f]}: FBX biner, material {sorted(m.decode() for m in mats)}, {len(texs)} tekstur ada di folder")
        for f in sorted(files):
            if not f.endswith(".texture.txt"):
                continue
            lines = dict(l.strip().split("=", 1) for l in open(os.path.join(adir, files[f])) if "=" in l)
            prim = lines.get("Primary", "")
            ok = prim.lower() in files and (("Alpha" not in lines) or lines["Alpha"].lower() in files)
            add("PASS" if ok else "FAIL", f"{ad}/{files[f]}: Primary/Alpha menunjuk file yang ada")
            info = png_info(os.path.join(adir, files[prim.lower()]))
            nm = prim.lower()
            add("PASS" if pow2(info["w"]) and pow2(info["h"]) and max(info["w"], info["h"]) <= 4096 else "FAIL", f"{prim}: ukuran {info['w']}x{info['h']} pangkat dua")
            if "albedo" in nm:
                add("PASS" if info["channels"] == 3 else "WARN", f"{prim}: albedo RGB tanpa alpha (channels={info['channels']})")
            if "normal" in nm:
                add("PASS" if lines.get("NormalMapHint") == "normalmap" else "FAIL", f"{prim}: NormalMapHint=normalmap")
                if info["channels"] == 4:
                    add("INFO", f"{ad}/{prim}: alpha = tinggi parallax, rentang {info['chan_min'][3]}..{info['chan_max'][3]}")
            if "parameters" in nm:
                okp = info["channels"] == 4 and info["colortype"] == 6 and lines.get("Alpha", "").lower() == nm
                add("PASS" if okp else "FAIL", f"{prim}: RGBA 8-bit (colortype 6) dan Alpha=file yang sama")
                mn, mx = info.get("chan_min"), info.get("chan_max")
                if mn:
                    add("PASS" if mx[0] == 0 else "FAIL", f"{prim}: R emissive = 0 seluruhnya (max {mx[0]})")
                    add("INFO", f"{ad}/{prim}: G roughness {mn[1]}..{mx[1]}, B AO {mn[2]}..{mx[2]}, A metallic {mn[3]}..{mx[3]}")
                    if "ballast" in nm:
                        add("PASS" if mx[3] == 0 else "FAIL", f"{prim}: ballast dielectric (metallic 0)")
                    elif nm in FAR_RUSTY:
                        add("PASS" if mx[3] == 0 else "FAIL", f"{prim}: strip LOD jauh rel berkarat tanpa logam (metallic maks {mx[3]})")
                    else:
                        add("PASS" if mx[3] > 200 and mn[3] == 0 else "FAIL", f"{prim}: alpha metallic memuat logam (255) dan nonlogam (0)")
    # mesin wesel (mojunction)
    for pf, side in PM_SIDE.items():
        cfg = configs.get(pf)
        if not cfg:
            add("FAIL", f"{pf}: config tidak ada"); continue
        ts = float(get(cfg, "trackside") or 0)
        add("PASS" if ts * side > 0 else "FAIL", f"{pf}: trackside {ts:+.2f} (positif = kanan jalur)")
        mt = dict(get(cfg, "mesh-table") or [])
        add("PASS" if get(mt.get("mode0", []), "auto-create") == "1" and get(mt.get("mode1", []), "auto-create") in (None, "0") else "FAIL",
            f"{pf}: mode0 tampil awal (auto-create 1), mode1 tersembunyi (format KIND MOJunction)")
        dist = get(cfg, "mesh-table-lod-transition-distances")
        nlev = len(dist.split(",")) if dist else 0
        lvls = {k: get(body, "lod-level") for k, body in mt.items()}
        add("PASS" if dist and all(l is not None and int(l) <= nlev for l in lvls.values()) else "FAIL",
            f"{pf}: mesh-table LOD lengkap (transition {dist}, lod-level {lvls}) - mencegah VE60")
        # animasi stang: mesh "rod" dengan anim .kin, dikendalikan script
        pdir = os.path.join(IMP, pf)
        pfiles = {f.lower(): f for f in os.listdir(pdir)}
        rod = mt.get("rod", [])
        add("PASS" if get(rod, "anim") and get(rod, "auto-create") == "1" else "FAIL",
            f"{pf}: mesh 'rod' beranimasi ({get(rod, 'anim')}), auto-create 1")
        m0 = get(mt.get("mode0", []), "mesh") or ""
        add("PASS" if m0 == get(mt.get("mode1", []), "mesh") and m0.endswith("_dummy.trainzmesh") else "FAIL",
            f"{pf}: mode0 = mode1 = mesh dummy tersembunyi ({m0}); bagian terlihat tidak bergantung pertukaran mode")
        body = mt.get("body", [])
        add("PASS" if get(body, "auto-create") == "1" and (get(body, "mesh") or "").endswith("_body.trainzmesh") else "FAIL",
            f"{pf}: badan mesin di mesh 'body' (auto-create 1), bukan di mode0/mode1")
        scr, cls = get(cfg, "script"), get(cfg, "class")
        src = open(os.path.join(pdir, pfiles[scr.lower()]), encoding="utf-8").read() if scr and scr.lower() in pfiles else ""
        add("PASS" if src and re.search(r"\bclass\s+" + re.escape(cls or "?") + r"\s+isclass\s+Junction\b", src) else "FAIL",
            f"{pf}: script '{scr}' ada, class '{cls}' isclass Junction")
        add("PASS" if src and '"rod"' in src and src.count("{") == src.count("}") else "FAIL",
            f"{pf}: script menggerakkan mesh 'rod', kurung kurawal seimbang")
        ext = dict(get(cfg, "extensions") or [])
        tags = [t for t in re.findall(r'"([a-z\-]+-\d+)"', src)]
        add("PASS" if tags and all(t in ext for t in tags) else "FAIL", f"{pf}: tag extensions yang dibaca script ada di config {tags}")
        # suara: soundscript dengan trigger yang dipanggil script lewat PlaySoundScriptEvent + WAV mono PCM 16-bit
        ss = dict(get(cfg, "soundscript") or [])
        called = re.findall(r'PlaySoundScriptEvent\("([^"]+)"\)', src)
        trig = {get(body_, "trigger"): body_ for _, body_ in ss.items()}
        tg = trig.get(called[0], []) if called else []
        snd = dict(get(tg, "sound") or [])
        wav = snd.get("0", "")
        add("PASS" if called and tg and wav else "FAIL", f"{pf}: script memanggil PlaySoundScriptEvent({called}) dan soundscript punya trigger itu -> {wav}")
        add("PASS" if "toggle" not in trig else "WARN", f"{pf}: tidak ada trigger 'toggle' bawaan (mencegah suara ganda)")
        if wav and wav.lower() in pfiles:
            import wave
            with wave.open(os.path.join(pdir, pfiles[wav.lower()])) as w:
                ch, sw, sr, nf = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
            add("PASS" if ch == 1 and sw == 2 and sr in (22050, 44100, 48000) else "FAIL",
                f"{pf}/{wav}: WAV PCM {sw * 8}-bit {sr} Hz {ch} kanal (suara posisional wajib mono), {nf / sr:.2f} s")
        else:
            add("FAIL", f"{pf}: file suara '{wav}' tidak ada di folder aset")
    pms = os.path.join(WORK, "pm_stats.json")
    if os.path.exists(pms):
        pm = json.load(open(pms))
        for nm, ck in pm["checks"].items():
            bx = ck.get("bone_x_per_frame", {})
            a = pm["anim"]
            okx = abs(bx.get("0", 1)) < 1e-6 and abs(bx.get(str(a["unlock"]), 1)) < 1e-6 and \
                abs(abs(bx.get(str(a["end"]), 0)) - pm["throw_m"]) < 1e-6
            add("PASS" if okx else "FAIL", f"Animasi {nm}: frame 0/{a['unlock']} = 0 m, frame {a['lock']}..{a['end']} = {pm['throw_m']} m ({bx})")
    # pemeriksaan geometri dari Blender
    bc = os.path.join(WORK, "blender_checks.json")
    gs = os.path.join(WORK, "geo_stats.json")
    if os.path.exists(bc):
        c = json.load(open(bc))
        add("PASS" if c["gauge_ok"] else "FAIL", f"Gauge terukur di model = {c['gauge_measured_m']} m (sisi dalam kepala, 14 mm di bawah permukaan atas)")
        add("INFO", f"Pusat rel = +/-{c['rail_center_offset_m']} m; tinggi kepala rel z = {c['rail_top_z']} m")
        add("PASS" if all(c["end_profiles_match"].values()) else "FAIL", f"Ujung segmen y=0 dan y=-L identik (tanpa celah/beda tinggi): {c['end_profiles_match']}")
        add("PASS" if c["rail_top_faces_up"] and c["ballast_faces_up"] and c["sleeper_top_faces_up"] else "FAIL", "Normal permukaan atas rel, bantalan, ballast menghadap +Z")
        add("PASS" if abs(c["rail_lod0_segment_m"] - 0.05) < 1e-3 else "FAIL", f"Segmentasi rel LOD0 = {c['rail_lod0_segment_m']} m (panduan ~5 cm)")
        add("PASS" if c["checkrail_body_segment_m"] <= 0.1001 else "FAIL", f"Segmentasi body check rail = {c['checkrail_body_segment_m']} m (panduan ~10 cm)")
        add("PASS" if c["blade_max_segment_m"] <= 0.2501 else "FAIL", f"Segmentasi lidah maks = {c['blade_max_segment_m']} m (panduan <= 25 cm)")
        add("INFO", f"Lidah: panjang {c['blade_length_m']} m, lebar kepala ujung {c['blade_tip_head_width_m']} m")
        an = c["animations"]
        okb = an.get("b.r.blade_left", [[0]])[-1][0] == 5.0 and an.get("b.r.blade_right", [[0]])[-1][0] == -5.0
        oks = an.get("b.r.stretcher", [[0, 0]])[-1][1] == 0.5
        add("PASS" if okb and oks else "FAIL", f"Animasi: blade kiri +5 deg, kanan -5 deg, stretcher +0,5 m X, frame 1..151 ({an})")
        bad_uv = [n for n, m in c["meshes"].items() if m["uv_layers"] != 1]
        add("PASS" if not bad_uv else "FAIL", "Setiap mesh tepat 1 UV map" + (f" (salah: {bad_uv})" if bad_uv else ""))
        zero = {n: m["zero_area_faces"] for n, m in c["meshes"].items() if m["zero_area_faces"]}
        add("PASS" if not zero else "WARN", "Tidak ada face luas nol" + (f" ({zero})" if zero else ""))
        hp = c["horizontal_planes"]
        add("INFO", f"Bidang horizontal per komponen (cek z-fighting): {hp}")
        shared = set(hp["id1067_sleepers_lod0"]) & set(hp["id1067_fasteners_left_lod0"])
        add("PASS" if not shared else "WARN", f"Tidak ada bidang horizontal berimpit bantalan vs penambat" + (f" ({shared})" if shared else ""))
    else:
        add("WARN", "work/blender_checks.json tidak ada - jalankan tahap validate di build_asset.py")
    checks_a0(json.load(open(bc)) if os.path.exists(bc) else None)
    check_kotor_far()
    check_cond()
    table = []
    if os.path.exists(gs):
        st = json.load(open(gs))
        for n in sorted(st):
            table.append((n, st[n]["tris"], ", ".join(st[n]["materials"]), st[n]["desc"]))
    vs = os.path.join(WORK, "var_stats.json")
    if os.path.exists(vs):
        v = json.load(open(vs))
        add("PASS" if all(v["seams"].values()) else "FAIL", f"Varian ballast: ujung segmen y=0 dan y=-L identik ({sum(v['seams'].values())}/{len(v['seams'])})")
        for n in sorted(v["meshes"]):
            m = v["meshes"][n]
            table.append((n, m["tris"], ", ".join(m["materials"]), m["desc"]))
    ps = os.path.join(WORK, "pm_stats.json")
    if os.path.exists(ps):
        v = json.load(open(ps))
        for n, c in v["checks"].items():
            okr = c["reach_m_frame0"] >= v["trackside"] + 0.5 and c["rod_top_z_under_track"] < c["rail_base_z"]
            add("PASS" if okr else "FAIL", f"{n}: stang menjangkau lidah jauh ({c['reach_m_frame0']}..{c['reach_m_frame_end']} m dari pusat mesin) dan lewat di bawah kaki rel (z {c['rod_top_z_under_track']} < {c['rail_base_z']})")
        for n in sorted(v["meshes"]):
            m = v["meshes"][n]
            table.append((n, m["tris"], ", ".join(m["materials"]), m["desc"]))
    xs_ = os.path.join(WORK, "extra_stats.json")
    if os.path.exists(xs_):
        v = json.load(open(xs_))
        c = v["checks"]
        add("PASS" if abs(c["wood_top_z"] - c["plate_bot_z"]) < 1e-4 and abs(c["plate_top_z"] - c["rail_base_z"]) < 1e-4 else "FAIL",
            f"Bantalan kayu: atas kayu z {c['wood_top_z']} = bawah pelat landas {c['plate_bot_z']}, atas pelat {c['plate_top_z']} = dasar rel {c['rail_base_z']}")
        add("INFO", f"Bantalan kayu: dasar z {c['wood_bot_z']} m (di permukaan tanah), spacing-length {c['wood_spacing']} m")
        for n in sorted(v["meshes"]):
            m = v["meshes"][n]
            table.append((n, m["tris"], ", ".join(m["materials"]), m["desc"]))
    write_report(table, time.time() - t0)

# ---------------- cek tambahan batch A0 (AUDIT_LANJUTAN.md bagian 4)
# Banyak cek di sini sengaja WARN dulu: keluaran sekarang belum diperbaiki. Batas berubah jadi FAIL di batch
# yang memperbaikinya (A1: bantalan/ballast, A2: penambat/PBR, A3: seam/privasi).
TARGET_A1 = dict(h_seat=0.210, h_mid=0.190, top_w=0.150, bot_w_seat=0.250, bot_w_mid=0.226, crib=0.080, shoulder=0.50)

def checks_a0(c):
    # --- privasi: pemindai harus terbukti mendeteksi contoh positif, lalu memindai file yang dibagikan
    names = _priv_names()
    selftest = priv_hit(b"xx C:" + b"\\" + b"Users" + b"\\" + b"someone" + b"\\proj", set()) and \
        priv_hit(b"/Users/someone/x", set()) and not priv_hit(b"import/ID_1067_Track/config.txt", set())
    add("PASS" if selftest else "FAIL", "Pemindai privasi: uji contoh positif dan negatif")
    folders = [IMP] + ([os.path.join(PKG, "previews")] if os.path.isdir(os.path.join(PKG, "previews")) else [])
    total, hits = privacy_scan(folders)
    n = sum(hits.values())
    add("PASS" if n == 0 else "FAIL",
        f"Privasi: {n} dari {total} file di import/ dan previews/ memuat path folder pengguna atau nama akun"
        + (f" (per jenis: {hits}). Perbaikan: build penuh dari path netral (subst T:, lihat HANDOFF.md)" if n else ""))
    # --- sinkron config vs parameter (V22)
    if c and "params" in c:
        p = c["params"]
        ok = abs(p["SLEEPER_W_BOT"] / 2 + p["SLEEPER_SPACING"] - p["SLEEPER_PITCH"] / 2) < 1e-6
        add("PASS" if ok else "FAIL", f"Pusat bantalan = jarak bantalan/2 (W_BOT/2 + spacing = {p['SLEEPER_W_BOT'] / 2 + p['SLEEPER_SPACING']:.4f}, pitch/2 = {p['SLEEPER_PITCH'] / 2:.4f})")
        bad = []
        for ad in sorted(os.listdir(IMP)):
            cf = os.path.join(IMP, ad, "config.txt")
            if not os.path.exists(cf):
                continue
            for path, val in walk(parse_config(open(cf, encoding="utf-8", errors="replace").read())):
                if path[-1] in ("spacing-length-before", "spacing-length-after"):
                    exp = p["WOOD_SPACING"] if "Kayu" in ad else p["SLEEPER_SPACING"]
                    if abs(float(val) - exp) > 5e-4:
                        bad.append(f"{ad}:{path[-1]}={val} (harus {exp:.3f})")
        add("PASS" if not bad else "FAIL", "spacing-length di config sama dengan parameter build" + (f": {bad}" if bad else ""))
        q = p["RAIL_PIECE"] / p["U_RAIL"]
        add("PASS" if abs(q - round(q)) < 1e-6 and round(q) >= 1 else "WARN",
            f"Tekstur rel menyambung antar potongan: RAIL_PIECE {p['RAIL_PIECE']} / U_RAIL {p['U_RAIL']} = {q:.3f} (harus bilangan bulat; perbaikan U_RAIL = 1,5 di A2)")
    # --- geometri (V1, V2, V5, V7, V8-V12, V14-V17, V20, V21)
    if c and "gauge_lod" in c:
        p = c["params"]
        for lod, g in sorted(c["gauge_lod"].items()):
            tol = 1e-4 if lod == "0" else 5e-4
            add("PASS" if g is not None and abs(g - p["GAUGE"]) < tol else "FAIL", f"Gauge LOD{lod} (interpolasi edge, 14 mm di bawah puncak) = {g} m")
        tops = c["rail_top_by_mesh"]
        badt = {k: v for k, v in tops.items() if abs(v - p["RAIL_TOP"]) > 1e-5}
        add("PASS" if not badt else "FAIL", f"Puncak rel semua LOD, lidah, check rail, wing rail = {p['RAIL_TOP']} m" + (f" (beda: {badt})" if badt else ""))
        s = c["sleeper"]
        ok_mesh = abs(s["h_seat"] - p["SLEEPER_H"]) < 1e-4 and abs(s["h_mid"] - p["SLEEPER_H_MID"]) < 1e-4 and \
            abs(s["bot_w_seat"] - p["SLEEPER_W_BOT"]) < 1e-4 and abs(s["top_flat_w_seat"] - (p["SLEEPER_W_TOP"] - 0.024)) < 1e-4 and \
            abs(s["bot_w_mid"] - p.get("SLEEPER_W_BOT_MID", p["SLEEPER_W_BOT"])) < 1e-4
        add("PASS" if ok_mesh else "FAIL", f"Bantalan di mesh sama dengan parameter: tinggi dudukan {s['h_seat']}, tengah {s['h_mid']}, "
            f"lebar bawah {s['bot_w_seat']} (tengah {s['bot_w_mid']}), atas datar {s['top_flat_w_seat']} m")
        t = TARGET_A1
        dev = any(abs(s[k] - t[k2]) > 1e-4 for k, k2 in (("h_seat", "h_seat"), ("h_mid", "h_mid"), ("bot_w_seat", "bot_w_seat"), ("bot_w_mid", "bot_w_mid"))) \
            or abs(s["top_flat_w_seat"] - (t["top_w"] - 0.024)) > 1e-4
        add("FAIL" if dev else "PASS", f"Bantalan vs WIKA N-67 (SEKUNDER): tinggi {s['h_seat']}/{s['h_mid']} (target {t['h_seat']}/{t['h_mid']}), "
            f"lebar bawah {s['bot_w_seat']}/{s['bot_w_mid']} (target {t['bot_w_seat']}/{t['bot_w_mid']}), lebar atas {s['top_flat_w_seat'] + 0.024:.3f} (target {t['top_w']})")
        ro = 0.5685
        seat_ok = s["seat_flat_from_abs_x"] <= ro - 0.14 + 1e-4 and s["seat_flat_to_abs_x"] >= ro + 0.14 - 1e-4
        add("PASS" if seat_ok else "FAIL", f"Dudukan rel datar di |x| {s['seat_flat_from_abs_x']}..{s['seat_flat_to_abs_x']} m (perlu mencakup {ro - 0.14:.3f}..{ro + 0.14:.3f})")
        f = c["fastener"]
        g = f["clip_toe_gap_m"]
        add("PASS" if g is not None and -0.0003 <= g <= 0.0015 else "FAIL",
            f"Kaki klip ke bibir insulator (5 mm di atas kaki rel) = {None if g is None else round(g * 1000, 2)} mm (target -0,3..1,5 mm)"
            + ("" if f.get("lip_found", True) else "; bibir insulator tidak ditemukan di mesh"))
        add("PASS" if f["clip_top_above_sleeper_m"] <= 0.060 + 1e-6 else "FAIL",
            f"Tinggi klip di atas bantalan = {round(f['clip_top_above_sleeper_m'] * 1000, 1)} mm (target <= 60 mm)")
        if f.get("clip_outer_x_m") is not None:
            add("INFO", f"Tapak klip melintang sampai |x| {f['clip_outer_x_m']} m dari sumbu rel; kaki klip ke baja kaki rel "
                f"{round(f['clip_toe_to_rail_foot_m'] * 1000, 1)} mm (bibir insulator di antaranya)")
        add("PASS" if f["shoulder_min_z"] < p["SLEEPER_TOP"] else "FAIL", f"Shoulder tertanam di beton (z min {f['shoulder_min_z']} < atas bantalan {p['SLEEPER_TOP']:.3f})")
        add("PASS" if f["max_abs_dy_m"] <= f["sleeper_top_half_flat_m"] + 1e-6 else "FAIL",
            f"Penambat di dalam bidang atas bantalan: |dy| maks {f['max_abs_dy_m']} m, bidang datar +/-{f['sleeper_top_half_flat_m']} m")
        rod = c.get("pm_rod_bottom_z")
        for prof, b in sorted(c["ballast_profiles"].items()):
            add("INFO", f"Ballast '{prof}': crib tengah z {b['crib_center_z']}, bahu {b['shoulder_w_m']} m, lereng terjal 1:{b['steepest_slope_1_to']}, "
                f"kaki +/-{b['toe_half_w_m']} m, sisa ke atas bantalan min {b['min_margin_below_sleeper_top_m']} m")
            slope_ok = b["steepest_slope_1_to"] is None or b["steepest_slope_1_to"] >= 2.0 - 1e-3
            add("PASS" if slope_ok else ("FAIL" if prof == "normal" else "WARN"),
                f"Ballast '{prof}': lereng tidak lebih curam dari 1:2 (PM 60 3.1.2.3.2) - terjal 1:{b['steepest_slope_1_to']}" + ("" if prof == "normal" else " (varian; belum dijadwalkan)"))
            if prof == "normal":
                add("PASS" if abs(b["crib_center_z"] - p["CRIB_Z"]) < 1e-4 else "FAIL",
                    f"Ballast normal: crib mesh {b['crib_center_z']} = CRIB_Z {p['CRIB_Z']} (strip jauh dan mesh sama)")
                add("PASS" if b["shoulder_w_m"] >= TARGET_A1["shoulder"] - 1e-6 else "FAIL",
                    f"Ballast normal: lebar bahu {b['shoulder_w_m']} m (target 0,50 m, PM 60 hal. 56)")
                add("PASS" if abs(b["crib_center_z"] - TARGET_A1["crib"]) < 1e-4 else "FAIL", f"Ballast normal: crib {b['crib_center_z']} m (keputusan B2: 0,080)")
                add("PASS" if b["toe_half_w_m"] <= 2.0 else "WARN", f"Ballast normal: setengah lebar kaki {b['toe_half_w_m']} m (<= 2,0 m agar jalur ganda 4 m tidak tumpang-tindih)")
            if rod is not None:
                buried = rod <= b["max_z_between_rails"]
                lvl = "INFO" if prof != "normal" else ("FAIL" if buried else "PASS")
                add(lvl, f"Ballast '{prof}': stang mesin wesel (z bawah {rod}) {'TERTIMBUN' if buried else 'terlihat'} "
                    f"(ballast di antara rel sampai z {b['max_z_between_rails']})" + (" - disengaja untuk varian ini" if buried and prof != "normal" else ""))
    # --- far npz harus lebih baru dari atlas rel dan geometri (kalau tidak, 'variants' memakai bake lama)
    rr, gs = os.path.join(WORK, "rail_regions.npz"), os.path.join(WORK, "geo_stats.json")
    if os.path.exists(rr) and os.path.exists(gs):
        ref = max(os.path.getmtime(rr), os.path.getmtime(gs))
        stale = [fn for fn in sorted(os.listdir(WORK)) if fn.startswith("far_") and fn.endswith(".npz") and os.path.getmtime(os.path.join(WORK, fn)) + 1 < ref]
        add("PASS" if not stale else "FAIL", "Strip LOD jauh (work/far_*.npz) lebih baru dari atlas rel dan geometri" + (f"; usang: {stale}. Jalankan tex_far (dan tex_far_var untuk varian) setelah geo" if stale else ""))
    # --- PBR dan seam tekstur (butuh numpy)
    if np is None:
        add("INFO", "numpy tidak tersedia: cek PBR per region dan seam tekstur dilewati")
        return
    rail_regions = {"baja": (0.875, 1.0), "karat": (0.625, 0.875), "beton": (0.375, 0.625), "penambat": (0.25, 0.375), "strip_jauh": (0.0, 0.25)}
    for ad in sorted(os.listdir(IMP)):
        adir = os.path.join(IMP, ad)
        if not os.path.isdir(adir):
            continue
        for fn in sorted(os.listdir(adir)):
            if not fn.endswith("_parameters.png"):
                continue
            prm = png_pixels(os.path.join(adir, fn))
            alb_fn = fn.replace("_parameters.png", "_albedo.png")
            alb = png_pixels(os.path.join(adir, alb_fn)) if os.path.exists(os.path.join(adir, alb_fn)) else None
            H = prm.shape[0]
            regs = rail_regions if fn in ("id1067_rail_parameters.png", "id1067k_sleeper_parameters.png") else {"semua": (0.0, 1.0)}
            for rn, (v0, v1) in regs.items():
                r0, r1 = int(round((1 - v1) * H)), int(round((1 - v0) * H))
                m = prm[r0:r1, :, 3].astype(np.int32)
                frac = float(((m > 13) & (m < 242)).mean())
                ok = frac <= 0.02
                msg = f"{ad}/{fn} [{rn}]: metallic setengah-setengah (0,05-0,95) {frac * 100:.1f}% piksel (batas 2%)"
                if alb is not None and alb.shape[:2] == prm.shape[:2]:
                    met = m >= 242
                    if met.any():
                        a = alb[r0:r1][met].astype(np.float64)
                        lum = float((0.2126 * a[:, 0] + 0.7152 * a[:, 1] + 0.0722 * a[:, 2]).mean())
                        msg += f"; albedo logam rata-rata sRGB {lum:.0f} (batas >= 170)"
                        ok = ok and lum >= 170
                add("PASS" if ok else "FAIL", msg)
    for rel in ("ID_1067_MeshLibrary/id1067_ballast_albedo.png", "ID_1067_VarLibrary/id1067v_ballast_baru_albedo.png",
                "ID_1067_VarLibrary/id1067v_ballast_lama_albedo.png", "ID_1067_VarLibrary/id1067v_ballast_standar_albedo.png",
                "ID_1067_VarLibrary/id1067v_ballast_tanah_albedo.png", "ID_1067_VarLibrary/id1067v_ballast_lumpur_albedo.png",
                "ID_1067_VarLibrary/id1067v_ballast_rumput_albedo.png"):
        pth = os.path.join(IMP, *rel.split("/"))
        if not os.path.exists(pth):
            continue
        a = png_pixels(pth)[:, :, :3].astype(np.float64)
        inner_x = np.abs(np.diff(a, axis=1)).mean()
        inner_y = np.abs(np.diff(a, axis=0)).mean()
        rx = float(np.abs(a[:, 0] - a[:, -1]).mean() / inner_x)
        ry = float(np.abs(a[0] - a[-1]).mean() / inner_y)
        r = max(rx, ry)
        add("PASS" if r < 1.5 else "FAIL", f"Seam tile {rel}: rasio tepi/dalam {rx:.2f} (U), {ry:.2f} (V); target < 1,5")

def check_cond():
    """Batch kondisi: FBX pustaka rel kondisi identik dengan MeshLibrary, aturan PBR per atlas
    (karat: kepala non-logam; baru: kepala logam seperti paket utama), strip LOD jauh rel cocok dengan rel dekat."""
    import hashlib
    lib = os.path.join(IMP, "ID_1067_MeshLibrary")
    lin = lambda a: np.where(a / 255 <= 0.04045, a / 255 / 12.92, ((a / 255 + 0.055) / 1.055) ** 2.4)
    lum = lambda a: 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    for ad, cond in RAIL_COND_LIBS.items():
        d = os.path.join(IMP, ad)
        if not os.path.isdir(d):
            add("FAIL", f"{ad}: folder tidak ada"); continue
        fbx = sorted(f for f in os.listdir(d) if f.lower().endswith(".fbx"))
        same = [f for f in fbx if os.path.exists(os.path.join(lib, f)) and
                hashlib.sha1(open(os.path.join(d, f), "rb").read()).digest() == hashlib.sha1(open(os.path.join(lib, f), "rb").read()).digest()]
        add("PASS" if fbx and len(same) == len(fbx) == 13 else "FAIL", f"{ad}: {len(same)}/{len(fbx)} FBX identik byte-per-byte dengan MeshLibrary (harus 13)")
        if np is None:
            continue
        prm = png_pixels(os.path.join(d, "id1067_rail_parameters.png"))
        H = prm.shape[0]
        head = prm[:int(0.125 * H), :, 3]
        if cond == "karat":
            add("PASS" if head.max() == 0 else "FAIL", f"{ad}: kepala rel berkarat non-logam (metallic maks {head.max()})")
        else:
            add("PASS" if (head >= 242).mean() > 0.2 else "FAIL", f"{ad}: kepala rel baru memuat jalur roda logam ({(head >= 242).mean() * 100:.0f}% piksel)")
    # strip LOD jauh: piksel rel (beda dari strip standar di pita |x| sekitar rail offset) vs rel dekat
    fs_p = os.path.join(IMP, "ID_1067_VarLibrary", "id1067v_far_standar_albedo.png")
    if np is None or not os.path.exists(fs_p):
        return
    fs = lum(lin(png_pixels(fs_p)[:, :, :3].astype(np.float64)))
    H = fs.shape[0]
    rows = slice(int((0.5 + 0.53 / 2.4) * H), int((0.5 + 0.61 / 2.4) * H))     # pita rel kanan (rail offset 0,5685 m)
    for key, cond in (("relkarat", "karat"), ("relbaru", "baru")):
        fp = os.path.join(IMP, "ID_1067_VarLibrary", f"id1067v_far_{key}_albedo.png")
        if not os.path.exists(fp):
            add("FAIL", f"Strip LOD jauh id1067v_far_{key}_* tidak ada"); continue
        fk = lum(lin(png_pixels(fp)[:, :, :3].astype(np.float64)))
        if key == "relbaru":   # ballast baru berbeda dari standar: bandingkan dengan strip baru (rel standar)
            fb = os.path.join(IMP, "ID_1067_VarLibrary", "id1067v_far_baru_albedo.png")
            ref = lum(lin(png_pixels(fb)[:, :, :3].astype(np.float64))) if os.path.exists(fb) else fs
        else:
            ref = fs
        lib_alb = os.path.join(IMP, [a for a, c in RAIL_COND_LIBS.items() if c == cond][0], "id1067_rail_albedo.png")
        na = lum(lin(png_pixels(lib_alb)[:, :, :3].astype(np.float64)))
        Hn = na.shape[0]
        diff = np.abs(fk[rows] - ref[rows]) > 0.004
        if key == "relbaru":
            # rel baru: kepala sama dengan standar, beda hanya di badan/kaki (kecil dari atas). Cukup: ada beda.
            add("PASS" if diff.any() else "FAIL", f"Strip LOD jauh rel baru: badan/kaki rel berbeda dari strip ballast baru ({diff.mean() * 100:.1f}% piksel pita rel)")
            continue
        far = float(fk[rows][diff].mean()) if diff.any() else 0.0
        near = float(na[:int(0.125 * Hn)].mean())                          # kepala rel (R_STEEL), yang terlihat dari atas
        dd = abs(far / near - 1) if near > 0 else 1.0
        add("PASS" if dd <= 0.20 else "FAIL", f"Rel berkarat dekat vs strip LOD jauh: albedo linear {near:.3f} vs {far:.3f} (selisih {dd * 100:.0f}%, batas 20%)")

def check_kotor_far():
    """Track_BantalanKotor: bantalan di strip LOD jauh harus segelap bantalan kotor dekat (selisih <= 20%)."""
    if np is None:
        return
    fk_p = os.path.join(IMP, "ID_1067_VarLibrary", "id1067v_far_kotor_albedo.png")
    fs_p = os.path.join(IMP, "ID_1067_VarLibrary", "id1067v_far_standar_albedo.png")
    nk_p = os.path.join(IMP, "ID_1067_VarLibrary2", "id1067k_sleeper_albedo.png")
    if not all(os.path.exists(x) for x in (fk_p, fs_p, nk_p)):
        add("FAIL", "Strip LOD jauh bantalan kotor (id1067v_far_kotor_*) tidak ada")
        return
    lin = lambda a: np.where(a / 255 <= 0.04045, a / 255 / 12.92, ((a / 255 + 0.055) / 1.055) ** 2.4)
    lum = lambda a: 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    fk = lum(lin(png_pixels(fk_p)[:, :, :3].astype(np.float64)))
    fs = lum(lin(png_pixels(fs_p)[:, :, :3].astype(np.float64)))
    nk = lum(lin(png_pixels(nk_p)[:, :, :3].astype(np.float64)))
    H = fk.shape[0]
    rows = slice(int((0.5 + 0.15 / 2.4) * H), int((0.5 + 0.40 / 2.4) * H))   # tengah jalur antara rel
    sl = np.abs(fk[rows] - fs[rows]) > 0.01                                   # ballast identik: beda = piksel bantalan
    Hn = nk.shape[0]
    v0, v1 = 0.375 + 0.25 * 0.318, 0.375 + 0.25 * 0.682                       # bidang atas bantalan di R_CONC
    near = float(nk[int((1 - v1) * Hn):int((1 - v0) * Hn)].mean())
    far = float(fk[rows][sl].mean()) if sl.any() else 0.0
    d = abs(far / near - 1) if near > 0 else 1.0
    add("PASS" if d <= 0.20 else "FAIL", f"Bantalan kotor dekat vs strip LOD jauh: albedo linear {near:.3f} vs {far:.3f} (selisih {d * 100:.0f}%, batas 20%)")

def write_report(table, dt):
    order = {"BLOCK": 0, "FAIL": 1, "WARN": 2, "PASS": 3, "INFO": 4}
    cnt = {k: sum(1 for s, _ in R if s == k) for k in order}
    L = []
    L.append("LAPORAN PEMERIKSAAN - ID Track 1067 Concrete PBR")
    L.append("Dibuat: " + time.strftime("%Y-%m-%d %H:%M:%S") + f" oleh source/validate_package.py ({dt:.1f}s)")
    L.append("")
    L.append("STATUS: paket diperiksa secara LOKAL (file, config, FBX, PNG, geometri di Blender).")
    L.append("        BELUM diimpor ke Content Manager dan BELUM diuji di Surveyor/Driver, karena Trainz tidak")
    L.append("        dapat diakses dari lingkungan pembuatan ini. Tidak ada klaim bebas error Content Manager.")
    L.append("")
    L.append("Ringkasan: " + ", ".join(f"{k}={v}" for k, v in cnt.items()))
    L.append("")
    for s, m in sorted(R, key=lambda x: order[x[0]]):
        L.append(f"[{s}] {m}")
    L.append("")
    L.append("TRIANGLE PER MESH (sebelum triangulasi ekspor = jumlah segitiga di FBX)")
    L.append(f"{'mesh':36} {'tris':>7}  material  |  keterangan")
    for n, t, m, d in table:
        L.append(f"{n:36} {t:7d}  {m}  |  {d}")
    L.append("")
    L.append("TEKSTUR: paket utama 2 atlas x 3 peta 2048x2048 (rel; ballast dengan tinggi parallax di alpha normal).")
    L.append("         VarLibrary: 6 tile ballast (baru/standar/lama/tanah/lumpur/rumput) x 3 peta 2048x2048 +")
    L.append("         9 strip LOD jauh x 3 peta 2048x512 (standar/baru/lama/kotor/tanah/lumpur/rumput/relkarat/relbaru).")
    L.append("         RailLibKarat/RailLibBaru: salinan FBX rel MeshLibrary + atlas rel kondisi 3 peta 2048x2048.")
    L.append("         Mesin wesel: 1 atlas x 3 peta 1024x1024 (cat kuning, galvanis, besi cor, stang/karet/beton).")
    L.append("         VarLibrary2: atlas kayu id1067w_wood 2048x2048 (4 varian papan, serat ujung, pelat landas/tirpon) +")
    L.append("         atlas bantalan kotor id1067k_sleeper 2048x2048 (salinan atlas rel, region beton dikotori).")
    L.append("SUARA:   Mesin wesel: id1067_pm_throw.wav, mono PCM 16-bit 44,1 kHz, 4,75 s, dari bahan suara AI")
    L.append("         (source/sound_sources/pm_throw_ai_mentah.wav) yang diperpanjang agar hentakan kunci di 3,6 s; cadangan: sintesis.")
    L.append("MATERIAL: id1067_rail.m.pbrmetal (rel, lidah, check/wing rail, bantalan, penambat, strip LOD jauh ballast),")
    L.append("          id1067_ballast.m.pbrmetal (ballast). Mesh ballast LOD1/LOD2 memakai keduanya (2 draw call).")
    L.append("")
    L.append(open(os.path.join(SRC, "limitations_ID.txt"), encoding="utf-8").read() if os.path.exists(os.path.join(SRC, "limitations_ID.txt")) else "")
    with open(os.path.join(PKG, "validation_report.txt"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L[:12]))
    print(f"... {len(R)} pemeriksaan, laporan: {os.path.join(PKG, 'validation_report.txt')}")

if __name__ == "__main__":
    main()
