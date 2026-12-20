# Test cases: cobolt-map-cli

| ID | Case | Expected | Test |
|---|---|---|---|
| TC-MAP-001 | Real `cobc -C` output of a 13-line program | one number per line; statements' C maps to their lines | tests/golden/c_cobc_hello |
| TC-MAP-002 | Real `gcobol -S -g` output, format in lower case (`asm`) | one number per line, `.loc` lines followed | tests/golden/asm_gcobol_hello |
| TC-MAP-003 | Markers, line 0, `.cfi_endproc`, lines after an end | carried forward, 0 after an end | tests/golden/asm_edges |
| TC-MAP-004 | A 600-character line between markers | one map line for it, not two | tests/golden/long_line |
| TC-MAP-005 | Unknown format `RUST`; no format at all | exit 2, nothing on stdout | tests/golden/bad_format, tests/golden/no_format |
| TC-MAP-006 | Empty input | exit 0, empty output | tests/golden/empty |
| TC-MAP-007 | A last line with no newline | it is mapped too | tests/golden/no_newline |
