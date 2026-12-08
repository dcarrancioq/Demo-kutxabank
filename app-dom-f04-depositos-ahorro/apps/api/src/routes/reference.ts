/**
 * Adaptadores de referencia de otros dominios que DOM-F04 consume (DOM-F01 clientes y grupos, DOM-F10 oficinas y
 * empleados, DOM-F06 tipos de pago, DOM-F08 definiciones de cargo). No forman parte de las 91 operaciones heredadas:
 * en la arquitectura TO-BE se sustituyen por consultas por ID a esos dominios.
 */
import type { FastifyInstance } from 'fastify';
import { asArray } from '@f04/shared';
import { prisma } from '../db';
import { dataIntegrity, notFound, validationErrors } from '../errors';
import { body, pathId, route } from '../registry';
import { bool, date, int, monthDay, num, str, type Body } from '../domain/common';
import { chargeDefJson } from '../domain/serialize';

const ext = (
  method: 'GET' | 'POST' | 'PUT',
  url: string,
  tag: string,
  summary: string,
  permission: string,
  extension: string,
) => ({
  method,
  url,
  operationId: `ext_${method.toLowerCase()}_${url.replace(/[^a-z]+/gi, '_')}`,
  tag,
  summary,
  permission,
  extension,
});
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
const ClientStatus = { PENDING: 100, ACTIVE: 300 } as const;

