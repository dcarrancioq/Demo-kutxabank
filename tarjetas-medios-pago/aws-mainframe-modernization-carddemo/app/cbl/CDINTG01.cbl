       IDENTIFICATION DIVISION.
       PROGRAM-ID. CDINTG01.
      ******************************************************************
      * SYNTHETIC BANKING LANDSCAPE INTEGRATION MODULE
      * SOURCE APP : tarjetas-medios-pago (aws-mainframe-modernization-carddemo)
      * PURPOSE    : DECLARES OUTBOUND CICS/MQ/CDC/MFT INTEGRATIONS AND
      *              INBOUND BANKING CONSUMERS FOR AS-IS DISCOVERY.
      ******************************************************************
      * OUTBOUND -> core-bancario-cobol [CICS/Batch] cics://core-bancario-cobol.bank.internal:1435/CDPOST :: Adeudo en cuenta asociada y liquidación diaria de tarjetas
      * OUTBOUND -> criptografia-hsm-claves [PKCS#11/HSM] hsm://criptografia-hsm-claves.bank.internal:1500 :: Validación CVV/CVC, ARQC/ARPC y PIN
      * OUTBOUND -> antifraude-aml-engine [REST/Kafka] https://antifraude-aml-engine.bank.internal/v1/cards/score :: Scoring antifraude en tiempo real (<50ms) por autorización
      * OUTBOUND -> event-streaming-platform [Kafka] kafka://event-streaming-platform.bank.internal:9092/bank.cards.auth :: Streaming de autorizaciones, liquidación y alertas push
      * OUTBOUND -> contabilidad-erp-connector [MFT/Batch] sftp://contabilidad-erp-connector.bank.internal/inbound/cards-clearing :: Contabilización de clearing Visa/Mastercard e interchange
      * INBOUND  <- red-cajeros-atm-tpv [ISO8583/TCP] :: Tramas de autorización ATM y TPV
      * INBOUND  <- bff-canales-digitales [REST/JSON] :: Operativa de tarjetas desde web y móvil
      * INBOUND  <- esb-orquestacion-soa [ISO8583/MQ] :: Puente SOA para gestión de contratos y límites
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-SOURCE-APP          PIC X(40) VALUE 'tarjetas-medios-pago'.
       01  WS-DEP-01-TARGET   PIC X(40) VALUE 'core-bancario-cobol'.
       01  WS-DEP-01-PROTO    PIC X(20) VALUE 'CICS/Batch'.
       01  WS-DEP-01-URI      PIC X(80)
           VALUE 'cics://core-bancario-cobol.bank.internal:1435/CDPOST'.
       01  WS-DEP-02-TARGET   PIC X(40) VALUE 'criptografia-hsm-claves'.
       01  WS-DEP-02-PROTO    PIC X(20) VALUE 'PKCS#11/HSM'.
       01  WS-DEP-02-URI      PIC X(80)
           VALUE 'hsm://criptografia-hsm-claves.bank.internal:1500'.
       01  WS-DEP-03-TARGET   PIC X(40) VALUE 'antifraude-aml-engine'.
       01  WS-DEP-03-PROTO    PIC X(20) VALUE 'REST/Kafka'.
       01  WS-DEP-03-URI      PIC X(80)
           VALUE 'https://antifraude-aml-engine.bank.internal/v1/cards/score'.
       01  WS-DEP-04-TARGET   PIC X(40) VALUE 'event-streaming-platform'.
       01  WS-DEP-04-PROTO    PIC X(20) VALUE 'Kafka'.
       01  WS-DEP-04-URI      PIC X(80)
           VALUE 'kafka://event-streaming-platform.bank.internal:9092/bank.cards.auth'.
       01  WS-DEP-05-TARGET   PIC X(40) VALUE 'contabilidad-erp-connector'.
       01  WS-DEP-05-PROTO    PIC X(20) VALUE 'MFT/Batch'.
       01  WS-DEP-05-URI      PIC X(80)
           VALUE 'sftp://contabilidad-erp-connector.bank.internal/inbound/cards-clearing'.
       PROCEDURE DIVISION.
       0000-MAIN-DISPATCH.
           DISPLAY 'BANKING-INTEGRATION-DISPATCH: ' WS-SOURCE-APP.
           GOBACK.
