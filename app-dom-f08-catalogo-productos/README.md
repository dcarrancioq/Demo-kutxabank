# DOM-F08 · Catálogo de Productos y Precios — implementación de referencia

Aplicación de referencia del dominio TO-BE **DOM-F08 Catálogo de Productos y Precios** (estado **PROPOSED**),
construida a partir de su especificación en
[`../dominios to-be_fineract/DOM-F08-Producto-Precios`](../dominios%20to-be_fineract/DOM-F08-Producto-Precios):
requisitos funcionales (`functional-requirements.jsonl`), requisitos AS-IS heredados (`inherited-requirements.csv`),
contrato propuesto (`contracts/openapi.json`, OpenAPI 3.0.3) y modelo de datos (`data-model.json`).

> Es una implementación de referencia: no implica que el dominio esté aprobado ni desplegado, y no sustituye a
> Apache Fineract. Los datos de `apps/api/src/seed.ts` son sintéticos.

## Stack

| Capa            | Tecnología                                                                                             |
| --------------- | ------------------------------------------------------------------------------------------------------ |
| Frontend        | React 19 + TypeScript + Vite (`apps/web`)                                                              |
| UI              | Tailwind CSS 4                                                                                         |
| Gráficos        | Recharts                                                                                               |
| Backend         | Node.js 22 + Fastify 5 + TypeScript (`apps/api`)                                                       |
| Persistencia    | SQLite + Prisma ORM (tablas AS-IS con `@@map`: `m_product_loan`, `m_charge`, `m_tax_component`…)       |
| Contrato        | OpenAPI 3.1.0 generado desde el registro de rutas (`/openapi.json`, `/docs`, `contracts/openapi.json`) |
| Validación      | Zod, esquemas compartidos cliente/servidor (`packages/shared`)                                         |
| Tests unitarios | Vitest (reglas compartidas, API sobre SQLite real, componentes React)                                  |
| Tests UI/E2E    | Playwright                                                                                             |
| Calidad         | ESLint + Prettier                                                                                      |

## Alcance funcional

| Capacidad DOM-F08                                  | AS-IS de origen  | Pantalla                                             | API                                                                   |
| -------------------------------------------------- | ---------------- | ---------------------------------------------------- | --------------------------------------------------------------------- |
| FR-001 Productos de préstamo y mezcla de productos | APP-006          | Préstamo (simulador indicativo, cargos, product mix) | `/v1/loanproducts`, `/v1/loanproducts/{id}/productmix`                |
| FR-002 Tablas de tipos de interés de depósitos     | APP-009          | Tablas de interés                                    | `/v1/interestratecharts`, `/chartslabs`                               |
| FR-003 Productos de capital circulante             | APP-008          | Capital circulante                                   | `/v1/working-capital-loan-products`                                   |
| FR-004 Impuestos (componentes, histórico, grupos)  | APP-013          | Impuestos                                            | `/v1/taxes/component`, `/v1/taxes/group`                              |
| FR-005 Productos de acciones y dividendos          | APP-010          | Acciones y dividendos                                | `/v1/products/{type}`, `/v1/shareproduct/{id}/dividend`               |
| FR-006 Cargos y comisiones                         | APP-013          | Cargos y comisiones                                  | `/v1/charges` (extensión: ruta AS-IS, no estaba en el contrato TO-BE) |
| FR-007/011 Tipos y tipos flotantes                 | APP-013          | Tipos y tipos flotantes                              | `/v1/rates`, `/v1/floatingrates`                                      |
| FR-008/009 Fondos y formatos de número de cuenta   | APP-001, APP-013 | Fondos y numeración                                  | `/v1/funds`, `/v1/accountnumberformats`                               |

Cobertura del contrato heredado: **71 de 72 operaciones**. Pendiente: `handleCommandsShareProduct`
(`POST /v1/products/{type}/{productId}?command=…`), porque en Fineract delega en
`CommandWrapperBuilder.createProductCommand` y los comandos concretos no se han verificado estáticamente.
La pantalla **Trazabilidad** y `GET /v1/catalog/traceability` muestran, por operación, campo, regla y tabla, el
requisito funcional y los requisitos AS-IS que la originan.

**Comportamiento preservado** (con su ID y código de error AS-IS): unicidad de nombre/nombre corto/externalId,
horquillas mínimo ≤ defecto ≤ máximo, momento de cobro válido por ámbito, penalizaciones, cargos en uso no
borrables, histórico de porcentajes de impuesto, tipo fijo vs. flotante, `shortName` ≤ 8 en capital circulante,
acciones emitidas ≤ totales, dividendos aprobados inmutables, entre otros. Los errores siguen la forma de Fineract
(`userMessageGlobalisationCode`, `errors[].parameterName`) e incluyen `requirementId`.

**Propuesto, no observado en AS-IS**: el simulador de cuadro (indicativo; el cuadro real es de DOM-F03), el cuadro
de mando, `GET /v1/catalog/summary` y `GET /v1/catalog/traceability`. DOM-F08 no tiene eventos AsyncAPI observados,
así que no se publican eventos.

## Uso

Requisitos: Node.js 22.

```bash
npm install
npm run db:setup          # migración Prisma + datos sintéticos (apps/api/prisma/dev.db)
npm run build
npm start                 # http://localhost:4318  (UI, /v1, /openapi.json, /docs)
```

Desarrollo: `npm run dev:api` (4318) y `npm run dev:web` (5173, con proxy a la API).

```bash
npm run verify            # lint + format:check + typecheck + vitest + build + playwright
npm run openapi           # regenera contracts/openapi.json (OpenAPI 3.1.0)
npm run spec:sync         # regenera packages/shared/src/generated/spec.json desde la especificación TO-BE
```
