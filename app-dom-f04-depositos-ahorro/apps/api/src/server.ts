import { resolve } from 'node:path';
import { buildApp } from './app';
import { loadDemo } from './demo';

const port = Number(process.env.PORT ?? 4330);
const app = await buildApp({
  logger: true,
  webDist: process.env.WEB_DIST ?? resolve(import.meta.dirname, '../../web/dist'),
});
await app.listen({ port, host: process.env.HOST ?? '127.0.0.1' });
if (process.env.F04_DEMO === '1') await loadDemo(app);
