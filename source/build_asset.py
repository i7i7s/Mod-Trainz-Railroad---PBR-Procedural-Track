"""
build_asset.py - ID Track 1067 Concrete PBR
Paket procedural track Trainz (TRS19 ke atas, trainz-build 4.6) untuk jalan rel 1067 mm Indonesia.

Cara menjalankan ulang seluruh build (disarankan, tanpa UI):
    "C:\\Program Files (x86)\\Steam\\steamapps\\common\\Blender\\blender.exe" -b --factory-startup ^
        --python build_asset.py -- all

Tahap bisa dipilih:  -- tex_ballast tex_rail geo tex_far compose export tex_variants variants tex_pm pm pm_sound
                      tex_extra extra_geo previews previews_extra previews_tertimbun previews_pm previews_extra2 assets validate
(urutan tetap seperti di atas; 'all' = semua tahap).

Semua dimensi dalam meter. Spline Trainz mulai di origin dan berjalan ke arah -Y (lihat
HowTo/Build Procedural Track for T:ANE). Script ini hanya menulis ke folder paket:
    <paket>/source/...   (blend, data kerja, script)
    <paket>/import/...   (aset Trainz yang di-commit lewat Content Manager)
    <paket>/previews/...
Tidak ada yang ditulis ke database internal Trainz.
"""
import bpy, bmesh, math, os, sys, json, random, re, zlib, struct, time, csv, shutil
import numpy as np
from mathutils import Vector, Matrix, Euler

# ---------------------------------------------------------------------------------------------
# Lokasi
# ---------------------------------------------------------------------------------------------
try:
    _HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:  # dijalankan lewat exec() dari koneksi Blender
    _fallback = os.path.dirname(bpy.data.filepath) if getattr(bpy.data, "filepath", "") else os.path.abspath("source")
    _HERE = globals().get("ID1067_SOURCE_DIR", _fallback)
SRC = _HERE
PKG = os.path.dirname(SRC)
WORK = os.path.join(SRC, "work")
TEXSRC = os.path.join(SRC, "texture_sources")
IMPORT = os.path.join(PKG, "import")
PREV = os.path.join(PKG, "previews")
LIB = os.path.join(IMPORT, "ID_1067_MeshLibrary")
BLEND = os.path.join(SRC, "id_track_1067.blend")
for _d in (WORK, PREV, LIB):
    os.makedirs(_d, exist_ok=True)

# Gambar albedo dari pengguna. Catatan: isi dua file tertukar dengan namanya:
#   "BETON BANTALAN.JPG"  berisi baja abu-abu bergaris memanjang  -> dipakai sebagai BAJA kepala rel
#   "BAJA KEPALA REL.JPG" berisi beton/agregat berbintik           -> dipakai sebagai BETON bantalan
SRC_STEEL = os.path.join(TEXSRC, "BETON BANTALAN.JPG")
SRC_CONCRETE = os.path.join(TEXSRC, "BAJA KEPALA REL.JPG")
SRC_RUST = os.path.join(TEXSRC, "KARTAT BADAN REL.JPG")
SRC_BALLAST = os.path.join(TEXSRC, "BATU BALLAST.JPG")

# ---------------------------------------------------------------------------------------------
# Parameter proyek (ubah di sini lalu jalankan ulang)
# ---------------------------------------------------------------------------------------------
P = dict(
    GAUGE=1.067,            # jarak sisi dalam kepala rel (diukur 14 mm di bawah permukaan atas)
    RAIL_HEAD_W=0.070,      # lebar kepala rel R54 (pendekatan visual)
    RAIL_H=0.159,           # tinggi rel R54 (pendekatan visual)
    RAIL_TOP=0.300,         # tinggi permukaan atas rel di atas garis spline (sama dengan contoh resmi N3V)
    PAD_T=0.010,            # tebal rail pad karet
    SLEEPER_LEN=2.000,      # panjang bantalan beton
    # Bantalan beton N-67: brosur WIKA Beton + tabel makalah Trisakti 2018 (SEKUNDER); PM 60/2012: tinggi maks 220,
    # lebar maks 260 mm (TERVERIFIKASI). Lihat AUDIT_LANJUTAN.md bagian 2 dan 4 (batch A1).
    SLEEPER_H=0.210,        # tinggi bantalan di dudukan rel
    SLEEPER_MID_DROP=0.020, # bagian tengah lebih rendah 20 mm (tinggi tengah 0,190)
    SLEEPER_W_BOT=0.250,    # lebar bawah di dudukan rel (arah memanjang jalur)
    SLEEPER_W_BOT_MID=0.226,  # lebar bawah di tengah
    SLEEPER_W_TOP=0.150,    # lebar atas (sepanjang bantalan)
    SLEEPER_SEAT_HALF=0.42, # dudukan rel datar untuk |x| >= 0,42 (tepi dalam shoulder di 0,4335)
    SLEEPER_MID_HALF=0.22,  # tengah datar untuk |x| <= 0,22; transisi lurus di antaranya (bentuk dari gambar RSNI)
    SLEEPER_PITCH=0.600,    # jarak pusat-ke-pusat bantalan (PM 60/2012 hal. 9: 60 cm untuk semua kelas)
    SLEEPERS_PER_MESH=5,
    # Ballast profil 'normal' (dibentuk dari parameter, lihat normal_profile): PM 60 hal. 56 b = 150 cm dari sumbu
    # (bahu 50 cm), lereng tidak lebih curam dari 1:2. Crib 0,080 = kompromi Trainz agar stang mesin wesel
    # (z 0,085-0,130) tetap terlihat; PM 60 hal. 27 meminta ballast rata dengan bantalan (varian Tinggi/Tertimbun).
    CRIB_Z=0.080,           # permukaan ballast di antara bantalan (LOD0 dan strip LOD jauh)
    SHOULDER_Z=0.090,       # tinggi puncak bahu ballast
    BALLAST_SHOULDER_W=0.50,  # lebar bahu dari ujung bantalan
    BALLAST_SLOPE=2.0,      # lereng 1:2 (horizontal per vertikal)
    BALLAST_TOE_Z=-0.10,    # tinggi kaki ballast
    CHECK_GAUGE=1.033,      # PM 60/2012 3.1.2.8 b.5-b.6: jarak jarum-rel paksa R54/1067 = 1031..1043 mm; celah rel paksa 34 mm -> 1067-34
    CHECKRAIL_BODY=3.000, FLARE_L=0.250, FLARE_X=0.030,
    WINGRAIL_BODY=1.600,
    BLADE_LEN=5.000, BLADE_TAPER=2.500, BLADE_MIN_W=0.004,
    RAIL_SEG_LOD0=0.05, CHECK_SEG=0.10, BLADE_SEG=0.25, BLADE_TAPER_SEG=0.10,
    RAIL_PIECE=1.5,         # panjang mesh rel LOD0/LOD1 (mesh-length 6 / 2 / 2)
    TRACK_MESH_LEN=12.0,    # mesh-length ballast; LOD0 3 m, LOD1 6 m, LOD2 12 m
    TEX=2048,
    U_RAIL=1.5,             # meter per 1 U pada strip rel di atlas (= RAIL_PIECE agar tekstur menyambung antar potongan)
    RUNBAND_W=0.032,        # lebar jalur roda mengilap di kepala rel (penilaian visual)
    RUNBAND_FADE=0.004,     # transisi tepi jalur roda
    BALLAST_TILE=1.5,       # periode tile ballast (m)
    FAR_PERIOD=3.0, FAR_HALF=1.2,
    SEED=1067,
)
P["RAIL_OFFSET"] = P["GAUGE"] / 2 + P["RAIL_HEAD_W"] / 2          # 0.5685 (lateral-offset rel & penambat)
P["RAIL_BASE"] = P["RAIL_TOP"] - P["RAIL_H"]                      # 0.141
P["SLEEPER_TOP"] = P["RAIL_BASE"] - P["PAD_T"]                    # 0.131
P["SLEEPER_BOT"] = P["SLEEPER_TOP"] - P["SLEEPER_H"]              # -0.079
P["SLEEPER_H_MID"] = P["SLEEPER_H"] - P["SLEEPER_MID_DROP"]       # 0.190 (turunan; dipakai validator)
P["SLEEPER_SPACING"] = (P["SLEEPER_PITCH"] - P["SLEEPER_W_BOT"]) / 2  # spacing-length-before/after
P["SLEEPER_MESH_LEN"] = P["SLEEPER_PITCH"] * P["SLEEPERS_PER_MESH"]   # mesh-length sleepers & chairs

# Varian warna ballast (dipakai bake tile batu). 'standar' = paket utama.
#   value: rentang kecerahan per batu; sat: saturasi; dust: kekuatan debu kecokelatan di sisi atas batu;
#   dust_col / ground: warna debu dan tanah halus di sela batu (linear).
BALLAST_COLORS = {
    "standar": dict(label="Standar", value=(0.80, 1.18), sat=0.90, dust=0.45, dust_col=(0.30, 0.235, 0.165),
                    ground=((0.030, 0.028, 0.026), (0.07, 0.06, 0.05)), rough=(0.82, 0.12)),
    "baru": dict(label="Baru", value=(1.00, 1.40), sat=0.55, dust=0.08, dust_col=(0.42, 0.40, 0.37),
                 ground=((0.060, 0.060, 0.062), (0.12, 0.12, 0.12)), rough=(0.80, 0.12)),
    "lama": dict(label="Lama", value=(0.42, 0.70), sat=0.75, dust=0.80, dust_col=(0.11, 0.085, 0.060),
                 ground=((0.012, 0.010, 0.009), (0.035, 0.028, 0.022)), rough=(0.86, 0.10)),
}
# Varian kondisi (batch kondisi, 11 Des 2026). Lapisan tanah di bawah batu memakai foto AI (texture_sources/KONDISI_*,
# dibuat seamless pada periode tile T) dan dinaikkan ke ground_z sehingga sela batu tertimbun.
#   coat = (tebal, kekuatan): bagian bawah batu ikut berwarna tanah/lumpur; wet = pengali warna batu basah.
COND_SRC = {"tanah": "KONDISI_BALLAST_TANAH.png", "lumpur": "KONDISI_LUMPUR.png", "rumput": "KONDISI_BALLAST_RUMPUT.png"}
BALLAST_COLORS.update({
    "tanah": dict(label="Bertanah", value=(0.78, 1.12), sat=0.85, dust=0.65, dust_col=(0.16, 0.126, 0.095),
                  ground=((0.10, 0.08, 0.06), (0.17, 0.13, 0.10)), rough=(0.84, 0.10),
                  ground_src="tanah", ground_z=0.000, coat=(0.022, 0.72), ground_rough=0.95),
    "lumpur": dict(label="Berlumpur", value=(0.70, 1.02), sat=0.80, dust=0.55, dust_col=(0.175, 0.147, 0.114),
                   ground=((0.12, 0.10, 0.08), (0.18, 0.15, 0.12)), rough=(0.70, 0.12),
                   ground_src="lumpur", ground_z=0.002, coat=(0.018, 0.80), ground_rough=0.42, wet=0.82),
    "rumput": dict(label="Berumput", value=(0.80, 1.15), sat=0.88, dust=0.50, dust_col=(0.148, 0.122, 0.078),
                   ground=((0.10, 0.09, 0.06), (0.16, 0.15, 0.11)), rough=(0.84, 0.10),
                   ground_src="rumput", ground_z=-0.001, coat=(0.012, 0.50), ground_rough=0.90),
})
# Profil penampang ballast (x, z) setengah kiri, dari kaki ke tengah. 'tinggi' = ballast penuh sampai
# hampir setinggi bantalan dan tanggul ballast yang turun 0,7 m di bawah spline (turunkan terrain di sekitarnya).
BALLAST_PROFILES = {
    "normal": {0: [(-1.90, -0.12), (-1.65, -0.06), (-1.45, 0.05), (-1.35, 0.090), (-1.10, 0.085), (-1.00, 0.070), (-0.50, 0.070), (0.0, 0.070)],
               1: [(-1.90, -0.12), (-1.65, -0.06), (-1.45, 0.05), (-1.35, 0.090), (-1.20, 0.10), (0.0, 0.10)],
               2: [(-1.90, -0.12), (-1.40, 0.07), (-1.20, 0.10), (0.0, 0.10)]},
    "tinggi": {0: [(-3.05, -0.75), (-2.75, -0.62), (-2.15, -0.22), (-1.70, 0.08), (-1.55, 0.125), (-1.10, 0.125), (-1.00, 0.095), (-0.50, 0.095), (0.0, 0.095)],
               1: [(-3.05, -0.75), (-2.75, -0.62), (-2.15, -0.22), (-1.70, 0.08), (-1.55, 0.125), (-1.20, 0.115), (0.0, 0.115)],
               2: [(-3.05, -0.75), (-2.40, -0.40), (-1.55, 0.12), (-1.20, 0.115), (0.0, 0.115)]},
    # 'tertimbun': di luar rel ballast ~2 cm di atas bantalan (ujung bantalan tertutup, kaki shoulder terbenam);
    # di dalam rel ballast 0,098-0,108 m: sisi bantalan tertimbun, permukaan atasnya (0,101-0,131) masih terlihat.
    "tertimbun": {0: [(-2.05, -0.12), (-1.85, -0.05), (-1.55, 0.150), (-1.10, 0.155), (-0.80, 0.150), (-0.66, 0.125), (-0.42, 0.108), (-0.20, 0.099), (0.0, 0.098)],
                  1: [(-2.05, -0.12), (-1.85, -0.05), (-1.55, 0.150), (-1.10, 0.155), (-0.78, 0.150), (0.0, 0.125)],
                  2: [(-2.05, -0.12), (-1.55, 0.150), (-0.78, 0.150), (0.0, 0.125)]},
}
def normal_profile(lod):
    """Profil ballast 'normal' dari parameter P (setengah kiri, dari kaki ke sumbu)."""
    e = P["SLEEPER_LEN"] / 2
    cw, cz, tz = e + P["BALLAST_SHOULDER_W"], P["SHOULDER_Z"], P["BALLAST_TOE_Z"]
    toe = cw + (cz - tz) * P["BALLAST_SLOPE"]
    mid = ((cw + toe) / 2, (cz + tz) / 2)          # titik tengah lereng tepat di garis 1:2
    outer = [(-toe, tz), (-mid[0], mid[1]), (-cw, cz)]
    if lod == 0:
        return outer + [(-(e + 0.10), cz - 0.005), (-e, P["CRIB_Z"]), (-0.50, P["CRIB_Z"]), (0.0, P["CRIB_Z"])]
    if lod == 1:
        return outer + [(-(e + 0.20), 0.10), (0.0, 0.10)]
    return [(-toe, tz), (-cw, cz - 0.02), (-(e + 0.20), 0.10), (0.0, 0.10)]

BALLAST_PROFILES["normal"] = {l: normal_profile(l) for l in (0, 1, 2)}
# lebar setengah strip LOD jauh per profil (tertimbun: hanya di antara rel, sisi luar memakai tekstur batu)
PROFILE_FAR_HALF = {"tertimbun": 0.78}
# Aset varian track (folder, warna, profil, username). Standar+normal = ID_1067_Track yang sudah ada.
TRACK_VARIANTS = [
    ("ID_1067_Track_Baru", "baru", "normal", "ID Track 1067 Concrete PBR - Ballast Baru"),
    ("ID_1067_Track_Lama", "lama", "normal", "ID Track 1067 Concrete PBR - Ballast Lama"),
    ("ID_1067_Track_Tinggi", "standar", "tinggi", "ID Track 1067 Concrete PBR - Ballast Tinggi"),
    ("ID_1067_Track_TinggiBaru", "baru", "tinggi", "ID Track 1067 Concrete PBR - Ballast Tinggi Baru"),
    ("ID_1067_Track_TinggiLama", "lama", "tinggi", "ID Track 1067 Concrete PBR - Ballast Tinggi Lama"),
    ("ID_1067_Track_Tertimbun", "standar", "tertimbun", "ID Track 1067 Concrete PBR - Bantalan Tertimbun"),
    ("ID_1067_Track_TertimbunBaru", "baru", "tertimbun", "ID Track 1067 Concrete PBR - Bantalan Tertimbun Baru"),
    ("ID_1067_Track_TertimbunLama", "lama", "tertimbun", "ID Track 1067 Concrete PBR - Bantalan Tertimbun Lama"),
]
VARLIB = os.path.join(IMPORT, "ID_1067_VarLibrary")

# Region atlas rel (V bawah..atas). Semua batas jatuh tepat di piksel kelipatan 256.
R_STEEL = (0.875, 1.000)
R_RUST = (0.625, 0.875)
R_CONC = (0.375, 0.625)
R_FAST = (0.250, 0.375)
R_FAR = (0.000, 0.250)
INSET = 4.0 / 2048.0

MAT_RAIL = "id1067_rail.m.pbrmetal"
MAT_BALLAST = "id1067_ballast.m.pbrmetal"
TEXNAMES = {
    "rail_albedo": "id1067_rail_albedo.png", "rail_normal": "id1067_rail_normal.png",
    "rail_param": "id1067_rail_parameters.png",
    "ballast_albedo": "id1067_ballast_albedo.png", "ballast_normal": "id1067_ballast_normal.png",
    "ballast_param": "id1067_ballast_parameters.png",
}

LOG = []
def log(*a):
    s = " ".join(str(x) for x in a)
    LOG.append(s)
    print("[ID1067]", s, flush=True)

# ---------------------------------------------------------------------------------------------
# Utilitas umum
# ---------------------------------------------------------------------------------------------
def scene():
    return bpy.context.scene

def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent or scene().collection).children.link(c)
    c.hide_render = False
    c.hide_viewport = False
    # status sembunyi di view layer (mis. dari outliner) ikut tersimpan di .blend dan membuat bake gagal
    def _show(lc):
        for ch in lc.children:
            if ch.collection == c:
                ch.exclude = False
                ch.hide_viewport = False
            _show(ch)
    _show(bpy.context.view_layer.layer_collection)
    return c

def isolate(name):
    """Hanya koleksi 'name' yang ikut render/bake (AO menghitung seluruh scene)."""
    for c in bpy.data.collections:
        c.hide_render = (c.name != name)

def bake_target_flags(ob):
    """Bidang target bake tidak boleh menghalangi sinar AO dari sumber high-poly."""
    for p in ("visible_camera", "visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
        setattr(ob, p, False)

def clear_collection(name):
    c = bpy.data.collections.get(name)
    if c:
        for o in list(c.all_objects):
            bpy.data.objects.remove(o, do_unlink=True)
        for ch in list(c.children):
            clear_collection(ch.name)
            bpy.data.collections.remove(ch)

def purge():
    for blocks in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.node_groups, bpy.data.actions, bpy.data.curves, bpy.data.cameras, bpy.data.lights):
        for b in list(blocks):
            if b.users == 0:
                blocks.remove(b)

def setup_gpu():
    sc = scene()
    sc.render.engine = "CYCLES"
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences
        for t in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
            try:
                pr.compute_device_type = t
                pr.get_devices()
                gpus = [d for d in pr.devices if d.type == t]
                if gpus:
                    for d in pr.devices:
                        d.use = (d.type == t)
                    sc.cycles.device = "GPU"
                    log("Cycles device:", t, [d.name for d in gpus])
                    return
            except Exception:
                continue
    except Exception as e:
        log("GPU setup gagal:", e)
    sc.cycles.device = "CPU"
    log("Cycles device: CPU")

def to_srgb(lin):
    lin = np.clip(lin, 0.0, 1.0)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1.0 / 2.4) - 0.055)

def write_png(path, arr):
    """arr: uint8 (H, W, C) baris atas-ke-bawah. Penulis PNG sendiri: kanal disimpan apa adanya
    (tanpa premultiply alpha), sehingga RGB tetap utuh walau alpha (metallic) = 0."""
    h, w, c = arr.shape
    ct = {1: 0, 3: 2, 4: 6}[c]
    # zlib level 9, dan filter PNG dipilih per gambar: tanpa filter (0) atau "Up" (2), mana yang lebih kecil.
    # "Up" memangkas peta albedo/normal 10-38%, tetapi memperbesar peta parameters; piksel selalu identik.
    rows = np.ascontiguousarray(arr).reshape(h, w * c)
    up = rows.copy()
    up[1:] = rows[1:] - rows[:-1]   # uint8: selisih modulo 256 (baris pertama: atasnya dianggap 0)
    comp = min((zlib.compress(np.concatenate([np.full((h, 1), ft, np.uint8), d], axis=1).tobytes(), 9)
                for ft, d in ((0, rows), (2, up))), key=len)
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, ct, 0, 0, 0)) + \
        chunk(b"IDAT", comp) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(data)

def read_png(path):
    """Pembaca PNG minimal (8-bit, non-interlaced, semua filter) untuk validasi."""
    with open(path, "rb") as f:
        b = f.read()
    assert b[:8] == b"\x89PNG\r\n\x1a\n"
    pos, idat, hdr = 8, b"", None
    while pos < len(b):
        ln = struct.unpack(">I", b[pos:pos + 4])[0]
        t = b[pos + 4:pos + 8]
        d = b[pos + 8:pos + 8 + ln]
        if t == b"IHDR":
            hdr = struct.unpack(">IIBBBBB", d)
        elif t == b"IDAT":
            idat += d
        pos += 12 + ln
    w, h, bd, ct = hdr[0], hdr[1], hdr[2], hdr[3]
    c = {0: 1, 2: 3, 4: 2, 6: 4}[ct]
    raw = np.frombuffer(zlib.decompress(idat), np.uint8).reshape(h, w * c + 1)
    out = np.zeros((h, w * c), np.int32)
    prev = np.zeros(w * c, np.int32)
    for y in range(h):
        ft, line = raw[y, 0], raw[y, 1:].astype(np.int32)
        if ft == 0:
            cur = line
        elif ft == 2:
            cur = (line + prev) & 255
        else:  # filter lain diproses per piksel
            cur = np.zeros_like(line)
            for x in range(len(line)):
                a = cur[x - c] if x >= c else 0
                up = prev[x]
                cc = prev[x - c] if x >= c else 0
                if ft == 1:
                    v = a
                elif ft == 3:
                    v = (a + up) // 2
                else:
                    pa, pb, pc = abs(up - cc), abs(a - cc), abs(a + up - 2 * cc)
                    v = a if (pa <= pb and pa <= pc) else (up if pb <= pc else cc)
                cur[x] = (line[x] + v) & 255
        out[y] = cur
        prev = cur
    return {"w": w, "h": h, "bitdepth": bd, "colortype": ct, "channels": c, "data": out.reshape(h, w, c).astype(np.uint8)}

def img_new(name, size, color=(0, 0, 0, 1), float_buf=True, noncolor=True, height=None):
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    im = bpy.data.images.new(name, size, height or size, alpha=True, float_buffer=float_buf)
    if noncolor:
        im.colorspace_settings.name = "Non-Color"
    im.generated_color = color
    return im

def img_to_np(im):
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(im.size[1], im.size[0], 4)  # baris bawah dulu (konvensi Blender)

def np_to_img(name, arr):
    h, w = arr.shape[:2]
    im = img_new(name, w)
    full = np.ones((h, w, 4), np.float32)
    full[..., :arr.shape[2]] = arr
    im.pixels.foreach_set(full.ravel())
    return im

def load_src(path, name):
    im = bpy.data.images.get(name)
    if im is None:
        im = bpy.data.images.load(path, check_existing=False)
        im.name = name
    im.colorspace_settings.name = "sRGB"
    return im

# ---------------------------------------------------------------------------------------------
# Pembantu node shader
# ---------------------------------------------------------------------------------------------
class NB:
    def __init__(self, mat):
        mat.use_nodes = True
        self.mat = mat
        self.nt = mat.node_tree
        self.nt.nodes.clear()
        self.out = self.n("ShaderNodeOutputMaterial")
        self.passes = {}

    def n(self, t, **kw):
        node = self.nt.nodes.new(t)
        for k, v in kw.items():
            setattr(node, k, v)
        return node

    def L(self, a, b):
        self.nt.links.new(a, b)

    def _in(self, sock, val):
        if isinstance(val, (int, float)):
            if sock.type == "RGBA":
                sock.default_value = (val, val, val, 1.0)
            elif sock.type == "VECTOR":
                sock.default_value = (val, val, val)
            else:
                sock.default_value = val
        elif isinstance(val, (tuple, list)):
            sock.default_value = val
        else:
            self.L(val, sock)

    def m(self, op, a, b=None, clamp=False):
        node = self.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        self._in(node.inputs[0], a)
        if b is not None:
            self._in(node.inputs[1], b)
        return node.outputs[0]

    def lerp(self, f, a, b):  # float lerp a->b
        return self.m("ADD", a if not isinstance(a, (int, float)) else self.val(a), self.m("MULTIPLY", self.m("SUBTRACT", b, a), f))

    def val(self, v):
        node = self.n("ShaderNodeValue")
        node.outputs[0].default_value = v
        return node.outputs[0]

    def rgb(self, c):
        node = self.n("ShaderNodeRGB")
        node.outputs[0].default_value = (c[0], c[1], c[2], 1)
        return node.outputs[0]

    def mix(self, f, a, b, blend="MIX"):
        node = self.n("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        s = {x.identifier: x for x in node.inputs}
        self._in(s["Factor_Float"], f)
        self._in(s["A_Color"], a)
        self._in(s["B_Color"], b)
        return [o for o in node.outputs if o.identifier == "Result_Color"][0]

    def cmul(self, a, b):
        return self.mix(1.0, a, b, "MULTIPLY")

    def xyz(self, x, y, z):
        node = self.n("ShaderNodeCombineXYZ")
        self._in(node.inputs[0], x); self._in(node.inputs[1], y); self._in(node.inputs[2], z)
        return node.outputs[0]

    def sep(self, v):
        node = self.n("ShaderNodeSeparateXYZ")
        self.L(v, node.inputs[0])
        return node.outputs[0], node.outputs[1], node.outputs[2]

    def coords(self, kind="Object"):
        node = self.n("ShaderNodeTexCoord")
        return node.outputs[kind]

    def tex(self, image, vec, interp="Cubic"):
        node = self.n("ShaderNodeTexImage", image=image, interpolation=interp, extension="REPEAT")
        self.L(vec, node.inputs["Vector"])
        return node.outputs["Color"]

    def noise(self, vec, scale=1.0, detail=4.0, rough=0.5, out="Fac"):
        node = self.n("ShaderNodeTexNoise")
        node.noise_dimensions = "3D"
        self.L(vec, node.inputs["Vector"])
        node.inputs["Scale"].default_value = scale
        node.inputs["Detail"].default_value = detail
        node.inputs["Roughness"].default_value = rough
        return node.outputs[out]

    def voronoi(self, vec, scale=1.0, out="Distance"):
        node = self.n("ShaderNodeTexVoronoi")
        self.L(vec, node.inputs["Vector"])
        node.inputs["Scale"].default_value = scale
        return node.outputs[out]

    def smooth(self, v, a, b):  # smoothstep 0..1
        node = self.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", clamp=True)
        self._in(node.inputs["Value"], v)
        node.inputs["From Min"].default_value = a
        node.inputs["From Max"].default_value = b
        return node.outputs["Result"]

    def remap(self, v, a, b, c, d):
        node = self.n("ShaderNodeMapRange", clamp=True)
        self._in(node.inputs["Value"], v)
        node.inputs["From Min"].default_value = a
        node.inputs["From Max"].default_value = b
        node.inputs["To Min"].default_value = c
        node.inputs["To Max"].default_value = d
        return node.outputs["Result"]

    def lum(self, col):
        node = self.n("ShaderNodeRGBToBW")
        self.L(col, node.inputs[0])
        return node.outputs[0]

    def periodic_u(self, u, v, along_per_m, across_per_m, u_len_m, v_len_m):
        """Koordinat 3D yang periodik di U (U 0..1 <-> u_len_m meter) agar noise tile tanpa sambungan."""
        R = along_per_m * u_len_m / (2 * math.pi)
        ang = self.m("MULTIPLY", u, 2 * math.pi)
        x = self.m("MULTIPLY", self.m("COSINE", ang), R)
        y = self.m("MULTIPLY", self.m("SINE", ang), R)
        z = self.m("MULTIPLY", v, across_per_m * v_len_m)
        return self.xyz(x, y, z)

    def img_seamless_u(self, image, u, v, su, sv, swap=False):
        """Sampel gambar dengan cross-fade setengah periode di U -> strip mulus saat U membungkus."""
        ua = self.m("MULTIPLY", u, su)
        ub = self.m("MULTIPLY", self.m("FRACT", self.m("ADD", u, 0.5)), su)
        vv = self.m("MULTIPLY", v, sv)
        va = self.xyz(vv, ua, 0.0) if swap else self.xyz(ua, vv, 0.0)
        vb = self.xyz(self.m("ADD", vv, 0.37), ub, 0.0) if swap else self.xyz(ub, self.m("ADD", vv, 0.37), 0.0)
        ca, cb = self.tex(image, va), self.tex(image, vb)
        w = self.smooth(self.m("ABSOLUTE", self.m("SUBTRACT", u, 0.5)), 0.28, 0.48)
        return self.mix(w, ca, cb)

    def img_seamless_2d(self, image, um, vm, size):
        """Sampel gambar non-seamless dengan cross-fade di dekat tepi tile (kedua arah)."""
        px = self.m("DIVIDE", um, size)
        py = self.m("DIVIDE", vm, size)
        ca = self.tex(image, self.xyz(px, py, 0.0))
        cb = self.tex(image, self.xyz(self.m("ADD", px, 0.5), self.m("ADD", py, 0.5), 0.0))
        fx, fy = self.m("FRACT", px), self.m("FRACT", py)
        d = self.m("MINIMUM", self.m("MINIMUM", fx, self.m("SUBTRACT", 1.0, fx)), self.m("MINIMUM", fy, self.m("SUBTRACT", 1.0, fy)))
        w = self.m("SUBTRACT", 1.0, self.smooth(d, 0.0, 0.14))
        return self.mix(w, ca, cb)

    # ---- pass switching: emission untuk data, principled untuk normal/AO
    def setup_passes(self, albedo, rough, metal, height=None, normal=None, extra=None):
        self.em = self.n("ShaderNodeEmission")
        self.bsdf = self.n("ShaderNodeBsdfPrincipled")
        self._in(self.bsdf.inputs["Base Color"], albedo)
        self._in(self.bsdf.inputs["Roughness"], rough)
        self._in(self.bsdf.inputs["Metallic"], metal)
        if normal is not None:
            self.L(normal, self.bsdf.inputs["Normal"])
        self.passes = {"albedo": albedo, "rough": rough, "metal": metal}
        if height is not None:
            self.passes["height"] = height
        if extra:
            self.passes.update(extra)
        self.mat["nb_ok"] = 1

    def set_pass(self, name):
        for l in list(self.out.inputs["Surface"].links):
            self.nt.links.remove(l)
        if name in ("normal", "ao", "shade"):
            self.L(self.bsdf.outputs[0], self.out.inputs["Surface"])
        else:
            src = self.passes.get(name, 0.0)
            for l in list(self.em.inputs["Color"].links):
                self.nt.links.remove(l)
            if isinstance(src, (int, float)):
                self.em.inputs["Color"].default_value = (src, src, src, 1)
            else:
                self.L(src, self.em.inputs["Color"])
            self.L(self.em.outputs[0], self.out.inputs["Surface"])

    def target_image(self, image):
        node = self.n("ShaderNodeTexImage", image=image)
        self.nt.nodes.active = node
        return node

NBS = {}  # nama material -> NB

def new_mat(name):
    m = bpy.data.materials.get(name)
    if m:
        bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    nb = NB(m)
    NBS[name] = nb
    return m, nb

def set_target(mats, image):
    for m in mats:
        nb = NBS[m.name]
        node = nb.nt.nodes.get("BAKE_TARGET")
        if node is None:
            node = nb.n("ShaderNodeTexImage")
            node.name = "BAKE_TARGET"
        node.image = image
        nb.nt.nodes.active = node

def bake(pass_type, targets, sources=(), image=None, samples=8, margin=0, extrusion=0.0, maxdist=0.0, clear=False):
    sc = scene()
    sc.cycles.samples = samples
    sc.render.bake.margin = margin
    sc.render.bake.margin_type = "EXTEND"
    mats = set()
    for o in targets:
        for s in o.material_slots:
            if s.material:
                mats.add(s.material)
    if image is not None:
        set_target(list(mats), image)
    bpy.ops.object.select_all(action="DESELECT")
    for o in list(sources) + list(targets):
        o.hide_render = False
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = targets[0]
    t0 = time.time()
    bpy.ops.object.bake(type=pass_type, use_selected_to_active=bool(sources), cage_extrusion=extrusion,
                        max_ray_distance=maxdist, margin=margin, use_clear=clear, normal_space="TANGENT",
                        target="IMAGE_TEXTURES", save_mode="INTERNAL")
    log(f"bake {pass_type} {[o.name for o in targets]} <- {len(sources)} sumber: {time.time() - t0:.1f}s")

# ---------------------------------------------------------------------------------------------
# Pembangun mesh
# ---------------------------------------------------------------------------------------------
class MB:
    """Kumpulan vertex/face dengan UV per-loop dan indeks material."""
    def __init__(self):
        self.v, self.f, self.uv, self.mi = [], [], [], []

    def vert(self, p):
        self.v.append((float(p[0]), float(p[1]), float(p[2])))
        return len(self.v) - 1

    def face(self, idx, uvs, mat=0):
        self.f.append(tuple(idx)); self.uv.append([tuple(u) for u in uvs]); self.mi.append(mat)

    def poly(self, pts, uvs, mat=0):
        self.face([self.vert(p) for p in pts], uvs, mat)

    def extend(self, other, offset=(0, 0, 0)):
        base = len(self.v)
        self.v += [(a + offset[0], b + offset[1], c + offset[2]) for a, b, c in other.v]
        self.f += [tuple(i + base for i in f) for f in other.f]
        self.uv += other.uv
        self.mi += other.mi

    def build(self, name, mats, collection, smooth_angle=35.0, merge=True):
        me = bpy.data.meshes.get(name)
        if me:
            bpy.data.meshes.remove(me)
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        uvl = me.uv_layers.new(name="UVMap")
        for poly in me.polygons:
            for k, li in enumerate(poly.loop_indices):
                uvl.data[li].uv = self.uv[poly.index][k]
        me.polygons.foreach_set("material_index", self.mi)
        for m in mats:
            me.materials.append(m)
        if merge:
            bm = bmesh.new(); bm.from_mesh(me)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            bm.to_mesh(me); bm.free()
        me.validate(clean_customdata=False)
        # halus + sharp edge berdasarkan sudut (Blender 4.1+ tidak lagi punya auto smooth)
        bm = bmesh.new(); bm.from_mesh(me)
        lim = math.radians(smooth_angle)
        for fc in bm.faces:
            fc.smooth = True
        for e in bm.edges:
            if len(e.link_faces) == 2:
                e.smooth = e.calc_face_angle(0.0) < lim
            else:
                e.smooth = False
        bm.to_mesh(me); bm.free()
        me.update()
        ob = bpy.data.objects.get(name)
        if ob:
            bpy.data.objects.remove(ob, do_unlink=True)
        ob = bpy.data.objects.new(name, me)
        collection.objects.link(ob)
        return ob

def orient_outward(mb, start, center):
    """Balik face (mulai indeks 'start') yang normalnya menghadap ke 'center'."""
    for i in range(start, len(mb.f)):
        pts = [Vector(mb.v[j]) for j in mb.f[i]]
        n = Vector((0, 0, 0))
        for k in range(len(pts)):
            a, b = pts[k], pts[(k + 1) % len(pts)]
            n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
        c = sum(pts, Vector()) / len(pts)
        ctr = Vector(center(c)) if callable(center) else Vector(center)
        if n.dot(c - ctr) < 0:
            mb.f[i] = tuple(reversed(mb.f[i]))
            mb.uv[i] = list(reversed(mb.uv[i]))

def region_uv(rect_u, rect_v, s, t):
    """s,t 0..1 di dalam region -> UV atlas dengan inset agar tidak bocor ke region sebelah."""
    u0, u1 = rect_u; v0, v1 = rect_v
    return (u0 + INSET + (u1 - u0 - 2 * INSET) * s, v0 + INSET + (v1 - v0 - 2 * INSET) * t)

def box_uv(p, n, rect_u, rect_v, size_u, size_v, ofs=(0, 0, 0)):
    """Proyeksi kotak ke sebuah region (dipakai untuk beton/penambat yang teksturnya seragam)."""
    x, y, z = p[0] - ofs[0], p[1] - ofs[1], p[2] - ofs[2]
    ax = max(range(3), key=lambda i: abs(n[i]))
    if ax == 2:
        a, b = x, y
    elif ax == 1:
        a, b = x, z
    else:
        a, b = y, z
    s = min(max(a / size_u + 0.5, 0.0), 1.0)
    t = min(max(b / size_v + 0.5, 0.0), 1.0)
    return region_uv(rect_u, rect_v, s, t)

def add_box(mb, x0, x1, y0, y1, z0, z1, uvfn, mat=0, bottom=False):
    c = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    faces = [((4, 5, 6, 7), (0, 0, 1)), ((0, 1, 5, 4), (0, -1, 0)), ((1, 2, 6, 5), (1, 0, 0)),
             ((2, 3, 7, 6), (0, 1, 0)), ((3, 0, 4, 7), (-1, 0, 0))]
    if bottom:
        faces.append(((3, 2, 1, 0), (0, 0, -1)))
    start = len(mb.f)
    for idx, n in faces:
        pts = [c[i] for i in idx]
        mb.poly(pts, [uvfn(p, n) for p in pts], mat)
    orient_outward(mb, start, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))

