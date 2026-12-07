# Plan de transición por oleadas AS-IS → TO-BE — Apache Fineract

Estado: **PROPOSED**. Nada de este plan está aprobado ni implementado. Los valores no observados en el análisis estático (NFR, volúmenes, SLA, RPO/RTO, duraciones, costes) figuran como `UNKNOWN` o "a medir en W0".

Base: [`findings as-is_fineract/`](../findings%20as-is_fineract/) (27 aplicaciones, 12.718 requisitos) y [`dominios to-be_fineract/`](../dominios%20to-be_fineract/) (17 dominios BIAN 12.0.0, 16.295 filas de mapping). Commit AS-IS: `0c1124ac75b8a143edb24fcbcd1ab6c97e1e8fca`.

## Oleadas

| Oleada | Contenido | Dominios |
|---|---|---|
| W0 | Gobierno, plataforma y habilitadores de convivencia (gateway, registro de propiedad, CDC, sincronización inversa, puente de eventos, ACL, comparador, reconciliación) | DOM-T04 |
| W1 | Identidad y acceso + gestión documental (piloto) | DOM-T01, DOM-F12 |
| W2 | Informes, comunicaciones e integración periférica | DOM-F13, DOM-F11, DOM-T02 |
| W3 | Datos de referencia: organización, productos y precios, parametrización | DOM-F10, DOM-F08 |
| W4 | Parte y cliente | DOM-F01 |
| W5 | Contabilidad, capital social y fecha de negocio/COB común | DOM-F07, DOM-F05, DOM-T03 |
| W6 | Depósitos y ahorro + pagos y transferencias | DOM-F04, DOM-F06 |
| W7 | Originación (W7A), cartera de préstamos y COB (W7B), inversores (W7C) | DOM-F02, DOM-F03, DOM-F09 |
| W8 | Decomisión final del AS-IS (despliegue único) | — |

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
| `cross-system-sagas.csv` | Operaciones atómicas hoy que cruzarán sistemas, con evidencia en el código |
| `risk-register.csv` | Riesgos vinculados a los findings AS-IS |
| `test-strategy.csv` | Tipos de prueba, alcance, oleadas y criterios |
| `validation-report.json` | Quality gate del plan |

## Regenerar

```bash
python3 "plan transicion_fineract/_generator/publish_plan.py"
```

Requiere `python-docx` y `Pillow`. Lee sólo artefactos del repositorio y es determinista.
