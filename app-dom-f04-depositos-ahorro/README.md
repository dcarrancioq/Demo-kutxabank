# DOM-F04 · Depósitos y Ahorro — implementación de referencia

Aplicación de referencia del dominio TO-BE **DOM-F04 Depósitos y Ahorro** (estado **PROPOSED**), construida a
partir de su especificación en
[`../dominios to-be_fineract/DOM-F04-Depositos-Ahorro`](../dominios%20to-be_fineract/DOM-F04-Depositos-Ahorro):
requisitos heredados de **APP-009 Ahorro y depósitos** (1.783 propios y 338 consumidos de APP-001/005/013/020),
contrato propuesto (`contracts/openapi.json`, 91 operaciones), eventos (`contracts/asyncapi.json`, 12 eventos) y
modelo de datos (`data-model.json`, 20 tablas).

> Implementación de referencia: no implica que el dominio esté aprobado ni desplegado y no sustituye a Apache
> Fineract. Todos los datos son sintéticos. El estilo visual se inspira en la banca de particulares (rojo
> corporativo, blanco y negro, tipografía Barlow) sin usar logotipos, marcas ni contenido de terceros.

![Resumen](docs/img/1-dashboard.png)

## Stack

| Capa            | Tecnología                                                                                             |
| --------------- | ------------------------------------------------------------------------------------------------------ |
| Frontend        | React 19 + TypeScript + Vite (`apps/web`)                                                              |
| UI              | Tailwind CSS 4 (paleta `kb-*`, Barlow vía `@fontsource/barlow`)                                        |
| Gráficos        | Recharts                                                                                               |
| Backend         | Node.js 22 + Fastify 5 + TypeScript (`apps/api`)                                                       |
| Persistencia    | SQLite + Prisma ORM: las 20 tablas AS-IS con `@@map` (`m_savings_account`…) y adaptadores `ext_*`      |
| Contrato        | OpenAPI 3.1.0 generado desde el registro de rutas (`/openapi.json`, `/docs`, `contracts/openapi.json`) |
| Validación      | Zod: motor generado desde las reglas `DataValidatorBuilder` y los parámetros admitidos del AS-IS       |
| Tests unitarios | Vitest (`packages/shared`, `apps/api` sobre SQLite real, `apps/web` con jsdom)                         |
| Tests UI/E2E    | Playwright (`apps/web/e2e`)                                                                            |
| Calidad         | ESLint + Prettier                                                                                      |

## Alcance funcional

| Capacidad                                                                                                                       | Pantalla              | API principal                                                                     |
| ------------------------------------------------------------------------------------------------------------------------------- | --------------------- | --------------------------------------------------------------------------------- |
| Resumen: saldo vivo, intereses, retenciones, eventos                                                                            | Resumen               | consultas de cuentas, depósitos y `/v1/internal/externalevents`                   |
| Cuentas de ahorro y a la vista: solicitud, aprobación, deshacer aprobación, rechazo, desistimiento, activación, cierre, borrado | Cuentas de ahorro     | `/v1/savingsaccounts` (+ `external-id`, GSIM)                                     |
| Movimientos: ingresos, reintegros, reintegro forzado, anulaciones, reversiones, ajustes                                         | Cuentas · Movimientos | `/v1/savingsaccounts/{id}/transactions`                                           |
| Bloqueos totales, de abonos y de cargos; retenciones y liberaciones                                                             | Cuentas · Operaciones | `block`, `blockCredit`, `blockDebit`, `holdAmount`, `releaseAmount`               |
| Intereses: cálculo, abono, abono a fecha                                                                                        | Cuentas / Depósitos   | `calculateInterest`, `postInterest`, `postInterestAsOn`                           |
| Cargos: alta, modificación, cobro, condonación, inactivación                                                                    | Cuentas · Cargos      | `/v1/savingsaccounts/{id}/charges`                                                |
| Depósitos a plazo fijo: alta, activación, simulador, cancelación anticipada, cierre al vencimiento, reinversión                 | Depósitos a plazo     | `/v1/fixeddepositaccounts`, `calculate-fd-interest`                               |
| Depósitos recurrentes: calendario de cuotas, cambio de cuota, cancelación, cierre                                               | Ahorro programado     | `/v1/recurringdepositaccounts`                                                    |
| Productos de ahorro, plazo fijo y recurrente con tablas de tipos                                                                | Productos             | `/v1/savingsproducts`, `/v1/fixeddepositproducts`, `/v1/recurringdepositproducts` |
| Plantillas Excel, búsquedas y consultas avanzadas                                                                               | API                   | `downloadtemplate` / `uploadtemplate`, `search`, `query`                          |
| Jobs y COB de ahorro                                                                                                            | Trazabilidad · Jobs   | `/v1/jobs` (adaptador DOM-T03)                                                    |
| Trazabilidad: operaciones, requisitos, permisos, eventos                                                                        | Trazabilidad          | `/openapi.json` (`x-requirements`, `x-permission`, `x-extension`)                 |

