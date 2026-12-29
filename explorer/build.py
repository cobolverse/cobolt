#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Build cobolt's explorer: every example through every compiler.

For each COBOL program in explorer/examples/ (or the files given with
--source), run each compiler that is installed, keep what it generated
(C, assembly, Rust), map each generated line back to the COBOL line it came
from with build/cobolt-map (the COBOL program in src/), run the result, and
write it all to <out>/data/explorer.json for the page in site/.

  explorer/build.py                          all examples -> build/site
  explorer/build.py --source my.cbl          your program instead
  explorer/build.py --strict                 fail if a compiler is missing or broken
                                             or GnuCOBOL rejects an example
                                             (CI and the Pages build)

Compilers (each optional unless --strict):
  cobc            GnuCOBOL 3.2: cobc -C (C), cobc -x (run)
  gcobol-16       GCC's COBOL front end: gcobol -S -g (assembly), run
  cobol2rust      --cobol2rust DIR (a checkout): Rust, rustc -O (run)
  ourobol         --ourobol DIR (a checkout with build/ouro built): C, cc
  cobasm          --cobasm DIR (a checkout): x86-64 assembly, as, ld
scripts/get-compilers.sh puts both, at the commits the Pages build uses,
in deps/, where this script finds them.

The page also runs cobol2rust live, in the browser, so the build copies
cobol2rust.py into <out>/py/.

GnuCOBOL is the reference: a run that prints something else, or exits with
another status, is marked as disagreeing.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "explorer/examples"
SITE = ROOT / "site"
MAP = ROOT / "build/cobolt-map"
RUN_TIMEOUT = 10          # seconds a compiled program may run
COMPILE_TIMEOUT = 120
MAX_TEXT = 400_000        # generated text kept per output (bytes)
# GnuCOBOL's default C flags repeat -D_FORTIFY_SOURCE and gcc warns.
os.environ.setdefault("COB_CFLAGS", "-pipe")


def sh(cmd, cwd: Path, timeout: int = COMPILE_TIMEOUT, stdin: str = ""):
    """(exit status, stdout, stderr); status 124 on timeout, 127 if missing."""
    try:
        r = subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True,
                           text=True, errors="replace", timeout=timeout)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return 124, "", f"timed out after {timeout} s"
    except FileNotFoundError as e:
        return 127, "", str(e)


def quiet(stderr: str) -> str:
    """Drop gcc's harmless _FORTIFY_SOURCE noise from cobc's messages."""
    keep = [ln for ln in stderr.splitlines()
            if "_FORTIFY_SOURCE" not in ln
            and "location of the previous definition" not in ln]
    return "\n".join(keep).strip()


def version(cmd) -> str:
    rc, out, err = sh(cmd, ROOT, timeout=20)
    first = (out or err).strip().splitlines()
    return first[0] if rc == 0 and first else ""


def line_map(text: str, fmt: str) -> list[int]:
    """One COBOL line number (or 0) per line of text, from cobolt-map."""
    rc, out, err = sh([str(MAP), fmt], ROOT, stdin=text)
    if rc != 0:
        raise SystemExit(f"cobolt-map {fmt} failed ({rc}): {err}"
                         " -- run `make build` first")
    nums = [int(x) for x in out.split()]
    want = len(text.splitlines())
    if len(nums) != want:
        raise SystemExit(f"cobolt-map {fmt}: {len(nums)} map lines for "
                         f"{want} lines of output")
    return nums


def clip(text: str) -> str:
    if len(text) <= MAX_TEXT:
        return text
    cut = text[:MAX_TEXT]
    return cut[:cut.rfind("\n") + 1] + "... (cut: output over 400 KB)\n"


# Each compiler: how to find it, what it generates, how to run it.
class Compiler:
    id = name = lang = ""
    map_format = ""          # cobolt-map format, or "" when it has no markers
    live = False             # the page can also run it in the browser
    note = ""

    def available(self) -> bool:
        return bool(self.version())

    def version(self) -> str:
        return ""

    def describe(self) -> dict:
        return {"id": self.id, "name": self.name, "lang": self.lang,
                "version": self.version(), "mapped": bool(self.map_format),
                "live": self.live, "note": self.note}

    def generate(self, src: Path, work: Path) -> tuple[bool, str, str]:
        raise NotImplementedError

    def run(self, src: Path, work: Path) -> dict:
        raise NotImplementedError


