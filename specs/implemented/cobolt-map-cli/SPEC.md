---
id: cobolt-map-cli
title: cobolt-map, the line map of a whole compiler output
status: implemented
owner: "@iladin"
approved_by: "@iladin"
interfaces: [cobolt-map]
---

# cobolt-map

## Problem

The explorer (and anyone scripting one) needs, for a whole generated file,
the COBOL line each of its lines comes from, without writing a parser.

## Behaviour

```sh
build/cobolt-map FORMAT < generated-output > map
```

`FORMAT` is `C` or `ASM` (any case; see `specs/implemented/source-line`).
It reads the output on stdin and writes exactly one line per line read: the
COBOL source line number it comes from, in decimal without leading zeros, or
`0` for none.

A marker's line maps to the line it names, and so does every line after it,
until the next marker or an end. The line that ends a function still maps to
the last marker; the lines after it map to `0` until the next marker. Lines
before the first marker map to `0`.

Lines are read as text, and a final line without a newline counts.
A line longer than 512 characters is one line (it
is not split); only its first 512 are looked at.

Exit status: `0`; `2`, with a message on stderr and nothing on stdout, when
`FORMAT` is missing or not one of the two.

## Compatibility

New interface, `experimental`.

## Non-goals

JSON output (the explorer's builder turns the numbers into JSON), reading
files by name, source file names.
