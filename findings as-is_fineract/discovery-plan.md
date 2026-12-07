# Plan de descubrimiento (Fase 0)

Fecha: 2026-12-07. Repositorio: https://github.com/apache/fineract @ `0c1124ac75b8a143edb24fcbcd1ab6c97e1e8fca`. Repositorio de resultados: https://github.com/dcarrancioq/Demo-kutxabank.

## Fuentes

- Accesibles: monorepositorio apache/fineract completo (código, Gradle, Liquibase, Avro, configuración, Docker/Kubernetes, CI, pruebas, AsciiDoc).
- Documentación clave: README.md, SECURITY.md (modelo de amenazas), AGENTS.md (pipelines de comandos), fineract-doc.
- No accesibles: openMF/web-app y openMF/selfservice-plugin (UI externa), entornos productivos, monitorización, volumetría, SLA, contratos.
- Externas consultadas: portal BIAN Service Landscape 12.0.0, OSV.dev.

## Estrategia

1. Inventario completo (`git ls-files`) y clasificación por lenguaje y categoría.
2. Límites de aplicación por módulo Gradle, paquete Java, starter Spring, changelog Liquibase de módulo y SECURITY.md; IDs persistentes APP-001…APP-027.
3. Extracción determinista: endpoints JAX-RS, permisos, comandos legacy y tipados, validadores, excepciones, entidades JPA, tablas Liquibase, jobs, pasos COB, eventos, propiedades, integraciones.
4. Iteraciones: (1) descubrimiento inicial, (2) expansión de dependencias, (3) brechas de capacidades bancarias, (4) verificación inversa, (5+) barridos hasta dos iteraciones estables.
5. Requisitos atómicos con evidencia (ruta, líneas, permalink al commit).
6. Checklist de 341 puntos por aplicación con búsquedas positivas y negativas registradas como evidencia.
7. Generación de SDD DOCX, HTML interactivos y quality gate; después, fase TO-BE BIAN.

## Restricciones

- Sin modificaciones al código de Fineract; sin build, migraciones, COB, despliegues ni pruebas intrusivas.
- Sin secretos ni datos personales en los entregables; valores por defecto de credenciales redactados.
- Fineract no tiene UI: pantallas NOT_APPLICABLE; UI externa NOT_ACCESSIBLE.
