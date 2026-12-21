---
id: source-line
title: Which COBOL line a line of compiler output comes from
status: implemented
owner: "@iladin"
approved_by: "@iladin"
interfaces: [SRCLINE]
---

# Source line of a compiler output line

## Problem

A compiler explorer pairs each line of generated code with the COBOL line it
came from, so you can point at a statement and see its C or assembly.
Compilers leave markers for this in what they write: GnuCOBOL's `cobc -C`
puts a comment before the C for every statement, and an assembler listing
built with `-g` has `.loc` directives. Something has to read them.

## Behaviour

`CALL "SRCLINE" USING SMAP-REC` (`src/copy/SMAPREC.cpy`) with one line of
output (`SMAP-TEXT`, 512 columns; longer lines are cut by the caller) and the
compiler's format (`SMAP-FORMAT`). Blanks are spaces, tabs and any other
character before a space in ASCII (control characters). A marker must
start (after blanks) by column 500.

`C`, GnuCOBOL's C (`cobc -C`):

- `/* Line: N` followed by a blank names line N. This is how cobc writes
  `/* Line: 12        : DISPLAY            : prog.cbl */`.
- `/* Program exit */` (after cobc's last statement) and a `}` alone in
  column 1 (a function's end) end the mapping.

`ASM`, assembly with DWARF line directives (`gcc -S -g`, `gcobol -S -g`):

- `.loc F N ...`, F the file number, names line N. Line 0 (`.loc F 0`)
  means "no source line" (code the compiler made up) and ends the mapping.
- `.cfi_endproc` ends the mapping (a function's end).

N must be 1 to 6 digits (leading zeros count), ended by a blank or the end of
the text, and not 0 (in `C`). Anything else is a plain line.

Outputs, set on every call (nothing is left from an earlier call):

| `SMAP-STATUS` | 88-level | Meaning | `SMAP-LINE` |
|---|---|---|---|
| `00` | `SMAP-MARKER` | names a source line: it and the lines after it belong there | N |
| `01` | `SMAP-PLAIN` | names none: it belongs where the last marker said | 0 |
| `02` | `SMAP-END` | ends a function: it belongs to the last marker, the lines after it to none | 0 |
| `90` | `SMAP-BAD-FORMAT` | `SMAP-FORMAT` is not `C` or `ASM` (exact, upper case) | 0 |

## Compatibility

New interface, `experimental`: more formats (cobol2rust's Rust, ourobol's C)
will be added when those compilers write markers.

## Non-goals

Which file a marker names: copybooks have their own lines, and the explorer's
examples have none yet. Column numbers. Lines over 512 columns.
