/** Detalle de pago del movimiento (m_payment_detail; el catálogo de tipos de pago pertenece a DOM-F06/DOM-F08). */
import type { Tx } from '../db';
import { notFound } from '../errors';
import { int, str, type Body } from './common';

export async function paymentDetail(db: Tx, b: Body) {
  const typeId = int(b, 'paymentTypeId');
  if (!typeId) return null;
  const pt = await db.extPaymentType.findUnique({ where: { id: typeId } });
  if (!pt)
    throw notFound(
      'error.msg.paymenttype.id.invalid',
      `Payment Type with identifier ${typeId} does not exist`,
    );
  const d = await db.extPaymentDetail.create({
    data: {
      payment_type_id: typeId,
      account_number: str(b, 'accountNumber'),
      check_number: str(b, 'checkNumber'),
      receipt_number: str(b, 'receiptNumber'),
      bank_number: str(b, 'bankNumber'),
      routing_code: str(b, 'routingCode'),
    },
  });
  return d.id;
}
