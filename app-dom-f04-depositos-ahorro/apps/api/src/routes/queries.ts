/**
 * Plantillas de carga masiva (BulkImportWorkbookPopulatorService / BulkImportWorkbookService de APP-020):
 * descarga de libros Excel para alta de cuentas y movimientos, y carga de los libros cumplimentados.
 * En el AS-IS la importación es asíncrona (DOM-T02/DOM-F13); en la referencia TO-BE se procesa en la misma petición.
 */
import ExcelJS from 'exceljs';
import multipart from '@fastify/multipart';
import type { FastifyInstance, FastifyReply, FastifyRequest } from 'fastify';
import { asArray, parseDate, today } from '@f04/shared';
import { hasPermission } from '../auth';
import { prisma } from '../db';
import { ApiFailure, validationErrors } from '../errors';
import { op, route } from '../registry';
import { KIND_PATH, KIND_RESOURCE, loadAccount, userId, type Kind } from '../domain/common';
import { submitAccount } from '../domain/accounts';
import { deposit, withdraw } from '../domain/ledger';

type Sheet = 'accounts' | 'transactions';
const COLUMNS: Record<Kind, Record<Sheet, string[]>> = {
  savings: {
    accounts: [
      'Office',
      'Client Id',
      'Group Id',
      'Product Id',
      'Field Officer Id',
      'Submitted On',
      'Nominal Interest %',
      'External Id',
    ],
    transactions: [
      'Savings Account Id',
      'Transaction Type',
      'Amount',
      'Transaction Date',
      'Payment Type Id',
      'Receipt No',
    ],
  },
  fixed: {
    accounts: [
      'Office',
      'Client Id',
      'Product Id',
      'Field Officer Id',
      'Submitted On',
      'Deposit Amount',
      'Deposit Period',
      'Deposit Period Frequency Id',
      'External Id',
    ],
    transactions: [
      'Fixed Deposit Account Id',
      'Transaction Type',
      'Amount',
      'Transaction Date',
      'Payment Type Id',
      'Receipt No',
    ],
  },
  recurring: {
    accounts: [
      'Office',
      'Client Id',
      'Product Id',
      'Field Officer Id',
      'Submitted On',
      'Recommended Deposit Amount',
      'Deposit Period',
      'Deposit Period Frequency Id',
      'Deposit Frequency',
      'Deposit Frequency Type',
      'External Id',
    ],
    transactions: [
      'Recurring Deposit Account Id',
      'Transaction Type',
      'Amount',
      'Transaction Date',
      'Payment Type Id',
      'Receipt No',
    ],
  },
};
const ENTITY: Record<Kind, Record<Sheet, string>> = {
  savings: { accounts: 'SAVINGS_ACCOUNT', transactions: 'SAVINGS_TRANSACTIONS' },
  fixed: { accounts: 'FIXED_DEPOSIT_ACCOUNTS', transactions: 'FIXED_DEPOSIT_TRANSACTIONS' },
  recurring: { accounts: 'RECURRING_DEPOSIT_ACCOUNTS', transactions: 'RECURRING_DEPOSIT_TRANSACTIONS' },
};
const sheetName = (kind: Kind, s: Sheet) =>
  `${kind === 'savings' ? 'Savings' : kind === 'fixed' ? 'FixedDeposit' : 'RecurringDeposit'}${s === 'accounts' ? '' : 'Transaction'}`;

