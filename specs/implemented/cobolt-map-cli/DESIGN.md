# Design: cobolt-map-cli

## Components

`app` (COBOLTMAP.cbl, built as `build/cobolt-map`), calling `lib`'s SRCLINE
for each line. The app keeps the one piece of state, the current source
line; SRCLINE classifies.

## Interfaces

A filter: stdin to stdout, the format as the only argument, so it fits in a
pipe and in `subprocess.run`. One number per line keeps the output aligned
with the input, which is all a caller needs to zip them.

## Alternatives considered

- **Pairs (`output-line source-line`) only for mapped lines:** shorter, but
  every caller then has to fill the gaps; one number per line can't be
  misread.
- **Reading the file named on the command line:** GnuCOBOL's `ASSIGN` to a
  dynamic name is easy, but stdin is simpler to test (the golden tests feed
  it) and to use.

## Risks

GnuCOBOL 3.2 splits a line longer than the record into two records by
default (`COB_LS_SPLIT`), which would put two map lines out for one. The
program turns that off before opening stdin; `tests/golden/long_line` holds a
600-character line.
