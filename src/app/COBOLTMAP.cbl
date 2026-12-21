      *================================================================*
      * SPDX-License-Identifier: MIT                                   *
      * COBOLTMAP -- the line map of a compiler's output.              *
      * Component: app (project.yaml). Reads the output on stdin and   *
      * writes one line for each line read: the COBOL source line it   *
      * comes from, or 0. FORMAT is C (cobc -C) or ASM (.loc lines):   *
      *   build/cobolt-map C < prog.c > prog.c.map                     *
      * Contract: specs/implemented/cobolt-map-cli/SPEC.md             *
      *================================================================*
       IDENTIFICATION DIVISION.
       PROGRAM-ID. COBOLTMAP.
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT IN-FILE ASSIGN TO KEYBOARD
               ORGANIZATION IS LINE SEQUENTIAL.
       DATA DIVISION.
       FILE SECTION.
       FD  IN-FILE.
       01  IN-REC                      PIC X(512).
       WORKING-STORAGE SECTION.
       COPY SMAPREC.
       01  WS-ARG                      PIC X(16).
       01  WS-EOF                      PIC X VALUE "N".
           88  AT-EOF                      VALUE "Y".
       01  WS-CURRENT                  PIC 9(6) VALUE 0.
       01  WS-SHOWN                    PIC Z(5)9.
       PROCEDURE DIVISION.
       MAIN-LOGIC.
           ACCEPT WS-ARG FROM ARGUMENT-VALUE
           MOVE FUNCTION UPPER-CASE(WS-ARG) TO SMAP-FORMAT
           IF WS-ARG(5:) NOT = SPACES
               MOVE "?" TO SMAP-FORMAT
           END-IF
           IF NOT SMAP-FMT-C AND NOT SMAP-FMT-ASM
               DISPLAY "cobolt-map: FORMAT must be C or ASM, not '"
                   FUNCTION TRIM(WS-ARG) "'" UPON SYSERR
               DISPLAY "usage: cobolt-map C|ASM < output > map"
                   UPON SYSERR
               MOVE 2 TO RETURN-CODE
           ELSE
               PERFORM MAP-ALL-LINES
               MOVE 0 TO RETURN-CODE
           END-IF
           STOP RUN.

      * GnuCOBOL 3.2 splits a line longer than IN-REC into two records
      * by default, which would give it two map lines. Truncate instead:
      * a marker is always near the start of its line.
       MAP-ALL-LINES.
           SET ENVIRONMENT "COB_LS_SPLIT" TO "FALSE"
           OPEN INPUT IN-FILE
           PERFORM READ-LINE
           PERFORM UNTIL AT-EOF
               PERFORM MAP-LINE
               PERFORM READ-LINE
           END-PERFORM
           CLOSE IN-FILE.

       READ-LINE.
           READ IN-FILE
               AT END SET AT-EOF TO TRUE
           END-READ.

      * A marker's line belongs to its source line, and so do the lines
      * after it; the line that ends a function still does, the lines
      * after it to none (0) until the next marker.
       MAP-LINE.
           MOVE IN-REC TO SMAP-TEXT
           CALL "SRCLINE" USING SMAP-REC
           IF SMAP-MARKER
               MOVE SMAP-LINE TO WS-CURRENT
           END-IF
           MOVE WS-CURRENT TO WS-SHOWN
           DISPLAY FUNCTION TRIM(WS-SHOWN)
           IF SMAP-END
               MOVE 0 TO WS-CURRENT
           END-IF.
