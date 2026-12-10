# Quality gate AS-IS — Apache Fineract

Fecha: 2026-12-10 · commit `0c1124ac75b8a143edb24fcbcd1ab6c97e1e8fca`

**Estado: PASS_WITH_DOCUMENTED_LIMITATIONS**

| Área | Comprobación | Resultado | Detalle |
|---|---|---|---|
| Estructura | Ficheros raíz obligatorios | PASS | 15/15 presentes |
| Estructura | Ficheros obligatorios por aplicación (27) | PASS | 540/540 presentes |
| Descubrimiento | Aplicaciones accesibles analizadas | PASS | 27 aplicaciones lógicas con estado ANALYZED |
| Descubrimiento | Repositorios lógicos inventariados | PASS | 1 repositorio físico (apache/fineract) con 27 repositorios lógicos; repositorios UI externos NOT_ACCESSIBLE |
| Descubrimiento | ≥3 iteraciones y convergencia | PASS | 6 iteraciones; 2 barridos estables |
| Descubrimiento | Referencias pendientes justificadas | PASS | 25 referencias con estado y resolución |
| Descubrimiento | Gaps de capacidades bancarias investigados | PASS | 55 capacidades de referencia evaluadas (cubiertas/parciales/sin evidencia con búsqueda negativa) |
| Cobertura | Endpoints / interfaces enlazados a requisitos | PASS | 868/868 (100.0 %) |
| Cobertura | Validaciones / campos enlazados a requisitos | PASS | 2369/2369 (100.0 %) |
| Cobertura | Reglas (throw sites) enlazados a requisitos | PASS | 2959/2959 (100.0 %) |
| Cobertura | Entidades enlazados a requisitos | PASS | 278/278 (100.0 %) |
| Cobertura | Jobs enlazados a requisitos | PASS | 42/42 (100.0 %) |
| Cobertura | Pasos COB enlazados a requisitos | PASS | 26/26 (100.0 %) |
| Cobertura | Tablas enlazadas a requisitos | PASS | 297/297 tablas mencionadas en requisitos DATA/FR/BR/CFG; diccionario completo en data-dictionary.json |
| Evidencias | Requisitos confirmados con evidencia | PASS | 12718/12718 |
| Evidencias | IDs de evidencia resolubles en el registro | PASS | 0 referencias no resueltas |
| Evidencias | Findings confirmados con evidencia | PASS | 93/93 |
| Evidencias | Rutas de evidencia existentes en el commit | PASS | 18125/18125; inexistentes: [] |
| Evidencias | Rangos de líneas dentro del fichero | PASS | 0 fuera de rango |
| IDs | IDs únicos de requisitos | PASS | 12718 IDs, 0 duplicados |
| IDs | IDs únicos de evidencias | PASS | 18125 IDs, 0 duplicados |
| IDs | IDs únicos de findings | PASS | 93 IDs, 0 duplicados |
| Recuentos | 341 puntos evaluados por aplicación | PASS | 27 aplicaciones × 341 = 9207 |
| Recuentos | Requisitos por aplicación = maestro | PASS | inventario 12718, maestro 12718, cobertura 12718 |
| Recuentos | Suma de requirements.jsonl por aplicación = maestro | PASS | 12718 vs 12718 |
| Documentos | DOCX válidos (OOXML) con 22 capítulos (2 preliminares + 15 en 5 partes + 5 anexos) | PASS | 27/27 válidos |
| Documentos | HTML parseable con datos JSON válidos | PASS | 29/29 |
| Documentos | HTML autocontenidos (sin recursos remotos) | PASS | 0 recursos externos |
| Documentos | Interacciones del landscape implementadas | PASS | hover, click/selección, panel lateral, profundidad, filtros, búsqueda, zoom, desplazamiento, reset, táctil (pellizco), teclado |
| Documentos | Interacciones verificadas en navegador real | LIMITATION | Verificado en Chromium 1600×1000 con eventos reales de ratón/teclado y táctil/pellizco emulados (filtros, búsqueda, hover, selección, zoom, pan, enlaces); dispositivo táctil físico sin probar |
| Enlaces | Enlaces relativos resolubles | PASS | 0 rotos |
| Documentos | Diagramas de contexto (Mermaid + PNG embebido en DOCX) | PASS | 27/27; modelo de datos Mermaid para aplicaciones con tablas |
| Calidad | Sin placeholders accidentales | LIMITATION | 141 coincidencias (literales TODO/FIXME citados del código fuente, no del documento); p. ej. ['requirements-master.jsonl: …ia)", "type": "ERR", "title": "Error IllegalStateException (TODO Fix me: Only progre…', 'requirements-master.jsonl: …dir la operación lanzando IllegalStateException con código «TODO Fix me: Only progre…'] |
| Calidad | Sin secretos ni credenciales | PASS | 0 coincidencias |

## Evaluación separada

| Dimensión | Estado | Justificación |
|---|---|---|
| Cobertura AS-IS | PASS_WITH_DOCUMENTED_LIMITATIONS | 100 % de ficheros asignados y analizados; requisitos con evidencia; límites documentados |
| Preservación funcional | PASS_WITH_DOCUMENTED_LIMITATIONS | Todos los requisitos tienen ID persistente y evidencia; comportamiento runtime no verificado |
| Preparación para implementación | PASS_WITH_DOCUMENTED_LIMITATIONS | Requiere validación con negocio de reglas UNKNOWN, NFR reales y UI externa |

## Limitaciones documentadas

- Pantallas: NOT_APPLICABLE (Fineract sólo API); UI y self-service externos NOT_ACCESSIBLE.
- Comportamiento en producción, volumetría, SLA, costes y contratos: NOT_ACCESSIBLE.
- Análisis exclusivamente estático: no se compiló ni ejecutaron pruebas; escenarios y criterios no son pruebas ejecutadas.
- Fechas EOL/EOS no verificadas contra fuentes oficiales (checklist TEC-13…17 en UNKNOWN).
- Avisos OSV requieren validar alcanzabilidad y versión efectiva (sin resolver el árbol transitivo).
- Condiciones de reglas no determinables estáticamente marcadas UNKNOWN en el requisito correspondiente.
