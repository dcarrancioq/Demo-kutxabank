      ******************************************************************
      * COPYBOOK MAESTRO DE CUENTAS Y SALDOS - CORE BANCARIO (DB2/VSAM)*
      ******************************************************************
       01  WS-CUENTA-REG.
           05 WS-IBAN                 PIC X(24).
           05 WS-COD-CLIENTE          PIC X(12).
           05 WS-SALDO-CONTABLE       PIC S9(13)V99 COMP-3.
           05 WS-SALDO-DISPONIBLE     PIC S9(13)V99 COMP-3.
           05 WS-DIVISA               PIC X(03) VALUE 'EUR'.
           05 WS-ESTADO-CUENTA        PIC X(01).
           05 WS-FECHA-ULT-MOV        PIC 9(08).
