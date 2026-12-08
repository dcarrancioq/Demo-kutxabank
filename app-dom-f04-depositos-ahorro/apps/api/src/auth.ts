/** Autenticación HTTP Basic y control de permisos con los códigos de permiso heredados de Fineract (adaptador DOM-T01). */
import { scryptSync, randomBytes, timingSafeEqual } from 'node:crypto';
import type { FastifyRequest } from 'fastify';
import { prisma } from './db';
import { ApiFailure } from './errors';
import type { RouteDoc } from './registry';

export const hashPassword = (password: string) => {
  const salt = randomBytes(16).toString('hex');
  return `${salt}:${scryptSync(password, salt, 32).toString('hex')}`;
};
const verify = (password: string, stored: string) => {
  const [salt, hash] = stored.split(':');
  const a = Buffer.from(hash, 'hex');
  const b = scryptSync(password, salt, 32);
  return a.length === b.length && timingSafeEqual(a, b);
};

export type Principal = { id: number; username: string; permissions: Set<string> };
declare module 'fastify' {
  interface FastifyRequest {
    principal?: Principal;
  }
}

const unauthenticated = () =>
  new ApiFailure(401, 'error.msg.not.authenticated', 'Unauthenticated. Please login.', []);

export async function authenticate(req: FastifyRequest): Promise<Principal> {
  const h = req.headers.authorization ?? '';
  if (!h.startsWith('Basic ')) throw unauthenticated();
  const [username, ...rest] = Buffer.from(h.slice(6), 'base64').toString('utf8').split(':');
  const user = await prisma.extAppUser.findUnique({ where: { username } });
  if (!user || !verify(rest.join(':'), user.password_hash)) throw unauthenticated();
  const roleIds = JSON.parse(user.roles) as number[];
  const roles = await prisma.extRole.findMany({ where: { id: { in: roleIds } } });
  const permissions = new Set(roles.flatMap((r) => JSON.parse(r.permissions) as string[]));
  return { id: user.id, username: user.username, permissions };
}

export const hasPermission = (p: Principal, code: string) =>
  p.permissions.has('ALL_FUNCTIONS') ||
  (code.startsWith('READ_') && p.permissions.has('ALL_FUNCTIONS_READ')) ||
  p.permissions.has(code);

export function authorize(req: FastifyRequest, doc: RouteDoc) {
  const p = req.principal!;
  const code = typeof doc.permission === 'function' ? doc.permission(req) : doc.permission;
  if (!code || hasPermission(p, code)) return;
  throw new ApiFailure(403, 'error.msg.not.authorized', `User has no authority to: ${code}`, [
    {
      parameterName: 'id',
      userMessageGlobalisationCode: 'error.msg.not.authorized',
      defaultUserMessage: `User has no authority to: ${code}`,
    },
  ]);
}
