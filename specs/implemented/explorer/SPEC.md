---
id: explorer
title: The explorer page, and the build that runs every compiler for it
status: implemented
owner: "@iladin"
approved_by: "@iladin"
interfaces: []
---

# The explorer

## Problem

COBOL has several open compilers now (GnuCOBOL, GCC's gcobol, cobol2rust,
ourobol, ...), and they disagree in places. Seeing what each one makes of a
program, and whether its program prints the same thing, takes installing all
of them. Compiler Explorer (godbolt.org) shows how useful one page is.

## Behaviour

**The build** (`explorer/build.py`, `make site`, `make explore SRC=...`) takes
COBOL programs (default `explorer/examples/*.cbl`) and, for each compiler
installed (GnuCOBOL `cobc`, `gcobol-16`, a cobol2rust checkout, an ourobol
checkout):

- keeps what it generated (C, assembly, Rust) or its error messages;
- maps each generated line to its COBOL line with `build/cobolt-map`, for
  the compilers that write markers (GnuCOBOL: `C`, gcobol: `ASM`);
- builds and runs the program (10 s limit, no input) and keeps its stdout,
  stderr and exit status;
- marks each run as agreeing with GnuCOBOL's (same stdout and status) or not;
  nothing is marked when GnuCOBOL's own run failed.

It writes the page (`site/`) and `data/explorer.json` to `build/site` (or
`--out`), plus `py/cobol2rust.py` when cobol2rust was found. Generated text
over 400 KB is cut at a line break, with a note. `--strict` (the Pages build)
fails when a compiler is missing, when GnuCOBOL rejects an example, and
when an installed compiler fails hello.cbl or every example (a broken
install, which must not be published as error messages).

**The page** shows the COBOL (editable) and two output panes, each set to any
compiler. Each mapped COBOL line has a colour, and the output lines made from
it share it. Hovering a COBOL line outlines its output lines (scrolling a
pane to them when none is in view), and hovering an output line outlines its
COBOL line and the rest of its output. Assembly hides directives by default;
mapped outputs can show only mapped lines. Below, each compiler's run, with
its verdict against GnuCOBOL.

Editing the source keeps the built panes but says they are the example's
output, drops their colours, and offers cobol2rust live: it runs in the
browser (Pyodide) and re-translates as you type once loaded. The address
holds the example, the pane choices and an edited source (base64), so a link
reopens the same view.

## Compatibility

New. The page and the JSON are not interfaces anyone else uses yet.

## Non-goals

Running GnuCOBOL or gcobol in the browser (no WebAssembly builds yet);
compiler options; a server. ferrobol, cobolc and others join when they emit
something to show.
