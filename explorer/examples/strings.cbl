      * Text: STRING, UNSTRING, INSPECT and reference modification.
       IDENTIFICATION DIVISION.
       PROGRAM-ID. TEXTS.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 FIRST-NAME PIC X(10) VALUE "GRACE".
       01 LAST-NAME  PIC X(10) VALUE "HOPPER".
       01 FULL-NAME  PIC X(30) VALUE SPACES.
       01 CSV        PIC X(30) VALUE "COBOL,1959,CODASYL".
       01 LANG       PIC X(10).
       01 YEAR       PIC X(4).
       01 BODY       PIC X(10).
       01 VOWELS     PIC 99 VALUE 0.
       PROCEDURE DIVISION.
       MAIN-PARA.
           STRING FIRST-NAME DELIMITED BY SPACE
                  " " DELIMITED BY SIZE
                  LAST-NAME DELIMITED BY SPACE
               INTO FULL-NAME
           END-STRING
           DISPLAY "[" FULL-NAME "]"
           UNSTRING CSV DELIMITED BY ","
               INTO LANG YEAR BODY
           END-UNSTRING
           DISPLAY LANG "|" YEAR "|" BODY
           INSPECT FULL-NAME TALLYING VOWELS
               FOR ALL "A" ALL "E" ALL "O"
           DISPLAY "VOWELS " VOWELS
           DISPLAY "INITIALS " FIRST-NAME(1:1) LAST-NAME(1:1)
           STOP RUN.
