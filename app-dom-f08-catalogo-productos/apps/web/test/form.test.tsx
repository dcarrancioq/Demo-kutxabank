import { ChargeInput } from '@f08/shared';
import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { buildPayload, ResourceForm, type FieldDef } from '../src/components/Form';

const fields: FieldDef[] = [
  { name: 'name', label: 'Nombre', kind: 'text' },
  { name: 'amount', label: 'Importe', kind: 'number' },
  { name: 'chargeAppliesTo', label: 'Aplica a', kind: 'select', options: [{ id: 1, label: 'Préstamo' }] },
  { name: 'penalty', label: 'Penalización', kind: 'bool' },
];

describe('buildPayload', () => {
  it('convierte tipos y omite vacíos al crear', () => {
    expect(
      buildPayload(fields, { name: 'X', amount: '12.5', chargeAppliesTo: '1', penalty: true }, 'create'),
    ).toEqual({
      name: 'X',
      amount: 12.5,
      chargeAppliesTo: 1,
      penalty: true,
    });
    expect(
      buildPayload(fields, { name: '', amount: '', chargeAppliesTo: '', penalty: false }, 'create'),
    ).toEqual({ penalty: false });
  });
  it('envía null al editar para poder limpiar campos', () => {
    expect(
      buildPayload(fields, { name: 'X', amount: '', chargeAppliesTo: '', penalty: false }, 'edit'),
    ).toMatchObject({ amount: null });
  });
});

describe('ResourceForm', () => {
  it('valida con el esquema Zod compartido y muestra requisito y código heredados', async () => {
    const onSubmit = vi.fn();
    render(
      <ResourceForm
        resource="charge"
        mode="create"
        schema={ChargeInput}
        fields={[
          ...fields,
          { name: 'currencyCode', label: 'Divisa', kind: 'text' },
          {
            name: 'chargeTimeType',
            label: 'Momento',
            kind: 'select',
            options: [{ id: 1, label: 'Desembolso' }],
          },
          {
            name: 'chargeCalculationType',
            label: 'Cálculo',
            kind: 'select',
            options: [{ id: 1, label: 'Fijo' }],
          },
        ]}
        initial={{
          name: 'Apertura',
          amount: 10,
          chargeAppliesTo: 1,
          chargeTimeType: 1,
          chargeCalculationType: 1,
          currencyCode: 'EUR',
          penalty: true,
        }}
        onSubmit={onSubmit}
        onCancel={() => {}}
      />,
    );
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }));
    expect(await screen.findByTestId('error-penalty')).toHaveTextContent(
      'error.msg.charge.due.at.disbursement.cannot.be.penalty',
    );
    expect(screen.getAllByText('APP-013-BR-0010').length).toBeGreaterThan(0);
    expect(onSubmit).not.toHaveBeenCalled();
  });
});