def run_binary(exe: Path, work: Path) -> dict:
    rc, out, err = sh([str(exe)], work, timeout=RUN_TIMEOUT)
    return {"ok": 0 <= rc < 124, "stdout": clip(out),
            "stderr": clip(quiet(err)), "rc": rc}


class GnuCOBOL(Compiler):
    id, name, lang, map_format = "gnucobol", "GnuCOBOL", "c", "C"
    note = "cobc -C: the C that GnuCOBOL hands to gcc"

    def version(self):
        return version(["cobc", "--version"])

    def generate(self, src, work):
        rc, _, err = sh(["cobc", "-C", "-o", "prog.c", str(src)], work)
        if rc != 0:
            return False, "", quiet(err)
        return True, (work / "prog.c").read_text(errors="replace"), quiet(err)

    def run(self, src, work):
        rc, _, err = sh(["cobc", "-x", "-o", "prog-cobc", str(src)], work)
        if rc != 0:
            return {"ok": False, "error": quiet(err) or f"cobc: exit {rc}"}
        return run_binary(work / "prog-cobc", work)


class GCOBOL(Compiler):
    id, name, lang, map_format = "gcobol", "gcobol (GCC)", "asm", "ASM"
    note = "gcobol -S -g -O0: x86-64 assembly"

    def __init__(self):
        self.exe = shutil.which("gcobol-16") or shutil.which("gcobol") or ""

    def version(self):
        return version([self.exe, "--version"]) if self.exe else ""

    def generate(self, src, work):
        rc, _, err = sh([self.exe, "-S", "-g", "-O0", "-o", "prog.s",
                         str(src)], work)
        if rc != 0:
            return False, "", err.strip()
        return True, (work / "prog.s").read_text(errors="replace"), err.strip()

    def run(self, src, work):
        rc, _, err = sh([self.exe, "-O0", "-o", "prog-gcobol", str(src)],
                        work)
        if rc != 0:
            return {"ok": False, "error": err.strip() or f"gcobol: exit {rc}"}
        return run_binary(work / "prog-gcobol", work)


class Cobol2Rust(Compiler):
    id, name, lang = "cobol2rust", "cobol2rust", "rust"
    live = True
    note = "cobol2rust.py: COBOL to Rust; runs live in your browser too"

    def __init__(self, checkout: Path | None):
        # Absolute: generate() runs in a scratch directory, not here.
        self.py = Path(checkout).resolve() / "cobol2rust.py" if checkout \
            else None

    def version(self):
        if not (self.py and self.py.exists()):
            return ""
        m = re.search(r'__version__\s*=\s*"([^"]+)"', self.py.read_text())
        rev = version(["git", "-C", str(self.py.parent), "rev-parse",
                       "--short", "HEAD"])
        return "cobol2rust " + (m.group(1) if m else "") + \
               (f" ({rev})" if rev else "")

    def generate(self, src, work):
        rc, out, err = sh([sys.executable, str(self.py), str(src), "-o",
                           "prog.rs"], work)
        if rc != 0:
            return False, "", (err or out).strip()
        return True, (work / "prog.rs").read_text(errors="replace"), ""

    def run(self, src, work):
        if not (work / "prog.rs").exists():
            return {"ok": False, "error": "not translated"}
        rc, _, err = sh(["rustc", "-O", "-o", "prog-rust", "prog.rs"], work,
                        timeout=300)
        if rc != 0:
            return {"ok": False, "error": err.strip() or f"rustc: exit {rc}"}
        return run_binary(work / "prog-rust", work)


