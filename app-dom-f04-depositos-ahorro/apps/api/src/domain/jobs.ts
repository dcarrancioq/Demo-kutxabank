/** Jobs heredados de APP-009 ejecutados bajo demanda (DOM-T03 lanza su ejecución programada en la arquitectura TO-BE). */
import { AccountStatus, ChargeTime, today } from '@f04/shared';
import { prisma, type Tx } from '../db';
import { addDays } from '@f04/shared';
import { allocateRecurringDeposits, payCharge, postInterest } from './ledger';

type Step = (db: Tx) => Promise<string>;

const activeAccounts = (db: Tx, types: number[]) =>
  db.savingsAccount.findMany({
    where: { status_enum: AccountStatus.ACTIVE, deposit_type_enum: { in: types } },
  });

async function payDue(db: Tx, times: number[]) {
  let n = 0;
  for (const a of await activeAccounts(db, [100])) {
    const due = await db.savingsAccountCharge.findMany({
      where: {
        savings_account_id: a.id,
        is_active: true,
        waived: false,
        is_paid_derived: false,
        charge_time_enum: { in: times },
        charge_due_date: { lte: today() },
      },
    });
    for (const ch of due) {
      try {
        await payCharge(
          db,
          (await db.savingsAccount.findUnique({ where: { id: a.id } }))!,
          ch,
          ch.amount_outstanding_derived ?? ch.amount ?? 0,
          ch.charge_due_date ?? today(),
          null,
        );
        n++;
      } catch {
        /* saldo insuficiente: el cargo queda pendiente, como en el AS-IS */
      }
    }
  }
  return `${n} cargos cobrados`;
}

export const STEPS: Record<string, Step> = {
  ADD_PERIODIC_ACCRUAL_ENTRIES_FOR_SAVINGS_WITH_INCOME_POSTED_AS_TRANSACTIONS: async () =>
    'Asientos de periodificación delegados en DOM-F07 Contabilidad (sin efecto en DOM-F04)',
  GENERATE_ADHOC_CLIENT_SCHEDULE: async () =>
    'Calendario ad hoc de cliente delegado en DOM-F01 (sin efecto en DOM-F04)',
  TRANSFER_INTEREST_TO_SAVINGS: async () =>
    'Traspaso de interés a cuenta vinculada: vinculación de cuentas gestionada por DOM-F06 (sin cuentas vinculadas)',
  APPLY_ANNUAL_FEE_FOR_SAVINGS: (db) => payDue(db, [ChargeTime.ANNUAL_FEE]),
  PAY_DUE_SAVINGS_CHARGES: (db) =>
    payDue(db, [ChargeTime.SPECIFIED_DUE_DATE, ChargeTime.MONTHLY_FEE, ChargeTime.WEEKLY_FEE]),
  POST_INTEREST_FOR_SAVINGS: async (db) => {
    let n = 0;
    for (const a of await activeAccounts(db, [100, 200, 300]))
      n += (await postInterest(db, a.id, today(), false, null, a.deposit_type_enum === 100)).created;
    return `${n} abonos de interés`;
  },
  UPDATE_DEPOSITS_ACCOUNT_MATURITY_DETAILS: async (db) => {
    let n = 0;
    for (const a of await activeAccounts(db, [200, 300])) {
      const t = await db.depositAccountTermAndPreclosure.findFirst({ where: { savings_account_id: a.id } });
      if (!t?.maturity_date || t.maturity_date > today()) continue;
      await postInterest(db, a.id, t.maturity_date, true, null, false);
      await db.savingsAccount.update({ where: { id: a.id }, data: { status_enum: AccountStatus.MATURED } });
      n++;
    }
    return `${n} depósitos vencidos`;
  },
  GENERATE_RD_SCEHDULE: async (db) => {
    const list = await activeAccounts(db, [300]);
    for (const a of list) await allocateRecurringDeposits(db, a.id);
    return `${list.length} calendarios recurrentes revisados`;
  },
  UPDATE_SAVINGS_DORMANT_ACCOUNTS: async (db) => {
    let n = 0;
    for (const a of await activeAccounts(db, [100])) {
      const p = await db.savingsProduct.findUnique({ where: { id: a.product_id ?? 0 } });
      if (!p?.is_dormancy_tracking_active) continue;
      const last =
        (
          await db.savingsAccountTransaction.findFirst({
            where: { savings_account_id: a.id, is_reversed: false },
            orderBy: { transaction_date: 'desc' },
          })
        )?.transaction_date ??
        a.activatedon_date ??
        today();
      const sub =
        p.days_to_escheat && addDays(last, p.days_to_escheat) <= today()
          ? 300
          : p.days_to_dormancy && addDays(last, p.days_to_dormancy) <= today()
            ? 200
            : p.days_to_inactive && addDays(last, p.days_to_inactive) <= today()
              ? 100
              : 0;
      if (sub && sub !== a.sub_status_enum) {
        await db.savingsAccount.update({ where: { id: a.id }, data: { sub_status_enum: sub } });
        n++;
      }
    }
    return `${n} cuentas con subestado de inactividad actualizado`;
  },
};
STEPS.SAVINGS_COB = async (db) => {
  const out: string[] = [];
  for (const k of [
    'APPLY_ANNUAL_FEE_FOR_SAVINGS',
    'PAY_DUE_SAVINGS_CHARGES',
    'POST_INTEREST_FOR_SAVINGS',
    'UPDATE_DEPOSITS_ACCOUNT_MATURITY_DETAILS',
    'UPDATE_SAVINGS_DORMANT_ACCOUNTS',
  ])
    out.push(`${k}: ${await STEPS[k](db)}`);
  return out.join(' · ');
};

export async function runJob(j: { id: number; name: string }) {
  const run = await prisma.extJobRun.create({
    data: { job_id: j.id, start_time: new Date(), status: 'running' },
  });
  try {
    const log = await prisma.$transaction(
      (db) => (STEPS[j.name] ?? (async () => 'Sin pasos en DOM-F04'))(db),
      { timeout: 120_000 },
    );
    await prisma.extJobRun.update({
      where: { id: run.id },
      data: { end_time: new Date(), status: 'success', error_log: log },
    });
  } catch (e) {
    await prisma.extJobRun.update({
      where: { id: run.id },
      data: { end_time: new Date(), status: 'failed', error_log: String((e as Error).message ?? e) },
    });
  }
}
