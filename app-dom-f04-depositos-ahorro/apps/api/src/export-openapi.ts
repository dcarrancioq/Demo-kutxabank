import { writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { buildApp } from './app';
import { buildOpenApi } from './openapi';

const app = await buildApp({ logger: false, seed: false });
await app.ready();
const out = process.argv[2] ?? resolve(import.meta.dirname, '../../../contracts/openapi.json');
writeFileSync(out, JSON.stringify(buildOpenApi(), null, 2) + '\n');
console.log(`OpenAPI 3.1 escrito en ${out}`);
await app.close();
