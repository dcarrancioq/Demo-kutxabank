# Visión General de la Arquitectura de Aplicaciones (47 repositorios)

El banco opera sobre una arquitectura híbrida en **7 capas horizontales** y **2 pilares transversales** (cobertura 1 a 1 con el mapa de referencia):

1. **Canales (6)**: `banca-online-web`, `banca-movil-app`, `oficinas-terminal-financiero`, `contact-center-ivr-bots`, `red-cajeros-atm-tpv`, `portal-open-banking-psd2`.
2. **Comercial y Procesos (5)**: `crm-comercial-360`, `onboarding-digital-kyc`, `originacion-hipotecas-bpm`, `orquestacion-bpm-reglas`, `gestion-documental-ecm`.
3. **Middleware (5)**: `api-gateway-config`, `bff-canales-digitales`, `esb-orquestacion-soa`, `event-streaming-platform`, `transferencia-ficheros-mft`.
4. **Backend y Productos (8)**: `core-bancario-cobol`, `gestion-hipotecaria-core`, `financiacion-consumo-pos`, `banca-empresas-instituciones`, `tarjetas-medios-pago`, `gestion-activos-pensiones-seguros` (Gestión de Activos y Fondos), `planes-pensiones-prevision`, `bancaseguros-vida-novida`.
5. **Pagos y Mercados (5)**: `hub-pagos-iso20022`, `tesoreria-mercados-adapter`, `custodia-valores-broker`, `banca-privada-patrimonios`, `comercio-exterior-avales`.
6. **Control y Back-office (6)**: `motor-riesgos-scoring`, `antifraude-aml-engine`, `contabilidad-erp-connector`, `reporting-regulatorio-batch`, `recobros-morosidad-adjudicados`, `corporativo-rrhh-compras-legal`.
7. **Datos e Inteligencia (5 repos / 6 capacidades)**: `plataforma-datos-lakehouse` (Ingesta + Lago de Datos), `data-warehouse-corporativo`, `mdm-dato-maestro-cliente`, `bi-cuadros-mando-analitica`, `plataforma-ml-genai-gobierno`.
8. **Transversal Seguridad (4)**: `iam-autenticacion-sca`, `ciberseguridad-siem-soc`, `criptografia-hsm-claves`, `gobierno-seguridad-resiliencia`.
9. **Transversal Infraestructura y Operación TI (2)**: `infra-observabilidad-iac` (Host Mainframe, Cloud Híbrida, Redes/DR y Observabilidad), `devsecops-entrega-continua`.