class Ourobol(Compiler):
    id, name, lang = "ourobol", "ourobol", "c"
    note = "the COBOL compiler written in COBOL: integers only, for now"

    def __init__(self, checkout: Path | None):
        # Absolute: generate() runs in a scratch directory, not here.
        self.root = Path(checkout).resolve() if checkout else None
        self.exe = self.root / "build/ouro" if checkout else None

    def version(self):
        if not (self.exe and self.exe.exists()):
            return ""
        rev = version(["git", "-C", str(self.root), "rev-parse", "--short",
                       "HEAD"])
        return "ourobol" + (f" ({rev})" if rev else "")

    def generate(self, src, work):
        shutil.copy(work / src, work / "ouro-in.cob")
        rc, out, err = sh([str(self.exe)], work)
        c = work / "ouro-out.c"
        if rc != 0 or not c.exists():
            return False, "", (out + err).strip() or f"ourobol: exit {rc}"
        return True, c.read_text(errors="replace"), ""

    def run(self, src, work):
        if not (work / "ouro-out.c").exists():
            return {"ok": False, "error": "not translated"}
        rc, _, err = sh(["cc", "-O1", "-w", "-I", str(self.root / "rt"),
                         "-o", "prog-ouro", "ouro-out.c"], work)
        if rc != 0:
            return {"ok": False, "error": err.strip() or f"cc: exit {rc}"}
        return run_binary(work / "prog-ouro", work)


class Cobasm(Compiler):
    id, name, lang, map_format = "cobasm", "cobasm", "asm", "ASM"
    note = "cobasm.py -S -g: x86-64 assembly without a C library"

    def __init__(self, checkout: Path | None):
        # Absolute: generate() runs in a scratch directory, not here.
        self.py = Path(checkout).resolve() / "cobasm.py" if checkout else None

    def version(self):
        if not (self.py and self.py.exists()):
            return ""
        rev = version(["git", "-C", str(self.py.parent), "rev-parse",
                       "--short", "HEAD"])
        return version([sys.executable, str(self.py), "--version"]) + \
            (f" ({rev})" if rev else "")

    def generate(self, src, work):
        rc, _, err = sh([sys.executable, str(self.py), "-S", "-g", "-o",
                         "cobasm.s", str(src)], work)
        if rc != 0:
            return False, "", err.strip()
        return True, (work / "cobasm.s").read_text(errors="replace"), ""

    def run(self, src, work):
        rc, _, err = sh([sys.executable, str(self.py), "-o", "prog-cobasm",
                         str(src)], work)
        if rc != 0:
            return {"ok": False, "error": err.strip() or f"cobasm: exit {rc}"}
        return run_binary(work / "prog-cobasm", work)


def title_of(text: str, name: str) -> str:
    """The example's first comment line, or its file name."""
    for ln in text.splitlines():
        if len(ln) > 6 and ln[6] == "*":
            return ln[7:].strip()
        if ln.strip():
            break
    return name


def build_example(src: Path, compilers: list[Compiler]) -> dict:
    text = src.read_text(errors="replace")
    ex = {"name": src.stem, "title": title_of(text, src.name),
          "source": text, "outputs": {}, "runs": {}}
    for c in compilers:
        with tempfile.TemporaryDirectory(prefix="cobolt-") as d:
            work = Path(d)
            shutil.copy(src, work / src.name)
            ok, gen, msg = c.generate(Path(src.name), work)
            out = {"ok": ok, "text": clip(gen), "messages": msg}
            if ok and c.map_format:
                out["map"] = line_map(out["text"], c.map_format)
            ex["outputs"][c.id] = out
            ex["runs"][c.id] = c.run(Path(src.name), work) if ok else \
                {"ok": False, "error": "did not compile"}
    ref = ex["runs"].get("gnucobol", {})
    for cid, r in ex["runs"].items():
        if cid == "gnucobol" or not ref.get("ok"):
            r["agrees"] = None
        else:
            r["agrees"] = bool(r.get("ok")) and \
                r.get("stdout") == ref.get("stdout") and \
                r.get("rc") == ref.get("rc")
    return ex


SMOKE = "hello"   # the example every compiler must get right


