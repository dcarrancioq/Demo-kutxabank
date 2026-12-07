# Decisiones de arquitectura (TO-BE Fineract)

Fecha 2026-12-07. Todas las decisiones están PROPOSED o PENDING_APPROVAL; ninguna se ha implementado.

## ADR-001

**Los dominios son límites lógicos; primera etapa como monolito modular con fronteras verificadas**

- Contexto y justificación: El AS-IS es un monolito modular con ciclos entre 22 aplicaciones y FKs cruzadas; separar despliegues sin romper ciclos aumentaría el riesgo.
- Dominios afectados: todos
- Estado: PROPOSED

## ADR-002

**Definición de producto separada en Catálogo de Productos y Precios**

- Contexto y justificación: Productos de préstamo, ahorro, acciones y working capital se definen en dominios de cumplimiento; se propone centralizarlos (SPLIT). Requiere aprobación.
- Dominios afectados: DOM-F08, DOM-F03, DOM-F04, DOM-F05
- Estado: PENDING_APPROVAL

## ADR-003

**Escrituras mediante pipeline tipado FSIP-5**

- Contexto y justificación: AGENTS.md documenta la migración a CommandDispatcher; los requisitos del pipeline legacy se marcan TECHNICAL_REPLACEMENT_PROPOSED.
- Dominios afectados: DOM-T04, todos
- Estado: PENDING_APPROVAL

## ADR-004

**Propiedad exclusiva de tablas y sustitución de FKs cruzadas por referencias por ID**

- Contexto y justificación: Las FKs entre aplicaciones (finding DAT) se mantienen en la etapa 1 y se sustituyen por referencias + API/eventos en etapas posteriores.
- Dominios afectados: todos
- Estado: PROPOSED

## ADR-005

**Eventos de dominio con outbox y Avro**

- Contexto y justificación: Se conserva el patrón observado (m_external_event + Avro + Kafka/JMS) como contrato asíncrono.
- Dominios afectados: DOM-T02, todos
- Estado: PROPOSED

## ADR-006

**Multi-tenancy como capacidad de plataforma**

- Contexto y justificación: Se conserva la resolución de tenant por cabecera y BD/esquema por tenant (SECURITY.md).
- Dominios afectados: DOM-T04, DOM-T01
- Estado: PROPOSED

## ADR-007

**Controles delegados al operador se mantienen fuera del dominio**

- Contexto y justificación: TLS, WAF, rate limiting, cifrado en reposo y OAuth2 IdP siguen siendo responsabilidad operativa (SECURITY.md); se documentan como requisitos de plataforma.
- Dominios afectados: DOM-T01, DOM-T04
- Estado: PROPOSED

## ADR-008

**UI fuera de alcance**

- Contexto y justificación: La UI y el self-service son repositorios externos NOT_ACCESSIBLE; no se crea dominio de canales.
- Dominios afectados: todos
- Estado: PROPOSED

## ADR-009

**Extensiones de ejemplo acme como candidatas a retirada**

- Contexto y justificación: custom/acme son ejemplos del mecanismo de extensión; se propone su retirada sólo con aprobación. El mecanismo se preserva.
- Dominios afectados: DOM-T04
- Estado: PENDING_APPROVAL

## ADR-010

**No se crean dominios sin evidencia AS-IS**

- Contexto y justificación: Tarjetas, comercio exterior y rails SEPA/SWIFT existen en BIAN pero no en Fineract; no se crean dominios para ellos.
- Dominios afectados: todos
- Estado: PROPOSED
