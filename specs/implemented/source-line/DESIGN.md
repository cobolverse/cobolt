# Design: source-line

## Components

`copybooks` (SMAPREC.cpy) and `lib` (SRCLINE.cbl). `lib` does no I/O, so
the line map works the same called from `cobolt-map`, from a test, or from
any other program.

## Interfaces

One record, `SMAP-REC`, in and out, with 88-levels for every status and
format. The caller keeps the state ("the last marker"); SRCLINE classifies one
line at a time and remembers nothing, so it can be tested line by line.

## Alternatives considered

- **Return the whole map from one call:** a table of lines in LINKAGE has a
  fixed size; a generated C file has no limit. One line per call has none.
- **Regular expressions (in the explorer's Python):** the point of cobolt is
  COBOL tooling written in COBOL, and the parser is small. It also runs
  unchanged under cobol2rust, which `make coverage` uses.
- **A blank line ends a C statement:** cobc puts blank lines inside the C for
  one statement (`PERFORM`); only its own end markers are reliable.

## Risks

Compilers change what they write. The golden tests hold real output of
GnuCOBOL 3.2 and gcobol 16 (`tests/golden/*_hello.in`), so a format change
shows up as a failing test when they are regenerated.