def strict_failures(examples: list[dict],
                    compilers: list[Compiler]) -> list[str]:
    """What --strict refuses to publish: a compiler that is installed but
    fails the smoke example, or fails every example (a broken install, not a
    missing feature)."""
    bad = []
    for c in compilers:
        runs = [ex["runs"].get(c.id, {}) for ex in examples]
        smoke = [ex for ex in examples if ex["name"] == SMOKE]
        why = ""
        if smoke and not smoke[0]["runs"].get(c.id, {}).get("ok"):
            why = f"fails {SMOKE}.cbl"
        elif runs and not any(r.get("ok") for r in runs):
            why = "fails every example"
        if why:
            ex = smoke[0] if smoke else examples[0]
            out = ex["outputs"].get(c.id, {})
            msg = out.get("messages") or ex["runs"].get(c.id, {}).get("error")
            bad.append(f"{c.id} {why}: {(msg or '').strip()[:300]}")
    return bad


def default_dep(env: str, name: str) -> Path | None:
    if os.environ.get(env):
        return Path(os.environ[env])
    d = ROOT / "deps" / name
    return d if d.exists() else None


def git_rev() -> str:
    return version(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(ROOT / "build/site"))
    ap.add_argument("--source", nargs="*", help="COBOL files to explore "
                    "instead of explorer/examples/*.cbl")
    ap.add_argument("--cobol2rust", type=Path, default=default_dep(
        "COBOL2RUST", "cobol2rust"), help="a cobol2rust checkout "
        "(default: $COBOL2RUST, or deps/cobol2rust from scripts/get-compilers.sh)")
    ap.add_argument("--ourobol", type=Path, default=default_dep(
        "OUROBOL", "ourobol"), help="an ourobol checkout with build/ouro "
        "(default: $OUROBOL, or deps/ourobol)")
    ap.add_argument("--cobasm", type=Path, default=default_dep(
        "COBASM", "cobasm"), help="a cobasm checkout "
        "(default: $COBASM, or deps/cobasm)")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    if not MAP.exists():
        raise SystemExit("explorer: build/cobolt-map is missing; run "
                         "`make build` first")
    all_c = [GnuCOBOL(), GCOBOL(), Cobol2Rust(args.cobol2rust),
             Ourobol(args.ourobol), Cobasm(args.cobasm)]
    compilers = [c for c in all_c if c.available()]
    missing = [c.id for c in all_c if c not in compilers]
    for c in compilers:
        print(f"explorer: {c.id:<10} {c.version()}")
    if missing:
        print("explorer: not installed here: " + ", ".join(missing))
        if args.strict:
            return 1

    sources = [Path(s) for s in args.source] if args.source else \
        sorted(EXAMPLES.glob("*.cbl"))
    examples = []
    for src in sources:
        ex = build_example(src.resolve(), compilers)
        marks = " ".join(
            f"{cid}:{'ok' if r.get('ok') else 'FAIL'}"
            + ("" if r.get("agrees") in (None, True) else "(differs)")
            for cid, r in ex["runs"].items())
        print(f"explorer: {src.name:<18} {marks}")
        examples.append(ex)
        ref = ex["outputs"].get("gnucobol")
        if args.strict and not (ref and ref["ok"]):
            print(f"explorer: GnuCOBOL rejects {src}:\n{ref and ref['messages']}")
            return 1

    if args.strict:
        bad = strict_failures(examples, compilers)
        for b in bad:
            print(f"explorer: {b}")
        if bad:
            return 1

    out = Path(args.out)
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(SITE, out)
    (out / "data").mkdir(exist_ok=True)
    data = {"built": dt.datetime.now(dt.timezone.utc)
                     .strftime("%Y-%m-%d %H:%M UTC"),
            "commit": git_rev(),
            "compilers": [c.describe() for c in compilers],
            "missing": missing,
            "examples": examples}
    (out / "data/explorer.json").write_text(json.dumps(data) + "\n")
    c2r = next((c for c in compilers if isinstance(c, Cobol2Rust)), None)
    if c2r:
        (out / "py").mkdir(exist_ok=True)
        shutil.copy(c2r.py, out / "py/cobol2rust.py")
    size = (out / "data/explorer.json").stat().st_size
    print(f"explorer: wrote {out}/ ({len(examples)} programs, "
          f"{len(compilers)} compilers, data {size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
