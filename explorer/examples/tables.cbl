      * A table with OCCURS, sorted in place with a bubble sort.
       IDENTIFICATION DIVISION.
       PROGRAM-ID. BUBBLE.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 NUMS-INIT PIC X(24) VALUE "042007099013001064028050".
       01 NUMS REDEFINES NUMS-INIT.
          05 NUM   PIC 999 OCCURS 8 TIMES.
       01 I        PIC 99 VALUE 0.
       01 J        PIC 99 VALUE 0.
       01 TMP      PIC 999 VALUE 0.
       PROCEDURE DIVISION.
       MAIN-PARA.
           PERFORM VARYING I FROM 1 BY 1 UNTIL I > 7
               PERFORM VARYING J FROM 1 BY 1 UNTIL J > 8 - I
                   IF NUM(J) > NUM(J + 1)
                       MOVE NUM(J) TO TMP
                       MOVE NUM(J + 1) TO NUM(J)
                       MOVE TMP TO NUM(J + 1)
                   END-IF
               END-PERFORM
           END-PERFORM
           PERFORM VARYING I FROM 1 BY 1 UNTIL I > 8
               DISPLAY NUM(I)
           END-PERFORM
           STOP RUN.
