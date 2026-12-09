import Fastify from 'fastify';
import fastifyStatic from '@fastify/static';
import swagger from '@fastify/swagger';
import swaggerUi from '@fastify/swagger-ui';
import { existsSync } from 'node:fs';
import { errorHandler } from './errors';
import { buildOpenApi } from './openapi';
import { catalogRoutes } from './routes/catalog';
import { chargeRoutes } from './routes/charges';
import { chartRoutes } from './routes/charts';
import { productRoutes } from './routes/products';
import { referenceRoutes } from './routes/reference';
import { shareRoutes } from './routes/shares';
import { taxRoutes } from './routes/taxes';

export type AppOptions = { logger?: boolean; webDist?: string };

export async function buildApp(opts: AppOptions = {}) {
  const app = Fastify({ logger: opts.logger ?? false });
  app.setErrorHandler(errorHandler);

  await app.register(async (api) => {
    referenceRoutes(api);
    taxRoutes(api);
    chargeRoutes(api);
    chartRoutes(api);
    productRoutes(api);
    shareRoutes(api);
    catalogRoutes(api);
  });

  const document = buildOpenApi();
  app.get('/openapi.json', async () => document);
  app.get('/health', async () => ({
    status: 'UP',
    domain: 'DOM-F08',
    operations: Object.keys(document.paths).length,
  }));
  await app.register(swagger, { mode: 'static', specification: { document: document as never } });
  await app.register(swaggerUi, { routePrefix: '/docs' });

  if (opts.webDist && existsSync(opts.webDist)) {
    await app.register(fastifyStatic, { root: opts.webDist, wildcard: false });
    app.setNotFoundHandler((req, reply) => {
      if (req.method === 'GET' && !req.url.startsWith('/v1/')) return reply.sendFile('index.html');
      return reply.status(404).send({
        developerMessage: `Recurso ${req.url} no encontrado`,
        httpStatusCode: '404',
        defaultUserMessage: 'Recurso no encontrado',
        userMessageGlobalisationCode: 'error.msg.resource.not.found',
        errors: [],
      });
    });
  }
  return app;
}
