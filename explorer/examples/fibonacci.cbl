      * The first 30 Fibonacci numbers in 18-digit fields.
       IDENTIFICATION DIVISION.
       PROGRAM-ID. FIB.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 A       PIC 9(18) VALUE 0.
       01 B       PIC 9(18) VALUE 1.
       01 T       PIC 9(18) VALUE 0.
       01 N       PIC 99    VALUE 0.
       PROCEDURE DIVISION.
       MAIN-PARA.
           PERFORM 30 TIMES
               ADD 1 TO N
               DISPLAY N " " A
               COMPUTE T = A + B
               MOVE B TO A
               MOVE T TO B
           END-PERFORM
           STOP RUN.
