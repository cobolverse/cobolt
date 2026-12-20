      *================================================================*
      * SPDX-License-Identifier: MIT                                   *
      * SRCLINE -- which COBOL source line a line of compiler output   *
      * comes from. cobolt highlights the two sides with it.           *
      * Component: lib (project.yaml). Pure: no files, no DISPLAY,     *
      * no CALLs. Contract: specs/implemented/source-line/SPEC.md      *
      *================================================================*
       IDENTIFICATION DIVISION.
       PROGRAM-ID. SRCLINE.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-POS                      PIC 9(4).
       01  WS-NUM                      PIC 9(7).
       01  WS-NDIG                     PIC 9(4).
       01  WS-DIGIT                    PIC 9.
       01  WS-ENDED                    PIC X.
           88  ENDS-WELL                   VALUE "Y".
           88  ENDS-BADLY                  VALUE "N".
       LINKAGE SECTION.
       COPY SMAPREC.
       PROCEDURE DIVISION USING SMAP-REC.
       MAIN-LOGIC.
           PERFORM DISPATCH-FORMAT
           GOBACK.

      * Every result is set here or below; nothing is left over from a
      * previous CALL.
       DISPATCH-FORMAT.
           MOVE 0 TO SMAP-LINE
           SET SMAP-PLAIN TO TRUE
           MOVE 1 TO WS-POS
           EVALUATE TRUE
               WHEN SMAP-FMT-C
                   PERFORM CLASSIFY-C
               WHEN SMAP-FMT-ASM
                   PERFORM CLASSIFY-ASM
               WHEN OTHER
                   SET SMAP-BAD-FORMAT TO TRUE
           END-EVALUATE.

      * cobc -C writes "/* Line: 12        : DISPLAY ... */" before the
      * C for each statement, "/* Program exit */" after the last one,
      * and ends each function with "}" alone in column 1. Anything
      * else, a "}" indented included, is plain.
       CLASSIFY-C.
           IF SMAP-TEXT = "}"
               SET SMAP-END TO TRUE
           ELSE
               PERFORM SKIP-BLANKS
               EVALUATE TRUE
                   WHEN WS-POS > 500
                       CONTINUE
                   WHEN SMAP-TEXT(WS-POS:9) = "/* Line: "
                       ADD 9 TO WS-POS
                       PERFORM SCAN-NUMBER
                       PERFORM TAKE-NUMBER
                   WHEN SMAP-TEXT(WS-POS:18) = "/* Program exit */"
                       SET SMAP-END TO TRUE
               END-EVALUATE
           END-IF.

      * ".loc FILE LINE [COLUMN] ..." gives the line the instructions
      * after it come from; line 0 means none (compiler-made code).
      * ".cfi_endproc" ends a function.
       CLASSIFY-ASM.
           PERFORM SKIP-BLANKS
           EVALUATE TRUE
               WHEN WS-POS > 500
                   CONTINUE
               WHEN SMAP-TEXT(WS-POS:12) = ".cfi_endproc"
                   ADD 12 TO WS-POS
                   PERFORM CHECK-END-OF-WORD
                   IF ENDS-WELL
                       SET SMAP-END TO TRUE
                   END-IF
               WHEN SMAP-TEXT(WS-POS:4) = ".loc"
                   ADD 4 TO WS-POS
                   PERFORM CHECK-END-OF-WORD
                   IF ENDS-WELL
                       PERFORM SCAN-LOC
                   END-IF
           END-EVALUATE.

      * After ".loc": the file number, then the line number.
       SCAN-LOC.
           PERFORM SKIP-BLANKS
           PERFORM SCAN-NUMBER
           IF WS-NDIG > 0 AND ENDS-WELL
               PERFORM SKIP-BLANKS
               PERFORM SCAN-NUMBER
               IF WS-NDIG > 0 AND ENDS-WELL AND WS-NUM = 0
                   SET SMAP-END TO TRUE
               ELSE
                   PERFORM TAKE-NUMBER
               END-IF
           END-IF.

      * A number of 1 to 6 digits, ended by a blank or the end of the
      * text, names a source line. Anything else leaves the line plain.
       TAKE-NUMBER.
           IF WS-NDIG > 0 AND WS-NDIG < 7 AND ENDS-WELL AND WS-NUM > 0
               MOVE WS-NUM TO SMAP-LINE
               SET SMAP-MARKER TO TRUE
           END-IF.

      * A blank is a space, a tab or any other character before a space
      * in ASCII (control characters). No hex literal for the tab: the
      * whole toolchain (cobol2rust, for coverage) must read this.
       SKIP-BLANKS.
           PERFORM UNTIL WS-POS > 512
                   OR SMAP-TEXT(WS-POS:1) > SPACE
               ADD 1 TO WS-POS
           END-PERFORM.

      * Digits from WS-POS into WS-NUM (WS-NDIG of them; past 7 digits
      * the value stops growing, and TAKE-NUMBER refuses it anyway).
       SCAN-NUMBER.
           MOVE 0 TO WS-NUM
           MOVE 0 TO WS-NDIG
           PERFORM UNTIL WS-POS > 512
                   OR SMAP-TEXT(WS-POS:1) < "0"
                   OR SMAP-TEXT(WS-POS:1) > "9"
               IF WS-NDIG < 7
                   MOVE SMAP-TEXT(WS-POS:1) TO WS-DIGIT
                   COMPUTE WS-NUM = WS-NUM * 10 + WS-DIGIT
               END-IF
               ADD 1 TO WS-NDIG
               ADD 1 TO WS-POS
           END-PERFORM
           PERFORM CHECK-END-OF-WORD.

      * A word ends at a blank or at the end of the text.
       CHECK-END-OF-WORD.
           SET ENDS-BADLY TO TRUE
           IF WS-POS > 512
               SET ENDS-WELL TO TRUE
           ELSE
               IF SMAP-TEXT(WS-POS:1) NOT > SPACE
                   SET ENDS-WELL TO TRUE
               END-IF
           END-IF.
