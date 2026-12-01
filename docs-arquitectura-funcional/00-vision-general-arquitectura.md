# Visión General de la Arquitectura de Aplicaciones

El banco opera sobre una arquitectura híbrida en 7 capas con dos pilares transversales (Seguridad/Identidad e Infraestructura/Operación TI):

1. **Canales**: Banca Online Web (`banca-online-web`), App Móvil (`banca-movil-app`), Terminal de Oficinas (`oficinas-terminal-financiero`) y Portal Open Banking PSD2 (`portal-open-banking-psd2`).
2. **Comercial y Procesos**: CRM 360° (`crm-comercial-360`), Onboarding Digital eKYC (`onboarding-digital-kyc`) y Originación Hipotecaria BPM (`originacion-hipotecas-bpm`).
3. **Middleware e Integración**: API Gateway (`api-gateway-config`), capa BFF (`bff-canales-digitales`), ESB/SOA (`esb-orquestacion-soa`) y plataforma de eventos (`event-streaming-platform`).
4. **Backend y Productos**: Core Bancario COBOL (`core-bancario-cobol`), Gestión Hipotecaria (`gestion-hipotecaria-core`), Financiación al Consumo POS (`financiacion-consumo-pos`), Tarjetas ISO 8583 (`tarjetas-medios-pago`) y Gestión de Activos, Pensiones y Seguros (`gestion-activos-pensiones-seguros`).
5. **Pagos y Mercados**: Hub de Pagos ISO 20022 (`hub-pagos-iso20022`) y Tesorería/Mercados/Valores (`tesoreria-mercados-adapter`).
6. **Control y Back-office**: Motor de Riesgos y Scoring (`motor-riesgos-scoring`), Antifraude y AML (`antifraude-aml-engine`), Contabilidad/ERP (`contabilidad-erp-connector`) y Reporting Regulatorio/Recobros (`reporting-regulatorio-batch`).
7. **Datos e Inteligencia**: Plataforma de Datos y Lago de Datos (`plataforma-datos-lakehouse`, incluye DWH, MDM, BI y ML/GenAI).
8. **Transversal**: Identidad y SCA (`iam-autenticacion-sca`) e Infraestructura Híbrida/Observabilidad (`infra-observabilidad-iac`).
