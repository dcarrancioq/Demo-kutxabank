# Demo — Reconstrucción de Landscape Bancario desde Código y Documentación

Este repositorio simula el parque completo de repositorios de código de un banco tradicional mediante **47 carpetas-repositorio** independientes (cobertura 1 a 1 con las **7 capas horizontales** y **2 pilares transversales** del landscape bancario de referencia).

## Repositorios de referencia (puntos de entrada recomendados)
- `api-gateway-config/`: rutas declarativas norte-sur para canales digitales, contact center, banca privada, empresas, seguros, Open Banking, CRM, onboarding e IAM.
- `esb-orquestacion-soa/`: tabla de enrutamiento SOA/ESB, contratos WSDL y adaptadores CICS/MQ hacia Core COBOL, motores de producto, ECM, MFT, pagos, mercados y back-office.
- `infra-observabilidad-iac/`: catálogo CMDB completo (`service-catalog.yaml`) de los 46 servicios productivos/transversales + Terraform de plataforma híbrida.
- `docs-arquitectura-funcional/`: documentación técnica y funcional de apoyo (manteniendo desfases realistas frente al código para la demo).

> **Nota**: Todo el código, datos y defectos de seguridad incluidos en este repositorio son **100 % sintéticos y educativos**.
