# Design: explorer

## Components

`explorer/build.py` (Python, outside the COBOL components: it drives the
compilers) and `site/` (static HTML, CSS and JavaScript, no build step). The
line mapping, the part that reads COBOL compilers' output, is the COBOL
program in `src/` (`cobolt-map`), run as a subprocess.

## Interfaces

`data/explorer.json`: `compilers` (id, name, lang, version, mapped, live,
note), `missing`, and `examples` (name, title, source, `outputs[id]` = ok,
text, messages, map; `runs[id]` = ok, stdout, stderr, rc, error, agrees).

## Alternatives considered

- **A server that compiles on demand (as godbolt does):** costs money and
  needs sandboxing. GitHub Pages is free and static, and
  the build runs the compilers once, in Actions.
- **Fetching cobol2rust from its own Pages site at run time:** same origin
  on github.io, but a deploy there could break this page. The build copies
  the pinned `cobol2rust.py` instead.
- **A code editor library (CodeMirror, Monaco):** a dependency and a bundle
  for what a textarea over a highlighted `<pre>` already does.

## Risks

The compilers' output changes between versions; the SHAs in
`.github/workflows/pages.yml` pin the two from cobolverse, and the page
prints every version it used. Pyodide comes from jsDelivr, as it does on
cobol2rust's own site; when it can't load, the built output stays.
