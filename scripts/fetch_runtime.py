#!/usr/bin/env python3
"""Mirror the Pyxel 3.0.8 + Pyodide web runtime so the game can host it itself.

The exported HTML usually loads Pyxel / Pyodide from kitao.dev and jsDelivr at
play time.  That means a hung or blocked CDN leaves the game stuck on its
loading screen.  This script downloads the runtime once into ``runtime/``
(gitignored), verifies it against the pinned sha256 digests below, and patches
``pyxel.js`` so that Pyodide is loaded from the mirrored copy next to it.
``scripts/build_web.sh`` then copies ``runtime/pyxel`` into ``dist/runtime`` and
the page loads everything from the same origin (Tailscale / LAN friendly, no
internet needed to play).

Usage:
    python3 scripts/fetch_runtime.py [--out runtime] [--force]
"""

import argparse
import hashlib
import os
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_OUT = os.path.join(ROOT, "runtime")
BASE = "https://kitao.dev/pyxel/"

# rel path under runtime/pyxel/ -> (sha256, bytes)
FILES = {
    "3.0.8/pyxel.js": ("a269f11d6ed1a237cf8ffbd7122f685e7e9ddaff099b643ad3a0a9e7c9066a54", 33563),
    "3.0.8/pyxel.css": ("acc47e56cbca83b559e31118b1fb954cb59e961ac90149ed1d21a1b0e0e7ce49", 2326),
    "3.0.8/import_hook.py": ("df5c581bbdcdd48398eeae836ca9e5832bf0f201ea292614ae649b804333a89e", 1927),
    "3.0.8/pyxel-3.0.8-cp311-abi3-pyemscripten_2026_0_wasm32.whl":
        ("1ad48de1d6de2ecd67eac7ccc33d1460437a56e08ced0502ec278454c11c4ec7", 5015056),
    "3.0.8/images/pyxel_logo_76x32.png": ("4272ab5584a292162215b4db039ac028b362a05c8d53077e315ff3e3409786d3", 692),
    "3.0.8/images/pyxel_icon_64x64.ico": ("62280f322d64fc702441b5216477c5b5b3f3045916eb3936e88ddd37d8dda02c", 2686),
    "3.0.8/images/click_to_start_114x14.png": ("05eaccb3b2d44225b3b8b90657d664c07abfe495336c7a8af50049886383f48c", 641),
    "3.0.8/images/touch_to_start_114x14.png": ("fb7b2c53cb9cb72ef1921094cd375723e64feed3a1b8d4d12c96694847d7305a", 629),
    "3.0.8/images/gamepad_cross_98x98.png": ("cf97365abfe0a9d4221e4300c21040fb0640fd4e18c4a5ef5a40bcb2e02a9b7e", 510),
    "3.0.8/images/gamepad_button_98x98.png": ("d5e3a83196ec9c5cdf953825c6b7b416f9a9c54921554578e2de3d1d5bb6d9d5", 879),
    "3.0.8/images/gamepad_menu_92x26.png": ("33a576bf3e6e4f0ca3dba491d86ed66c8e983dabc43a59a4e3338ba33f354309", 319),
    "pyodide/v314.0.8/pyodide.js": ("d4e1e0f06c29162eadf0c3f323c746884242b257d1faa94760442a4ac929e9a1", 18726),
    "pyodide/v314.0.8/pyodide-lock.json": ("5dc2fc119108bc148c7457dc86e7675b5c87e1cafd420b9c34c1eaef7b36c010", 119077),
    "pyodide/v314.0.8/python_stdlib.zip": ("2bd3394a145bfbbe5bbc9d9d6ab9136abbb986c6fef6c142b3a2962227aa5c28", 2545550),
    "pyodide/v314.0.8/pyodide.asm.wasm": ("e14d49ceca9b4a0e274ea918f3a898de2d3880b6e5573a6cfe1a2267ecc70329", 9597892),
    "pyodide/v314.0.8/pyodide.asm.mjs": ("22514b8be6980e28a02c8b1d6387ce8dfe666fc4edf8d547cff5dce29ff4d972", 1250259),
}

# pyxel.js normally pulls Pyodide from kitao.dev / jsDelivr.  Point it at the
# copy that sits next to the mirrored pyxel.js (../pyodide/v.../) instead.
PATCH_OLD = (
    "const PYODIDE_URL = `https://kitao.dev/pyxel/pyodide/v${PYODIDE_VERSION}/pyodide.js`;\n"
    "const PYODIDE_PACKAGE_URL = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/`;"
)
PATCH_NEW = (
    "const PYODIDE_URL = new URL(`../pyodide/v${PYODIDE_VERSION}/pyodide.js`, document.currentScript.src).href;\n"
    "const PYODIDE_PACKAGE_URL = new URL(`../pyodide/v${PYODIDE_VERSION}/`, document.currentScript.src).href;"
)
PATCH_MARK = "const PYODIDE_URL = new URL("


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url, dst, sha, size):
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "horu-horu-treasure-build"})
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read()
            if len(data) != size or hashlib.sha256(data).hexdigest() != sha:
                raise ValueError("checksum/size mismatch for %s" % url)
            tmp = dst + ".part"
            with open(tmp, "wb") as f:
                f.write(data)
            os.replace(tmp, dst)
            return
        except Exception as e:  # noqa: BLE001 - retry any network / checksum error
            last = e
            time.sleep(1.0 + attempt)
    raise SystemExit("error: could not download %s (%s)" % (url, last))


def patch_pyxel_js(path):
    text = open(path, encoding="utf-8").read()
    if PATCH_MARK in text:
        return False
    if PATCH_OLD not in text:
        raise SystemExit("error: pyxel.js layout changed; cannot patch the Pyodide URL")
    open(path, "w", encoding="utf-8").write(text.replace(PATCH_OLD, PATCH_NEW, 1))
    return True


def ensure_runtime(out_dir, force=False):
    base = os.path.join(out_dir, "pyxel")
    downloaded = 0
    patched = False
    for rel, (sha, size) in FILES.items():
        dst = os.path.join(base, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if rel == "3.0.8/pyxel.js":
            if not force and os.path.exists(dst) and PATCH_MARK in open(dst, encoding="utf-8").read():
                continue
            if force or not os.path.exists(dst) or sha256_file(dst) != sha:
                download(BASE + rel, dst, sha, size)
                downloaded += 1
            patched = patch_pyxel_js(dst) or patched
            continue
        if not force and os.path.exists(dst) and sha256_file(dst) == sha:
            continue
        download(BASE + rel, dst, sha, size)
        downloaded += 1
    return downloaded, patched


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=DEFAULT_OUT, help="output directory (default: <repo>/runtime)")
    ap.add_argument("--force", action="store_true", help="re-download everything")
    args = ap.parse_args()
    downloaded, patched = ensure_runtime(os.path.abspath(args.out), force=args.force)
    total = sum(size for _, size in FILES.values())
    if downloaded == 0 and not patched:
        print("runtime is ready: %s (%.1f MB, %d files)" % (os.path.join(args.out, "pyxel"), total / 1e6, len(FILES)))
    else:
        print("runtime ready: downloaded %d file(s), patched pyxel.js: %s (%.1f MB)"
              % (downloaded, "yes" if patched else "already", total / 1e6))


if __name__ == "__main__":
    main()
