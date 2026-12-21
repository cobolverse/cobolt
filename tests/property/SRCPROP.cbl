      *================================================================*
      * SPDX-License-Identifier: MIT                                   *
      * SRCPROP -- property-based tests for SRCLINE.                   *
      * Random lines, then the invariants the line map relies on:      *
      *   P1  a C marker with any number 1-999999 and any blanks       *
      *       before it names that line                     TC-SRC-P1  *
      *   P2  a .loc with any file, line 1-999999 and any blanks       *
      *       between the words names that line             TC-SRC-P2  *
      *   P3  a line of code (no "/", ".", "}") is plain in            *
      *       both formats                                  TC-SRC-P3  *
      * PROP_SEED (env) picks the run; PROP_CASES the count. Every     *
      * failure prints the seed and the input, so it can be replayed.  *
      * The generator is a plain LCG, not FUNCTION RANDOM: the same    *
      * seed gives the same cases on every compiler.                   *
      *================================================================*
       IDENTIFICATION DIVISION.
       PROGRAM-ID. SRCPROP.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       COPY SMAPREC.
       01  WS-SEED-TXT                 PIC X(9).
       01  WS-SEED                     PIC 9(9) VALUE 0.
       01  WS-CASES-TXT                PIC X(6).
       01  WS-CASES                    PIC 9(6) VALUE 0.
       01  WS-CASE                     PIC 9(6) VALUE 0.
       01  WS-FAILS                    PIC 9(6) VALUE 0.
       01  WS-STATE                    PIC 9(20).
       01  WS-QUOT                     PIC 9(20).
       01  WS-BELOW                    PIC 9(7).
       01  WS-PICK                     PIC 9(7).
       01  WS-LINE-NO                  PIC 9(6).
       01  WS-FILE-NO                  PIC 9(2).
       01  WS-EDITED                   PIC Z(5)9.
       01  WS-POS                      PIC 9(4).
       01  WS-I                        PIC 9(4).
       01  WS-N                        PIC 9(4).
       01  WS-PROPERTY                 PIC XX.
       01  WS-WANT                     PIC X(2).
       01  WS-BLANKS                   PIC X(2) VALUE X"2009".
       01  WS-CODE-CHARS               PIC X(40) VALUE
           "abcxyzABCXYZ0123456789 ();,=+-*&%$#@!<>_".
       PROCEDURE DIVISION.
       MAIN-LOGIC.
           ACCEPT WS-SEED-TXT FROM ENVIRONMENT "PROP_SEED"
           IF WS-SEED-TXT NOT = SPACES
               MOVE FUNCTION NUMVAL(WS-SEED-TXT) TO WS-SEED
           ELSE
               MOVE 20261220 TO WS-SEED
           END-IF
           ACCEPT WS-CASES-TXT FROM ENVIRONMENT "PROP_CASES"
           IF WS-CASES-TXT NOT = SPACES
               MOVE FUNCTION NUMVAL(WS-CASES-TXT) TO WS-CASES
           ELSE
               MOVE 5000 TO WS-CASES
           END-IF
           MOVE WS-SEED TO WS-STATE
           PERFORM RUN-CASE
               VARYING WS-CASE FROM 1 BY 1 UNTIL WS-CASE > WS-CASES
           IF WS-FAILS > 0
               DISPLAY "PROPERTIES FAILED: " WS-FAILS " of " WS-CASES
                   " cases, PROP_SEED=" WS-SEED
               MOVE 1 TO RETURN-CODE
           ELSE
               DISPLAY "PROPERTIES OK: " WS-CASES
                   " cases, PROP_SEED=" WS-SEED
               MOVE 0 TO RETURN-CODE
           END-IF
           STOP RUN.

       RUN-CASE.
           PERFORM CHECK-P1
           PERFORM CHECK-P2
           PERFORM CHECK-P3.

       CHECK-P1.
           MOVE "P1" TO WS-PROPERTY
           MOVE SPACES TO SMAP-REC
           MOVE "C" TO SMAP-FORMAT
           MOVE 1 TO WS-POS
           PERFORM ADD-BLANKS
           PERFORM PICK-LINE-NO
           STRING "/* Line: " FUNCTION TRIM(WS-EDITED)
                  "        : MOVE  : prog.cbl */"
               DELIMITED BY SIZE INTO SMAP-TEXT WITH POINTER WS-POS
           END-STRING
           PERFORM EXPECT-MARKER.

       CHECK-P2.
           MOVE "P2" TO WS-PROPERTY
           MOVE SPACES TO SMAP-REC
           MOVE "ASM" TO SMAP-FORMAT
           MOVE 1 TO WS-POS
           PERFORM ADD-BLANKS
           STRING ".loc" DELIMITED BY SIZE
               INTO SMAP-TEXT WITH POINTER WS-POS
           END-STRING
           PERFORM ADD-SOME-BLANKS
           MOVE 99 TO WS-BELOW
           PERFORM PICK-BELOW
           COMPUTE WS-FILE-NO = WS-PICK + 1
           MOVE WS-FILE-NO TO WS-EDITED
           STRING FUNCTION TRIM(WS-EDITED) DELIMITED BY SIZE
               INTO SMAP-TEXT WITH POINTER WS-POS
           END-STRING
           PERFORM ADD-SOME-BLANKS
           PERFORM PICK-LINE-NO
           STRING FUNCTION TRIM(WS-EDITED) DELIMITED BY SIZE
               INTO SMAP-TEXT WITH POINTER WS-POS
           END-STRING
           PERFORM ADD-SOME-BLANKS
           STRING "5 is_stmt 0" DELIMITED BY SIZE
               INTO SMAP-TEXT WITH POINTER WS-POS
           END-STRING
           PERFORM EXPECT-MARKER.

       CHECK-P3.
           MOVE "P3" TO WS-PROPERTY
           MOVE SPACES TO SMAP-REC
           MOVE 100 TO WS-BELOW
           PERFORM PICK-BELOW
           COMPUTE WS-N = WS-PICK + 1
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-N
               MOVE 40 TO WS-BELOW
               PERFORM PICK-BELOW
               MOVE WS-CODE-CHARS(WS-PICK + 1:1) TO SMAP-TEXT(WS-I:1)
           END-PERFORM
           MOVE "01" TO WS-WANT
           MOVE "C" TO SMAP-FORMAT
           PERFORM EXPECT-STATUS
           MOVE "ASM" TO SMAP-FORMAT
           PERFORM EXPECT-STATUS.

      * 0 to 20 blanks (spaces or tabs) at WS-POS.
       ADD-BLANKS.
           MOVE 21 TO WS-BELOW
           PERFORM PICK-BELOW
           MOVE WS-PICK TO WS-N
           PERFORM WS-N TIMES
               PERFORM ADD-ONE-BLANK
           END-PERFORM.

      * 1 to 4 blanks: words need at least one between them.
       ADD-SOME-BLANKS.
           MOVE 4 TO WS-BELOW
           PERFORM PICK-BELOW
           COMPUTE WS-N = WS-PICK + 1
           PERFORM WS-N TIMES
               PERFORM ADD-ONE-BLANK
           END-PERFORM.

       ADD-ONE-BLANK.
           MOVE 2 TO WS-BELOW
           PERFORM PICK-BELOW
           MOVE WS-BLANKS(WS-PICK + 1:1) TO SMAP-TEXT(WS-POS:1)
           ADD 1 TO WS-POS.

      * A line number from 1 to 999999, in WS-LINE-NO and WS-EDITED.
       PICK-LINE-NO.
           MOVE 999999 TO WS-BELOW
           PERFORM PICK-BELOW
           COMPUTE WS-LINE-NO = WS-PICK + 1
           MOVE WS-LINE-NO TO WS-EDITED.

       EXPECT-MARKER.
           MOVE "00" TO WS-WANT
           PERFORM EXPECT-STATUS
           IF SMAP-LINE NOT = WS-LINE-NO
               PERFORM REPORT-FAILURE
           END-IF.

       EXPECT-STATUS.
           CALL "SRCLINE" USING SMAP-REC
           IF SMAP-STATUS NOT = WS-WANT
               PERFORM REPORT-FAILURE
           END-IF.

      * WS-PICK = a number from 0 to WS-BELOW - 1. The LCG is glibc's
      * TYPE_0 rand(): state = (state * 1103515245 + 12345) mod 2**31.
       PICK-BELOW.
           COMPUTE WS-STATE = WS-STATE * 1103515245 + 12345
           DIVIDE WS-STATE BY 2147483648 GIVING WS-QUOT
               REMAINDER WS-STATE
           COMPUTE WS-QUOT = WS-STATE * WS-BELOW
           DIVIDE WS-QUOT BY 2147483648 GIVING WS-PICK.

       REPORT-FAILURE.
           ADD 1 TO WS-FAILS
           IF WS-FAILS <= 10
               DISPLAY "FAIL " WS-PROPERTY " case " WS-CASE
                   " format " FUNCTION TRIM(SMAP-FORMAT)
                   " input [" FUNCTION TRIM(SMAP-TEXT TRAILING)
                   "] status " SMAP-STATUS " line " SMAP-LINE
                   " PROP_SEED=" WS-SEED
           END-IF.
