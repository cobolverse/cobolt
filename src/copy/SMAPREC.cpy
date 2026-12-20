      *================================================================*
      * SPDX-License-Identifier: MIT                                   *
      * SMAPREC -- the call interface of SRCLINE.                      *
      * Set SMAP-FORMAT and SMAP-TEXT (one line of a compiler's        *
      * output), CALL "SRCLINE" USING SMAP-REC, then read SMAP-STATUS  *
      * and SMAP-LINE.                                                 *
      * Contract: specs/implemented/source-line/SPEC.md                *
      *================================================================*
       01  SMAP-REC.
      *    Which compiler's output the line comes from.
           05  SMAP-FORMAT             PIC X(4).
      *        GnuCOBOL's C (cobc -C): /* Line: 12 : DISPLAY ... */
               88  SMAP-FMT-C              VALUE "C".
      *        Assembly with debug line directives: .loc 1 12 5
               88  SMAP-FMT-ASM            VALUE "ASM".
      *    One line of output, without its newline.
           05  SMAP-TEXT               PIC X(512).
      *    Out (SMAP-MARKER): the COBOL source line it names.
           05  SMAP-LINE               PIC 9(6).
      *    Out: what the line is.
           05  SMAP-STATUS             PIC X(2).
      *        It names a source line: the lines after it belong there.
               88  SMAP-MARKER             VALUE "00".
      *        It names none: it belongs where the last marker said.
               88  SMAP-PLAIN              VALUE "01".
      *        It ends a function: it belongs to the last marker, the
      *        lines after it to no source line until the next marker.
               88  SMAP-END                VALUE "02".
      *        SMAP-FORMAT is not one of the formats above.
               88  SMAP-BAD-FORMAT         VALUE "90".
