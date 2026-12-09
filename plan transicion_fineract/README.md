# Plan de transición por oleadas AS-IS → TO-BE — Apache Fineract

Estado: **PROPOSED**. Nada de este plan está aprobado ni implementado. Los valores no observados en el análisis estático (NFR, volúmenes, SLA, RPO/RTO, duraciones, costes) figuran como `UNKNOWN` o "a medir en W0".

Base: [`findings as-is_fineract/`](../findings%20as-is_fineract/) (27 aplicaciones, 12.718 requisitos) y [`dominios to-be_fineract/`](../dominios%20to-be_fineract/) (17 dominios BIAN 12.0.0, 16.295 filas de mapping). Commit AS-IS: `0c1124ac75b8a143edb24fcbcd1ab6c97e1e8fca`.

## Oleadas por dominios completos

Cada dominio TO-BE cambia de sistema de registro **completo** (requisitos, tablas, rutas API, jobs, pasos COB, integraciones y eventos) en una sola oleada. No hay excepciones por capacidad; el quality gate lo comprueba. El riesgo se acota dentro de cada oleada desplegando el dominio por anillos de tenants (prueba → piloto → resto), con paralelo medido en ciclos de negocio, PONR y rollback por tenant. Los únicos requisitos que no siguen a su dominio son los que se retiran (`RETIREMENT_CANDIDATE`, `TECHNICAL_REPLACEMENT_PROPOSED`), que se verifican en la decomisión final.

| Oleada | Contenido | Dominios |
|---|---|---|
| W0 | Gobierno y habilitadores de convivencia (gateway, registro de propiedad, CDC, sincronización inversa, puente de eventos, ACL, comparador, reconciliación). Ningún dominio cambia de sistema de registro | — |
| W1 | Plataforma núcleo y orquestación: fecha de negocio y planificador únicos; el orquestador TO-BE dispara por API los jobs/COB cuya lógica sigue en AS-IS | DOM-T04, DOM-T03 |
| W2 | Identidad y acceso + integración y eventos | DOM-T01, DOM-T02 |
| W3 | Documentos, comunicaciones e informes (sin saldos) | DOM-F12, DOM-F11, DOM-F13 |
| W4 | Datos de referencia: organización y catálogo de productos y precios | DOM-F10, DOM-F08 |
| W5 | Parte y cliente | DOM-F01 |
| W6 | Contabilidad financiera + capital social | DOM-F07, DOM-F05 |
| W7 | Depósitos y ahorro + pagos y transferencias | DOM-F04, DOM-F06 |
| W8 | Originación y evaluación de crédito | DOM-F02 |
| W9 | Cumplimiento de préstamos: cartera completa y COB por tenant | DOM-F03 |
| W10 | Transferencia de activos a inversores | DOM-F09 |
| W11 | Decomisión final del AS-IS (despliegue único) | — |

## Artefactos

| Fichero | Contenido |
|---|---|
| `PLAN-TRANSICION-FINERACT.docx` | Plan completo: hallazgos, principios, arquitectura de convivencia, detalle por oleada (entrada, actividades, convivencia, pruebas, paralelo, cutover, rollback, PONR, salida), integraciones, datos, batch/COB, sagas, seguridad, pruebas, go/no-go, observabilidad, gobierno, riesgos, decomisión |
| `roadmap.html` | Hoja de ruta interactiva autocontenida (oleadas, ciclo de vida de aplicaciones y matrices filtrables) |
| `transition-plan.json` | Modelo completo del plan |
| `wave-requirements.csv` | Los 12.718 requisitos AS-IS con oleada, dominio, técnica de verificación y criterio de aceptación |
| `application-decommission.csv` | Decomisión funcional, retirada de datos legacy y retirada física por aplicación |
| `data-migration-plan.csv` | 297 tablas: categoría, oleada, estrategia, CDC, sincronización inversa y reconciliación |
| `routing-plan.csv` | 866 operaciones API: oleada de conmutación, modo de enrutamiento y clave |
| `integration-coexistence.csv` | 407 integraciones: ventana cruzada y puente de convivencia |
| `external-systems-transition.csv` | Sistemas externos y su oleada de conmutación |
| `batch-transition.csv` | 42 jobs y 26 pasos COB con oleada de traspaso |
| `cross-system-sagas.csv` | Operaciones atómicas hoy que cruzarán sistemas, con ventana calculada a partir de las oleadas de sus dominios y evidencia en el código |
| `risk-register.csv` | Riesgos vinculados a los findings AS-IS |
| `test-strategy.csv` | Tipos de prueba, alcance, oleadas y criterios |
| `validation-report.json` | Quality gate del plan |

## Regenerar

```bash
python3 "plan transicion_fineract/_generator/publish_plan.py"
```

Requiere `python-docx` y `Pillow`. Lee sólo artefactos del repositorio y es determinista.
