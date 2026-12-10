# Quality gate TO-BE — Fineract

Fecha 2026-12-10 · origen apache/fineract@`0c1124ac75b8a143edb24fcbcd1ab6c97e1e8fca` · BIAN Service Landscape 12.0.0

**Estado: PASS_WITH_DOCUMENTED_LIMITATIONS**

| Área | Comprobación | Resultado | Detalle |
|---|---|---|---|
| Estructura | Ficheros raíz obligatorios | PASS | 14/14 |
| Estructura | Ficheros obligatorios por dominio | PASS | 289/289 |
| Preservación | Cada requisito AS-IS tiene exactamente un propietario | PASS | 12718/12718 con un propietario |
| Preservación | Requisitos sin asignar | PASS | 0 en unassigned-requirements.csv |
| Preservación | Tipos de mapping válidos | PASS | 16295 filas; tipos ['CONSOLIDATED', 'CROSS_CUTTING', 'PRESERVED', 'RELOCATED', 'RETIREMENT_CANDIDATE', 'SPLIT', 'TECHNICAL_REPLACEMENT_PROPOSED'] |
| Preservación | Retiradas/divisiones/sustituciones con aprobación pendiente | PASS | 1138 requisitos PENDING_APPROVAL; 0 retirados |
| Preservación | Relaciones muchos-a-muchos | PASS | 3221 requisitos con varios dominios |
| BIAN | Service Domains existen en la exportación oficial 12.0.0 | PASS | 54 usados |
| BIAN | Niveles BA/BD/SD no mezclados | PASS | Todos los nombres mapeados son de nivel Service Domain |
| BIAN | Sin dominio por Service Domain | PASS | 17 dominios agrupan 54 Service Domains |
| BIAN | Estereotipo confirmado en la vista matriz | LIMITATION | Sin estereotipo en la matriz: ['Party Reference Data Directory'] |
| Trazabilidad | Requisitos TO-BE trazan a requisitos/findings AS-IS existentes | PASS | 333 requisitos TO-BE; 0 referencias rotas |
| Trazabilidad | IDs TO-BE únicos | PASS | 333 IDs |
| Datos | Cada tabla tiene un único dominio propietario | PASS | 297 tablas |
| Contratos | Operaciones OpenAPI = endpoints AS-IS | PASS | 868 métodos AS-IS (operaciones + variantes por @Consumes) vs 868 endpoints |
| Documentos | DOCX válidos (OOXML) | PASS | 51/51 |
| Documentos | HTML parseable, autocontenido y con datos válidos | PASS | 0 errores, 0 recursos remotos |
| Enlaces | Enlaces relativos resolubles | PASS | 0 rotos |
| Calidad | Sin secretos | PASS | 0 coincidencias |
| Calidad | Propuestas marcadas PROPOSED | PASS | Todas las filas de mapping en PROPOSED |
| Implementación | NFR objetivo y comportamiento runtime | LIMITATION | UNKNOWN/NOT_ACCESSIBLE en AS-IS; deben acordarse antes de implementar |
| Implementación | Decisiones pendientes de aprobación | LIMITATION | ADR-002, ADR-003 y ADR-009 en PENDING_APPROVAL |

## Evaluación separada

| Dimensión | Estado | Justificación |
|---|---|---|
| Cobertura de mapping | PASS | 12.718/12.718 requisitos con propietario; 0 sin asignar |
| Preservación funcional | PASS_WITH_DOCUMENTED_LIMITATIONS | Ningún requisito retirado; 5 candidatos a retirada y divisiones/sustituciones pendientes de aprobación |
| Preparación para implementación | PASS_WITH_DOCUMENTED_LIMITATIONS | Contratos PROPOSED; NFR objetivo, UI externa y decisiones pendientes |