# ---------------- Profil rel R54 (pendekatan visual) ----------------
# setengah profil, dari puncak tengah ke tepi kaki bawah: (x, z) relatif dasar rel
HALF_LOD0 = [(0.0, 0.159), (0.018, 0.1585), (0.028, 0.1565), (0.033, 0.152), (0.035, 0.145), (0.035, 0.125),
             (0.033, 0.122), (0.016, 0.116), (0.008, 0.100), (0.008, 0.045), (0.020, 0.026), (0.045, 0.019),
             (0.070, 0.011), (0.070, 0.000)]
HALF_LOD1 = [(0.0, 0.159), (0.030, 0.156), (0.035, 0.145), (0.035, 0.124), (0.009, 0.108), (0.009, 0.040),
             (0.030, 0.022), (0.070, 0.011), (0.070, 0.000)]
HALF_LOD2 = [(0.0, 0.159), (0.035, 0.152), (0.035, 0.122), (0.060, 0.000)]
STEEL_Z = 0.140  # segmen dengan titik tengah di atas tinggi ini = baja kepala (strip mengilap)
# Warna rel (A2, AUDIT_LANJUTAN.md): jalur roda sRGB 185-198 logam; tepi kepala oksida non-logam; badan karat
# cokelat tua sRGB (84-90, 62-67, 54-58). Nilai dikalibrasi dengan mengukur atlas hasil tex_rail + compose.
STEEL_GAIN = (2.10, 2.10, 2.13)
STEEL_POL_MIX = 0.45
STEEL_POL = (0.64, 0.65, 0.67)
RUST_SAT, RUST_VAL = 0.75, 0.63

def steel_arc(half):
    """Panjang busur kepala baja (kedua sisi) pada profil setengah: segmen dengan z tengah >= STEEL_Z."""
    full = full_profile(half)
    return sum(math.hypot(x1 - x0, z1 - z0) for (x0, z0), (x1, z1) in zip(full, full[1:]) if (z0 + z1) / 2 >= STEEL_Z)

def full_profile(half):
    left = [(-x, z) for (x, z) in reversed(half[1:])]
    return left + [half[0]] + half[1:]

def profile_vmap(prof):
    """Peta V atlas untuk setiap segmen profil. Kepala atas -> strip baja; sisanya -> strip karat
    (busur kiri di setengah bawah strip karat, busur kanan di setengah atas)."""
    n = len(prof)
    segs = []
    for j in range(n - 1):
        (x0, z0), (x1, z1) = prof[j], prof[j + 1]
        segs.append(((z0 + z1) / 2 >= STEEL_Z, math.hypot(x1 - x0, z1 - z0)))
    first_steel = min(j for j, s in enumerate(segs) if s[0])
    last_steel = max(j for j, s in enumerate(segs) if s[0])
    groups = [range(0, first_steel), range(first_steel, last_steel + 1), range(last_steel + 1, n - 1)]
    rects = [(R_RUST[0], (R_RUST[0] + R_RUST[1]) / 2), R_STEEL, ((R_RUST[0] + R_RUST[1]) / 2, R_RUST[1])]
    vm = {}
    for g, (va, vb) in zip(groups, rects):
        total = sum(segs[j][1] for j in g) or 1.0
        acc = 0.0
        for j in g:
            t0 = acc / total; acc += segs[j][1]; t1 = acc / total
            pad = INSET
            vm[j] = (va + pad + (vb - va - 2 * pad) * t0, va + pad + (vb - va - 2 * pad) * t1)
    return vm

def sweep_profile(mb, prof_fn, stations, mat=0, u_len=None, z0=0.0, x_ofs_fn=None):
    """Sapu profil sepanjang stasiun Y (0 -> negatif). prof_fn(y) -> list (x,z) panjang tetap."""
    u_len = u_len or P["U_RAIL"]
    base_prof = prof_fn(stations[0])
    vm = profile_vmap(base_prof)
    grid = []
    for y in stations:
        xo = x_ofs_fn(y) if x_ofs_fn else 0.0
        grid.append([mb.vert((x + xo, y, z + z0)) for (x, z) in prof_fn(y)])
    n = len(base_prof)
    for i in range(len(stations) - 1):
        ua, ub = -stations[i] / u_len, -stations[i + 1] / u_len
        for j in range(n - 1):
            a, b = grid[i][j], grid[i][j + 1]
            c, d = grid[i + 1][j + 1], grid[i + 1][j]
            va, vb = vm[j]
            mb.face((a, d, c, b), [(ua, va), (ub, va), (ub, vb), (ua, vb)], mat)

def stations_uniform(length, step):
    n = max(1, int(round(length / step)))
    return [-length * i / n for i in range(n + 1)]

# ---------------- Komponen ----------------
def build_rail(lod):
    mb = MB()
    if lod == 0:
        prof, st = full_profile(HALF_LOD0), stations_uniform(P["RAIL_PIECE"], P["RAIL_SEG_LOD0"])
    elif lod == 1:
        prof, st = full_profile(HALF_LOD1), stations_uniform(P["RAIL_PIECE"], 0.5)
    else:
        prof, st = full_profile(HALF_LOD2), stations_uniform(P["RAIL_PIECE"] * 2, 1.5)
    sweep_profile(mb, lambda y: prof, st, z0=P["RAIL_BASE"])
    return mb

def build_checkrail(side):
    """Body 0..-BODY dengan segmen 10 cm, flare di kedua ujung. Kiri flare ke +X, kanan ke -X (contoh resmi)."""
    mb = MB()
    prof = full_profile(HALF_LOD0)
    B, FL, FX = P["CHECKRAIL_BODY"], P["FLARE_L"], P["FLARE_X"]
    sgn = 1.0 if side == "left" else -1.0
    st = [FL - FL * i / 5 for i in range(5)] + stations_uniform(B, P["CHECK_SEG"]) + [-B - FL * (i + 1) / 5 for i in range(5)]
    def xo(y):
        if y > 0:
            return sgn * FX * (y / FL)
        if y < -B:
            return sgn * FX * ((-B - y) / FL)
        return 0.0
    sweep_profile(mb, lambda y: prof, st, z0=P["RAIL_BASE"], x_ofs_fn=xo)
    return mb

def build_wingrail(side):
    """Body 0..-BODY (10 cm), flare hanya di ujung +Y. Kiri flare ke -X, kanan ke +X (contoh resmi)."""
    mb = MB()
    prof = full_profile(HALF_LOD0)
    B, FL, FX = P["WINGRAIL_BODY"], P["FLARE_L"], P["FLARE_X"]
    sgn = -1.0 if side == "left" else 1.0
    st = [FL - FL * i / 5 for i in range(5)] + stations_uniform(B, P["CHECK_SEG"])
    sweep_profile(mb, lambda y: prof, st, z0=P["RAIL_BASE"], x_ofs_fn=lambda y: sgn * FX * (y / FL) if y > 0 else 0.0)
    return mb

def build_blade(side):
    """Lidah wesel lurus dari origin (tumit) ke -Y. Bagian runcing 50% panjang, sisi yang diketam
    menghadap rel lantak (kiri: sisi -X, kanan: sisi +X), tepi tanpa chamfer."""
    mb = MB()
    prof = full_profile(HALF_LOD0)
    Lb, T, w, sw = P["BLADE_LEN"], P["BLADE_TAPER"], P["RAIL_HEAD_W"], P["BLADE_MIN_W"]
    ts = -(Lb - T)
    st = stations_uniform(Lb - T, P["BLADE_SEG"]) + [ts - T * i / int(T / P["BLADE_TAPER_SEG"]) for i in range(1, int(T / P["BLADE_TAPER_SEG"]) + 1)]
    def cut(y):  # batas ketam (untuk sisi kiri; dicerminkan untuk kanan)
        if y > ts + 0.3:
            return -1.0
        if y > ts:
            return -0.070 + (0.070 - w / 2) * ((ts + 0.3 - y) / 0.3)
        t = (ts - y) / T
        return -w / 2 + (w - sw) * t
    def pf(y):
        c = cut(y)
        if side == "left":
            return [(max(x, c), z) for (x, z) in prof]
        return [(min(x, -c), z) for (x, z) in prof]
    sweep_profile(mb, pf, st, z0=P["RAIL_BASE"])
    return mb

def conc_uv_at(yc):
    return lambda p, n: box_uv(p, n, (0.0, 1.0), R_CONC, 2.2, 0.55, ofs=(0.0, yc, P["SLEEPER_TOP"] - 0.1))

def build_sleeper_profiled(mb, yc):
    """Bantalan beton monoblok N-67: trapesium, tengah lebih rendah dan lebih sempit di bawah, chamfer tepi atas.
    Bawah tidak dibuat. Transisi lurus antara zona tengah (|x| <= MID_HALF) dan dudukan (|x| >= SEAT_HALF)."""
    L, Wt = P["SLEEPER_LEN"], P["SLEEPER_W_TOP"]
    zb, zt_end = P["SLEEPER_BOT"], P["SLEEPER_TOP"]
    zt_mid = zt_end - P["SLEEPER_MID_DROP"]
    a, b = P["SLEEPER_MID_HALF"], P["SLEEPER_SEAT_HALF"]
    xs = [-L / 2, -0.82, -b, -a, a, b, 0.82, L / 2]
    def tmix(x):  # 0 = zona tengah, 1 = zona dudukan
        ax = abs(x)
        return 1.0 if ax >= b else (0.0 if ax <= a else (ax - a) / (b - a))
    def ztop(x):
        return zt_mid + (zt_end - zt_mid) * tmix(x)
    def wbot(x):
        return P["SLEEPER_W_BOT_MID"] + (P["SLEEPER_W_BOT"] - P["SLEEPER_W_BOT_MID"]) * tmix(x)
    ch = 0.012
    def cs(x):  # titik (y,z) dari sisi +Y ke sisi -Y lewat atas
        zt, Wb = ztop(x), wbot(x)
        return [(yc + Wb / 2, zb), (yc + Wt / 2, zt - ch), (yc + Wt / 2 - ch, zt), (yc - Wt / 2 + ch, zt), (yc - Wt / 2, zt - ch), (yc - Wb / 2, zb)]
    rows = [[mb.vert((x, y, z)) for (y, z) in cs(x)] for x in xs]
    conc_uv = conc_uv_at(yc)
    start = len(mb.f)
    for i in range(len(xs) - 1):
        for j in range(5):
            idx = (rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j])
            pts = [mb.v[k] for k in idx]
            nrm = (0, 0, 1) if j == 2 else ((0, 1, 0) if j < 2 else (0, -1, 0))
            mb.face(idx, [conc_uv(p, nrm) for p in pts])
    for x, row in ((xs[0], rows[0]), (xs[-1], rows[-1])):
        pts = [mb.v[k] for k in row]
        mb.face(row, [conc_uv(p, (1, 0, 0)) for p in pts])
    # titik acuan mengikuti c.x: sisi bawah kini menyempit ke arah tengah, jadi normal sisi punya komponen X
    orient_outward(mb, start, lambda c: (c.x if abs(c.x) < L / 2 - 1e-4 else c.x * 0.5, yc, zb + 0.08))

def build_sleeper_box(mb, yc, top_only=False, x_half=None, bearer=False):
    L = x_half * 2 if x_half else P["SLEEPER_LEN"]
    W = P["SLEEPER_W_BOT"] if bearer else (P["SLEEPER_W_BOT"] + P["SLEEPER_W_TOP"]) / 2
    zt = P["SLEEPER_TOP"]
    conc_uv = conc_uv_at(yc)
    if top_only:
        pts = [(-L / 2, yc + W / 2, zt), (L / 2, yc + W / 2, zt), (L / 2, yc - W / 2, zt), (-L / 2, yc - W / 2, zt)]
        mb.poly(pts, [conc_uv(p, (0, 0, 1)) for p in pts])
        orient_outward(mb, len(mb.f) - 1, (0, yc, zt - 1))
        return
    add_box(mb, -L / 2, L / 2, yc - W / 2, yc + W / 2, P["SLEEPER_BOT"], zt, conc_uv)

def build_sleepers(lod):
    mb = MB()
    n, Wb = P["SLEEPERS_PER_MESH"], P["SLEEPER_W_BOT"]
    for i in range(n):
        yc = -(Wb / 2 + i * P["SLEEPER_PITCH"])  # sleeper pertama mulai tepat di origin (gbr. resmi fig.b)
        if lod == 0:
            build_sleeper_profiled(mb, yc)
        else:
            build_sleeper_box(mb, yc, top_only=(lod == 2))
    return mb

def build_sleeper_single():
    """Bearer seragam (tanpa penipisan tengah) karena Trainz meregangkannya ke arah X di area wesel."""
    mb = MB()
    yc = -P["SLEEPER_W_BOT"] / 2
    L, W, zb, zt, ch = P["SLEEPER_LEN"], P["SLEEPER_W_BOT"], P["SLEEPER_BOT"], P["SLEEPER_TOP"], 0.012
    xs = [-L / 2, -L / 4, 0.0, L / 4, L / 2]
    cs = [(yc + W / 2, zb), (yc + W / 2, zt - ch), (yc + W / 2 - ch, zt), (yc - W / 2 + ch, zt), (yc - W / 2, zt - ch), (yc - W / 2, zb)]
    rows = [[mb.vert((x, y, z)) for (y, z) in cs] for x in xs]
    conc_uv = conc_uv_at(yc)
    start = len(mb.f)
    for i in range(len(xs) - 1):
        for j in range(5):
            idx = (rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j])
            nrm = (0, 0, 1) if j == 2 else ((0, 1, 0) if j < 2 else (0, -1, 0))
            mb.face(idx, [conc_uv(mb.v[k], nrm) for k in idx])
    for row in (rows[0], rows[-1]):
        mb.face(row, [conc_uv(mb.v[k], (1, 0, 0)) for k in row])
    orient_outward(mb, start, lambda c: (0.0 if abs(c.x) < L / 2 - 1e-4 else c.x * 0.5, yc, zb + 0.08))
    return mb

# ---- penambat elastis (shoulder cor + e-clip + pad + insulator), berpusat di rel (x=0)
# Sub-region U di R_FAST: klip 0-0,375, shoulder 0,375-0,75, pad/insulator 0,75-0,875, lain-lain (pelat geser,
# stretcher; baja teroksidasi non-logam) 0,875-1. Validator membaca batas yang sama.
FAST_U = {"clip": (0.0, 0.375), "shoulder": (0.375, 0.75), "pad": (0.75, 0.875), "misc": (0.875, 1.0)}
# Ukuran e-clip dan shoulder (AUDIT_LANJUTAN.md A2; rancangan auditor geometri bagian 12.2). Batang 19 mm
# (Pandrol 18-20 mm, TERVERIFIKASI); posisi dan bentuk shoulder DUGAAN sampai ada foto.
FAST = dict(BAR_R=0.0095, TOE_X=0.055, LIP=0.005, TOE_CLEAR=0.0008, CLIP_ZMAX=0.060,
            SH_X=(0.080, 0.135), SH_Y=0.045, SH_EMBED=0.030, SH_VIS=0.015,
            TW_X=(0.098, 0.128), TW_Y=(-0.028, 0.020), TW_TOP=0.030,
            EYE_X=0.113, EYE_Z=0.016, EYE_R=0.0115,
            INS_X=(0.070, 0.080), INS_Y=0.040, INS_TOP=0.018, LIP_X=(0.045, 0.072), LIP_Y=(-0.010, 0.040))

def fast_uv(sub, yc=0.0, size=(0.60, 0.30)):
    ru = FAST_U[sub]
    return lambda p, n: box_uv(p, n, ru, R_FAST, size[0], size[1], ofs=(0.0, yc, P["RAIL_BASE"]))

def rail_foot_top(ax):
    """Tinggi atas kaki rel (relatif dasar rel) pada jarak |x| dari sumbu rel, dari profil HALF_LOD0."""
    pts = [(x, z) for (x, z) in HALF_LOD0 if x >= 0.02 and z > 0.001]   # tanpa sisi tegak tepi kaki
    if ax >= pts[-1][0]:
        return pts[-1][1]
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        if x0 <= ax <= x1 and x1 > x0:
            return z0 + (z1 - z0) * (ax - x0) / (x1 - x0)
    return pts[0][1]

def catmull(pts, per=4):
    out = []
    P_ = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P_) - 2):
        p0, p1, p2, p3 = (Vector(P_[i - 1]), Vector(P_[i]), Vector(P_[i + 1]), Vector(P_[i + 2]))
        for k in range(per):
            t = k / per
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(Vector(pts[-1]))
    return out

def add_tube(mb, path, radius, sides, ru=None):
    """Tabung sepanjang path (frame parallel-transport). UV: U sepanjang path, V keliling."""
    ru = ru or FAST_U["clip"]
    n = len(path)
    tans = [(path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized() for i in range(n)]
    ref = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((1, 0, 0))
    nrm = (ref - tans[0] * ref.dot(tans[0])).normalized()
    rings, lens, acc = [], [0.0], 0.0
    for i in range(n):
        if i > 0:
            nrm = (nrm - tans[i] * nrm.dot(tans[i])).normalized()
            acc += (path[i] - path[i - 1]).length
            lens.append(acc)
        bi = tans[i].cross(nrm)
        rings.append([mb.vert(path[i] + radius * (math.cos(2 * math.pi * k / sides) * nrm + math.sin(2 * math.pi * k / sides) * bi)) for k in range(sides)])
    total = acc or 1.0
    start = len(mb.f)
    for i in range(n - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            idx = (rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k])
            s0, s1 = lens[i] / total, lens[i + 1] / total
            t0, t1 = k / sides, (k + 1) / sides
            mb.face(idx, [region_uv(ru, R_FAST, s0, t0), region_uv(ru, R_FAST, s0, t1), region_uv(ru, R_FAST, s1, t1), region_uv(ru, R_FAST, s1, t0)])
    # tutup ujung
    for i, ring in ((0, rings[0]), (n - 1, rings[-1])):
        mb.face(tuple(ring), [region_uv(ru, R_FAST, 0.5 + 0.3 * math.cos(2 * math.pi * k / sides), 0.5 + 0.3 * math.sin(2 * math.pi * k / sides)) for k in range(sides)])
    # orientasi: tiap face harus menjauhi titik path terdekat
    for fi in range(start, len(mb.f)):
        pts = [Vector(mb.v[j]) for j in mb.f[fi]]
        c = sum(pts, Vector()) / len(pts)
        near = min(path, key=lambda q: (q - c).length)
        nn = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        ref_dir = (c - near)
        if fi >= len(mb.f) - 2:
            ref_dir = c - (path[0] if (c - path[0]).length < (c - path[-1]).length else path[-1])
            ref_dir = ref_dir if ref_dir.length > 1e-6 else Vector((0, 0, 1))
        if nn.dot(ref_dir) < 0:
            mb.f[fi] = tuple(reversed(mb.f[fi])); mb.uv[fi] = list(reversed(mb.uv[fi]))

def eclip_points():
    """Titik jalur e-clip (rel kiri, sisi +X; x dari sumbu rel, y dari pusat bantalan, z relatif dasar rel).
    Kaki tengah lurus di dalam mata shoulder, lengkung luar memutari menara mata, kaki klip menekan bibir
    insulator di atas kaki rel."""
    F = FAST
    z_toe = rail_foot_top(F["TOE_X"]) + F["LIP"] + F["BAR_R"] + F["TOE_CLEAR"]   # celah kecil: lengkung spline sedikit turun
    ex, ez = F["EYE_X"], F["EYE_Z"]
    return [(ex, -0.040, ez), (ex, 0.030, ez),
            (0.121, 0.043, 0.021), (0.134, 0.048, 0.028),
            (0.142, 0.026, 0.035), (0.144, 0.000, 0.040), (0.140, -0.028, 0.040),
            (0.122, -0.047, 0.039), (0.100, -0.046, 0.037),
            (0.084, -0.024, 0.033), (0.070, -0.010, z_toe + 0.0005),
            (0.061, 0.002, z_toe), (F["TOE_X"], 0.014, z_toe), (F["TOE_X"], 0.030, z_toe)]

ECLIP_LOD1_IDX = [0, 1, 3, 5, 7, 9, 11, 13]   # titik ujung kaki tengah tetap ada agar batang masuk ke mata

def fast_xf(sgn, yc, rb):
    """Kait transformasi rel-lokal -> mesh. Sekarang identitas + cermin sisi; dipakai nanti untuk rel miring 1:40."""
    return lambda x, y, z: Vector((sgn * x, yc + y, rb + z))

def add_box_xf(mb, xf, x0, x1, y0, y1, z0, z1, uvfn, zfn=None):
    """Kotak lewat kait transformasi; zfn(x) opsional menggeser z bawah/atas mengikuti x (bibir insulator miring)."""
    dz = zfn or (lambda x: 0.0)
    c = [xf(x0, y0, z0 + dz(x0)), xf(x1, y0, z0 + dz(x1)), xf(x1, y1, z0 + dz(x1)), xf(x0, y1, z0 + dz(x0)),
         xf(x0, y0, z1 + dz(x0)), xf(x1, y0, z1 + dz(x1)), xf(x1, y1, z1 + dz(x1)), xf(x0, y1, z1 + dz(x0))]
    faces = [((4, 5, 6, 7), (0, 0, 1)), ((0, 1, 5, 4), (0, -1, 0)), ((1, 2, 6, 5), (1, 0, 0)),
             ((2, 3, 7, 6), (0, 1, 0)), ((3, 0, 4, 7), (-1, 0, 0))]
    start = len(mb.f)
    for idx, n in faces:
        pts = [tuple(c[i]) for i in idx]
        mb.poly(pts, [uvfn(q, n) for q in pts], 0)
    ctr = sum(c, Vector()) / 8
    orient_outward(mb, start, tuple(ctr))

def build_fastener_assembly(mb, yc, lod, slide=False, outer_sgn=None):
    rb = P["RAIL_BASE"]; st = P["SLEEPER_TOP"]; F = FAST
    sides = [+1, -1] if not slide else [outer_sgn]
    U = lambda sub, size=(0.60, 0.30): fast_uv(sub, yc, size)
    # pad (karet) atau pelat geser (baja teroksidasi, sub-region misc)
    if slide:
        add_box(mb, -0.26, 0.26, yc - 0.0676, yc + 0.0676, st, rb, U("misc"))
    elif lod < 2:
        add_box(mb, -0.075, 0.075, yc - 0.060, yc + 0.060, st, rb, U("pad"))   # muat di atas bantalan selebar 150 mm
    for s in sides:
        xf = fast_xf(s, yc, rb)
        sx = lambda a, b: (a, b) if s > 0 else (-b, -a)
        # blok dasar shoulder cor: tertanam SH_EMBED di beton, terlihat SH_VIS
        x0, x1 = sx(*F["SH_X"])
        add_box(mb, x0, x1, yc - F["SH_Y"], yc + F["SH_Y"], st - F["SH_EMBED"], st + F["SH_VIS"], U("shoulder", (0.15, 0.10)))
        if lod == 2:
            continue
        # menara mata shoulder
        tx0, tx1 = sx(*F["TW_X"])
        add_box(mb, tx0, tx1, yc + F["TW_Y"][0], yc + F["TW_Y"][1], st + F["SH_VIS"] - 0.002, rb + F["TW_TOP"], U("shoulder", (0.15, 0.10)))
        path_rel = eclip_points()
        if lod == 0:
            # mata klip: cincin pendek sepanjang y, menonjol 3 mm dari kedua muka menara
            eye = [xf(F["EYE_X"], F["TW_Y"][0] - 0.003, F["EYE_Z"]), xf(F["EYE_X"], F["TW_Y"][1] + 0.003, F["EYE_Z"])]
            add_tube(mb, eye, F["EYE_R"], 6, ru=FAST_U["shoulder"])
            # insulator nilon: tiang antara kaki rel dan shoulder + bibir di atas kaki rel (di bawah kaki klip)
            ix0, ix1 = sx(*F["INS_X"])
            add_box(mb, ix0, ix1, yc - F["INS_Y"], yc + F["INS_Y"], rb, rb + F["INS_TOP"], U("pad"))
            lx0, lx1 = F["LIP_X"]
            add_box_xf(mb, xf, lx0, lx1, F["LIP_Y"][0], F["LIP_Y"][1], 0.0, F["LIP"], U("pad"),
                       zfn=rail_foot_top)
            add_tube(mb, catmull([xf(*q) for q in path_rel], 3), F["BAR_R"], 6)
        else:
            add_tube(mb, catmull([xf(*path_rel[i]) for i in ECLIP_LOD1_IDX], 1), F["BAR_R"], 4)

def build_chairs(lod):
    mb = MB()
    for i in range(P["SLEEPERS_PER_MESH"]):
        yc = -(P["SLEEPER_W_BOT"] / 2 + i * P["SLEEPER_PITCH"])
        build_fastener_assembly(mb, yc, lod)
    return mb

def build_chair_single():
    mb = MB()
    build_fastener_assembly(mb, -P["SLEEPER_W_BOT"] / 2, 0)
    return mb

def build_slidechair(side):
    mb = MB()
    build_fastener_assembly(mb, 0.0, 0, slide=True, outer_sgn=(-1 if side == "left" else 1))
    return mb

def build_stretcher():
    mb = MB()
    u = fast_uv("misc", -0.04)
    z0 = P["RAIL_BASE"] + 0.020
    add_box(mb, -0.600, 0.600, -0.060, -0.020, z0, z0 + 0.020, u, bottom=True)
    for s in (-1, 1):
        add_box(mb, s * 0.585 - 0.025, s * 0.585 + 0.025, -0.075, -0.005, z0 - 0.005, z0 + 0.050, u, bottom=True)
    return mb

# ---- ballast
def ballast_section(lod, profile="normal"):
    pts = BALLAST_PROFILES[profile][lod]
    full = pts + [(-x, z) for (x, z) in reversed(pts[:-1])]
    return full

def build_ballast(lod, profile="normal", far_full=False):
    """far_full: strip LOD jauh memakai seluruh V 0..1 tekstur 'far' tersendiri (paket varian),
    bukan region R_FAR di atlas rel (paket utama)."""
    mb = MB()
    length = {0: 3.0, 1: 6.0, 2: 12.0}[lod]
    step = {0: 0.5, 1: 1.0, 2: 2.0}[lod]
    st = stations_uniform(length, step)
    sec = ballast_section(lod, profile)
    FR = (0.0, 1.0) if far_full else R_FAR
    fins = (2.0 / 512.0) if far_full else INSET
    arc = [0.0]
    for i in range(1, len(sec)):
        arc.append(arc[-1] + math.hypot(sec[i][0] - sec[i - 1][0], sec[i][1] - sec[i - 1][1]))
    T, FP, FH = P["BALLAST_TILE"], P["FAR_PERIOD"], P["FAR_HALF"]
    grid = [[mb.vert((x, y, z)) for (x, z) in sec] for y in st]
    for i in range(len(st) - 1):
        for j in range(len(sec) - 1):
            a, b, c, d = grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]
            xm = (sec[j][0] + sec[j + 1][0]) / 2
            far = lod > 0 and abs(xm) < PROFILE_FAR_HALF.get(profile, FH) - 1e-6
            if far:
                fv = lambda x: FR[0] + fins + (FR[1] - FR[0] - 2 * fins) * (x + FH) / (2 * FH)
                ua, ub = -st[i] / FP, -st[i + 1] / FP
                va, vb = fv(sec[j][0]), fv(sec[j + 1][0])
                mb.face((a, d, c, b), [(ua, va), (ub, va), (ub, vb), (ua, vb)], 1)
            else:
                ua, ub = -st[i] / T, -st[i + 1] / T
                va, vb = arc[j] / T, arc[j + 1] / T
                mb.face((a, d, c, b), [(ua, va), (ub, va), (ub, vb), (ua, vb)], 0)
    return mb

# ---------------------------------------------------------------------------------------------
# Material ekspor (nama .m.pbrmetal) - tiga tekstur sesuai m.pbrmetal
# ---------------------------------------------------------------------------------------------
def tex_image(key):
    fn = TEXNAMES[key]
    path = os.path.join(LIB, fn)
    im = bpy.data.images.get(fn)
    if im is None:
        im = bpy.data.images.new(fn, 8, 8, alpha=True)
        im.source = "FILE"
        im.filepath = path
    im.colorspace_settings.name = "sRGB" if key.endswith("albedo") else "Non-Color"
    if key.endswith("param"):
        im.alpha_mode = "CHANNEL_PACKED"
    if os.path.exists(path):
        try:
            im.reload()
        except Exception:
            pass
    return im

