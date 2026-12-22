# Test cases: explorer

| ID | Case | Expected | Test |
|---|---|---|---|
| TC-EXP-001 | Every example through GnuCOBOL | compiles, runs, exit 0, prints something | tests/explorer/test_explorer.py |
| TC-EXP-002 | The line map of a mapped output | one entry per output line, each 0 or a source line | tests/explorer/test_explorer.py |
| TC-EXP-003 | The C for `DISPLAY` in hello.cbl | maps to the DISPLAY line | tests/explorer/test_explorer.py |
| TC-EXP-004 | Runs with the same output, other output, other status | agrees, differs, differs; GnuCOBOL itself unmarked | tests/explorer/test_explorer.py |
| TC-EXP-005 | A compiler rejects the program; GnuCOBOL rejects it | ok false with the message; no verdicts without a reference | tests/explorer/test_explorer.py |
| TC-EXP-006 | A build of one program | page files, data with it, every compiler found or listed missing | tests/explorer/test_explorer.py |
| TC-EXP-007 | Output over 400 KB | cut at a line break, with a note | tests/explorer/test_explorer.py |
| TC-EXP-008 | An example's title | its first comment line, else its file name | tests/explorer/test_explorer.py |
| TC-EXP-009 | cobol2rust and ourobol checkouts given as relative paths | found, and they run from the scratch directory | tests/explorer/test_explorer.py |
| TC-EXP-010 | `--strict` with a compiler that fails hello.cbl, or every example | refused, naming the compiler and its message | tests/explorer/test_explorer.py |
