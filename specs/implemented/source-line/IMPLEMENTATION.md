# Implementation: source-line

- **Code:** `src/lib/SRCLINE.cbl` (DISPATCH-FORMAT, CLASSIFY-C, CLASSIFY-ASM,
  SCAN-LOC, TAKE-NUMBER, SKIP-BLANKS, SCAN-NUMBER, CHECK-END-OF-WORD),
  `src/copy/SMAPREC.cpy`.
- **Tests:** unit cases in `tests/unit/SRCLINE.cut` (each named by its ID),
  properties in `tests/property/SRCPROP.cbl`, and real compiler output in
  `tests/golden/*_hello.in` through cobolt-map.
- **Mutation score:** 100% (121 killed, 3 equivalent in
  `tests/mutation/equivalent.txt`, each with its reason). The first run left
  8 survivors: three untested boundaries (line 1, 7-digit numbers, column
  511), now tested, and a redundant `}` test, now one comparison.
- **Deviations from the spec:** none.
- **Follow-ups:** markers for cobol2rust's Rust and ourobol's C (they write
  none yet); copybook files in `.loc` and cobc's file field.
