       IDENTIFICATION DIVISION.
       PROGRAM-ID. ZBNKINTG.
      ******************************************************************
      * SYNTHETIC BANKING LANDSCAPE INTEGRATION MODULE
      * SOURCE APP : core-bancario-cobol (Bank-of-Z)
      * PURPOSE    : DECLARES OUTBOUND CICS/MQ/CDC/MFT INTEGRATIONS AND
      *              INBOUND BANKING CONSUMERS FOR AS-IS DISCOVERY.
      ******************************************************************
      * OUTBOUND -> event-streaming-platform [DB2-CDC/Kafka] kafka://event-streaming-platform.bank.internal:9092/bank.core.cdc :: Publicación CDC de cuentas, saldos y asientos
      * OUTBOUND -> contabilidad-erp-connector [MFT/MQ] mq://contabilidad-erp-connector.bank.internal:1414/QM.GL.POSTINGS :: Envío de apuntes diarios EOD y cuadre subledger
      * OUTBOUND -> transferencia-ficheros-mft [SFTP/MFT] sftp://transferencia-ficheros-mft.bank.internal/outbound/core-eod :: Intercambio batch de cuadernos SEPA y cierres
      * OUTBOUND -> reporting-regulatorio-batch [Batch/DB2] sftp://reporting-regulatorio-batch.bank.internal/inbound/cirbe-finrep :: Extracción diaria para CIRBE, FINREP y COREP
      * OUTBOUND -> hub-pagos-iso20022 [IBM-MQ] mq://hub-pagos-iso20022.bank.internal:1414/QM.PAY.OUT :: Liquidación de órdenes de pago y cargos en cuenta
      * INBOUND  <- esb-orquestacion-soa [CICS-CTG/MQ] :: Transacciones CICS INQACC, CREACC, DBCRTR
      * INBOUND  <- gestion-hipotecaria-core [CICS-CTG] :: Cargo de cuotas hipotecarias y desembolsos
      * INBOUND  <- tarjetas-medios-pago [CICS/Batch] :: Liquidación de compras y recarga de tarjetas
      * INBOUND  <- bff-canales-digitales [REST via ESB] :: Consultas de posición y extractos
      * INBOUND  <- mdm-dato-maestro-cliente [DB2-ReadOnly] :: Extracción de metadatos y perfilado de tablas DB2
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-SOURCE-APP          PIC X(40) VALUE 'core-bancario-cobol'.
       01  WS-DEP-01-TARGET   PIC X(40) VALUE 'event-streaming-platform'.
       01  WS-DEP-01-PROTO    PIC X(20) VALUE 'DB2-CDC/Kafka'.
       01  WS-DEP-01-URI      PIC X(80)
           VALUE 'kafka://event-streaming-platform.bank.internal:9092/bank.core.cdc'.
       01  WS-DEP-02-TARGET   PIC X(40) VALUE 'contabilidad-erp-connector'.
       01  WS-DEP-02-PROTO    PIC X(20) VALUE 'MFT/MQ'.
       01  WS-DEP-02-URI      PIC X(80)
           VALUE 'mq://contabilidad-erp-connector.bank.internal:1414/QM.GL.POSTINGS'.
       01  WS-DEP-03-TARGET   PIC X(40) VALUE 'transferencia-ficheros-mft'.
       01  WS-DEP-03-PROTO    PIC X(20) VALUE 'SFTP/MFT'.
       01  WS-DEP-03-URI      PIC X(80)
           VALUE 'sftp://transferencia-ficheros-mft.bank.internal/outbound/core-eod'.
       01  WS-DEP-04-TARGET   PIC X(40) VALUE 'reporting-regulatorio-batch'.
       01  WS-DEP-04-PROTO    PIC X(20) VALUE 'Batch/DB2'.
       01  WS-DEP-04-URI      PIC X(80)
           VALUE 'sftp://reporting-regulatorio-batch.bank.internal/inbound/cirbe-finrep'.
       01  WS-DEP-05-TARGET   PIC X(40) VALUE 'hub-pagos-iso20022'.
       01  WS-DEP-05-PROTO    PIC X(20) VALUE 'IBM-MQ'.
       01  WS-DEP-05-URI      PIC X(80)
           VALUE 'mq://hub-pagos-iso20022.bank.internal:1414/QM.PAY.OUT'.
       PROCEDURE DIVISION.
       0000-MAIN-DISPATCH.
           DISPLAY 'BANKING-INTEGRATION-DISPATCH: ' WS-SOURCE-APP.
           GOBACK.
