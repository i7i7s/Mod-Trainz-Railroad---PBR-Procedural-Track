"""
set_kuid.py - ganti KUID placeholder <kuid:CREATORID:100..106> dengan KUID milik Anda.

Pemakaian:
    python set_kuid.py <creator_user_id> <asset_id_awal> [versi_kuid2]
Contoh (angka hanya contoh, pakai ID Anda sendiri):
    python set_kuid.py 123456 1000        -> <kuid:123456:1000> ...
    python set_kuid.py 123456 1000 1      -> <kuid2:123456:1000:1> ...
Content ID harus 1..2147483648 (wiki N3V "KUID").
Hasil: MeshLibrary=<kuid:123456:1000>, Track=+1, RailLeft=+2, RailRight=+3, Sleepers=+4,
       FastenersLeft=+5, FastenersRight=+6. Pastikan ketujuh asset ID itu belum pernah Anda pakai.

Script hanya mengubah file teks di folder paket (config.txt, asset_manifest.csv). Bisa dijalankan ulang:
KUID yang sudah diganti dikenali dari file .kuid_state.json.
"""
import os, re, sys, json

SRC = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(SRC)
STATE = os.path.join(SRC, ".kuid_state.json")
PLACE_CREATOR, PLACE_BASE = "CREATORID", 100

def fmt(creator, cid, version):
    return f"<kuid2:{creator}:{cid}:{version}>" if version else f"<kuid:{creator}:{cid}>"

def main():
    # argumen ke-3 opsional: nomor versi KUID2 (1..127). Tanpa itu dipakai format <kuid:user:id>.
    if len(sys.argv) not in (3, 4) or not sys.argv[1].isdigit() or not sys.argv[2].isdigit() or (len(sys.argv) == 4 and not sys.argv[3].isdigit()):
        print(__doc__); sys.exit(1)
    creator, base = sys.argv[1], int(sys.argv[2])
    version = int(sys.argv[3]) if len(sys.argv) == 4 else 0
    if not (1 <= base and base + 26 <= 2147483648):
        raise SystemExit("Content ID harus 1..2147483648 (wiki N3V: KUID). Pilih asset_id_awal yang lebih kecil.")
    if not 0 <= version <= 127:
        raise SystemExit("Versi KUID2 maksimum 127.")
    old_c, old_b = PLACE_CREATOR, PLACE_BASE
    if os.path.exists(STATE):
        st = json.load(open(STATE)); old_c, old_b = st["creator"], st["base"]
    pat = re.compile(r"<kuid2?:" + re.escape(str(old_c)) + r":(\d+)(?::\d+)?>")
    def repl(m):
        off = int(m.group(1)) - old_b
        if not 0 <= off <= 17:
            raise SystemExit(f"KUID tak dikenal: {m.group(0)}")
        return fmt(creator, base + off, version)
    files = [os.path.join(PKG, "import", d, "config.txt") for d in os.listdir(os.path.join(PKG, "import"))]
    files.append(os.path.join(PKG, "asset_manifest.csv"))
    n = 0
    for f in files:
        if not os.path.exists(f):
            continue
        t = open(f, encoding="utf-8").read()
        t2, k = pat.subn(repl, t)
        if k:
            open(f, "w", encoding="utf-8", newline="").write(t2); n += k
    json.dump({"creator": creator, "base": base, "version": version}, open(STATE, "w"))
    print(f"{n} referensi KUID diganti -> {fmt(creator, base, version)}..{fmt(creator, base + 17, version)}")
    print("Jalankan ulang: python validate_package.py")

if __name__ == "__main__":
    main()