def export_material(name, prefix):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (600, 0)
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled"); bs.name = "BSDF"; bs.location = (250, 0)
    a = nt.nodes.new("ShaderNodeTexImage"); a.name = "ALBEDO"; a.image = tex_image(prefix + "_albedo"); a.location = (-400, 300)
    p = nt.nodes.new("ShaderNodeTexImage"); p.name = "PARAM"; p.image = tex_image(prefix + "_param"); p.location = (-400, 0)
    nrm = nt.nodes.new("ShaderNodeTexImage"); nrm.name = "NORMAL"; nrm.image = tex_image(prefix + "_normal"); nrm.location = (-400, -300)
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.name = "NMAP"; nm.space = "TANGENT"; nm.location = (-100, -300)
    sp = nt.nodes.new("ShaderNodeSeparateColor"); sp.name = "SPLIT"; sp.location = (-100, 0)
    nt.links.new(a.outputs["Color"], bs.inputs["Base Color"])
    nt.links.new(nrm.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    nt.links.new(bs.outputs[0], out.inputs["Surface"])
    material_mode(m, "preview")
    return m

def material_mode(m, mode):
    """preview: G=roughness, A=metallic (render Blender benar). export: tekstur parameters langsung ke
    Roughness - satu-satunya cara agar FBX menyimpan nama tekstur parameters (HowTo/Export from Blender using FBX)."""
    nt = m.node_tree
    bs, p, sp = nt.nodes["BSDF"], nt.nodes["PARAM"], nt.nodes["SPLIT"]
    for sock in (bs.inputs["Roughness"], bs.inputs["Metallic"], sp.inputs[0]):
        for l in list(sock.links):
            nt.links.remove(l)
    if mode == "export":
        nt.links.new(p.outputs["Color"], bs.inputs["Roughness"])
        bs.inputs["Metallic"].default_value = 0.0
    else:
        nt.links.new(p.outputs["Color"], sp.inputs[0])
        nt.links.new(sp.outputs["Green"], bs.inputs["Roughness"])
        nt.links.new(p.outputs["Alpha"], bs.inputs["Metallic"])

# ---------------------------------------------------------------------------------------------
# TAHAP 1: tekstur ballast (bake dari batu high-poly yang tile)
# ---------------------------------------------------------------------------------------------
def stage_tex_ballast(color="standar"):
    log("== tex_ballast", color)
    CP = BALLAST_COLORS[color]
    clear_collection("BAKE_BALLAST"); purge()
    C = coll("BAKE_BALLAST")
    rnd = random.Random(P["SEED"])
    T = P["BALLAST_TILE"]
    verts, faces, frnd, frnd2, fox, foy = [], [], [], [], [], []
    def add_rock(center, r, rot, flat, seed_pts, rid, ofs=(0.0, 0.0)):
        bm = bmesh.new()
        for (a, b, c) in seed_pts:
            bm.verts.new((a * r, b * r * 0.85, c * r * flat))
        res = bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.delete(bm, geom=list(set(res["geom_interior"]) | set(res["geom_unused"])), context="VERTS")
        mat = Matrix.Translation(center) @ rot.to_matrix().to_4x4()
        base = len(verts)
        bm.verts.index_update()
        for v in bm.verts:
            verts.append(tuple(mat @ v.co))
        for f in bm.faces:
            faces.append(tuple(base + v.index for v in f.verts))
            frnd.append(rid[0]); frnd2.append(rid[1]); fox.append(ofs[0]); foy.append(ofs[1])
        bm.free()
    def seedpts(rr):
        pts = []
        for _ in range(16):
            th, ph = rr.uniform(0, 2 * math.pi), math.acos(rr.uniform(-1, 1))
            k = rr.uniform(0.75, 1.0)
            pts.append((k * math.sin(ph) * math.cos(th), k * math.sin(ph) * math.sin(th), k * math.cos(ph)))
        return pts
    count = 7000
    rocks = []
    for i in range(count):
        r = rnd.uniform(0.013, 0.024) if rnd.random() < 0.55 else rnd.uniform(0.024, 0.034)
        x, y = rnd.uniform(0, T), rnd.uniform(0, T)
        # tiga lapisan agar rapat: lapisan bawah menutup tanah, atas memberi relief
        layer = i / count
        z = (-0.010 if layer < 0.4 else (0.000 if layer < 0.8 else 0.010)) + rnd.uniform(-0.005, 0.006)
        rot = Euler((rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35), rnd.uniform(0, 2 * math.pi)))
        rocks.append((Vector((x, y, z)), r, rot, rnd.uniform(0.55, 0.85), seedpts(rnd), (rnd.random(), rnd.random())))
    for (c, r, rot, fl, sp, rid) in rocks:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                cc = c + Vector((dx * T, dy * T, 0))
                if -0.05 < cc.x < T + 0.05 and -0.05 < cc.y < T + 0.05:
                    add_rock(cc, r, rot, fl, sp, rid, (dx * T, dy * T))   # geseran salinan: warna diambil dari posisi asli
    # tanah/debu di bawah batu (varian kondisi: dinaikkan ke ground_z agar sela batu tertimbun)
    gz = CP.get("ground_z", -0.024)
    b = len(verts)
    verts += [(-0.1, -0.1, gz), (T + 0.1, -0.1, gz), (T + 0.1, T + 0.1, gz), (-0.1, T + 0.1, gz)]
    faces.append((b, b + 1, b + 2, b + 3)); frnd.append(-1.0); frnd2.append(0.0); fox.append(0.0); foy.append(0.0)
    me = bpy.data.meshes.new("ballast_hp")
    me.from_pydata(verts, [], faces)
    a1 = me.attributes.new("rnd", "FLOAT", "FACE"); a1.data.foreach_set("value", frnd)
    a2 = me.attributes.new("rnd2", "FLOAT", "FACE"); a2.data.foreach_set("value", frnd2)
    a3 = me.attributes.new("ox", "FLOAT", "FACE"); a3.data.foreach_set("value", fox)
    a4 = me.attributes.new("oy", "FLOAT", "FACE"); a4.data.foreach_set("value", foy)
    me.validate(); me.update()
    hp = bpy.data.objects.new("ballast_hp", me); C.objects.link(hp)
    log(f"ballast high-poly: {len(rocks)} batu dasar, {len(faces)} face")
    # material batu: warna dari foto ballast pengguna per batu + variasi + debu kecokelatan
    m, nb = new_mat("bake_rock")
    img = load_src(SRC_BALLAST, "src_ballast")
    pos = nb.n("ShaderNodeNewGeometry").outputs["Position"]
    nrmw = nb.n("ShaderNodeNewGeometry").outputs["Normal"]
    at = nb.n("ShaderNodeAttribute", attribute_name="rnd").outputs["Fac"]
    at2 = nb.n("ShaderNodeAttribute", attribute_name="rnd2").outputs["Fac"]
    # Seam tile (A3): salinan batu di tepi (+-T) mengambil warna dan noise dari posisi batu ASLI (pos - geseran),
    # sehingga tepi kiri/kanan dan atas/bawah tile identik.
    ox = nb.n("ShaderNodeAttribute", attribute_name="ox").outputs["Fac"]
    oy = nb.n("ShaderNodeAttribute", attribute_name="oy").outputs["Fac"]
    px0, py0, pz = nb.sep(pos)
    px, py = nb.m("SUBTRACT", px0, ox), nb.m("SUBTRACT", py0, oy)
    pos = nb.xyz(px, py, pz)
    uvv = nb.xyz(nb.m("ADD", nb.m("DIVIDE", px, 1.25), nb.m("MULTIPLY", at, 7.31)), nb.m("ADD", nb.m("DIVIDE", py, 1.25), nb.m("MULTIPLY", at2, 5.17)), 0.0)
    col = nb.tex(img, uvv)
    hs = nb.n("ShaderNodeHueSaturation")
    nb.L(col, hs.inputs["Color"])
    nb.L(nb.m("ADD", 0.5, nb.m("MULTIPLY", nb.m("SUBTRACT", at2, 0.5), 0.03)), hs.inputs["Hue"])  # 0.5 = hue tetap
    nb.L(nb.remap(at, 0, 1, CP["value"][0], CP["value"][1]), hs.inputs["Value"])
    hs.inputs["Saturation"].default_value = CP["sat"]
    nz = nb.noise(nb.m("MULTIPLY", pos, 1.0) if False else pos, 18.0, 4.0, 0.6)
    _, _, nzz = nb.sep(nrmw)
    dust_f = nb.m("MULTIPLY", nb.smooth(nzz, 0.3, 0.95), nb.smooth(nz, 0.55, 0.75))
    dust = nb.rgb(CP["dust_col"])
    rock_col = nb.mix(nb.m("MULTIPLY", dust_f, CP["dust"]), hs.outputs["Color"], dust)
    # tanah: noise 4D periodik di X dan Y (lingkaran per sumbu) agar tile tanpa sambungan
    Rg = 40.0 * T / (2 * math.pi)
    ax_, ay_ = nb.m("MULTIPLY", px, 2 * math.pi / T), nb.m("MULTIPLY", py, 2 * math.pi / T)
    gn = nb.n("ShaderNodeTexNoise"); gn.noise_dimensions = "4D"
    nb.L(nb.xyz(nb.m("MULTIPLY", nb.m("COSINE", ax_), Rg), nb.m("MULTIPLY", nb.m("SINE", ax_), Rg), nb.m("MULTIPLY", nb.m("COSINE", ay_), Rg)), gn.inputs["Vector"])
    nb.L(nb.m("MULTIPLY", nb.m("SINE", ay_), Rg), gn.inputs["W"])
    gn.inputs["Scale"].default_value = 1.0; gn.inputs["Detail"].default_value = 3.0; gn.inputs["Roughness"].default_value = 0.6
    ground = nb.mix(gn.outputs["Fac"], nb.rgb(CP["ground"][0]), nb.rgb(CP["ground"][1]))
    coat = None
    if CP.get("ground_src"):
        # foto AI seamless, satu periode = satu tile T; batu salinan tepi memakai pos - geseran (sama dengan warna batu)
        gcol = nb.tex(cond_ground_image(CP["ground_src"]), nb.xyz(nb.m("DIVIDE", px, T), nb.m("DIVIDE", py, T), 0.0))
        ground = gcol
        band, strength = CP["coat"]
        coat = nb.m("MULTIPLY", nb.m("SUBTRACT", 1.0, nb.smooth(pz, gz, gz + band)), strength)
        if CP.get("wet"):
            rock_col = nb.cmul(rock_col, nb.rgb((CP["wet"],) * 3))
        rock_col = nb.mix(coat, rock_col, gcol)
    is_ground = nb.m("LESS_THAN", at, -0.5)
    alb = nb.mix(is_ground, rock_col, ground)
    fine = nb.noise(pos, 260.0, 3.0, 0.6)
    rough = nb.m("ADD", CP["rough"][0], nb.m("MULTIPLY", fine, CP["rough"][1]))
    if coat is not None:
        rough = nb.lerp(coat, rough, CP.get("ground_rough", 0.95))
    rough = nb.lerp(is_ground, rough, CP.get("ground_rough", 0.95))
    height = nb.remap(pz, -0.025, 0.045, 0.0, 1.0)
    bump = nb.n("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25; bump.inputs["Distance"].default_value = 0.0008
    nb.L(fine, bump.inputs["Height"])
    nb.setup_passes(alb, rough, 0.0, height=height, normal=bump.outputs["Normal"])
    hp.data.materials.append(m)
    # target low-poly: bidang T x T, UV 0..1
    mb = MB()
    mb.poly([(0, 0, 0), (T, 0, 0), (T, T, 0), (0, T, 0)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    tm, tnb = new_mat("bake_target_ballast")
    tnb.setup_passes(0.5, 0.5, 0.0)
    lp = mb.build("ballast_lp", [tm], C, merge=False)
    bake_target_flags(lp)
    isolate("BAKE_BALLAST")
    S = P["TEX"]
    out = {}
    w = scene().world or bpy.data.worlds.new("World")
    scene().world = w
    w.light_settings.distance = 0.05
    for pas in ("albedo", "rough", "height"):
        nb.set_pass(pas)
        im = img_new("bk_ballast_" + pas, S)
        bake("EMIT", [lp], [hp], im, samples=16, margin=16, extrusion=0.07, maxdist=0.14, clear=True)
        out[pas] = img_to_np(im)
    nb.set_pass("normal")
    im = img_new("bk_ballast_normal", S, color=(0.5, 0.5, 1, 1))
    bake("NORMAL", [lp], [hp], im, samples=16, margin=16, extrusion=0.07, maxdist=0.14, clear=True)
    out["normal"] = img_to_np(im)
    im = img_new("bk_ballast_ao", S, color=(1, 1, 1, 1))
    bake("AO", [lp], [hp], im, samples=96, margin=16, extrusion=0.07, maxdist=0.14, clear=True)
    out["ao"] = img_to_np(im)
    np.savez_compressed(os.path.join(WORK, ballast_npz(color)), **{k: v.astype(np.float16) for k, v in out.items()})
    log("ballast bake disimpan", color)

def ballast_npz(color):
    return "ballast_bake.npz" if color == "standar" else f"ballast_bake_{color}.npz"

def make_seamless(a, frac=0.30):
    """Tile tanpa sambungan: dua lintasan (U lalu V), gambar dicampur dengan salinannya yang digeser setengah
    periode. Di tepi dipakai salinan (tepinya bersambung), di tengah gambar asli. Kontras zona campur dijaga."""
    out = a.astype(np.float32)
    mean = out.reshape(-1, out.shape[-1]).mean(0)
    for axis in (1, 0):
        n = out.shape[axis]
        t = np.arange(n) / (n - 1)
        w = sstep(np.minimum(t, 1 - t), 0.0, frac)
        shape = [1] * out.ndim; shape[axis] = n
        w = w.reshape(shape).astype(np.float32)
        b = np.roll(out, n // 2, axis=axis)
        k = np.sqrt(w ** 2 + (1 - w) ** 2)
        out = ((out - mean) * w + (b - mean) * (1 - w)) / k + mean
    return np.clip(out, 0.0, 1.0)

def load_photo_lin(path, w=None, h=None):
    """Foto sRGB -> array linear (H, W, 3), baris 0 = bawah (konvensi Blender). Bila w/h diberikan, diskalakan."""
    im = bpy.data.images.load(path, check_existing=False)
    im.colorspace_settings.name = "Non-Color"
    if w and h:
        im.scale(w, h)
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(im.size[1], im.size[0], 4)[..., :3]
    bpy.data.images.remove(im)
    return srgb_to_lin(a.astype(np.float64)).astype(np.float32)

def cond_ground_image(key):
    """Lapisan tanah varian kondisi: foto AI -> 2048 px, seamless, linear (gambar float Non-Color)."""
    name = "cond_ground_" + key
    im = bpy.data.images.get(name)
    if im is None:
        arr = make_seamless(load_photo_lin(os.path.join(TEXSRC, COND_SRC[key]), P["TEX"], P["TEX"]))
        im = np_to_img(name, arr)
    return im

# ---------------------------------------------------------------------------------------------
# TAHAP 2: region atlas rel (baja, karat, beton, penambat) dari material procedural + foto pengguna
# ---------------------------------------------------------------------------------------------
def region_plane(name, rect_v, mat, C):
    mb = MB()
    pts = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]
    mb.poly(pts, [(0.0, rect_v[0]), (1.0, rect_v[0]), (1.0, rect_v[1]), (0.0, rect_v[1])])
    return mb.build(name, [mat], C, merge=False)

RAIL_COND_SRC = {"karat": "KONDISI_REL_KARAT.png", "baru": "KONDISI_REL_BARU.png"}

def mat_steel_karat():
    """Kepala rel jalur jarang dipakai: karat penuh tanpa jalur roda mengilap (non-logam)."""
    m, nb = new_mat("rg_steel_karat")
    u, v, _ = nb.sep(nb.coords("Object"))
    rk = load_src(os.path.join(TEXSRC, RAIL_COND_SRC["karat"]), "src_rail_karat")
    UL, VL = P["U_RAIL"], 0.10
    col = nb.img_seamless_u(rk, u, v, 4.0, 0.25)
    hs = nb.n("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.90; hs.inputs["Value"].default_value = 0.80
    nb.L(col, hs.inputs["Color"]); col = hs.outputs["Color"]
    oxn = nb.noise(nb.periodic_u(u, v, 25.0, 60.0, UL, VL), 1.0, 4.0, 0.6)
    pit = nb.noise(nb.periodic_u(u, v, 300.0, 300.0, UL, VL), 1.0, 5.0, 0.6)
    arc = steel_arc(HALF_LOD0)
    th0 = P["RUNBAND_W"] / 2 / arc; th1 = th0 + P["RUNBAND_FADE"] * 4 / arc
    run = nb.m("SUBTRACT", 1.0, nb.smooth(nb.m("ABSOLUTE", nb.m("SUBTRACT", v, 0.5)), th0, th1))
    # bekas jalur roda: oksida cokelat tua yang lebih halus
    alb = nb.mix(nb.m("MULTIPLY", run, 0.35), col, nb.rgb((0.085, 0.052, 0.034)))
    alb = nb.cmul(alb, nb.mix(oxn, nb.rgb((0.88, 0.88, 0.88)), nb.rgb((1.08, 1.06, 1.04))))
    rough = nb.lerp(run, nb.m("ADD", 0.72, nb.m("MULTIPLY", pit, 0.16)), 0.62)
    height = nb.m("ADD", nb.m("MULTIPLY", pit, 0.6), nb.m("MULTIPLY", oxn, 0.2))
    bump = nb.n("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.30; bump.inputs["Distance"].default_value = 0.0008
    nb.L(height, bump.inputs["Height"])
    nb.setup_passes(alb, rough, 0.0, height=height, normal=bump.outputs["Normal"])
    return m

def mat_steel(cond=None):
    if cond == "karat":
        return mat_steel_karat()
    m, nb = new_mat("rg_steel" + (f"_{cond}" if cond else ""))
    u, v, _ = nb.sep(nb.coords("Object"))
    steel = load_src(SRC_STEEL, "src_steel"); rust = load_src(SRC_RUST, "src_rust")
    UL, VL = P["U_RAIL"], 0.10
    base = nb.img_seamless_u(steel, u, v, 2.0, 0.10, swap=True)
    base_b = nb.cmul(base, nb.rgb(STEEL_GAIN))
    pol = nb.mix(STEEL_POL_MIX, base_b, nb.rgb(STEEL_POL))
    scr = nb.noise(nb.periodic_u(u, v, 3.0, 1600.0, UL, VL), 1.0, 6.0, 0.55)
    oxn = nb.noise(nb.periodic_u(u, v, 25.0, 60.0, UL, VL), 1.0, 4.0, 0.6)
    rustc = nb.img_seamless_u(rust, u, v, 4.0, 0.2)
    arc = steel_arc(HALF_LOD0)
    th0 = P["RUNBAND_W"] / 2 / arc; th1 = th0 + P["RUNBAND_FADE"] / arc
    run = nb.m("SUBTRACT", 1.0, nb.smooth(nb.m("ABSOLUTE", nb.m("SUBTRACT", v, 0.5)), th0, th1))
    pol2 = nb.cmul(pol, nb.mix(scr, nb.rgb((0.90, 0.90, 0.90)), nb.rgb((1.06, 1.06, 1.06))))
    # tepi kepala di luar jalur roda: oksida/kotoran (non-logam), sedikit karat
    oxc = nb.mix(nb.m("MULTIPLY", oxn, 0.5), nb.rgb((0.090, 0.080, 0.072)), nb.rgb((0.120, 0.106, 0.096)))
    edge = nb.mix(nb.m("MULTIPLY", nb.smooth(oxn, 0.45, 0.70), 0.25), oxc, nb.cmul(rustc, nb.rgb((0.55, 0.50, 0.48))))
    if cond == "baru":   # rel baru: tepi kepala masih berkulit gilas (mill scale) biru-kelabu, bukan oksida/karat
        mill = nb.img_seamless_u(load_src(os.path.join(TEXSRC, RAIL_COND_SRC["baru"]), "src_rail_baru"), u, v, 4.0, 0.2)
        edge = nb.cmul(mill, nb.rgb((1.05, 1.05, 1.05)))
    alb = nb.mix(run, edge, pol2)
    rough = nb.lerp(run, nb.m("ADD", 0.55, nb.m("MULTIPLY", oxn, 0.17)), nb.m("ADD", 0.18, nb.m("MULTIPLY", scr, 0.10)))
    metal = nb.m("GREATER_THAN", run, 0.5)   # biner: jalur roda logam, oksida di tepi non-logam
    height = nb.m("ADD", nb.m("MULTIPLY", scr, 0.5), nb.m("MULTIPLY", oxn, 0.2))
    bump = nb.n("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.12; bump.inputs["Distance"].default_value = 0.0004
    nb.L(height, bump.inputs["Height"])
    nb.setup_passes(alb, rough, metal, height=height, normal=bump.outputs["Normal"])
    return m

RUST_COND = {None: (0.0, RUST_SAT, RUST_VAL, 0.45, (0.74, 0.18)),      # (bintik karat, sat, val, debu kaki, rough)
             "karat": (0.0, 0.95, 0.90, 0.45, (0.80, 0.15)),            # karat tebal mengelupas
             "baru": (0.22, 1.00, 1.05, 0.20, (0.55, 0.12))}            # kulit gilas + bintik karat tipis

def mat_rust(cond=None):
    m, nb = new_mat("rg_rust" + (f"_{cond}" if cond else ""))
    u, v, _ = nb.sep(nb.coords("Object"))
    rust = load_src(SRC_RUST, "src_rust")
    src = load_src(os.path.join(TEXSRC, RAIL_COND_SRC[cond]), "src_rail_" + cond) if cond else rust
    spots_k, sat, val, dust_k, rgh = RUST_COND[cond]
    UL, VL = P["U_RAIL"], 0.40
    col = nb.img_seamless_u(src, u, v, 2.0, 0.40)
    hs = nb.n("ShaderNodeHueSaturation")   # karat jalur aktif: cokelat tua, saturasi lebih rendah
    hs.inputs["Saturation"].default_value = sat; hs.inputs["Value"].default_value = val
    nb.L(col, hs.inputs["Color"]); col = hs.outputs["Color"]
    big = nb.noise(nb.periodic_u(u, v, 1.5, 6.0, UL, VL), 1.0, 3.0, 0.5)
    pit = nb.noise(nb.periodic_u(u, v, 350.0, 350.0, UL, VL), 1.0, 5.0, 0.6)
    footd = nb.m("SUBTRACT", 1.0, nb.smooth(nb.m("MINIMUM", v, nb.m("SUBTRACT", 1.0, v)), 0.02, 0.16))
    dust = nb.rgb((0.20, 0.155, 0.11))
    col2 = nb.cmul(col, nb.mix(big, nb.rgb((0.82, 0.82, 0.82)), nb.rgb((1.08, 1.04, 1.0))))
    if spots_k:
        spots = nb.m("MULTIPLY", nb.smooth(pit, 0.62, 0.78), spots_k)
        col2 = nb.mix(spots, col2, nb.cmul(nb.img_seamless_u(rust, u, v, 4.0, 0.40), nb.rgb((0.9, 0.8, 0.75))))
    alb = nb.mix(nb.m("MULTIPLY", footd, dust_k), col2, dust)
    rough = nb.m("ADD", rgh[0], nb.m("MULTIPLY", pit, rgh[1]))
    height = nb.m("ADD", nb.m("MULTIPLY", pit, 0.6), nb.m("MULTIPLY", big, 0.2))
    bump = nb.n("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.35; bump.inputs["Distance"].default_value = 0.0008
    nb.L(height, bump.inputs["Height"])
    nb.setup_passes(alb, rough, 0.0, height=height, normal=bump.outputs["Normal"])
    return m

def mat_concrete():
    m, nb = new_mat("rg_concrete")
    u, v, _ = nb.sep(nb.coords("Object"))
    conc = load_src(SRC_CONCRETE, "src_concrete")
    um, vm = nb.m("MULTIPLY", u, 2.2), nb.m("MULTIPLY", v, 0.55)
    col = nb.img_seamless_2d(conc, um, vm, 0.60)
    pv = nb.xyz(um, vm, 0.0)
    big = nb.noise(pv, 2.5, 3.0, 0.5)
    col2 = nb.cmul(col, nb.mix(big, nb.rgb((0.86, 0.85, 0.83)), nb.rgb((1.08, 1.06, 1.02))))
    stain = nb.smooth(nb.noise(pv, 6.0, 4.0, 0.6), 0.58, 0.75)
    alb = nb.mix(nb.m("MULTIPLY", stain, 0.35), col2, nb.rgb((0.16, 0.13, 0.10)))
    pores = nb.smooth(nb.voronoi(pv, 140.0), 0.0, 0.18)
    fine = nb.noise(pv, 420.0, 3.0, 0.6)
    rough = nb.m("ADD", 0.84, nb.m("MULTIPLY", fine, 0.12))
    height = nb.m("ADD", nb.m("MULTIPLY", pores, 0.6), nb.m("MULTIPLY", fine, 0.3))
    bump = nb.n("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.4; bump.inputs["Distance"].default_value = 0.0008
    nb.L(height, bump.inputs["Height"])
    nb.setup_passes(alb, rough, 0.0, height=height, normal=bump.outputs["Normal"])
    return m

def mat_fastener():
    """Region penambat. Semua non-logam (metallic 0): klip baja berlapis oksida gelap, shoulder besi cor berkarat,
    pad karet / insulator nilon, pelat geser dan stretcher baja teroksidasi. Batas U = FAST_U."""
    m, nb = new_mat("rg_fastener")
    u, v, _ = nb.sep(nb.coords("Object"))
    rust = load_src(SRC_RUST, "src_rust")
    pv = nb.xyz(nb.m("MULTIPLY", u, 0.5), nb.m("MULTIPLY", v, 0.12), 0.0)
    rc = nb.tex(rust, nb.xyz(nb.m("MULTIPLY", u, 1.3), nb.m("MULTIPLY", v, 0.4), 0.0))
    rc_d = nb.mix(0.45, rc, nb.rgb((0.30, 0.30, 0.30)), "SATURATION")   # karat dikurangi saturasinya
    n1 = nb.noise(pv, 30.0, 4.0, 0.6)
    fine = nb.noise(pv, 300.0, 3.0, 0.6)
    is_sh = nb.m("GREATER_THAN", u, FAST_U["shoulder"][0])
    is_pad = nb.m("GREATER_THAN", u, FAST_U["pad"][0])
    is_misc = nb.m("GREATER_THAN", u, FAST_U["misc"][0])
    rmask = nb.smooth(n1, 0.52, 0.68)
    clip_c = nb.mix(nb.m("MULTIPLY", rmask, 0.6), nb.rgb((0.046, 0.047, 0.050)), nb.cmul(rc_d, nb.rgb((0.30, 0.25, 0.22))))
    sh_c = nb.mix(0.45, nb.rgb((0.066, 0.050, 0.044)), nb.cmul(rc_d, nb.rgb((0.32, 0.30, 0.29))))
    pad_c = nb.mix(fine, nb.rgb((0.020, 0.020, 0.021)), nb.rgb((0.033, 0.032, 0.031)))
    misc_c = nb.mix(nb.m("MULTIPLY", rmask, 0.5), nb.rgb((0.060, 0.057, 0.054)), nb.cmul(rc_d, nb.rgb((0.30, 0.27, 0.25))))
    alb = nb.mix(is_misc, nb.mix(is_pad, nb.mix(is_sh, clip_c, sh_c), pad_c), misc_c)
    r_clip = nb.lerp(rmask, 0.55, 0.80)
    r_sh = nb.m("ADD", 0.80, nb.m("MULTIPLY", fine, 0.08))
    r_misc = nb.lerp(rmask, 0.62, 0.82)
    rough = nb.lerp(is_misc, nb.lerp(is_pad, nb.lerp(is_sh, r_clip, r_sh), 0.72), r_misc)
    height = nb.m("ADD", nb.m("MULTIPLY", fine, 0.5), nb.m("MULTIPLY", rmask, 0.3))
    bump = nb.n("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25; bump.inputs["Distance"].default_value = 0.0006
    nb.L(height, bump.inputs["Height"])
    nb.setup_passes(alb, rough, 0.0, height=height, normal=bump.outputs["Normal"])
    return m

def stage_tex_rail():
    log("== tex_rail")
    clear_collection("BAKE_RAIL"); purge()
    C = coll("BAKE_RAIL")
    planes = [region_plane("rg_plane_steel", R_STEEL, mat_steel(), C),
              region_plane("rg_plane_rust", R_RUST, mat_rust(), C),
              region_plane("rg_plane_conc", R_CONC, mat_concrete(), C),
              region_plane("rg_plane_fast", R_FAST, mat_fastener(), C)]
    isolate("BAKE_RAIL")
    S = P["TEX"]
    out = {}
    for pas in ("albedo", "rough", "metal", "height"):
        for o in planes:
            NBS[o.material_slots[0].material.name].set_pass(pas)
        im = img_new("bk_rail_" + pas, S, color=(0, 0, 0, 1))
        bake("EMIT", planes, (), im, samples=8, margin=0, clear=True)
        out[pas] = img_to_np(im)
    for o in planes:
        NBS[o.material_slots[0].material.name].set_pass("normal")
    im = img_new("bk_rail_normal", S, color=(0.5, 0.5, 1, 1))
    bake("NORMAL", planes, (), im, samples=8, margin=0, clear=True)
    out["normal"] = img_to_np(im)
    np.savez_compressed(os.path.join(WORK, "rail_regions.npz"), **{k: v.astype(np.float16) for k, v in out.items()})
    log("region rel disimpan")

RAIL_COND = ("karat", "baru")

def stage_tex_rail_cond():
    """Region baja (kepala) dan karat (badan/kaki) untuk rel berkarat dan rel baru. Region lain disalin dari
    rail_regions.npz. Hasil: work/rail_regions_<kondisi>.npz (sumber atlas pustaka rel dan strip LOD jauh)."""
    S = P["TEX"]
    for cond in RAIL_COND:
        log("== tex_rail_cond", cond)
        clear_collection("BAKE_RAIL"); purge()
        C = coll("BAKE_RAIL")
        planes = [region_plane("rg_plane_steel", R_STEEL, mat_steel(cond), C),
                  region_plane("rg_plane_rust", R_RUST, mat_rust(cond), C)]
        isolate("BAKE_RAIL")
        rr = {k: v.astype(np.float32) for k, v in np.load(os.path.join(WORK, "rail_regions.npz")).items()}
        r0 = int(R_RUST[0] * S)
        for pas in ("albedo", "rough", "metal", "height"):
            for o in planes:
                NBS[o.material_slots[0].material.name].set_pass(pas)
            im = img_new("bk_railc_" + pas, S, color=(0, 0, 0, 1))
            bake("EMIT", planes, (), im, samples=8, margin=0, clear=True)
            rr[pas][r0:] = img_to_np(im)[r0:]
        for o in planes:
            NBS[o.material_slots[0].material.name].set_pass("normal")
        im = img_new("bk_railc_normal", S, color=(0.5, 0.5, 1, 1))
        bake("NORMAL", planes, (), im, samples=8, margin=0, clear=True)
        rr["normal"][r0:] = img_to_np(im)[r0:]
        np.savez_compressed(os.path.join(WORK, f"rail_regions_{cond}.npz"), **{k: v.astype(np.float16) for k, v in rr.items()})
    log("region rel kondisi disimpan")

# ---------------------------------------------------------------------------------------------
# TAHAP 3: geometri ekspor
# ---------------------------------------------------------------------------------------------
EXPORT_LIST = []  # (nama objek / file fbx, deskripsi, anim?)

def stage_geo():
    log("== geo")
    clear_collection("EXPORT"); purge()
    C = coll("EXPORT")
    mr = export_material(MAT_RAIL, "rail")
    mbl = export_material(MAT_BALLAST, "ballast")
    def mk(name, mb, mats, desc):
        o = mb.build(name, mats, C)
        EXPORT_LIST.append((name, desc, False))
        return o
    for lod in (0, 1, 2):
        mk(f"id1067_track_lod{lod}", build_ballast(lod), [mbl, mr] if lod > 0 else [mbl],
           f"Ballast LOD{lod}" + (" (tengah: strip bantalan+rel hasil bake)" if lod > 0 else ""))
        mk(f"id1067_sleepers_lod{lod}", build_sleepers(lod), [mr], f"Bantalan beton LOD{lod} (5 bantalan, 3 m)")
        for side in ("left", "right"):
            mk(f"id1067_rail_{side}_lod{lod}", build_rail(lod), [mr], f"Rel {side} LOD{lod}")
            mk(f"id1067_fasteners_{side}_lod{lod}", build_chairs(lod), [mr], f"Penambat {side} LOD{lod}")
    mk("id1067_sleeper_single", build_sleeper_single(), [mr], "Bantalan tunggal / bearer wesel (sleeper_single)")
    for side in ("left", "right"):
        mk(f"id1067_fastener_single_{side}", build_chair_single(), [mr], f"Penambat tunggal {side} (chair_single)")
        mk(f"id1067_slidechair_{side}", build_slidechair(side), [mr], f"Pelat geser {side} (blade_slidechair)")
        mk(f"id1067_checkrail_{side}", build_checkrail(side), [mr], f"Check rail {side}")
        mk(f"id1067_wingrail_{side}", build_wingrail(side), [mr], f"Wing rail {side}")
    # lidah wesel + stretcher beranimasi: helper b.r.* seperti contoh resmi N3V
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    sc = scene(); sc.render.fps = 30; sc.frame_start = 1; sc.frame_end = 151
    def anim_rig(prefix, mesh_ob, prop, axis, value):
        main = bpy.data.objects.new(f"b.r.main", None) if False else bpy.data.objects.new(prefix + "_b.r.main", None)
        bone = bpy.data.objects.new(prefix + "_b.r.anim", None)
        for e in (main, bone):
            e.empty_display_size = 0.1
            C.objects.link(e)
        bone.parent = main
        mesh_ob.parent = bone
        setattr(bone, prop, (0, 0, 0))
        bone.keyframe_insert(prop, index=axis, frame=1)
        vec = [0, 0, 0]; vec[axis] = value
        setattr(bone, prop, vec)
        bone.keyframe_insert(prop, index=axis, frame=151)
        setattr(bone, prop, (0, 0, 0))
        return main, bone
    for side, ang in (("left", 5.0), ("right", -5.0)):
        o = mk(f"id1067_blade_{side}", build_blade(side), [mr], f"Lidah wesel {side} (blade, rotasi {ang:+.0f} derajat / 150 frame)")
        anim_rig(o.name, o, "rotation_euler", 2, math.radians(ang))
    o = mk("id1067_stretcher", build_stretcher(), [mr], "Batang penghubung lidah (blade_stretcher, translasi +0,5 m X / 150 frame)")
    anim_rig(o.name, o, "location", 0, 0.5)
    sc.frame_set(1)
    stats = {}
    for name, desc, _ in EXPORT_LIST:
        ob = bpy.data.objects[name]
        me = ob.data
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        ys = [v.co.y for v in me.vertices]; xs = [v.co.x for v in me.vertices]; zs = [v.co.z for v in me.vertices]
        stats[name] = {"desc": desc, "tris": tris, "verts": len(me.vertices), "uv_layers": len(me.uv_layers),
                       "materials": [m.name for m in me.materials],
                       "bbox": [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4), round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)]}
    # nama renaming helper empties: Trainz hanya butuh prefiks "b.r."; nama dibuat unik per file
    for ob in list(C.objects):
        if ob.type == "EMPTY":
            if ob.name.endswith("_b.r.main"):
                ob.name = "b.r.main." + ob.name.replace("_b.r.main", "").replace("id1067_", "")
            elif ob.name.endswith("_b.r.anim"):
                ob.name = "b.r." + ob.name.replace("_b.r.anim", "").replace("id1067_", "")
    with open(os.path.join(WORK, "geo_stats.json"), "w") as f:
        json.dump(stats, f, indent=1)
    log(f"geo: {len(EXPORT_LIST)} mesh dibuat")

# ---------------------------------------------------------------------------------------------
# TAHAP 4: strip "bantalan di atas ballast" untuk LOD jauh (bake top-down ke region R_FAR)
# ---------------------------------------------------------------------------------------------
def sampler_material(name, imgs, ballast=False):
    m, nb = new_mat(name)
    uv = nb.n("ShaderNodeUVMap").outputs[0]
    a = nb.tex(imgs["albedo"], uv, "Linear")
    if ballast:
        r = nb.sep(nb.tex(imgs["param"], uv, "Linear"))[1] if False else None
        sp = nb.n("ShaderNodeSeparateColor"); nb.L(nb.tex(imgs["param"], uv, "Linear"), sp.inputs[0])
        rough, metal = sp.outputs["Green"], 0.0
    else:
        rough = nb.sep(nb.tex(imgs["rough"], uv, "Linear"))[0]
        metal = nb.sep(nb.tex(imgs["metal"], uv, "Linear"))[0]
    nm = nb.n("ShaderNodeNormalMap"); nb.L(nb.tex(imgs["normal"], uv, "Linear"), nm.inputs["Color"])
    nb.setup_passes(a, rough, metal, normal=nm.outputs["Normal"])
    return m

FAR_METAL_CUT = 0.75

def stage_tex_far(color=None):
    """color=None: strip di region R_FAR atlas rel (paket utama). color=<varian>: tekstur far 2048x512 sendiri."""
    log("== tex_far", color or "")
    clear_collection("BAKE_FAR"); purge()
    C = coll("BAKE_FAR")
    rrf, bcol = FAR_SRC.get(color, ("rail_regions.npz", color or "standar"))
    rr = np.load(os.path.join(WORK, rrf))
    bb = np.load(os.path.join(WORK, ballast_npz(bcol)))
    def f32(a): return a.astype(np.float32)
    rimgs = {k: np_to_img("smp_rail_" + k, f32(rr[k])) for k in ("albedo", "rough", "metal", "normal")}
    bal_param = np.zeros_like(f32(bb["rough"])); bal_param[..., 1] = f32(bb["rough"])[..., 0]; bal_param[..., 3] = 1
    bimgs = {"albedo": np_to_img("smp_bal_albedo", f32(bb["albedo"])), "normal": np_to_img("smp_bal_normal", f32(bb["normal"])),
             "param": np_to_img("smp_bal_param", bal_param)}
    msr = sampler_material("smp_rail", rimgs)
    msb = sampler_material("smp_ballast", bimgs, ballast=True)
    FP, FH, RO = P["FAR_PERIOD"], P["FAR_HALF"], P["RAIL_OFFSET"]
    srcs = []
    sp = P["SLEEPER_SPACING"]  # posisi bantalan/penambat di game digeser spacing-length-before
    for k in (-1, 0, 1):
        dy = k * FP
        srcs.append(build_sleepers(0).build(f"far_sl_{k}", [msr], C, merge=False))
        srcs[-1].location.y = dy - sp
        for side, x in (("l", -RO), ("r", RO)):
            o = build_chairs(0).build(f"far_ch_{side}_{k}", [msr], C, merge=False); o.location = (x, dy - sp, 0); srcs.append(o)
            for j in range(2):
                o = build_rail(0).build(f"far_rl_{side}_{k}_{j}", [msr], C, merge=False); o.location = (x, dy - j * P["RAIL_PIECE"], 0); srcs.append(o)
    # permukaan ballast di antara bantalan (normal +Z)
    mb = MB()
    T = P["BALLAST_TILE"]
    y0, y1 = FP * 1.0, -FP * 2.0
    pts = [(-FH - 0.2, y1, P["CRIB_Z"]), (FH + 0.2, y1, P["CRIB_Z"]), (FH + 0.2, y0, P["CRIB_Z"]), (-FH - 0.2, y0, P["CRIB_Z"])]
    mb.poly(pts, [(p[0] / T, p[1] / T) for p in pts])
    srcs.append(mb.build("far_ballast", [msb], C, merge=False))
    # target (normal +Z)
    mb = MB()
    pts = [(-FH, -FP, 0), (FH, -FP, 0), (FH, 0, 0), (-FH, 0, 0)]
    FR, fins = ((0.0, 1.0), 2.0 / 512.0) if color else (R_FAR, INSET)
    fv = lambda x: FR[0] + fins + (FR[1] - FR[0] - 2 * fins) * (x + FH) / (2 * FH)
    mb.poly(pts, [(-p[1] / FP, fv(p[0])) for p in pts])
    tm, tnb = new_mat("bake_target_far"); tnb.setup_passes(0.5, 0.5, 0.0)
    tgt = mb.build("far_target", [tm], C, merge=False)
    bake_target_flags(tgt)
    isolate("BAKE_FAR")
    S = P["TEX"]
    FHGT = 512 if color else S
    res = {}
    w = scene().world or bpy.data.worlds.new("World"); scene().world = w
    w.light_settings.distance = 0.25
    for pas in ("albedo", "rough", "metal"):
        for m in (msr, msb):
            NBS[m.name].set_pass(pas)
        im = img_new("bk_far_" + pas, S, height=FHGT)
        bake("EMIT", [tgt], srcs, im, samples=16, margin=0, extrusion=0.45, maxdist=0.9, clear=True)
        res[pas] = img_to_np(im)
    for m in (msr, msb):
        NBS[m.name].set_pass("normal")
    im = img_new("bk_far_normal", S, color=(0.5, 0.5, 1, 1), height=FHGT)
    bake("NORMAL", [tgt], srcs, im, samples=16, margin=0, extrusion=0.45, maxdist=0.9, clear=True)
    res["normal"] = img_to_np(im)
    im = img_new("bk_far_ao", S, color=(1, 1, 1, 1), height=FHGT)
    bake("AO", [tgt], srcs, im, samples=64, margin=0, extrusion=0.45, maxdist=0.9, clear=True)
    res["ao"] = img_to_np(im)
    res["metal"] = (res["metal"] >= FAR_METAL_CUT).astype(np.float32)   # biner: piksel campuran tepi rel jadi non-logam
    np.savez_compressed(os.path.join(WORK, f"far_{color}.npz" if color else "far_strip.npz"), **{k: v.astype(np.float16) for k, v in res.items()})
    log("strip LOD jauh disimpan")

# ---------------------------------------------------------------------------------------------
# TAHAP 5: komposisi PNG akhir (albedo sRGB, normal, parameters RGBA = emissive/roughness/AO/metallic)
# ---------------------------------------------------------------------------------------------
def box_blur_wrap(a, r):
    out = a.copy()
    for axis in (0, 1):
        acc = np.zeros_like(out)
        for k in range(-r, r + 1):
            acc += np.roll(out, k, axis=axis)
        out = acc / (2 * r + 1)
    return out

RAIL_TX = {
    "rail_albedo": ["Primary=" + TEXNAMES["rail_albedo"], "Tile=st", "UsageHint=albedo"],
    "rail_normal": ["Primary=" + TEXNAMES["rail_normal"], "Tile=st", "NormalMapHint=normalmap", "UsageHint=normal"],
    "rail_param": ["Primary=" + TEXNAMES["rail_param"], "Alpha=" + TEXNAMES["rail_param"], "Tile=st", "UsageHint=parameter"],
}

def write_rail_atlas(rr, ff, folder):
    """Atlas rel (albedo/normal/parameters + texture.txt) dari region rel + strip LOD jauh ke folder aset."""
    S = P["TEX"]
    far_rows = slice(0, int(R_FAR[1] * S))  # baris bawah (konvensi Blender)
    alb = rr["albedo"][..., :3].copy()
    rough = rr["rough"][..., 0].copy()
    metal = rr["metal"][..., 0].copy()
    nrm = rr["normal"][..., :3].copy()
    h = rr["height"][..., 0]
    cav = box_blur_wrap(h, 6) - h
    ao = np.clip(1.0 - np.clip(cav * 2.5, 0, 0.35), 0.0, 1.0)
    alb[far_rows] = ff["albedo"][far_rows, :, :3]
    rough[far_rows] = ff["rough"][far_rows, :, 0]
    metal[far_rows] = ff["metal"][far_rows, :, 0]
    nrm[far_rows] = ff["normal"][far_rows, :, :3]
    ao[far_rows] = np.clip(0.30 + 0.70 * ff["ao"][far_rows, :, 0], 0, 1)
    write_png(os.path.join(folder, TEXNAMES["rail_albedo"]), _top(_u8(to_srgb(alb))))
    write_png(os.path.join(folder, TEXNAMES["rail_normal"]), _top(_u8(nrm)))
    par = np.zeros((S, S, 4), np.float32)
    par[..., 0] = 0.0                  # R emissive = 0
    par[..., 1] = np.clip(rough, 0.04, 1.0)  # G roughness
    par[..., 2] = ao                   # B ambient occlusion
    par[..., 3] = np.clip(metal, 0, 1)  # A metallic
    write_png(os.path.join(folder, TEXNAMES["rail_param"]), _top(_u8(par)))
    for k, lines in RAIL_TX.items():
        with open(os.path.join(folder, TEXNAMES[k].replace(".png", ".texture.txt")), "w", newline="\r\n") as f:
            f.write("\n".join(lines) + "\n")

def stage_compose():
    log("== compose")
    S = P["TEX"]
    rr = {k: v.astype(np.float32) for k, v in np.load(os.path.join(WORK, "rail_regions.npz")).items()}
    ff = {k: v.astype(np.float32) for k, v in np.load(os.path.join(WORK, "far_strip.npz")).items()}
    bb = {k: v.astype(np.float32) for k, v in np.load(os.path.join(WORK, "ballast_bake.npz")).items()}
    # --- rel
    write_rail_atlas(rr, ff, LIB)
    def u8(a): return np.clip(np.round(a * 255.0), 0, 255).astype(np.uint8)
    def top(a): return np.flipud(a)
    # --- ballast
    balb = bb["albedo"][..., :3]
    bn = bb["normal"][..., :3]
    bh = bb["height"][..., 0]
    nrm4 = np.concatenate([bn, (0.55 + 0.45 * np.clip(bh, 0, 1))[..., None]], axis=2)  # alpha = tinggi parallax (1 = paling dangkal)
    write_png(os.path.join(LIB, TEXNAMES["ballast_albedo"]), top(u8(to_srgb(balb))))
    write_png(os.path.join(LIB, TEXNAMES["ballast_normal"]), top(u8(nrm4)))
    bp = np.zeros((S, S, 4), np.float32)
    bp[..., 1] = np.clip(bb["rough"][..., 0], 0.5, 1.0)
    bp[..., 2] = np.clip(0.35 + 0.65 * bb["ao"][..., 0], 0, 1)
    bp[..., 3] = 0.0
    write_png(os.path.join(LIB, TEXNAMES["ballast_param"]), top(u8(bp)))
    # texture.txt (format Trainz, mengikuti contoh resmi + UsageHint)
    tx = {
        "ballast_albedo": ["Primary=" + TEXNAMES["ballast_albedo"], "Tile=st", "UsageHint=albedo"],
        "ballast_normal": ["Primary=" + TEXNAMES["ballast_normal"], "Alpha=" + TEXNAMES["ballast_normal"], "Tile=st", "NormalMapHint=normalmap", "UsageHint=normal"],
        "ballast_param": ["Primary=" + TEXNAMES["ballast_param"], "Alpha=" + TEXNAMES["ballast_param"], "Tile=st", "UsageHint=parameter"],
    }
    for k, lines in tx.items():
        with open(os.path.join(LIB, TEXNAMES[k].replace(".png", ".texture.txt")), "w", newline="\r\n") as f:
            f.write("\n".join(lines) + "\n")
    for im in bpy.data.images:
        if im.name in TEXNAMES.values():
            im.reload()
    log("PNG + texture.txt ditulis")

# ---------------------------------------------------------------------------------------------
# TAHAP 6: ekspor FBX (pengaturan dari HowTo/Export from Blender using FBX)
# ---------------------------------------------------------------------------------------------
def stage_export():
    log("== export")
    for m in (bpy.data.materials[MAT_RAIL], bpy.data.materials[MAT_BALLAST]):
        material_mode(m, "export")
    C = bpy.data.collections["EXPORT"]
    for f in os.listdir(LIB):
        if f.lower().endswith(".fbx"):
            os.remove(os.path.join(LIB, f))
    n = 0
    for ob in C.objects:
        if ob.type != "MESH":
            continue
        export_fbx(ob, LIB)
        n += 1
    for m in (bpy.data.materials[MAT_RAIL], bpy.data.materials[MAT_BALLAST]):
        material_mode(m, "preview")
    log(f"export: {n} FBX")

def export_fbx(ob, folder, name=None):
    """Satu mesh (beserta helper b.r.* induknya bila ada) -> <folder>/<nama>.fbx dengan setelan wiki N3V."""
    bpy.ops.object.select_all(action="DESELECT")
    sel = [ob]
    p = ob.parent
    while p is not None:
        sel.append(p); p = p.parent
    anim = len(sel) > 1
    # Objek di koleksi yang disembunyikan di view layer (ikon mata, mis. sisa tahap preview) tidak bisa
    # dipilih, sehingga exporter menulis FBX kosong. Tampilkan koleksinya dulu (hide_render tidak diubah).
    cols = {c for o in sel for c in o.users_collection}
    def _show(lc):
        for ch in lc.children:
            if ch.collection in cols:
                ch.exclude = False
                ch.hide_viewport = False
            _show(ch)
    _show(bpy.context.view_layer.layer_collection)
    for c in cols:
        c.hide_viewport = False
    for o in sel:
        o.hide_set(False); o.select_set(True)
    missing = [o.name for o in sel if not o.select_get()]
    if missing:
        raise RuntimeError(f"export_fbx: objek tidak bisa dipilih (tersembunyi?): {missing}")
    bpy.context.view_layer.objects.active = ob
    scene().frame_set(1)
    if True:
        bpy.ops.export_scene.fbx(
            filepath=os.path.join(folder, (name or ob.name) + ".fbx"), use_selection=True,
            object_types={"MESH", "EMPTY"} if anim else {"MESH"},
            global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
            use_space_transform=True, axis_forward="Y", axis_up="Z", bake_space_transform=False,
            use_mesh_modifiers=True, mesh_smooth_type="OFF", use_triangles=True, use_tspace=False,
            use_custom_props=False, add_leaf_bones=False, path_mode="STRIP", embed_textures=False,
            bake_anim=anim, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
            bake_anim_force_startend_keying=True, bake_anim_step=1.0, bake_anim_simplify_factor=0.0)

# ---------------------------------------------------------------------------------------------
# TAHAP 7: preview & thumbnail
# ---------------------------------------------------------------------------------------------
def instance(name, src_name, loc, C, rot_z=0.0):
    src = bpy.data.objects[src_name]
    o = bpy.data.objects.new(name, src.data)
    o.location = loc
    o.rotation_euler = (0, 0, rot_z)
    C.objects.link(o)
    return o

def assemble_track(C, length, y0=0.0, prefix="pv", detail=True):
    RO = P["RAIL_OFFSET"]
    objs = []
    n3 = int(round(length / 3.0))
    for i in range(n3):
        y = y0 - 3.0 * i
        objs.append(instance(f"{prefix}_bal_{i}", "id1067_track_lod0", (0, y, 0), C))
        objs.append(instance(f"{prefix}_sl_{i}", "id1067_sleepers_lod0", (0, y - P["SLEEPER_SPACING"] * 0 + 0.0, 0), C))
        objs[-1].location.y = y - P["SLEEPER_SPACING"] + P["SLEEPER_SPACING"]
        for side, x in (("left", -RO), ("right", RO)):
            objs.append(instance(f"{prefix}_fa_{side}_{i}", f"id1067_fasteners_{side}_lod0", (x, y, 0), C))
            for j in range(2):
                objs.append(instance(f"{prefix}_ra_{side}_{i}_{j}", f"id1067_rail_{side}_lod0", (x, y - 1.5 * j, 0), C))
    # sleeper & penambat dimodelkan mulai dari origin (fig. b/e); di game spacing-length-before menggeser
    # bantalan 0,17 m. Preview mengikuti posisi akhir di game:
    for o in objs:
        if "_sl_" in o.name or "_fa_" in o.name:
            o.location.y -= P["SLEEPER_SPACING"]
    return objs

def join_into(name, objs, C):
    bpy.ops.object.select_all(action="DESELECT")
    dup = []
    for o in objs:
        d = o.copy(); d.data = o.data.copy(); C.objects.link(d); dup.append(d)
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    for d in dup:
        d.select_set(True)
    bpy.context.view_layer.objects.active = dup[0]
    bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active
    j.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return j

def setup_render(w, h, samples=96):
    sc = scene()
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    try:
        sc.view_settings.view_transform = "AgX"
    except Exception:
        pass
    sc.render.film_transparent = False
    # Metadata render (nama file .blend berisi path folder pengguna, tanggal, dll.) tidak boleh ikut
    # tertulis di thumbnail/preview yang dibagikan. Matikan semua opsi stamp.
    sc.render.use_stamp = False
    for prop in sc.render.bl_rna.properties:
        if prop.identifier.startswith("use_stamp") and not prop.is_readonly:
            setattr(sc.render, prop.identifier, False)

def world_light(C):
    w = bpy.data.worlds.get("PreviewWorld") or bpy.data.worlds.new("PreviewWorld")
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexGradient")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, -math.pi / 2, 0)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], sky.inputs["Vector"])
    nt.links.new(sky.outputs["Fac"], ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].color = (0.75, 0.80, 0.85, 1)
    ramp.color_ramp.elements[1].color = (0.30, 0.45, 0.75, 1)
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.9
    nt.links.new(bg.outputs[0], o.inputs["Surface"])
    scene().world = w
    sun = bpy.data.lights.get("PvSun") or bpy.data.lights.new("PvSun", "SUN")
    sun.energy = 4.0; sun.angle = math.radians(1.0)
    so = bpy.data.objects.new("PvSun", sun); C.objects.link(so)
    so.rotation_euler = (math.radians(50), math.radians(10), math.radians(35))
    gm = bpy.data.materials.get("pv_ground") or bpy.data.materials.new("pv_ground")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.09, 0.08, 0.05, 1)
    gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, -100, -0.04))
    g = bpy.context.active_object; g.name = "pv_ground"; g.data.materials.append(gm)
    for c in g.users_collection: c.objects.unlink(g)
    C.objects.link(g)

def cam(C, name, loc, look, lens=35):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start = 0.01; cd.clip_end = 2000
    co = bpy.data.objects.new(name, cd); C.objects.link(co)
    co.location = loc
    d = Vector(look) - Vector(loc)
    co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return co

def render_to(camo, path, w, h, samples=96, fmt="PNG"):
    sc = scene()
    setup_render(w, h, samples)
    sc.camera = camo
    sc.render.image_settings.file_format = fmt
    if fmt == "JPEG":
        sc.render.image_settings.quality = 92
    sc.render.filepath = path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    log(f"render {os.path.basename(path)} {time.time() - t0:.1f}s")

def stage_previews():
    log("== previews")
    clear_collection("PREVIEW"); purge()
    C = coll("PREVIEW")
    isolate("PREVIEW")
    world_light(C)
    # 1) jalur lurus
    objs = assemble_track(C, 30.0, 0.0, "st")
    straight = join_into("pv_straight", objs, C)
    # 2) jalur lengkung R=150 m memakai Curve modifier (hanya visual; di Trainz spline yang menekuk)
    # lengkung: tiap vertex ditekuk secara analitis ke busur R (seperti spline Trainz menekuk mesh di vertex)
    objs = assemble_track(C, 45.0, 0.0, "cv")
    curved = join_into("pv_curve", objs, C)
    R = 150.0
    co = np.empty(len(curved.data.vertices) * 3, np.float32)
    curved.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    th = -co[:, 1] / R
    rx = R - co[:, 0]
    co[:, 0] = R - rx * np.cos(th)
    co[:, 1] = -rx * np.sin(th)
    curved.data.vertices.foreach_set("co", co.ravel())
    curved.data.update()
    curved.location.x = 12.0
    # 3) komponen junction berjajar (lidah, stretcher, check rail, wing rail, pelat geser, bearer, penambat tunggal)
    RO = P["RAIL_OFFSET"]
    jx = -14.0
    lineup = ["id1067_rail_left_lod0", "id1067_blade_left", "id1067_blade_right", "id1067_checkrail_left", "id1067_checkrail_right",
              "id1067_wingrail_left", "id1067_wingrail_right"]
    for i, nm in enumerate(lineup):
        instance("pvj_" + nm, nm, (jx + i * 0.35, 0, -0.14), C)
    instance("pvj_stretcher", "id1067_stretcher", (jx + 1.0, 1.0, -0.14), C)
    instance("pvj_slide_l", "id1067_slidechair_left", (jx + 0.3, 1.6, -0.13), C)
    instance("pvj_slide_r", "id1067_slidechair_right", (jx + 1.0, 1.6, -0.13), C)
    instance("pvj_single", "id1067_sleeper_single", (jx + 3.6, 1.0, 0.07), C)
    instance("pvj_fsingle", "id1067_fastener_single_left", (jx + 3.6 - RO, 1.0, 0.07), C)
    instance("pvj_fsingle2", "id1067_fastener_single_right", (jx + 3.6 + RO, 1.0, 0.07), C)
    W, H = 1600, 900
    render_to(cam(C, "cam_straight", (2.4, 3.0, 1.55), (0, -9, 0.15), 30), os.path.join(PREV, "01_rel_lurus.png"), W, H)
    render_to(cam(C, "cam_curve", (12.0 - 1.5, 3.0, 2.6), (12.0 + 2.5, -22, 0), 32), os.path.join(PREV, "02_rel_lengkung_R150.png"), W, H)
    render_to(cam(C, "cam_head", (-RO + 0.16, -6.85, 0.43), (-RO, -7.25, 0.29), 60), os.path.join(PREV, "03_detail_kepala_rel.png"), W, H)
    render_to(cam(C, "cam_sleeper", (0.9, -4.2, 0.85), (0.35, -6.0, 0.10), 40), os.path.join(PREV, "04_bantalan_penambat_ballast.png"), W, H)
    render_to(cam(C, "cam_ballast", (-1.75, -10.3, 0.75), (-1.2, -11.5, 0.0), 45), os.path.join(PREV, "05_ballast_bahu.png"), W, H)
    render_to(cam(C, "cam_junction", (jx + 4.6, 3.2, 1.9), (jx + 1.4, -1.8, 0.0), 32), os.path.join(PREV, "06_komponen_junction.png"), W, H)
    # thumbnail 240x180 per aset
    TW, TH = 240, 180
    thumbs = {
        "ID_1067_Track": cam(C, "th_track", (2.0, 2.0, 1.6), (0, -8, 0.1), 30),
        "ID_1067_RailLeft": cam(C, "th_raill", (-RO + 0.35, -3.2, 0.55), (-RO, -5.0, 0.25), 45),
        "ID_1067_RailRight": cam(C, "th_railr", (RO - 0.35, -3.2, 0.55), (RO, -5.0, 0.25), 45),
        "ID_1067_Sleepers": cam(C, "th_sleep", (1.2, -3.0, 1.2), (0.0, -5.0, 0.0), 35),
        "ID_1067_FastenersLeft": cam(C, "th_fl", (-RO + 0.30, -4.9, 0.45), (-RO, -5.4, 0.16), 45),
        "ID_1067_FastenersRight": cam(C, "th_fr", (RO - 0.30, -4.9, 0.45), (RO, -5.4, 0.16), 45),
        "ID_1067_MeshLibrary": cam(C, "th_lib", (jx + 4.6, 3.2, 1.9), (jx + 1.4, -1.8, 0.0), 32),
    }
    for asset, co in thumbs.items():
        render_to(co, os.path.join(IMPORT, asset, "thumbnail.jpg"), TW, TH, 48, "JPEG")
    bpy.data.collections["EXPORT"].hide_render = False

# ---------------------------------------------------------------------------------------------
# TAHAP 8: folder aset, config.txt, manifest
# ---------------------------------------------------------------------------------------------
# KUID: placeholder <kuid:CREATORID:100..106>, kecuali set_kuid.py sudah dijalankan (source/.kuid_state.json)
_KS = os.path.join(SRC, ".kuid_state.json")
_KSD = json.load(open(_KS)) if os.path.exists(_KS) else {}
CREATOR = str(_KSD.get("creator", "CREATORID"))
BASE_ID = int(_KSD.get("base", 100))
KUID_VER = int(_KSD.get("version", 0))
ASSETS = [  # folder, offset id, username
    ("ID_1067_MeshLibrary", 0, "ID Track 1067 Concrete PBR - Mesh Library"),
    ("ID_1067_Track", 1, "ID Track 1067 Concrete PBR"),
    ("ID_1067_RailLeft", 2, "ID Track 1067 Concrete PBR - Rail Left"),
    ("ID_1067_RailRight", 3, "ID Track 1067 Concrete PBR - Rail Right"),
    ("ID_1067_Sleepers", 4, "ID Track 1067 Concrete PBR - Sleepers"),
    ("ID_1067_FastenersLeft", 5, "ID Track 1067 Concrete PBR - Fasteners Left"),
    ("ID_1067_FastenersRight", 6, "ID Track 1067 Concrete PBR - Fasteners Right"),
    ("ID_1067_VarLibrary", 7, "ID Track 1067 Concrete PBR - Variant Library"),
] + [(f, 8 + i, un) for i, (f, c, pr, un) in enumerate(TRACK_VARIANTS[:5])] + [
    ("ID_1067_PointMachine_Kanan", 13, "ID Mesin Wesel BSG9 1067 - Kanan"),
    ("ID_1067_PointMachine_Kiri", 14, "ID Mesin Wesel BSG9 1067 - Kiri"),
] + [(f, 15 + i, un) for i, (f, c, pr, un) in enumerate(TRACK_VARIANTS[5:])]
DEPS = {}
def kuid(folder):
    off = [a[1] for a in ASSETS if a[0] == folder][0]
    if KUID_VER:
        return f"<kuid2:{CREATOR}:{BASE_ID + off}:{KUID_VER}>"
    return f"<kuid:{CREATOR}:{BASE_ID + off}>"

def tm(name):
    return name + ".trainzmesh"

def fmt_block(name, body, ind=0):
    pad = "  " * ind
    s = f"{pad}{name}\n{pad}{{\n"
    for item in body:
        if isinstance(item, tuple) and len(item) == 2 and isinstance(item[1], list):
            s += fmt_block(item[0], item[1], ind + 1)
        elif item == "":
            s += "\n"
        else:
            k, v = item
            s += f"{pad}  {k:<36}{v}\n"
    s += f"{pad}}}\n"
    return s

def tree(node, ind_name):
    return node

def lod(dist=None, sub=None, high=None, low=None, mesh=None, lod_length=None):
    body = []
    if lod_length is not None: body.append(("lod-length", lod_length))
    if sub is not None: body.append(("subdivisions", sub))
    if dist is not None: body.append(("lod-distance", dist))
    if mesh is not None: body.append(("mesh", f'"{mesh}"'))
    if high is not None: body.append(("high-detail", high))
    if low is not None: body.append(("low-detail", low))
    return body

NAME_PREFIX = "i7i7i7i7 - "  # awalan nama semua aset di Content Manager/Surveyor

def username(folder):
    return NAME_PREFIX + [a[2] for a in ASSETS if a[0] == folder][0]

def header(folder, kind, extra):
    lines = [("kuid", kuid(folder)), ("username", f'"{username(folder)}"'), ("kind", f'"{kind}"')]
    return lines + extra

def write_config(folder, top, blocks, kuids):
    s = ""
    for k, v in top:
        s += f"{k:<40}{v}\n"
    s += "\n"
    for name, body in blocks:
        s += fmt_block(name, body) + "\n"
    s += fmt_block("kuid-table", [(str(i), k) for i, k in enumerate(kuids)])
    DEPS[folder] = list(kuids)
    os.makedirs(os.path.join(IMPORT, folder), exist_ok=True)
    with open(os.path.join(IMPORT, folder, "config.txt"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write(s)

def mesh_entry(key, mesh, extra=(), lib="ID_1067_MeshLibrary"):
    return (key, [("mesh-asset", kuid(lib)), ("mesh", f'"{tm(mesh)}"')] + list(extra))

THUMB = ("thumbnails", [("default", [("width", 240), ("height", 180), ("image", '"thumbnail.jpg"')])])
PRIV_HIDDEN = ("privileges", [("permit-listing", 0)])
COMMON = [("trainz-build", "4.6"), ("category-class", '"TR"'), ("category-region", '"ID"'), ("category-era", '"1980s;1990s;2000s;2010s;2020s"')]

def rail_spline_cfg(side, folder, libf="ID_1067_MeshLibrary"):
    """Config spline rel (kind procedural-track, rail-left/right) dengan mesh dari pustaka libf."""
    top = header(folder, "procedural-track", [("istrack", 0)] + COMMON + [
        ("track-type", f'"rail-{side}"'), ("rail-width", f'{P["RAIL_HEAD_W"]:.3f}'),
        ("checkrail-body-length", f'{P["CHECKRAIL_BODY"]:.3f}'), ("wingrail-body-length", f'{P["WINGRAIL_BODY"]:.3f}'),
        ("blade-smallest-width", f'{P["BLADE_MIN_W"]:.3f}'), ("blade-taper-length", f'{P["BLADE_TAPER"]:.3f}'),
        ("enable-pfx-collisions", 0)])
    k = f"rail_{side}"
    mt = [mesh_entry(f"{k}-lod0", f"id1067_rail_{side}_lod0", lib=libf), mesh_entry(f"{k}-lod1", f"id1067_rail_{side}_lod1", lib=libf),
          mesh_entry(f"{k}-lod2", f"id1067_rail_{side}_lod2", lib=libf),
          mesh_entry("wingrail", f"id1067_wingrail_{side}", lib=libf), mesh_entry("checkrail", f"id1067_checkrail_{side}", lib=libf),
          mesh_entry("blade", f"id1067_blade_{side}", [("anim", f'"id1067_blade_{side}_scene.kin"'), ("animation-loop-speed", 0.25)], lib=libf),
          mesh_entry("blade_stretcher", "id1067_stretcher", [("anim", '"id1067_stretcher_scene.kin"'), ("animation-loop-speed", 0.25)], lib=libf)]
    rtree = lod(dist=400, high=lod(sub=2, dist=120, high=lod(sub=2, dist=15, high=lod(mesh=f"{k}-lod0"), low=lod(mesh=f"{k}-lod1")), low=lod(mesh=f"{k}-lod2")), low=[])
    blocks = [("mesh-table", mt), ("track", [("mesh-length", 6), ("adjust-cross-section-to-ground", 0), ("track-lod-tree", rtree)]), PRIV_HIDDEN, THUMB]
    write_config(folder, top, blocks, [kuid(libf)])

def stage_assets():
    log("== assets")
    lib = kuid("ID_1067_MeshLibrary")
    stats = json.load(open(os.path.join(WORK, "geo_stats.json")))
    names = sorted(stats.keys())
    # ---- Mesh library (kind mesh), mengikuti pola Procedural Track 4.6 - Library resmi
    ents = []
    for nm in names:
        lv = 2 if nm.endswith("lod2") else (1 if nm.endswith("lod1") else 0)
        ents.append((nm, [("mesh", f'"{tm(nm)}"'), ("auto-create", 1), ("lod-level", lv)]))
    top = header("ID_1067_MeshLibrary", "mesh", [("trainz-build", "4.6"), ("category-class", '"HM"'), ("category-region", '"ID"'),
                 ("category-era", '"1980s;1990s;2000s;2010s;2020s"'), ("mesh-table-lod-transition-distances", "0,0,0"),
                 ("description", '"Pustaka mesh bersama untuk ID Track 1067 Concrete PBR (rel R54 pendekatan visual, bantalan beton, penambat elastis, ballast). Tidak tampil di Surveyor."')])
    write_config("ID_1067_MeshLibrary", top, [("mesh-table", ents), THUMB, ("privileges", [("permit-listing", 0)])], [])
    # ---- Track utama (ballast)
    RO = P["RAIL_OFFSET"]
    top = header("ID_1067_Track", "procedural-track", [("istrack", 1)] + COMMON + [
        ("track-type", '"ballast"'), ("track-gauge", f'{P["GAUGE"]:.3f}'), ("check-gauge", f'{P["CHECK_GAUGE"]:.3f}'),
        # "straightest": bantalan wesel tegak lurus jalur lurus, seperti praktik wesel beton di lapangan
        ("sleepers-orientation", '"straightest"'), ("track-condition", "0.9"),
        ("description", '"Rel utama Indonesia 1067 mm: rel R54 (pendekatan visual), bantalan beton monoblok, penambat elastis tipe-e, ballast batu pecah. Material PBR m.pbrmetal. Mendukung procedural junction (lidah wesel, frog/wing rail, check rail)."')])
    track_tree = lod(dist=600, high=lod(sub=2, dist=150, high=lod(sub=2, mesh="track-lod0"), low=lod(mesh="track-lod1")), low=lod(mesh="track-lod2"))
    blocks = [("mesh-table", [mesh_entry("track-lod0", "id1067_track_lod0"), mesh_entry("track-lod1", "id1067_track_lod1"), mesh_entry("track-lod2", "id1067_track_lod2")]),
              ("track", [("mesh-length", f'{P["TRACK_MESH_LEN"]:.0f}'), ("adjust-cross-section-to-ground", 0), ("track-lod-tree", track_tree)]),
              THUMB,
              ("attached-splines", [
                  ("rail_left", [("lateral-offset", f"{-RO:.4f}"), ("use-same-direction", 1), ("spline-kuid", kuid("ID_1067_RailLeft")), ("visual-only", 1)]),
                  ("rail_right", [("lateral-offset", f"{RO:.4f}"), ("use-same-direction", 1), ("spline-kuid", kuid("ID_1067_RailRight")), ("visual-only", 1)]),
                  ("sleepers", [("lateral-offset", 0), ("use-same-direction", 1), ("spline-kuid", kuid("ID_1067_Sleepers")), ("visual-only", 1)]),
                  ("chairs_left", [("lateral-offset", f"{-RO:.4f}"), ("use-same-direction", 1), ("spline-kuid", kuid("ID_1067_FastenersLeft")), ("visual-only", 1)]),
                  ("chairs_right", [("lateral-offset", f"{RO:.4f}"), ("use-same-direction", 1), ("spline-kuid", kuid("ID_1067_FastenersRight")), ("visual-only", 1)]),
              ])]
    write_config("ID_1067_Track", top, blocks, [kuid(f) for f in ("ID_1067_MeshLibrary", "ID_1067_RailLeft", "ID_1067_RailRight",
                                                                  "ID_1067_Sleepers", "ID_1067_FastenersLeft", "ID_1067_FastenersRight")])
    # ---- Rel kiri/kanan
    for side, folder in (("left", "ID_1067_RailLeft"), ("right", "ID_1067_RailRight")):
        rail_spline_cfg(side, folder)
    # ---- Bantalan
    sp = P["SLEEPER_SPACING"]
    top = header("ID_1067_Sleepers", "procedural-track", [("istrack", 0)] + COMMON + [
        ("track-type", '"sleepers"'), ("sleeper-pitch", f'{P["SLEEPER_PITCH"]:.3f}'), ("enable-pfx-collisions", 0)])
    stree = lod(lod_length=2, high=lod(sub=P["SLEEPERS_PER_MESH"], mesh="sleeper_single"),
                low=lod(dist=150, high=lod(dist=80, high=lod(dist=30, high=lod(mesh="sleepers-lod0"), low=lod(mesh="sleepers-lod1")), low=lod(mesh="sleepers-lod2")), low=[]))
    blocks = [("mesh-table", [mesh_entry("sleepers-lod0", "id1067_sleepers_lod0"), mesh_entry("sleepers-lod1", "id1067_sleepers_lod1"),
                              mesh_entry("sleepers-lod2", "id1067_sleepers_lod2"), mesh_entry("sleeper_single", "id1067_sleeper_single")]),
              ("track", [("mesh-length", f'{P["SLEEPER_MESH_LEN"]:.1f}'), ("padding-length", f'{P["SLEEPER_PITCH"]:.3f}'),
                         ("spacing-length-before", f"{sp:.3f}"), ("spacing-length-after", f"{sp:.3f}"),
                         ("adjust-cross-section-to-ground", 0), ("dont-scale-mesh-to-fit-length", 0), ("track-lod-tree", stree)]),
              THUMB, PRIV_HIDDEN]
    write_config("ID_1067_Sleepers", top, blocks, [lib])
    # ---- Penambat (chairs) kiri/kanan
    for side, folder in (("left", "ID_1067_FastenersLeft"), ("right", "ID_1067_FastenersRight")):
        top = header(folder, "procedural-track", [("istrack", 0)] + COMMON + [("track-type", f'"chairs-{side}"'), ("enable-pfx-collisions", 0)])
        k = f"chairs-{side}"
        ctree = lod(lod_length=2, high=lod(dist=120, high=lod(sub=P["SLEEPERS_PER_MESH"], mesh="chair_single"), low=[]),
                    low=lod(dist=120, high=lod(dist=50, high=lod(dist=15, high=lod(mesh=f"{k}-lod0"), low=lod(mesh=f"{k}-lod1")), low=lod(mesh=f"{k}-lod2")), low=[]))
        blocks = [("mesh-table", [mesh_entry(f"{k}-lod0", f"id1067_fasteners_{side}_lod0"), mesh_entry(f"{k}-lod1", f"id1067_fasteners_{side}_lod1"),
                                  mesh_entry(f"{k}-lod2", f"id1067_fasteners_{side}_lod2"), mesh_entry("chair_single", f"id1067_fastener_single_{side}"),
                                  mesh_entry("blade_slidechair", f"id1067_slidechair_{side}")]),
                  ("track", [("mesh-length", f'{P["SLEEPER_MESH_LEN"]:.1f}'), ("padding-length", f'{P["SLEEPER_PITCH"]:.3f}'),
                             ("spacing-length-before", f"{sp:.3f}"), ("spacing-length-after", f"{sp:.3f}"),
                             ("adjust-cross-section-to-ground", 0), ("dont-scale-mesh-to-fit-length", 0), ("track-lod-tree", ctree)]),
                  PRIV_HIDDEN, THUMB]
        write_config(folder, top, blocks, [lib])
    stage_assets_extra()
    stage_assets_extra2()
    stage_assets_cond()
    # ---- manifest
    with open(os.path.join(PKG, "asset_manifest.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["folder", "kuid", "kind", "track-type", "username", "dependensi (kuid-table)", "catatan"])
        info = {"ID_1067_MeshLibrary": ("mesh", "-", "Berisi semua FBX + 6 tekstur PNG + texture.txt"),
                "ID_1067_Track": ("procedural-track", "ballast", "Aset yang dipilih di Surveyor (istrack 1)"),
                "ID_1067_RailLeft": ("procedural-track", "rail-left", "Rel + wingrail/checkrail/blade/stretcher"),
                "ID_1067_RailRight": ("procedural-track", "rail-right", "Rel + wingrail/checkrail/blade/stretcher"),
                "ID_1067_Sleepers": ("procedural-track", "sleepers", "Bantalan + sleeper_single"),
                "ID_1067_FastenersLeft": ("procedural-track", "chairs-left", "Penambat + chair_single + blade_slidechair"),
                "ID_1067_FastenersRight": ("procedural-track", "chairs-right", "Penambat + chair_single + blade_slidechair")}
        info.update(INFO_EXTRA)
        for folder, off, un in ASSETS:
            deps = DEPS.get(folder, [])
            k_, tt, note = info[folder]
            wr.writerow([folder, kuid(folder), k_, tt, username(folder), " ".join(deps) or "(tidak ada)", note])
    log("config + manifest ditulis")

# ---------------------------------------------------------------------------------------------
# TAHAP 9: pemeriksaan geometri di Blender (hasil ke work/blender_checks.json; laporan oleh validate_package.py)
# ---------------------------------------------------------------------------------------------
def _section_x(me, zq, inner_sgn, y=0.0, tol=1e-5):
    """x potong penampang mesh di bidang y pada ketinggian zq (interpolasi edge). inner_sgn +1 = ambil x terbesar."""
    best = None
    for e in me.edges:
        a, b = me.vertices[e.vertices[0]].co, me.vertices[e.vertices[1]].co
        if abs(a.y - y) > tol or abs(b.y - y) > tol or a.z == b.z or (a.z - zq) * (b.z - zq) > 0:
            continue
        x = a.x + (zq - a.z) / (b.z - a.z) * (b.x - a.x)
        if best is None or x * inner_sgn > best * inner_sgn:
            best = x
    return best

def _section_z(me, xq, y=0.0, tol=1e-5):
    """Semua z potong penampang mesh di bidang y pada x = xq."""
    out = []
    for e in me.edges:
        a, b = me.vertices[e.vertices[0]].co, me.vertices[e.vertices[1]].co
        if abs(a.y - y) > tol or abs(b.y - y) > tol or a.x == b.x or (a.x - xq) * (b.x - xq) > 0:
            continue
        out.append(a.z + (xq - a.x) / (b.x - a.x) * (b.z - a.z))
    return out

def _interp(pts, x):
    """Interpolasi linear z(x) dari daftar (x, z) terurut naik menurut x."""
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return z0 if x1 == x0 else z0 + (x - x0) / (x1 - x0) * (z1 - z0)
    return pts[-1][1]

def geo_checks_a0():
    """Pengukuran tambahan batch A0 (AUDIT_LANJUTAN.md). Hanya mengukur; batas lulus/gagal ada di validate_package.py."""
    out = {}
    RO = P["RAIL_OFFSET"]
    ob = bpy.data.objects
    # V1: gauge per LOD lewat interpolasi edge (rel kanan memakai mesh yang sama, dicerminkan oleh lateral-offset)
    zq = P["RAIL_TOP"] - 0.014
    out["gauge_lod"] = {}
    for n in (0, 1, 2):
        me = ob[f"id1067_rail_left_lod{n}"].data
        xin_l, xin_r = _section_x(me, zq, +1), _section_x(me, zq, -1)
        out["gauge_lod"][str(n)] = None if xin_l is None or xin_r is None else round((RO + xin_r) - (-RO + xin_l), 6)
    # V2: puncak rel semua komponen
    out["rail_top_by_mesh"] = {nm: round(max(v.co.z for v in ob[nm].data.vertices), 6)
                               for nm in ("id1067_rail_left_lod0", "id1067_rail_left_lod1", "id1067_rail_left_lod2",
                                          "id1067_blade_left", "id1067_blade_right", "id1067_checkrail_left",
                                          "id1067_checkrail_right", "id1067_wingrail_left", "id1067_wingrail_right") if nm in ob}
    # V5/V7/V21: ukuran bantalan pertama di mesh LOD0 (pusat y = -W_BOT/2)
    sl = ob["id1067_sleepers_lod0"].data
    V = [v.co.copy() for v in sl.vertices if -0.30 <= v.co.y <= 0.01]
    zbot = min(v.z for v in V)
    seat_top = max(v.z for v in V)   # dudukan rel = bagian tertinggi (tengah selalu lebih rendah atau sama)
    top_by_x = {}
    for v in V:
        k = round(abs(v.x), 4)
        top_by_x[k] = max(top_by_x.get(k, -9), v.z)
    top_pts = sorted(top_by_x.items())
    mid_top = top_pts[0][1]
    flat = [x for x, z in top_pts if abs(z - seat_top) < 1e-5]
    xs_seat = min(flat)
    def ywidth(xsel, zsel):
        ys = [v.y for v in V if abs(abs(v.x) - xsel) < 1e-4 and abs(v.z - zsel) < 1e-5]
        return round(max(ys) - min(ys), 5) if ys else None
    out["sleeper"] = {
        "h_seat": round(seat_top - zbot, 5), "h_mid": round(mid_top - zbot, 5),
        "top_z_seat": round(seat_top, 5), "top_z_mid": round(mid_top, 5), "bot_z": round(zbot, 5),
        "seat_flat_from_abs_x": round(xs_seat, 4), "seat_flat_to_abs_x": round(max(flat), 4),
        "top_flat_w_seat": ywidth(xs_seat, seat_top), "bot_w_seat": ywidth(xs_seat, zbot),
        "bot_w_mid": ywidth(top_pts[0][0], zbot), "top_flat_w_mid": ywidth(top_pts[0][0], mid_top),
    }
    # V14/V15/V16/V20: penambat (mesh lokal rel: pusat rel di x = 0), bantalan pertama
    fm = ob["id1067_fasteners_left_lod0"].data
    uvl = fm.uv_layers.active.data
    yc = -P["SLEEPER_W_BOT"] / 2
    parts = {"clip": set(), "shoulder": set(), "pad": set(), "misc": set()}
    for p in fm.polygons:
        cy = sum(fm.vertices[i].co.y for i in p.vertices) / len(p.vertices)
        if not (-0.30 <= cy <= 0.01):
            continue
        u = sum(uvl[li].uv.x for li in p.loop_indices) / len(p.loop_indices)
        part = next(k for k, (u0, u1) in FAST_U.items() if u < u1 + 1e-6)
        parts[part].update(p.vertices)
    co = lambda s: [fm.vertices[i].co for i in s]
    rail0 = ob["id1067_rail_left_lod0"].data
    foot_cache = {}
    def foot_top(ax):
        k = round(ax, 4)
        if k not in foot_cache:
            zs = [z for z in _section_z(rail0, k) if z < P["RAIL_BASE"] + 0.04]
            foot_cache[k] = max(zs) if zs else None
        return foot_cache[k]
    # V14: kaki klip menekan bibir insulator (bukan baja kaki rel). Atas bibir diambil dari vertex mesh.
    F = FAST
    lip_top = [(abs(c.x), c.z) for c in co(parts["pad"])
               if F["LIP_X"][0] - 0.001 < abs(c.x) < F["LIP_X"][1] + 0.001 and F["LIP_Y"][0] - 0.001 < c.y - yc < F["LIP_Y"][1] + 0.001
               and foot_top(min(abs(c.x), 0.0699)) is not None and c.z > foot_top(min(abs(c.x), 0.0699)) + 0.002]
    gaps = []
    if lip_top:
        (xa, za), (xb, zb) = min(lip_top), max(lip_top)
        lip_at = lambda ax: za + (zb - za) * (ax - xa) / (xb - xa) if xb > xa else za
        gaps = [c.z - lip_at(abs(c.x)) for c in co(parts["clip"])
                if xa + 0.002 < abs(c.x) < xb - 0.002 and F["LIP_Y"][0] < c.y - yc < F["LIP_Y"][1]]
    foot_gaps = [c.z - foot_top(abs(c.x)) for c in co(parts["clip"]) if abs(c.x) < 0.069 and foot_top(abs(c.x)) is not None]
    allv = co(parts["clip"] | parts["shoulder"] | parts["pad"] | parts["misc"])
    out["fastener"] = {
        "clip_toe_gap_m": round(min(gaps), 5) if gaps else None,
        "clip_toe_to_rail_foot_m": round(min(foot_gaps), 5) if foot_gaps else None,
        "lip_found": bool(lip_top),
        "clip_outer_x_m": round(max(abs(c.x) for c in co(parts["clip"])), 5),
        "clip_top_above_sleeper_m": round(max(c.z for c in co(parts["clip"])) - P["SLEEPER_TOP"], 5),
        "shoulder_min_z": round(min(c.z for c in co(parts["shoulder"])), 5),
        "max_abs_dy_m": round(max(abs(c.y - yc) for c in allv), 5),
        "sleeper_top_half_flat_m": round(P["SLEEPER_W_TOP"] / 2 - 0.012, 5),
    }
    # V8-V12, V17: profil ballast (data) dibandingkan dengan permukaan atas bantalan dan stang mesin wesel
    rod_bot = None
    pms = os.path.join(WORK, "pm_stats.json")
    if os.path.exists(pms):
        pm = json.load(open(pms))
        rods = [m["bbox"][2] for n, m in pm.get("meshes", {}).items() if n.endswith("_rod")]
        rod_bot = min(rods) if rods else None
    prof_out = {}
    for prof, lods in BALLAST_PROFILES.items():
        pts = sorted((abs(x), z) for x, z in lods[0])
        zmax = max(z for _, z in pts)
        crest = max(x for x, z in pts if z >= zmax - 0.005)
        outer = sorted(lods[0])  # dari kaki (x paling negatif) ke tengah
        steep = 0.0
        for (x0, z0), (x1, z1) in zip(outer, outer[1:]):
            if abs(x0) > crest - 1e-6 and x1 != x0:
                steep = max(steep, (z1 - z0) / (x1 - x0))
        margin = min(_interp(top_pts, x / 100.0) - _interp(pts, x / 100.0) for x in range(0, 96))
        crib_between = max(_interp(pts, x / 100.0) for x in range(0, int((RO + 0.1) * 100) + 1))
        prof_out[prof] = {"crib_center_z": round(_interp(pts, 0.0), 4), "crest_abs_x": round(crest, 3),
                          "shoulder_w_m": round(crest - P["SLEEPER_LEN"] / 2, 3),
                          "steepest_slope_1_to": round(1.0 / steep, 2) if steep > 0 else None,
                          "toe_half_w_m": round(max(x for x, _ in pts), 3),
                          "min_margin_below_sleeper_top_m": round(margin, 4),
                          "max_z_between_rails": round(crib_between, 4)}
    out["ballast_profiles"] = prof_out
    out["pm_rod_bottom_z"] = rod_bot
    out["params"] = {k: P[k] for k in ("GAUGE", "RAIL_TOP", "RAIL_BASE", "SLEEPER_TOP", "SLEEPER_H", "SLEEPER_H_MID",
                                       "SLEEPER_W_TOP", "SLEEPER_W_BOT", "SLEEPER_W_BOT_MID", "SLEEPER_PITCH", "SLEEPER_SPACING", "SLEEPER_LEN",
                                       "CRIB_Z", "RAIL_PIECE", "U_RAIL")}
    out["params"]["WOOD_SPACING"] = WOOD["SPACING"]
    return out

def stage_validate():
    log("== validate (geometri)")
    res = {}
    RO = P["RAIL_OFFSET"]
    me = bpy.data.objects["id1067_rail_left_lod0"].data
    zg = P["RAIL_BASE"] + 0.145  # titik ukur gauge 14 mm di bawah permukaan atas
    xs = [v.co.x for v in me.vertices if abs(v.co.z - zg) < 1e-4]
    inner_left = -RO + max(xs)
    inner_right = RO + min(xs)
    res["gauge_measured_m"] = round(inner_right - inner_left, 5)
    res["gauge_ok"] = abs(res["gauge_measured_m"] - P["GAUGE"]) < 1e-4
    res["rail_center_offset_m"] = round(RO, 5)
    res["rail_top_z"] = round(max(v.co.z for v in me.vertices), 5)
    # kontinuitas ujung: profil di y=0 dan y=-L harus identik (tanpa celah/beda tinggi)
    seam = {}
    for nm, L in (("id1067_rail_left_lod0", P["RAIL_PIECE"]), ("id1067_rail_left_lod1", P["RAIL_PIECE"]), ("id1067_rail_left_lod2", 2 * P["RAIL_PIECE"]),
                  ("id1067_track_lod0", 3.0), ("id1067_track_lod1", 6.0), ("id1067_track_lod2", 12.0)):
        m = bpy.data.objects[nm].data
        a = sorted((round(v.co.x, 5), round(v.co.z, 5)) for v in m.vertices if abs(v.co.y) < 1e-5)
        b = sorted((round(v.co.x, 5), round(v.co.z, 5)) for v in m.vertices if abs(v.co.y + L) < 1e-5)
        seam[nm] = (a == b and len(a) > 0)
    res["end_profiles_match"] = seam
    # normal: semua face harus menghadap keluar -> cek sederhana: face atas rel menghadap +Z
    me0 = bpy.data.objects["id1067_rail_left_lod0"].data
    top = [p for p in me0.polygons if p.center.z > P["RAIL_TOP"] - 0.002]
    res["rail_top_faces_up"] = all(p.normal.z > 0.5 for p in top) and len(top) > 0
    bal = bpy.data.objects["id1067_track_lod0"].data
    res["ballast_faces_up"] = all(p.normal.z > 0 for p in bal.polygons)
    sl = bpy.data.objects["id1067_sleepers_lod0"].data
    res["sleeper_top_faces_up"] = all(p.normal.z > 0.5 for p in sl.polygons if p.center.z > P["SLEEPER_TOP"] - 0.04 and abs(p.normal.z) > 0.5)
    # segmentasi rel LOD0 (target ~5 cm)
    ys = sorted(set(round(v.co.y, 4) for v in me0.vertices))
    res["rail_lod0_segment_m"] = round(min(abs(ys[i + 1] - ys[i]) for i in range(len(ys) - 1)), 4)
    ck = bpy.data.objects["id1067_checkrail_left"].data
    ys = sorted(set(round(v.co.y, 4) for v in ck.vertices if -P["CHECKRAIL_BODY"] <= v.co.y <= 0))
    res["checkrail_body_segment_m"] = round(max(abs(ys[i + 1] - ys[i]) for i in range(len(ys) - 1)), 4)
    bl = bpy.data.objects["id1067_blade_left"].data
    ys = sorted(set(round(v.co.y, 4) for v in bl.vertices))
    res["blade_max_segment_m"] = round(max(abs(ys[i + 1] - ys[i]) for i in range(len(ys) - 1)), 4)
    res["blade_length_m"] = round(-min(ys), 4)
    # lebar ujung lidah
    tipz = P["RAIL_BASE"] + 0.159
    tip = [v.co.x for v in bl.vertices if abs(v.co.y + P["BLADE_LEN"]) < 1e-4 and v.co.z > P["RAIL_BASE"] + 0.12]
    res["blade_tip_head_width_m"] = round(max(tip) - min(tip), 4)
    # z-fighting: permukaan horizontal yang berimpit antar komponen
    planes = {}
    for nm in ("id1067_sleepers_lod0", "id1067_fasteners_left_lod0", "id1067_rail_left_lod0", "id1067_track_lod0"):
        m = bpy.data.objects[nm].data
        planes[nm] = sorted(set(round(p.center.z, 4) for p in m.polygons if abs(p.normal.z) > 0.999))
    res["horizontal_planes"] = planes
    # UV & material per mesh
    uvs = {}
    for ob in bpy.data.collections["EXPORT"].objects:
        if ob.type == "MESH":
            uvs[ob.name] = {"uv_layers": len(ob.data.uv_layers), "materials": [m.name for m in ob.data.materials],
                            "ngons_before_triangulate": sum(1 for p in ob.data.polygons if len(p.vertices) > 4),
                            "zero_area_faces": sum(1 for p in ob.data.polygons if p.area < 1e-10)}
    res["meshes"] = uvs
    # animasi
    an = {}
    for ob in bpy.data.collections["EXPORT"].objects:
        if ob.type == "EMPTY" and ob.animation_data and ob.animation_data.action:
            sc = scene()
            vals = []
            for fr in (1, 76, 151):
                sc.frame_set(fr)
                vals.append([round(math.degrees(ob.matrix_world.to_euler().z), 3), round(ob.matrix_world.translation.x, 4)])
            an[ob.name] = vals
    scene().frame_set(1)
    res["animations"] = an
    res.update(geo_checks_a0())
    with open(os.path.join(WORK, "blender_checks.json"), "w") as f:
        json.dump(res, f, indent=1)
    log("blender_checks.json ditulis:", json.dumps({k: v for k, v in res.items() if k not in ("meshes", "horizontal_planes")}))

# ---------------------------------------------------------------------------------------------
# =============================================================================================
# TAMBAHAN 1: varian ballast (Baru / Lama, profil Tinggi) -> ID_1067_VarLibrary + 5 aset track
# =============================================================================================
def _u8(a):
    return np.clip(np.round(a * 255.0), 0, 255).astype(np.uint8)

def _top(a):
    return np.flipud(a)

def write_textxt(folder, fn, kind):
    lines = ["Primary=" + fn]
    if kind in ("normal_h", "param"):
        lines.append("Alpha=" + fn)
    lines.append("Tile=st")
    if kind.startswith("normal"):
        lines += ["NormalMapHint=normalmap", "UsageHint=normal"]
    else:
        lines.append("UsageHint=" + ("albedo" if kind == "albedo" else "parameter"))
    with open(os.path.join(folder, fn.replace(".png", ".texture.txt")), "w", newline="\r\n") as f:
        f.write("\n".join(lines) + "\n")

def png_set_ballast(npz, folder, prefix):
    bb = {k: v.astype(np.float32) for k, v in np.load(os.path.join(WORK, npz)).items()}
    S = bb["albedo"].shape[0]
    nrm4 = np.concatenate([bb["normal"][..., :3], (0.55 + 0.45 * np.clip(bb["height"][..., 0], 0, 1))[..., None]], axis=2)
    bp = np.zeros((S, S, 4), np.float32)
    bp[..., 1] = np.clip(bb["rough"][..., 0], 0.5, 1.0)
    bp[..., 2] = np.clip(0.35 + 0.65 * bb["ao"][..., 0], 0, 1)
    out = {"albedo": (_u8(to_srgb(bb["albedo"][..., :3])), "albedo"), "normal": (_u8(nrm4), "normal_h"), "parameters": (_u8(bp), "param")}
    for k, (arr, kind) in out.items():
        fn = f"{prefix}_{k}.png"
        write_png(os.path.join(folder, fn), _top(arr))
        write_textxt(folder, fn, kind)

def png_set_far(npz, folder, prefix):
    ff = {k: v.astype(np.float32) for k, v in np.load(os.path.join(WORK, npz)).items()}
    h, w = ff["albedo"].shape[:2]
    par = np.zeros((h, w, 4), np.float32)
    par[..., 1] = np.clip(ff["rough"][..., 0], 0.04, 1.0)
    par[..., 2] = np.clip(0.30 + 0.70 * ff["ao"][..., 0], 0, 1)
    par[..., 3] = np.clip(ff["metal"][..., 0], 0, 1)
    out = {"albedo": (_u8(to_srgb(ff["albedo"][..., :3])), "albedo"), "normal": (_u8(ff["normal"][..., :3]), "normal"), "parameters": (_u8(par), "param")}
    for k, (arr, kind) in out.items():
        fn = f"{prefix}_{k}.png"
        write_png(os.path.join(folder, fn), _top(arr))
        write_textxt(folder, fn, kind)

def img_file(folder, fn, kind):
    key = os.path.join(folder, fn)
    im = next((i for i in bpy.data.images if i.filepath and os.path.normcase(bpy.path.abspath(i.filepath)) == os.path.normcase(key)), None)
    if im is None:
        im = bpy.data.images.load(key, check_existing=False)
        im.name = fn
    im.colorspace_settings.name = "sRGB" if kind == "albedo" else "Non-Color"
    if kind == "param":
        im.alpha_mode = "CHANNEL_PACKED"
    im.reload()
    return im

def pbr_material(name, folder, prefix):
    """Material ekspor m.pbrmetal generik (struktur node sama dengan export_material agar material_mode berlaku)."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (600, 0)
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled"); bs.name = "BSDF"; bs.location = (250, 0)
    a = nt.nodes.new("ShaderNodeTexImage"); a.name = "ALBEDO"; a.image = img_file(folder, prefix + "_albedo.png", "albedo"); a.location = (-400, 300)
    p = nt.nodes.new("ShaderNodeTexImage"); p.name = "PARAM"; p.image = img_file(folder, prefix + "_parameters.png", "param"); p.location = (-400, 0)
    nrm = nt.nodes.new("ShaderNodeTexImage"); nrm.name = "NORMAL"; nrm.image = img_file(folder, prefix + "_normal.png", "normal"); nrm.location = (-400, -300)
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.name = "NMAP"; nm.space = "TANGENT"; nm.location = (-100, -300)
    sp = nt.nodes.new("ShaderNodeSeparateColor"); sp.name = "SPLIT"; sp.location = (-100, 0)
    nt.links.new(a.outputs["Color"], bs.inputs["Base Color"])
    nt.links.new(nrm.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    nt.links.new(bs.outputs[0], out.inputs["Surface"])
    material_mode(m, "preview")
    return m

def mesh_stats(ob, desc):
    me = ob.data
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    return {"desc": desc, "tris": sum(len(p.vertices) - 2 for p in me.polygons), "verts": len(me.vertices),
            "uv_layers": len(me.uv_layers), "materials": [m.name for m in me.materials],
            "bbox": [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4), round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)]}

FAR_VARIANTS = ("standar", "baru", "lama", "kotor", "tanah", "lumpur", "rumput", "relkarat", "relbaru")
# strip LOD jauh -> (region rel, warna ballast). Default: rail_regions.npz + ballast dengan nama yang sama.
#   kotor: bantalan dari atlas kotor (tex_extra); relkarat/relbaru/rumput: rel dari tex_rail_cond.
FAR_SRC = {"kotor": ("rail_regions_kotor.npz", "standar"), "relkarat": ("rail_regions_karat.npz", "standar"),
           "relbaru": ("rail_regions_baru.npz", "baru"), "rumput": ("rail_regions_karat.npz", "rumput")}

def stage_tex_variants():
    """Bake tile batu varian. Strip LOD jauh dibake di tahap tex_far_var (berikutnya di STAGES)."""
    for c in ("baru", "lama", "tanah", "lumpur", "rumput"):
        stage_tex_ballast(c)

def var_mesh_name(c, prof, lod):
    return f"id1067v_{c}_{prof}_lod{lod}"

# mesh ballast varian kondisi (profil normal): kunci -> (warna tile batu, strip LOD jauh)
COND_BALLAST = {"tanah": ("tanah", "tanah"), "lumpur": ("lumpur", "lumpur"), "rumput": ("rumput", "rumput"),
                "relkarat": ("standar", "relkarat"), "relbaru": ("baru", "relbaru")}

def stage_variants():
    log("== variants")
    os.makedirs(VARLIB, exist_ok=True)
    for f in os.listdir(VARLIB):
        if f.lower().endswith((".fbx", ".png", ".texture.txt")):
            os.remove(os.path.join(VARLIB, f))
    colors = sorted(set(c for _, c, _, _ in TRACK_VARIANTS))
    mats = {}
    for c in colors:
        png_set_ballast(ballast_npz(c), VARLIB, f"id1067v_ballast_{c}")
        png_set_far(f"far_{c}.npz", VARLIB, f"id1067v_far_{c}")
        mats[c] = (pbr_material(f"id1067v_ballast_{c}.m.pbrmetal", VARLIB, f"id1067v_ballast_{c}"),
                   pbr_material(f"id1067v_far_{c}.m.pbrmetal", VARLIB, f"id1067v_far_{c}"))
    clear_collection("EXPORT_VAR")
    C = coll("EXPORT_VAR")
    stats, seams = {}, {}
    for folder, c, prof, un in TRACK_VARIANTS:
        mb_, mf_ = mats[c]
        for lod in (0, 1, 2):
            nm = var_mesh_name(c, prof, lod)
            o = build_ballast(lod, prof, far_full=True).build(nm, [mb_, mf_] if lod > 0 else [mb_], C)
            stats[nm] = mesh_stats(o, f"Ballast {BALLAST_COLORS[c]['label']} / profil {prof} LOD{lod}")
            L = {0: 3.0, 1: 6.0, 2: 12.0}[lod]
            a = sorted((round(v.co.x, 5), round(v.co.z, 5)) for v in o.data.vertices if abs(v.co.y) < 1e-5)
            b = sorted((round(v.co.x, 5), round(v.co.z, 5)) for v in o.data.vertices if abs(v.co.y + L) < 1e-5)
            seams[nm] = (a == b and len(a) > 0)
    # Track_BantalanKotor: ballast standar profil normal, strip LOD jauh dari atlas bantalan kotor
    png_set_far("far_kotor.npz", VARLIB, "id1067v_far_kotor")
    mats["kotor"] = (mats["standar"][0], pbr_material("id1067v_far_kotor.m.pbrmetal", VARLIB, "id1067v_far_kotor"))
    for lod in (0, 1, 2):
        nm = var_mesh_name("kotor", "normal", lod)
        o = build_ballast(lod, "normal", far_full=True).build(nm, list(mats["kotor"]) if lod > 0 else [mats["kotor"][0]], C)
        stats[nm] = mesh_stats(o, f"Ballast standar / profil normal LOD{lod}, strip jauh bantalan kotor")
        L = {0: 3.0, 1: 6.0, 2: 12.0}[lod]
        a = sorted((round(v.co.x, 5), round(v.co.z, 5)) for v in o.data.vertices if abs(v.co.y) < 1e-5)
        b = sorted((round(v.co.x, 5), round(v.co.z, 5)) for v in o.data.vertices if abs(v.co.y + L) < 1e-5)
        seams[nm] = (a == b and len(a) > 0)
    # varian kondisi: tile batu dan strip LOD jauh sendiri (COND_BALLAST)
    npng = len(colors) * 6 + 3
    for key, (bc, fk) in COND_BALLAST.items():
        if bc not in mats:
            png_set_ballast(ballast_npz(bc), VARLIB, f"id1067v_ballast_{bc}")
            mats[bc] = (pbr_material(f"id1067v_ballast_{bc}.m.pbrmetal", VARLIB, f"id1067v_ballast_{bc}"), None)
            npng += 3
        png_set_far(f"far_{fk}.npz", VARLIB, f"id1067v_far_{fk}")
        npng += 3
        mats[key] = (mats[bc][0], pbr_material(f"id1067v_far_{fk}.m.pbrmetal", VARLIB, f"id1067v_far_{fk}"))
        for lod in (0, 1, 2):
            nm = var_mesh_name(key, "normal", lod)
            o = build_ballast(lod, "normal", far_full=True).build(nm, list(mats[key]) if lod > 0 else [mats[key][0]], C)
            stats[nm] = mesh_stats(o, f"Varian kondisi {key}: ballast {BALLAST_COLORS[bc]['label']} / profil normal LOD{lod}, strip jauh {fk}")
            L = {0: 3.0, 1: 6.0, 2: 12.0}[lod]
            a = sorted((round(v.co.x, 5), round(v.co.z, 5)) for v in o.data.vertices if abs(v.co.y) < 1e-5)
            b = sorted((round(v.co.x, 5), round(v.co.z, 5)) for v in o.data.vertices if abs(v.co.y + L) < 1e-5)
            seams[nm] = (a == b and len(a) > 0)
    allm = set(x for pair in mats.values() for x in pair if x is not None)
    for m in allm:
        material_mode(m, "export")
    for ob in C.objects:
        export_fbx(ob, VARLIB)
    for m in allm:
        material_mode(m, "preview")
    with open(os.path.join(WORK, "var_stats.json"), "w") as f:
        json.dump({"meshes": stats, "seams": seams}, f, indent=1)
    log(f"variants: {len(stats)} FBX + {npng} PNG")

RAIL_LIB_PREFIX = ("id1067_rail_", "id1067_wingrail_", "id1067_checkrail_", "id1067_blade_", "id1067_stretcher")

def stage_cond_libs():
    """Pustaka rel kondisi: salinan byte-per-byte FBX rel/wingrail/checkrail/lidah/stretcher dari MeshLibrary
    (FBX hanya menyebut nama file tekstur, path_mode STRIP) + atlas rel kondisi dengan nama file yang sama."""
    log("== cond_libs")
    names = sorted(n for n in json.load(open(os.path.join(WORK, "geo_stats.json"))) if n.startswith(RAIL_LIB_PREFIX))
    ff = {k: v.astype(np.float32) for k, v in np.load(os.path.join(WORK, "far_strip.npz")).items()}
    for cond in RAIL_COND:
        folder = os.path.join(IMPORT, RAIL_COND_ASSETS[cond][0])
        os.makedirs(folder, exist_ok=True)
        for f in os.listdir(folder):
            if f.lower().endswith((".fbx", ".png", ".texture.txt")):
                os.remove(os.path.join(folder, f))
        for nm in names:
            shutil.copyfile(os.path.join(LIB, nm + ".fbx"), os.path.join(folder, nm + ".fbx"))
        rr = {k: v.astype(np.float32) for k, v in np.load(os.path.join(WORK, f"rail_regions_{cond}.npz")).items()}
        write_rail_atlas(rr, ff, folder)
    with open(os.path.join(WORK, "cond_libs.json"), "w") as f:
        json.dump({"parts": names, "conds": list(RAIL_COND)}, f, indent=1)
    log(f"cond_libs: {len(RAIL_COND)} pustaka x {len(names)} FBX")

# =============================================================================================
# TAMBAHAN 2: mesin wesel elektrik (pendekatan visual Siemens BSG 9) sebagai kind "mojunction"
#   badan diam (mode0 = mode1) + stang beranimasi 122,5 mm (salah satu langkah BSG 9), lihat TAMBAHAN 3
# =============================================================================================
PM_TEX = 1024
PM_TRACKSIDE = 1.75          # jarak titik pusat mesin dari sumbu jalur (m)
PM_THROW = 0.1225            # langkah stang (brosur Siemens BSG 9: 94 / 122,5 / 132 / 163 mm)
PM_REG = {"yellow": (0.75, 1.0), "galv": (0.50, 0.75), "iron": (0.25, 0.50), "misc": (0.0, 0.25)}
PM_FOLDERS = {1: "ID_1067_PointMachine_Kanan", -1: "ID_1067_PointMachine_Kiri"}
# animasi stang (30 fps, standar Trainz): 120 frame = 4,0 s, sama dengan durasi suara id1067_pm_throw.wav
PM_THROW_TIME = 4.0          # detik; script membaca nilai ini dari extensions (throw-time-<creator>)
PM_ANIM_UNLOCK = 12          # 0,4 s: motor mulai berputar, kunci dilepas, stang belum bergeser
PM_ANIM_LOCK = 108           # 3,6 s: stang sampai di posisi akhir, penguncian
PM_ANIM_END = 120            # 4,0 s: motor berhenti (frame tujuan posisi terbalik)
PM_ANIM_HOLD = 124           # frame tahan sesudah END
PM_WAV = "id1067_pm_throw.wav"
PM_SCRIPT = "id1067_pointmachine.gs"
PM_CLASS = "ID1067PointMachine"
PM_SOUND_TRIGGER = "pm_throw"  # nama trigger soundscript yang diputar script (PlaySoundScriptEvent)

def mat_pm_yellow():
    m, nb = new_mat("pm_yellow")
    u, v, _ = nb.sep(nb.coords("Object"))
    rust = load_src(SRC_RUST, "src_rust")
    pv = nb.xyz(nb.m("MULTIPLY", u, 1.2), nb.m("MULTIPLY", v, 0.3), 0.0)
    chip = nb.smooth(nb.noise(pv, 22.0, 7.0, 0.65), 0.64, 0.70)
    grime = nb.noise(pv, 3.0, 3.0, 0.5)
    fine = nb.noise(pv, 300.0, 3.0, 0.5)
    paint = nb.cmul(nb.rgb((0.80, 0.47, 0.012)), nb.mix(grime, nb.rgb((0.78, 0.76, 0.72)), nb.rgb((1.0, 1.0, 1.0))))
    chipc = nb.cmul(nb.tex(rust, nb.xyz(nb.m("MULTIPLY", u, 2.0), nb.m("MULTIPLY", v, 0.5), 0.0)), nb.rgb((0.55, 0.55, 0.55)))
    alb = nb.mix(chip, paint, chipc)
    rough = nb.lerp(chip, nb.m("ADD", 0.42, nb.m("MULTIPLY", grime, 0.18)), 0.85)
    height = nb.m("ADD", nb.m("MULTIPLY", nb.m("SUBTRACT", 1.0, chip), 0.6), nb.m("MULTIPLY", fine, 0.15))
    bump = nb.n("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.3; bump.inputs["Distance"].default_value = 0.0004
    nb.L(height, bump.inputs["Height"])
    nb.setup_passes(alb, rough, 0.0, height=height, normal=bump.outputs["Normal"])
    return m

def mat_pm_galv():
    m, nb = new_mat("pm_galv")
    u, v, _ = nb.sep(nb.coords("Object"))
    pv = nb.xyz(nb.m("MULTIPLY", u, 1.2), nb.m("MULTIPLY", v, 0.3), 0.0)
    spang = nb.voronoi(pv, 60.0, "Color")
    sp = nb.lum(spang)
    dirt = nb.smooth(nb.noise(pv, 5.0, 4.0, 0.6), 0.58, 0.72)
    fine = nb.noise(pv, 250.0, 3.0, 0.5)
    galv = nb.mix(sp, nb.rgb((0.50, 0.505, 0.51)), nb.rgb((0.62, 0.625, 0.63)))
    alb = nb.mix(nb.m("MULTIPLY", dirt, 0.7), galv, nb.rgb((0.12, 0.105, 0.09)))
    rough = nb.lerp(dirt, nb.m("ADD", 0.30, nb.m("MULTIPLY", sp, 0.15)), 0.80)
    metal = nb.m("LESS_THAN", dirt, 0.5)   # biner: galvanis logam, kotoran non-logam
    height = nb.m("ADD", nb.m("MULTIPLY", sp, 0.2), nb.m("MULTIPLY", fine, 0.2))
    bump = nb.n("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.1; bump.inputs["Distance"].default_value = 0.0003
    nb.L(height, bump.inputs["Height"])
    nb.setup_passes(alb, rough, metal, height=height, normal=bump.outputs["Normal"])
    return m

def mat_pm_iron():
    m, nb = new_mat("pm_iron")
    u, v, _ = nb.sep(nb.coords("Object"))
    rust = load_src(SRC_RUST, "src_rust")
    pv = nb.xyz(nb.m("MULTIPLY", u, 1.2), nb.m("MULTIPLY", v, 0.3), 0.0)
    streak = nb.smooth(nb.noise(nb.xyz(nb.m("MULTIPLY", u, 30.0), nb.m("MULTIPLY", v, 1.0), 0.0), 1.0, 5.0, 0.6), 0.55, 0.75)
    fine = nb.noise(pv, 280.0, 3.0, 0.6)
    base = nb.mix(fine, nb.rgb((0.085, 0.09, 0.095)), nb.rgb((0.12, 0.125, 0.13)))
    rc = nb.cmul(nb.tex(rust, nb.xyz(nb.m("MULTIPLY", u, 1.5), nb.m("MULTIPLY", v, 0.4), 0.0)), nb.rgb((0.6, 0.6, 0.6)))
    alb = nb.mix(nb.m("MULTIPLY", streak, 0.7), base, rc)
    rough = nb.lerp(streak, nb.m("ADD", 0.55, nb.m("MULTIPLY", fine, 0.15)), 0.85)
    height = nb.m("ADD", nb.m("MULTIPLY", fine, 0.5), nb.m("MULTIPLY", streak, 0.2))
    bump = nb.n("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.35; bump.inputs["Distance"].default_value = 0.0006
    nb.L(height, bump.inputs["Height"])
    nb.setup_passes(alb, rough, 0.0, height=height, normal=bump.outputs["Normal"])
    return m

def mat_pm_misc():
    m, nb = new_mat("pm_misc")
    u, v, _ = nb.sep(nb.coords("Object"))
    rust = load_src(SRC_RUST, "src_rust"); conc = load_src(SRC_CONCRETE, "src_concrete")
    pv = nb.xyz(nb.m("MULTIPLY", u, 1.2), nb.m("MULTIPLY", v, 0.3), 0.0)
    fine = nb.noise(pv, 260.0, 3.0, 0.6)
    is_rod = nb.m("LESS_THAN", u, 0.5)
    is_conc = nb.m("GREATER_THAN", u, 0.75)
    rmask = nb.smooth(nb.noise(pv, 18.0, 5.0, 0.6), 0.55, 0.70)
    rod_c = nb.mix(nb.m("GREATER_THAN", rmask, 0.5), nb.rgb((0.46, 0.46, 0.47)), nb.cmul(nb.tex(rust, pv), nb.rgb((0.7, 0.7, 0.7))))
    rub_c = nb.mix(fine, nb.rgb((0.018, 0.018, 0.019)), nb.rgb((0.04, 0.04, 0.038)))
    con_c = nb.cmul(nb.tex(conc, nb.xyz(nb.m("MULTIPLY", u, 1.5), nb.m("MULTIPLY", v, 0.4), 0.0)), nb.rgb((0.85, 0.84, 0.82)))
    alb = nb.mix(is_conc, nb.mix(is_rod, rub_c, rod_c), con_c)
    rough = nb.lerp(is_conc, nb.lerp(is_rod, 0.78, nb.lerp(rmask, 0.35, 0.85)), 0.9)
    metal = nb.m("MULTIPLY", nb.m("MULTIPLY", nb.m("SUBTRACT", 1.0, is_conc), is_rod), nb.m("LESS_THAN", rmask, 0.5))  # biner
    height = nb.m("ADD", nb.m("MULTIPLY", fine, 0.5), nb.m("MULTIPLY", rmask, 0.3))
    bump = nb.n("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25; bump.inputs["Distance"].default_value = 0.0005
    nb.L(height, bump.inputs["Height"])
    nb.setup_passes(alb, rough, metal, height=height, normal=bump.outputs["Normal"])
    return m

def stage_tex_pm():
    log("== tex_pm")
    clear_collection("BAKE_PM"); purge()
    C = coll("BAKE_PM")
    planes = [region_plane("pm_plane_yellow", PM_REG["yellow"], mat_pm_yellow(), C),
              region_plane("pm_plane_galv", PM_REG["galv"], mat_pm_galv(), C),
              region_plane("pm_plane_iron", PM_REG["iron"], mat_pm_iron(), C),
              region_plane("pm_plane_misc", PM_REG["misc"], mat_pm_misc(), C)]
    isolate("BAKE_PM")
    out = {}
    for pas in ("albedo", "rough", "metal", "height"):
        for o in planes:
            NBS[o.material_slots[0].material.name].set_pass(pas)
        im = img_new("bk_pm_" + pas, PM_TEX)
        bake("EMIT", planes, (), im, samples=8, margin=0, clear=True)
        out[pas] = img_to_np(im)
    for o in planes:
        NBS[o.material_slots[0].material.name].set_pass("normal")
    im = img_new("bk_pm_normal", PM_TEX, color=(0.5, 0.5, 1, 1))
    bake("NORMAL", planes, (), im, samples=8, margin=0, clear=True)
    out["normal"] = img_to_np(im)
    np.savez_compressed(os.path.join(WORK, "pm_regions.npz"), **{k: v.astype(np.float16) for k, v in out.items()})
    log("tekstur mesin wesel disimpan")

def pm_uv(region, sub=(0.0, 1.0)):
    return lambda p, n: box_uv(p, n, sub, PM_REG[region], 1.6, 0.9, ofs=(0.0, 0.0, 0.2))

def add_hexa(mb, c, uvfn):
    """Benda 8 titik (urutan seperti add_box: 4 bawah lalu 4 atas), sisi bawah tidak dibuat."""
    faces = [((4, 5, 6, 7), (0, 0, 1)), ((0, 1, 5, 4), (0, -1, 0)), ((1, 2, 6, 5), (1, 0, 0)),
             ((2, 3, 7, 6), (0, 1, 0)), ((3, 0, 4, 7), (-1, 0, 0))]
    start = len(mb.f)
    for idx, n in faces:
        pts = [c[i] for i in idx]
        mb.poly(pts, [uvfn(p, n) for p in pts])
    ctr = tuple(sum(p[i] for p in c) / 8 for i in range(3))
    orient_outward(mb, start, ctr)

def add_cyl_x(mb, x0, x1, y, z, r, sides, uvrect):
    """Silinder sepanjang sumbu X (stang), dengan tutup ujung."""
    ru, rv = uvrect
    rings = []
    for x in (x0, x1):
        rings.append([mb.vert((x, y + r * math.cos(2 * math.pi * k / sides), z + r * math.sin(2 * math.pi * k / sides))) for k in range(sides)])
    start = len(mb.f)
    L = abs(x1 - x0) or 1.0
    for k in range(sides):
        k2 = (k + 1) % sides
        mb.face((rings[0][k], rings[0][k2], rings[1][k2], rings[1][k]),
                [region_uv(ru, rv, 0.0, k / sides), region_uv(ru, rv, 0.0, (k + 1) / sides), region_uv(ru, rv, min(L / 2.5, 1.0), (k + 1) / sides), region_uv(ru, rv, min(L / 2.5, 1.0), k / sides)])
    for ring in rings:
        mb.face(tuple(ring), [region_uv(ru, rv, 0.5 + 0.2 * math.cos(2 * math.pi * k / sides), 0.5 + 0.2 * math.sin(2 * math.pi * k / sides)) for k in range(sides)])
    for fi in range(start, len(mb.f)):
        pts = [Vector(mb.v[j]) for j in mb.f[fi]]
        c = sum(pts, Vector()) / len(pts)
        axis_pt = Vector((min(max(c.x, min(x0, x1)), max(x0, x1)), y, z))
        d = c - axis_pt
        if d.length < 1e-6:
            d = Vector((1 if c.x > (x0 + x1) / 2 else -1, 0, 0))
        nn = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        if nn.dot(d) < 0:
            mb.f[fi] = tuple(reversed(mb.f[fi])); mb.uv[fi] = list(reversed(mb.uv[fi]))

def build_point_machine_lod1(side):
    """LOD1 (60-250 m): bentuk utama saja, stang tunggal 4 sisi, tanpa rusuk/kunci/terminal; tidak ikut berganti mode."""
    mb = MB()
    s = side
    def bx(x0, x1, y0, y1, z0, z1, uv):
        a, b = sorted((s * x0, s * x1))
        add_box(mb, a, b, y0, y1, z0, z1, uv)
    Y, G, I = pm_uv("yellow"), pm_uv("galv"), pm_uv("iron")
    CON = pm_uv("misc", (0.75, 1.0))
    bx(-0.36, 0.36, -0.80, 0.80, -0.30, 0.03, CON)
    bx(-0.33, 0.33, -0.76, 0.76, 0.03, 0.08, Y)
    bx(-0.20, 0.20, -0.55, 0.55, 0.08, 0.34, I)
    bx(-0.215, 0.215, -0.565, 0.565, 0.34, 0.385, G)
    bx(-0.46, -0.20, -0.22, 0.16, 0.08, 0.26, Y)
    bx(-0.17, 0.17, 0.55, 0.74, 0.08, 0.42, Y)
    a, b = sorted((s * -(PM_TRACKSIDE + 0.53), s * -0.21))
    add_cyl_x(mb, a, b, 0.0, 0.105, 0.02, 4, ((0.0, 0.5), PM_REG["misc"]))
    return mb

def build_point_machine(mode, side, part="all"):
    """Lokal: origin = titik trackside (pusat mesin). Sumbu jalur berada di x = -side*PM_TRACKSIDE.
    side=+1 (kanan, trackside positif): stang menuju -X; side=-1 dicerminkan.
    part: "all" = mesin lengkap, "body" = tanpa stang/klem (bagian diam), "rod" = stang + klem saja (bagian bergerak)."""
    mb = MB()
    s = side
    def bx(x0, x1, y0, y1, z0, z1, uv):
        a, b = sorted((s * x0, s * x1))
        add_box(mb, a, b, y0, y1, z0, z1, uv)
    def hexa(pts, uv):  # pts dalam koordinat sisi kanan, dicerminkan bila perlu
        c = [(s * x, y, z) for (x, y, z) in pts]
        if s < 0:  # cermin membalik urutan putaran; tukar agar topologi tetap benar
            c = [c[1], c[0], c[3], c[2], c[5], c[4], c[7], c[6]]
        add_hexa(mb, c, uv)
    Y, G, I = pm_uv("yellow"), pm_uv("galv"), pm_uv("iron")
    ROD, RUB, CON = pm_uv("misc", (0.0, 0.5)), pm_uv("misc", (0.5, 0.75)), pm_uv("misc", (0.75, 1.0))
    if part != "rod":
        build_point_machine_body(bx, hexa, mb, s, Y, G, I, CON)
    if part == "body":
        return mb
    # stang penggerak (tengah) dan dua stang pendeteksi, bergeser PM_THROW pada mode1
    sh = -PM_THROW if mode == 1 else 0.0
    xe = -(PM_TRACKSIDE + 0.53) + sh
    xs = -0.21 + sh
    for (yy, zz, rr) in ((0.0, 0.105, 0.018), (-0.075, 0.100, 0.011), (0.075, 0.100, 0.011)):
        a, b = sorted((s * xe, s * xs))
        add_cyl_x(mb, a, b, yy, zz, rr, 8, ((0.0, 0.5), PM_REG["misc"]))
    # klem ke lidah wesel (dekat rel kiri & kanan) dan kepala sambungan di mesin
    for xt in (-0.50, 0.50):
        xl = -PM_TRACKSIDE + xt  # posisi lidah dalam koordinat sisi kanan (bx mencerminkan untuk sisi kiri)
        bx(xl - 0.03 + sh, xl + 0.03 + sh, -0.10, 0.10, 0.085, 0.13, ROD)
    bx(-0.25 + sh, -0.20 + sh, -0.10, 0.10, 0.085, 0.13, ROD)
    return mb

def build_point_machine_body(bx, hexa, mb, s, Y, G, I, CON):
    """Bagian diam mesin wesel (tidak ikut bergerak saat wesel dipindah)."""
    # pondasi beton dan rangka dasar kuning
    bx(-0.36, 0.36, -0.80, 0.80, -0.30, 0.03, CON)
    bx(-0.33, 0.33, -0.76, 0.76, 0.03, 0.08, Y)
    # rumah mesin besi cor + rusuk
    bx(-0.20, 0.20, -0.55, 0.55, 0.08, 0.34, I)
    for yy in (-0.32, 0.0, 0.32):
        bx(0.20, 0.218, yy - 0.015, yy + 0.015, 0.10, 0.32, I)
    # tutup baja galvanis berkunci + kunci
    bx(-0.215, 0.215, -0.565, 0.565, 0.34, 0.385, G)
    bx(-0.06, 0.06, -0.50, 0.50, 0.385, 0.395, G)
    bx(0.215, 0.235, -0.03, 0.03, 0.35, 0.375, G)
    # kap kuning pelindung keluaran stang (miring ke arah jalur)
    hexa([(-0.46, -0.22, 0.08), (-0.20, -0.22, 0.08), (-0.20, 0.16, 0.08), (-0.46, 0.16, 0.08),
          (-0.46, -0.22, 0.20), (-0.20, -0.22, 0.31), (-0.20, 0.16, 0.31), (-0.46, 0.16, 0.20)], Y)
    # kap kuning engkol tangan di ujung mesin (bentuk L seperti foto)
    hexa([(-0.17, 0.55, 0.08), (0.17, 0.55, 0.08), (0.17, 0.74, 0.08), (-0.17, 0.74, 0.08),
          (-0.17, 0.55, 0.46), (0.17, 0.55, 0.46), (0.17, 0.74, 0.37), (-0.17, 0.74, 0.37)], Y)
    # kotak terminal + pipa kabel
    bx(0.05, 0.25, -0.76, -0.58, 0.08, 0.30, I)
    a = s * 0.15
    add_cyl_x(mb, min(a - 0.02, a + 0.02), max(a - 0.02, a + 0.02), -0.80, 0.02, 0.025, 6, ((0.5, 0.75), PM_REG["misc"]))

def stage_pm():
    log("== pm")
    rr = {k: v.astype(np.float32) for k, v in np.load(os.path.join(WORK, "pm_regions.npz")).items()}
    h = rr["height"][..., 0]
    ao = np.clip(1.0 - np.clip((box_blur_wrap(h, 4) - h) * 2.5, 0, 0.35), 0, 1)
    par = np.zeros((PM_TEX, PM_TEX, 4), np.float32)
    par[..., 1] = np.clip(rr["rough"][..., 0], 0.04, 1.0)
    par[..., 2] = ao
    par[..., 3] = np.clip(rr["metal"][..., 0], 0, 1)
    for side, folder in PM_FOLDERS.items():
        d = os.path.join(IMPORT, folder)
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            if f.lower().endswith((".fbx", ".png", ".texture.txt")):
                os.remove(os.path.join(d, f))
        for k, arr, kind in (("albedo", _u8(to_srgb(rr["albedo"][..., :3])), "albedo"), ("normal", _u8(rr["normal"][..., :3]), "normal"), ("parameters", _u8(par), "param")):
            fn = f"id1067_pm_{k}.png"
            write_png(os.path.join(d, fn), _top(arr))
            write_textxt(d, fn, kind)
    for c in ("EXPORT_PM", "EXPORT_PM_ANIM"):
        if bpy.data.collections.get(c):
            clear_collection(c)
    C = coll("EXPORT_PM")
    mat = pbr_material("id1067_pm.m.pbrmetal", os.path.join(IMPORT, PM_FOLDERS[1]), "id1067_pm")
    stats = {}
    objs = []
    rigs = {}
    for side, folder in PM_FOLDERS.items():
        tag = "kanan" if side > 0 else "kiri"
        nm = f"id1067_pm_{tag}_body"
        o = build_point_machine(0, side, "body").build(nm, [mat], C, smooth_angle=30)
        objs.append((o, folder))
        stats[nm] = mesh_stats(o, f"Mesin wesel BSG9 {tag} LOD0 bagian diam (mesh 'body')")
        nm = f"id1067_pm_{tag}_rod"
        o = build_point_machine(0, side, "rod").build(nm, [mat], C, smooth_angle=30)
        objs.append((o, folder))
        stats[nm] = mesh_stats(o, f"Mesin wesel BSG9 {tag} LOD0 stang + klem beranimasi ({PM_ANIM_END} frame, {PM_THROW * 1000:.1f} mm)")
        rigs[nm] = pm_rod_rig(o, side, C)
        nm = f"id1067_pm_{tag}_lod1"
        o = build_point_machine_lod1(side).build(nm, [mat], C, smooth_angle=30)
        objs.append((o, folder))
        stats[nm] = mesh_stats(o, f"Mesin wesel BSG9 {tag} LOD1 (60-250 m, statis)")
        nm = f"id1067_pm_{tag}_dummy"
        o = build_pm_dummy().build(nm, [mat], C, merge=False)
        objs.append((o, folder))
        stats[nm] = mesh_stats(o, "Dummy mode0/mode1 (2 segitiga 2 cm di dalam pondasi beton, tidak terlihat)")
    sc = scene()
    fr = (sc.frame_start, sc.frame_end)
    sc.frame_start, sc.frame_end = 0, PM_ANIM_HOLD  # kin frame 0 = waktu 0 (posisi normal)
    material_mode(mat, "export")
    for o, folder in objs:
        export_fbx(o, os.path.join(IMPORT, folder))
    material_mode(mat, "preview")
    sc.frame_start, sc.frame_end = fr
    # cek: ujung stang mencapai lidah jauh, stang lewat di bawah kaki rel; posisi stang di frame kunci
    chk = {}
    for nm, bone in rigs.items():
        o = bpy.data.objects[nm]
        pos = {}
        for f_ in (0, PM_ANIM_UNLOCK, PM_ANIM_END // 2, PM_ANIM_LOCK, PM_ANIM_END, PM_ANIM_HOLD):
            sc.frame_set(f_)
            pos[str(f_)] = round(bone.matrix_world.translation.x, 5)
        sc.frame_set(0)
        xs = [v.co.x for v in o.data.vertices]
        reach0 = max(abs(min(xs)), abs(max(xs)))
        rodz = max(v.co.z for v in o.data.vertices if abs(v.co.x) > 1.0)
        chk[nm] = {"reach_m_frame0": round(reach0, 4), "reach_m_frame_end": round(reach0 + PM_THROW, 4),
                   "rod_top_z_under_track": round(rodz, 4), "rail_base_z": round(P["RAIL_BASE"], 4),
                   "bone_x_per_frame": pos}
    sc.frame_set(1)
    # helper diberi nama unik berprefiks "b.r." (wajib Trainz) setelah ekspor
    with open(os.path.join(WORK, "pm_stats.json"), "w") as f:
        json.dump({"meshes": stats, "checks": chk, "trackside": PM_TRACKSIDE, "throw_m": PM_THROW,
                   "anim": {"fps": 30, "unlock": PM_ANIM_UNLOCK, "lock": PM_ANIM_LOCK, "end": PM_ANIM_END, "hold": PM_ANIM_HOLD,
                            "throw_time_s": PM_THROW_TIME}}, f, indent=1)
    log("pm: 6 FBX (badan, stang beranimasi, LOD1)", json.dumps(chk))

def build_pm_dummy():
    """mode0/mode1 KIND MOJunction: engine menyembunyikan mode0 dan (seharusnya) menampilkan mode1 saat wesel
    dipindah. Di TRS19 mode1 tidak muncul sehingga mesin wesel versi lama hilang. Badan mesin kini ada di mesh
    'body' yang tidak disentuh engine; mode0/mode1 hanya kotak kecil yang tersembunyi di dalam pondasi beton."""
    mb = MB()
    U = pm_uv("misc", (0.75, 1.0))
    pts = [(-0.01, -0.01, -0.25), (0.01, -0.01, -0.25), (0.01, 0.01, -0.25), (-0.01, 0.01, -0.25)]
    mb.poly(pts, [U(p_, (0, 0, 1)) for p_ in pts])
    return mb

def pm_rod_rig(mesh_ob, side, C):
    """Helper animasi Trainz untuk stang: b.r.main.* (diam di origin) -> b.r.* (translasi X).
    Frame 0..UNLOCK: motor mulai + buka kunci (stang diam), UNLOCK..LOCK: stang bergeser PM_THROW dengan
    percepatan/perlambatan halus, LOCK..END: penguncian (stang diam), END..HOLD: tahan (cadangan bila engine
    membulatkan frame). Script id1067_pointmachine.gs memutar frame 0 <-> END."""
    tag = mesh_ob.name.replace("id1067_", "")
    main = bpy.data.objects.new("b.r.main." + tag, None)
    bone = bpy.data.objects.new("b.r." + tag, None)
    for e in (main, bone):
        e.empty_display_size = 0.15
        C.objects.link(e)
    bone.parent = main
    mesh_ob.parent = bone
    end_x = -side * PM_THROW  # arah yang sama dengan mode1 lama: stang bergerak menuju sumbu jalur
    for f_, x, interp in ((0, 0.0, "LINEAR"), (PM_ANIM_UNLOCK, 0.0, "BEZIER"), (PM_ANIM_LOCK, end_x, "LINEAR"),
                          (PM_ANIM_END, end_x, "LINEAR"), (PM_ANIM_HOLD, end_x, "LINEAR")):
        bone.location = (x, 0.0, 0.0)
        bone.keyframe_insert("location", index=0, frame=f_)
    fc = [c for c in bone.animation_data.action.fcurves if c.data_path == "location"][0] if hasattr(bone.animation_data.action, "fcurves") else None
    if fc is None:  # Blender 4.4+ (layered action): fcurve ada di channelbag
        act = bone.animation_data.action
        cb = act.layers[0].strips[0].channelbag(act.slots[0])
        fc = [c for c in cb.fcurves if c.data_path == "location"][0]
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"
        if int(round(kp.co.x)) == PM_ANIM_UNLOCK:
            kp.interpolation = "BEZIER"
            kp.easing = "AUTO"
        kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
    fc.update()
    bone.location = (0.0, 0.0, 0.0)
    return bone

# =============================================================================================
# Preview tambahan + config aset tambahan
# =============================================================================================
def stage_previews_extra():
    log("== previews_extra")
    clear_collection("PREVIEW2"); purge()
    C = coll("PREVIEW2")
    isolate("PREVIEW2")
    world_light(C)
    RO = P["RAIL_OFFSET"]
    sp = P["SLEEPER_SPACING"]
    def track_set(x0, z0, ballast_names, prefix, n3=4):
        for i in range(n3):
            y = -3.0 * i
            instance(f"{prefix}_b{i}", ballast_names, (x0, y, z0), C)
            instance(f"{prefix}_s{i}", "id1067_sleepers_lod0", (x0, y - sp, z0), C)
            for side, xx in (("left", -RO), ("right", RO)):
                instance(f"{prefix}_f{side}{i}", f"id1067_fasteners_{side}_lod0", (x0 + xx, y - sp, z0), C)
                for j in range(2):
                    instance(f"{prefix}_r{side}{i}{j}", f"id1067_rail_{side}_lod0", (x0 + xx, y - 1.5 * j, z0), C)
    # baris depan: profil normal (Baru, Standar, Lama); baris belakang: profil tinggi di atas tanggul 0,7 m
    order = [("baru", -5.0), ("standar", 0.0), ("lama", 5.0)]
    for c, x in order:
        nm = "id1067_track_lod0" if c == "standar" else var_mesh_name(c, "normal", 0)
        track_set(x, 0.0, nm, f"pvn_{c}")
        track_set(x, 0.70, var_mesh_name(c, "tinggi", 0), f"pvt_{c}")
        for o in [o for o in C.objects if o.name.startswith(f"pvt_{c}")]:
            o.location.y -= 14.0
    W, H = 1600, 900
    render_to(cam(C, "cam_var", (0.0, 7.5, 4.2), (0.0, -10.0, 0.0), 30), os.path.join(PREV, "07_varian_ballast.png"), W, H)
    render_to(cam(C, "cam_var_close", (-4.0, -1.2, 1.1), (1.5, -3.5, 0.0), 32), os.path.join(PREV, "08_varian_ballast_dekat.png"), W, H)
    # preview + thumbnail mesin wesel: lihat stage_previews_pm
    TW, TH = 240, 180
    thumbs = {"ID_1067_VarLibrary": cam(C, "thv_lib", (0.0, 7.5, 4.2), (0.0, -10.0, 0.0), 30),
              "ID_1067_Track_Baru": cam(C, "thv_b", (-5 + 1.8, 1.8, 1.5), (-5, -7, 0.1), 32),
              "ID_1067_Track_Lama": cam(C, "thv_l", (5 + 1.8, 1.8, 1.5), (5, -7, 0.1), 32),
              "ID_1067_Track_Tinggi": cam(C, "thv_t", (0 + 3.2, -12.5, 2.0), (0, -21, 0.2), 32),
              "ID_1067_Track_TinggiBaru": cam(C, "thv_tb", (-5 + 3.2, -12.5, 2.0), (-5, -21, 0.2), 32),
              "ID_1067_Track_TinggiLama": cam(C, "thv_tl", (5 + 3.2, -12.5, 2.0), (5, -21, 0.2), 32)}
    for asset, co in thumbs.items():
        render_to(co, os.path.join(IMPORT, asset, "thumbnail.jpg"), TW, TH, 48, "JPEG")
    bpy.data.collections["EXPORT"].hide_render = False

INFO_EXTRA = {"ID_1067_VarLibrary": ("mesh", "-", "Mesh + tekstur ballast varian (Baru/Standar/Lama, normal/tinggi)")}
for _f, _c, _p, _u in TRACK_VARIANTS:
    INFO_EXTRA[_f] = ("procedural-track", "ballast", f"Varian: ballast {BALLAST_COLORS[_c]['label']}, profil {_p}; rel/bantalan/penambat dari paket utama")
INFO_EXTRA["ID_1067_PointMachine_Kanan"] = ("mojunction", "-", f"Mesin wesel BSG9, trackside +{PM_TRACKSIDE}; stang beranimasi (script {PM_SCRIPT}) + suara {PM_WAV}")
INFO_EXTRA["ID_1067_PointMachine_Kiri"] = ("mojunction", "-", f"Mesin wesel BSG9, trackside -{PM_TRACKSIDE}; stang beranimasi (script {PM_SCRIPT}) + suara {PM_WAV}")

def stage_assets_extra():
    vl = "ID_1067_VarLibrary"
    stats = json.load(open(os.path.join(WORK, "var_stats.json")))["meshes"]
    ents = []
    for nm in sorted(stats):
        lv = int(nm[-1])
        ents.append((nm, [("mesh", f'"{tm(nm)}"'), ("auto-create", 1), ("lod-level", lv)]))
    top = header(vl, "mesh", [("trainz-build", "4.6"), ("category-class", '"HM"'), ("category-region", '"ID"'),
                 ("category-era", '"1980s;1990s;2000s;2010s;2020s"'), ("mesh-table-lod-transition-distances", "0,0,0"),
                 ("description", '"Pustaka mesh ballast varian (warna Baru/Standar/Lama, profil normal/tinggi/tertimbun, varian kondisi tanah/lumpur/rumput/rel berkarat/rel baru) untuk ID Track 1067 Concrete PBR. Tidak tampil di Surveyor."')])
    write_config(vl, top, [("mesh-table", ents), THUMB, ("privileges", [("permit-listing", 0)])], [])
    RO = P["RAIL_OFFSET"]
    for folder, c, prof, un in TRACK_VARIANTS:
        desc = (f"Varian ID Track 1067 Concrete PBR: ballast {BALLAST_COLORS[c]['label'].lower()}"
                + (", profil tinggi (ballast penuh setinggi bantalan, tanggul turun 0,7 m di bawah spline: turunkan terrain di sekitarnya)" if prof == "tinggi" else "")
                + (", bantalan tertimbun (di luar rel tertutup ballast, di dalam rel tertimbun tipis)" if prof == "tertimbun" else "")
                + ". Rel, bantalan, penambat dan procedural junction sama dengan paket utama.")
        top = header(folder, "procedural-track", [("istrack", 1)] + COMMON + [
            ("track-type", '"ballast"'), ("track-gauge", f'{P["GAUGE"]:.3f}'), ("check-gauge", f'{P["CHECK_GAUGE"]:.3f}'),
            ("sleepers-orientation", '"straightest"'), ("track-condition", "0.9"), ("description", f'"{desc}"')])
        tree_ = lod(dist=600, high=lod(sub=2, dist=150, high=lod(sub=2, mesh="track-lod0"), low=lod(mesh="track-lod1")), low=lod(mesh="track-lod2"))
        blocks = [("mesh-table", [mesh_entry(f"track-lod{l}", var_mesh_name(c, prof, l), lib=vl) for l in (0, 1, 2)]),
                  ("track", [("mesh-length", f'{P["TRACK_MESH_LEN"]:.0f}'), ("adjust-cross-section-to-ground", 0), ("track-lod-tree", tree_)]),
                  THUMB,
                  ("attached-splines", [
                      ("rail_left", [("lateral-offset", f"{-RO:.4f}"), ("use-same-direction", 1), ("spline-kuid", kuid("ID_1067_RailLeft")), ("visual-only", 1)]),
                      ("rail_right", [("lateral-offset", f"{RO:.4f}"), ("use-same-direction", 1), ("spline-kuid", kuid("ID_1067_RailRight")), ("visual-only", 1)]),
                      ("sleepers", [("lateral-offset", 0), ("use-same-direction", 1), ("spline-kuid", kuid("ID_1067_Sleepers")), ("visual-only", 1)]),
                      ("chairs_left", [("lateral-offset", f"{-RO:.4f}"), ("use-same-direction", 1), ("spline-kuid", kuid("ID_1067_FastenersLeft")), ("visual-only", 1)]),
                      ("chairs_right", [("lateral-offset", f"{RO:.4f}"), ("use-same-direction", 1), ("spline-kuid", kuid("ID_1067_FastenersRight")), ("visual-only", 1)]),
                  ])]
        write_config(folder, top, blocks, [kuid(vl)] + [kuid(f) for f in ("ID_1067_RailLeft", "ID_1067_RailRight", "ID_1067_Sleepers", "ID_1067_FastenersLeft", "ID_1067_FastenersRight")])
    gs_src = open(os.path.join(SRC, "scripts", PM_SCRIPT), encoding="utf-8").read().replace("-821653\"", f"-{CREATOR}\"")
    for side, folder in PM_FOLDERS.items():
        tag = "kanan" if side > 0 else "kiri"
        for f in os.listdir(os.path.join(IMPORT, folder)):  # sisa mesh mode0/mode1 versi tanpa animasi
            if f.startswith(f"id1067_pm_{tag}_mode") and f.endswith(".fbx"):
                os.remove(os.path.join(IMPORT, folder, f))
        with open(os.path.join(IMPORT, folder, PM_SCRIPT), "w", encoding="utf-8", newline="\r\n") as f:
            f.write(gs_src)
        top = header(folder, "mojunction", [("trackside", f"{side * PM_TRACKSIDE:.2f}"), ("trainz-build", "4.6"), ("category-class", '"WA"'),
                     ("mesh-table-lod-transition-distances", "60,250"),
                     ("category-region", '"ID"'), ("category-era", '"1990s;2000s;2010s;2020s"'),
                     ("script", f'"{PM_SCRIPT}"'), ("class", f'"{PM_CLASS}"'),
                     ("description", f'"Mesin wesel elektrik (pendekatan visual Siemens BSG 9, dipakai KAI) dengan rangka dan kap kuning. Sisi {tag} jalur. Saat wesel dipindah, stang penggerak bergeser {PM_THROW * 1000:.1f} mm dalam {PM_THROW_TIME:.1f} detik dengan suara motor, buka kunci dan kunci."')])
        # mesh-table LOD (wajib untuk scenery trainz-build 4.6, VE60):
        #   mode0/mode1 = dummy tersembunyi. Format KIND MOJunction menukar mode0 <-> mode1 saat wesel dipindah; di TRS19
        #                 mode1 tidak muncul, jadi tidak boleh berisi bagian yang terlihat.
        #   body        = badan mesin LOD0 (<60 m), tidak disentuh engine.
        #   rod         = stang + klem LOD0, animasi .kin dikendalikan script (frame 0 <-> PM_ANIM_END).
        #   default-lod1 = LOD1 statis (60-250 m), LOD2 kosong = tidak digambar (> 250 m).
        dummy, rod = tm(f"id1067_pm_{tag}_dummy"), f"id1067_pm_{tag}_rod"
        blocks = [("mesh-table", [("mode0", [("mesh", f'"{dummy}"'), ("auto-create", 1), ("lod-level", 0)]),
                                  ("mode1", [("mesh", f'"{dummy}"'), ("lod-level", 0)]),
                                  ("body", [("mesh", f'"{tm(f"id1067_pm_{tag}_body")}"'), ("auto-create", 1), ("lod-level", 0)]),
                                  ("rod", [("mesh", f'"{tm(rod)}"'), ("anim", f'"{rod}_scene.kin"'), ("auto-create", 1), ("lod-level", 0)]),
                                  ("default-lod1", [("mesh", f'"{tm(f"id1067_pm_{tag}_lod1")}"'), ("auto-create", 1), ("lod-level", 1)])]),
                  # suara: dipicu script lewat PlaySoundScriptEvent("pm_throw") setiap arah wesel berubah
                  ("soundscript", [(PM_SOUND_TRIGGER, [("trigger", f'"{PM_SOUND_TRIGGER}"'), ("distance", "3,80"), ("nostartdelay", 1),
                                                       ("repeat-delay", 1), ("volume", "1.0"), ("sound", [("0", f'"{PM_WAV}"')])])]),
                  ("extensions", [(f"throw-time-{CREATOR}", f"{PM_THROW_TIME:.1f}"), (f"rod-end-frame-{CREATOR}", PM_ANIM_END),
                                  (f"invert-{CREATOR}", 0)]),
                  THUMB]
        write_config(folder, top, blocks, [])


def stage_previews_tertimbun():
    log("== previews_tertimbun")
    clear_collection("PREVIEW3"); purge()
    C = coll("PREVIEW3")
    isolate("PREVIEW3")
    world_light(C)
    RO, sp = P["RAIL_OFFSET"], P["SLEEPER_SPACING"]
    for c, x0 in (("baru", -5.0), ("standar", 0.0), ("lama", 5.0)):
        for i in range(4):
            y = -3.0 * i
            instance(f"pvc_{c}_b{i}", var_mesh_name(c, "tertimbun", 0), (x0, y, 0), C)
            instance(f"pvc_{c}_s{i}", "id1067_sleepers_lod0", (x0, y - sp, 0), C)
            for side, xx in (("left", -RO), ("right", RO)):
                instance(f"pvc_{c}_f{side}{i}", f"id1067_fasteners_{side}_lod0", (x0 + xx, y - sp, 0), C)
                for j in range(2):
                    instance(f"pvc_{c}_r{side}{i}{j}", f"id1067_rail_{side}_lod0", (x0 + xx, y - 1.5 * j, 0), C)
    W, H = 1600, 900
    render_to(cam(C, "cam_tt", (0.0, 4.5, 3.6), (0.0, -9.0, 0.0), 30), os.path.join(PREV, "11_varian_bantalan_tertimbun.png"), W, H)
    render_to(cam(C, "cam_tt2", (1.55, -3.2, 0.95), (0.2, -5.3, 0.08), 38), os.path.join(PREV, "12_tertimbun_dekat.png"), W, H)
    TW, TH = 240, 180
    for folder, c, x0 in (("ID_1067_Track_Tertimbun", "standar", 0.0), ("ID_1067_Track_TertimbunBaru", "baru", -5.0), ("ID_1067_Track_TertimbunLama", "lama", 5.0)):
        render_to(cam(C, "th_" + c, (x0 + 1.6, 1.6, 1.4), (x0, -7, 0.1), 32), os.path.join(IMPORT, folder, "thumbnail.jpg"), TW, TH, 48, "JPEG")
    bpy.data.collections["EXPORT"].hide_render = False

# =============================================================================================
# TAMBAHAN 3: suara + animasi mesin wesel
#   - pm_sound: id1067_pm_throw.wav disintesis (numpy, tanpa sampel pihak ketiga), mono 16-bit 44,1 kHz
#   - script id1067_pointmachine.gs (source/scripts) disalin ke aset mesin wesel oleh stage_assets_extra
#   - previews_pm: preview posisi stang frame 0 / frame akhir + thumbnail mesin wesel
# =============================================================================================
PM_SR = 44100

def _bandnoise(n, lo, hi, rng, sr=PM_SR):
    """Noise putih difilter band-pass (lo..hi Hz) di domain frekuensi, tepi halus."""
    sp = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1.0 / sr)
    m = np.clip((f - lo * 0.7) / (lo * 0.3 + 1e-9), 0, 1) * np.clip((hi * 1.3 - f) / (hi * 0.3), 0, 1)
    x = np.fft.irfft(sp * m, n)
    return x / (np.abs(x).max() + 1e-12)

def _impact(t, t0, modes, amp, rng, noise_ms=4.0):
    """Benturan logam: jumlah mode sinus teredam + transien noise pendek mulai t0."""
    d = t - t0
    on = d >= 0
    y = np.zeros_like(t)
    for fr, dec, a in modes:
        y += a * np.sin(2 * np.pi * fr * d + rng.uniform(0, 2 * np.pi)) * np.exp(-np.maximum(d, 0) / dec)
    nz = rng.standard_normal(len(t)) * np.exp(-np.maximum(d, 0) / (noise_ms / 1000.0))
    y = (y + 0.6 * nz) * on
    return amp * y / (np.abs(y).max() + 1e-12)

def synth_point_machine(throw_time=PM_THROW_TIME, seed=1067):
    """Mesin wesel elektrik: relay -> motor naik putaran -> buka kunci -> stang + lidah bergeser
    (gesekan pelat geser) -> kunci masuk -> kopling lepas, motor berhenti -> relay.
    Waktu kejadian mengikuti frame animasi stang (PM_ANIM_* / 30 fps) agar sinkron."""
    rng = np.random.default_rng(seed)
    k = throw_time / (PM_ANIM_END / 30.0)          # skala bila throw_time diubah
    t_unlock, t_lock, t_end = PM_ANIM_UNLOCK / 30.0 * k, PM_ANIM_LOCK / 30.0 * k, PM_ANIM_END / 30.0 * k
    dur = t_end + 0.75
    n = int(dur * PM_SR)
    t = np.arange(n) / PM_SR
    y = np.zeros(n)
    # 1) relay hidup
    y += _impact(t, 0.0, [(2300, 0.006, 1.0), (5200, 0.003, 0.5)], 0.22, rng, 2.0)
    # 2) motor DC: putaran naik, turun sedikit saat menanggung beban, lalu meluncur berhenti
    t_on, t_cut = 0.04, t_lock + 0.12 * k
    f = np.interp(t, [0, t_on, t_on + 0.30, t_unlock, t_unlock + 0.25, t_lock, t_cut, t_cut + 0.45, dur],
                  [0, 20, 128, 132, 118, 121, 126, 25, 0])
    f = f * (1.0 + 0.006 * np.sin(2 * np.pi * 3.1 * t))   # sedikit goyah beban roda gigi
    ph = 2 * np.pi * np.cumsum(f) / PM_SR
    env = np.interp(t, [0, t_on, t_on + 0.25, t_cut, t_cut + 0.45, dur], [0, 0, 1, 1, 0, 0])
    motor = sum((1.0 / h ** 0.85) * np.sin(h * ph + rng.uniform(0, 6.28)) for h in range(1, 13))
    gear = np.sin(11 * ph) * 0.35 + np.sin(23 * ph) * 0.12       # dengung roda gigi ~1,4 / 2,9 kHz
    brush = _bandnoise(n, 1800, 6500, rng) * (0.55 + 0.45 * np.sin(8 * ph)) * 0.45   # sikat komutator
    m = (motor / np.abs(motor).max() * 0.62 + gear * 0.18 + brush * 0.16) * env
    y += m * 0.42
    # 3) buka kunci (klak logam sedang)
    y += _impact(t, t_unlock - 0.02 * k, [(610, 0.045, 1.0), (1420, 0.030, 0.7), (2750, 0.020, 0.5), (4300, 0.012, 0.3)], 0.55, rng)
    # 4) gesekan lidah di pelat geser + stang di bantalan: noise kasar mengikuti kecepatan stang
    vel = np.interp(t, [t_unlock, t_unlock + 0.35 * k, t_lock - 0.35 * k, t_lock], [0, 1, 1, 0], left=0, right=0)
    grit = 0.6 + 0.4 * np.clip(_bandnoise(n, 3, 18, rng) * 2.0, -1, 1)
    scrape = _bandnoise(n, 900, 5200, rng) * vel * grit
    y += scrape * 0.16
    # 5) kunci masuk (benturan berat) + kopling slip singkat
    y += _impact(t, t_lock, [(72, 0.09, 1.0), (185, 0.07, 0.9), (430, 0.05, 0.8), (1010, 0.035, 0.6), (1950, 0.022, 0.45), (3400, 0.012, 0.3)], 0.95, rng, 6.0)
    y += _impact(t, t_lock + 0.09 * k, [(880, 0.03, 1.0), (2600, 0.015, 0.5)], 0.25, rng)
    # 6) relay mati
    y += _impact(t, t_end - 0.02, [(2100, 0.006, 1.0), (4800, 0.003, 0.5)], 0.18, rng, 2.0)
    # pantulan tanah/lingkungan terbuka yang sangat pendek
    ir_n = int(0.18 * PM_SR)
    ir = rng.standard_normal(ir_n) * np.exp(-np.arange(ir_n) / (0.035 * PM_SR))
    ir[0] = 0.0
    wet = np.fft.irfft(np.fft.rfft(y, 2 * n) * np.fft.rfft(ir, 2 * n), 2 * n)[:n]
    y = y + 0.08 * wet / (np.abs(wet).max() + 1e-12) * np.abs(y).max()
    # buang DC, fade-in/out 3 ms, normalisasi -1 dBFS
    y -= y.mean()
    fade = int(0.003 * PM_SR)
    y[:fade] *= np.linspace(0, 1, fade); y[-fade:] *= np.linspace(1, 0, fade)
    y *= 10 ** (-1 / 20) / np.abs(y).max()
    events = {"relay_on": 0.0, "motor_start": t_on, "unlock": round(t_unlock, 3), "lock": round(t_lock, 3),
              "motor_cut": round(t_cut, 3), "relay_off": round(t_end, 3), "duration": round(dur, 3)}
    return y, events

def write_wav_mono16(path, y, sr=PM_SR):
    import wave
    pcm = np.clip(np.round(y * 32767), -32768, 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(pcm.tobytes())

def waveform_png(path, y, events, w=1600, h=420):
    """Preview bentuk gelombang + penanda kejadian (sumbu waktu sama dengan frame animasi)."""
    img = np.full((h, w, 3), 245, np.uint8)
    n = len(y)
    cols = np.array_split(np.abs(y), w)
    pk = np.array([c.max() if len(c) else 0 for c in cols])
    rms = np.array([np.sqrt((c ** 2).mean()) if len(c) else 0 for c in cols])
    mid = h // 2
    for x in range(w):
        a, r = int(pk[x] * (mid - 20)), int(rms[x] * (mid - 20))
        img[mid - a:mid + a + 1, x] = (120, 140, 170)
        img[mid - r:mid + r + 1, x] = (40, 70, 120)
    dur = n / PM_SR
    for name, tt in events.items():
        if name == "duration":
            continue
        x = min(w - 1, int(tt / dur * w))
        img[8:h - 8:3, x] = (200, 60, 40)
    for sec in range(int(dur) + 1):
        x = min(w - 1, int(sec / dur * w))
        img[h - 14:h, x] = (0, 0, 0)
    write_png(path, img)

PM_AI_SRC = os.path.join(SRC, "sound_sources", "pm_throw_ai_mentah.wav")
PM_SOUND_DUR = 4.75

def process_ai_throw(path, lock_t=PM_ANIM_LOCK / 30.0, dur=PM_SOUND_DUR):
    """Suara mesin wesel dari bahan AI: mono, resample ke 44,1 kHz (FFT, band-limited), bagian motor
    diperpanjang (ulangan dengan crossfade equal-power, nada tetap) agar hentakan kunci jatuh di lock_t."""
    import wave
    with wave.open(path) as w:
        ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if sw != 2:
        raise RuntimeError(f"{path}: hanya PCM 16-bit yang didukung (sampwidth {sw})")
    y = np.frombuffer(raw, "<i2").astype(np.float64).reshape(-1, ch).mean(1) / 32768.0
    y -= y.mean()
    if sr != PM_SR:
        n2 = int(round(len(y) * PM_SR / sr))
        Y = np.fft.rfft(y); Y2 = np.zeros(n2 // 2 + 1, complex); m = min(len(Y), len(Y2)); Y2[:m] = Y[:m]
        y = np.fft.irfft(Y2, n2) * (n2 / len(y))
        sr = PM_SR
    hop = sr // 100
    def env_db(x):
        e = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, len(x) - hop, hop)])
        return 20 * np.log10(e + 1e-7)
    def hit_time(x, t0, t1):
        d = np.diff(env_db(x)); i0, i1 = int(t0 * 100), min(int(t1 * 100), len(d))
        return (i0 + int(np.argmax(d[i0:i1])) + 1) / 100.0
    t_hit = hit_time(y, 1.8, 3.4)            # hentakan kunci (lonjakan energi terbesar setelah motor)
    D = int(round((lock_t - t_hit) * sr))
    f = int(0.06 * sr)
    fi = np.sin(np.linspace(0, np.pi / 2, f)) ; fo = np.cos(np.linspace(0, np.pi / 2, f))
    def splice(x1, x2):
        return np.concatenate([x1[:-f], x1[-f:] * fo + x2[:f] * fi, x2[f:]])
    a = int(round(min(t_hit - 0.35, 2.0) * sr))    # titik sambung: bagian motor sebelum hentakan
    lo = int(0.45 * sr)                             # motor stabil mulai sekitar 0,45 s
    while D > 0:
        piece = min(D, a - lo)
        if piece < f * 2:
            break
        y = splice(splice(y[:a + f], y[a - piece:a + f]), y[a:])
        D -= piece
    nd = int(round(dur * sr))
    y = np.concatenate([y, np.zeros(max(0, nd - len(y)))])[:nd]
    tail = int(0.15 * sr); y[-tail:] *= np.linspace(1, 0, tail)
    y *= 0.89 / (np.abs(y).max() + 1e-9)            # puncak -1 dBFS
    ev = {"relay_on": hit_time(y, 0.0, 0.4), "motor_start": 0.3, "unlock": PM_ANIM_UNLOCK / 30.0,
          "lock": hit_time(y, 2.8, 4.2), "duration": dur, "source": "AI (diproses)", "hit_raw_s": t_hit}
    return y, ev

def stage_pm_sound():
    log("== pm_sound")
    if os.path.exists(PM_AI_SRC):
        y, ev = process_ai_throw(PM_AI_SRC)
    else:
        y, ev = synth_point_machine()
        ev["source"] = "sintesis"
    for folder in PM_FOLDERS.values():
        write_wav_mono16(os.path.join(IMPORT, folder, PM_WAV), y)
    write_wav_mono16(os.path.join(WORK, PM_WAV), y)
    waveform_png(os.path.join(PREV, "14_suara_mesin_wesel.png"), y, {k: v for k, v in ev.items() if isinstance(v, (int, float)) and k != "hit_raw_s"})
    with open(os.path.join(WORK, "pm_sound.json"), "w") as f:
        json.dump({"file": PM_WAV, "sample_rate": PM_SR, "channels": 1, "bits": 16, "samples": len(y),
                   "peak_dbfs": round(20 * math.log10(np.abs(y).max()), 2), "events_s": ev}, f, indent=1)
    log("pm_sound:", json.dumps(ev))

def stage_previews_pm():
    log("== previews_pm")
    clear_collection("PREVIEW_PM"); purge()
    C = coll("PREVIEW_PM")
    isolate("PREVIEW_PM")
    world_light(C)
    RO, sp = P["RAIL_OFFSET"], P["SLEEPER_SPACING"]
    for i in range(3):
        y = -3.0 * i
        instance(f"pvq_b{i}", "id1067_track_lod0", (0, y, 0), C)
        instance(f"pvq_s{i}", "id1067_sleepers_lod0", (0, y - sp, 0), C)
        for side, xx in (("left", -RO), ("right", RO)):
            instance(f"pvq_f{side}{i}", f"id1067_fasteners_{side}_lod0", (xx, y - sp, 0), C)
            for j in range(2):
                instance(f"pvq_r{side}{i}{j}", f"id1067_rail_{side}_lod0", (xx, y - 1.5 * j, 0), C)
    ycrib = -(P["SLEEPER_PITCH"] * 2)  # tengah celah antar bantalan ke-2 dan ke-3
    blades = [instance("pvq_bl", "id1067_blade_left", (-RO + 0.075, 0.0, 0.0), C), instance("pvq_br", "id1067_blade_right", (RO - 0.075, 0.0, 0.0), C)]
    body = instance("pvq_body", "id1067_pm_kanan_body", (PM_TRACKSIDE, ycrib, 0.0), C)
    rod = instance("pvq_rod", "id1067_pm_kanan_rod", (PM_TRACKSIDE, ycrib, 0.0), C)
    W, H = 1600, 900
    view = ((3.6, ycrib + 2.6, 1.7), (0.9, ycrib - 0.3, 0.1))
    shots = (("09_mesin_wesel_bsg9_mode0.png", 0, 0.0), ("10_mesin_wesel_bsg9_mode1.png", PM_ANIM_END, -PM_THROW))
    for fn, fr, dx in shots:
        rod.location.x = PM_TRACKSIDE + dx  # posisi sama dengan helper b.r. pada frame fr (dicek di pm_stats.json)
        # lidah menempel ke rel kiri (normal) / kanan (terbalik)
        blades[0].rotation_euler.z = math.radians(0.0 if fr == 0 else 0.9)
        blades[1].rotation_euler.z = math.radians(-0.9 if fr == 0 else 0.0)
        render_to(cam(C, f"cam_pmq{fr}", view[0], view[1], 30), os.path.join(PREV, fn), W, H)
    rod.location.x = PM_TRACKSIDE
    TW, TH = 240, 180
    thc = cam(C, "thq_pm", (3.0, ycrib + 1.6, 1.3), (1.2, ycrib, 0.15), 35)
    render_to(thc, os.path.join(IMPORT, PM_FOLDERS[1], "thumbnail.jpg"), TW, TH, 48, "JPEG")
    # sisi kiri: mesin versi kiri di sisi kiri jalur, kamera dicerminkan
    body.data = bpy.data.objects["id1067_pm_kiri_body"].data
    rod.data = bpy.data.objects["id1067_pm_kiri_rod"].data
    body.location.x = rod.location.x = -PM_TRACKSIDE
    thc2 = cam(C, "thq_pmki", (-3.0, ycrib + 1.6, 1.3), (-1.2, ycrib, 0.15), 35)
    render_to(thc2, os.path.join(IMPORT, PM_FOLDERS[-1], "thumbnail.jpg"), TW, TH, 48, "JPEG")
    bpy.data.collections["EXPORT"].hide_render = False

# =============================================================================================
# TAMBAHAN 4: bantalan beton kotor, track tanpa ballast (beton & kayu)
#   - tex_extra : atlas kayu id1067w_wood (2048) dibuat dengan numpy; atlas id1067k_sleeper = salinan atlas rel
#                 dengan region beton yang dikotori (debu ballast, rembesan karat dudukan rel, noda oli)
#   - extra_geo : mesh bantalan kotor, bantalan kayu + pelat landas/tirpon, mesh tersembunyi track tanpa ballast
#   - aset      : ID_1067_VarLibrary2 (kind mesh) + 8 aset procedural-track (lihat EXTRA_ASSETS)
# =============================================================================================
VARLIB2 = os.path.join(IMPORT, "ID_1067_VarLibrary2")
MAT_WOOD = "id1067w_wood.m.pbrmetal"
MAT_DIRTY = "id1067k_sleeper.m.pbrmetal"
# Bantalan kayu 1067 mm (pendekatan visual ukuran umum Indonesia 2000 x 220 x 130 mm) dengan pelat landas baja
WOOD = dict(LEN=2.000, W=0.220, H=0.130, PLATE_T=0.016, PLATE_X=0.155, PLATE_Y=0.080, CH=0.010)
WOOD["TOP"] = P["RAIL_BASE"] - WOOD["PLATE_T"]               # 0.125: pelat landas di antara kayu dan kaki rel
WOOD["BOT"] = WOOD["TOP"] - WOOD["H"]                         # -0.005
WOOD["SPACING"] = (P["SLEEPER_PITCH"] - WOOD["W"]) / 2        # spacing-length-before/after (0.19)
# atlas kayu (V dari bawah): 4 varian papan (sisi panjang), serat ujung, pelat/tirpon/klem, cadangan
W_BANDS = [(0.5 + 0.125 * i, 0.5 + 0.125 * (i + 1)) for i in range(4)]
W_END = (0.375, 0.500)
W_PLATE = (0.250, 0.375)
W_MISC = (0.000, 0.250)
# varian kecil per bantalan dalam satu mesh 3 m (geser X, putar) agar deret bantalan kayu tidak seragam
WOOD_JITTER = [(0.000, 0.0, 0), (0.018, 0.45, 1), (-0.012, -0.30, 2), (0.008, 0.25, 3), (-0.020, -0.40, 1)]

def fnoise(h, w, sy, sx, rng):
    """Noise gaussian anisotropik (korelasi sy baris, sx kolom, dalam piksel), mean 0 std 1, periodik."""
    n = rng.standard_normal((h, w))
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.rfftfreq(w)[None, :]
    g = np.exp(-2.0 * np.pi ** 2 * ((fx * sx) ** 2 + (fy * sy) ** 2))
    o = np.fft.irfft2(np.fft.rfft2(n) * g, s=(h, w))
    return (o - o.mean()) / (o.std() + 1e-9)

def sstep(x, a, b):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)

def srgb_to_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

def height_to_normal(hgt, k):
    """Normal tangent-space (+Y = arah V naik, konvensi Blender/OpenGL) dari peta tinggi (indeks baris = V naik)."""
    du = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * 0.5
    dv = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * 0.5
    n = np.stack([-du * k, -dv * k, np.ones_like(hgt)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5

def wood_band(h, w, tone, rng, photo=None):
    """Sisi panjang bantalan kayu tua: serat memanjang (U = panjang bantalan 2 m, V = keliling penampang 0,48 m).
    photo: array linear (h, w, 3) dari foto sisi kayu; noda pelat, tanah dan retak tetap ditambahkan di atasnya."""
    fine = fnoise(h, w, 1.2, 160, rng)
    med = fnoise(h, w, 5.0, 420, rng)
    blot = fnoise(h, w, 30.0, 260, rng)
    cr = fnoise(h, w, 3.0, 520, rng)
    seg = sstep(fnoise(h, w, 50.0, 300, rng), 0.35, 0.9)
    crack = (1 - sstep(np.abs(cr), 0.0, 0.09)) * seg           # retak memanjang mengikuti serat
    u = np.linspace(0, 1, w)[None, :]
    t = np.linspace(0, 1, h)[:, None]
    seat = np.zeros((1, w))
    for uc in (0.5 - P["RAIL_OFFSET"] / WOOD["LEN"], 0.5 + P["RAIL_OFFSET"] / WOOD["LEN"]):
        seat = np.maximum(seat, np.exp(-((u - uc) / 0.075) ** 2))   # noda karat/oli di sekitar pelat landas
    seat = seat * (0.6 + 0.4 * sstep(fnoise(h, w, 8.0, 40.0, rng), -1, 1.5))
    side_low = np.maximum(1 - sstep(t, 0.0, 0.22), sstep(t, 0.78, 1.0))  # bagian bawah sisi: kotor tanah
    soil = side_low * (0.55 + 0.45 * sstep(fnoise(h, w, 10.0, 60.0, rng), -1.2, 1.2))
    if photo is not None:
        lum = photo.mean(-1)
        rel = lum / (box_blur_wrap(lum, 6) + 1e-4)
        crack = np.maximum(crack * 0.25, sstep(1.0 - rel, 0.22, 0.55))   # retak = piksel jauh lebih gelap dari sekitarnya
        col = photo * (1.0 + 0.08 * blot[..., None]) * (1 - 0.20 * crack[..., None])
        hgt = 0.5 + np.clip(0.6 * (rel - 1.0), -0.25, 0.25) + 0.04 * med - 0.45 * crack
    else:
        base = np.array(tone)[None, None, :]
        col = base * (1.0 + 0.22 * fine[..., None] + 0.14 * med[..., None] + 0.20 * blot[..., None])
        gray = np.array([0.20, 0.19, 0.175]) * (1.0 + 0.1 * fine[..., None])          # serat yang memutih kena cuaca
        col = col * (1 - 0.30 * sstep(med, 0.6, 1.8)[..., None]) + gray * 0.30 * sstep(med, 0.6, 1.8)[..., None]
        col = col * (1 - 0.65 * crack[..., None])
        hgt = 0.5 + 0.10 * fine + 0.06 * med - 0.55 * crack
    col = col * (1 - 0.45 * seat[..., None]) + np.array([0.075, 0.035, 0.018]) * 0.45 * seat[..., None]
    col = col * (1 - 0.40 * soil[..., None]) + np.array([0.085, 0.065, 0.045]) * 0.40 * soil[..., None]
    rough = np.clip(0.80 + 0.05 * fine + 0.10 * crack - 0.18 * seat, 0.45, 0.97)
    ao = np.clip(1.0 - 0.55 * crack - 0.06 * np.clip(-fine, 0, 2), 0.3, 1.0)
    return col, hgt, rough, ao

def wood_end(h, w, rng, pith, photo=None):
    """Penampang ujung (serat cincin tahun + retak radial). U = lebar 0,22 m, V = tinggi 0,13 m.
    photo: array linear (h, w, 3) potongan foto ujung kayu (pengganti cincin procedural)."""
    y = (np.linspace(0, 1, w)[None, :] - 0.5) * WOOD["W"]
    z = np.linspace(0, 1, h)[:, None] * WOOD["H"]
    warp = fnoise(h, w, 25, 25, rng) * 0.0015
    r = np.hypot(y - pith[0], z - pith[1]) + warp
    ang = np.arctan2(z - pith[1], y - pith[0])
    rings = 0.5 + 0.5 * np.sin(2 * np.pi * r / 0.0045)
    rad = np.abs(np.sin(ang * 7 + 2 * fnoise(h, w, 40, 40, rng)))
    crack = (1 - sstep(rad, 0.0, 0.05)) * sstep(r, 0.02, 0.06)
    col = np.array([0.15, 0.10, 0.065])[None, None, :] * (0.78 + 0.25 * rings[..., None])
    col = col * (1 - 0.7 * crack[..., None])
    edge = np.minimum(np.minimum(np.linspace(0, 1, w)[None, :], 1 - np.linspace(0, 1, w)[None, :]) * 4, 1) * \
        np.minimum(np.minimum(np.linspace(0, 1, h)[:, None], 1 - np.linspace(0, 1, h)[:, None]) * 4, 1)
    if photo is not None:
        lum = photo.mean(-1)
        rel = lum / (box_blur_wrap(lum, 5) + 1e-4)
        crack = sstep(1.0 - rel, 0.25, 0.6)
        rings = np.clip(0.5 + 2.0 * (rel - 1.0), 0, 1)
        col = photo.copy()
    col = col * (0.55 + 0.45 * edge[..., None])
    hgt = 0.5 + 0.08 * rings - 0.6 * crack
    rough = np.clip(0.88 + 0.06 * rings + 0.05 * crack, 0, 1)
    ao = np.clip(1.0 - 0.6 * crack, 0.3, 1.0) * (0.75 + 0.25 * edge)
    return col, hgt, rough, ao

def steel_region(h, w, rng):
    """Pelat landas, kepala tirpon, klem: baja berkarat dengan bagian aus mengilap (metallic 1)."""
    n1 = fnoise(h, w, 18, 18, rng)
    n2 = fnoise(h, w, 3, 3, rng)
    rust = sstep(n1, -0.6, 0.8)
    worn = sstep(n1 + 0.5 * n2, 1.5, 2.2)
    col = np.array([0.040, 0.036, 0.033]) * (1 - rust[..., None]) + np.array([0.13, 0.055, 0.025]) * rust[..., None]
    col = col * (0.85 + 0.15 * n2[..., None])
    col = col * (1 - worn[..., None]) + np.array([0.50, 0.50, 0.51]) * worn[..., None]   # aus: logam terang (sRGB >= 170)
    hgt = 0.5 + 0.12 * n2 + 0.10 * rust
    rough = np.clip(0.62 + 0.25 * rust - 0.40 * worn, 0.2, 1)
    metal = (worn > 0.5).astype(np.float64)   # biner: hanya bagian aus mengilap yang logam
    return col, hgt, rough, metal

WOOD_SIDE_SRC = "KAYU_BANTALAN_SISI.png"
WOOD_END_SRC = "KAYU_BANTALAN_UJUNG.png"
WOOD_SIDE_LIN = 0.14     # kecerahan rata-rata linear sisi kayu (foto sRGB 126 terlalu terang untuk bantalan tua)
WOOD_END_LIN = 0.11      # ujung serat sedikit lebih gelap dari sisi
WOOD_SIDE_M = 1.00       # satu ulangan foto sisi = 1,0 m sepanjang bantalan (0,5 m terlihat berulang)
WOOD_BAND_TINT = [(0.85, (1.00, 0.97, 0.92)), (1.00, (1.0, 1.0, 1.0)), (0.92, (1.03, 0.98, 0.92)), (1.10, (0.97, 0.98, 1.00))]

def resize_np(a, w, h):
    """Bilinear sederhana (H, W, C) -> (h, w, C)."""
    H, W = a.shape[:2]
    ys = np.clip((np.arange(h) + 0.5) * H / h - 0.5, 0, H - 1)
    xs = np.clip((np.arange(w) + 0.5) * W / w - 0.5, 0, W - 1)
    y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int)
    y1 = np.minimum(y0 + 1, H - 1); x1 = np.minimum(x0 + 1, W - 1)
    fy = (ys - y0)[:, None, None]; fx = (xs - x0)[None, :, None]
    top = a[y0][:, x0] * (1 - fx) + a[y0][:, x1] * fx
    bot = a[y1][:, x0] * (1 - fx) + a[y1][:, x1] * fx
    return top * (1 - fy) + bot * fy

def wood_photos(S):
    """Foto kayu (AI) -> pita sisi dan 4 potongan ujung, linear, sudah diskalakan ke atlas. None bila foto tidak ada."""
    sp, ep = os.path.join(TEXSRC, WOOD_SIDE_SRC), os.path.join(TEXSRC, WOOD_END_SRC)
    if not (os.path.exists(sp) and os.path.exists(ep)):
        return None
    bh = int(round((W_BANDS[0][1] - W_BANDS[0][0]) * S))
    tw = int(round(S * WOOD_SIDE_M / WOOD["LEN"]))                      # 1024 px = 1,0 m
    th = int(round(bh * WOOD_SIDE_M / (WOOD["W"] + 2 * WOOD["H"])))   # 0,50 m dalam skala V (keliling sisi+atas+sisi 0,48 m)
    tile = make_seamless(load_photo_lin(sp, tw, th))
    tile = tile * (WOOD_SIDE_LIN / tile.mean())
    def band(i, h):
        g, tint = WOOD_BAND_TINT[i % 4]
        t = np.roll(np.roll(tile, (i * 97) % th, 0), (i * 211) % tw, 1)
        if i % 2:
            t = t[:, ::-1]
        rep_ = np.tile(t, (h // th + 2, S // tw + 1, 1))[:h, :S]
        return np.clip(rep_ * g * np.array(tint)[None, None, :], 0, 1)
    e = load_photo_lin(ep, 1024, 1024)
    e = e * (WOOD_END_LIN / e.mean())
    ch = int(round(1024 * WOOD["H"] / WOOD["W"]))                       # potongan rasio 22:13
    q, eh = S // 4, int(round((W_END[1] - W_END[0]) * S))
    ends = []
    for k, y0 in enumerate((29, (1024 - ch) // 2, 1024 - ch - 29, (1024 - ch) // 2)):
        c = e[y0:y0 + ch]
        if k == 3:
            c = c[::-1, ::-1]
        ends.append(np.clip(resize_np(c, q, eh), 0, 1))
    return band, ends

def stage_tex_extra():
    log("== tex_extra")
    os.makedirs(VARLIB2, exist_ok=True)
    rng = np.random.default_rng(P["SEED"] + 4)
    S = P["TEX"]
    alb = np.zeros((S, S, 3)); hgt = np.full((S, S), 0.5); rough = np.full((S, S), 0.85)
    ao = np.ones((S, S)); metal = np.zeros((S, S))
    def put(rect, c, h_, r_, a_=None, m_=None, u0=0, u1=None):
        r0, r1 = int(rect[0] * S), int(rect[1] * S)
        c0, c1 = u0, (u1 if u1 is not None else S)
        alb[r0:r1, c0:c1] = c; hgt[r0:r1, c0:c1] = h_; rough[r0:r1, c0:c1] = r_
        if a_ is not None: ao[r0:r1, c0:c1] = a_
        if m_ is not None: metal[r0:r1, c0:c1] = m_
    tones = [(0.060, 0.043, 0.031), (0.115, 0.095, 0.075), (0.085, 0.058, 0.038), (0.140, 0.128, 0.112)]
    wp = wood_photos(S)
    log("tex_extra: kayu dari foto" if wp else "tex_extra: kayu procedural (foto kayu tidak ada)")
    for i, rect in enumerate(W_BANDS):
        h = int((rect[1] - rect[0]) * S)
        c, h_, r_, a_ = wood_band(h, S, tones[i], rng, photo=wp[0](i, h) if wp else None)
        put(rect, c, h_, r_, a_)
    piths = [(0.03, 0.30), (-0.06, -0.12), (0.10, 0.22), (-0.02, 0.06)]
    q = S // 4
    for i in range(4):
        h = int((W_END[1] - W_END[0]) * S)
        c, h_, r_, a_ = wood_end(h, q, rng, piths[i], photo=wp[1][i] if wp else None)
        put(W_END, c, h_, r_, a_, u0=i * q, u1=(i + 1) * q)
    h = int((W_PLATE[1] - W_PLATE[0]) * S)
    c, h_, r_, m_ = steel_region(h, S, rng)
    put(W_PLATE, c, h_, r_, m_=m_)
    h = int((W_MISC[1] - W_MISC[0]) * S)
    c, h_, r_, a_ = wood_band(h, S, tones[1], rng, photo=wp[0](5, h) if wp else None)
    put(W_MISC, c, h_, r_, a_)
    nrm = height_to_normal(hgt, 6.0)
    par = np.zeros((S, S, 4)); par[..., 1] = rough; par[..., 2] = ao; par[..., 3] = metal
    for k, arr, kind in (("albedo", _u8(to_srgb(np.clip(alb, 0, 1))), "albedo"), ("normal", _u8(nrm), "normal"), ("parameters", _u8(par), "param")):
        fn = f"id1067w_wood_{k}.png"
        write_png(os.path.join(VARLIB2, fn), _top(arr))
        write_textxt(VARLIB2, fn, kind)
    # ---- atlas bantalan kotor: salinan atlas rel, region beton (R_CONC) dikotori
    def load_raw(fn):
        im = bpy.data.images.load(os.path.join(LIB, fn), check_existing=False)
        im.colorspace_settings.name = "Non-Color"
        im.alpha_mode = "CHANNEL_PACKED"
        a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
        im.pixels.foreach_get(a)
        a = a.reshape(im.size[1], im.size[0], 4)   # baris 0 = V=0 (bawah), sama dengan indeks atlas di script ini
        bpy.data.images.remove(im)
        return a
    ralb, rnrm, rpar = load_raw("id1067_rail_albedo.png"), load_raw("id1067_rail_normal.png"), load_raw("id1067_rail_parameters.png")
    r0, r1 = int(R_CONC[0] * S), int(R_CONC[1] * S)
    h = r1 - r0
    lin = srgb_to_lin(ralb[r0:r1, :, :3].astype(np.float64))
    x = (np.linspace(0, 1, S)[None, :] - 0.5) * 2.2          # meter sepanjang bantalan (conc_uv: 2,2 m per U)
    dust = sstep(fnoise(h, S, 40, 55, rng), -1.0, 1.2) * 0.42 + 0.22
    seat = np.zeros((1, S))
    for xs in (-P["RAIL_OFFSET"], P["RAIL_OFFSET"]):
        seat = np.maximum(seat, np.exp(-((x - xs) / 0.22) ** 2))
    runs = 0.55 + 0.45 * sstep(fnoise(h, S, 45, 3.0, rng), -0.5, 1.5)     # rembesan karat menurun
    rust = seat * runs * 0.62
    inner = (1 - sstep(np.abs(x), 0.38, 0.52)) * (0.5 + 0.5 * sstep(fnoise(h, S, 20, 30, rng), -1, 1.5)) * 0.38
    oil = sstep(fnoise(h, S, 9, 11, rng), 1.2, 2.0) * 0.70
    def blend(c, m, col):
        return c * (1 - m[..., None]) + np.array(col)[None, None, :] * m[..., None]
    lin = blend(lin, dust * np.ones_like(seat), (0.16, 0.122, 0.085))
    lin = blend(lin, inner * np.ones((h, S)), (0.075, 0.058, 0.045))
    lin = blend(lin, rust * np.ones((h, S)), (0.13, 0.050, 0.020))
    lin = blend(lin, oil, (0.028, 0.026, 0.025))
    ralb[r0:r1, :, :3] = to_srgb(np.clip(lin, 0, 1))
    rpar[r0:r1, :, 1] = np.clip(rpar[r0:r1, :, 1] + 0.05 * dust - 0.30 * oil, 0.04, 1.0)
    rpar[r0:r1, :, 2] = np.clip(rpar[r0:r1, :, 2] * (1 - 0.15 * inner - 0.2 * oil), 0, 1)
    # region atlas kotor dalam format rail_regions.npz (linear, baris 0 = V 0) untuk strip LOD jauh BantalanKotor
    rr = {k: v.astype(np.float32) for k, v in np.load(os.path.join(WORK, "rail_regions.npz")).items()}
    rr["albedo"][r0:r1, :, :3] = np.clip(lin, 0, 1)
    rr["rough"][r0:r1, :, :3] = rpar[r0:r1, :, 1:2]
    np.savez_compressed(os.path.join(WORK, "rail_regions_kotor.npz"), **{k: v.astype(np.float16) for k, v in rr.items()})
    for k, arr, kind in (("albedo", _u8(ralb[..., :3]), "albedo"), ("normal", _u8(rnrm[..., :3]), "normal"), ("parameters", _u8(rpar), "param")):
        fn = f"id1067k_sleeper_{k}.png"
        write_png(os.path.join(VARLIB2, fn), _top(arr))
        write_textxt(VARLIB2, fn, kind)
    log("tex_extra: atlas kayu + atlas bantalan kotor ditulis")

# ---- geometri bantalan kayu
def _xform_into(mb, tmp, fn):
    base = len(mb.v)
    mb.v += [fn(v) for v in tmp.v]
    mb.f += [tuple(i + base for i in f) for f in tmp.f]
    mb.uv += tmp.uv
    mb.mi += tmp.mi

def build_wood_sleeper(mb, yc, lod, band=0, dx=0.0, yaw_deg=0.0, length=None, single=False):
    """Bantalan kayu: penampang persegi dengan chamfer (LOD0), kotak (LOD1), hanya sisi atas (LOD2).
    UV: sisi panjang dibuka mengelilingi penampang ke salah satu W_BANDS; ujung ke W_END (seperempat per varian)."""
    L = length or WOOD["LEN"]
    W, H, zt, zb = WOOD["W"], WOOD["H"], WOOD["TOP"], WOOD["BOT"]
    ch = WOOD["CH"] if lod == 0 else 0.0
    tmp = MB()
    bv = W_BANDS[band]
    if lod == 2:
        cs = [(W / 2, zt), (-W / 2, zt)]
    elif ch > 0:
        cs = [(W / 2, zb), (W / 2, zt - ch), (W / 2 - ch, zt), (-W / 2 + ch, zt), (-W / 2, zt - ch), (-W / 2, zb)]
    else:
        cs = [(W / 2, zb), (W / 2, zt), (-W / 2, zt), (-W / 2, zb)]
    arc = [0.0]
    for i in range(1, len(cs)):
        arc.append(arc[-1] + math.hypot(cs[i][0] - cs[i - 1][0], cs[i][1] - cs[i - 1][1]))
    tot = arc[-1]
    xs = [-L / 2, -L / 4, 0.0, L / 4, L / 2] if (single or lod == 0) else [-L / 2, L / 2]
    rows = [[tmp.vert((xx, y, z)) for (y, z) in cs] for xx in xs]
    start = len(tmp.f)
    for i in range(len(xs) - 1):
        for j in range(len(cs) - 1):
            idx = (rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j])
            uvs = [region_uv((0.0, 1.0), bv, (xs[a] + L / 2) / L, arc[b] / tot)
                   for a, b in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))]
            tmp.face(idx, uvs)
    if lod < 2:
        eu = (band * 0.25, band * 0.25 + 0.25)
        for row in (rows[0], rows[-1]):
            tmp.face(tuple(row), [region_uv(eu, W_END, tmp.v[k][1] / W + 0.5, (tmp.v[k][2] - zb) / H) for k in row])
        # sisi bawah: track tanpa ballast bisa dilihat dari bawah (jembatan)
        bot = [rows[0][0], rows[-1][0], rows[-1][-1], rows[0][-1]]
        tmp.face(tuple(bot), [region_uv((0.0, 1.0), bv, (tmp.v[k][0] + L / 2) / L, 0.02 if tmp.v[k][1] > 0 else 0.98) for k in bot])
    orient_outward(tmp, start, lambda c: (0.0 if abs(c.x) < L / 2 - 1e-4 else c.x * 0.5, 0.0, (zt + zb) / 2) if lod < 2 else (c.x, 0.0, zt - 1.0))
    ca, sa = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    _xform_into(mb, tmp, lambda v: (v[0] * ca - v[1] * sa + dx, yc + v[0] * sa + v[1] * ca, v[2]))

def build_wood_sleepers(lod):
    mb = MB()
    for i in range(P["SLEEPERS_PER_MESH"]):
        dx, yaw, band = WOOD_JITTER[i]
        yc = -(WOOD["W"] / 2 + i * P["SLEEPER_PITCH"])
        if lod == 2:
            dx, yaw = 0.0, 0.0
        build_wood_sleeper(mb, yc, lod, band, dx, yaw)
    return mb

def build_wood_sleeper_single():
    """Bearer kayu seragam (diregangkan Trainz ke arah X di area wesel)."""
    mb = MB()
    build_wood_sleeper(mb, -WOOD["W"] / 2, 1, 0, single=True)
    return mb

def plate_uv(sub, yc):
    rects = {"plate": (0.0, 0.5), "spike": (0.5, 0.75), "clip": (0.75, 1.0)}
    return lambda p_, n: box_uv(p_, n, rects[sub], W_PLATE, 0.40, 0.20, ofs=(0.0, yc, P["RAIL_BASE"]))

def add_cyl_z(mb, x, y, z0, z1, r, sides, uvfn):
    """Silinder tegak (kepala tirpon) dengan tutup atas."""
    ring0 = [mb.vert((x + r * math.cos(2 * math.pi * k / sides), y + r * math.sin(2 * math.pi * k / sides), z0)) for k in range(sides)]
    ring1 = [mb.vert((x + r * math.cos(2 * math.pi * k / sides), y + r * math.sin(2 * math.pi * k / sides), z1)) for k in range(sides)]
    start = len(mb.f)
    for k in range(sides):
        k2 = (k + 1) % sides
        idx = (ring0[k], ring0[k2], ring1[k2], ring1[k])
        mb.face(idx, [uvfn(mb.v[i], (1, 0, 0)) for i in idx])
    mb.face(tuple(ring1), [uvfn(mb.v[i], (0, 0, 1)) for i in ring1])
    orient_outward(mb, start, (x, y, (z0 + z1) / 2))

def build_tieplate(mb, yc, lod, slide=False, outer_sgn=None):
    """Pelat landas + 4 tirpon + 2 klem kaki rel (penambat kaku bantalan kayu, pendekatan visual), pusat di rel."""
    rb, zt = P["RAIL_BASE"], WOOD["TOP"]
    PX, PY = WOOD["PLATE_X"], WOOD["PLATE_Y"]
    if slide:
        add_box(mb, -0.26, 0.26, yc - 0.0676, yc + 0.0676, zt, rb, plate_uv("plate", yc))
        return
    add_box(mb, -PX, PX, yc - PY, yc + PY, zt, rb, plate_uv("plate", yc))
    if lod == 2:
        return
    for s in (1, -1):
        a, b = sorted((s * 0.072, s * 0.090))
        add_box(mb, a, b, yc - PY + 0.010, yc + PY - 0.010, rb, rb + 0.013, plate_uv("plate", yc))   # rusuk bahu pelat
        sides = 8 if lod == 0 else 4
        for yy in (-0.048, 0.048):
            add_cyl_z(mb, s * 0.118, yc + yy, rb, rb + 0.016, 0.014, sides, plate_uv("spike", yc))
        if lod == 0:
            a, b = sorted((s * 0.060, s * 0.100))
            add_box(mb, a, b, yc - 0.022, yc + 0.022, rb + 0.011, rb + 0.020, plate_uv("clip", yc))   # klem kaki rel
            add_cyl_z(mb, s * 0.090, yc, rb + 0.020, rb + 0.030, 0.011, 6, plate_uv("spike", yc))   # mur klem

def build_wood_chairs(lod):
    mb = MB()
    for i in range(P["SLEEPERS_PER_MESH"]):
        build_tieplate(mb, -(WOOD["W"] / 2 + i * P["SLEEPER_PITCH"]), lod)
    return mb

def build_wood_chair_single():
    mb = MB()
    build_tieplate(mb, -WOOD["W"] / 2, 0)
    return mb

def build_wood_slidechair(side):
    mb = MB()
    build_tieplate(mb, 0.0, 0, slide=True, outer_sgn=(-1 if side == "left" else 1))
    return mb

def build_none_strip():
    """Mesh 'ballast' untuk track tanpa ballast: satu bidang 1 mm x 12 m di dalam kaki rel kiri (tertutup rel,
    tidak terlihat). Procedural track memerlukan mesh pada aset utama; bidang ini hanya memenuhi syarat itu."""
    mb = MB()
    x, z0, z1, L = -P["RAIL_OFFSET"], P["RAIL_BASE"] + 0.002, P["RAIL_BASE"] + 0.003, P["TRACK_MESH_LEN"]
    pts = [(x, 0.0, z0), (x, -L, z0), (x, -L, z1), (x, 0.0, z1)]
    mb.poly(pts, [region_uv((0.0, 1.0), W_MISC, 0.1, 0.1), region_uv((0.0, 1.0), W_MISC, 0.9, 0.1),
                  region_uv((0.0, 1.0), W_MISC, 0.9, 0.2), region_uv((0.0, 1.0), W_MISC, 0.1, 0.2)])
    return mb

def stage_extra_geo():
    log("== extra_geo")
    os.makedirs(VARLIB2, exist_ok=True)
    for f in os.listdir(VARLIB2):
        if f.lower().endswith(".fbx"):
            os.remove(os.path.join(VARLIB2, f))
    clear_collection("EXPORT_EXTRA")
    C = coll("EXPORT_EXTRA")
    mw = pbr_material(MAT_WOOD, VARLIB2, "id1067w_wood")
    mk_ = pbr_material(MAT_DIRTY, VARLIB2, "id1067k_sleeper")
    stats = {}
    def mk(name, mb, mat, desc, smooth=35):
        o = mb.build(name, [mat], C, smooth_angle=smooth)
        stats[name] = mesh_stats(o, desc)
        return o
    for lod in (0, 1, 2):
        mk(f"id1067k_sleepers_lod{lod}", build_sleepers(lod), mk_, f"Bantalan beton kotor LOD{lod} (geometri = bantalan utama)")
        mk(f"id1067w_sleepers_lod{lod}", build_wood_sleepers(lod), mw, f"Bantalan kayu LOD{lod} (5 bantalan, 4 varian papan)", 30)
        for side in ("left", "right"):
            mk(f"id1067w_tieplates_{side}_lod{lod}", build_wood_chairs(lod), mw, f"Pelat landas + tirpon {side} LOD{lod}", 30)
    mk("id1067k_sleeper_single", build_sleeper_single(), mk_, "Bearer beton kotor (sleeper_single)")
    mk("id1067w_sleeper_single", build_wood_sleeper_single(), mw, "Bearer kayu (sleeper_single)", 30)
    for side in ("left", "right"):
        mk(f"id1067w_tieplate_single_{side}", build_wood_chair_single(), mw, f"Pelat landas tunggal {side} (chair_single)", 30)
        mk(f"id1067w_slidechair_{side}", build_wood_slidechair(side), mw, f"Pelat geser kayu {side} (blade_slidechair)", 30)
    mk("id1067n_none", build_none_strip(), mw, "Mesh aset utama track tanpa ballast (1 mm, tersembunyi di kaki rel)")
    for m in (mw, mk_):
        material_mode(m, "export")
    for ob in C.objects:
        export_fbx(ob, VARLIB2)
    for m in (mw, mk_):
        material_mode(m, "preview")
    # cek: bantalan kayu menempel di bawah pelat, pelat menempel di bawah kaki rel
    w0 = bpy.data.objects["id1067w_sleepers_lod0"].data
    p0 = bpy.data.objects["id1067w_tieplates_left_lod0"].data
    chk = {"wood_top_z": round(max(v.co.z for v in w0.vertices), 5), "wood_bot_z": round(min(v.co.z for v in w0.vertices), 5),
           "plate_bot_z": round(min(v.co.z for v in p0.vertices), 5),
           "plate_top_z": round(max(v.co.z for v in p0.vertices if abs(v.co.x) > 0.11 and abs(v.co.x) < 0.16 and v.co.z < P["RAIL_BASE"] + 0.001), 5),
           "rail_base_z": round(P["RAIL_BASE"], 5), "wood_spacing": round(WOOD["SPACING"], 4),
           "none_strip_x": round(P["RAIL_OFFSET"], 4)}
    with open(os.path.join(WORK, "extra_stats.json"), "w") as f:
        json.dump({"meshes": stats, "checks": chk}, f, indent=1)
    log(f"extra_geo: {len(stats)} FBX", json.dumps(chk))

# ---- aset & config
EXTRA_ASSETS = [  # folder, username
    ("ID_1067_VarLibrary2", "ID Track 1067 Concrete PBR - Variant Library 2"),
    ("ID_1067_SleepersKotor", "ID Track 1067 Concrete PBR - Sleepers Kotor"),
    ("ID_1067_Track_BantalanKotor", "ID Track 1067 Concrete PBR - Bantalan Kotor"),
    ("ID_1067_SleepersTanpaBallast", "ID Track 1067 Concrete PBR - Sleepers Tanpa Ballast"),
    ("ID_1067_Track_TanpaBallast", "ID Track 1067 Concrete PBR - Tanpa Ballast"),
    ("ID_1067_SleepersKayu", "ID Track 1067 Bantalan Kayu - Sleepers"),
    ("ID_1067_FastenersKayuLeft", "ID Track 1067 Bantalan Kayu - Pelat Landas Left"),
    ("ID_1067_FastenersKayuRight", "ID Track 1067 Bantalan Kayu - Pelat Landas Right"),
    ("ID_1067_Track_KayuTanpaBallast", "ID Track 1067 Bantalan Kayu - Tanpa Ballast"),
]
ASSETS += [(f, 18 + i, un) for i, (f, un) in enumerate(EXTRA_ASSETS)]

# ---- varian kondisi (batch kondisi 11 Des 2026). DITAMBAHKAN DI BELAKANG: offset 0-26 milik 27 aset rilis awal
#      tidak boleh bergeser. Offset 27-37 -> KUID base+27 .. base+37.
RAIL_COND_ASSETS = {"karat": ("ID_1067_RailLibKarat", "ID_1067_RailLeftKarat", "ID_1067_RailRightKarat"),
                    "baru": ("ID_1067_RailLibBaru", "ID_1067_RailLeftBaru", "ID_1067_RailRightBaru")}
RAIL_COND_LABEL = {"karat": "Berkarat", "baru": "Baru"}
COND_TRACKS = [  # folder, kunci ballast (COND_BALLAST), kondisi rel (None = rel paket utama), username
    ("ID_1067_Track_Tanah", "tanah", None, "ID Track 1067 Concrete PBR - Ballast Bertanah"),
    ("ID_1067_Track_Lumpur", "lumpur", None, "ID Track 1067 Concrete PBR - Ballast Berlumpur"),
    ("ID_1067_Track_Rumput", "rumput", "karat", "ID Track 1067 Concrete PBR - Jarang Dipakai"),
    ("ID_1067_Track_RelKarat", "relkarat", "karat", "ID Track 1067 Concrete PBR - Rel Berkarat"),
    ("ID_1067_Track_RelBaru", "relbaru", "baru", "ID Track 1067 Concrete PBR - Rel Baru"),
]
COND_DESC = {
    "tanah": "ballast bertanah: sela batu terisi tanah cokelat dan debu, batu berlapis tanah. Rel, bantalan dan penambat paket utama.",
    "lumpur": "ballast berlumpur (mud pumping): batu setengah terbenam lumpur basah abu-cokelat. Rel, bantalan dan penambat paket utama.",
    "rumput": "jalur jarang dipakai: rumput dan tanah di sela ballast, rel berkarat penuh tanpa jalur roda mengilap.",
    "relkarat": "rel berkarat penuh (jalur mati/jarang dipakai) tanpa jalur roda mengilap, ballast standar.",
    "relbaru": "rel baru: badan dan kaki rel masih berkulit gilas (mill scale) biru-kelabu dengan bintik karat tipis, ballast baru.",
}
COND_ASSETS = []
for _c, (_lib, _l, _r) in RAIL_COND_ASSETS.items():
    _lb = RAIL_COND_LABEL[_c]
    COND_ASSETS += [(_lib, f"ID Track 1067 Concrete PBR - Rail Library {_lb}"),
                    (_l, f"ID Track 1067 Concrete PBR - Rail Left {_lb}"), (_r, f"ID Track 1067 Concrete PBR - Rail Right {_lb}")]
COND_ASSETS += [(f, un) for f, _k, _rc, un in COND_TRACKS]
ASSETS += [(f, 27 + i, un) for i, (f, un) in enumerate(COND_ASSETS)]
for _c, (_lib, _l, _r) in RAIL_COND_ASSETS.items():
    INFO_EXTRA[_lib] = ("mesh", "-", f"Salinan FBX rel/junction MeshLibrary + atlas rel {RAIL_COND_LABEL[_c].lower()}")
    INFO_EXTRA[_l] = ("procedural-track", "rail-left", f"Rel {RAIL_COND_LABEL[_c].lower()} + wingrail/checkrail/blade/stretcher")
    INFO_EXTRA[_r] = ("procedural-track", "rail-right", f"Rel {RAIL_COND_LABEL[_c].lower()} + wingrail/checkrail/blade/stretcher")
for _f, _k, _rc, _u in COND_TRACKS:
    INFO_EXTRA[_f] = ("procedural-track", "ballast", "Varian kondisi: " + COND_DESC[_k])

def stage_assets_cond():
    """Config pustaka rel kondisi, spline rel kondisi, dan 5 track varian kondisi."""
    names = json.load(open(os.path.join(WORK, "cond_libs.json")))["parts"]
    for cond, (libf, lf, rf) in RAIL_COND_ASSETS.items():
        ents = [(nm, [("mesh", f'"{tm(nm)}"'), ("auto-create", 1), ("lod-level", 2 if nm.endswith("lod2") else (1 if nm.endswith("lod1") else 0))])
                for nm in names]
        top = header(libf, "mesh", [("trainz-build", "4.6"), ("category-class", '"HM"'), ("category-region", '"ID"'),
                     ("category-era", '"1980s;1990s;2000s;2010s;2020s"'), ("mesh-table-lod-transition-distances", "0,0,0"),
                     ("description", f'"Pustaka mesh rel {RAIL_COND_LABEL[cond].lower()} untuk ID Track 1067 Concrete PBR (rel, wingrail, checkrail, lidah, stretcher). Tidak tampil di Surveyor."')])
        write_config(libf, top, [("mesh-table", ents), THUMB, ("privileges", [("permit-listing", 0)])], [])
        rail_spline_cfg("left", lf, libf)
        rail_spline_cfg("right", rf, libf)
    vl = "ID_1067_VarLibrary"
    RO = P["RAIL_OFFSET"]
    for folder, key, rc, un in COND_TRACKS:
        rl, rr_ = RAIL_COND_ASSETS[rc][1:] if rc else ("ID_1067_RailLeft", "ID_1067_RailRight")
        top = header(folder, "procedural-track", [("istrack", 1)] + COMMON + [
            ("track-type", '"ballast"'), ("track-gauge", f'{P["GAUGE"]:.3f}'), ("check-gauge", f'{P["CHECK_GAUGE"]:.3f}'),
            ("sleepers-orientation", '"straightest"'), ("track-condition", "0.9"),
            ("description", f'"Varian kondisi ID Track 1067 Concrete PBR: {COND_DESC[key]} Mendukung procedural junction."')])
        tree_ = lod(dist=600, high=lod(sub=2, dist=150, high=lod(sub=2, mesh="track-lod0"), low=lod(mesh="track-lod1")), low=lod(mesh="track-lod2"))
        blocks = [("mesh-table", [mesh_entry(f"track-lod{l}", var_mesh_name(key, "normal", l), lib=vl) for l in (0, 1, 2)]),
                  ("track", [("mesh-length", f'{P["TRACK_MESH_LEN"]:.0f}'), ("adjust-cross-section-to-ground", 0), ("track-lod-tree", tree_)]),
                  THUMB,
                  ("attached-splines", [
                      ("rail_left", [("lateral-offset", f"{-RO:.4f}"), ("use-same-direction", 1), ("spline-kuid", kuid(rl)), ("visual-only", 1)]),
                      ("rail_right", [("lateral-offset", f"{RO:.4f}"), ("use-same-direction", 1), ("spline-kuid", kuid(rr_)), ("visual-only", 1)]),
                      ("sleepers", [("lateral-offset", 0), ("use-same-direction", 1), ("spline-kuid", kuid("ID_1067_Sleepers")), ("visual-only", 1)]),
                      ("chairs_left", [("lateral-offset", f"{-RO:.4f}"), ("use-same-direction", 1), ("spline-kuid", kuid("ID_1067_FastenersLeft")), ("visual-only", 1)]),
                      ("chairs_right", [("lateral-offset", f"{RO:.4f}"), ("use-same-direction", 1), ("spline-kuid", kuid("ID_1067_FastenersRight")), ("visual-only", 1)]),
                  ])]
        write_config(folder, top, blocks, [kuid(vl)] + [kuid(f) for f in (rl, rr_, "ID_1067_Sleepers", "ID_1067_FastenersLeft", "ID_1067_FastenersRight")])

def set_obj_material(o, mat):
    for slot in o.material_slots:
        slot.link = "OBJECT"
        slot.material = mat

def stage_previews_cond():
    log("== previews_cond")
    clear_collection("PREVIEW5"); purge()
    C = coll("PREVIEW5")
    isolate("PREVIEW5")
    world_light(C)
    RO, sp = P["RAIL_OFFSET"], P["SLEEPER_SPACING"]
    gp = MB()
    gp.poly([(-14, 8, 0.0), (14, 8, 0.0), (14, -30, 0.0), (-14, -30, 0.0)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    g = gp.build("pv5_ground", [ground_material()], C, merge=False)
    g.location.z = -0.004
    rmat = {c: pbr_material(f"pv_rail_{c}", os.path.join(IMPORT, RAIL_COND_ASSETS[c][0]), "id1067_rail") for c in RAIL_COND}
    xs = {}
    for idx, (folder, key, rc, un) in enumerate(COND_TRACKS):
        x0 = (idx - 2) * 4.5
        xs[key] = x0
        for i in range(4):
            y = -3.0 * i
            instance(f"pv5_{key}_b{i}", var_mesh_name(key, "normal", 0), (x0, y, 0), C)
            instance(f"pv5_{key}_s{i}", "id1067_sleepers_lod0", (x0, y - sp, 0), C)
            for side, xx in (("left", -RO), ("right", RO)):
                instance(f"pv5_{key}_f{side}{i}", f"id1067_fasteners_{side}_lod0", (x0 + xx, y - sp, 0), C)
                for j in range(2):
                    o = instance(f"pv5_{key}_r{side}{i}{j}", f"id1067_rail_{side}_lod0", (x0 + xx, y - 1.5 * j, 0), C)
                    if rc:
                        set_obj_material(o, rmat[rc])
    W, H = 1600, 900
    render_to(cam(C, "cam_c1", (0.0, 9.0, 6.0), (0.0, -6.0, 0.0), 24), os.path.join(PREV, "18_varian_kondisi.png"), W, H)
    xl, xr = xs["lumpur"], xs["rumput"]
    render_to(cam(C, "cam_c2", (xl + 1.55, -3.2, 0.95), (xl + 0.2, -5.3, 0.08), 38), os.path.join(PREV, "19_lumpur_dekat.png"), W, H)
    render_to(cam(C, "cam_c3", (xr + 1.55, -3.2, 0.95), (xr + 0.2, -5.3, 0.08), 38), os.path.join(PREV, "20_rumput_dekat.png"), W, H)
    xk, xb = xs["relkarat"], xs["relbaru"]
    render_to(cam(C, "cam_c4", ((xk + RO + xb - RO) / 2, -3.4, 0.55), ((xk + RO + xb - RO) / 2, -5.6, 0.12), 32),
              os.path.join(PREV, "21_rel_karat_baru_dekat.png"), W, H)
    TW, TH = 240, 180
    th = {}
    for folder, key, rc, un in COND_TRACKS:
        x0 = xs[key]
        th[folder] = cam(C, "thc_" + key, (x0 + 1.6, 1.6, 1.4), (x0, -7, 0.1), 32)
    for cond, (libf, lf, rf) in RAIL_COND_ASSETS.items():
        x0 = xs["relkarat" if cond == "karat" else "relbaru"]
        th[libf] = cam(C, "thl_" + cond, (x0 + 1.2, -3.0, 0.9), (x0, -5.5, 0.1), 32)
        th[lf] = cam(C, "thrl_" + cond, (x0 - RO + 0.45, -4.1, 0.45), (x0 - RO, -4.95, 0.13), 45)
        th[rf] = cam(C, "thrr_" + cond, (x0 + RO - 0.45, -4.1, 0.45), (x0 + RO, -4.95, 0.13), 45)
    for asset, co in th.items():
        os.makedirs(os.path.join(IMPORT, asset), exist_ok=True)
        render_to(co, os.path.join(IMPORT, asset, "thumbnail.jpg"), TW, TH, 48, "JPEG")
    bpy.data.collections["EXPORT"].hide_render = False

def _sleepers_cfg(folder, lib, names, spacing, far, mid, desc):
    top = header(folder, "procedural-track", [("istrack", 0)] + COMMON + [
        ("track-type", '"sleepers"'), ("sleeper-pitch", f'{P["SLEEPER_PITCH"]:.3f}'), ("enable-pfx-collisions", 0),
        ("description", f'"{desc}"')])
    stree = lod(lod_length=2, high=lod(sub=P["SLEEPERS_PER_MESH"], mesh="sleeper_single"),
                low=lod(dist=far, high=lod(dist=mid, high=lod(dist=30, high=lod(mesh="sleepers-lod0"), low=lod(mesh="sleepers-lod1")), low=lod(mesh="sleepers-lod2")), low=[]))
    blocks = [("mesh-table", [mesh_entry(f"sleepers-lod{l}", names[l], lib=lib) for l in (0, 1, 2)] + [mesh_entry("sleeper_single", names[3], lib=lib)]),
              ("track", [("mesh-length", f'{P["SLEEPER_MESH_LEN"]:.1f}'), ("padding-length", f'{P["SLEEPER_PITCH"]:.3f}'),
                         ("spacing-length-before", f"{spacing:.3f}"), ("spacing-length-after", f"{spacing:.3f}"),
                         ("adjust-cross-section-to-ground", 0), ("dont-scale-mesh-to-fit-length", 0), ("track-lod-tree", stree)]),
              THUMB, PRIV_HIDDEN]
    write_config(folder, top, blocks, [kuid(lib)])

def _main_track_cfg(folder, desc, track_meshes, lib, tree, sleepers, chairs):
    RO = P["RAIL_OFFSET"]
    top = header(folder, "procedural-track", [("istrack", 1)] + COMMON + [
        ("track-type", '"ballast"'), ("track-gauge", f'{P["GAUGE"]:.3f}'), ("check-gauge", f'{P["CHECK_GAUGE"]:.3f}'),
        ("sleepers-orientation", '"straightest"'), ("track-condition", "0.9"), ("description", f'"{desc}"')])
    blocks = [("mesh-table", [mesh_entry(k, m, lib=lib) for k, m in track_meshes]),
              ("track", [("mesh-length", f'{P["TRACK_MESH_LEN"]:.0f}'), ("adjust-cross-section-to-ground", 0), ("track-lod-tree", tree)]),
              THUMB,
              ("attached-splines", [
                  ("rail_left", [("lateral-offset", f"{-RO:.4f}"), ("use-same-direction", 1), ("spline-kuid", kuid("ID_1067_RailLeft")), ("visual-only", 1)]),
                  ("rail_right", [("lateral-offset", f"{RO:.4f}"), ("use-same-direction", 1), ("spline-kuid", kuid("ID_1067_RailRight")), ("visual-only", 1)]),
                  ("sleepers", [("lateral-offset", 0), ("use-same-direction", 1), ("spline-kuid", kuid(sleepers)), ("visual-only", 1)]),
                  ("chairs_left", [("lateral-offset", f"{-RO:.4f}"), ("use-same-direction", 1), ("spline-kuid", kuid(chairs[0])), ("visual-only", 1)]),
                  ("chairs_right", [("lateral-offset", f"{RO:.4f}"), ("use-same-direction", 1), ("spline-kuid", kuid(chairs[1])), ("visual-only", 1)]),
              ])]
    write_config(folder, top, blocks, [kuid(lib)] + [kuid(f) for f in ("ID_1067_RailLeft", "ID_1067_RailRight", sleepers, chairs[0], chairs[1])])

def stage_assets_extra2():
    stats = json.load(open(os.path.join(WORK, "extra_stats.json")))["meshes"]
    vl = "ID_1067_VarLibrary2"
    ents = []
    for nm in sorted(stats):
        lv = 2 if nm.endswith("lod2") else (1 if nm.endswith("lod1") else 0)
        ents.append((nm, [("mesh", f'"{tm(nm)}"'), ("auto-create", 1), ("lod-level", lv)]))
    top = header(vl, "mesh", [("trainz-build", "4.6"), ("category-class", '"HM"'), ("category-region", '"ID"'),
                 ("category-era", '"1980s;1990s;2000s;2010s;2020s"'), ("mesh-table-lod-transition-distances", "0,0,0"),
                 ("description", '"Pustaka mesh varian 2 (bantalan beton kotor, bantalan kayu + pelat landas, track tanpa ballast) untuk ID Track 1067 Concrete PBR. Tidak tampil di Surveyor."')])
    write_config(vl, top, [("mesh-table", ents), THUMB, ("privileges", [("permit-listing", 0)])], [])
    sp = P["SLEEPER_SPACING"]
    # bantalan beton kotor (ballast standar): jarak LOD sama dengan bantalan utama (strip LOD jauh ballast)
    _sleepers_cfg("ID_1067_SleepersKotor", vl, ["id1067k_sleepers_lod0", "id1067k_sleepers_lod1", "id1067k_sleepers_lod2", "id1067k_sleeper_single"],
                  sp, 150, 80, "Bantalan beton monoblok agak kotor (debu ballast, rembesan karat di dudukan rel, noda oli).")
    tree_std = lod(dist=600, high=lod(sub=2, dist=150, high=lod(sub=2, mesh="track-lod0"), low=lod(mesh="track-lod1")), low=lod(mesh="track-lod2"))
    _main_track_cfg("ID_1067_Track_BantalanKotor", "Varian ID Track 1067 Concrete PBR: ballast standar dengan bantalan beton agak kotor. Rel, penambat dan procedural junction sama dengan paket utama.",
                    [(f"track-lod{l}", var_mesh_name("kotor", "normal", l)) for l in (0, 1, 2)], "ID_1067_VarLibrary", tree_std,
                    "ID_1067_SleepersKotor", ("ID_1067_FastenersLeft", "ID_1067_FastenersRight"))
    # tanpa ballast: tidak ada strip LOD jauh, jadi bantalan tetap digambar sampai 400 m (sama dengan rel)
    tree_none = lod(dist=600, high=lod(mesh="track-none"), low=lod(mesh="track-none"))
    _sleepers_cfg("ID_1067_SleepersTanpaBallast", "ID_1067_MeshLibrary", ["id1067_sleepers_lod0", "id1067_sleepers_lod1", "id1067_sleepers_lod2", "id1067_sleeper_single"],
                  sp, 400, 120, "Bantalan beton untuk track tanpa ballast (LOD sampai 400 m).")
    _main_track_cfg("ID_1067_Track_TanpaBallast", "ID Track 1067 tanpa ballast: rel R54 (pendekatan visual), bantalan beton, penambat elastis, langsung di atas permukaan tanah/lantai. Untuk emplasemen, depo, jembatan dengan lantai sendiri. Mendukung procedural junction.",
                    [("track-none", "id1067n_none")], vl, tree_none, "ID_1067_SleepersTanpaBallast", ("ID_1067_FastenersLeft", "ID_1067_FastenersRight"))
    ws = WOOD["SPACING"]
    _sleepers_cfg("ID_1067_SleepersKayu", vl, ["id1067w_sleepers_lod0", "id1067w_sleepers_lod1", "id1067w_sleepers_lod2", "id1067w_sleeper_single"],
                  ws, 400, 120, "Bantalan kayu 2000 x 220 x 130 mm (pendekatan visual), kayu tua dengan retak serat.")
    for side, folder in (("left", "ID_1067_FastenersKayuLeft"), ("right", "ID_1067_FastenersKayuRight")):
        top = header(folder, "procedural-track", [("istrack", 0)] + COMMON + [("track-type", f'"chairs-{side}"'), ("enable-pfx-collisions", 0)])
        k = f"chairs-{side}"
        ctree = lod(lod_length=2, high=lod(dist=120, high=lod(sub=P["SLEEPERS_PER_MESH"], mesh="chair_single"), low=[]),
                    low=lod(dist=120, high=lod(dist=50, high=lod(dist=15, high=lod(mesh=f"{k}-lod0"), low=lod(mesh=f"{k}-lod1")), low=lod(mesh=f"{k}-lod2")), low=[]))
        blocks = [("mesh-table", [mesh_entry(f"{k}-lod{l}", f"id1067w_tieplates_{side}_lod{l}", lib=vl) for l in (0, 1, 2)] +
                   [mesh_entry("chair_single", f"id1067w_tieplate_single_{side}", lib=vl), mesh_entry("blade_slidechair", f"id1067w_slidechair_{side}", lib=vl)]),
                  ("track", [("mesh-length", f'{P["SLEEPER_MESH_LEN"]:.1f}'), ("padding-length", f'{P["SLEEPER_PITCH"]:.3f}'),
                             ("spacing-length-before", f"{ws:.3f}"), ("spacing-length-after", f"{ws:.3f}"),
                             ("adjust-cross-section-to-ground", 0), ("dont-scale-mesh-to-fit-length", 0), ("track-lod-tree", ctree)]),
                  PRIV_HIDDEN, THUMB]
        write_config(folder, top, blocks, [kuid(vl)])
    _main_track_cfg("ID_1067_Track_KayuTanpaBallast", "ID Track 1067 bantalan kayu tanpa ballast: rel R54 (pendekatan visual), bantalan kayu tua, pelat landas + tirpon, langsung di atas permukaan tanah/lantai. Mendukung procedural junction.",
                    [("track-none", "id1067n_none")], vl, tree_none, "ID_1067_SleepersKayu", ("ID_1067_FastenersKayuLeft", "ID_1067_FastenersKayuRight"))

INFO_EXTRA.update({
    "ID_1067_VarLibrary2": ("mesh", "-", "Mesh + atlas kayu (id1067w_wood) dan atlas bantalan kotor (id1067k_sleeper)"),
    "ID_1067_SleepersKotor": ("procedural-track", "sleepers", "Bantalan beton agak kotor"),
    "ID_1067_Track_BantalanKotor": ("procedural-track", "ballast", "Ballast standar + bantalan kotor"),
    "ID_1067_SleepersTanpaBallast": ("procedural-track", "sleepers", "Bantalan beton, LOD sampai 400 m (tanpa ballast)"),
    "ID_1067_Track_TanpaBallast": ("procedural-track", "ballast", "Tanpa ballast, bantalan beton (mesh utama tersembunyi)"),
    "ID_1067_SleepersKayu": ("procedural-track", "sleepers", "Bantalan kayu 2000x220x130 mm"),
    "ID_1067_FastenersKayuLeft": ("procedural-track", "chairs-left", "Pelat landas + tirpon + klem"),
    "ID_1067_FastenersKayuRight": ("procedural-track", "chairs-right", "Pelat landas + tirpon + klem"),
    "ID_1067_Track_KayuTanpaBallast": ("procedural-track", "ballast", "Tanpa ballast, bantalan kayu (mesh utama tersembunyi)"),
})

def ground_material():
    m = bpy.data.materials.get("pv_ground") or bpy.data.materials.new("pv_ground")
    nb = NB(m)
    co = nb.coords("Object")
    n1 = nb.noise(co, 0.6, 4.0, 0.6)
    n2 = nb.noise(co, 9.0, 3.0, 0.6)
    col = nb.mix(n1, nb.rgb((0.075, 0.060, 0.045)), nb.rgb((0.11, 0.095, 0.07)))
    col = nb.mix(nb.smooth(n2, 0.55, 0.8), col, nb.rgb((0.06, 0.07, 0.035)))
    bs = nb.n("ShaderNodeBsdfPrincipled")
    nb.L(col, bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.95
    nb.L(bs.outputs[0], nb.out.inputs["Surface"])
    return m

def stage_previews_extra2():
    log("== previews_extra2")
    clear_collection("PREVIEW4"); purge()
    C = coll("PREVIEW4")
    isolate("PREVIEW4")
    world_light(C)
    RO = P["RAIL_OFFSET"]
    gp = MB()
    gp.poly([(-12, 6, 0.0), (12, 6, 0.0), (12, -30, 0.0), (-12, -30, 0.0)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    g = gp.build("pv4_ground", [ground_material()], C, merge=False)
    g.location.z = -0.004
    def track(x0, ballast, sleepers, fast, sp, prefix, n3=4):
        for i in range(n3):
            y = -3.0 * i
            if ballast:
                instance(f"{prefix}_b{i}", ballast, (x0, y, 0), C)
            instance(f"{prefix}_s{i}", sleepers, (x0, y - sp, 0), C)
            for side, xx in (("left", -RO), ("right", RO)):
                instance(f"{prefix}_f{side}{i}", fast.format(side=side), (x0 + xx, y - sp, 0), C)
                for j in range(2):
                    instance(f"{prefix}_r{side}{i}{j}", f"id1067_rail_{side}_lod0", (x0 + xx, y - 1.5 * j, 0), C)
    sp, ws = P["SLEEPER_SPACING"], WOOD["SPACING"]
    track(-4.5, None, "id1067w_sleepers_lod0", "id1067w_tieplates_{side}_lod0", ws, "pvw")
    track(0.0, None, "id1067_sleepers_lod0", "id1067_fasteners_{side}_lod0", sp, "pvn")
    track(4.5, "id1067_track_lod0", "id1067k_sleepers_lod0", "id1067_fasteners_{side}_lod0", sp, "pvk")
    W, H = 1600, 900
    render_to(cam(C, "cam_x2", (0.0, 5.5, 3.4), (0.0, -9.0, 0.0), 30), os.path.join(PREV, "15_varian_kayu_tanpaballast_kotor.png"), W, H)
    render_to(cam(C, "cam_x2w", (-4.5 + 1.5, -3.0, 0.85), (-4.5 - 0.1, -5.2, 0.05), 38), os.path.join(PREV, "16_bantalan_kayu_dekat.png"), W, H)
    render_to(cam(C, "cam_x2k", (4.5 + 1.5, -3.0, 0.95), (4.5 - 0.1, -5.2, 0.05), 38), os.path.join(PREV, "17_bantalan_kotor_dekat.png"), W, H)
    TW, TH = 240, 180
    th = {"ID_1067_VarLibrary2": cam(C, "th2_lib", (0.0, 5.5, 3.4), (0.0, -9.0, 0.0), 30),
          "ID_1067_SleepersKayu": cam(C, "th2_sw", (-4.5 + 1.2, -3.5, 0.7), (-4.5, -5.0, 0.0), 40),
          "ID_1067_FastenersKayuLeft": cam(C, "th2_fwl", (-4.5 - RO + 0.45, -4.1, 0.45), (-4.5 - RO, -4.95, 0.13), 45),
          "ID_1067_FastenersKayuRight": cam(C, "th2_fwr", (-4.5 + RO - 0.45, -4.1, 0.45), (-4.5 + RO, -4.95, 0.13), 45),
          "ID_1067_Track_KayuTanpaBallast": cam(C, "th2_tw", (-4.5 + 1.6, 1.6, 1.4), (-4.5, -7, 0.1), 32),
          "ID_1067_SleepersTanpaBallast": cam(C, "th2_sn", (0.0 + 1.2, -3.5, 0.7), (0.0, -5.0, 0.0), 40),
          "ID_1067_Track_TanpaBallast": cam(C, "th2_tn", (0.0 + 1.6, 1.6, 1.4), (0.0, -7, 0.1), 32),
          "ID_1067_SleepersKotor": cam(C, "th2_sk", (4.5 + 1.2, -3.5, 0.7), (4.5, -5.0, 0.0), 40),
          "ID_1067_Track_BantalanKotor": cam(C, "th2_tk", (4.5 + 1.6, 1.6, 1.4), (4.5, -7, 0.1), 32)}
    for asset, co in th.items():
        os.makedirs(os.path.join(IMPORT, asset), exist_ok=True)
        render_to(co, os.path.join(IMPORT, asset, "thumbnail.jpg"), TW, TH, 48, "JPEG")
    bpy.data.collections["EXPORT"].hide_render = False

# ---------------------------------------------------------------------------------------------
def stage_tex_far_var():
    """Bake ulang strip LOD jauh varian ballast (standar/baru/lama) tanpa bake ulang tile batu.
    Dipakai bila bentuk bantalan/ballast atau atlas rel berubah tetapi tile batu tidak (AUDIT_LANJUTAN.md)."""
    for c in FAR_VARIANTS:
        stage_tex_far(c)

STAGES = ["tex_ballast", "tex_rail", "tex_rail_cond", "geo", "tex_far", "compose", "export", "tex_extra", "tex_variants", "tex_far_var",
          "variants", "cond_libs", "tex_pm", "pm", "pm_sound", "extra_geo", "previews", "previews_extra", "previews_tertimbun", "previews_pm",
          "previews_extra2", "previews_cond", "assets", "validate"]

def main(stages):
    t0 = time.time()
    if re.search(r"[\\/]Users[\\/]", PKG, re.I):
        log("PERINGATAN: build dijalankan dari folder pengguna; FBX dan .blend akan memuat path ini. "
            "Untuk rilis, jalankan dari drive netral (subst T:, lihat HANDOFF.md).")
    if bpy.app.background and ("tex_ballast" in stages or "geo" in stages) and not os.path.exists(BLEND):
        bpy.ops.wm.read_homefile(use_empty=True)
    elif bpy.app.background and os.path.exists(BLEND) and bpy.data.filepath != BLEND:
        bpy.ops.wm.open_mainfile(filepath=BLEND)
    # pengaman: jangan pernah menyimpan scene lain (mis. file baru berisi Cube) ke atas id_track_1067.blend
    if os.path.exists(BLEND) and os.path.normcase(os.path.abspath(bpy.data.filepath or "")) != os.path.normcase(BLEND):
        raise RuntimeError(f"Scene yang terbuka bukan {BLEND}. Buka file itu dulu (File > Open) lalu jalankan ulang.")
    if "geo" not in stages and bpy.data.collections.get("EXPORT") is None:
        raise RuntimeError("Koleksi EXPORT tidak ada di scene ini; jalankan tahap 'geo' atau buka id_track_1067.blend yang benar.")
    setup_gpu()
    sc = scene()
    sc.unit_settings.system = "METRIC"; sc.unit_settings.scale_length = 1.0
    if "geo" not in stages and bpy.data.collections.get("EXPORT"):
        EXPORT_LIST[:] = [(o.name, "", False) for o in bpy.data.collections["EXPORT"].objects if o.type == "MESH"]
    for st in STAGES:
        if st in stages:
            globals()["stage_" + st]()
            if st not in ("validate",):
                for c in ("BAKE_BALLAST", "BAKE_RAIL", "BAKE_FAR", "BAKE_PM"):
                    cc = bpy.data.collections.get(c)
                    if cc:
                        cc.hide_render = True
                bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    with open(os.path.join(WORK, "build_log.txt"), "a", encoding="utf-8") as f:
        f.write(f"\n--- build {time.strftime('%Y-%m-%d %H:%M:%S')} tahap={stages}\n" + "\n".join(LOG) + "\n")
    log(f"selesai dalam {time.time() - t0:.1f}s")

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    req = globals().get("ID1067_STAGES") or argv or ["all"]
    if "all" in req:
        req = STAGES
    main(req)
