# Implementation: explorer

- **Code:** `explorer/build.py` (one class per compiler), `explorer/examples/`
  (nine programs), `site/` (index.html, style.css, app.js),
  `.github/workflows/pages.yml` (builds on pull requests, deploys from main),
  `scripts/get-compilers.sh` (the pinned compilers, for `make site` locally).
- **Tests:** `tests/explorer/test_explorer.py` (the `explorer` suite of
  `make test`). The page itself was checked in Chromium with Playwright
  (hover highlighting, a live cobol2rust translation with Pyodide served
  locally, a share link round trip); that check is not in CI yet.
- **What the first build found:** cobol2rust rejects a literal that starts
  with a decimal point (`VALUE .085`) and `INSPECT ... TALLYING` with more
  than one `ALL` (decimals.cbl, strings.cbl); ourobol refuses edited
  pictures (`$$,$$$,$$9.99-`, `-9(7).99`), as its roadmap says.
- **Compilers added since:** cobasm (2026-12-29), whose `-S -g` output has the
  same `.loc` lines as gcobol's, so it is mapped as `ASM`.
- **Deviations from the spec:** none.
- **Follow-ups:** a browser test in CI; ferrobol and cobolc; markers in
  cobol2rust and ourobol output so their panes can be coloured too.
