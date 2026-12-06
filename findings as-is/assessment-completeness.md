# Quality gate AS-IS — FAIL

Commit `6c431b05d7c438a0add851e3ea241a9b5b464fd1` · 2026-12-06

| Verificación | Resultado | Detalle |
|---|---|---|
| IDs de requisito únicos | PASS | 1018 requisitos |
| IDs de finding únicos | PASS | 130 findings |
| Todos los requisitos con evidencia resoluble | PASS | sin evidencia: 0 |
| Cobertura fuente→requisito (código propio) | PASS | 127/127 ficheros |
| SDD DOCX e informe HTML por aplicación | PASS | faltan: [] |
| DOCX válidos (OOXML) | PASS | inválidos: [] |
| Enlaces relativos HTML resolubles (estáticos) | PASS | rotos: [] |
| Sin marcadores de contenido pendiente | FAIL | ['discovery-progress.html', 'assessment-completeness.md'] |
| Sin secretos en artefactos (valor del secreto JWT redactado) | PASS | [] |
| Iteraciones mínimas (3) y convergencia (2 sin novedades) | PASS | 5 iteraciones |
| Checklist 341 puntos × aplicación | PASS | 15686 evaluaciones |
| Análisis funcional de componentes upstream embebidos | LIMITATION | 160281 ficheros inventariados, 0 analizados funcionalmente (lote U pendiente) |
| Requisitos documentales confirmados en código | LIMITATION | 615 requisitos SDD documentales con implementación NOT_FOUND en código propio |

## Limitaciones documentadas
- Los 23 componentes open source embebidos (≈160.000 ficheros) se han inventariado (manifiesto, versión, licencia, lenguajes, volumen) pero no analizado funcionalmente; se registran como findings `INFO`/`NOT_ASSESSED`.
- Los requisitos de los SDD documentales (`docs-arquitectura-funcional/sdd`) se incluyen con evidencia documental y gap explícito, porque su implementación no aparece en el código propio.
- El repositorio es sintético: severidades e impactos se refieren al artefacto y deben validarse en un entorno real.
- Sin escaneo SCA/CVE online: solo se cita una vulnerabilidad pública conocida (commons-collections 3.2.1), marcada para confirmación.