async function workbook(kind: Kind, s: Sheet, officeId: number | null) {
  const wb = new ExcelJS.Workbook();
  wb.creator = 'DOM-F04 Depósitos y Ahorro (referencia TO-BE)';
  const ws = wb.addWorksheet(sheetName(kind, s));
  ws.addRow(COLUMNS[kind][s]).font = { bold: true };
  ws.columns.forEach((c) => (c.width = 22));
  const offices = await prisma.extOffice.findMany({ where: officeId ? { id: officeId } : {} });
  wb.addWorksheet('Offices').addRows([['Id', 'Name'], ...offices.map((o) => [o.id, o.name])]);
  if (s === 'accounts') {
    wb.addWorksheet('Clients').addRows([
      ['Id', 'Name', 'Office'],
      ...(await prisma.extClient.findMany({ where: officeId ? { office_id: officeId } : {} })).map((c) => [
        c.id,
        c.display_name,
        c.office_id,
      ]),
    ]);
    wb.addWorksheet('Products').addRows([
      ['Id', 'Name'],
      ...(
        await prisma.savingsProduct.findMany({
          where: { deposit_type_enum: kind === 'savings' ? 100 : kind === 'fixed' ? 200 : 300 },
        })
      ).map((p) => [p.id, p.name]),
    ]);
    wb.addWorksheet('Staff').addRows([
      ['Id', 'Name'],
      ...(await prisma.extStaff.findMany()).map((x) => [x.id, x.display_name]),
    ]);
  } else {
    wb.addWorksheet('Accounts').addRows([
      ['Id', 'Account No', 'Client'],
      ...(
        await prisma.savingsAccount.findMany({
          where: {
            deposit_type_enum: kind === 'savings' ? 100 : kind === 'fixed' ? 200 : 300,
            status_enum: 300,
          },
        })
      ).map((a) => [a.id, a.account_no, a.client_id]),
    ]);
    wb.addWorksheet('PaymentTypes').addRows([
      ['Id', 'Name'],
      ...(await prisma.extPaymentType.findMany()).map((p) => [p.id, p.name]),
    ]);
  }
  return Buffer.from(await wb.xlsx.writeBuffer());
}

const cell = (row: ExcelJS.Row, i: number) => {
  const v = row.getCell(i + 1).value;
  return v && typeof v === 'object' && 'result' in v ? (v as { result: unknown }).result : v;
};

async function importRows(
  kind: Kind,
  s: Sheet,
  buf: Buffer,
  dateFormat: string,
  uid: number | null,
  allowed: (code: string) => boolean,
) {
  const wb = new ExcelJS.Workbook();
  try {
    await wb.xlsx.load(buf as unknown as ArrayBuffer);
  } catch {
    throw validationErrors([
      {
        parameterName: 'file',
        userMessageGlobalisationCode: 'validation.msg.import.file.invalid',
        defaultUserMessage: 'Uploaded file is not a valid Excel workbook',
      },
    ]);
  }
  const ws = wb.getWorksheet(sheetName(kind, s)) ?? wb.worksheets[0];
  const errors: string[] = [];
  let ok = 0;
  const toDate = (v: unknown) =>
    v instanceof Date ? v.toISOString().slice(0, 10) : parseDate(v, dateFormat);
  for (let r = 2; r <= (ws?.rowCount ?? 0); r++) {
    const row = ws.getRow(r);
    if (!row.hasValues) continue;
    const v = (i: number) => cell(row, i);
    try {
      await prisma.$transaction(async (db) => {
        if (s === 'accounts') {
          const d = toDate(v(kind === 'savings' ? 5 : 4)) ?? today();
          const base = {
            clientId: v(1),
            productId: kind === 'savings' ? v(3) : v(2),
            fieldOfficerId: (kind === 'savings' ? v(4) : v(3)) ?? undefined,
            submittedOnDate: asArray(d),
            locale: 'en',
          };
          const extra =
            kind === 'savings'
              ? {
                  groupId: v(2) ?? undefined,
                  nominalAnnualInterestRate: v(6) ?? undefined,
                  externalId: v(7) ?? undefined,
                }
              : kind === 'fixed'
                ? {
                    depositAmount: v(5),
                    depositPeriod: v(6),
                    depositPeriodFrequencyId: v(7),
                    externalId: v(8) ?? undefined,
                  }
                : {
                    mandatoryRecommendedDepositAmount: v(5),
                    depositPeriod: v(6),
                    depositPeriodFrequencyId: v(7),
                    recurringFrequency: v(8),
                    recurringFrequencyType: v(9),
                    externalId: v(10) ?? undefined,
                  };
          await submitAccount(
            db,
            kind,
            Object.fromEntries(
              Object.entries({ ...base, ...extra }).filter(([, x]) => x !== undefined && x !== null),
            ),
            uid,
          );
        } else {
          const a = await loadAccount(db, Number(v(0)), kind);
          const t = { date: toDate(v(3)) ?? today(), amount: Number(v(2)), userId: uid };
          const out = String(v(1)).toLowerCase().startsWith('withdraw');
          // Cada fila se autoriza como su comando (DEPOSIT_/WITHDRAWAL_), igual que el pipeline de comandos AS-IS.
          const code = `${out ? 'WITHDRAWAL' : 'DEPOSIT'}_${KIND_RESOURCE[kind].toUpperCase()}`;
          if (!allowed(code))
            throw new ApiFailure(403, 'error.msg.not.authorized', `User has no authority to: ${code}`, []);
          if (out) await withdraw(db, a, t);
          else await deposit(db, a, t);
        }
      });
      ok++;
    } catch (e) {
      errors.push(
        `Fila ${r}: ${e instanceof ApiFailure ? (e.errors[0]?.userMessageGlobalisationCode ?? e.code) : (e as Error).message}`,
      );
    }
  }
  return { ok, errors, total: ok + errors.length };
}