Estados de cuenta (`SavingsAccountStatusType`): 100 pendiente, 200 aprobada, 300 activa, 400 desistida, 500 rechazada,
600 cerrada, 700 cancelada anticipadamente, 800 vencida. Sólo se emiten los 12 eventos del contrato AsyncAPI.

Las 91 operaciones heredadas están implementadas (`x-inherited-operation: true`). Las 36 rutas adicionales son
adaptadores de referencia de otros dominios, marcados con `x-extension`: oficinas, clientes, grupos, personal, tipos
de pago y cargos (DOM-F01/F08/F10), usuarios, roles y permisos (DOM-T01), jobs (DOM-T03) y configuración (DOM-T04).

## Puesta en marcha

```bash
npm install
npm run db:setup                       # migra y siembra apps/api/prisma/dev.db
npm run build
F04_DEMO=1 npm start                   # API + web en http://127.0.0.1:4330 (datos de demostración sintéticos)
```

Desarrollo con recarga: `npm run dev:api` y `npm run dev:web` (Vite en :5173 con proxy a la API).
Usuario sintético: `mifos`; la contraseña se toma de `F04_ADMIN_PASSWORD` (por defecto `password`, sólo entorno local).

## Calidad

```bash
npm run quality-gates   # ESLint, Prettier, typecheck, Vitest, build, health, OpenAPI 3.1 y Playwright
```

El resultado de la última ejecución está en `functional-tests/results/quality-gates.json`.

## Pruebas funcionales AS-IS / TO-BE

`functional-tests` contiene el plan funcional (1.446 casos trazados a los 2.121 requisitos) y el arnés que lo
ejecuta por HTTP contra los dos sistemas:

```bash
npm run run -w functional-tests -- as-is   # Apache Fineract en https://localhost:8443 (contenedor apache/fineract)
npm run run -w functional-tests -- to-be   # esta aplicación en http://127.0.0.1:4330
npm run report -w functional-tests         # comparación requisito a requisito
```

Cada caso registra requisito, actor, precondición, datos, acción, resultado esperado y evidencia observada en cada
lado. Informe: [`docs/INFORME-COMPARATIVO.md`](docs/INFORME-COMPARATIVO.md), con el detalle en
`functional-tests/results/comparison-requirements.csv`, `comparison-cases.csv` y `comparison.json`, y la versión
interactiva en [`docs/informe-comparativo.html`](docs/informe-comparativo.html).

## Limitaciones

- El AS-IS ejecutado es la imagen `apache/fineract:latest` (1.17.0-SNAPSHOT): la compilación del commit estático
  `0c1124ac` quedó bloqueada por HTTP 429 de Maven Central.
- Las validaciones se generan desde el código estático; 103 requisitos validan en TO-BE datos que la imagen AS-IS
  acepta (ver informe). Hay que decidir si el TO-BE debe relajarlas.
- 948 requisitos no tienen operación HTTP de referencia (validaciones internas o flujos no expuestos) y quedan como
  NOT_EXECUTABLE en ambos sistemas.
- Sin datos productivos, volumetrías ni SLA.
