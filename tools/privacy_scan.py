"""Privacy scanner for repository commits and build outputs.

Checks files for embedded Windows/macOS user directory paths and the current
runtime OS account name (never hardcoded in this script).

Usage:
    python tools/privacy_scan.py            # scan non-ignored workspace files
    python tools/privacy_scan.py import/    # scan an explicit directory/file
"""
from __future__ import annotations

import fnmatch
import getpass
import os
import re
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Build patterns without embedding literal example strings in source.
# Exclude the synthetic "someone/" fixture used in validate_package.py self-tests.
WIN_USER_RE = re.compile(rb"[A-Za-z]:\\Us" + rb"ers\\[^`\s\"'<>|*?\x00-\x1f]+")
MAC_USER_RE = re.compile(rb"/Us" + rb"ers/(?!someone/)[^`\s\"'<>|*?\x00-\x1f]+")
PNG_SIG = b"\x89PNG\r\n\x1a\n"


def get_runtime_account_tokens() -> list[bytes]:
    """Collect non-empty runtime account identifiers (never stored on disk)."""
    candidates = {
        getpass.getuser(),
        os.path.basename(os.path.expanduser("~")),
        os.environ.get("USERNAME", ""),
        os.environ.get("USER", ""),
    }
    tokens: list[bytes] = []
    for item in candidates:
        cleaned = item.strip()
        if len(cleaned) >= 3:
            tokens.append(cleaned.lower().encode("utf-8", errors="ignore"))
    return sorted(set(tokens))


def load_gitignore_patterns(gitignore_path: Path) -> list[str]:
    if not gitignore_path.is_file():
        return []
    patterns: list[str] = []
    for raw in gitignore_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("!"):
            continue
        patterns.append(line)
    return patterns


def is_ignored(rel_posix: str, is_dir: bool, patterns: list[str]) -> bool:
    """Minimal gitignore matcher supporting dir/, globs, and basenames."""
    parts = rel_posix.split("/")
    for pat in patterns:
        dir_only = pat.endswith("/")
        p = pat.rstrip("/")
        if dir_only and not is_dir:
            # Also match any file inside an ignored directory.
            if any(fnmatch.fnmatch(seg, p) or rel_posix.startswith(p + "/") for seg in parts[:-1]):
                return True
            continue
        if "/" in p:
            p_clean = p.lstrip("/")
            if fnmatch.fnmatch(rel_posix, p_clean) or rel_posix.startswith(p_clean + "/"):
                return True
        else:
            if any(fnmatch.fnmatch(seg, p) for seg in parts):
                return True
    return False


def extract_png_text_blobs(data: bytes) -> bytes:
    """Extract tEXt, zTXt, iTXt, and eXIf chunks from a PNG byte stream."""
    if not data.startswith(PNG_SIG):
        return b""
    chunks: list[bytes] = []
    pos = 8
    while pos + 12 <= len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        cdata = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype in (b"tEXt", b"iTXt", b"eXIf"):
            chunks.append(cdata)
        elif ctype == b"zTXt":
            nul = cdata.find(b"\x00")
            if nul != -1 and nul + 2 <= len(cdata):
                try:
                    chunks.append(zlib.decompress(cdata[nul + 2 :]))
                except zlib.error:
                    chunks.append(cdata)
    return b"\n".join(chunks)


def scan_file(path: Path, account_tokens: list[bytes]) -> list[str]:
    try:
        data = path.read_bytes()
    except OSError:
        return ["unreadable"]

    haystack = data
    if path.suffix.lower() == ".png" and data.startswith(PNG_SIG):
        # Scan PNG metadata chunks specifically to avoid false positives in compressed pixels.
        haystack = extract_png_text_blobs(data)

    reasons: list[str] = []
    if WIN_USER_RE.search(haystack):
        reasons.append("win-user-path")
    if MAC_USER_RE.search(haystack):
        reasons.append("mac-user-path")

    low = haystack.lower()
    if any(tok in low for tok in account_tokens):
        reasons.append("account-name")
    return reasons


def collect_targets(args: list[str]) -> list[Path]:
    if args:
        files: list[Path] = []
        for raw in args:
            target = Path(raw)
            if not target.is_absolute():
                target = ROOT / target
            if target.is_file():
                files.append(target)
            elif target.is_dir():
                for p in sorted(target.rglob("*")):
                    if p.is_file() and ".git" not in p.parts:
                        files.append(p)
        return files

    patterns = load_gitignore_patterns(ROOT / ".gitignore")
    files = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel_dir = Path(dirpath).relative_to(ROOT).as_posix()
        kept_dirs = []
        for d in sorted(dirnames):
            if d == ".git":
                continue
            d_rel = d if rel_dir == "." else f"{rel_dir}/{d}"
            if not is_ignored(d_rel, True, patterns):
                kept_dirs.append(d)
        dirnames[:] = kept_dirs

        for fn in sorted(filenames):
            f_rel = fn if rel_dir == "." else f"{rel_dir}/{fn}"
            if not is_ignored(f_rel, False, patterns):
                files.append(Path(dirpath) / fn)
    return files


def main(argv: list[str]) -> int:
    account_tokens = get_runtime_account_tokens()
    targets = collect_targets(argv)
    findings: list[tuple[str, list[str]]] = []

    for path in targets:
        reasons = scan_file(path, account_tokens)
        if reasons:
            try:
                rel = path.resolve().relative_to(ROOT.resolve()).as_posix()
            except ValueError:
                rel = path.name
            findings.append((rel, reasons))

    print(f"Scanned {len(targets)} files; findings: {len(findings)}")
    for rel, reasons in findings:
        print(f"  [FOUND] {rel} ({', '.join(reasons)})")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
