/**
 * Adaptadores transversales: identidad (DOM-T01 usuarios, roles, permisos), orquestación (DOM-T03 jobs y pasos COB),
 * plataforma (DOM-T04 configuración global, modelo de datos) e integración (DOM-T02 outbox de eventos).
 */
import { randomBytes } from 'node:crypto';
import type { FastifyInstance } from 'fastify';
import { CONFIGURATIONS, JOBS, PERMISSIONS } from '@f04/shared';
import { prisma } from '../db';
import { hashPassword } from '../auth';
import { ApiFailure, dataIntegrity, notFound, unsupportedQuery, validationErrors } from '../errors';
import { ROUTES, body, command, pathId, pathStr, query, route } from '../registry';
import { int, str, type Body } from '../domain/common';
import { runJob } from '../domain/jobs';

const ext = (
  method: 'GET' | 'POST' | 'PUT',
  url: string,
  tag: string,
  summary: string,
  permission: string | null,
  extension: string,
  status?: number,
) => ({
  method,
  url,
  operationId: `ext_${method.toLowerCase()}_${url.replace(/[^a-z]+/gi, '_')}`,
  tag,
  summary,
  permission,
  extension,
  status,
});

/** Catálogo de permisos: los heredados de APP-009 más los exigidos por las rutas publicadas. */
export const permissionCatalog = () => {
  const codes = new Set<string>(['ALL_FUNCTIONS', 'ALL_FUNCTIONS_READ', ...PERMISSIONS.map((p) => p.code)]);
  for (const r of ROUTES) if (typeof r.permission === 'string') codes.add(r.permission);
  for (const k of ['SAVINGSACCOUNT', 'FIXEDDEPOSITACCOUNT', 'RECURRINGDEPOSITACCOUNT'])
    for (const a of [
      'APPROVE',
      'APPROVALUNDO',
      'REJECT',
      'WITHDRAW',
      'ACTIVATE',
      'CLOSE',
      'CALCULATEINTEREST',
      'POSTINTEREST',
      'DEPOSIT',
      'WITHDRAWAL',
      'ADJUSTTRANSACTION',
      'UNDOTRANSACTION',
      'CREATE',
      'UPDATE',
      'DELETE',
      'READ',
    ])
      codes.add(`${a}_${k}`);
  return [...codes].sort();
};
const grouping = (code: string) =>
  code.startsWith('ALL_') ? 'special' : /SAVINGS|DEPOSIT/.test(code) ? 'portfolio' : 'configuration';
const required = (resource: string, b: Body, keys: string[]) => {
  const miss = keys.filter((k) => b[k] === undefined || b[k] === null || b[k] === '');
  if (miss.length)
    throw validationErrors(
      miss.map((k) => ({
        parameterName: k,
        userMessageGlobalisationCode: `validation.msg.${resource}.${k}.cannot.be.blank`,
        defaultUserMessage: `The parameter \`${k}\` is mandatory.`,
      })),
    );
};

const jobJson = async (j: {
  id: number;
  name: string;
  short_name: string;
  display_name: string;
  cron: string;
  active: boolean;
}) => {
  const last = await prisma.extJobRun.findFirst({ where: { job_id: j.id }, orderBy: { id: 'desc' } });
  return {
    jobId: j.id,
    displayName: j.display_name,
    shortName: j.short_name,
    cronExpression: j.cron,
    active: j.active,
    currentlyRunning: false,
    lastRunHistory: last
      ? { jobRunStartTime: last.start_time, jobRunEndTime: last.end_time, status: last.status }
      : null,
  };
};

