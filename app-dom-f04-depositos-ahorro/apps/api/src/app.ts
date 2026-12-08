import Fastify, { type FastifyServerOptions } from 'fastify';
import cors from '@fastify/cors';
import fastifyStatic from '@fastify/static';
import swagger from '@fastify/swagger';
import swaggerUi from '@fastify/swagger-ui';
import { existsSync } from 'node:fs';
import { DOMAIN } from '@f04/shared';
import { authenticate, authorize } from './auth';
import { errorHandler } from './errors';
import { prisma } from './db';
import { buildOpenApi } from './openapi';
import { route, type RouteDoc } from './registry';
import { seed } from './seed';
import { registerReference } from './routes/reference';
import { registerPlatform } from './routes/platform';
import { registerSavingsProducts } from './routes/savings-products';
import { registerDepositProducts } from './routes/deposit-products';
import { registerSavingsAccounts } from './routes/savings-accounts';
import { registerDepositAccounts } from './routes/deposit-accounts';
import { registerTransactions } from './routes/transactions';
import { registerCharges } from './routes/charges';
import { registerQueries } from './routes/queries';

export type AppOptions = { logger?: FastifyServerOptions['logger']; seed?: boolean; webDist?: string };

export async function buildApp(opts: AppOptions = {}) {
  const app = Fastify({ logger: opts.logger ?? false, bodyLimit: 5 * 1024 * 1024 });
  await app.register(cors, { origin: true });
  app.setErrorHandler(errorHandler);
  app.addContentTypeParser('application/json', { parseAs: 'string' }, (_req, body, done) => {
    if (!body) return done(null, {});
    try {
      done(null, JSON.parse(body as string));
    } catch {
      const e = new Error('Invalid JSON') as Error & { statusCode: number };
      e.statusCode = 400;
      done(e, undefined);
    }
  });
  app.addHook('onRequest', async (req) => {
    const doc = (req.routeOptions.config as { doc?: RouteDoc }).doc;
    if (!doc || doc.permission === null) return;
    req.principal = await authenticate(req);
    authorize(req, doc);
  });

  route(
    app,
    {
      method: 'GET',
      url: '/health',
      operationId: 'health',
      tag: 'Plataforma',
      summary: 'Estado del servicio',
      permission: null,
      extension: 'Salud del servicio',
    },
    async () => {
      await prisma.$queryRaw`SELECT 1`;
      return { status: 'UP', domain: DOMAIN.id, domainStatus: DOMAIN.status };
    },
  );
  route(
    app,
    {
      method: 'GET',
      url: '/openapi.json',
      operationId: 'openapi',
      tag: 'Plataforma',
      summary: 'Contrato OpenAPI 3.1',
      permission: null,
      extension: 'Contrato publicado',
    },
    async () => buildOpenApi(),
  );

  registerReference(app);
  registerPlatform(app);
  registerSavingsProducts(app);
  registerDepositProducts(app);
  registerSavingsAccounts(app);
  registerDepositAccounts(app);
  registerTransactions(app);
  registerCharges(app);
  registerQueries(app);

  await app.register(swagger, { mode: 'static', specification: { document: buildOpenApi() as never } });
  await app.register(swaggerUi, { routePrefix: '/docs' });

  if (opts.webDist && existsSync(opts.webDist)) {
    await app.register(fastifyStatic, { root: opts.webDist, wildcard: false });
    app.setNotFoundHandler((req, reply) => {
      if (req.method === 'GET' && !req.url.startsWith('/v1/')) return reply.sendFile('index.html');
      return reply.status(404).send({
        developerMessage: `Recurso ${req.url} no encontrado`,
        httpStatusCode: '404',
        defaultUserMessage: `Recurso ${req.url} no encontrado`,
        userMessageGlobalisationCode: 'error.msg.resource.not.found',
        errors: [],
      });
    });
  }

  if (opts.seed !== false) await seed();
  return app;
}