export function registerQueries(app: FastifyInstance) {
  void app.register(multipart, { limits: { fileSize: 5 * 1024 * 1024, files: 1 } });
  const pairs: [Kind, Sheet, string, string][] = [
    ['savings', 'accounts', '/v1/savingsaccounts/downloadtemplate', '/v1/savingsaccounts/uploadtemplate'],
    [
      'savings',
      'transactions',
      '/v1/savingsaccounts/transactions/downloadtemplate',
      '/v1/savingsaccounts/transactions/uploadtemplate',
    ],
    [
      'fixed',
      'accounts',
      '/v1/fixeddepositaccounts/downloadtemplate',
      '/v1/fixeddepositaccounts/uploadtemplate',
    ],
    [
      'fixed',
      'transactions',
      '/v1/fixeddepositaccounts/transaction/downloadtemplate',
      '/v1/fixeddepositaccounts/transaction/uploadtemplate',
    ],
    [
      'recurring',
      'accounts',
      '/v1/recurringdepositaccounts/downloadtemplate',
      '/v1/recurringdepositaccounts/uploadtemplate',
    ],
    [
      'recurring',
      'transactions',
      '/v1/recurringdepositaccounts/transactions/downloadtemplate',
      '/v1/recurringdepositaccounts/transactions/uploadtemplate',
    ],
  ];
  for (const [kind, s, down, up] of pairs) {
    const U = KIND_RESOURCE[kind].toUpperCase();
    const tag = 'Carga masiva';
    route(
      app,
      op('GET', down, {
        tag,
        permission: `READ_${U}`,
        response: 'binary',
        query: {
          officeId: { description: 'officeId' },
          staffId: { description: 'staffId' },
          dateFormat: { description: 'dateFormat' },
        },
      }),
      async (req: FastifyRequest, reply: FastifyReply) => {
        const q = req.query as Record<string, string | undefined>;
        const buf = await workbook(kind, s, q.officeId ? Number(q.officeId) : null);
        reply
          .header('Content-Type', 'application/vnd.ms-excel')
          .header('Content-Disposition', `attachment; filename="${sheetName(kind, s)}.xlsx"`);
        return reply.send(buf);
      },
    );
    route(
      app,
      op('POST', up, { tag, permission: `CREATE_${U}`, response: 'object' }),
      async (req: FastifyRequest) => {
        if (!req.isMultipart())
          throw validationErrors([
            {
              parameterName: 'file',
              userMessageGlobalisationCode: 'validation.msg.import.file.cannot.be.blank',
              defaultUserMessage: 'The parameter `file` is mandatory.',
            },
          ]);
        let buf: Buffer | null = null;
        let name = 'upload.xlsx';
        const fields: Record<string, string> = {};
        for await (const part of req.parts()) {
          if (part.type === 'file') {
            buf = await part.toBuffer();
            name = part.filename;
          } else fields[part.fieldname] = String(part.value);
        }
        if (!buf)
          throw validationErrors([
            {
              parameterName: 'file',
              userMessageGlobalisationCode: 'validation.msg.import.file.cannot.be.blank',
              defaultUserMessage: 'The parameter `file` is mandatory.',
            },
          ]);
        const res = await importRows(kind, s, buf, fields.dateFormat ?? 'dd MMMM yyyy', userId(req), (c) =>
          hasPermission(req.principal!, c),
        );
        const doc = await prisma.extImportDocument.create({
          data: { entity: ENTITY[kind][s], file_name: name, rows: res.total },
        });
        return {
          importDocumentId: doc.id,
          entity: ENTITY[kind][s],
          totalRecords: res.total,
          successCount: res.ok,
          failureCount: res.errors.length,
          errors: res.errors,
          path: `/${KIND_PATH[kind]}`,
        };
      },
    );
  }
}
