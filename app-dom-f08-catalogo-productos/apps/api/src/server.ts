import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { buildApp } from './app';

const here = dirname(fileURLToPath(import.meta.url));
const webDist = process.env.WEB_DIST ?? resolve(here, '../../web/dist');
const port = Number(process.env.PORT ?? 4318);
const host = process.env.HOST ?? '0.0.0.0';

const app = await buildApp({ logger: true, webDist });
await app.listen({ port, host });
