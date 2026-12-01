       IDENTIFICATION DIVISION.
       PROGRAM-ID. EODCIER03.
      *================================================================*
      * BATCH CIERRE DIARIO (EOD): DEVENGOS Y EXTRACCION CONTABLE/DWH  *
      * SALIDAS:                                                       *
      *  - MFT EOD GL -> contabilidad-erp-connector                    *
      *  - EXTRACCION DIARIA -> plataforma-datos-lakehouse             *
      *================================================================*
       PROCEDURE DIVISION.
       MAIN-EOD.
           DISPLAY 'INICIO CIERRE EOD CORE BANCARIO'
           DISPLAY 'GENERANDO FICHERO GL -> contabilidad-erp-connector'
           DISPLAY 'GENERANDO EXTRACTO -> plataforma-datos-lakehouse'
           STOP RUN.
