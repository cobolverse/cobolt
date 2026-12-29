# Changelog

All notable changes to this project are documented here. The format is
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- cobasm in the explorer: its x86-64 assembly, coloured by COBOL line, and its
  program's run. `--cobasm DIR`, `$COBASM`, and a pinned commit for the page.

## [0.1.0] - 2026-12-28

### Fixed

- The live site's ourobol and cobol2rust panes showed "No such file or
  directory": the Pages build passes the checkouts as relative paths, which
  broke once each compiler ran in its scratch directory. They are resolved
  first now, and `--strict` refuses an installed compiler that fails
  hello.cbl or every example, so a broken install fails the build.

### Added

- Created from cobolverse/cob_template.
- `SRCLINE` (`src/lib/`, `src/copy/SMAPREC.cpy`): which COBOL line a line of
  GnuCOBOL C (`cobc -C`) or assembly (`.loc`) comes from.
- `cobolt-map` (`src/app/`): the line map of a whole compiler output.
- The explorer: `explorer/build.py` runs GnuCOBOL, gcobol, cobol2rust and
  ourobol on nine examples, maps and runs them; `site/` shows them side by
  side with line highlighting, runs cobol2rust live, and makes share links;
  `.github/workflows/pages.yml` publishes it; `make site`, `make explore`,
  `scripts/get-compilers.sh`.
- Agent evals about cobolt's own code, one per category.
