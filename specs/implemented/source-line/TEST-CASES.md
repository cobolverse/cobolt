# Test cases: source-line

| ID | Case | Expected | Test |
|---|---|---|---|
| TC-SRC-001 | cobc's `/* Line: 12        : DISPLAY ... */` | MARKER, 12 | tests/unit/SRCLINE.cut |
| TC-SRC-002 | C markers in column 1, after control characters, six digits, leading zeros; seven digits | MARKER 8, 999999, 42; seven digits PLAIN | tests/unit/SRCLINE.cut |
| TC-SRC-003 | C non-markers: code, `/* Line:12`, `/* Line: X`, line 0, a number glued to `:`, a marker after code, a `.loc`, blank | PLAIN, 0 | tests/unit/SRCLINE.cut |
| TC-SRC-004 | `}` alone in column 1, `/* Program exit */`; `  }`, `};`, `}` with text in column 512, `/* Program exit` | END; the rest PLAIN | tests/unit/SRCLINE.cut |
| TC-SRC-005 | `.loc 1 12 5` after a control character, `.loc 3 7`, control characters between words, `.loc 1 999999 1` | MARKER 12, 7, 7, 999999 | tests/unit/SRCLINE.cut |
| TC-SRC-006 | `.loc 1 0 0`, `.loc 1 000`, `.cfi_endproc`, `.cfi_endproc` + control character + comment | END | tests/unit/SRCLINE.cut |
| TC-SRC-007 | ASM non-markers: instructions, `.local`, `.loc_mark_labels`, `.loc 1`, bad file or line numbers, seven digits, `.cfi_endprocx`, C markers, `}`, blank | PLAIN, 0 | tests/unit/SRCLINE.cut |
| TC-SRC-008 | Format `RUST`, and `c` in lower case | BAD-FORMAT, 0 | tests/unit/SRCLINE.cut |
| TC-SRC-009 | No output survives from the previous call | line 0 after a marker | tests/unit/SRCLINE.cut |
| TC-SRC-010 | Markers starting at column 500 and 501, both formats | 500 recognized, 501 PLAIN | tests/unit/SRCLINE.cut |
| TC-SRC-011 | A number ending in column 512 | MARKER (or END for 0); `.loc` with only a file number PLAIN | tests/unit/SRCLINE.cut |

## Properties

Checked over random lines by `tests/property/SRCPROP.cbl` (5,000 cases per
run; `PROP_SEED` replays one):

| ID | Property |
|---|---|
| TC-SRC-P1 | A C marker with any line 1-999999, after any mix of up to 20 spaces and tabs, names that line. |
| TC-SRC-P2 | A `.loc` with any file 1-99, any line 1-999999 and 1-4 blanks between words names that line. |
| TC-SRC-P3 | A line of code without `/`, `.` or `}` is plain in both formats. |
