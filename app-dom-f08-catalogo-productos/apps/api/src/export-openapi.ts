import { writeFileSync, mkdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { buildApp } from './app';
import { buildOpenApi } from './openapi';

const out = resolve(dirname(fileURLToPath(import.meta.url)), '../../../contracts/openapi.json');
const app = await buildApp();
await app.ready();
const doc = buildOpenApi();
mkdirSync(dirname(out), { recursive: true });
writeFileSync(out, JSON.stringify(doc, null, 2) + '\n');
console.log(`OpenAPI ${doc.openapi}: ${Object.keys(doc.paths).length} rutas → ${out}`);
await app.close();