export function registerPlatform(app: FastifyInstance) {
  const T01 = 'Adaptador DOM-T01 Identidad y acceso';
  route(
    app,
    ext('GET', '/v1/permissions', 'Plataforma', 'Catálogo de permisos', 'READ_PERMISSION', T01),
    async () =>
      permissionCatalog().map((code) => ({
        grouping: grouping(code),
        code,
        entityName: code.split('_').slice(1).join('_') || code,
        actionName: code.split('_')[0],
        selected: false,
      })),
  );
  route(app, ext('POST', '/v1/roles', 'Plataforma', 'Alta de rol', 'CREATE_ROLE', T01), async (req) => {
    const b = body(req);
    required('role', b, ['name', 'description']);
    if (await prisma.extRole.findUnique({ where: { name: str(b, 'name')! } }))
      throw dataIntegrity(
        'error.msg.role.duplicate.name',
        `Role with name \`${str(b, 'name')}\` already exists`,
      );
    const r = await prisma.extRole.create({
      data: { name: str(b, 'name')!, description: str(b, 'description')! },
    });
    return { resourceId: r.id };
  });
  route(app, ext('GET', '/v1/roles', 'Plataforma', 'Roles', 'READ_ROLE', T01), async () =>
    (await prisma.extRole.findMany()).map((r) => ({ id: r.id, name: r.name, description: r.description })),
  );
  route(
    app,
    ext('PUT', '/v1/roles/{roleId}/permissions', 'Plataforma', 'Permisos del rol', 'PERMISSIONS_ROLE', T01),
    async (req) => {
      const role = await prisma.extRole.findUnique({ where: { id: pathId(req, 'roleId') } });
      if (!role)
        throw notFound(
          'error.msg.role.id.invalid',
          `Role with identifier ${pathId(req, 'roleId')} does not exist`,
        );
      const req2 = (body(req).permissions ?? {}) as Record<string, boolean>;
      const catalog = new Set(permissionCatalog());
      const bad = Object.keys(req2).find((c) => !catalog.has(c));
      if (bad)
        throw notFound('error.msg.permission.code.invalid', `Permission with Code ${bad} does not exist`);
      const cur = new Set(JSON.parse(role.permissions) as string[]);
      for (const [c, on] of Object.entries(req2))
        if (on) cur.add(c);
        else cur.delete(c);
      await prisma.extRole.update({
        where: { id: role.id },
        data: { permissions: JSON.stringify([...cur]) },
      });
      return { resourceId: role.id, changes: { permissions: req2 } };
    },
  );
  route(app, ext('POST', '/v1/users', 'Plataforma', 'Alta de usuario', 'CREATE_USER', T01), async (req) => {
    const b = body(req);
    required('user', b, ['username', 'firstname', 'lastname', 'officeId', 'roles']);
    if (b.sendPasswordToEmail !== true) required('user', b, ['password', 'repeatPassword']);
    if (b.password !== b.repeatPassword)
      throw validationErrors([
        {
          parameterName: 'password',
          userMessageGlobalisationCode: 'validation.msg.user.password.not.equal.to.repeatPassword',
          defaultUserMessage: 'The parameter `password` is not equal to `repeatPassword`.',
        },
      ]);
    if (await prisma.extAppUser.findUnique({ where: { username: str(b, 'username')! } }))
      throw dataIntegrity(
        'error.msg.user.duplicate.username',
        `User with username ${str(b, 'username')} already exists.`,
        'username',
      );
    const roles = (b.roles as unknown[]).map(Number);
    const u = await prisma.extAppUser.create({
      data: {
        username: str(b, 'username')!,
        // Sin contraseña (sendPasswordToEmail) se genera una aleatoria, como el AS-IS; el envío es de DOM-F11.
        password_hash: hashPassword(
          b.password == null ? randomBytes(24).toString('base64url') : String(b.password),
        ),
        firstname: str(b, 'firstname')!,
        lastname: str(b, 'lastname')!,
        email: str(b, 'email'),
        office_id: int(b, 'officeId') ?? 1,
        roles: JSON.stringify(roles),
        password_never_expires: b.passwordNeverExpires === true,
      },
    });
    return { officeId: u.office_id, resourceId: u.id };
  });

  const T03 = 'Adaptador DOM-T03 Orquestación y COB';
  route(
    app,
    ext('GET', '/v1/jobs', 'Plataforma', 'Jobs de ahorro y depósitos', 'READ_SCHEDULER', T03),
    async () => Promise.all((await prisma.extJob.findMany({ orderBy: { id: 'asc' } })).map(jobJson)),
  );
  route(app, ext('GET', '/v1/jobs/{jobId}', 'Plataforma', 'Job', 'READ_SCHEDULER', T03), async (req) => {
    const j = await prisma.extJob.findUnique({ where: { id: pathId(req, 'jobId') } });
    if (!j)
      throw notFound(
        'error.msg.sheduler.job.id.invalid',
        `Job with identifier ${pathId(req, 'jobId')} does not exist`,
      );
    return jobJson(j);
  });
  const exec = async (j: { id: number; name: string } | null, cmd: string) => {
    if (!j) throw notFound('error.msg.sheduler.job.id.invalid', 'Job does not exist');
    if (cmd !== 'executeJob') throw unsupportedQuery('command', cmd);
    await runJob(j);
    return null;
  };
  route(
    app,
    ext(
      'POST',
      '/v1/jobs/{jobId}',
      'Plataforma',
      'Ejecución manual de job',
      'EXECUTEJOB_SCHEDULER',
      T03,
      202,
    ),
    async (req) =>
      exec(await prisma.extJob.findUnique({ where: { id: pathId(req, 'jobId') } }), command(req)),
  );
  route(
    app,
    ext(
      'POST',
      '/v1/jobs/short-name/{shortName}',
      'Plataforma',
      'Ejecución manual de job por nombre corto',
      'EXECUTEJOB_SCHEDULER',
      T03,
      202,
    ),
    async (req) =>
      exec(await prisma.extJob.findFirst({ where: { short_name: pathStr(req, 'shortName') } }), command(req)),
  );
  route(
    app,
    ext(
      'GET',
      '/v1/jobs/{jobId}/runhistory',
      'Plataforma',
      'Historial de ejecuciones',
      'READ_SCHEDULER',
      T03,
    ),
    async (req) => {
      const q = query(req);
      const where = { job_id: pathId(req, 'jobId') };
      const rows = await prisma.extJobRun.findMany({
        where,
        orderBy: { id: 'desc' },
        skip: Number(q.offset ?? 0) || 0,
        take: Number(q.limit ?? 200) || 200,
      });
      return {
        totalFilteredRecords: await prisma.extJobRun.count({ where }),
        pageItems: rows.map((r, i) => ({
          version: rows.length - i,
          jobRunStartTime: r.start_time,
          jobRunEndTime: r.end_time,
          status: r.status,
          jobRunErrorLog: r.error_log,
          triggerType: 'application',
        })),
      };
    },
  );
  route(
    app,
    ext(
      'GET',
      '/v1/jobs/{jobName}/available-steps',
      'Plataforma',
      'Pasos disponibles del COB',
      'READ_SCHEDULER',
      T03,
    ),
    async (req) => {
      if (pathStr(req, 'jobName') !== 'SAVINGS_CLOSE_OF_BUSINESS')
        throw new ApiFailure(404, 'error.msg.job.not.found', `Job ${pathStr(req, 'jobName')} not found`, []);
      return {
        jobName: 'SAVINGS_CLOSE_OF_BUSINESS',
        availableBusinessSteps: JOBS.steps.map((s) => ({
          stepName: s.stepName,
          stepDescription: s.stepDescription,
        })),
      };
    },
  );

  const T04 = 'Adaptador DOM-T04 Plataforma';
  const cfgJson = (c: {
    id: number;
    name: string;
    enabled: boolean;
    value: number | null;
    description: string | null;
    trap_door: boolean;
  }) => ({
    id: c.id,
    name: c.name,
    enabled: c.enabled,
    value: c.value,
    description: c.description,
    trapDoor: c.trap_door,
  });
  route(
    app,
    ext(
      'GET',
      '/v1/configurations',
      'Plataforma',
      'Configuración global de ahorro',
      'READ_CONFIGURATION',
      T04,
    ),
    async () => ({ globalConfiguration: (await prisma.extConfiguration.findMany()).map(cfgJson) }),
  );
  route(
    app,
    ext(
      'GET',
      '/v1/configurations/name/{name}',
      'Plataforma',
      'Parámetro de configuración',
      'READ_CONFIGURATION',
      T04,
    ),
    async (req) => {
      const c = await prisma.extConfiguration.findUnique({ where: { name: pathStr(req, 'name') } });
      if (!c)
        throw notFound(
          'error.msg.configuration.name.invalid',
          `Configuration with name ${pathStr(req, 'name')} does not exist`,
        );
      return cfgJson(c);
    },
  );
  route(
    app,
    ext(
      'PUT',
      '/v1/configurations/{configId}',
      'Plataforma',
      'Modificar parámetro',
      'UPDATE_CONFIGURATION',
      T04,
    ),
    async (req) => {
      const c = await prisma.extConfiguration.findUnique({ where: { id: pathId(req, 'configId') } });
      if (!c)
        throw notFound(
          'error.msg.configuration.id.invalid',
          `Configuration with identifier ${pathId(req, 'configId')} does not exist`,
        );
      const b = body(req);
      const data = {
        ...(typeof b.enabled === 'boolean' ? { enabled: b.enabled } : {}),
        ...(b.value !== undefined ? { value: Number(b.value) } : {}),
      };
      await prisma.extConfiguration.update({ where: { id: c.id }, data });
      return { resourceId: c.id, changes: data };
    },
  );
  route(
    app,
    ext(
      'GET',
      '/v1/internal/datamodel',
      'Plataforma',
      'Esquema persistido (tablas y columnas)',
      'READ_DATAMODEL',
      T04,
    ),
    async () => {
      const tables = await prisma.$queryRawUnsafe<{ name: string }[]>(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE '\\_%' ESCAPE '\\' AND name NOT LIKE 'sqlite_%'",
      );
      const out: Record<string, string[]> = {};
      for (const t of tables)
        out[t.name] = (
          await prisma.$queryRawUnsafe<{ name: string }[]>(
            `SELECT name FROM pragma_table_info('${t.name.replace(/'/g, '')}')`,
          )
        ).map((c) => c.name);
      return { tables: out };
    },
  );
  route(
    app,
    ext(
      'GET',
      '/v1/internal/externalevents',
      'Plataforma',
      'Outbox de eventos de negocio',
      'READ_EXTERNAL_EVENT',
      'Adaptador DOM-T02 Integración y eventos',
    ),
    async (req) => {
      const q = query(req);
      const where = {
        ...(q.type ? { type: q.type } : {}),
        ...(q.aggregateRootId ? { aggregate_root_id: Number(q.aggregateRootId) } : {}),
      };
      const rows = await prisma.extExternalEvent.findMany({ where, orderBy: { id: 'asc' } });
      return rows.map((e) => ({
        id: e.id,
        type: e.type,
        category: e.category,
        aggregateRootId: e.aggregate_root_id,
        businessDate: e.business_date,
        createdAt: e.created_at,
        data: JSON.parse(e.data),
      }));
    },
  );
  void CONFIGURATIONS;
}