export function registerReference(app: FastifyInstance) {
  const F01 = 'Adaptador DOM-F01 Parte y cliente';
  const F10 = 'Adaptador DOM-F10 Organización';
  route(app, ext('GET', '/v1/offices', 'Referencia', 'Oficinas', 'READ_OFFICE', F10), async () =>
    (await prisma.extOffice.findMany()).map((o) => ({ id: o.id, name: o.name, nameDecorated: o.name })),
  );

  route(
    app,
    ext('POST', '/v1/clients', 'Referencia', 'Alta de cliente (adaptador)', 'CREATE_CLIENT', F01),
    async (req) => {
      const b = body(req);
      required('client', b, [
        'officeId',
        'firstname',
        'lastname',
        ...(bool(b, 'active') ? ['activationDate'] : []),
      ]);
      const active = bool(b, 'active') ?? false;
      const c = await prisma.extClient.create({
        data: {
          office_id: int(b, 'officeId')!,
          firstname: str(b, 'firstname'),
          lastname: str(b, 'lastname'),
          display_name: `${str(b, 'firstname')} ${str(b, 'lastname')}`,
          status_enum: active ? ClientStatus.ACTIVE : ClientStatus.PENDING,
          activation_date: active ? date(b, 'activationDate', 'client') : null,
          submitted_on_date: date(b, 'submittedOnDate', 'client') ?? date(b, 'activationDate', 'client'),
          legal_form_enum: int(b, 'legalFormId'),
        },
      });
      return { officeId: c.office_id, clientId: c.id, resourceId: c.id };
    },
  );
  route(
    app,
    ext('GET', '/v1/clients', 'Referencia', 'Clientes (adaptador)', 'READ_CLIENT', F01),
    async () => {
      const rows = await prisma.extClient.findMany();
      return {
        totalFilteredRecords: rows.length,
        pageItems: rows.map((c) => ({
          id: c.id,
          displayName: c.display_name,
          officeId: c.office_id,
          active: c.status_enum === ClientStatus.ACTIVE,
          status: { id: c.status_enum, value: c.status_enum === ClientStatus.ACTIVE ? 'Active' : 'Pending' },
        })),
      };
    },
  );
  route(
    app,
    ext('GET', '/v1/clients/{clientId}', 'Referencia', 'Cliente (adaptador)', 'READ_CLIENT', F01),
    async (req) => {
      const c = await prisma.extClient.findUnique({ where: { id: pathId(req, 'clientId') } });
      if (!c)
        throw notFound(
          'error.msg.client.id.invalid',
          `Client with identifier ${pathId(req, 'clientId')} does not exist`,
        );
      return {
        id: c.id,
        displayName: c.display_name,
        firstname: c.firstname,
        lastname: c.lastname,
        officeId: c.office_id,
        active: c.status_enum === ClientStatus.ACTIVE,
        activationDate: asArray(c.activation_date),
        status: { id: c.status_enum, value: c.status_enum === ClientStatus.ACTIVE ? 'Active' : 'Pending' },
      };
    },
  );
  route(
    app,
    ext('POST', '/v1/groups', 'Referencia', 'Alta de grupo (adaptador)', 'CREATE_GROUP', F01),
    async (req) => {
      const b = body(req);
      required('group', b, ['officeId', 'name', ...(bool(b, 'active') ? ['activationDate'] : [])]);
      if (await prisma.extGroup.findFirst({ where: { name: str(b, 'name')! } }))
        throw dataIntegrity(
          'error.msg.group.duplicate.name',
          `Group with name \`${str(b, 'name')}\` already exists`,
        );
      const g = await prisma.extGroup.create({
        data: {
          office_id: int(b, 'officeId')!,
          name: str(b, 'name')!,
          status_enum: bool(b, 'active') ? 300 : 100,
          activation_date: date(b, 'activationDate', 'group'),
          members: JSON.stringify(Array.isArray(b.clientMembers) ? b.clientMembers.map(Number) : []),
        },
      });
      return { officeId: g.office_id, groupId: g.id, resourceId: g.id };
    },
  );
  route(app, ext('GET', '/v1/groups', 'Referencia', 'Grupos (adaptador)', 'READ_GROUP', F01), async () =>
    (await prisma.extGroup.findMany()).map((g) => ({
      id: g.id,
      name: g.name,
      officeId: g.office_id,
      active: g.status_enum === 300,
    })),
  );
  route(
    app,
    ext(
      'GET',
      '/v1/groups/{groupId}/gsimaccounts',
      'Referencia',
      'Cuentas GSIM del grupo',
      'READ_SAVINGSACCOUNT',
      'Consulta de GSIM expuesta por el recurso de grupos (APP-009 GSIM)',
    ),
    async (req) => {
      const gid = pathId(req, 'groupId');
      if (!(await prisma.extGroup.findUnique({ where: { id: gid } })))
        throw notFound('error.msg.group.id.invalid', `Group with identifier ${gid} does not exist`);
      const parents = await prisma.gsimAccounts.findMany({ where: { group_id: gid } });
      return Promise.all(
        parents.map(async (p) => {
          const children = await prisma.savingsAccount.findMany({ where: { gsim_id: p.id } });
          return {
            gsimId: p.id,
            groupId: p.group_id,
            accountNumber: p.account_number,
            parentDeposit: p.parent_deposit,
            childAccountsCount: p.child_accounts_count,
            savingsStatus: p.savings_status_id,
            childGSIMAccounts: children.map((c) => ({
              id: c.id,
              accountNo: c.account_no,
              clientId: c.client_id,
              accountBalance: c.account_balance_derived ?? 0,
              status: { id: c.status_enum },
            })),
          };
        }),
      );
    },
  );
  route(
    app,
    ext('POST', '/v1/staff', 'Referencia', 'Alta de empleado (adaptador)', 'CREATE_STAFF', F10),
    async (req) => {
      const b = body(req);
      required('staff', b, ['officeId', 'firstname', 'lastname']);
      const s = await prisma.extStaff.create({
        data: {
          office_id: int(b, 'officeId')!,
          firstname: str(b, 'firstname')!,
          lastname: str(b, 'lastname')!,
          display_name: `${str(b, 'lastname')}, ${str(b, 'firstname')}`,
          is_active: bool(b, 'isActive') ?? true,
          joining_date: date(b, 'joiningDate', 'staff'),
        },
      });
      return { officeId: s.office_id, resourceId: s.id };
    },
  );
  route(app, ext('GET', '/v1/staff', 'Referencia', 'Empleados (adaptador)', 'READ_STAFF', F10), async () =>
    (await prisma.extStaff.findMany()).map((s) => ({
      id: s.id,
      displayName: s.display_name,
      officeId: s.office_id,
      isActive: s.is_active,
    })),
  );
  route(
    app,
    ext(
      'GET',
      '/v1/paymenttypes',
      'Referencia',
      'Tipos de pago (adaptador)',
      'READ_PAYMENTTYPE',
      'Adaptador DOM-F06 Pagos',
    ),
    async () =>
      (await prisma.extPaymentType.findMany()).map((p) => ({
        id: p.id,
        name: p.name,
        isCashPayment: p.is_cash,
      })),
  );

  const F08 = 'Adaptador DOM-F08 Catálogo de productos y precios';
  route(
    app,
    ext('POST', '/v1/charges', 'Referencia', 'Alta de cargo (adaptador)', 'CREATE_CHARGE', F08),
    async (req) => {
      const b = body(req);
      required('charge', b, [
        'name',
        'currencyCode',
        'chargeAppliesTo',
        'chargeTimeType',
        'chargeCalculationType',
        'amount',
      ]);
      if (await prisma.extCharge.findUnique({ where: { name: str(b, 'name')! } }))
        throw dataIntegrity(
          'error.msg.charge.duplicate.name',
          `Charge with name \`${str(b, 'name')}\` already exists`,
        );
      const md = b.feeOnMonthDay !== undefined ? monthDay(b, 'feeOnMonthDay') : null;
      const c = await prisma.extCharge.create({
        data: {
          name: str(b, 'name')!,
          currency_code: str(b, 'currencyCode')!,
          charge_applies_to_enum: int(b, 'chargeAppliesTo')!,
          charge_time_enum: int(b, 'chargeTimeType')!,
          charge_calculation_enum: int(b, 'chargeCalculationType')!,
          charge_payment_mode: int(b, 'chargePaymentMode') ?? 0,
          amount: num(b, 'amount')!,
          fee_on_month: md?.month ?? null,
          fee_on_day: md?.day ?? null,
          fee_interval: int(b, 'feeInterval'),
          is_penalty: bool(b, 'penalty') ?? false,
          is_active: bool(b, 'active') ?? true,
        },
      });
      return { resourceId: c.id };
    },
  );
  route(
    app,
    ext('GET', '/v1/charges', 'Referencia', 'Definiciones de cargo (adaptador)', 'READ_CHARGE', F08),
    async () => (await prisma.extCharge.findMany()).map(chargeDefJson),
  );
}
