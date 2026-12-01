# Matriz Funcional de Integraciones (Última revisión: Q2)

| Origen | Destino | Protocolo documentado | Notas funcionales |
|---|---|---|---|
| `banca-online-web` / `banca-movil-app` | `api-gateway-config` | HTTPS / OAuth2 | Entrada única de canales digitales |
| `api-gateway-config` | `bff-canales-digitales` | REST / OpenAPI | Orquestación de posición global y operativa |
| `oficinas-terminal-financiero` | `esb-orquestacion-soa` | SOAP / IBM MQ | Operativa presencial de caja y consultas |
| `esb-orquestacion-soa` | `core-bancario-cobol` | CICS TG / MQ | Saldos, depósitos y asientos transaccionales |
| `originacion-hipotecas-bpm` | `gestion-hipotecaria-core` | SOAP / REST | Alta de contratos hipotecarios formalizados |
| `hub-pagos-iso20022` | `antifraude-aml-engine` | REST tiempo real | Validación previa en transferencias inmediatas |
| `core-bancario-cobol` | `contabilidad-erp-connector` | MFT Batch EOD | Cierre diario contable (`JCLEOD01`) |
| `core-bancario-cobol` | `plataforma-datos-lakehouse` | MFT Batch nocturno | *(Nota: esta doc aún no refleja el conector Debezium CDC en Kafka)* |

## Elementos pendientes de actualizar en documentación
- La documentación todavía menciona la ruta `RT-LEGACY-PASSBOOK-RETIRED` de libretas magnéticas como activa en oficinas, aunque en `esb-orquestacion-soa` ya está deshabilitada (`enabled="false"`).
- El nuevo tópico `bank.channels.push-alerts.v1` desplegado en `event-streaming-platform` y `bff-canales-digitales` no figura aún en este documento.
