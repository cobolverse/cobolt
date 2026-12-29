# SPDX-License-Identifier: MIT
"""Tests for explorer/build.py, the explorer's data builder.

Each test names the spec case it proves: TC-EXP-nnn in
specs/implemented/explorer/TEST-CASES.md. Needs cobc and build/cobolt-map
(scripts/test.sh builds it); the other compilers are faked, so these run
anywhere GnuCOBOL does.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("explorer_build",
                                              ROOT / "explorer/build.py")
eb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(eb)


class Fake(eb.Compiler):
    """A compiler that prints a fixed text, or fails."""

    def __init__(self, cid, stdout="HELLO, COBOL\n", rc=0, compiles=True):
        self.id, self.name, self.lang = cid, cid, "c"
        self.stdout, self.rc, self.compiles = stdout, rc, compiles

    def version(self):
        return "fake 1.0"

    def generate(self, src, work):
        if not self.compiles:
            return False, "", f"{src}: line 1: no thanks"
        return True, "int main(void) { return 0; }\n", ""

    def run(self, src, work):
        return {"ok": True, "stdout": self.stdout, "stderr": "", "rc": self.rc}


class ExplorerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gnucobol = eb.GnuCOBOL()
        if not cls.gnucobol.available():
            raise unittest.SkipTest("cobc is not installed")
        cls.hello = ROOT / "explorer/examples/hello.cbl"

    def test_examples_compile_and_run(self):
        """TC-EXP-001 every example compiles and runs with GnuCOBOL"""
        examples = sorted((ROOT / "explorer/examples").glob("*.cbl"))
        self.assertGreaterEqual(len(examples), 5)
        for src in examples:
            ex = eb.build_example(src, [self.gnucobol])
            out, run = ex["outputs"]["gnucobol"], ex["runs"]["gnucobol"]
            self.assertTrue(out["ok"], f"{src.name}: {out['messages']}")
            self.assertEqual(run["rc"], 0, src.name)
            self.assertTrue(run["stdout"], src.name)

    def test_maps_fit_their_output(self):
        """TC-EXP-002 a line map has one entry per output line"""
        src = ROOT / "explorer/examples/fizzbuzz.cbl"
        ex = eb.build_example(src, [self.gnucobol])
        out = ex["outputs"]["gnucobol"]
        n_src = len(ex["source"].splitlines())
        self.assertEqual(len(out["map"]), len(out["text"].splitlines()))
        self.assertTrue(all(0 <= n <= n_src for n in out["map"]))
        self.assertGreater(len({n for n in out["map"] if n}), 5)

    def test_statement_maps_to_its_line(self):
        """TC-EXP-003 the C for a statement maps to the statement's line"""
        ex = eb.build_example(self.hello, [self.gnucobol])
        out = ex["outputs"]["gnucobol"]
        want = 1 + next(i for i, ln in enumerate(ex["source"].splitlines())
                        if "DISPLAY" in ln)
        got = {n for ln, n in zip(out["text"].splitlines(), out["map"])
               if "cob_display" in ln}
        self.assertEqual(got, {want})

    def test_agreement_with_gnucobol(self):
        """TC-EXP-004 a run agrees only with the same output and status"""
        same = Fake("same")
        other = Fake("other", stdout="HELLO\n")
        status = Fake("status", rc=3)
        ex = eb.build_example(self.hello, [self.gnucobol, same, other,
                                           status])
        self.assertIsNone(ex["runs"]["gnucobol"]["agrees"])
        self.assertIs(ex["runs"]["same"]["agrees"], True)
        self.assertIs(ex["runs"]["other"]["agrees"], False)
        self.assertIs(ex["runs"]["status"]["agrees"], False)

    def test_rejected_program(self):
        """TC-EXP-005 a compiler's refusal is kept, with its message"""
        no = Fake("no", compiles=False)
        ex = eb.build_example(self.hello, [self.gnucobol, no])
        self.assertFalse(ex["outputs"]["no"]["ok"])
        self.assertIn("no thanks", ex["outputs"]["no"]["messages"])
        self.assertFalse(ex["runs"]["no"]["ok"])
        self.assertIs(ex["runs"]["no"]["agrees"], False)
        bad = Path(tempfile.mkdtemp()) / "bad.cbl"
        bad.write_text("       IDENTIFICATION DIVISION.\n"
                       "       PROGRAM-ID. BAD.\n"
                       "       PROCEDURE DIVISION.\n"
                       "           MOVE TO.\n")
        ex = eb.build_example(bad, [self.gnucobol, Fake("same")])
        self.assertFalse(ex["outputs"]["gnucobol"]["ok"])
        self.assertIn("bad.cbl", ex["outputs"]["gnucobol"]["messages"])
        self.assertIsNone(ex["runs"]["same"]["agrees"])

    def test_site_is_written(self):
        """TC-EXP-006 the build writes the page and its data"""
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, str(ROOT / "explorer/build.py"),
                                "--out", d, "--source", str(self.hello)],
                               capture_output=True, text=True, cwd=ROOT)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            for f in ("index.html", "app.js", "style.css"):
                self.assertTrue((Path(d) / f).exists(), f)
            data = json.loads((Path(d) / "data/explorer.json").read_text())
            self.assertEqual([e["name"] for e in data["examples"]], ["hello"])
            ids = [c["id"] for c in data["compilers"]]
            self.assertIn("gnucobol", ids)
            self.assertEqual(sorted(ids + data["missing"]),
                             ["cobasm", "cobol2rust", "gcobol", "gnucobol",
                              "ourobol"])
            self.assertEqual(data["examples"][0]["runs"]["gnucobol"]["stdout"],
                             "HELLO, COBOL\n")

    def test_big_output_is_cut_at_a_line(self):
        """TC-EXP-007 output over 400 KB is cut at a line, and says so"""
        text = ("x" * 99 + "\n") * 5000
        cut = eb.clip(text)
        self.assertLess(len(cut), eb.MAX_TEXT + 100)
        self.assertTrue(cut.endswith("(cut: output over 400 KB)\n"))
        self.assertTrue(all(ln == "x" * 99 for ln in cut.splitlines()[:-1]))
        self.assertEqual(eb.clip("short\n"), "short\n")

    def test_title_is_the_first_comment(self):
        """TC-EXP-008 an example's title is its first comment line"""
        self.assertEqual(eb.title_of("      * Adds two numbers.\n"
                                     "       IDENTIFICATION DIVISION.\n",
                                     "add.cbl"), "Adds two numbers.")
        self.assertEqual(eb.title_of("       IDENTIFICATION DIVISION.\n",
                                     "add.cbl"), "add.cbl")


    def test_relative_checkout_paths(self):
        """TC-EXP-009 a checkout given as a relative path still runs from the scratch directory"""
        import os
        with tempfile.TemporaryDirectory() as d:
            dep = Path(d) / "deps/c2r"
            dep.mkdir(parents=True)
            (dep / "cobol2rust.py").write_text(
                '__version__ = "9.9"\n'
                "import sys\n"
                "open(sys.argv[sys.argv.index('-o') + 1], 'w')"
                ".write('fn main() {}\\n')\n")
            ouro = Path(d) / "deps/ouro"
            (ouro / "build").mkdir(parents=True)
            exe = ouro / "build/ouro"
            exe.write_text("#!/bin/sh\necho 'int main(void){return 0;}'"
                           " > ouro-out.c\n")
            exe.chmod(0o755)
            here = os.getcwd()
            os.chdir(d)
            try:
                c2r = eb.Cobol2Rust(Path("deps/c2r"))
                ob = eb.Ourobol(Path("deps/ouro"))
            finally:
                os.chdir(here)
            self.assertTrue(c2r.available() and ob.available())
            ex = eb.build_example(self.hello, [c2r, ob])
            self.assertTrue(ex["outputs"]["cobol2rust"]["ok"],
                            ex["outputs"]["cobol2rust"]["messages"])
            self.assertIn("fn main", ex["outputs"]["cobol2rust"]["text"])
            self.assertTrue(ex["outputs"]["ourobol"]["ok"],
                            ex["outputs"]["ourobol"]["messages"])

    def test_strict_refuses_a_broken_compiler(self):
        """TC-EXP-010 --strict refuses a compiler that fails the smoke example or every example"""
        good, broken = Fake("good"), Fake("broken", compiles=False)
        ex = eb.build_example(self.hello, [self.gnucobol, good, broken])
        bad = eb.strict_failures([ex], [self.gnucobol, good, broken])
        self.assertEqual(len(bad), 1, bad)
        self.assertTrue(bad[0].startswith("broken fails hello.cbl"), bad)
        self.assertIn("no thanks", bad[0])
        other = Path(tempfile.mkdtemp()) / "other.cbl"
        other.write_text(self.hello.read_text())
        ex2 = eb.build_example(other, [self.gnucobol, good, broken])
        bad = eb.strict_failures([ex2], [self.gnucobol, good, broken])
        self.assertEqual([b.split(":")[0] for b in bad],
                         ["broken fails every example"])
        self.assertEqual(eb.strict_failures([ex], [self.gnucobol, good]), [])


if __name__ == "__main__":
    unittest.main()
