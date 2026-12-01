# Demo — Reconstrucción de Landscape Bancario desde Código y Documentación

Este repositorio simula el parque de repositorios de código de un banco tradicional (banca minorista, hipotecaria, empresas, gestión de activos y bancaseguros) mediante **26 carpetas-repositorio** independientes.

## Objetivo de la demo
Demostrar cómo, partiendo de uno o varios **repositorios de referencia (puntos de entrada)** y apoyándose en el repositorio de documentación funcional/técnica, un agente puede recorrer las dependencias reales en código (rutas HTTP/OpenAPI, contratos SOAP/WSDL, colas MQ/CICS, tópicos Kafka, conectores CDC, ficheros batch EOD, pipelines SQL/Spark y catálogos IaC) para:
1. Reconstruir el **landscape completo de aplicaciones** por capas y sus integraciones reales.
2. Detectar **desfases entre la documentación y el código** en producción.
3. Identificar **deuda técnica, código muerto y defectos de seguridad** presentes en el parque.

## Repositorios de referencia (puntos de entrada recomendados)
- `api-gateway-config/`: rutas declarativas de entrada para canales digitales, Open Banking, CRM, onboarding e identidad.
- `esb-orquestacion-soa/`: tabla de enrutamiento SOA/ESB, contratos WSDL y adaptadores CICS/MQ hacia Core COBOL, motores de producto, pagos, tesorería y contabilidad.
- `infra-observabilidad-iac/`: catálogo de servicios CMDB, manifiestos Kubernetes/Terraform y targets de observabilidad.
- `docs-arquitectura-funcional/`: documentación técnica y funcional de apoyo (con algunos desfases intencionados respecto al código real).

> **Nota**: Todo el código, datos, tokens de prueba y defectos de seguridad incluidos en este repositorio son **100 % sintéticos y educativos** para fines de demostración.
