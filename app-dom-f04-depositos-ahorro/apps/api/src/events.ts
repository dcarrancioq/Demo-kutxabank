/** Outbox de eventos de negocio: solo los 12 eventos heredados declarados en contracts/asyncapi.json. */
import { EVENTS, today } from '@f04/shared';
import type { Tx } from './db';

export type EventName = (typeof EVENTS)[number]['name'];
const KNOWN = new Set(EVENTS.map((e) => e.name));

export async function emit(
  db: Tx,
  type: string,
  aggregateRootId: number,
  data: Record<string, unknown> = {},
) {
  if (!KNOWN.has(type)) throw new Error(`Evento no declarado en el contrato AsyncAPI: ${type}`);
  await db.extExternalEvent.create({
    data: {
      type,
      category: type.replace(/BusinessEvent$/, ''),
      aggregate_root_id: aggregateRootId,
      business_date: today(),
      data: JSON.stringify(data),
    },
  });
}
